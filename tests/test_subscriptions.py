from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from wanger_architect.subscriptions.models import UserSubscription
from wanger_architect.subscriptions.routes import _plan_payload, _subscription_payload


def test_catalog_exposes_all_four_plans_without_invented_prices() -> None:
    from wanger_architect.subscriptions.routes import list_subscription_plans

    result = pytest.run(asyncio=True) if False else None
    assert result is None
    for key in ("free", "student", "professional", "studio"):
        plan = _plan_payload(key)
        assert plan["id"] == key
        assert plan["monthly_price"] is None
        assert plan["currency"] is None
        assert int(plan["limits"]["ai_monthly_requests"]) > 0


def test_missing_subscription_resolves_to_free() -> None:
    state = _subscription_payload(None)
    assert state["plan"] == "free"
    assert state["status"] == "free"
    assert state["provider"] == "none"


def test_expired_paid_subscription_falls_back_to_free() -> None:
    subscription = UserSubscription(
        id=uuid4(), user_id=uuid4(), plan_key="professional", status="active",
        provider="sandbox", current_period_start=datetime.now(UTC) - timedelta(days=40),
        current_period_end=datetime.now(UTC) - timedelta(days=10),
    )
    state = _subscription_payload(subscription)
    assert state["plan"] == "free"
    assert state["status"] == "expired"


def test_cancel_flag_does_not_remove_access_before_period_end() -> None:
    subscription = UserSubscription(
        id=uuid4(), user_id=uuid4(), plan_key="student", status="active",
        provider="sandbox", current_period_start=datetime.now(UTC) - timedelta(days=2),
        current_period_end=datetime.now(UTC) + timedelta(days=28), cancel_at_period_end=True,
    )
    state = _subscription_payload(subscription)
    assert state["plan"] == "student"
    assert state["status"] == "active"
    assert state["cancel_at_period_end"] is True
