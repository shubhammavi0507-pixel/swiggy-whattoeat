from datetime import UTC, datetime
from itertools import product
from pathlib import Path

import pytest
from app.catalogue.fixtures import fixtures
from app.catalogue.pricing import basket_quote, tax_on
from app.groups import store
from app.groups.optimizer import optimize, split
from app.main import app
from app.recommendations.models import Preference
from app.recommendations.scoring import score
from fastapi.testclient import TestClient

client = TestClient(app)
data = fixtures()
campus = data.campuses[0].id
now = datetime(2026, 12, 22, tzinfo=UTC)
url = "/v1/groups"
start = {"name": "Host", "campus_id": str(campus)}


def auth(i: int) -> dict[str, str]:
    return {"Authorization": f"Bearer {i:064x}"}


@pytest.fixture(autouse=True)
def isolate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GROUP_DATABASE_URL", raising=False)
    monkeypatch.setenv("GROUP_DB_PATH", str(tmp_path / "sessions.db"))
    monkeypatch.setenv("ACCOUNT_DB_PATH", str(tmp_path / "events.db"))


def test_private_group_and_revisions() -> None:
    assert client.post(url, json=start).status_code == 401
    r = client.post(url, json=start, headers=auth(1))
    assert r.status_code == 201
    created = r.json()["data"]
    code = created["code"]
    path = url + "/" + created["id"]
    assert client.get(path, headers=auth(2)).status_code == 404
    assert (
        client.post(
            path + "/consensus", headers=auth(1), json={"revision": 1}
        ).status_code
        == 409
    )
    guest = {**start, "name": "Guest", "code": code.lower()}
    assert (
        client.post(
            url + "/join",
            headers=auth(2),
            json={**guest, "campus_id": str(data.campuses[-1].id)},
        ).status_code
        == 404
    )
    for _ in range(2):
        joined = client.post(url + "/join", headers=auth(2), json=guest).json()["data"]
        assert (
            joined["revision"] == 2 and joined["position"] == 1 and not joined["code"]
        )
    assert (
        client.post(
            path + "/consensus", headers=auth(1), json={"revision": 2}
        ).status_code
        == 409
    )
    host = {"revision": 2, "preferences": {"budget": 11001, "diet": "vegan"}}
    assert (
        client.put(path + "/preferences", headers=auth(1), json=host).status_code == 200
    )
    assert (
        client.put(path + "/preferences", headers=auth(2), json=host).status_code == 409
    )
    guest_view = client.get(path, headers=auth(2))
    assert "11001" not in guest_view.text and "vegan" not in guest_view.text
    assert not guest_view.json()["data"]["preferences"]
    assert (
        client.put(
            path + "/preferences",
            headers=auth(2),
            json={
                "revision": 3,
                "preferences": {"budget": 16000, "diet": "non-vegetarian"},
            },
        ).status_code
        == 200
    )
    assert (
        client.post(
            path + "/consensus", headers=auth(2), json={"revision": 4}
        ).status_code
        == 403
    )
    result = client.post(
        path + "/consensus", headers=auth(1), json={"revision": 4}
    ).json()["data"]
    assert result["result"]["own"]["total"] <= 11001
    other = TestClient(app).get(path + "/consensus", headers=auth(2)).json()["data"]
    assert other["result"]["own"]["dish"] != result["result"]["own"]["dish"]
    assert (
        other["result"]["own"]["total"] + result["result"]["own"]["total"]
        == result["result"]["total"]
    )
    assert "meals" not in other["result"]
    assert client.get(path + "/consensus", headers=auth(3)).status_code == 404
    change = client.put(
        path + "/preferences",
        headers=auth(2),
        json={"revision": 5, "preferences": {"budget": 1}},
    ).json()["data"]
    assert not change["result"] and change["revision"] == 6
    conflict = client.post(
        path + "/consensus", headers=auth(1), json={"revision": 6}
    ).json()["data"]
    assert conflict["conflict"] and not conflict["result"]


