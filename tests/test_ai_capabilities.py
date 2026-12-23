from decimal import Decimal
from io import BytesIO
from uuid import uuid4

import httpx
import pytest
from PIL import Image

from wanger_architect.ai.capabilities import (
    PLANS,
    configured_models,
    normalize_decision_weights,
    plan_for_user,
    public_catalog,
    selected_model,
    settings_for_model,
    vision_models,
)
from wanger_architect.ai.images import sanitize_architectural_image
from wanger_architect.ai.providers import OpenAICompatibleProvider
from wanger_architect.core.config import Settings
from wanger_architect.core.errors import ApplicationError


def test_server_model_allowlist_and_vision_capabilities_are_enforced() -> None:
    settings = Settings(
        ai_model="text-default",
        ai_model_allowlist="text-default,vision-model",
        ai_vision_models="vision-model,not-configured",
    )
    assert configured_models(settings) == ["text-default", "vision-model"]
    assert vision_models(settings) == {"vision-model"}
    assert selected_model(settings, "text-default") == "text-default"
    assert selected_model(settings, "vision-model", vision=True) == "vision-model"
    with pytest.raises(ApplicationError, match="not enabled"):
        selected_model(settings, "arbitrary-model")
    with pytest.raises(ApplicationError, match="vision-capable"):
        selected_model(settings, "text-default", vision=True)


def test_plan_assignments_are_server_side_and_default_to_free() -> None:
    user_id = uuid4()
    settings = Settings(ai_plan_overrides_json=f'{{"{user_id}":"student"}}')
    assert plan_for_user(user_id, settings) == PLANS["student"]
    assert plan_for_user(uuid4(), settings) == PLANS["free"]
    assert public_catalog(settings)["models"] == []


def test_invalid_plan_assignment_fails_closed() -> None:
    user_id = uuid4()
    settings = Settings(ai_plan_overrides_json=f'{{"{user_id}":"unlimited"}}')
    with pytest.raises(ApplicationError, match="plan assignment"):
        plan_for_user(user_id, settings)


@pytest.mark.asyncio
async def test_fake_vision_provider_receives_sanitized_jpeg_and_returns_usage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        import json

        captured["payload"] = json.loads(request.content)
        captured["authorization"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={
                "model": "vision-test",
                "choices": [{"message": {"content": "Visible windows and a pitched roof."}}],
                "usage": {"prompt_tokens": 900, "completion_tokens": 40},
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        "wanger_architect.ai.providers.httpx.AsyncClient",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )
    settings = Settings(
        ai_enabled=True,
        ai_api_key="fake-secret",
        ai_model="vision-test",
        ai_max_output_tokens=1024,
        ai_base_url="https://fake-provider.invalid/v1",
        ai_monthly_budget_usd=Decimal("1"),
        ai_input_price_per_million=Decimal("1"),
        ai_output_price_per_million=Decimal("2"),
    )
    completion = await OpenAICompatibleProvider(settings).analyze_image(
        "Describe the visible design.",
        b"fake-jpeg-bytes",
        "image/jpeg",
        512,
        "vision-test",
    )
    payload = captured["payload"]
    assert captured["authorization"] == "Bearer fake-secret"
    assert payload["model"] == "vision-test"
    image_part = payload["messages"][1]["content"][1]
    assert image_part["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert completion.text == "Visible windows and a pitched roof."
    assert completion.input_tokens == 900
    assert completion.output_tokens == 40


@pytest.mark.asyncio
async def test_fake_text_provider_honors_selected_model(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        import json

        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "model": "selected-model",
                "choices": [{"message": {"content": "سلام"}}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3},
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        "wanger_architect.ai.providers.httpx.AsyncClient",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )
    settings = Settings(
        ai_enabled=True,
        ai_provider="openrouter",
        ai_api_key="fake-secret",
        ai_model="default-model",
        ai_max_output_tokens=1024,
        ai_base_url="https://fake-provider.invalid/v1",
        ai_monthly_budget_usd=Decimal("1"),
        ai_input_price_per_million=Decimal("1"),
        ai_output_price_per_million=Decimal("2"),
    )
    completion = await OpenAICompatibleProvider(settings).complete(
        "به فارسی پاسخ بده.", 256, model_id="selected-model"
    )
    assert captured["payload"]["model"] == "selected-model"
    assert completion.text == "سلام"
    assert completion.provider == "openrouter"


def test_image_sanitizer_reencodes_jpeg_and_strips_metadata() -> None:
    source = Image.new("RGB", (32, 24), "white")
    exif = Image.Exif()
    exif[270] = "private source metadata"
    buffer = BytesIO()
    source.save(buffer, format="JPEG", exif=exif)
    cleaned = sanitize_architectural_image(buffer.getvalue())
    with Image.open(BytesIO(cleaned)) as result:
        assert result.format == "JPEG"
        assert result.size == (32, 24)
        assert not result.getexif()


def test_image_sanitizer_rejects_svg_and_empty_payloads() -> None:
    with pytest.raises(ApplicationError, match="Only static JPEG"):
        sanitize_architectural_image(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>")
    with pytest.raises(ApplicationError, match="empty"):
        sanitize_architectural_image(b"")
    with pytest.raises(ApplicationError, match="Only static JPEG"):
        sanitize_architectural_image(b"II*\\x00" + (b"0" * 64))


def test_model_specific_prices_are_used_for_billing_snapshots() -> None:
    settings = Settings(
        ai_model="default-model",
        ai_input_price_per_million="1",
        ai_output_price_per_million="2",
        ai_model_pricing_json=(
            '{"premium-model":{"input_price_per_million":"0.25",'
            '"output_price_per_million":"0.75"}}'
        ),
    )
    selected = settings_for_model(settings, "premium-model")
    assert selected.ai_input_price_per_million == Decimal("0.25")
    assert selected.ai_output_price_per_million == Decimal("0.75")
    assert settings.ai_input_price_per_million == Decimal("1")


def test_invalid_model_pricing_fails_closed() -> None:
    settings = Settings(
        ai_model="bad-price",
        ai_model_pricing_json=(
            '{"bad-price":{"input_price_per_million":"NaN",'
            '"output_price_per_million":"1"}}'
        ),
    )
    with pytest.raises(ApplicationError, match="finite and non-negative"):
        settings_for_model(settings, "bad-price")


def test_decision_weights_normalize_to_100_and_default_to_equal() -> None:
    assert normalize_decision_weights(["Function", "Cost"], {"Function": 3, "Cost": 1}) == {
        "Function": 75.0,
        "Cost": 25.0,
    }
    assert normalize_decision_weights(["A", "B", "C"], {}) == {
        "A": 33.34,
        "B": 33.33,
        "C": 33.33,
    }


def test_decision_weights_reject_unknown_nonfinite_and_zero_weights() -> None:
    with pytest.raises(ApplicationError, match="only reference"):
        normalize_decision_weights(["A"], {"B": 1})
    with pytest.raises(ApplicationError, match="finite"):
        normalize_decision_weights(["A"], {"A": float("nan")})
    with pytest.raises(ApplicationError, match="positive"):
        normalize_decision_weights(["A"], {"A": 0})
