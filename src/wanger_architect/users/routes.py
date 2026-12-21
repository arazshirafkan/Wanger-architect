from typing import Annotated

from fastapi import APIRouter, Depends, status
from starlette.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.dependencies import current_user, current_user_context
from wanger_architect.users.google import verify_google_id_token
from wanger_architect.users.models import User, UserSession
from wanger_architect.users.schemas import (
    AuthResponse,
    GoogleLoginRequest,
    TelegramLinkRequest,
    UserResponse,
)
from wanger_architect.users.service import (
    link_telegram_identity,
    login_with_google,
    revoke_session,
    unlink_telegram_identity,
)
from wanger_architect.users.telegram import verify_telegram_init_data

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/google", response_model=AuthResponse)
async def google_login(
    payload: GoogleLoginRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthResponse:
    identity = await run_in_threadpool(verify_google_id_token, payload.id_token)
    telegram_id = (
        verify_telegram_init_data(payload.init_data)
        if payload.channel == "telegram_mini_app" and payload.init_data
        else None
    )
    if payload.channel == "telegram_mini_app" and telegram_id is None:
        raise ApplicationError(
            "telegram_proof_required", "Telegram Mini App proof is required", 401
        )
    user, raw_token, ttl = await login_with_google(
        session, identity, payload.channel, telegram_id=telegram_id
    )
    return AuthResponse(
        access_token=raw_token,
        expires_in=ttl,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def me(user: Annotated[User, Depends(current_user)]) -> UserResponse:
    return UserResponse.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    context: Annotated[tuple[User, UserSession], Depends(current_user_context)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await revoke_session(session, context[0], context[1])


@router.post("/telegram/link", status_code=status.HTTP_204_NO_CONTENT)
async def telegram_link(
    payload: TelegramLinkRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await link_telegram_identity(session, user, payload.init_data)


@router.post("/telegram/unlink", status_code=status.HTTP_204_NO_CONTENT)
async def telegram_unlink(
    payload: TelegramLinkRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await unlink_telegram_identity(session, user, payload.init_data)
