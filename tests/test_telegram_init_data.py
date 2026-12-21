import hashlib
import hmac
import json
from urllib.parse import urlencode

import pytest
from pydantic import SecretStr

from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.telegram import verify_telegram_init_data


def make_init_data(token: str, auth_date: int, telegram_id: int) -> str:
    values = {
        "auth_date": str(auth_date),
        "user": json.dumps({"id": telegram_id, "first_name": "Test"}, separators=(",", ":")),
    }
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    values["hash"] = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(values)


def test_valid_telegram_init_data_returns_user_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: type("SettingsStub", (), {
            "telegram_bot_token": SecretStr("bot-token"),
            "telegram_init_data_max_age_seconds": 300,
        })(),
    )
    signed = make_init_data("bot-token", 1_700_000_000, 12345)
    assert verify_telegram_init_data(signed, now=1_700_000_100) == "12345"


def test_invalid_telegram_signature_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: type("SettingsStub", (), {
            "telegram_bot_token": SecretStr("bot-token"),
            "telegram_init_data_max_age_seconds": 300,
        })(),
    )
    signed = make_init_data("bot-token", 1_700_000_000, 12345) + "x"
    with pytest.raises(ApplicationError) as error:
        verify_telegram_init_data(signed, now=1_700_000_100)
    assert error.value.status_code == 401


def test_expired_telegram_init_data_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: type("SettingsStub", (), {
            "telegram_bot_token": SecretStr("bot-token"),
            "telegram_init_data_max_age_seconds": 300,
        })(),
    )
    signed = make_init_data("bot-token", 1_700_000_000, 12345)
    with pytest.raises(ApplicationError) as error:
        verify_telegram_init_data(signed, now=1_700_000_400)
    assert error.value.status_code == 401


def test_future_telegram_init_data_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: type("SettingsStub", (), {
            "telegram_bot_token": SecretStr("bot-token"),
            "telegram_init_data_max_age_seconds": 300,
        })(),
    )
    signed = make_init_data("bot-token", 1_700_000_100, 12345)
    with pytest.raises(ApplicationError) as error:
        verify_telegram_init_data(signed, now=1_700_000_000)
    assert error.value.code == "expired_telegram_init_data"


def test_boolean_telegram_user_id_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: type("SettingsStub", (), {
            "telegram_bot_token": SecretStr("bot-token"),
            "telegram_init_data_max_age_seconds": 300,
        })(),
    )
    values = {
        "auth_date": "1700000000",
        "user": json.dumps({"id": True, "first_name": "Test"}, separators=(",", ":")),
    }
    check_string = "\\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret_key = hmac.new(b"WebAppData", b"bot-token", hashlib.sha256).digest()
    values["hash"] = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()

    with pytest.raises(ApplicationError) as error:
        verify_telegram_init_data(urlencode(values), now=1_700_000_100)
    assert error.value.code == "invalid_telegram_init_data"


def test_duplicate_telegram_init_data_fields_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "wanger_architect.users.telegram.get_settings",
        lambda: type("SettingsStub", (), {
            "telegram_bot_token": SecretStr("bot-token"),
            "telegram_init_data_max_age_seconds": 300,
        })(),
    )
    signed = make_init_data("bot-token", 1_700_000_000, 12345)
    with pytest.raises(ApplicationError) as error:
        verify_telegram_init_data(
            signed + "&auth_date=1700000000", now=1_700_000_100
        )
    assert error.value.code == "invalid_telegram_init_data"
