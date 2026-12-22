import json
from datetime import date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from app.accounts import events as ev
from app.accounts.analytics import DAY, IST, Event, Query, aggregate, midnight
from app.catalogue.fixtures import fixtures
from app.main import app
from fastapi.testclient import TestClient

data = fixtures()
campus = data.campuses[0].id
client = TestClient(app)
root = "/v1/account/"
today = datetime.now(IST).date()


def test_reconciliation_and_boundaries() -> None:
    start = date(2026, 12, 21)
    q = Query(
        campus_id=campus, source="observed", start=start, end=start + timedelta(days=1)
    )
    at = midnight(start)
    rows = [
        Event("a", ev.REQUEST, "early", at - 1),
        Event("b", ev.REQUEST, "late", at + 2 * DAY),
    ]
    for i, cap in enumerate([12500, 20000, 9999, None]):
        t = at + (i // 2) * DAY
        who = "a" if i != 1 else "b"
        flow = str(i)
        rows.append(Event(who, ev.REQUEST, flow, t, cap, "Dosa"))
        if i < 2:
            for kind in (ev.VIEW, ev.SELECT, ev.ADD, ev.START):
                rows.append(Event(who, kind, flow, t + (i + 1) * 1000))
            rows.append(
                Event(who, ev.ORDER, flow, t + 5000, 12500 + i * 5000, str(cap))
            )
        elif i == 2:
            rows.append(Event(who, ev.MESS, flow, t + 5000, 1))
    rows.extend(
        [
            Event("", ev.GROUP, "1", at),
            Event("", ev.GROUP, "2", at),
            Event("", ev.SOLVE, "1", at + DAY * 2, 2400),
        ]
    )
    result = aggregate(q, rows)
    assert result.funnel[ev.REQUEST] == 4 and result.funnel[ev.ORDER] == 2
    assert result.value == 30000 and result.orders == 2 and result.mess == 1
    assert result.compliant == result.capped == 2
    assert result.categories == {"Dosa": 4} and sum(result.budgets.values()) == 4
    assert result.budgets["Below ₹100"] == 1 and result.budgets["₹200+"] == 1
    assert result.decision_ms == 1500 and result.stars is None
    assert (result.returning, result.users) == (1, 2)
    assert (result.optimized, result.groups, result.savings) == (1, 2, 2400)


def test_account_events_and_permissions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ACCOUNT_DB_PATH", str(tmp_path / "test.db"))
    for key in (
        "SUPABASE_URL",
        "SUPABASE_ANON_KEY",
        "SUPABASE_PUBLISHABLE_KEY",
        "ANALYTICS_GRANTS",
    ):
        monkeypatch.delenv(key, raising=False)

    def session() -> dict[str, str]:
        token = client.post(root + "demo").json()["token"]
        h = {"Authorization": "Bearer " + token}
        h["X-Session"] = client.get(root + "me", headers=h).json()["state"]["binding"]
        return h

    user, analyst = session(), session()
    sid = client.get(root + "me", headers=analyst).json()["state"]["reporting_id"]
    monkeypatch.setenv("ANALYTICS_GRANTS", json.dumps({sid: [str(campus)]}))
    query = {
        "source": "observed",
        "campus_id": str(campus),
        "start": str(today),
        "end": str(today),
    }
    url = root + "analytics"
    assert client.post(url, json=query, headers=user).status_code == 403
    assert (
        client.post(
            url, json={**query, "campus_id": str(data.campuses[1].id)}, headers=analyst
        ).status_code
        == 403
    )
    assert (
        client.post(
            url,
            json={**query, "start": str(today - timedelta(days=90))},
            headers=analyst,
        ).status_code
        == 422
    )
    synthetic = {**query, "source": "synthetic"}
    demo = client.post(url, json=synthetic, headers=user).json()
    assert demo["source"] == "synthetic" and demo["orders"] > 0
    assert not any(
        client.post(url, json=query, headers=analyst).json()["counts"].values()
    )
    decision = str(uuid4())
    for kind in [ev.REQUEST, ev.VIEW] * 2:
        signal = {
            "kind": kind,
            "campus_id": str(campus),
            "decision_id": decision,
            "budget": 15000,
            "category": "dosa",
        }
        assert client.post(root + "event", json=signal, headers=user).is_success
    assert (
        client.post(
            root + "event", json={**signal, "kind": ev.ORDER}, headers=user
        ).status_code
        == 422
    )
    profile = client.get(root + "me", headers=user).json()["state"]["profile"]
    profile.update(cart=[{"id": str(data.dishes[0].id), "quantity": 1}], cap=15000)
    saved = client.post(
        root + "save",
        json={"version": 0, "profile": profile, "decision_id": decision},
        headers=user,
    )
    assert saved.is_success
    quote = client.post(
        root + "quote",
        json={"version": 1, "coupon": "", "checkout": True},
        headers=user,
    ).json()
    key = str(uuid4())
    for _ in range(2):
        result = client.post(
            root + "checkout",
            json={"version": 1, "quote": quote, "acknowledge_weekly_overage": False},
            headers={**user, "Idempotency-Key": key},
        )
        assert result.is_success
    order = result.json()["receipt"]["id"]
    for rating in [3, 5]:
        assert client.post(
            root + "feedback", json={"order_id": order, "rating": rating}, headers=user
        ).is_success
    room = uuid4()
    ev.group_event(campus, room)
    ev.group_event(campus, room, 2400)
    ev.group_event(campus, room, 3200)
    report = client.post(url, json=query, headers=analyst)
    assert all(x not in report.text for x in (order, decision, sid, profile["name"]))
    r = report.json()
    assert set(r["funnel"].values()) == {1}
    assert r["orders"] == 1 and r["value"] == quote["total_paise"]
    assert r["counts"][ev.RATE] == 2 and r["ratings"] == 1 and r["stars"] == 5
    assert r["counts"][ev.SOLVE] == 1 and r["savings"] == 2400
    assert r["categories"] == {"Dosa": 1}
    assert client.post(url, json=synthetic, headers=user).json() == demo
