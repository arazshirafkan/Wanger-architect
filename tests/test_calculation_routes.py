from fastapi.testclient import TestClient

from wanger_architect.main import app
from wanger_architect.users.dependencies import current_user


def test_calculation_api_requires_a_wanger_session() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/calculations/area.rectangle",
            json={"inputs": {"width": 2, "height": 3}},
        )
    assert response.status_code == 401


def test_calculation_request_rejects_unknown_top_level_fields() -> None:
    app.dependency_overrides[current_user] = lambda: object()
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}, "debug": True},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 422


def test_invalid_calculation_values_return_422_not_internal_error() -> None:
    app.dependency_overrides[current_user] = lambda: object()
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": [], "height": 3}},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_calculation_input"
