from collections.abc import AsyncIterator
import uuid
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from wanger_architect.main import app
from wanger_architect.users.models import User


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


def test_browser_refresh_rotates_cookie_and_returns_no_refresh_token(monkeypatch) -> None:
    user = User(
        id=uuid.uuid4(),
        email="browser@example.test",
        display_name="Browser User",
        preferred_language="en",
        role="user",
        status="active",
    )
    rotate = AsyncMock(return_value=(user, "new-access-token", "new-refresh-token", 900, 86400))
    monkeypatch.setattr("wanger_architect.users.routes.rotate_refresh_token", rotate)
    monkeypatch.setattr(
        "wanger_architect.users.routes.get_settings",
        lambda: type("SettingsStub", (), {"app_env": "production"})(),
    )

    with TestClient(app) as client:
        client.cookies.set("wanger_refresh", "old-refresh-token", path="/api/v1/auth/refresh")
        client.cookies.set("wanger_csrf", "csrf-proof", path="/api/v1/auth")
        response = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": "csrf-proof"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"] == "new-access-token"
    assert response.json()["refresh_token"] is None
    rotate.assert_awaited_once()
    assert rotate.await_args.kwargs["expected_channel"] == "browser"
    cookies = response.headers.get_list("set-cookie")
    refresh_cookie = next(cookie for cookie in cookies if cookie.startswith("wanger_refresh="))
    csrf_cookie = next(cookie for cookie in cookies if cookie.startswith("wanger_csrf="))
    assert "HttpOnly" in refresh_cookie
    assert "Secure" in refresh_cookie
    assert "SameSite=lax" in refresh_cookie
    assert "Path=/api/v1/auth/refresh" in refresh_cookie
    assert "HttpOnly" not in csrf_cookie
    assert "Secure" in csrf_cookie
    assert "SameSite=strict" in csrf_cookie
    assert "Path=/api/v1/auth" in csrf_cookie

def test_browser_refresh_rejects_mismatched_csrf_without_rotating_token(monkeypatch) -> None:
    rotate = AsyncMock()
    monkeypatch.setattr("wanger_architect.users.routes.rotate_refresh_token", rotate)

    with TestClient(app) as client:
        client.cookies.set("wanger_refresh", "r" * 64, path="/api/v1/auth/refresh")
        client.cookies.set("wanger_csrf", "expected-csrf-proof", path="/api/v1/auth")
        response = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": "attacker-controlled-value"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_validation_failed"
    rotate.assert_not_awaited()


def test_account_deletion_endpoint_requires_authentication() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/delete-account",
            json={"confirmation": "DELETE MY ACCOUNT"},
        )

    assert response.status_code == 401


def test_account_deletion_rejects_invalid_confirmation_without_deleting(monkeypatch) -> None:
    from wanger_architect.users.dependencies import current_user
    delete = AsyncMock()
    monkeypatch.setattr("wanger_architect.users.routes.delete_account", delete)
    app.dependency_overrides[current_user] = lambda: User(
        id=uuid.uuid4(),
        email="delete@example.test",
        display_name="Delete User",
        preferred_language="en",
        role="user",
        status="active",
    )

    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/delete-account",
                json={"confirmation": "delete"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422
    delete.assert_not_awaited()


def test_account_deletion_revokes_account_and_clears_browser_cookies(monkeypatch) -> None:
    from wanger_architect.core.database import get_session
    from wanger_architect.users.dependencies import current_user

    user = User(
        id=uuid.uuid4(),
        email="delete@example.test",
        display_name="Delete User",
        preferred_language="en",
        role="user",
        status="active",
    )
    delete = AsyncMock()
    monkeypatch.setattr("wanger_architect.users.routes.delete_account", delete)
    app.dependency_overrides[current_user] = lambda: user

    async def override_session() -> AsyncIterator[object]:
        yield object()

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as client:
            client.cookies.set("wanger_refresh", "refresh-token", path="/api/v1/auth/refresh")
            client.cookies.set("wanger_csrf", "csrf-token", path="/api/v1/auth")
            response = client.post(
                "/api/v1/auth/delete-account",
                json={"confirmation": "DELETE MY ACCOUNT"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 204
    delete.assert_awaited_once()
    assert delete.await_args.args[1] is user
    set_cookies = response.headers.get_list("set-cookie")
    assert any(
        cookie.startswith("wanger_refresh=") and "Max-Age=0" in cookie
        for cookie in set_cookies
    )
    assert any(
        cookie.startswith("wanger_csrf=") and "Max-Age=0" in cookie
        for cookie in set_cookies
    )
