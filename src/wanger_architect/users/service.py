import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.models import AIConversation, AIUsageReservation
from wanger_architect.core.config import get_settings
from wanger_architect.core.errors import ApplicationError
from wanger_architect.documents.models import StoredFile
from wanger_architect.projects.models import Project
from wanger_architect.users.google import GoogleIdentity
from wanger_architect.users.models import AuditEvent, AuthIdentity, RefreshToken, User, UserSession
from wanger_architect.users.telegram import verify_telegram_init_data


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def login_with_google(
    session: AsyncSession,
    identity: GoogleIdentity,
    channel: str,
    telegram_id: str | None = None,
    *,
    commit: bool = True,
    device_session_id: uuid.UUID | None = None,
) -> tuple[User, str, int]:
    settings = get_settings()
    desired_role = "admin" if identity.subject in settings.admin_google_subs else "user"
    existing = await session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "google", AuthIdentity.external_id == identity.subject
        )
    )
    if existing is None:
        user = User(email=identity.email, display_name=identity.display_name, role=desired_role)
        session.add(user)
        await session.flush()
        session.add(
            AuthIdentity(provider="google", external_id=identity.subject, user_id=user.id)
        )
        session.add(
            AuditEvent(
                actor_user_id=user.id,
                target_user_id=user.id,
                event_type="account.created",
                metadata_json={"provider": "google"},
            )
        )
        if desired_role == "admin":
            session.add(
                AuditEvent(
                    actor_user_id=user.id,
                    target_user_id=user.id,
                    event_type="account.role_bootstrapped",
                    metadata_json={"role": "admin"},
                )
            )
    else:
        existing_user = await session.get(User, existing.user_id)
        if existing_user is None or existing_user.status != "active":
            raise ApplicationError("account_unavailable", "This account is unavailable", 403)
        user = existing_user
        # Email and display name are mutable profile fields, never identity keys.
        if identity.email is not None:
            user.email = identity.email
        if identity.display_name is not None:
            user.display_name = identity.display_name
        if user.role != desired_role:
            user.role = desired_role
            session.add(
                AuditEvent(
                    actor_user_id=user.id,
                    target_user_id=user.id,
                    event_type="account.role_changed",
                    metadata_json={"role": desired_role},
                )
            )

    if telegram_id is not None:
        telegram_identity = await session.scalar(
            select(AuthIdentity).where(
                AuthIdentity.provider == "telegram",
                AuthIdentity.external_id == telegram_id,
            )
        )
        account_telegram_identity = await session.scalar(
            select(AuthIdentity).where(
                AuthIdentity.provider == "telegram",
                AuthIdentity.user_id == user.id,
            )
        )
        if telegram_identity is not None and telegram_identity.user_id != user.id:
            raise ApplicationError(
                "telegram_identity_conflict",
                "This Telegram account is already linked to another Wanger account",
                409,
            )
        if (
            account_telegram_identity is not None
            and account_telegram_identity.external_id != telegram_id
        ):
            raise ApplicationError(
                "telegram_account_already_linked",
                "A different Telegram account is already linked",
                409,
            )
        if telegram_identity is None:
            session.add(
                AuthIdentity(provider="telegram", external_id=telegram_id, user_id=user.id)
            )
            session.add(
                AuditEvent(
                    actor_user_id=user.id,
                    target_user_id=user.id,
                    event_type="identity.telegram_linked",
                    metadata_json={},
                )
            )

    raw_token = secrets.token_urlsafe(32)
    ttl = settings.session_ttl_seconds
    family_id = device_session_id or uuid.uuid4()
    user_session = UserSession(
        user_id=user.id,
        family_id=family_id,
        token_hash=hash_session_token(raw_token),
        channel=channel,
        expires_at=datetime.now(UTC) + timedelta(seconds=ttl),
    )
    session.add(user_session)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="session.created",
            metadata_json={"channel": channel},
        )
    )
    if commit:
        try:
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise ApplicationError(
                "identity_conflict", "This identity could not be linked safely", 409
            ) from exc
        await session.refresh(user)
    else:
        await session.flush()
    return user, raw_token, ttl


async def get_active_session(session: AsyncSession, raw_token: str) -> tuple[User, UserSession]:
    token_hash = hash_session_token(raw_token)
    user_session = await session.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.now(UTC),
        )
    )
    if user_session is None:
        raise ApplicationError("invalid_session", "Authentication is required", 401)
    user = await session.get(User, user_session.user_id)
    if user is None or user.status != "active":
        raise ApplicationError("account_unavailable", "This account is unavailable", 403)

    # Persist last activity at most once every five minutes to avoid a write
    # on every authenticated API request.
    now = datetime.now(UTC)
    if user_session.last_used_at is None or user_session.last_used_at <= now - timedelta(minutes=5):
        user_session.last_used_at = now
        await session.commit()
        await session.refresh(user_session)
    return user, user_session


