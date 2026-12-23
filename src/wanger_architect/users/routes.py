import hmac
import secrets
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from wanger_architect.core.config import get_settings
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
    AccountDeletionRequest,
    AuthResponse,
    DeviceSessionListResponse,
    GoogleChallengeResponse,
    GoogleLoginRequest,
    PreferencesUpdate,
    RefreshRequest,
    TelegramLinkRequest,
    UserResponse,
)
from wanger_architect.users.service import (
    delete_account,
    issue_refresh_token,
    link_telegram_identity,
    list_device_sessions,
    login_with_google,
    revoke_all_device_sessions,
    revoke_device_session,
    revoke_session,
    rotate_refresh_token,
    unlink_telegram_identity,
)
from wanger_architect.users.telegram import verify_telegram_init_data

router = APIRouter(prefix="/auth", tags=["authentication"])


def rate_limit_client_host(request: Request) -> str:
    trusted_client_ip = getattr(request.state, "trusted_client_ip", None)
    if isinstance(trusted_client_ip, str) and trusted_client_ip:
        return trusted_client_ip
    return request.client.host if request.client else "unknown"


@router.get("/csrf")
async def get_csrf_token(request: Request, response: Response) -> dict[str, str]:
    """Expose the readable double-submit token to an allowed frontend origin."""
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    token = request.cookies.get("wanger_csrf")
    if not token:
        raise ApplicationError("csrf_token_unavailable", "CSRF token is unavailable", 401)
    return {"csrf_token": token}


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
    client_host = rate_limit_client_host(request)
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
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthResponse:
    client_host = rate_limit_client_host(request)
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
    device_session_id = uuid.uuid4()
    user, raw_token, ttl = await login_with_google(
        session, identity, payload.channel, telegram_id=telegram_id, commit=False,
        device_session_id=device_session_id,
    )
    refresh_token, refresh_ttl = await issue_refresh_token(
        session, user, payload.channel, commit=False, family_id=device_session_id
    )
    try:
        # User creation/identity linking, access session, refresh family and audit
        # records must either all persist or all roll back.
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ApplicationError(
            "identity_conflict", "Authentication could not be completed safely", 409
        ) from exc
    await session.refresh(user)
    csrf_token: str | None = None
    if payload.channel == "browser":
        csrf_token = secrets.token_urlsafe(32)
        secure = get_settings().app_env in {"staging", "production"}
        response.set_cookie(
            "wanger_refresh",
            refresh_token,
            httponly=True,
            secure=secure,
            samesite="lax",
            max_age=refresh_ttl,
            path="/api/v1/auth/refresh",
        )
        response.set_cookie(
            "wanger_csrf",
            csrf_token,
            httponly=False,
            secure=secure,
            samesite="strict",
            max_age=refresh_ttl,
            path="/api/v1/auth",
        )
    return AuthResponse(
        access_token=raw_token,
        refresh_token=refresh_token if payload.channel == "telegram_mini_app" else None,
        csrf_token=csrf_token,
        expires_in=ttl,
        refresh_expires_in=refresh_ttl,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=AuthResponse)
async def refresh_session(
    request: Request,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
    payload: RefreshRequest | None = None,
) -> AuthResponse:
    cookie_token = request.cookies.get("wanger_refresh")
    csrf_token: str | None = None
    if cookie_token is not None:
        csrf_cookie = request.cookies.get("wanger_csrf", "")
        csrf_header = request.headers.get("X-CSRF-Token", "")
        if not csrf_cookie or not csrf_header or not hmac.compare_digest(
            csrf_cookie, csrf_header
        ):
            raise ApplicationError("csrf_validation_failed", "CSRF validation failed", 403)
        raw_refresh_token = cookie_token
    elif payload is not None:
        raw_refresh_token = payload.refresh_token
    else:
        raise ApplicationError("refresh_token_required", "Authentication is required", 401)

    expected_channel = "browser" if cookie_token else "telegram_mini_app"
    user, access_token, next_refresh, access_ttl, refresh_ttl = await rotate_refresh_token(
        session, raw_refresh_token, expected_channel=expected_channel
    )
    if cookie_token is not None:
        csrf_token = secrets.token_urlsafe(32)
        secure = get_settings().app_env in {"staging", "production"}
        response.set_cookie(
            "wanger_refresh",
            next_refresh,
            httponly=True,
            secure=secure,
            samesite="lax",
            max_age=refresh_ttl,
            path="/api/v1/auth/refresh",
        )
        response.set_cookie(
            "wanger_csrf",
            csrf_token,
            httponly=False,
            secure=secure,
            samesite="strict",
            max_age=refresh_ttl,
            path="/api/v1/auth",
        )
    return AuthResponse(
        access_token=access_token,
        refresh_token=next_refresh if cookie_token is None else None,
        csrf_token=csrf_token,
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


@router.get("/sessions", response_model=DeviceSessionListResponse)
async def get_device_sessions(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DeviceSessionListResponse:
    return DeviceSessionListResponse(sessions=await list_device_sessions(session, user))


@router.delete("/sessions", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_device_sessions(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await revoke_all_device_sessions(session, user)


@router.delete("/sessions/{family_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_device_session(
    family_id: uuid.UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await revoke_device_session(session, user, family_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    context: Annotated[tuple[User, UserSession], Depends(current_user_context)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
) -> None:
    await revoke_session(session, context[0], context[1])
    response.delete_cookie("wanger_refresh", path="/api/v1/auth/refresh")
    response.delete_cookie("wanger_csrf", path="/api/v1/auth")


@router.post("/delete-account", status_code=status.HTTP_204_NO_CONTENT)
async def request_account_deletion(
    payload: AccountDeletionRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
) -> None:
    if payload.confirmation != "DELETE MY ACCOUNT":
        raise ApplicationError(
            "deletion_confirmation_required", "Explicit confirmation is required", 400
        )
    await delete_account(session, user)
    response.delete_cookie("wanger_refresh", path="/api/v1/auth/refresh")
    response.delete_cookie("wanger_csrf", path="/api/v1/auth")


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
