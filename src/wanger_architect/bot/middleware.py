from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from sqlalchemy import select

from wanger_architect.core.database import get_session
from wanger_architect.core.redis import consume_rate_limit
from wanger_architect.users.models import AuthIdentity, User


class WangerAccountMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        telegram_user = getattr(event, "from_user", None)
        if telegram_user is None:
            data["wanger_user"] = None
            return await handler(event, data)

        try:
            allowed = await consume_rate_limit(
                f"bot:telegram:{telegram_user.id}",
                limit=20,
                window_seconds=60,
            )
        except Exception:
            if isinstance(event, Message):
                await event.answer("The service is temporarily unavailable. Please try again.")
            return None

        if not allowed:
            if isinstance(event, Message):
                await event.answer("Too many requests. Please wait a moment.")
            return None

        linked_user: User | None = None
        async for session in get_session():
            linked_user = await session.scalar(
                select(User)
                .join(AuthIdentity, AuthIdentity.user_id == User.id)
                .where(
                    AuthIdentity.provider == "telegram",
                    AuthIdentity.external_id == str(telegram_user.id),
                    User.status == "active",
                )
            )
        data["wanger_user"] = linked_user
        return await handler(event, data)
