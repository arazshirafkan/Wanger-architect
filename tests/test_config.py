import pytest
from pydantic import ValidationError

from wanger_architect.core.config import Settings


def _valid_file_settings() -> dict[str, str]:
    return {
        "file_storage_backend": "s3",
        "file_s3_endpoint": "https://storage.example.test",
        "file_s3_bucket": "wanger-test",
        "file_s3_access_key": "test-access-key",
        "file_s3_secret_key": "test-secret-key",
        "file_maintenance_secret": "f" * 48,
    }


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
            **_valid_file_settings(),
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
            **_valid_file_settings(),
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
            **_valid_file_settings(),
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
            **_valid_file_settings(),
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
            **_valid_file_settings(),
        pages_proxy_secret="p" * 48,
        database_url="postgresql+asyncpg://staging:password@db.example.test/app?ssl=require",
        redis_url="rediss://default:password@redis.example.test:6379",
        cors_origins=["https://staging.example.test"],
    )
    assert settings.pages_proxy_secret.get_secret_value() == "p" * 48



@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_rejects_plaintext_redis(app_env: str) -> None:
    with pytest.raises(ValidationError, match="REDIS_URL must use rediss"):
        Settings(
            app_env=app_env,
            app_secret_key="a" * 48,
            pages_proxy_secret="p" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            **_valid_file_settings(),
            database_url="postgresql+asyncpg://staging:password@db.example.test/app",
            redis_url="redis://redis.example.test:6379",
            cors_origins=["https://staging.example.test"],
        )


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_rejects_sync_database_url(app_env: str) -> None:
    with pytest.raises(ValidationError, match=r"DATABASE_URL must use postgresql\+asyncpg"):
        Settings(
            app_env=app_env,
            app_secret_key="a" * 48,
            pages_proxy_secret="p" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            **_valid_file_settings(),
            database_url="postgresql+psycopg://staging:password@db.example.test/app",
            redis_url="rediss://default:password@redis.example.test:6379",
            cors_origins=["https://staging.example.test"],
        )


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_rejects_insecure_cors_origin(app_env: str) -> None:
    with pytest.raises(ValidationError, match="exact HTTPS origins"):
        Settings(
            app_env=app_env,
            app_secret_key="a" * 48,
            pages_proxy_secret="p" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            **_valid_file_settings(),
            database_url="postgresql+asyncpg://staging:password@db.example.test/app",
            redis_url="rediss://default:password@redis.example.test:6379",
            cors_origins=["http://staging.example.test"],
        )


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_requires_distinct_app_and_proxy_secrets(app_env: str) -> None:
    with pytest.raises(ValidationError, match="must be different values"):
        Settings(
            app_env=app_env,
            app_secret_key="x" * 48,
            pages_proxy_secret="x" * 48,
            google_client_id="staging-client-id",
            telegram_bot_token="staging-bot-token",
            telegram_webhook_secret="t" * 32,
            telegram_mini_app_url="https://staging.example.test",
            **_valid_file_settings(),
            database_url="postgresql+asyncpg://staging:password@db.example.test/app",
            redis_url="rediss://default:password@redis.example.test:6379",
            cors_origins=["https://staging.example.test"],
        )



