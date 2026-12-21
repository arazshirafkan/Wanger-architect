import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from wanger_architect.core.config import get_settings
from wanger_architect.core.errors import ApplicationError


def verify_telegram_init_data(raw_init_data: str, *, now: int | None = None) -> str:
    settings = get_settings()
    bot_token = settings.telegram_bot_token.get_secret_value()
    if not bot_token:
        raise ApplicationError(
            "telegram_auth_not_configured",
            "Telegram identity linking is not configured",
            503,
        )

    try:
        pairs = parse_qsl(raw_init_data, keep_blank_values=True, strict_parsing=True)
        data = dict(pairs)
        if len(data) != len(pairs):
            raise ValueError("duplicate fields")
        received_hash = data.pop("hash")
        auth_date = int(data["auth_date"])
        user_data = json.loads(data["user"])
        telegram_id = user_data["id"]
        if not isinstance(telegram_id, int) or telegram_id <= 0:
            raise ValueError("invalid Telegram user id")
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ApplicationError(
            "invalid_telegram_init_data",
            "Telegram authentication failed",
            401,
        ) from exc

    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    expected_hash = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash):
        raise ApplicationError(
            "invalid_telegram_init_data",
            "Telegram authentication failed",
            401,
        )

    current_time = int(time.time()) if now is None else now
    age = current_time - auth_date
    if age < -30 or age > settings.telegram_init_data_max_age_seconds:
        raise ApplicationError(
            "expired_telegram_init_data",
            "Telegram authentication has expired",
            401,
        )

    return str(telegram_id)
