from fastapi.testclient import TestClient

from aimultitts.main import app


def test_health() -> None:
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "kitten-mini" in body["backends"]