async def revoke_session(session: AsyncSession, user: User, user_session: UserSession) -> None:
    await revoke_device_session(session, user, user_session.family_id)


async def list_device_sessions(session: AsyncSession, user: User) -> list[dict[str, object]]:
    rows = await session.execute(
        select(
            RefreshToken.family_id,
            RefreshToken.channel,
            func.min(RefreshToken.created_at).label("created_at"),
            func.max(RefreshToken.expires_at).label("expires_at"),
            func.max(RefreshToken.revoked_at).label("revoked_at"),
            func.max(UserSession.last_used_at).label("last_used_at"),
        )
        .outerjoin(
            UserSession,
            (UserSession.family_id == RefreshToken.family_id)
            & (UserSession.user_id == RefreshToken.user_id),
        )
        .where(RefreshToken.user_id == user.id)
        .group_by(RefreshToken.family_id, RefreshToken.channel)
        .order_by(func.max(RefreshToken.created_at).desc())
        .limit(50)
    )
    return [
        {
            "family_id": row.family_id,
            "channel": row.channel,
            "created_at": row.created_at,
            "last_used_at": row.last_used_at,
            "expires_at": row.expires_at,
            "revoked_at": row.revoked_at,
        }
        for row in rows
    ]


async def revoke_all_device_sessions(session: AsyncSession, user: User) -> None:
    now = datetime.now(UTC)
    await session.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    session.add(AuditEvent(
        actor_user_id=user.id, target_user_id=user.id,
        event_type="session.all_revoked", metadata_json={"method": "self_service"},
    ))
    await session.commit()


async def revoke_device_session(session: AsyncSession, user: User, family_id: uuid.UUID) -> None:
    family = await session.scalar(
        select(RefreshToken.id).where(
            RefreshToken.user_id == user.id, RefreshToken.family_id == family_id
        ).limit(1)
    )
    if family is None:
        raise ApplicationError("session_not_found", "Session not found", 404)
    now = datetime.now(UTC)
    await session.execute(
        update(UserSession).where(
            UserSession.user_id == user.id, UserSession.family_id == family_id,
            UserSession.revoked_at.is_(None)
        ).values(revoked_at=now)
    )
    await session.execute(
        update(RefreshToken).where(
            RefreshToken.user_id == user.id, RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None)
        ).values(revoked_at=now)
    )
    session.add(AuditEvent(
        actor_user_id=user.id, target_user_id=user.id,
        event_type="session.device_revoked", metadata_json={"channel": "self_service"}
    ))
    await session.commit()


async def link_telegram_identity(
    session: AsyncSession, user: User, init_data: str
) -> None:
    telegram_id = verify_telegram_init_data(init_data)
    existing = await session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "telegram", AuthIdentity.external_id == telegram_id
        )
    )
    account_identity = await session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "telegram", AuthIdentity.user_id == user.id
        )
    )
    if existing is not None and existing.user_id != user.id:
        raise ApplicationError(
            "telegram_identity_conflict",
            "This Telegram account is already linked to another Wanger account",
            409,
        )
    if account_identity is not None and account_identity.external_id != telegram_id:
        raise ApplicationError(
            "telegram_account_already_linked",
            "A different Telegram account is already linked",
            409,
        )
    if existing is not None:
        return

    session.add(AuthIdentity(provider="telegram", external_id=telegram_id, user_id=user.id))
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="identity.telegram_linked",
            metadata_json={},
        )
    )
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ApplicationError(
            "telegram_identity_conflict",
            "This Telegram account is already linked to another Wanger account",
            409,
        ) from exc


async def unlink_telegram_identity(
    session: AsyncSession, user: User, init_data: str
) -> None:
    telegram_id = verify_telegram_init_data(init_data)
    identity = await session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "telegram",
            AuthIdentity.external_id == telegram_id,
            AuthIdentity.user_id == user.id,
        )
    )
    if identity is None:
        raise ApplicationError(
            "telegram_identity_not_linked", "Telegram account is not linked", 404
        )
    await session.delete(identity)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="identity.telegram_unlinked",
            metadata_json={},
        )
    )
    await session.commit()



