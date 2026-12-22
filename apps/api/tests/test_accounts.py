from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
from app.catalogue.fixtures import fixtures
from app.catalogue.store import catalogue
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)
root = "/v1/account/"
credentials = {"email": "test@example.invalid", "password": str(uuid4())}
Headers = dict[str, str]
Payload = dict[str, Any]


@pytest.fixture(autouse=True)
def isolate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ACCOUNT_DB_PATH", str(tmp_path / "students.db"))
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_PUBLISHABLE_KEY", raising=False)


def headers(action: str = "demo") -> Headers:
    token = client.post(
        root + action, json=credentials if action != "demo" else {}
    ).json()["token"]
    h = {"Authorization": "Bearer " + token}
    h["X-Session"] = state(h)["binding"]
    return h


def state(h: Headers) -> Payload:
    result: Payload = client.get(root + "me", headers=h).json()["state"]
    return result


def basket(h: Headers, **patch: Any) -> Payload:
    s = state(h)
    p = s["profile"]
    dishes = client.get("/v1/foods", params={"campus_id": p["campus"]}).json()["data"][
        "items"
    ]
    dish = dishes[0]["dish"]
    p.update(cart=[{"id": dish["id"], "quantity": 3}])
    p.update(patch)
    return {"version": s["version"], "profile": p}


def purchase(h: Headers, **patch: Any) -> Payload:
    saved = client.post(root + "save", headers=h, json=basket(h, **patch))
    assert saved.status_code == 200, saved.text
    version = saved.json()["version"]
    quote = client.post(
        root + "quote",
        headers=h,
        json={"version": version, "coupon": patch.get("coupon", "")},
    )
    assert quote.status_code == 200
    h["Idempotency-Key"] = str(uuid4())
    return {
        "version": version,
        "quote": quote.json(),
        "acknowledge_weekly_overage": False,
    }


def test_registration_and_revocation() -> None:
    h = headers("register")
    assert client.post(root + "register", json=credentials).status_code == 409
    assert (
        client.post(
            root + "login", json={**credentials, "password": str(uuid4())}
        ).status_code
        == 401
    )
    purchase(h, name="Anu", coupon="CAMPUS10")
    assert client.post(root + "logout", headers=h).is_success
    assert client.get(root + "me", headers=h).status_code == 401
    p = state(headers("login"))["profile"]
    assert p["name"] == "Anu" and p["cart"] and p["coupon"] == "CAMPUS10"


def test_private_profiles_and_receipts() -> None:
    a, b = headers(), headers()
    payload = purchase(a, name="Student A")
    assert (
        state(b)["profile"]["cart"] == [] and state(b)["profile"]["name"] != "Student A"
    )
    assert (
        client.post(
            root + "save", json=basket(a), headers={**b, "X-Session": a["X-Session"]}
        ).status_code
        == 401
    )
    assert (
        client.post(
            root + "save", json={**basket(b), "orders": []}, headers=b
        ).status_code
        == 422
    )
    assert (
        client.post(
            root + "checkout",
            headers={"X-Session": a["X-Session"], "Idempotency-Key": str(uuid4())},
            json=payload,
        ).status_code
        == 401
    )
    order = client.post(root + "checkout", headers=a, json=payload).json()["receipt"]
    assert not state(b)["orders"]
    feedback = {"order_id": order["id"], "rating": 4}
    assert client.post(root + "feedback", headers=b, json=feedback).status_code == 404
    assert client.post(root + "feedback", headers=a, json=feedback).is_success
    assert state(a)["orders"][0]["rating"] == 4


def test_racing_retries_and_stale_writes() -> None:
    h = headers()
    stale = basket(h)
    payload = purchase(h)
    assert client.post(root + "save", headers=h, json=stale).status_code == 409

    def submit(_: int) -> str:
        result = client.post(root + "checkout", headers=h, json=payload)
        assert result.status_code == 200
        return str(result.json()["receipt"]["id"])

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert len(set(pool.map(submit, range(4)))) == 1
    assert len(state(h)["orders"]) == 1 and not state(h)["profile"]["cart"]
    assert (
        client.post(
            root + "checkout",
            headers=h,
            json={**payload, "acknowledge_weekly_overage": True},
        ).status_code
        == 409
    )
    h["Idempotency-Key"] = str(uuid4())
    assert client.post(root + "checkout", headers=h, json=payload).status_code == 409


