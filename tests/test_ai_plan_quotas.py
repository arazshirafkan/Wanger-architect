from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from wanger_architect.ai.budget import reserve_ai_usage
from wanger_architect.ai.capabilities import settings_for_model
from wanger_architect.ai.models import AIUsageReservation
from wanger_architect.core.config import Settings
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.models import User


def zero_cost_settings(**overrides) -> Settings:
    values = {
        "ai_enabled": True,
        "ai_api_key": "fake-secret",
        "ai_model": "fake-model",
        "ai_monthly_budget_usd": Decimal("1"),
        "ai_monthly_requests_per_user": 1000,
        "ai_input_price_per_million": Decimal("0"),
        "ai_output_price_per_million": Decimal("0"),
        "ai_max_output_tokens": 64,
    }
    values.update(overrides)
    return Settings(**values)


@pytest.mark.asyncio
async def test_free_plan_daily_request_ceiling_is_enforced(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = zero_cost_settings()
    for _ in range(5):
        await reserve_ai_usage(db_session, user.id, "small prompt", settings)
    with pytest.raises(ApplicationError, match="daily AI request"):
        await reserve_ai_usage(db_session, user.id, "sixth prompt", settings)


@pytest.mark.asyncio
async def test_free_plan_monthly_token_reservation_is_enforced(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = zero_cost_settings()
    now = datetime.now(UTC)
    period_start = now.date().replace(day=1)
    for _ in range(6):
        db_session.add(
            AIUsageReservation(
                user_id=user.id,
                period_start=period_start,
                created_at=now - timedelta(days=1),
                reserved_cost_usd=Decimal("0"),
                reserved_tokens=9_000,
                provider_id="openai_compatible",
                model_id="fake-model",
                input_price_per_million=Decimal("0"),
                output_price_per_million=Decimal("0"),
                status="reserved",
            )
        )
    await db_session.flush()
    with pytest.raises(ApplicationError, match="monthly AI token"):
        await reserve_ai_usage(db_session, user.id, "small prompt", settings)


@pytest.mark.asyncio
async def test_reservation_snapshots_plan_tokens_provider_and_model(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = zero_cost_settings()
    reservation_id = await reserve_ai_usage(
        db_session,
        user.id,
        "Architectural question",
        settings,
        provider_id="openai_compatible",
        model_id="fake-vision-model",
    )
    row = await db_session.get(AIUsageReservation, reservation_id)
    assert row is not None
    assert row.provider_id == "openai_compatible"
    assert row.model_id == "fake-vision-model"
    assert row.reserved_tokens >= 64


@pytest.mark.asyncio
async def test_free_plan_daily_token_ceiling_is_enforced(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = zero_cost_settings()
    with pytest.raises(ApplicationError, match="daily AI token"):
        await reserve_ai_usage(db_session, user.id, "x" * 2_500, settings)


@pytest.mark.asyncio
async def test_free_plan_daily_spend_ceiling_is_enforced(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = zero_cost_settings(
        ai_input_price_per_million=Decimal("10"),
        ai_output_price_per_million=Decimal("10"),
    )
    with pytest.raises(ApplicationError, match="daily AI spending"):
        await reserve_ai_usage(db_session, user.id, "x" * 2_000, settings)


@pytest.mark.asyncio
async def test_reservation_persists_model_specific_price_snapshot(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = zero_cost_settings(
        ai_model_pricing_json=(
            '{"premium-model":{"input_price_per_million":"10",'
            '"output_price_per_million":"20"}}'
        )
    )
    billing_settings = settings_for_model(settings, "premium-model")
    reservation_id = await reserve_ai_usage(
        db_session,
        user.id,
        "price snapshot test",
        billing_settings,
        provider_id="openrouter",
        model_id="premium-model",
    )
    row = await db_session.get(AIUsageReservation, reservation_id)
    assert row is not None
    assert row.provider_id == "openrouter"
    assert row.model_id == "premium-model"
    assert row.input_price_per_million == Decimal("10")
    assert row.output_price_per_million == Decimal("20")
