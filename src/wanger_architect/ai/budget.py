from datetime import UTC, date, datetime
from decimal import ROUND_UP, Decimal
from uuid import UUID, uuid4

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.subscriptions.service import effective_plan_for_user
from wanger_architect.ai.models import AIUsageReservation
from wanger_architect.core.config import Settings
from wanger_architect.core.errors import ApplicationError

# Transaction-scoped PostgreSQL advisory lock serializes reservations and
# reconciliation across all API instances.
_AI_BUDGET_LOCK = 7_318_204_611


def _month_start() -> date:
    now = datetime.now(UTC).date()
    return date(now.year, now.month, 1)


def _reservation_estimate(prompt: str, settings: Settings) -> Decimal:
    input_price = settings.ai_input_price_per_million
    output_price = settings.ai_output_price_per_million
    if input_price is None or output_price is None:
        raise ApplicationError(
            "ai_budget_unconfigured",
            "AI usage pricing is not configured; AI requests are disabled.",
            503,
        )
    # Conservative allowance: four input tokens per Unicode character plus
    # the entire configured output-token limit.
    input_token_reserve = len(prompt) * 4
    output_token_reserve = settings.ai_max_output_tokens
    estimate = (
        Decimal(input_token_reserve) * input_price
        + Decimal(output_token_reserve) * output_price
    ) / Decimal(1_000_000)
    return estimate.quantize(Decimal("0.00000001"), rounding=ROUND_UP)


async def _lock_budget(session: AsyncSession) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(:lock_key)"),
        {"lock_key": _AI_BUDGET_LOCK},
    )


async def reserve_ai_usage(
    session: AsyncSession,
    user_id: UUID,
    prompt: str,
    settings: Settings,
    *,
    provider_id: str | None = None,
    model_id: str | None = None,
) -> UUID:
    if settings.ai_monthly_budget_usd <= 0:
        raise ApplicationError(
            "ai_budget_unconfigured", "A positive AI monthly budget is required.", 503
        )
    estimate = _reservation_estimate(prompt, settings)
    if estimate < 0:
        raise ApplicationError("ai_budget_unconfigured", "AI cost reservation is invalid.", 503)

    reservation_id = uuid4()
    period_start = _month_start()
    plan = await effective_plan_for_user(session, user_id, settings)
    now = datetime.now(UTC)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    reserved_tokens = len(prompt) * 4 + min(settings.ai_max_output_tokens, plan.max_output_tokens)
    try:
        await _lock_budget(session)
        user_requests = await session.scalar(
            select(func.count())
            .select_from(AIUsageReservation)
            .where(
                AIUsageReservation.user_id == user_id,
                AIUsageReservation.period_start == period_start,
            )
        )
        daily_requests = await session.scalar(
            select(func.count())
            .select_from(AIUsageReservation)
            .where(
                AIUsageReservation.user_id == user_id,
                AIUsageReservation.created_at >= day_start,
            )
        )
        if (daily_requests or 0) >= plan.daily_requests:
            raise ApplicationError(
                "ai_daily_quota_exceeded",
                "Your daily AI request allowance has been reached.",
                429,
            )
        daily_tokens = await session.scalar(
            select(func.coalesce(func.sum(AIUsageReservation.reserved_tokens), 0)).where(
                AIUsageReservation.user_id == user_id,
                AIUsageReservation.created_at >= day_start,
            )
        )
        if int(daily_tokens or 0) + reserved_tokens > plan.daily_tokens:
            raise ApplicationError(
                "ai_daily_token_limit",
                "Your daily AI token allowance has been reached.",
                429,
            )
        daily_spend = await session.scalar(
            select(func.coalesce(func.sum(func.greatest(
                AIUsageReservation.reserved_cost_usd,
                func.coalesce(AIUsageReservation.actual_cost_usd, 0),
            )), 0)).where(
                AIUsageReservation.user_id == user_id,
                AIUsageReservation.created_at >= day_start,
            )
        )
        if Decimal(daily_spend or 0) + estimate > plan.daily_spend_usd:
            raise ApplicationError(
                "ai_daily_spend_limit",
                "Your daily AI spending allowance has been reached.",
                429,
            )
        request_limit = min(settings.ai_monthly_requests_per_user, plan.monthly_requests)
        if (user_requests or 0) >= request_limit:
            raise ApplicationError(
                "ai_monthly_quota_exceeded",
                "Your monthly AI request allowance has been reached.",
                429,
            )

        committed = await session.scalar(
            select(
                func.coalesce(
                    func.sum(
                        func.greatest(
                            AIUsageReservation.reserved_cost_usd,
                            func.coalesce(AIUsageReservation.actual_cost_usd, 0),
                        )
                    ),
                    0,
                )
            ).where(AIUsageReservation.period_start == period_start)
        )
        committed_cost = Decimal(committed or 0)
        user_committed = await session.scalar(
            select(
                func.coalesce(
                    func.sum(
                        func.greatest(
                            AIUsageReservation.reserved_cost_usd,
                            func.coalesce(AIUsageReservation.actual_cost_usd, 0),
                        )
                    ),
                    0,
                )
            ).where(
                AIUsageReservation.user_id == user_id,
                AIUsageReservation.period_start == period_start,
            )
        )
        user_tokens = await session.scalar(
            select(func.coalesce(func.sum(AIUsageReservation.reserved_tokens), 0)).where(
                AIUsageReservation.user_id == user_id,
                AIUsageReservation.period_start == period_start,
            )
        )
        if int(user_tokens or 0) + reserved_tokens > plan.monthly_tokens:
            raise ApplicationError(
                "ai_monthly_token_limit",
                "Your plan monthly AI token allowance has been reached.",
                429,
            )
        if Decimal(user_committed or 0) + estimate > plan.monthly_spend_usd:
            raise ApplicationError(
                "ai_plan_spend_limit",
                "Your plan monthly AI spending allowance has been reached.",
                429,
            )
        if committed_cost + estimate > settings.ai_monthly_budget_usd:
            raise ApplicationError(
                "ai_monthly_budget_exhausted",
                "The shared monthly AI budget has been reached.",
                429,
            )

        session.add(
            AIUsageReservation(
                id=reservation_id,
                user_id=user_id,
                period_start=period_start,
                reserved_cost_usd=estimate,
                reserved_tokens=reserved_tokens,
                provider_id=provider_id or settings.ai_provider,
                model_id=model_id or settings.ai_model,
                input_price_per_million=settings.ai_input_price_per_million,
                output_price_per_million=settings.ai_output_price_per_million,
                status="reserved",
            )
        )
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    return reservation_id


