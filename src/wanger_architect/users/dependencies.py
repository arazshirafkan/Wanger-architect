from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.models import User, UserSession
from wanger_architect.users.service import get_active_session

bearer_scheme = HTTPBearer(auto_error=False)


async def current_user_context(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> tuple[User, UserSession]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApplicationError("authentication_required", "Google Sign-In is required", 401)
    return await get_active_session(session, credentials.credentials)


async def current_user(
    context: Annotated[tuple[User, UserSession], Depends(current_user_context)],
) -> User:
    return context[0]