async def issue_refresh_token(
    session: AsyncSession, user: User, channel: str, *, commit: bool = True,
    family_id: uuid.UUID | None = None,
) -> tuple[str, int]:
    settings = get_settings()
    raw_token = secrets.token_urlsafe(48)
    ttl = settings.refresh_ttl_seconds
    session.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or uuid.uuid4(),
            token_hash=hash_session_token(raw_token),
            channel=channel,
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl),
        )
    )
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="session.refresh_created",
            metadata_json={"channel": channel},
        )
    )
    if commit:
        await session.commit()
    else:
        await session.flush()
    return raw_token, ttl


async def rotate_refresh_token(
    session: AsyncSession, raw_refresh_token: str, expected_channel: str | None = None
) -> tuple[User, str, str, int, int]:
    settings = get_settings()
    now = datetime.now(UTC)
    token_hash = hash_session_token(raw_refresh_token)
    token = await session.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    if token is None:
        raise ApplicationError("invalid_refresh_token", "Authentication is required", 401)
    if expected_channel is not None and token.channel != expected_channel:
        raise ApplicationError("invalid_refresh_token", "Authentication is required", 401)

    if token.used_at is not None or token.revoked_at is not None:
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id)
            .values(revoked_at=now)
        )
        session.add(
            AuditEvent(
                actor_user_id=token.user_id,
                target_user_id=token.user_id,
                event_type="session.refresh_reuse_detected",
                metadata_json={"channel": token.channel},
            )
        )
        await session.commit()
        raise ApplicationError("refresh_token_reuse", "Session family revoked; sign in again", 401)

    if token.expires_at <= now:
        token.revoked_at = now
        await session.commit()
        raise ApplicationError("expired_refresh_token", "Sign in again", 401)

    user = await session.get(User, token.user_id)
    if user is None or user.status != "active":
        token.revoked_at = now
        await session.commit()
        raise ApplicationError("account_unavailable", "This account is unavailable", 403)

    token.used_at = now
    access_token = secrets.token_urlsafe(32)
    access_ttl = settings.session_ttl_seconds
    refresh_token = secrets.token_urlsafe(48)
    refresh_ttl = settings.refresh_ttl_seconds
    session.add(
        UserSession(
            user_id=user.id,
            family_id=token.family_id,
            token_hash=hash_session_token(access_token),
            channel=token.channel,
            expires_at=now + timedelta(seconds=access_ttl),
        )
    )
    session.add(
        RefreshToken(
            user_id=user.id,
            family_id=token.family_id,
            token_hash=hash_session_token(refresh_token),
            channel=token.channel,
            expires_at=now + timedelta(seconds=refresh_ttl),
        )
    )
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="session.refresh_rotated",
            metadata_json={"channel": token.channel},
        )
    )
    await session.commit()
    return user, access_token, refresh_token, access_ttl, refresh_ttl



async def delete_account(session: AsyncSession, user: User) -> None:
    now = datetime.now(UTC)
    await session.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    # Purge saved AI conversation content and anonymize the remaining usage ledger.
    await session.execute(
        delete(AIConversation).where(AIConversation.user_id == user.id)
    )
    # Preserve file metadata as a durable deletion queue. The worker removes
    # object bytes first and retains rows when retries or operator recovery are needed.
    await session.execute(
        update(StoredFile)
        .where(StoredFile.owner_id == user.id, StoredFile.status != "deleted")
        .values(
            owner_id=None,
            original_name="pending-deletion",
            sha256="0" * 64,
            status="pending_deletion",
            deletion_requested_at=now,
            next_deletion_attempt_at=now,
            project_id=None,
        )
    )
    # Project deletion must not cascade away the durable file-deletion records.
    # Projects own notes and tasks through cascading foreign keys.
    await session.execute(delete(Project).where(Project.owner_id == user.id))
    await session.execute(
        update(AIUsageReservation)
        .where(AIUsageReservation.user_id == user.id)
        .values(user_id=None)
    )
    # Remove provider identifiers and anonymize retained audit references.
    await session.execute(
        update(AuditEvent)
        .where(AuditEvent.actor_user_id == user.id)
        .values(actor_user_id=None)
    )
    await session.execute(
        update(AuditEvent)
        .where(AuditEvent.target_user_id == user.id)
        .values(target_user_id=None)
    )
    await session.execute(
        delete(AuthIdentity).where(AuthIdentity.user_id == user.id)
    )
    user.email = None
    user.display_name = None
    user.status = "deleted"
    user.role = "user"
    session.add(
        AuditEvent(
            actor_user_id=None,
            target_user_id=None,
            event_type="account.deleted",
            metadata_json={"method": "self_service"},
        )
    )
    await session.commit()
