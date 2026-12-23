import hashlib
import hmac
import json
import time
import uuid
from collections.abc import AsyncIterator
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import select

from wanger_architect.core.database import get_session
from wanger_architect.main import app
from wanger_architect.users.google import GoogleIdentity
from wanger_architect.users.models import AuthIdentity, RefreshToken, User, UserSession


SIMULATED_BOT_TOKEN = "simulated-telegram-bot-token"


def signed_telegram_init_data(telegram_id: int) -> str:
    values = {
        "auth_date": str(int(time.time())),
        "user": json.dumps(
            {"id": telegram_id, "first_name": "Simulated User"},
            separators=(",", ":"),
        ),
    }
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret_key = hmac.new(
        b"WebAppData", SIMULATED_BOT_TOKEN.encode(), hashlib.sha256
    ).digest()
    values["hash"] = hmac.new(
        secret_key, check_string.encode(), hashlib.sha256
    ).hexdigest()
    return urlencode(values)


@pytest.fixture
def simulated_auth(monkeypatch: pytest.MonkeyPatch):
    """Run the real auth routes against deterministic in-memory provider/database fakes."""
    user = User(
        id=uuid.uuid4(),
        email="simulated-user@example.test",
        display_name="Simulated User",
        preferred_language="en",
        role="user",
        status="active",
    )
    session = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock())
    login = AsyncMock(return_value=(user, "simulated-access-token", 900))
    issue_refresh = AsyncMock(return_value=("simulated-refresh-token", 86400))
    issued_nonces: set[str] = set()
    nonce_counter = 0

    async def issue_nonce() -> str:
        nonlocal nonce_counter
        nonce_counter += 1
        nonce = f"simulated-google-nonce-{nonce_counter:032d}"
        issued_nonces.add(nonce)
        return nonce

    async def consume_nonce(nonce: str) -> bool:
        if nonce not in issued_nonces:
            return False
        issued_nonces.remove(nonce)
        return True

    async def allow_rate_limit(*_args, **_kwargs) -> None:
        return None

    def verify_google(token: str, nonce: str) -> GoogleIdentity:
        assert token == "simulated-google-id-token"
        assert len(nonce) >= 32
        return GoogleIdentity(
            subject="simulated-google-subject",
            email="simulated-user@example.test",
            display_name="Simulated User",
        )

    async def override_session() -> AsyncIterator[SimpleNamespace]:
        yield session

    monkeypatch.setattr(
        "wanger_architect.users.routes.get_settings",
        lambda: SimpleNamespace(app_env="staging"),
    )
    monkeypatch.setattr("wanger_architect.users.routes.enforce_rate_limit", allow_rate_limit)
    monkeypatch.setattr("wanger_architect.users.routes.issue_google_nonce", issue_nonce)
    monkeypatch.setattr("wanger_architect.users.routes.consume_google_nonce", consume_nonce)
    monkeypatch.setattr("wanger_architect.users.routes.verify_google_id_token", verify_google)
    monkeypatch.setattr("wanger_architect.users.routes.login_with_google", login)
    monkeypatch.setattr("wanger_architect.users.routes.issue_refresh_token", issue_refresh)
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: SimpleNamespace(
            telegram_bot_token=SecretStr(SIMULATED_BOT_TOKEN),
            telegram_init_data_max_age_seconds=300,
        ),
    )
    app.dependency_overrides[get_session] = override_session

    try:
        with TestClient(app) as client:
            yield client, user, login, session
    finally:
        app.dependency_overrides.clear()