def test_capacity_and_expiration(monkeypatch: pytest.MonkeyPatch) -> None:
    created = client.post(url, json=start, headers=auth(1)).json()["data"]
    for i in range(2, 8):
        r = client.post(
            url + "/join", headers=auth(i), json={**start, "code": created["code"]}
        )
        assert r.status_code == (409 if i == 7 else 200)
    monkeypatch.setattr(store, "time", lambda: 4000000000)
    assert client.get(url + "/" + created["id"], headers=auth(1)).status_code == 404
    assert (
        client.post(
            url + "/join", headers=auth(8), json={**start, "code": created["code"]}
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "people",
    [
        [{}] * 2,
        [{"budget": 123}],
        [{"budget": 123}] * 7,
        [{"budget": -1}] * 2,
        [{"budget": True}] * 2,
    ],
)
def test_bad_preferences(people: list[dict[str, object]]) -> None:
    assert (
        client.post(
            url + "/preview", json={"campus_id": str(campus), "people": people}
        ).status_code
        == 422
    )


@pytest.mark.parametrize("n", [2, 3, 4, 5, 6])
def test_budget_stock_and_charges(n: int) -> None:
    prefs = [
        Preference(budget=9000 + i * 2000, diet="vegan" if not i else "any")
        for i in range(n)
    ]
    plan = optimize(data, campus, prefs, now)
    assert plan and len(plan.meals) == n
    assert plan == optimize(data, campus, prefs, now)
    q = plan.quote
    assert sum(m.delivery for m in plan.meals) == q.delivery_paise
    assert sum(m.tax for m in plan.meals) == q.tax_paise
    assert sum(m.total for m in plan.meals) == q.total_paise
    assert plan.savings == plan.separate - q.total_paise
    assert all(m.total <= 9000 + i * 2000 for i, m in enumerate(plan.meals))
    assert plan.lowest == min(m.score for m in plan.meals)
    assert plan.combined == sum(m.score for m in plan.meals)


def test_impossible_and_unavailable() -> None:
    p = Preference(budget=13000)
    restrictions: list[dict[str, object]] = [
        {"allergens": ["nuts"]},
        {"budget": 0},
        {"minutes": 1},
        {"term": "invisible food"},
    ]
    for requirement in restrictions:
        assert (
            optimize(data, campus, [p, p.model_copy(update=requirement)], now) is None
        )
    inactive = data.model_copy(
        update={
            "restaurants": [
                s.model_copy(update={"active": False}) for s in data.restaurants
            ]
        }
    )
    assert optimize(inactive, campus, [p, p], now) is None
    scarce = data.model_copy(
        update={"dishes": [data.dishes[0].model_copy(update={"stock": 1})]}
    )
    assert optimize(scarce, campus, [p, p], now) is None
    assert (
        optimize(
            data,
            campus,
            [
                Preference(budget=20000, minutes=17, term="idli"),
                Preference(budget=20000, term="mysore"),
            ],
            now,
        )
        is None
    )


def test_fair_objective_against_exhaustive_search() -> None:
    dishes = data.dishes[:5]
    small = data.model_copy(update={"dishes": dishes})
    prefs = [
        Preference(budget=9000, hunger="low"),
        Preference(budget=13000, mood="Spicy"),
        Preference(budget=15000, hunger="high"),
    ]
    actual = optimize(small, campus, prefs, now)
    assert actual
    restaurant = data.restaurants[0]
    rule = data.pricing_rules[0]
    objectives = []
    for items in product(dishes, repeat=3):
        q = basket_quote([(d, 1) for d in items], restaurant, rule, data.coupons, now)
        scores = []
        net = 0
        for i, d in enumerate(items):
            food = d.price_paise - split(q.discount_paise, 3, i)
            cost = (
                food
                + d.packaging_paise
                + split(q.delivery_paise, 3, i)
                + split(q.platform_paise, 3, i)
                + tax_on(net + food, rule)
                - tax_on(net, rule)
            )
            net += food
            if cost > (prefs[i].budget or 0):
                break
            scores.append(
                sum(
                    score((d,), prefs[i], cost, restaurant.rating_tenths, set())[
                        0
                    ].values()
                )
            )
        if len(scores) == 3:
            objectives.append((min(scores), sum(scores), -q.total_paise))
    assert (actual.lowest, actual.combined, -actual.quote.total_paise) == max(
        objectives
    )
