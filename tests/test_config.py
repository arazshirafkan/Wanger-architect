import pytest
from pydantic import ValidationError

from wanger_architect.core.config import Settings


def test_cors_origins_accept_comma_separated_environment_value() -> None:
    settings = Settings(cors_origins="https://example.com, https://app.example.com")
    assert settings.cors_origins == ["https://example.com", "https://app.example.com"]


def test_production_requires_non_default_secret() -> None:
    with pytest.raises(ValidationError, match="APP_SECRET_KEY"):
        Settings(
            app_env="production",
            pages_proxy_secret="p" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
        )


def test_production_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError, match="Wildcard CORS"):
        Settings(
            app_env="production",
            app_secret_key="a" * 48,
            pages_proxy_secret="p" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            cors_origins=["*"],
        )


def test_staging_requires_a_strong_pages_proxy_secret() -> None:
    with pytest.raises(ValidationError, match="PAGES_PROXY_SECRET"):
        Settings(
            app_env="staging",
            app_secret_key="a" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            pages_proxy_secret="short",
        )



@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_requires_strong_pages_proxy_secret(app_env: str) -> None:
    with pytest.raises(ValidationError, match="PAGES_PROXY_SECRET"):
        Settings(
            app_env=app_env,
            app_secret_key="a" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            pages_proxy_secret="short",
        )


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_accepts_strong_pages_proxy_secret(app_env: str) -> None:
    settings = Settings(
        app_env=app_env,
        app_secret_key="a" * 48,
        google_client_id="staging-client-id",
        telegram_bot_token="staging-bot-token",
        telegram_webhook_secret="t" * 32,
        telegram_mini_app_url="https://staging.example.test",
        pages_proxy_secret="p" * 48,
    )
    assert settings.pages_proxy_secret.get_secret_value() == "p" * 48