def test_repricing_and_limits() -> None:
    h = headers()
    assert (
        client.post(
            root + "save", headers=h, json=basket(h, coupon="BOGUS")
        ).status_code
        == 422
    )
    body = purchase(h, coupon="CAMPUS10", target=100)
    assert body["quote"]["discount_paise"] == 1000
    patches: list[Payload] = [
        {"total_paise": 1},
        {"expires_at": "2020-01-01T00:00:00Z"},
    ]
    for patch in patches:
        assert (
            client.post(
                root + "checkout",
                headers=h,
                json={**body, "quote": {**body["quote"], **patch}},
            ).status_code
            == 409
        )
    assert client.post(root + "checkout", headers=h, json=body).status_code == 422
    body["acknowledge_weekly_overage"] = True
    assert client.post(root + "checkout", headers=h, json=body).is_success
    body = purchase(h, cap=1)
    body["acknowledge_weekly_overage"] = True
    assert client.post(root + "checkout", headers=h, json=body).status_code == 422
    assert (
        client.post(root + "save", headers=h, json=basket(h, cap=None)).status_code
        == 422
    )


def test_supabase_exchange(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://auth.example.invalid")
    assert client.post(root + "demo").status_code == 503
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    assert client.post(root + "demo").status_code == 403
    subject = str(uuid4())

    def provider(request: httpx.Request) -> httpx.Response:
        assert request.headers["apikey"] == "test"
        if request.url.path.endswith("/signup"):
            return httpx.Response(200, json={"id": subject})
        if request.url.path.endswith("/user"):
            assert request.headers["Authorization"] == "Bearer provider-only"
            return httpx.Response(200, json={"id": subject})
        assert request.url.query == b"grant_type=password"
        return httpx.Response(
            200, json={"access_token": "provider-only", "expires_in": 900}
        )

    real = httpx.Client
    monkeypatch.setattr(
        "app.accounts.auth.httpx.Client",
        lambda **kw: real(transport=httpx.MockTransport(provider), **kw),
    )
    assert client.post(root + "register", json=credentials).json()["token"] is None
    h = headers("login")
    assert "provider-only" not in h["Authorization"]
    assert not state(h)["guest"]
    monkeypatch.setattr(
        "app.accounts.auth.httpx.Client",
        lambda **kw: real(
            transport=httpx.MockTransport(lambda req: httpx.Response(401)), **kw
        ),
    )
    assert client.post(root + "login", json=credentials).status_code == 401


def test_diet_stock_and_expiration(monkeypatch: pytest.MonkeyPatch) -> None:
    h = headers()
    invalid = basket(h)
    p = invalid["profile"]
    data = fixtures()
    dish = next(d for d in data.dishes if str(d.id) == p["cart"][0]["id"])
    p["diet"] = "vegan" if dish.diet == "non-vegetarian" else "non-vegetarian"
    assert client.post(root + "save", headers=h, json=invalid).status_code == 422
    body = purchase(h)
    dish.stock = 0
    app.dependency_overrides[catalogue] = lambda: data
    try:
        assert client.post(root + "checkout", headers=h, json=body).status_code == 422
        assert not state(h)["orders"]
    finally:
        del app.dependency_overrides[catalogue]
    monkeypatch.setattr("app.accounts.auth.time", lambda: 10**10)
    assert client.get(root + "me", headers=h).status_code == 401


def test_checkout_rejects_rewritten_quote_and_unknown_fields() -> None:

    h = headers()
    body = purchase(h)
    original = body["quote"]
    changed = (
        datetime.fromisoformat(original["expires_at"]) - timedelta(seconds=30)
    ).isoformat()
    patches: list[tuple[Payload, int]] = [
        ({"expires_at": changed}, 409),
        ({"unpriced_extra": True}, 422),
        ({"total_paise": str(original["total_paise"])}, 422),
    ]
    for patch, status in patches:
        response = client.post(
            root + "checkout", headers=h, json={**body, "quote": {**original, **patch}}
        )
        assert response.status_code == status
        assert not state(h)["orders"]
    assert client.post(root + "checkout", headers=h, json=body).is_success
