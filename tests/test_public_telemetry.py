from fastapi.testclient import TestClient

from wanger_architect.api import routes
from wanger_architect.main import app


def test_public_telemetry_accepts_allowlisted_aggregate_event(monkeypatch) -> None:
    captured: list[tuple[str, str]] = []

    async def record(event: str, day: str) -> int:
        captured.append((event, day))
        return 1

    monkeypatch.setattr(routes, "record_public_event", record)
    with TestClient(app) as client:
        response = client.post("/api/v1/telemetry/events", json={"event": "calculators_open"})

    assert response.status_code == 202
    assert response.json() == {"accepted": True}
    assert len(captured) == 1
    assert captured[0][0] == "calculators_open"
    assert len(captured[0][1]) == 10


def test_public_telemetry_rejects_unknown_events_and_extra_fields() -> None:
    with TestClient(app) as client:
        unknown = client.post("/api/v1/telemetry/events", json={"event": "user_email"})
        extra = client.post(
            "/api/v1/telemetry/events",
            json={"event": "workspace_open", "user_id": "not-allowed"},
        )

    assert unknown.status_code == 422
    assert extra.status_code == 422
