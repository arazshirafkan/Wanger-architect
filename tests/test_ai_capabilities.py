from uuid import uuid4

import httpx
from io import BytesIO
from PIL import Image
import pytest

from wanger_architect.ai.capabilities import (
    PLANS,
    configured_models,
    plan_for_user,
    public_catalog,
    selected_model,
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
        ai_api_key="fake-secret",
        ai_model="default-model",
        ai_max_output_tokens=1024,
        ai_base_url="https://fake-provider.invalid/v1",
    )
    completion = await OpenAICompatibleProvider(settings).complete(
        "به فارسی پاسخ بده.", 256, model_id="selected-model"
    )
    assert captured["payload"]["model"] == "selected-model"
    assert completion.text == "سلام"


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
    with pytest.raises(ApplicationError, match="valid supported image"):
        sanitize_architectural_image(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>")
    with pytest.raises(ApplicationError, match="empty"):
        sanitize_architectural_image(b"")
