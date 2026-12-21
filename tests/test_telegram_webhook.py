from unittest.mock import AsyncMock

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


def _webhook_settings():
    return type(
        "SettingsStub",
        (),
        {
            "telegram_webhook_secret": SecretStr("s" * 40),
            "telegram_bot_token": SecretStr("bot-token"),
        },
    )()


def test_webhook_completes_successful_update(monkeypatch) -> None:
    fake_bot = type(
        "FakeBot", (), {"session": type("Session", (), {"close": AsyncMock()})()}
    )()
    feed_update = AsyncMock()
    complete = AsyncMock()
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    monkeypatch.setattr("wanger_architect.bot.webhook.Bot", lambda **_: fake_bot)
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.Update.model_validate",
        lambda payload, context: object(),
    )
    monkeypatch.setattr("wanger_architect.bot.webhook.dispatcher.feed_update", feed_update)
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.claim_telegram_update",
        AsyncMock(return_value="claim"),
    )
    monkeypatch.setattr("wanger_architect.bot.webhook.complete_telegram_update", complete)

    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            json={"update_id": 101},
            headers={"X-Telegram-Bot-Api-Secret-Token": "s" * 40},
        )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    feed_update.assert_awaited_once()
    complete.assert_awaited_once_with(101, "claim")


def test_webhook_completed_duplicate_is_not_dispatched(monkeypatch) -> None:
    feed_update = AsyncMock()
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.claim_telegram_update",
        AsyncMock(return_value="done"),
    )
    monkeypatch.setattr("wanger_architect.bot.webhook.dispatcher.feed_update", feed_update)

    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            json={"update_id": 102},
            headers={"X-Telegram-Bot-Api-Secret-Token": "s" * 40},
        )

    assert response.status_code == 200
    assert response.json() == {"status": "duplicate"}
    feed_update.assert_not_awaited()


def test_webhook_in_progress_update_is_retryable_and_not_dispatched(monkeypatch) -> None:
    feed_update = AsyncMock()
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.claim_telegram_update",
        AsyncMock(return_value="processing"),
    )
    monkeypatch.setattr("wanger_architect.bot.webhook.dispatcher.feed_update", feed_update)

    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            json={"update_id": 104},
            headers={"X-Telegram-Bot-Api-Secret-Token": "s" * 40},
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"
    feed_update.assert_not_awaited()


def test_webhook_releases_update_claim_after_handler_failure(monkeypatch) -> None:
    fake_bot = type(
        "FakeBot", (), {"session": type("Session", (), {"close": AsyncMock()})()}
    )()
    release = AsyncMock()
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    monkeypatch.setattr("wanger_architect.bot.webhook.Bot", lambda **_: fake_bot)
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.Update.model_validate",
        lambda payload, context: object(),
    )
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.dispatcher.feed_update",
        AsyncMock(side_effect=RuntimeError("simulated handler failure")),
    )
    monkeypatch.setattr(
        "wanger_architect.bot.webhook.claim_telegram_update",
        AsyncMock(return_value="claim"),
    )
    monkeypatch.setattr("wanger_architect.bot.webhook.release_telegram_update", release)

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/telegram/webhook",
            json={"update_id": 103},
            headers={"X-Telegram-Bot-Api-Secret-Token": "s" * 40},
        )

    assert response.status_code == 500
    release.assert_awaited_once_with(103, "claim")


def test_webhook_rejects_negative_or_boolean_update_ids(monkeypatch) -> None:
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    with TestClient(app) as client:
        for update_id in (-1, True):
            response = client.post(
                "/telegram/webhook",
                json={"update_id": update_id},
                headers={"X-Telegram-Bot-Api-Secret-Token": "s" * 40},
            )
            assert response.status_code == 400


def test_webhook_rejects_non_json_content_type(monkeypatch) -> None:
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            content='{"update_id": 104}',
            headers={
                "Content-Type": "text/plain",
                "X-Telegram-Bot-Api-Secret-Token": "s" * 40,
            },
        )

    assert response.status_code == 415


def test_webhook_rejects_oversized_streamed_body(monkeypatch) -> None:
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            content=b" " * (1_048_576 + 1),
            headers={
                "Content-Type": "application/json",
                "X-Telegram-Bot-Api-Secret-Token": "s" * 40,
            },
        )

    assert response.status_code == 413


def test_webhook_rejects_malformed_json(monkeypatch) -> None:
    monkeypatch.setattr("wanger_architect.bot.webhook.get_settings", _webhook_settings)
    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            content=b'{"update_id":',
            headers={
                "Content-Type": "application/json",
                "X-Telegram-Bot-Api-Secret-Token": "s" * 40,
            },
        )

    assert response.status_code == 400
