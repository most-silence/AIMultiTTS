from fastapi.testclient import TestClient

from aimultitts.main import app


def test_segment_endpoint() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/segment",
            json={"text": "林黛玉道：“你来了。”她笑了。", "max_chars": 160},
        )
    assert response.status_code == 200
    items = response.json()["items"]
    assert any(item["kind"] == "dialogue" for item in items)
    assert any(item["speaker_hint"] == "林黛玉" for item in items)


def test_character_confirm_and_list() -> None:
    with TestClient(app) as client:
        created = client.post(
            "/api/characters",
            json={
                "project_id": "api-project",
                "canonical_name": "贾宝玉",
                "alias": "宝玉",
                "profile": {"gender": "male"},
            },
        )
        assert created.status_code == 200
        character_id = created.json()["id"]

        confirmed = client.post(
            f"/api/characters/{character_id}/confirm",
            json={"voice_id": "narrator_default"},
        )
        assert confirmed.status_code == 200
        assert confirmed.json()["locked"] is True

        listed = client.get("/api/characters", params={"project_id": "api-project"})
        assert listed.status_code == 200
        assert any(item["id"] == character_id for item in listed.json()["items"])