def test_simulated_google_browser_login_issues_secure_cookies_and_single_use_nonce(
    simulated_auth,
) -> None:
    client, user, login, session = simulated_auth
    challenge = client.post("/api/v1/auth/google/challenge")
    assert challenge.status_code == 200
    nonce = challenge.json()["nonce"]

    response = client.post(
        "/api/v1/auth/google",
        json={
            "id_token": "simulated-google-id-token",
            "nonce": nonce,
            "channel": "browser",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"] == "simulated-access-token"
    assert body["refresh_token"] is None
    assert body["user"]["id"] == str(user.id)
    cookies = response.headers.get_list("set-cookie")
    refresh_cookie = next(item for item in cookies if item.startswith("wanger_refresh="))
    csrf_cookie = next(item for item in cookies if item.startswith("wanger_csrf="))
    assert "HttpOnly" in refresh_cookie
    assert "Secure" in refresh_cookie
    assert "SameSite=lax" in refresh_cookie
    assert "Path=/api/v1/auth/refresh" in refresh_cookie
    assert "HttpOnly" not in csrf_cookie
    assert "Secure" in csrf_cookie
    assert "SameSite=strict" in csrf_cookie
    assert "Path=/api/v1/auth" in csrf_cookie
    login.assert_awaited_once()
    session.commit.assert_awaited_once()
    session.refresh.assert_awaited_once_with(user)

    replay = client.post(
        "/api/v1/auth/google",
        json={
            "id_token": "simulated-google-id-token",
            "nonce": nonce,
            "channel": "browser",
        },
    )
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "invalid_google_nonce"
    login.assert_awaited_once()


def test_simulated_telegram_mini_app_requires_both_google_and_signed_telegram_proofs(
    simulated_auth,
) -> None:
    client, user, login, _session = simulated_auth
    browser_challenge = client.post("/api/v1/auth/google/challenge")
    assert browser_challenge.status_code == 200
    browser_login = client.post(
        "/api/v1/auth/google",
        json={
            "id_token": "simulated-google-id-token",
            "nonce": browser_challenge.json()["nonce"],
            "channel": "browser",
        },
    )
    assert browser_login.status_code == 200

    telegram_challenge = client.post("/api/v1/auth/google/challenge")
    assert telegram_challenge.status_code == 200
    response = client.post(
        "/api/v1/auth/google",
        json={
            "id_token": "simulated-google-id-token",
            "nonce": telegram_challenge.json()["nonce"],
            "channel": "telegram_mini_app",
            "init_data": signed_telegram_init_data(987654321),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"] == "simulated-access-token"
    assert body["refresh_token"] == "simulated-refresh-token"
    assert body["csrf_token"] is None
    assert body["user"]["id"] == browser_login.json()["user"]["id"] == str(user.id)
    assert login.await_count == 2
    assert login.await_args.kwargs["telegram_id"] == "987654321"
    assert login.await_args.args[2] == "telegram_mini_app"


def test_simulated_telegram_login_rejects_tampered_init_data_without_creating_account(
    simulated_auth,
) -> None:
    client, _user, login, _session = simulated_auth
    challenge = client.post("/api/v1/auth/google/challenge")
    assert challenge.status_code == 200
    init_data = signed_telegram_init_data(987654321) + "&tampered=1"

    response = client.post(
        "/api/v1/auth/google",
        json={
            "id_token": "simulated-google-id-token",
            "nonce": challenge.json()["nonce"],
            "channel": "telegram_mini_app",
            "init_data": init_data,
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_telegram_init_data"
    login.assert_not_awaited()


def test_simulated_telegram_login_rejects_missing_init_data_before_authentication(
    simulated_auth,
) -> None:
    client, _user, login, _session = simulated_auth
    challenge = client.post("/api/v1/auth/google/challenge")
    assert challenge.status_code == 200

    response = client.post(
        "/api/v1/auth/google",
        json={
            "id_token": "simulated-google-id-token",
            "nonce": challenge.json()["nonce"],
            "channel": "telegram_mini_app",
        },
    )

    assert response.status_code == 422
    login.assert_not_awaited()



@pytest.mark.asyncio
async def test_simulated_provider_login_persists_google_and_telegram_on_same_database_account(
    db_session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Use the CI PostgreSQL database while replacing only external provider proofs."""
    issued_nonces: set[str] = set()
    nonce_counter = 0

    async def issue_nonce() -> str:
        nonlocal nonce_counter
        nonce_counter += 1
        nonce = f"db-simulated-google-nonce-{nonce_counter:032d}"
        issued_nonces.add(nonce)
        return nonce

    async def consume_nonce(nonce: str) -> bool:
        if nonce not in issued_nonces:
            return False
        issued_nonces.remove(nonce)
        return True

    async def allow_rate_limit(*_args, **_kwargs) -> None:
        return None

    def verify_google(token: str, nonce: str) -> GoogleIdentity:
        assert token == "simulated-google-id-token"
        assert len(nonce) >= 32
        return GoogleIdentity(
            subject="db-simulated-google-subject",
            email="db-simulated-user@example.test",
            display_name="Database Simulated User",
        )

    async def override_session():
        yield db_session

    monkeypatch.setattr(
        "wanger_architect.users.routes.get_settings",
        lambda: SimpleNamespace(app_env="staging"),
    )
    monkeypatch.setattr("wanger_architect.users.routes.enforce_rate_limit", allow_rate_limit)
    monkeypatch.setattr("wanger_architect.users.routes.issue_google_nonce", issue_nonce)
    monkeypatch.setattr("wanger_architect.users.routes.consume_google_nonce", consume_nonce)
    monkeypatch.setattr("wanger_architect.users.routes.verify_google_id_token", verify_google)
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: SimpleNamespace(
            telegram_bot_token=SecretStr(SIMULATED_BOT_TOKEN),
            telegram_init_data_max_age_seconds=300,
        ),
    )
    app.dependency_overrides[get_session] = override_session

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://simulated.test"
        ) as client:
            browser_challenge = await client.post("/api/v1/auth/google/challenge")
            assert browser_challenge.status_code == 200
            browser_login = await client.post(
                "/api/v1/auth/google",
                json={
                    "id_token": "simulated-google-id-token",
                    "nonce": browser_challenge.json()["nonce"],
                    "channel": "browser",
                },
            )
            assert browser_login.status_code == 200

            telegram_challenge = await client.post("/api/v1/auth/google/challenge")
            assert telegram_challenge.status_code == 200
            telegram_login = await client.post(
                "/api/v1/auth/google",
                json={
                    "id_token": "simulated-google-id-token",
                    "nonce": telegram_challenge.json()["nonce"],
                    "channel": "telegram_mini_app",
                    "init_data": signed_telegram_init_data(987654322),
                },
            )
            assert telegram_login.status_code == 200
    finally:
        app.dependency_overrides.clear()

    browser_user_id = browser_login.json()["user"]["id"]
    assert telegram_login.json()["user"]["id"] == browser_user_id
    assert browser_login.json()["refresh_token"] is None
    assert telegram_login.json()["refresh_token"]

    google_identity = await db_session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "google",
            AuthIdentity.external_id == "db-simulated-google-subject",
        )
    )
    telegram_identity = await db_session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "telegram",
            AuthIdentity.external_id == "987654322",
        )
    )
    assert google_identity is not None
    assert telegram_identity is not None
    assert google_identity.user_id == telegram_identity.user_id
    assert str(google_identity.user_id) == browser_user_id

    sessions = await db_session.scalars(
        select(UserSession).where(UserSession.user_id == google_identity.user_id)
    )
    refresh_tokens = await db_session.scalars(
        select(RefreshToken).where(RefreshToken.user_id == google_identity.user_id)
    )
    assert len(sessions.all()) == 2
    assert len(refresh_tokens.all()) == 2
