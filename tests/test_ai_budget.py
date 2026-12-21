from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select

from wanger_architect.ai.budget import (
    finalize_ai_usage,
    mark_ai_usage_unknown,
    reconcile_unknown_ai_usage,
    reserve_ai_usage,
)
from wanger_architect.ai.models import AIUsageReservation
from wanger_architect.core.config import Settings
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.models import User


def budget_settings(**kwargs) -> Settings:
    values = {
        "ai_enabled": True,
        "ai_api_key": "server-secret",
        "ai_model": "test-model",
        "ai_monthly_budget_usd": Decimal("1"),
        "ai_monthly_requests_per_user": 2,
        "ai_input_price_per_million": Decimal("1"),
        "ai_output_price_per_million": Decimal("2"),
    }
    values.update(kwargs)
    return Settings(**values)


@pytest.mark.asyncio
async def test_ai_usage_reservation_is_reconciled_with_actual_provider_usage(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()

    reservation_id = await reserve_ai_usage(db_session, user.id, "Short prompt", budget_settings())
    reservation = await db_session.get(AIUsageReservation, reservation_id)
    assert reservation is not None
    assert reservation.status == "reserved"
    assert reservation.reserved_cost_usd > 0
    assert reservation.input_price_per_million == Decimal("1")
    assert reservation.output_price_per_million == Decimal("2")

    actual = await finalize_ai_usage(db_session, reservation_id, 100, 50)
    await db_session.commit()
    assert actual == Decimal("0.0002")

    await db_session.refresh(reservation)
    assert reservation.status == "completed"
    assert reservation.input_tokens == 100
    assert reservation.output_tokens == 50
    assert reservation.actual_cost_usd == Decimal("0.0002")
    assert reservation.reserved_cost_usd == actual


@pytest.mark.asyncio
async def test_ai_monthly_user_quota_blocks_second_reservation(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = budget_settings(ai_monthly_requests_per_user=1)

    await reserve_ai_usage(db_session, user.id, "First prompt", settings)
    with pytest.raises(ApplicationError, match="monthly AI request allowance"):
        await reserve_ai_usage(db_session, user.id, "Second prompt", settings)


@pytest.mark.asyncio
async def test_ai_global_budget_blocks_reservation_before_provider_call(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = budget_settings(ai_monthly_budget_usd=Decimal("0.000001"))

    with pytest.raises(ApplicationError, match="shared monthly AI budget"):
        await reserve_ai_usage(db_session, user.id, "A prompt", settings)

    rows = (
        await db_session.scalars(
            select(AIUsageReservation).where(AIUsageReservation.user_id == user.id)
        )
    ).all()
    assert rows == []


@pytest.mark.asyncio
async def test_operator_can_reconcile_unknown_usage_and_release_unused_reserve(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = budget_settings()
    reservation_id = await reserve_ai_usage(
        db_session, user.id, "A longer prompt for reservation", settings
    )
    await mark_ai_usage_unknown(db_session, reservation_id)

    reservation = await db_session.get(AIUsageReservation, reservation_id)
    assert reservation is not None
    original_reserve = reservation.reserved_cost_usd
    assert reservation.status == "unknown"

    actual = await reconcile_unknown_ai_usage(db_session, reservation_id, 100, 50)
    await db_session.commit()
    await db_session.refresh(reservation)

    assert actual == Decimal("0.0002")
    assert reservation.status == "completed"
    assert reservation.input_tokens == 100
    assert reservation.output_tokens == 50
    assert reservation.actual_cost_usd == actual
    assert reservation.reserved_cost_usd == actual
    assert reservation.reserved_cost_usd < original_reserve


@pytest.mark.asyncio
async def test_operator_cannot_reconcile_a_known_or_missing_reservation(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = budget_settings()
    reservation_id = await reserve_ai_usage(db_session, user.id, "Known usage", settings)

    with pytest.raises(ApplicationError, match="Only unknown"):
        await reconcile_unknown_ai_usage(db_session, reservation_id, 100, 50, settings)

    with pytest.raises(ApplicationError, match="not found"):
        await reconcile_unknown_ai_usage(db_session, uuid4(), 100, 50)



@pytest.mark.asyncio
async def test_zero_price_provider_can_reserve_without_spend(db_session) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = budget_settings(
        ai_input_price_per_million=Decimal("0"),
        ai_output_price_per_million=Decimal("0"),
    )

    reservation_id = await reserve_ai_usage(db_session, user.id, "Free provider prompt", settings)
    reservation = await db_session.get(AIUsageReservation, reservation_id)

    assert reservation is not None
    assert reservation.reserved_cost_usd == Decimal("0E-8")
    assert reservation.input_price_per_million == Decimal("0")
    assert reservation.output_price_per_million == Decimal("0")
