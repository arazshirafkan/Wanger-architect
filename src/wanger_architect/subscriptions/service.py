import json
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.capabilities import PLANS, Plan, plan_for_user
from wanger_architect.core.config import Settings
from wanger_architect.subscriptions.models import UserSubscription


async def effective_plan_for_user(
    session: AsyncSession, user_id: UUID, settings: Settings
) -> Plan:
    """Resolve server-side admin override first, then an unexpired paid subscription."""
    assigned = plan_for_user(user_id, settings)
    try:
        overrides = json.loads(settings.ai_plan_overrides_json or "{}")
    except json.JSONDecodeError:
        overrides = {}
    if isinstance(overrides, dict) and str(user_id) in overrides:
        return assigned
    subscription = await session.scalar(
        select(UserSubscription).where(UserSubscription.user_id == user_id)
    )
    if (
        subscription is not None
        and subscription.status == "active"
        and subscription.plan_key in PLANS
        and (
            subscription.current_period_end is None
            or subscription.current_period_end > datetime.now(UTC)
        )
    ):
        return PLANS[subscription.plan_key]
    return PLANS["free"]
