from functools import lru_cache
from typing import Literal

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
        if not 300 <= self.session_ttl_seconds <= 3600:
            raise ValueError("SESSION_TTL_SECONDS must be between 300 and 3600")
        if not 86400 <= self.refresh_ttl_seconds <= 7_776_000:
            raise ValueError("REFRESH_TTL_SECONDS must be between 86400 and 7776000")
        if not 60 <= self.telegram_init_data_max_age_seconds <= 3600:
            raise ValueError("TELEGRAM_INIT_DATA_MAX_AGE_SECONDS must be between 60 and 3600")
        if self.app_env == "staging" and len(self.pages_proxy_secret.get_secret_value()) < 32:
            raise ValueError("PAGES_PROXY_SECRET must be a unique value of at least 32 characters")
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
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
