from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wanger_architect.ai.models import AIConversation
from wanger_architect.core.config import get_settings
from wanger_architect.workers.runner import register_handler


@register_handler("maintenance.purge_expired_ai_conversations")
async def purge_expired_ai_conversations(payload: dict[str, object]) -> None:
    """Delete expired conversations; the database cascade removes their messages."""
    if payload:
        raise ValueError("unexpected_maintenance_payload")
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True, pool_size=1)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                await session.execute(
                    delete(AIConversation).where(
                        AIConversation.expires_at <= datetime.now(UTC)
                    )
                )
    finally:
        await engine.dispose()
