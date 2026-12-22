from app.catalogue.fixtures import fixtures
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)
data = fixtures()
campus = str(data.campuses[0].id)


def test_demo_basket() -> None:
    line = {"id": str(data.dishes[0].id), "quantity": 2}
    response = client.post(
        "/v1/demo/quote", json={"campus_id": campus, "lines": [line]}
    )
    q = response.json()["data"]
    assert (
        q["subtotal_paise"] == 9000
        and q["discount_paise"] == 1000
        and q["total_paise"] == 10100
    )
    for bad in [
        [line, line],
        [line, {"id": str(data.dishes[10].id), "quantity": 1}],
        [{**line, "quantity": -1}],
        [{**line, "price": 1}],
    ]:
        assert (
            client.post(
                "/v1/demo/quote", json={"campus_id": campus, "lines": bad}
            ).status_code
            == 422
        )


def test_matches_and_consensus() -> None:
    p = {
        "diet": "vegetarian",
        "budget": 12000,
        "minutes": 25,
        "term": "dosa",
        "mood": "Spicy",
    }
    results = client.post(
        "/v1/demo/matches", json={"campus_id": campus, "people": [p]}
    ).json()["data"]
    assert results and all(
        sum(m["points"].values()) == m["score"] and m["quote"]["total_paise"] <= 12000
        for m in results
    )
    for count in [2, 3, 6]:
        m = client.post(
            "/v1/demo/matches", json={"campus_id": campus, "people": [p] * count}
        ).json()["data"][0]
        assert (
            sum(m["shares"]) == m["quote"]["total_paise"] and max(m["shares"]) <= 12000
        )
    assert (
        client.post(
            "/v1/demo/matches",
            json={"campus_id": campus, "people": [p, {"diet": "non-vegetarian"}]},
        ).json()["data"]
        == []
    )
