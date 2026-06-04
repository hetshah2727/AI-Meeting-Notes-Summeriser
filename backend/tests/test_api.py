from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "ok"


def test_meeting_endpoint_returns_payload() -> None:
    response = client.post(
        "/meeting",
        json={
            "transcript": "The team decided to move deployment to AWS. John will finish frontend by Friday.",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["summary"]
    assert data["action_items"]
    assert data["follow_up_email"]["subject"] == "Meeting Follow-Up"

