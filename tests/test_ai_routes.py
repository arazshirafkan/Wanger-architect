from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from wanger_architect.core.config import Settings
from wanger_architect.main import app
from wanger_architect.users.dependencies import current_user


def authenticated_user():
    return SimpleNamespace(id=uuid4())


def test_ai_api_requires_authentication() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/ai/completions",
            json={"prompt": "Explain passive design.", "consent_to_external_processing": True},
        )
    assert response.status_code == 401


def test_ai_api_requires_explicit_external_processing_consent(monkeypatch) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.ai.routes.get_settings",
        lambda: Settings(ai_enabled=True, ai_api_key="secret", ai_model="model"),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/completions",
                json={"prompt": "Explain passive design.", "consent_to_external_processing": False},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "ai_consent_required"


def test_ai_api_fails_explicitly_when_not_configured() -> None:
    app.dependency_overrides[current_user] = authenticated_user
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/completions",
                json={"prompt": "Explain passive design.", "consent_to_external_processing": True},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ai_unavailable"


def test_ai_api_rejects_unknown_request_fields() -> None:
    app.dependency_overrides[current_user] = authenticated_user
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/completions",
                json={
                    "prompt": "Explain passive design.",
                    "consent_to_external_processing": True,
                    "project_id": "unapproved-context",
                },
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 422


def test_ai_enabled_requires_budget_and_token_prices() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(ai_enabled=True, ai_api_key="secret", ai_model="model")
