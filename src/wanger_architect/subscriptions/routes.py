from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.capabilities import PLANS
from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.subscriptions.models import UserSubscription
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/subscription", tags=["subscription"])


def _simulation_enabled() -> bool:
    return (
        os.getenv("BILLING_SIMULATION_ENABLED", "").lower() == "true"
        and os.getenv("APP_ENV", "development").lower() in {"test", "development"}
    )


PLAN_DESCRIPTIONS = {
    "free": "Core architecture workspace and a small AI allowance.",
    "student": "Expanded learning and individual project capacity.",
    "professional": "Higher limits for independent professional work.",
    "studio": "The highest current limits for small teams and studios.",
}


class CheckoutRequest(BaseModel):
    plan: Literal["student", "professional", "studio"]


class CancelRequest(BaseModel):
    confirm: bool = Field(default=False)


def _plan_payload(plan_key: str) -> dict[str, object]:
    plan = PLANS[plan_key]
    return {
        "id": plan.key,
        "description": PLAN_DESCRIPTIONS[plan.key],
        "monthly_price": None,
        "currency": None,
        "billing_available": _simulation_enabled(),
        "limits": {
            "ai_monthly_requests": plan.monthly_requests,
            "ai_monthly_tokens": plan.monthly_tokens,
            "ai_monthly_spend_usd": str(plan.monthly_spend_usd),
            "ai_daily_requests": plan.daily_requests,
            "ai_daily_tokens": plan.daily_tokens,
            "ai_daily_spend_usd": str(plan.daily_spend_usd),
            "ai_requests_per_minute": plan.requests_per_minute,
            "ai_max_output_tokens": plan.max_output_tokens,
            "max_image_bytes": plan.max_image_bytes,
        },
    }


def _subscription_payload(subscription: UserSubscription | None) -> dict[str, object]:
    now = datetime.now(UTC)
    if subscription is None:
        return {
            "plan": "free",
            "status": "free",
            "provider": "none",
            "current_period_start": None,
            "current_period_end": None,
            "cancel_at_period_end": False,
            "can_manage": True,
        }
    expired = (
        subscription.current_period_end is not None
        and subscription.current_period_end <= now
        and subscription.status in {"active", "canceled"}
    )
    plan = "free" if expired else subscription.plan_key
    status = "expired" if expired else subscription.status
    return {
        "plan": plan,
        "status": status,
        "provider": subscription.provider,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "cancel_at_period_end": subscription.cancel_at_period_end,
        "can_manage": True,
    }


async def _owned_subscription(session: AsyncSession, user: User) -> UserSubscription | None:
    return await session.scalar(
        select(UserSubscription).where(UserSubscription.user_id == user.id).with_for_update()
    )


@router.get("/plans")
async def list_subscription_plans() -> dict[str, object]:
    return {
        "plans": [_plan_payload(key) for key in ("free", "student", "professional", "studio")],
        "billing_status": (
            "sandbox_available" if _simulation_enabled() else "not_configured"
        ),
        "message": (
            "International payment processing is not configured. No real charge can be made."
        ),
    }


@router.get("/me")
async def get_my_subscription(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    subscription = await session.scalar(
        select(UserSubscription).where(UserSubscription.user_id == user.id)
    )
    state = _subscription_payload(subscription)
    return {
        "subscription": state,
        "plan": _plan_payload(str(state["plan"])),
        "billing_mode": (
            "sandbox"
            if subscription and subscription.provider == "sandbox"
            else "unavailable"
        ),
    }


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    # The sandbox can only mutate subscriptions in non-production environments.
    if not _simulation_enabled():
        raise ApplicationError(
            "billing_unavailable",
            "International payment processing is not configured. No subscription was changed.",
            503,
        )
    subscription = await _owned_subscription(session, user)
    now = datetime.now(UTC)
    if subscription is None:
        subscription = UserSubscription(user_id=user.id)
        session.add(subscription)
    subscription.plan_key = payload.plan
    subscription.status = "active"
    subscription.provider = "sandbox"
    subscription.provider_subscription_id = f"sandbox_{uuid.uuid4().hex}"
    subscription.current_period_start = now
    subscription.current_period_end = now + timedelta(days=30)
    subscription.cancel_at_period_end = False
    subscription.updated_at = now
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="subscription.sandbox_activated",
            metadata_json={"plan": payload.plan, "provider": "sandbox"},
        )
    )
    await session.commit()
    return {
        "subscription": _subscription_payload(subscription),
        "simulation": True,
        "notice": (
            "Sandbox-only activation. No money was charged "
            "and this is not a real paid subscription."
        ),
    }


@router.post("/cancel")
async def cancel_subscription(
    payload: CancelRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    if not payload.confirm:
        raise ApplicationError(
            "confirmation_required", "Confirm cancellation to continue.", 400
        )
    subscription = await _owned_subscription(session, user)
    if (
        subscription is None
        or subscription.status != "active"
        or subscription.plan_key == "free"
    ):
        raise ApplicationError(
            "subscription_not_active", "There is no active paid subscription.", 409
        )
    subscription.cancel_at_period_end = True
    subscription.updated_at = datetime.now(UTC)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="subscription.cancel_scheduled",
            metadata_json={"plan": subscription.plan_key},
        )
    )
    await session.commit()
    return {
        "subscription": _subscription_payload(subscription),
        "notice": "Cancellation is scheduled for the end of the current period.",
    }
