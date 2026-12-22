from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from wanger_architect.ai.routes import _require_maintenance_key, require_ai_admin
from wanger_architect.ai.schemas import AIUsageReconciliationRequest
from wanger_architect.core.config import Settings
from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.main import app
from wanger_architect.users.dependencies import current_user


def authenticated_user():
    return SimpleNamespace(id=uuid4())


async def no_database_session():
    yield None


def test_ai_api_requires_authentication() -> None:
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/completions",
                json={"prompt": "Explain passive design.", "consent_to_external_processing": True},
            )
    finally:
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 401


def test_ai_api_requires_explicit_external_processing_consent(monkeypatch) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    app.dependency_overrides[get_session] = no_database_session
    monkeypatch.setattr("wanger_architect.ai.routes.get_settings", Settings)
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/completions",
                json={"prompt": "Explain passive design.", "consent_to_external_processing": False},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "ai_consent_required"


def test_ai_api_fails_explicitly_when_not_configured() -> None:
    app.dependency_overrides[current_user] = authenticated_user
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/completions",
                json={"prompt": "Explain passive design.", "consent_to_external_processing": True},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ai_unavailable"


def test_ai_api_rejects_unknown_request_fields() -> None:
    app.dependency_overrides[current_user] = authenticated_user
    app.dependency_overrides[get_session] = no_database_session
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
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 422


def test_ai_usage_admin_guard_rejects_regular_and_inactive_users() -> None:
    with pytest.raises(ApplicationError) as regular:
        require_ai_admin(SimpleNamespace(role="user", status="active"))
    assert regular.value.status_code == 403

    with pytest.raises(ApplicationError) as inactive:
        require_ai_admin(SimpleNamespace(role="admin", status="disabled"))
    assert inactive.value.status_code == 403


def test_ai_unknown_usage_endpoint_requires_admin() -> None:
    app.dependency_overrides[current_user] = lambda: SimpleNamespace(
        id=uuid4(), role="user", status="active"
    )
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/ai/admin/usage/unknown")
    finally:
        app.dependency_overrides.pop(current_user, None)
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "admin_required"


def test_ai_unknown_usage_endpoint_rejects_anonymous_access() -> None:
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/ai/admin/usage/unknown")
    finally:
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 401


def test_saved_conversation_requires_separate_history_consent() -> None:
    app.dependency_overrides[current_user] = authenticated_user
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/conversations",
                json={
                    "prompt": "Explain passive solar design.",
                    "consent_to_external_processing": True,
                    "save_history": False,
                },
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "ai_history_consent_required"


def test_saved_conversation_requires_external_processing_consent() -> None:
    app.dependency_overrides[current_user] = authenticated_user
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/ai/conversations",
                json={
                    "prompt": "Explain passive solar design.",
                    "consent_to_external_processing": False,
                    "save_history": True,
                },
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "ai_consent_required"


def test_expired_conversation_cleanup_endpoint_requires_admin() -> None:
    app.dependency_overrides[current_user] = lambda: SimpleNamespace(
        id=uuid4(), role="user", status="active"
    )
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            response = client.delete("/api/v1/ai/admin/conversations/expired")
    finally:
        app.dependency_overrides.pop(current_user, None)
        app.dependency_overrides.pop(get_session, None)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "admin_required"



def test_ai_maintenance_key_fails_closed_when_unconfigured() -> None:
    with pytest.raises(ApplicationError) as error:
        _require_maintenance_key(Settings(), "x" * 40)
    assert error.value.status_code == 403
    assert error.value.code == "ai_maintenance_unauthorized"


def test_ai_maintenance_key_requires_exact_secret() -> None:
    settings = Settings(ai_maintenance_token="m" * 40)
    _require_maintenance_key(settings, "m" * 40)

    with pytest.raises(ApplicationError) as error:
        _require_maintenance_key(settings, "m" * 39 + "n")
    assert error.value.status_code == 403


def test_scheduled_ai_cleanup_rejects_missing_or_invalid_key_before_database_access() -> None:
    app.dependency_overrides[get_session] = no_database_session
    try:
        with TestClient(app) as client:
            missing = client.post("/api/v1/ai/maintenance/conversations/expired")
            invalid = client.post(
                "/api/v1/ai/maintenance/conversations/expired",
                headers={"X-Wanger-AI-Maintenance-Key": "not-a-valid-secret"},
            )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert missing.status_code == 403
    assert invalid.status_code == 403
    assert missing.json()["error"]["code"] == "ai_maintenance_unauthorized"



def test_usage_reconciliation_requires_a_non_secret_evidence_reference() -> None:
    valid = AIUsageReconciliationRequest(
        input_tokens=100,
        output_tokens=50,
        evidence_reference="provider-invoice-2026-12",
    )
    assert valid.evidence_reference == "provider-invoice-2026-12"

    with pytest.raises(ValueError):
        AIUsageReconciliationRequest(
            input_tokens=100,
            output_tokens=50,
            evidence_reference="secret with spaces",
        )
