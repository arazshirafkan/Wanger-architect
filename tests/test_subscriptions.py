from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.config import Settings
from wanger_architect.core.database import get_session
from wanger_architect.main import app
from wanger_architect.subscriptions.models import UserSubscription
from wanger_architect.subscriptions.routes import _plan_payload, _subscription_payload
from wanger_architect.subscriptions.service import effective_plan_for_user
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User


def test_catalog_plan_limits_are_explicit_and_prices_are_not_invented() -> None:
    for key in ("free", "student", "professional", "studio"):
        plan = _plan_payload(key)
        assert plan["id"] == key
        assert plan["monthly_price"] is None
        assert plan["currency"] is None
        assert int(plan["limits"]["ai_monthly_requests"]) > 0
        assert int(plan["limits"]["ai_monthly_tokens"]) > 0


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


def test_cancel_flag_preserves_access_until_period_end() -> None:
    subscription = UserSubscription(
        id=uuid4(), user_id=uuid4(), plan_key="student", status="active",
        provider="sandbox", current_period_start=datetime.now(UTC) - timedelta(days=2),
        current_period_end=datetime.now(UTC) + timedelta(days=28), cancel_at_period_end=True,
    )
    state = _subscription_payload(subscription)
    assert state["plan"] == "student"
    assert state["status"] == "active"
    assert state["cancel_at_period_end"] is True

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.main import app
from wanger_architect.subscriptions.service import effective_plan_for_user
from wanger_architect.ai.capabilities import PLANS
from wanger_architect.core.config import Settings
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User

@pytest.mark.asyncio
async def test_subscription_sandbox_checkout_and_cancel_lifecycle(db_session: AsyncSession, monkeypatch) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.commit()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("BILLING_SIMULATION_ENABLED", "true")

    async def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            catalog = await client.get("/api/v1/subscription/plans")
            assert catalog.status_code == 200
            assert catalog.json()["billing_status"] == "sandbox_available"
            assert [item["id"] for item in catalog.json()["plans"]] == [
                "free", "student", "professional", "studio"
            ]
            checkout = await client.post(
                "/api/v1/subscription/checkout", json={"plan": "professional"}
            )
            assert checkout.status_code == 200
            assert checkout.json()["simulation"] is True
            assert checkout.json()["subscription"]["plan"] == "professional"
            assert "No money was charged" in checkout.json()["notice"]

            effective = await effective_plan_for_user(
                db_session, owner.id, Settings(ai_plan_overrides_json="{}")
            )
            assert effective.key == "professional"
            current = await client.get("/api/v1/subscription/me")
            assert current.json()["subscription"]["provider"] == "sandbox"

            canceled = await client.post(
                "/api/v1/subscription/cancel", json={"confirm": True}
            )
            assert canceled.status_code == 200
            assert canceled.json()["subscription"]["cancel_at_period_end"] is True
            still_active = await effective_plan_for_user(
                db_session, owner.id, Settings(ai_plan_overrides_json="{}")
            )
            assert still_active.key == "professional"
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


@pytest.mark.asyncio
async def test_subscription_checkout_fails_closed_without_sandbox(db_session, monkeypatch) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.commit()
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("BILLING_SIMULATION_ENABLED", "true")

    async def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/subscription/checkout", json={"plan": "studio"}
            )
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "billing_unavailable"
            assert await db_session.scalar(select(UserSubscription).where(UserSubscription.user_id == owner.id)) is None
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


@pytest.mark.asyncio
async def test_explicit_server_plan_override_takes_precedence(db_session: AsyncSession) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.flush()
    db_session.add(
        UserSubscription(
            user_id=owner.id, plan_key="studio", status="active", provider="sandbox",
            current_period_end=datetime.now(UTC) + timedelta(days=20),
        )
    )
    await db_session.flush()
    settings = Settings(ai_plan_overrides_json='{"' + str(owner.id) + '":"student"}')
    effective = await effective_plan_for_user(db_session, owner.id, settings)
    assert effective.key == "student"
