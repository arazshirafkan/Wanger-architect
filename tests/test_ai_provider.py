from typing import Any

import pytest

from wanger_architect.ai.providers import AIProviderError, OpenAICompatibleProvider
from wanger_architect.core.config import Settings


class FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self.payload


class FakeClient:
    def __init__(self, *, timeout: Any) -> None:
        self.timeout = timeout
        self.request: dict[str, Any] | None = None

    async def __aenter__(self) -> "FakeClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def post(self, url: str, *, json: dict[str, Any], headers: dict[str, str]):
        self.request = {"url": url, "json": json, "headers": headers}
        return FakeResponse(
            {
                "model": "test-model",
                "choices": [{"message": {"content": "Preliminary guidance."}}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 8},
            }
        )


def enabled_settings(**kwargs: Any) -> Settings:
    return Settings(
        ai_enabled=True,
        ai_api_key="server-secret",
        ai_model="test-model",
        ai_monthly_budget_usd="5",
        ai_input_price_per_million="1",
        ai_output_price_per_million="2",
        **kwargs,
    )


@pytest.mark.asyncio
async def test_openai_compatible_provider_parses_completion_and_usage(monkeypatch) -> None:
    captured: dict[str, Any] = {}

    def client_factory(*, timeout: Any) -> FakeClient:
        client = FakeClient(timeout=timeout)
        captured["client"] = client
        return client

    monkeypatch.setattr("wanger_architect.ai.providers.httpx.AsyncClient", client_factory)
    settings = enabled_settings(ai_base_url="https://provider.example/v1")
    result = await OpenAICompatibleProvider(settings).complete("Explain daylighting.", 128)

    assert result.text == "Preliminary guidance."
    assert result.provider == "openai_compatible"
    assert result.model == "test-model"
    assert result.input_tokens == 12
    assert result.output_tokens == 8
    request = captured["client"].request
    assert request["url"] == "https://provider.example/v1/chat/completions"
    assert request["headers"]["Authorization"] == "Bearer server-secret"
    assert request["json"]["max_tokens"] == 128


@pytest.mark.asyncio
async def test_provider_rejects_disabled_configuration() -> None:
    settings = Settings()
    with pytest.raises(AIProviderError, match="not configured"):
        await OpenAICompatibleProvider(settings).complete("Hello", 128)


@pytest.mark.asyncio
async def test_provider_rejects_malformed_usage(monkeypatch) -> None:
    class InvalidClient(FakeClient):
        async def post(self, url: str, *, json: dict[str, Any], headers: dict[str, str]):
            return FakeResponse(
                {
                    "choices": [{"message": {"content": "Answer"}}],
                    "usage": {"prompt_tokens": True, "completion_tokens": 2},
                }
            )

    monkeypatch.setattr(
        "wanger_architect.ai.providers.httpx.AsyncClient",
        lambda *, timeout: InvalidClient(timeout=timeout),
    )
    with pytest.raises(AIProviderError, match="invalid response"):
        await OpenAICompatibleProvider(enabled_settings()).complete("Hello", 128)


@pytest.mark.asyncio
async def test_openai_compatible_provider_sends_only_supplied_bounded_history(monkeypatch) -> None:
    captured: dict[str, Any] = {}

    def client_factory(*, timeout: Any) -> FakeClient:
        client = FakeClient(timeout=timeout)
        captured["client"] = client
        return client

    monkeypatch.setattr("wanger_architect.ai.providers.httpx.AsyncClient", client_factory)
    history = [
        {"role": "user", "content": "Earlier question"},
        {"role": "assistant", "content": "Earlier answer"},
    ]
    await OpenAICompatibleProvider(enabled_settings()).complete(
        "Current question", 128, history=history
    )

    messages = captured["client"].request["json"]["messages"]
    assert messages[1:] == [
        *history,
        {"role": "user", "content": "Current question"},
    ]