async def finalize_ai_usage(
    session: AsyncSession,
    reservation_id: UUID,
    input_tokens: int | None,
    output_tokens: int | None,
) -> Decimal | None:
    try:
        await _lock_budget(session)
        reservation = await session.get(AIUsageReservation, reservation_id)
        if reservation is None or reservation.status != "reserved":
            raise ApplicationError(
                "ai_usage_reconciliation_failed",
                "AI usage could not be reconciled; the budget remains reserved.",
                503,
            )
        if input_tokens is None or output_tokens is None:
            reservation.status = "unknown"
            reservation.completed_at = datetime.now(UTC)
            await session.commit()
            return None

        actual = (
            Decimal(input_tokens) * reservation.input_price_per_million
            + Decimal(output_tokens) * reservation.output_price_per_million
        ) / Decimal(1_000_000)
        actual = actual.quantize(Decimal("0.00000001"), rounding=ROUND_UP)
        reservation.actual_cost_usd = actual
        # Replace the conservative reservation with the provider-reported cost.
        # If actual exceeds the estimate, the excess remains visible as budget overrun.
        reservation.reserved_cost_usd = actual
        reservation.input_tokens = input_tokens
        reservation.output_tokens = output_tokens
        reservation.reserved_tokens = input_tokens + output_tokens
        reservation.status = "completed"
        reservation.completed_at = datetime.now(UTC)
        await session.flush()
        return actual
    except Exception:
        await session.rollback()
        raise


async def mark_ai_usage_unknown(session: AsyncSession, reservation_id: UUID) -> None:
    try:
        await _lock_budget(session)
        reservation = await session.get(AIUsageReservation, reservation_id)
        if reservation is not None and reservation.status == "reserved":
            reservation.status = "unknown"
            reservation.completed_at = datetime.now(UTC)
        await session.commit()
    except Exception:
        await session.rollback()
        raise



async def reconcile_unknown_ai_usage(
    session: AsyncSession,
    reservation_id: UUID,
    input_tokens: int,
    output_tokens: int,
) -> Decimal:
    """Reconcile an unknown reservation using operator-verified provider usage."""
    try:
        await _lock_budget(session)
        reservation = await session.get(AIUsageReservation, reservation_id)
        if reservation is None:
            raise ApplicationError(
                "ai_usage_not_found", "AI usage reservation was not found.", 404
            )
        if reservation.status != "unknown":
            raise ApplicationError(
                "ai_usage_not_reconcilable",
                "Only unknown AI usage reservations can be reconciled.",
                409,
            )
        actual = (
            Decimal(input_tokens) * reservation.input_price_per_million
            + Decimal(output_tokens) * reservation.output_price_per_million
        ) / Decimal(1_000_000)
        actual = actual.quantize(Decimal("0.00000001"), rounding=ROUND_UP)
        reservation.input_tokens = input_tokens
        reservation.output_tokens = output_tokens
        reservation.reserved_tokens = input_tokens + output_tokens
        reservation.actual_cost_usd = actual
        reservation.reserved_cost_usd = actual
        reservation.status = "completed"
        reservation.completed_at = datetime.now(UTC)
        await session.flush()
        return actual
    except Exception:
        await session.rollback()
        raise
