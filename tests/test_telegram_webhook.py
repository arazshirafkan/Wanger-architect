from fastapi.testclient import TestClient
from pydantic import SecretStr

from wanger_architect.main import app


def test_webhook_rejects_missing_or_invalid_secret(
    monkeypatch,
) -> None:
    settings_stub = type(
        "SettingsStub",
        (),
        {
            "telegram_webhook_secret": SecretStr("s" * 40),
            "telegram_bot_token": SecretStr("bot-token"),
        },
    )()
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", lambda: settings_stub)

    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            json={"update_id": 1},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
        )

    assert response.status_code == 401
