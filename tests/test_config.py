import pytest
from pydantic import ValidationError

from wanger_architect.core.config import Settings


def test_cors_origins_accept_comma_separated_environment_value() -> None:
    settings = Settings(cors_origins="https://example.com, https://app.example.com")
    assert settings.cors_origins == ["https://example.com", "https://app.example.com"]


def test_production_requires_non_default_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production")


def test_production_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production", app_secret_key="a" * 48, cors_origins=["*"])
