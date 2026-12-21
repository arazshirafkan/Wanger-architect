from fastapi.testclient import TestClient
from pydantic import SecretStr

from wanger_architect.main import app, settings


@__import__("pytest").mark.parametrize("environment", ["staging", "production"])
def test_non_development_api_rejects_missing_or_invalid_proxy_secret(monkeypatch, environment) -> None:
    monkeypatch.setattr(settings, "app_env", environment)
    monkeypatch.setattr(settings, "pages_proxy_secret", SecretStr("p" * 48))

    with TestClient(app) as client:
        missing = client.get("/api/v1/auth/csrf")
        invalid = client.get("/api/v1/auth/csrf", headers={"X-Wanger-Proxy-Key": "wrong"})

    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "trusted_proxy_required"
    assert invalid.status_code == 403


@__import__("pytest").mark.parametrize("environment", ["staging", "production"])
def test_non_development_api_accepts_valid_proxy_secret(monkeypatch, environment) -> None:
    secret = "p" * 48
    monkeypatch.setattr(settings, "app_env", environment)
    monkeypatch.setattr(settings, "pages_proxy_secret", SecretStr(secret))

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/auth/csrf",
            headers={
                "X-Wanger-Proxy-Key": secret,
                "X-Wanger-Client-IP": "198.51.100.27",
            },
        )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "csrf_token_unavailable"
