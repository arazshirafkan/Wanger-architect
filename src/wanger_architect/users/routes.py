from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.redis import (
    consume_google_nonce,
    consume_rate_limit,
    issue_google_nonce,
)
from wanger_architect.users.dependencies import current_user, current_user_context
from wanger_architect.users.google import verify_google_id_token
from wanger_architect.users.models import AuditEvent, User, UserSession
from wanger_architect.users.schemas import (
    AuthResponse,
    GoogleChallengeResponse,
    GoogleLoginRequest,
    PreferencesUpdate,
    RefreshRequest,
    TelegramLinkRequest,
    UserResponse,
)
from wanger_architect.users.service import (
    issue_refresh_token,
    link_telegram_identity,
    login_with_google,
    revoke_session,
    rotate_refresh_token,
    unlink_telegram_identity,
)
from wanger_architect.users.telegram import verify_telegram_init_data

router = APIRouter(prefix="/auth", tags=["authentication"])


async def enforce_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    try:
        allowed = await consume_rate_limit(key, limit, window_seconds)
    except Exception as exc:
        raise ApplicationError(
            "authentication_temporarily_unavailable",
            "Authentication is temporarily unavailable",
            503,
        ) from exc
    if not allowed:
        raise ApplicationError("rate_limit_exceeded", "Too many attempts. Try again later.", 429)


@router.post("/google/challenge", response_model=GoogleChallengeResponse)
async def google_challenge(request: Request) -> GoogleChallengeResponse:
    client_host = request.client.host if request.client else "unknown"
    await enforce_rate_limit(f"auth:google-challenge:{client_host}", 10, 60)
    try:
        nonce = await issue_google_nonce()
    except Exception as exc:
        raise ApplicationError(
            "authentication_temporarily_unavailable",
            "Authentication is temporarily unavailable",
            503,
        ) from exc
    return GoogleChallengeResponse(nonce=nonce)


@router.post("/google", response_model=AuthResponse)
async def google_login(
    payload: GoogleLoginRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthResponse:
    client_host = request.client.host if request.client else "unknown"
    await enforce_rate_limit(f"auth:google:{client_host}", 10, 60)
    identity = await run_in_threadpool(
        verify_google_id_token, payload.id_token, payload.nonce
    )
    try:
        nonce_consumed = await consume_google_nonce(payload.nonce)
    except Exception as exc:
        raise ApplicationError(
            "authentication_temporarily_unavailable",
            "Authentication is temporarily unavailable",
            503,
        ) from exc
    if not nonce_consumed:
        raise ApplicationError("invalid_google_nonce", "Google authentication failed", 401)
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
    refresh_token, refresh_ttl = await issue_refresh_token(session, user, payload.channel)
    return AuthResponse(
        access_token=raw_token,
        refresh_token=refresh_token,
        expires_in=ttl,
        refresh_expires_in=refresh_ttl,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=AuthResponse)
async def refresh_session(
    payload: RefreshRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthResponse:
    user, access_token, refresh_token, access_ttl, refresh_ttl = await rotate_refresh_token(
        session, payload.refresh_token
    )
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=access_ttl,
        refresh_expires_in=refresh_ttl,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def me(user: Annotated[User, Depends(current_user)]) -> UserResponse:
    return UserResponse.model_validate(user)


@router.patch("/preferences", response_model=UserResponse)
async def update_preferences(
    payload: PreferencesUpdate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    user.preferred_language = payload.preferred_language
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="account.preferences_updated",
            metadata_json={"preferred_language": payload.preferred_language},
        )
    )
    await session.commit()
    await session.refresh(user)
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
    await enforce_rate_limit(f"auth:telegram-link:{user.id}", 10, 60)
    await link_telegram_identity(session, user, payload.init_data)


@router.post("/telegram/unlink", status_code=status.HTTP_204_NO_CONTENT)
async def telegram_unlink(
    payload: TelegramLinkRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await enforce_rate_limit(f"auth:telegram-unlink:{user.id}", 5, 60)
    await unlink_telegram_identity(session, user, payload.init_data)
