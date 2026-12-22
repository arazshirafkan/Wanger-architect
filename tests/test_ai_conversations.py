from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.budget import reserve_ai_usage
from wanger_architect.ai.models import AIConversation, AIMessage, AIUsageReservation
from wanger_architect.ai.routes import (
    _bounded_context,
    _owned_conversation,
    _purge_expired_conversations,
    _purge_all_expired_conversations,
    _release_unused_ai_reservation,
)
from wanger_architect.core.config import Settings
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.google import GoogleIdentity
from wanger_architect.users.models import AuditEvent, User
from wanger_architect.users.service import delete_account, login_with_google


@pytest.mark.asyncio
async def test_conversation_access_is_owner_scoped(db_session: AsyncSession) -> None:
    owner = User()
    other = User()
    db_session.add_all([owner, other])
    await db_session.flush()
    conversation = AIConversation(
        user_id=owner.id,
        title="Private design discussion",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    db_session.add(conversation)
    await db_session.commit()

    assert (await _owned_conversation(db_session, owner, conversation.id)).id == conversation.id
    with pytest.raises(ApplicationError) as error:
        await _owned_conversation(db_session, other, conversation.id)
    assert error.value.status_code == 404


@pytest.mark.asyncio
async def test_expired_conversations_are_purged_with_their_messages(
    db_session: AsyncSession,
) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    expired = AIConversation(
        user_id=user.id,
        title="Expired",
        created_at=datetime.now(UTC) - timedelta(days=31),
        updated_at=datetime.now(UTC) - timedelta(days=31),
        expires_at=datetime.now(UTC) - timedelta(seconds=1),
    )
    db_session.add(expired)
    await db_session.flush()
    db_session.add(
        AIMessage(conversation_id=expired.id, role="user", content="Private prompt")
    )
    await db_session.commit()

    await _purge_expired_conversations(db_session, user)
    await db_session.commit()

    assert await db_session.scalar(
        select(func.count(AIConversation.id)).where(AIConversation.user_id == user.id)
    ) == 0
    assert await db_session.scalar(
        select(func.count(AIMessage.id)).where(AIMessage.conversation_id == expired.id)
    ) == 0


def test_conversation_context_is_bounded_by_message_count_and_characters() -> None:
    now = datetime.now(UTC)
    messages = [
        AIMessage(
            id=uuid4(),
            conversation_id=uuid4(),
            role="user" if index % 2 == 0 else "assistant",
            content=f"{index}:" + ("x" * 1500),
            created_at=now + timedelta(seconds=index),
        )
        for index in range(30)
    ]

    context = _bounded_context(messages)

    assert len(context) == 14
    assert sum(len(item["content"]) for item in context) <= 20_000
    assert context[-1]["content"].startswith("29:")


@pytest.mark.asyncio
async def test_account_deletion_purges_ai_content_and_anonymizes_usage(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = type(
        "SettingsStub",
        (),
        {"session_ttl_seconds": 900, "refresh_ttl_seconds": 86400, "admin_google_subs": []},
    )()
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-ai-delete-sub", "ai-delete@example.test", "AI Delete"),
        "browser",
    )
    conversation = AIConversation(
        user_id=user.id,
        title="Sensitive topic",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    db_session.add(conversation)
    await db_session.flush()
    db_session.add_all(
        [
            AIMessage(
                conversation_id=conversation.id,
                role="user",
                content="Do not retain this after account deletion.",
            ),
            AIUsageReservation(
                user_id=user.id,
                period_start=datetime.now(UTC).date().replace(day=1),
                reserved_cost_usd=Decimal("0.01"),
                input_price_per_million=Decimal("1"),
                output_price_per_million=Decimal("2"),
                status="unknown",
            ),
        ]
    )
    await db_session.commit()

    await delete_account(db_session, user)

    assert await db_session.scalar(
        select(func.count(AIConversation.id)).where(AIConversation.user_id == user.id)
    ) == 0
    assert await db_session.scalar(
        select(func.count(AIMessage.id)).where(AIMessage.conversation_id == conversation.id)
    ) == 0
    reservation = await db_session.scalar(select(AIUsageReservation))
    assert reservation is not None
    assert reservation.user_id is None



@pytest.mark.asyncio
async def test_unused_reservation_is_released_without_provider_cost(
    db_session: AsyncSession,
) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    settings = Settings(
        ai_enabled=True,
        ai_api_key="server-secret",
        ai_model="test-model",
        ai_monthly_budget_usd=Decimal("1"),
        ai_monthly_requests_per_user=5,
        ai_input_price_per_million=Decimal("1"),
        ai_output_price_per_million=Decimal("2"),
    )
    reservation_id = await reserve_ai_usage(db_session, user.id, "Retry this turn", settings)

    await _release_unused_ai_reservation(db_session, reservation_id)

    reservation = await db_session.get(AIUsageReservation, reservation_id)
    assert reservation is not None
    assert reservation.status == "completed"
    assert reservation.input_tokens == 0
    assert reservation.output_tokens == 0
    assert reservation.actual_cost_usd == Decimal("0E-8")
    assert reservation.reserved_cost_usd == Decimal("0E-8")



@pytest.mark.asyncio
async def test_global_expiry_cleanup_removes_inactive_users_content_and_audits_count(
    db_session: AsyncSession,
) -> None:
    inactive_owner = User(status="disabled")
    active_owner = User()
    db_session.add_all([inactive_owner, active_owner])
    await db_session.flush()
    now = datetime.now(UTC)
    expired = AIConversation(
        user_id=inactive_owner.id,
        title="Inactive expired conversation",
        created_at=now - timedelta(days=31),
        updated_at=now - timedelta(days=31),
        expires_at=now - timedelta(seconds=1),
    )
    retained = AIConversation(
        user_id=active_owner.id,
        title="Still retained",
        created_at=now,
        updated_at=now,
        expires_at=now + timedelta(days=30),
    )
    db_session.add_all([expired, retained])
    await db_session.flush()
    db_session.add(
        AIMessage(
            conversation_id=expired.id,
            role="user",
            content="Must be physically removed.",
        )
    )
    await db_session.commit()

    deleted_count = await _purge_all_expired_conversations(db_session, None)

    assert deleted_count == 1
    assert await db_session.get(AIConversation, expired.id) is None
    assert await db_session.get(AIConversation, retained.id) is not None
    assert await db_session.scalar(
        select(func.count(AIMessage.id)).where(AIMessage.conversation_id == expired.id)
    ) == 0
    audit = await db_session.scalar(
        select(AuditEvent).where(AuditEvent.event_type == "ai.expired_conversations_purged")
    )
    assert audit is not None
    assert audit.actor_user_id is None
    assert audit.metadata_json == {"deleted_count": 1}
