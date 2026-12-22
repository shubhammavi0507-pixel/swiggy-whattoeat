from datetime import UTC, datetime
from fractions import Fraction
from uuid import uuid4

import pytest
from app.catalogue.fixtures import fixtures
from app.catalogue.routes import stores
from app.intent.provider import configured_provider
from app.main import app
from app.recommendations.engine import compatible, rank
from app.recommendations.models import Decision, Preference
from app.recommendations.scoring import Weights, allocate, score
from fastapi.testclient import TestClient
from pydantic import ValidationError

client = TestClient(app)
data = fixtures()
campus = data.campuses[0].id
path = "/v1/recommendations"
now = datetime(2026, 12, 21, tzinfo=UTC)
dishes = {d.id: d for d in data.dishes}


@pytest.fixture(autouse=True)
def local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INTENT_PROVIDER", "local")
    configured_provider.cache_clear()


def request(action: str = "", **fields: object) -> Decision:
    response = client.post(path + action, json={"campus_id": str(campus), **fields})
    assert response.status_code == 200, response.text
    return Decision.model_validate(response.json()["data"])


def test_components_and_weights() -> None:
    w = Weights()
    assert list(w.model_dump().values()) == [30, 25, 15, 15, 10, 5]
    with pytest.raises(ValidationError):
        Weights(budget=32)
    ratios = {k: Fraction(1, 2) for k in w.model_dump()}
    assert sum(allocate(ratios, w).values()) == 50
    dish = data.dishes[0].model_copy(update={"eta_minutes": 15})
    p = Preference(minutes=30, budget=25600, hunger="medium", mood="Comfort")
    points, values, _ = score((dish,), p, 12800, 40, set())
    assert values == {
        "budget": 0.5,
        "preference": 1,
        "hunger": 1,
        "delivery": 0.5,
        "variety": 0.5,
        "rating": 0.8,
    }
    assert sum(points.values()) == 72
    custom = Weights(budget=0, preference=55)
    assert sum(score((dish,), p, 12800, 40, set(), custom)[0].values()) == 87
    assert score((dish,), p, 12800, 40, {str(dish.id)})[1]["variety"] == 0


def test_text_to_safe_top_three() -> None:
    result = request(text="Mere paas 100 rupaye hain, spicy veg khana chahiye.")
    assert result.intent and result.preferences.budget == 10000
    assert len(result.matches) == 3
    scores = [m.score for m in result.matches]
    assert scores == sorted(scores, reverse=True)
    for m in result.matches:
        assert m.score == sum(m.points.values()) and 0 <= m.score <= 100
        assert len(m.normalized) == 6 and all(
            0 <= x <= 1 for x in m.normalized.values()
        )
        assert m.quote.total_paise <= 10000
        assert all(dishes[i].diet != "non-vegetarian" for i in m.dish_ids)
        assert m.names == [dishes[i].name for i in m.dish_ids]
        assert f"{m.eta_minutes} min estimated" in m.reasons


@pytest.mark.parametrize("mode", ["single", "combo"])
def test_price_boundary_and_cart_parity(mode: str) -> None:
    cheapest = request("/optimize", mode=mode)
    totals = [m.quote.total_paise for m in cheapest.matches]
    assert len(totals) == 3 and totals == sorted(totals)
    amount = totals[0]
    empty = request(mode=mode, preferences={"budget": amount - 1})
    assert not empty.matches and empty.minimum_paise == amount
    assert empty.limitation and empty.alternatives
    first = request(mode=mode, preferences={"budget": amount}).matches[0]
    assert len(first.dish_ids) == (2 if mode == "combo" else 1)
    assert len({dishes[i].restaurant_id for i in first.dish_ids}) == 1
    q = first.quote
    assert (
        q.total_paise
        == amount
        == q.subtotal_paise
        + q.packaging_paise
        + q.delivery_paise
        + q.platform_paise
        + q.tax_paise
        - q.discount_paise
    )
    assert q.platform_paise == 300
    if mode == "combo":
        assert q.discount_paise > 0
    cart = client.post(
        "/v1/demo/quote",
        json={
            "campus_id": str(campus),
            "lines": [{"id": str(i), "quantity": 1} for i in first.dish_ids],
        },
    )
    assert cart.json()["data"]["total_paise"] == amount