def _valid_staging_settings(app_env: str) -> dict[str, object]:
    return {
        "app_env": app_env,
        "app_secret_key": "a" * 48,
        "pages_proxy_secret": "p" * 48,
        "google_client_id": "staging-client-id",
        "telegram_bot_token": "staging-bot-token",
        "telegram_webhook_secret": "t" * 32,
        "telegram_mini_app_url": "https://staging.example.test",
        "database_url": "postgresql+asyncpg://staging:password@db.example.test/app?ssl=require",
        "redis_url": "rediss://default:password@redis.example.test:6379",
        "cors_origins": ["https://staging.example.test"],
        **_valid_file_settings(),
    }


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_requires_strong_file_maintenance_secret(app_env: str) -> None:
    settings = _valid_staging_settings(app_env)
    settings["file_maintenance_secret"] = "short"
    with pytest.raises(ValidationError, match="FILE_MAINTENANCE_SECRET"):
        Settings(**settings)


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_non_development_restricts_local_storage(app_env: str) -> None:
    settings = _valid_staging_settings(app_env)
    settings["file_storage_backend"] = "local"
    expected = (
        "STAGING_ALLOW_EPHEMERAL_FILE_STORAGE"
        if app_env == "staging"
        else "FILE_STORAGE_BACKEND must be s3"
    )
    with pytest.raises(ValidationError, match=expected):
        Settings(**settings)


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_file_maintenance_secret_must_differ_from_application_secrets(app_env: str) -> None:
    settings = _valid_staging_settings(app_env)
    settings["file_maintenance_secret"] = "a" * 48
    with pytest.raises(ValidationError, match="FILE_MAINTENANCE_SECRET must be unique"):
        Settings(**settings)


@pytest.mark.parametrize(
    "webhook",
    ["http://alerts.example.test/hook", "https://user:pass@alerts.example.test/hook"],
)
def test_error_alert_webhook_requires_safe_https_url(webhook: str) -> None:
    with pytest.raises(ValidationError, match="ERROR_ALERT_WEBHOOK_URL"):
        Settings(error_alert_webhook_url=webhook)



def test_staging_normalizes_provider_postgresql_url_to_asyncpg() -> None:
    settings = _valid_staging_settings("staging")
    settings["database_url"] = "postgresql://staging:password@db.example.test/app"
    configured = Settings(**settings)
    assert configured.database_url == (
        "postgresql+asyncpg://staging:password@db.example.test/app"
    )


def test_staging_allows_render_private_redis_only_with_explicit_opt_in() -> None:
    settings = _valid_staging_settings("staging")
    settings["redis_url"] = "redis://red-staging-cache:6379/0"
    settings["staging_allow_private_redis_url"] = True
    configured = Settings(**settings)
    assert configured.redis_url == "redis://red-staging-cache:6379/0"


def test_staging_rejects_non_render_plaintext_redis_even_with_opt_in() -> None:
    settings = _valid_staging_settings("staging")
    settings["redis_url"] = "redis://cache.example.test:6379/0"
    settings["staging_allow_private_redis_url"] = True
    with pytest.raises(ValidationError, match="Render private"):
        Settings(**settings)


def test_production_rejects_render_private_redis_even_with_opt_in() -> None:
    settings = _valid_staging_settings("production")
    settings["redis_url"] = "redis://red-production-cache:6379/0"
    settings["staging_allow_private_redis_url"] = True
    with pytest.raises(ValidationError, match="only allowed in staging"):
        Settings(**settings)


def test_staging_local_storage_requires_explicit_ephemeral_opt_in() -> None:
    settings = _valid_staging_settings("staging")
    settings["file_storage_backend"] = "local"
    with pytest.raises(ValidationError, match="STAGING_ALLOW_EPHEMERAL_FILE_STORAGE"):
        Settings(**settings)


def test_staging_allows_local_storage_only_with_explicit_ephemeral_opt_in() -> None:
    settings = _valid_staging_settings("staging")
    settings["file_storage_backend"] = "local"
    settings["staging_allow_ephemeral_file_storage"] = True
    configured = Settings(**settings)
    assert configured.file_storage_backend == "local"


def test_production_never_allows_ephemeral_local_storage() -> None:
    settings = _valid_staging_settings("production")
    settings["file_storage_backend"] = "local"
    settings["staging_allow_ephemeral_file_storage"] = True
    with pytest.raises(ValidationError, match="only allowed in staging"):
        Settings(**settings)


def test_staging_rejects_public_fqdn_even_with_render_redis_prefix() -> None:
    settings = _valid_staging_settings("staging")
    settings["redis_url"] = "redis://red-cache.example.test:6379/0"
    settings["staging_allow_private_redis_url"] = True
    with pytest.raises(ValidationError, match="Render private"):
        Settings(**settings)
