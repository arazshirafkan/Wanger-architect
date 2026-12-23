from __future__ import annotations

from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from wanger_architect.core import alerts


@pytest.mark.asyncio
async def test_error_alert_is_minimal_and_rate_limited(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        error_alert_webhook_url=SecretStr("https://alerts.example.test/hooks/staging"),
        error_alert_min_interval_seconds=300,
    )
    monkeypatch.setattr(alerts, "get_settings", lambda: settings)
    monkeypatch.setattr(alerts, "_last_alert_at", 0.0)
    monkeypatch.setattr(alerts.time, "monotonic", lambda: 1000.0)
    delivered: list[tuple[str, dict[str, str]]] = []

    class FakeResponse:
        def raise_for_status(self) -> None:
            return

    class FakeClient:
        def __init__(self, **_kwargs: object) -> None:
            return

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *_args: object) -> None:
            return

        async def post(self, url: str, json: dict[str, str]) -> FakeResponse:
            delivered.append((url, json))
            return FakeResponse()

    monkeypatch.setattr(alerts.httpx, "AsyncClient", FakeClient)
    error = RuntimeError("sensitive exception details must not leave the server")
    await alerts.notify_unhandled_error("request-123", "POST", error)
    await alerts.notify_unhandled_error("request-456", "GET", error)

    assert len(delivered) == 1
    url, payload = delivered[0]
    assert url == settings.error_alert_webhook_url.get_secret_value()
    assert payload == {
        "text": "Wanger Architect encountered an unhandled server error.",
        "request_id": "request-123",
        "method": "POST",
        "error_type": "RuntimeError",
    }
    assert "sensitive exception details" not in str(payload)


@pytest.mark.asyncio
async def test_error_alert_is_disabled_without_webhook(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        error_alert_webhook_url=SecretStr(""),
        error_alert_min_interval_seconds=300,
    )
    monkeypatch.setattr(alerts, "get_settings", lambda: settings)
    await alerts.notify_unhandled_error("request-123", "GET", RuntimeError("private"))
