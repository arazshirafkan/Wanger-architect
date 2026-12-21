from typing import Annotated

from fastapi import APIRouter, Depends

from wanger_architect.ai.providers import AIProviderError, OpenAICompatibleProvider
from wanger_architect.ai.schemas import (
    AICompletionRequest,
    AICompletionResponse,
    AIUsageResponse,
)
from wanger_architect.core.config import get_settings
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.redis import consume_rate_limit
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User

router = APIRouter(prefix="/ai", tags=["ai"])
DISCLAIMER = (
    "AI-generated information is preliminary and educational. It is not a certified "
    "architectural or engineering design, structural-safety assessment, "
    "or code-compliance approval."
)


@router.post("/completions", response_model=AICompletionResponse)
async def create_completion(
    payload: AICompletionRequest,
    user: Annotated[User, Depends(current_user)],
) -> AICompletionResponse:
    settings = get_settings()
    if not payload.consent_to_external_processing:
        raise ApplicationError(
            "ai_consent_required",
            "Explicit consent is required before sending text to an external AI provider",
            400,
        )
    if not settings.ai_enabled:
        raise ApplicationError(
            "ai_unavailable",
            "AI assistance is not configured. Other Wanger Architect tools remain available.",
            503,
        )
    try:
        allowed = await consume_rate_limit(
            f"ai:completion:{user.id}",
            settings.ai_requests_per_minute,
            60,
        )
    except Exception as exc:
        raise ApplicationError(
            "ai_temporarily_unavailable", "AI service is temporarily unavailable", 503
        ) from exc
    if not allowed:
        raise ApplicationError(
            "ai_rate_limit_exceeded", "Too many AI requests. Try again later.", 429
        )

    provider = OpenAICompatibleProvider(settings)
    try:
        completion = await provider.complete(payload.prompt, settings.ai_max_output_tokens)
    except AIProviderError as exc:
        raise ApplicationError(
            "ai_provider_unavailable", "AI provider could not complete the request", 502
        ) from exc

    estimated_cost: float | None = None
    if (
        completion.input_tokens is not None
        and completion.output_tokens is not None
        and settings.ai_input_price_per_million is not None
        and settings.ai_output_price_per_million is not None
    ):
        estimated_cost = (
            completion.input_tokens * settings.ai_input_price_per_million
            + completion.output_tokens * settings.ai_output_price_per_million
        ) / 1_000_000

    return AICompletionResponse(
        answer=completion.text,
        provider=completion.provider,
        model=completion.model,
        usage=AIUsageResponse(
            input_tokens=completion.input_tokens,
            output_tokens=completion.output_tokens,
            estimated_cost_usd=estimated_cost,
        ),
        disclaimer=DISCLAIMER,
    )
