from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from wanger_architect.core.errors import ApplicationError
from wanger_architect.main import app
from wanger_architect.users.admin_routes import require_admin


def test_admin_audit_endpoint_rejects_anonymous_access() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/admin/audit-events")
    assert response.status_code == 401


def test_admin_guard_rejects_regular_and_inactive_accounts() -> None:
    with pytest.raises(ApplicationError) as regular:
        require_admin(SimpleNamespace(role="user", status="active"))
    assert regular.value.status_code == 403

    with pytest.raises(ApplicationError) as inactive:
        require_admin(SimpleNamespace(role="admin", status="disabled"))
    assert inactive.value.status_code == 403


def test_admin_guard_accepts_active_admin() -> None:
    require_admin(SimpleNamespace(role="admin", status="active"))
