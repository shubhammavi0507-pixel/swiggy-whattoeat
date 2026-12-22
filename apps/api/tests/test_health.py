from uuid import UUID

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_live() -> None:
    response = client.get("/v1/health/live")
    assert response.status_code == 200
    body = response.json()
    assert body["data"] == {"status": "ok"}
    assert body["demo_data"] and body["simulated"]
    assert UUID(body["request_id"]) != UUID(
        client.get("/v1/health/live").json()["request_id"]
    )


def test_wrong_method() -> None:
    response = client.post("/v1/health/live")
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert response.json()["error"]["code"] == "HTTP_ERROR"
