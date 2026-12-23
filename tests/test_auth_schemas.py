import pytest
from pydantic import ValidationError

from wanger_architect.users.schemas import GoogleLoginRequest


def test_browser_google_login_does_not_accept_telegram_proof() -> None:
    with pytest.raises(ValidationError):
        GoogleLoginRequest(
            id_token="x" * 24,
            nonce="n" * 43,
            channel="browser",
            init_data="telegram-init-data",
        )


def test_telegram_mini_app_requires_signed_init_data() -> None:
    with pytest.raises(ValidationError):
        GoogleLoginRequest(
            id_token="x" * 24, nonce="n" * 43, channel="telegram_mini_app"
        )


def test_regular_bot_channel_is_not_falsely_enabled() -> None:
    with pytest.raises(ValidationError):
        GoogleLoginRequest(
            id_token="x" * 24,
            nonce="n" * 43,
            channel="telegram_bot",  # type: ignore[arg-type]
        )
