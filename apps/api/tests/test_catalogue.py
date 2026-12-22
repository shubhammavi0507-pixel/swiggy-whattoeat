from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from app.catalogue.fixtures import fixtures
from app.catalogue.models import Coupon, Dish
from app.catalogue.pricing import quote
from app.main import app
from fastapi.testclient import TestClient
from pydantic import ValidationError

data = fixtures()
client = TestClient(app)
campus = str(data.campuses[0].id)


def test_synthetic_menu() -> None:
    assert data == fixtures()
    assert len(data.campuses) == 3 and len(data.restaurants) == 20
    assert len({d.name for d in data.dishes}) == len(data.dishes) == 200
    assert all(row["synthetic"] for rows in data.model_dump().values() for row in rows)
    assert {d.diet for d in data.dishes} == {"vegetarian", "vegan", "non-vegetarian"}
    assert {d.portion for d in data.dishes} == {"low", "medium", "high"}
    for store in data.restaurants:
        dishes = [d for d in data.dishes if d.restaurant_id == store.id]
        assert len(dishes) == 10
        assert all(
            4000 <= d.price_paise <= 20000
            and d.tastes
            and d.cuisine == store.cuisine
            and d.kcal > 0
            and d.protein_g > 0
            for d in dishes
        )
        assert len([c for c in data.coupons if c.restaurant_id == store.id]) == 2
    for c in data.campuses:
        windows = [w for w in data.mess_windows if w.campus_id == c.id]
        assert {(w.weekday, w.meal) for w in windows} == {
            (day, meal)
            for day in range(1, 8)
            for meal in ("breakfast", "lunch", "dinner")
        }
        assert all(
            sum(i.window_id == w.id for i in data.mess_items) == 2 for w in windows
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("price_paise", -1),
        ("price_paise", 40.5),
        ("packaging_paise", -5),
        ("eta_minutes", 0),
        ("diet", "unknown"),
        ("tastes", []),
        ("grams", 0),
        ("protein_g", 300),
        ("synthetic", False),
    ],
)
def test_bad_dish(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        Dish.model_validate({**data.dishes[0].model_dump(), field: value})


def test_coupon_boundaries_and_tax() -> None:
    now = datetime(2026, 12, 21, tzinfo=UTC)
    store = data.restaurants[0].model_copy(update={"delivery_paise": 1500})
    d = data.dishes[0].model_copy(update={"price_paise": 12000, "packaging_paise": 500})
    rule = data.pricing_rules[0]
    c = Coupon(
        id=UUID(int=1),
        code="DEMO",
        restaurant_id=store.id,
        minimum_paise=12000,
        discount_paise=2000,
        starts_at=now,
        ends_at=now + timedelta(minutes=1),
    )
    tie = c.model_copy(update={"id": UUID(int=2)})
    smaller = c.model_copy(update={"discount_paise": 500})
    foreign = c.model_copy(
        update={"restaurant_id": data.restaurants[1].id, "discount_paise": 5000}
    )
    result = quote(d, store, rule, [foreign, smaller, tie, c], now)
    assert (
        result.coupon_id == c.id
        and result.total_paise == 12800
        and result.tax_paise == 500
    )
    assert result.expires_at == c.ends_at
    assert quote(d, store, rule, [c], c.ends_at).total_paise == 14900
    below = quote(d.model_copy(update={"price_paise": 11990}), store, rule, [c], now)
    assert below.coupon_id is None and below.tax_paise == 600
    with pytest.raises(ValidationError):
        Coupon.model_validate({**c.model_dump(), "ends_at": now})


def test_browse() -> None:
    assert client.get("/v1/health/ready").status_code == 200
    response = client.get("/v1/campuses").json()
    assert response["demo_data"] and len(response["data"]) == 3
    base = "/v1/restaurants?campus_id=" + campus
    page = client.get(base + "&limit=1").json()["data"]
    assert page["total"] == 7 and len(page["items"]) == 1
    assert (
        client.get(base + "&offset=1&limit=1").json()["data"]["items"] != page["items"]
    )
    assert (
        len(
            client.get("/v1/mess/menu?campus_id=" + campus + "&weekday=2").json()[
                "data"
            ]
        )
        == 3
    )
    url = "/v1/foods?campus_id=" + campus
    rows = client.get(
        url + "&diet=vegetarian&budget_paise=10000&max_minutes=22&taste=spicy"
    ).json()["data"]["items"]
    assert rows
    assert all(
        row["dish"]["diet"] != "non-vegetarian"
        and row["quote"]["total_paise"] <= 10000
        and row["dish"]["eta_minutes"] <= 22
        and "spicy" in row["dish"]["tastes"]
        for row in rows
    )
    assert (
        client.get(url + "&restaurant_id=" + str(data.restaurants[-1].id)).status_code
        == 404
    )
    assert (
        client.get(url + "&restaurant_id=" + str(data.restaurants[0].id)).json()[
            "data"
        ]["total"]
        == 10
    )
    assert (
        client.get(url + "&q=idli%20sambar&budget_paise=4500").json()["data"]["total"]
        == 0
    )
    assert (
        client.get(url + "&q=idli%20sambar&budget_paise=6125").json()["data"]["total"]
        == 1
    )
    for query in [
        "diet=fish",
        "diet=vegan&diet=non-vegetarian",
        "budget_paise=1.0",
        "budget_paise=-1",
        "total_paise=0",
        "limit=101",
        "max_minutes=0",
        "restaurant_id=bad",
    ]:
        assert client.get(url + "&" + query).status_code == 422


def test_no_silent_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CATALOGUE_PROVIDER", "postgres")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert client.get("/v1/health/live").status_code == 200
    assert client.get("/v1/health/ready").status_code == 503
    assert client.get("/v1/campuses").json()["error"]["code"] == "CATALOGUE_UNAVAILABLE"
