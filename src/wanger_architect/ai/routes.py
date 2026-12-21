from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.budget import (
    finalize_ai_usage,
    mark_ai_usage_unknown,
    reconcile_unknown_ai_usage,
    reserve_ai_usage,
)
from wanger_architect.ai.models import AIUsageReservation
from wanger_architect.ai.providers import AIProviderError, OpenAICompatibleProvider
from wanger_architect.ai.schemas import (
    AICompletionRequest,
    AICompletionResponse,
    AIUnknownUsageItem,
    AIUnknownUsageListResponse,
    AIUsageReconciliationRequest,
    AIUsageReconciliationResponse,
    AIUsageResponse,
)
from wanger_architect.core.config import get_settings
from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.redis import consume_rate_limit
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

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
    session: Annotated[AsyncSession, Depends(get_session)],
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

    reservation_id = await reserve_ai_usage(session, user.id, payload.prompt, settings)
    provider = OpenAICompatibleProvider(settings)
    try:
        completion = await provider.complete(payload.prompt, settings.ai_max_output_tokens)
    except AIProviderError as exc:
        # The upstream may have processed the request before a timeout/error.
        # Keep the reservation charged as unknown rather than freeing budget unsafely.
        await mark_ai_usage_unknown(session, reservation_id)
        raise ApplicationError(
            "ai_provider_unavailable", "AI provider could not complete the request", 502
        ) from exc

    actual_cost = await finalize_ai_usage(
        session,
        reservation_id,
        completion.input_tokens,
        completion.output_tokens,
        settings,
    )
    await session.commit()
    return AICompletionResponse(
        answer=completion.text,
        provider=completion.provider,
        model=completion.model,
        usage=AIUsageResponse(
            input_tokens=completion.input_tokens,
            output_tokens=completion.output_tokens,
            estimated_cost_usd=float(actual_cost) if actual_cost is not None else None,
        ),
        disclaimer=DISCLAIMER,
    )



def require_ai_admin(user: User) -> None:
    if user.status != "active" or user.role != "admin":
        raise ApplicationError("admin_required", "Administrator access is required", 403)


@router.get("/admin/usage/unknown", response_model=AIUnknownUsageListResponse)
async def list_unknown_ai_usage(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> AIUnknownUsageListResponse:
    require_ai_admin(user)
    rows = await session.scalars(
        select(AIUsageReservation)
        .where(AIUsageReservation.status == "unknown")
        .order_by(desc(AIUsageReservation.created_at), desc(AIUsageReservation.id))
        .limit(limit)
        .offset(offset)
    )
    items = [
        AIUnknownUsageItem(
            id=row.id,
            user_id=row.user_id,
            period_start=row.period_start,
            reserved_cost_usd=str(row.reserved_cost_usd),
            created_at=row.created_at,
        )
        for row in rows
    ]
    return AIUnknownUsageListResponse(items=items, limit=limit, offset=offset)


@router.post(
    "/admin/usage/{reservation_id}/reconcile",
    response_model=AIUsageReconciliationResponse,
)
async def reconcile_unknown_usage(
    reservation_id: UUID,
    payload: AIUsageReconciliationRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIUsageReconciliationResponse:
    require_ai_admin(user)
    settings = get_settings()
    actual = await reconcile_unknown_ai_usage(
        session,
        reservation_id,
        payload.input_tokens,
        payload.output_tokens,
        settings,
    )
    reconciled_reservation = await session.get(AIUsageReservation, reservation_id)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=(
                reconciled_reservation.user_id if reconciled_reservation is not None else None
            ),
            event_type="ai.usage_reconciled",
            metadata_json={
                "reservation_id": str(reservation_id),
                "input_tokens": payload.input_tokens,
                "output_tokens": payload.output_tokens,
                "actual_cost_usd": str(actual),
            },
        )
    )
    await session.commit()
    return AIUsageReconciliationResponse(
        id=reservation_id,
        status="completed",
        input_tokens=payload.input_tokens,
        output_tokens=payload.output_tokens,
        actual_cost_usd=str(actual),
    )
