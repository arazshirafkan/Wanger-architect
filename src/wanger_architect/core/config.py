from decimal import Decimal
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "Wanger Architect"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    error_alert_webhook_url: SecretStr = SecretStr("")
    error_alert_min_interval_seconds: int = 300
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    database_url: str = "postgresql+asyncpg://wanger:wanger@localhost:5432/wanger_architect"
    redis_url: str = "redis://localhost:6379/0"
    app_secret_key: SecretStr = SecretStr("development-only-change-me")
    pages_proxy_secret: SecretStr = SecretStr("")
    google_client_id: str = ""
    telegram_bot_token: SecretStr = SecretStr("")
    telegram_webhook_secret: SecretStr = SecretStr("")
    telegram_mini_app_url: str = ""
    admin_google_subs: list[str] = Field(default_factory=list)
    session_ttl_seconds: int = 900
    refresh_ttl_seconds: int = 2592000
    telegram_init_data_max_age_seconds: int = 300
    file_storage_backend: Literal["local", "s3"] = "local"
    staging_allow_ephemeral_file_storage: bool = False
    staging_allow_private_redis_url: bool = False
    file_local_directory: str = ".wanger-files"
    file_s3_endpoint: str = ""
    file_s3_bucket: str = ""
    file_s3_region: str = "auto"
    file_s3_access_key: SecretStr = SecretStr("")
    file_s3_secret_key: SecretStr = SecretStr("")
    file_maintenance_secret: SecretStr = SecretStr("")
    ai_enabled: bool = False
    ai_provider: Literal[
        "openai_compatible", "openrouter", "groq", "deepseek", "together", "fireworks"
    ] = "openai_compatible"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: SecretStr = SecretStr("")
    ai_maintenance_token: SecretStr = SecretStr("")
    ai_model: str = ""
    ai_model_allowlist: str = ""
    ai_model_pricing_json: str = "{}"
    ai_vision_models: str = ""
    ai_plan_overrides_json: str = "{}"
    ai_timeout_seconds: int = 20
    ai_max_output_tokens: int = 4096
    ai_requests_per_minute: int = 30
    ai_monthly_requests_per_user: int = 5000
    ai_conversation_retention_days: int = 30
    ai_monthly_budget_usd: Decimal = Decimal("0")
    ai_input_price_per_million: Decimal | None = None
    ai_output_price_per_million: Decimal | None = None

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("admin_google_subs", mode="before")
    @classmethod
    def parse_admin_google_subs(cls, value: object) -> object:
        if isinstance(value, str):
            return [subject.strip() for subject in value.split(",") if subject.strip()]
        return value

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        if self.staging_allow_ephemeral_file_storage and self.app_env != "staging":
            raise ValueError("STAGING_ALLOW_EPHEMERAL_FILE_STORAGE is only allowed in staging")
        if self.staging_allow_private_redis_url and self.app_env != "staging":
            raise ValueError("STAGING_ALLOW_PRIVATE_REDIS_URL is only allowed in staging")
        if not 60 <= self.error_alert_min_interval_seconds <= 3600:
            raise ValueError("ERROR_ALERT_MIN_INTERVAL_SECONDS must be between 60 and 3600")
        error_alert_webhook = self.error_alert_webhook_url.get_secret_value()
        if error_alert_webhook:
            alert_url = urlsplit(error_alert_webhook)
            if (
                alert_url.scheme != "https"
                or not alert_url.hostname
                or alert_url.username
                or alert_url.password
            ):
                raise ValueError("ERROR_ALERT_WEBHOOK_URL must be an HTTPS URL without credentials")
        if not 300 <= self.session_ttl_seconds <= 3600:
            raise ValueError("SESSION_TTL_SECONDS must be between 300 and 3600")
        if not 86400 <= self.refresh_ttl_seconds <= 7_776_000:
            raise ValueError("REFRESH_TTL_SECONDS must be between 86400 and 7776000")
        if not 60 <= self.telegram_init_data_max_age_seconds <= 3600:
            raise ValueError("TELEGRAM_INIT_DATA_MAX_AGE_SECONDS must be between 60 and 3600")
        if not 5 <= self.ai_timeout_seconds <= 60:
            raise ValueError("AI_TIMEOUT_SECONDS must be between 5 and 60")
        if not 64 <= self.ai_max_output_tokens <= 4096:
            raise ValueError("AI_MAX_OUTPUT_TOKENS must be between 64 and 4096")
        if not 1 <= self.ai_requests_per_minute <= 60:
            raise ValueError("AI_REQUESTS_PER_MINUTE must be between 1 and 60")
        if not 1 <= self.ai_monthly_requests_per_user <= 10000:
            raise ValueError("AI_MONTHLY_REQUESTS_PER_USER must be between 1 and 10000")
        if not 1 <= self.ai_conversation_retention_days <= 365:
            raise ValueError("AI_CONVERSATION_RETENTION_DAYS must be between 1 and 365")
        if self.ai_monthly_budget_usd < 0:
            raise ValueError("AI_MONTHLY_BUDGET_USD cannot be negative")
        for price in (self.ai_input_price_per_million, self.ai_output_price_per_million):
            if price is not None and price < 0:
                raise ValueError("AI token prices cannot be negative")
        if self.ai_enabled:
            if not self.ai_api_key.get_secret_value() or not self.ai_model.strip():
                raise ValueError("AI_API_KEY and AI_MODEL are required when AI_ENABLED is true")
            if not self.ai_base_url.startswith("https://") and self.app_env != "development":
                raise ValueError("AI_BASE_URL must use HTTPS outside development")
            if (
                self.ai_monthly_budget_usd <= 0
                or self.ai_input_price_per_million is None
                or self.ai_output_price_per_million is None
            ):
                raise ValueError(
                    "AI monthly budget and both token prices are required when AI_ENABLED is true"
                )
        if self.app_env in {"staging", "production"} and len(
            self.pages_proxy_secret.get_secret_value()
        ) < 32:
            raise ValueError(
                "PAGES_PROXY_SECRET must be a unique value of at least 32 characters"
            )
        if self.app_env in {"staging", "production"}:
            secret = self.app_secret_key.get_secret_value()
            if len(secret) < 32 or secret == "development-only-change-me":
                raise ValueError("APP_SECRET_KEY must be a unique value of at least 32 characters")
            if "*" in self.cors_origins:
                raise ValueError("Wildcard CORS origins are forbidden outside development")
            if not self.google_client_id:
                raise ValueError("GOOGLE_CLIENT_ID is required outside development and test")
            if not self.telegram_bot_token.get_secret_value():
                raise ValueError("TELEGRAM_BOT_TOKEN is required outside development and test")
            if len(self.telegram_webhook_secret.get_secret_value()) < 32:
                raise ValueError("TELEGRAM_WEBHOOK_SECRET must be at least 32 characters")
            if not self.telegram_mini_app_url.startswith("https://"):
                raise ValueError("TELEGRAM_MINI_APP_URL must be an HTTPS URL")

            if self.app_secret_key.get_secret_value() == self.pages_proxy_secret.get_secret_value():
                raise ValueError("APP_SECRET_KEY and PAGES_PROXY_SECRET must be different values")

            # Render and several managed providers expose PostgreSQL URLs with the
            # generic scheme. The application uses SQLAlchemy async and must pin
            # the asyncpg driver explicitly before creating its engine.
            if self.database_url.startswith("postgresql://"):
                self.database_url = self.database_url.replace(
                    "postgresql://", "postgresql+asyncpg://", 1
                )
            database = urlsplit(self.database_url)
            if database.scheme != "postgresql+asyncpg" or not database.hostname:
                raise ValueError(
                    "DATABASE_URL must use postgresql+asyncpg and include a database host"
                )

            redis = urlsplit(self.redis_url)
            secure_redis = redis.scheme == "rediss" and redis.hostname is not None
            render_private_redis = (
                self.app_env == "staging"
                and self.staging_allow_private_redis_url
                and redis.scheme == "redis"
                and redis.hostname is not None
                and redis.hostname.startswith("red-")
                and "." not in redis.hostname
                and redis.port == 6379
                and redis.username is None
                and redis.password is None
            )
            if not secure_redis and not render_private_redis:
                raise ValueError(
                    "REDIS_URL must use rediss://, or an explicitly allowed Render private "
                    "redis://red-* host on port 6379 in staging"
                )

            if not self.cors_origins:
                raise ValueError("CORS_ORIGINS must contain at least one exact HTTPS origin")
            for origin in self.cors_origins:
                parsed_origin = urlsplit(origin)
                if (
                    parsed_origin.scheme != "https"
                    or not parsed_origin.netloc
                    or parsed_origin.username
                    or parsed_origin.password
                    or parsed_origin.path not in {"", "/"}
                    or parsed_origin.query
                    or parsed_origin.fragment
                ):
                    raise ValueError(
                        "CORS_ORIGINS must contain exact HTTPS origins without paths or credentials"
                    )
        if self.app_env in {"staging", "production"} and len(
            self.file_maintenance_secret.get_secret_value()
        ) < 32:
            raise ValueError(
                "FILE_MAINTENANCE_SECRET must be at least 32 characters "
                "outside development and test"
            )
        if self.app_env in {"staging", "production"} and (
            self.file_maintenance_secret.get_secret_value()
            in {self.app_secret_key.get_secret_value(), self.pages_proxy_secret.get_secret_value()}
        ):
            raise ValueError("FILE_MAINTENANCE_SECRET must be unique")
        if self.app_env == "production" and self.file_storage_backend != "s3":
            raise ValueError("FILE_STORAGE_BACKEND must be s3 in production")
        if (
            self.app_env == "staging"
            and self.file_storage_backend != "s3"
            and not (
                self.file_storage_backend == "local"
                and self.staging_allow_ephemeral_file_storage
            )
        ):
            raise ValueError(
                "Staging local storage requires STAGING_ALLOW_EPHEMERAL_FILE_STORAGE=true"
            )
        if self.file_storage_backend == "s3":
            if (
                not self.file_s3_endpoint.startswith("https://")
                or not self.file_s3_bucket
            ):
                raise ValueError("S3 storage requires an HTTPS endpoint and bucket")
            if (
                not self.file_s3_access_key.get_secret_value()
                or not self.file_s3_secret_key.get_secret_value()
            ):
                raise ValueError("S3 storage credentials are required")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
