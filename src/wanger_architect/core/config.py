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

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env in {"staging", "production"}:
            secret = self.app_secret_key.get_secret_value()
            if len(secret) < 32 or secret == "development-only-change-me":
                raise ValueError("APP_SECRET_KEY must be a unique value of at least 32 characters")
            if "*" in self.cors_origins:
                raise ValueError("Wildcard CORS origins are forbidden outside development")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
