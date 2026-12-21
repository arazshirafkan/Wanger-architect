from fastapi.testclient import TestClient

from wanger_architect.main import app


def test_protected_account_endpoint_rejects_anonymous_access() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_browser_refresh_requires_double_submit_csrf() -> None:
    with TestClient(app) as client:
        client.cookies.set("wanger_refresh", "r" * 64, path="/api/v1/auth/refresh")
        client.cookies.set("wanger_csrf", "csrf-value", path="/api/v1/auth")
        response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_validation_failed"