def test_refinement_tightens_and_preserves() -> None:
    first = request(text="veg dosa under 150, no pizza")
    refined = request(
        "/refine",
        previous=first.preferences.model_dump(),
        text="under ₹200 in 20 minutes",
    )
    assert (
        refined.preferences.budget == 14999
        and refined.preferences.excluded_foods == ["pizza"]
    )
    assert (
        refined.preferences.diet == "vegetarian" and refined.preferences.term == "dosa"
    )
    assert refined.matches and all(
        m.eta_minutes <= 20 and m.quote.total_paise < 15000 for m in refined.matches
    )
    blocked = request(
        "/refine", previous={"allergens": ["milk"]}, preferences={"allergens": []}
    )
    assert not blocked.matches


@pytest.mark.parametrize("action", ["", "/optimize", "/surprise"])
def test_safety_and_surprise(action: str) -> None:
    for restriction in [
        {"allergens": ["peanut"]},
        {"minutes": 1},
        {"budget": 0},
        {"excluded_foods": ["garlic"]},
    ]:
        decision = request(action, preferences=restriction)
        assert not decision.matches and decision.limitation and decision.alternatives
    choices = request(preferences={"budget": 12000}).matches
    pick = request("/surprise", preferences={"budget": 12000}, seed=4)
    assert len(pick.matches) == 1 and pick.matches[0].dish_ids == choices[1].dish_ids


def test_known_and_unknown_allergens() -> None:
    d = data.dishes[0]
    p = Preference(allergens=["peanut"])
    assert not compatible(d, p)
    assert not compatible(d.model_copy(update={"allergens": ["Peanut"]}), p)
    assert compatible(d.model_copy(update={"allergens": []}), p)
    assert not compatible(data.dishes[3], Preference(excluded_foods=["dosa"]))


def test_deterministic_and_available() -> None:
    available = stores(data, campus)
    p = Preference()
    first = rank(data, available, [p], now)
    reverse = data.model_copy(update={"dishes": list(reversed(data.dishes))})
    assert first == rank(reverse, available, [p], now)
    gone = first.matches[0].dish_ids[0]
    inactive = dishes[gone].restaurant_id
    modified = data.model_copy(
        update={
            "restaurants": [
                r.model_copy(update={"active": False}) if r.id == inactive else r
                for r in data.restaurants
            ]
        }
    )
    assert inactive not in stores(modified, campus)
    empty = data.model_copy(
        update={
            "dishes": [dishes[gone].model_copy(update={"stock": 0}), data.dishes[-1]]
        }
    )
    assert not rank(empty, available, [p], now).matches


@pytest.mark.parametrize(
    "fields",
    [
        {"mode": "huge"},
        {"preferences": {"budget": True}},
        {"preferences": {"budget": -1}},
        {"seed": -1},
        {"total_paise": 0},
        {"preferences": {"rating": 5}},
        {"text": " "},
    ],
)
def test_validation(fields: dict[str, object]) -> None:
    assert (
        client.post(path, json={"campus_id": str(campus), **fields}).status_code == 422
    )
    assert client.post(path, json={"campus_id": str(uuid4())}).status_code == 404


def test_allergen_aliases_and_diet_conflicts() -> None:
    contaminated = data.dishes[0].model_copy(update={"allergens": ["peanuts"]})
    assert not compatible(contaminated, Preference(allergens=["nuts"]))
    assert not compatible(contaminated, Preference(allergens=["peanut"]))
    result = request("/refine", previous={"diet": "vegan"}, text="non veg")
    assert not result.matches and result.limitation and result.alternatives


def test_food_request_across_two_dishes() -> None:
    result = request(text="idli and dosa under ₹200")
    assert result.matches
    for meal in result.matches:
        assert len(meal.names) == 2 and meal.quote.total_paise < 20000
        assert all(t in " ".join(meal.names).lower() for t in ["idli", "dosa"])
