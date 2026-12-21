from fastapi.testclient import TestClient

from wanger_architect.main import app


def test_csrf_bootstrap_returns_cookie_value_without_caching() -> None:
    token = "test-csrf-token"
    response = TestClient(app).get("/api/v1/auth/csrf", cookies={"wanger_csrf": token})

    assert response.status_code == 200
    assert response.json() == {"csrf_token": token}
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"


def test_csrf_bootstrap_rejects_missing_cookie() -> None:
    response = TestClient(app).get("/api/v1/auth/csrf")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "csrf_token_unavailable"
