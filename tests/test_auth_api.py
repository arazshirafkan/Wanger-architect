from fastapi.testclient import TestClient

from wanger_architect.main import app


def test_protected_account_endpoint_rejects_anonymous_access() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"
