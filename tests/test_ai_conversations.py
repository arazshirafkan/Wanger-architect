from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.models import AIConversation, AIMessage, AIUsageReservation
from wanger_architect.ai.routes import (
    _bounded_context,
    _owned_conversation,
    _purge_expired_conversations,
)
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.google import GoogleIdentity
from wanger_architect.users.models import User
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
