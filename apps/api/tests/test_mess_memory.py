from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from app.catalogue.fixtures import fixtures
from app.catalogue.routes import stores
from app.main import app
from app.recommendations.engine import rank
from app.recommendations.mess import compare
from app.recommendations.models import (
    CompareRequest,
    Decision,
    FoodMemory,
    MenuEntry,
    Preference,
    Search,
)
from app.recommendations.scoring import score
from fastapi.testclient import TestClient

client = TestClient(app)
data = fixtures()
w = data.mess_windows[1]
campus = w.campus_id
start = datetime(2026, 12, 21, 6, 45, tzinfo=UTC)
base = Preference(budget=15000, diet="vegetarian")
body = Search(campus_id=campus, preferences=base)
available = stores(data, campus)
decision = rank(data, available, [base], start, cheapest=True)
path = "/v1/recommendations/mess"


def test_ist_boundaries_and_grounded_price() -> None:
    check = compare(data, body, decision, start)
    assert check.status == "mess" and check.dish == "Rajma and rice"
    assert check.additional_paise == decision.matches[0].quote.total_paise
    assert compare(data, body, decision, start + timedelta(minutes=119)).active
    for minute in (-1, 120):
        outside = compare(data, body, decision, start + timedelta(minutes=minute))
        assert outside.status == "unknown" and outside.additional_paise is None
    future = compare(
        data,
        CompareRequest(campus_id=campus, window_id=w.id),
        decision,
        start - timedelta(days=1),
    )
    assert future.status == "planned" and future.additional_paise is None


def test_no_delivery_does_not_hide_prepaid_food() -> None:
    p = Preference(budget=0)
    result = rank(data, available, [p], start)
    assert not result.matches
    check = compare(data, body, result, start)
    assert check.status == "mess" and check.additional_paise is None


@pytest.mark.parametrize(
    "p",
    [
        Preference(diet="vegan"),
        Preference(mood="Spicy"),
        Preference(allergens=["soy"]),
        Preference(excluded_foods=["onion"]),
        Preference(term="dosa"),
        Preference(hunger="high"),
    ],
)
def test_unverified_or_incompatible(p: Preference) -> None:
    check = compare(data, body, Decision(preferences=p), start)
    assert check.status in ("alternative", "unknown") and check.additional_paise is None


def test_side_is_not_a_meal() -> None:
    gone = data.model_copy(
        update={
            "mess_items": [i for i in data.mess_items if i.name != "Rajma and rice"]
        }
    )
    assert compare(gone, body, decision, start).status == "unknown"


def test_personal_entry_dislikes_and_confirmation() -> None:
    entry = MenuEntry(
        window_id=w.id,
        name="Masala dosa",
        diet="vegan",
        checked=True,
        included=True,
        ingredients=["onion"],
        taste="spicy",
        portion="high",
    )
    local = body.model_copy(update={"entry": entry})
    result = Decision(preferences=Preference(mood="Spicy", hunger="high"))
    assert compare(data, local, result, start).status == "mess"
    local.memory = FoodMemory(disliked=["Onion"])
    assert "disliked" in compare(data, local, result, start).reason
    for field in ["checked", "included"]:
        local.entry = entry.model_copy(update={field: False})
        assert compare(data, local, result, start).status == "unknown"
    assert compare(data, body, decision, start).dish == "Rajma and rice"


def test_mess_api_validates_campus_and_prices() -> None:
    args = {
        "campus_id": str(campus),
        "window_id": str(w.id),
        "preferences": {"budget": 9000, "diet": "vegetarian"},
    }
    response = client.post(path, json=args)
    assert response.status_code == 200
    result = response.json()["data"]
    assert result["mess"]["window_id"] == str(w.id)
    prices = [m["quote"]["total_paise"] for m in result["matches"]]
    assert prices and prices == sorted(prices) and max(prices) <= 9000
    assert (
        client.post(path, json={**args, "window_id": str(uuid4())}).status_code == 404
    )
    assert (
        client.post(
            path,
            json={
                **args,
                "entry": {
                    "window_id": str(w.id),
                    "diet": "vegan",
                    "name": "A",
                    "checked": True,
                    "included": True,
                    "price": 1,
                },
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            path,
            json={
                **args,
                "entry": {
                    "window_id": str(data.mess_windows[0].id),
                    "diet": "vegan",
                    "name": "A",
                    "checked": True,
                    "included": True,
                },
            },
        ).status_code
        == 422
    )


def test_feedback_and_recent_history_change_rank() -> None:
    p = Preference()
    first = rank(data, available, [p], start, mode="single").matches[0]
    other = rank(data, available, [p], start, mode="single", recent_ids=[first.dish_id])
    assert first.dish_id != other.matches[0].dish_id
    negative = FoodMemory(feedback={first.dish_id: -1})
    assert (
        rank(data, available, [p], start, mode="single", memory=negative)
        .matches[0]
        .dish_id
        != first.dish_id
    )
    d = data.dishes[0]

    def component(memory: FoodMemory) -> float:
        return score((d,), p, 6125, 44, set(), memory=memory)[1]["preference"]

    assert component(FoodMemory()) == 0.5
    assert component(FoodMemory(feedback={d.id: 1})) == 0.7
    assert component(FoodMemory(cuisines={d.cuisine: 100})) == 0.75
    assert (
        component(
            FoodMemory(cuisines={d.cuisine: 0}, disliked=["idli"], feedback={d.id: -1})
        )
        == 0
    )
    fav = FoodMemory(feedback={data.dishes[9].id: 1})
    assert not rank(
        data, available, [Preference(diet="vegan", term="egg")], start, memory=fav
    ).matches


@pytest.mark.parametrize(
    "memory",
    [
        {"cuisines": {"A": 101}},
        {"feedback": {str(uuid4()): 2}},
        {"disliked": [""]},
        {"medical": True},
    ],
)
def test_invalid_memory(memory: dict[str, object]) -> None:
    assert (
        client.post(
            "/v1/recommendations", json={"campus_id": str(campus), "memory": memory}
        ).status_code
        == 422
    )
