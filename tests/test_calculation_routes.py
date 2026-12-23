from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi.testclient import TestClient

from wanger_architect.main import app
from wanger_architect.users.dependencies import current_user


def authenticated_user():
    return SimpleNamespace(id=uuid4())


def test_calculation_api_requires_a_wanger_session() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/calculations/area.rectangle",
            json={"inputs": {"width": 2, "height": 3}},
        )
    assert response.status_code == 401


def test_calculation_request_rejects_unknown_top_level_fields(
    monkeypatch,
) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=True),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}, "debug": True},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 422


def test_invalid_calculation_values_return_422_not_internal_error(
    monkeypatch,
) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=True),
    )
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


def test_calculation_api_enforces_per_user_rate_limit(monkeypatch) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=False),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "calculation_rate_limit_exceeded"


def test_calculation_api_fails_closed_when_rate_limiter_is_unavailable(
    monkeypatch,
) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(side_effect=RuntimeError("redis unavailable")),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "calculation_temporarily_unavailable"
