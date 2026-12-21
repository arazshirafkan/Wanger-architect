from fastapi.testclient import TestClient

from wanger_architect.main import app


def test_calculation_api_requires_a_wanger_session() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/calculations/area.rectangle",
            json={"inputs": {"width": 2, "height": 3}},
        )
    assert response.status_code == 401


def test_calculation_request_rejects_unknown_top_level_fields() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/calculations/area.rectangle",
            json={"inputs": {"width": 2, "height": 3}, "debug": True},
        )
    assert response.status_code == 422
