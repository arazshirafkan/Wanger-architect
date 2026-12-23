import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.google import GoogleIdentity
from wanger_architect.users.models import (
    AuditEvent,
    AuthIdentity,
    RefreshToken,
    User,
    UserSession,
)
from wanger_architect.users.service import (
    delete_account,
    get_active_session,
    hash_session_token,
    issue_refresh_token,
    link_telegram_identity,
    list_device_sessions,
    login_with_google,
    revoke_all_device_sessions,
    revoke_device_session,
    revoke_session,
    rotate_refresh_token,
)


@pytest.mark.asyncio
async def test_google_subject_is_identity_and_email_is_not(
    db_session: AsyncSession,
) -> None:
    first_user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-sub-1", "same@example.test", "First Name"),
        "browser",
    )
    same_identity, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-sub-1", "changed@example.test", "Updated Name"),
        "browser",
    )
    different_identity, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-sub-2", "changed@example.test", "Other Person"),
        "browser",
    )

    assert same_identity.id == first_user.id
    assert same_identity.email == "changed@example.test"
    assert different_identity.id != first_user.id
    assert await db_session.scalar(select(func.count(User.id))) == 2


@pytest.mark.asyncio
async def test_session_token_is_hashed_and_revocable(db_session: AsyncSession) -> None:
    user, raw_token, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-session-sub", "session@example.test", "Session User"),
        "browser",
    )
    stored = await db_session.scalar(
        select(UserSession).where(UserSession.user_id == user.id)
    )
    assert stored is not None
    assert stored.token_hash == hash_session_token(raw_token)
    assert stored.token_hash != raw_token
    # Production login creates the access and refresh credentials in one family.
    await issue_refresh_token(db_session, user, "browser", family_id=stored.family_id)

    active_user, active_session = await get_active_session(db_session, raw_token)
    assert active_user.id == user.id
    assert active_session.last_used_at is not None
    await revoke_session(db_session, active_user, active_session)
    with pytest.raises(ApplicationError) as error:
        await get_active_session(db_session, raw_token)
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_telegram_identity_cannot_be_linked_to_two_accounts(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first_user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-link-1", None, "First"),
        "browser",
    )
    second_user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-link-2", None, "Second"),
        "browser",
    )
    monkeypatch.setattr(
        "wanger_architect.users.service.verify_telegram_init_data",
        lambda _: "998877",
    )

    await link_telegram_identity(db_session, first_user, "signed-init-data")
    # Linking the same identity to the same account is idempotent.
    await link_telegram_identity(db_session, first_user, "signed-init-data")

    with pytest.raises(ApplicationError) as error:
        await link_telegram_identity(db_session, second_user, "signed-init-data")
    assert error.value.status_code == 409
    identity = await db_session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == "telegram",
            AuthIdentity.external_id == "998877",
        )
    )
    assert identity is not None
    assert identity.user_id == first_user.id


@pytest.mark.asyncio
async def test_account_cannot_link_a_second_telegram_identity(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-link-3", None, "Third"),
        "browser",
    )
    telegram_id = "1001"
    monkeypatch.setattr(
        "wanger_architect.users.service.verify_telegram_init_data",
        lambda _: telegram_id,
    )
    await link_telegram_identity(db_session, user, "first-proof")

    monkeypatch.setattr(
        "wanger_architect.users.service.verify_telegram_init_data",
        lambda _: "1002",
    )
    with pytest.raises(ApplicationError) as error:
        await link_telegram_identity(db_session, user, "second-proof")
    assert error.value.status_code == 409


@pytest.mark.asyncio
async def test_admin_role_is_bootstrapped_and_revoked_by_server_allowlist(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=604800,
        admin_google_subs=["trusted-admin-sub"],
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)

    admin_user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("trusted-admin-sub", "admin@example.test", "Admin"),
        "browser",
    )
    assert admin_user.role == "admin"

    settings.admin_google_subs = []
    regular_user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("trusted-admin-sub", "admin@example.test", "Admin"),
        "browser",
    )
    assert regular_user.id == admin_user.id
    assert regular_user.role == "user"

    role_events = await db_session.scalar(
        select(func.count(AuditEvent.id)).where(
            AuditEvent.event_type.in_(
                ["account.role_bootstrapped", "account.role_changed"]
            )
        )
    )
    assert role_events == 2



@pytest.mark.asyncio
async def test_refresh_token_rotates_and_reuse_revokes_family(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900,
        refresh_ttl_seconds=86400,
        admin_google_subs=[],
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-refresh-sub", "refresh@example.test", "Refresh User"),
        "browser",
    )
    initial_refresh, _ = await issue_refresh_token(db_session, user, "browser")

    rotated_user, access_token, next_refresh, access_ttl, refresh_ttl = (
        await rotate_refresh_token(db_session, initial_refresh)
    )
    assert rotated_user.id == user.id
    assert access_ttl == 900
    assert refresh_ttl == 86400
    active_user, _ = await get_active_session(db_session, access_token)
    assert active_user.id == user.id
    assert next_refresh != initial_refresh

    with pytest.raises(ApplicationError) as reuse:
        await rotate_refresh_token(db_session, initial_refresh)
    assert reuse.value.status_code == 401

    with pytest.raises(ApplicationError) as family_revoked:
        await rotate_refresh_token(db_session, next_refresh)
    assert family_revoked.value.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_access_and_refresh_sessions(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900,
        refresh_ttl_seconds=86400,
        admin_google_subs=[],
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    family_id = uuid.uuid4()
    user, access_token, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-logout-sub", "logout@example.test", "Logout User"),
        "browser",
        device_session_id=family_id,
    )
    refresh_token, _ = await issue_refresh_token(
        db_session, user, "browser", family_id=family_id
    )
    active_user, active_session = await get_active_session(db_session, access_token)
    await revoke_session(db_session, active_user, active_session)

    with pytest.raises(ApplicationError):
        await get_active_session(db_session, access_token)
    with pytest.raises(ApplicationError):
        await rotate_refresh_token(db_session, refresh_token)



@pytest.mark.asyncio
async def test_account_deletion_anonymizes_and_revokes_all_authentication(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900,
        refresh_ttl_seconds=86400,
        admin_google_subs=[],
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    user, access_token, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-delete-sub", "delete@example.test", "Delete Me"),
        "browser",
    )
    refresh_token, _ = await issue_refresh_token(db_session, user, "browser")
    user_id = user.id
    session_record = await db_session.scalar(
        select(UserSession).where(UserSession.user_id == user_id)
    )
    assert session_record is not None
    refresh_record = await db_session.scalar(
        select(RefreshToken).where(RefreshToken.user_id == user_id)
    )
    assert refresh_record is not None

    await delete_account(db_session, user)

    deleted = await db_session.get(User, user_id)
    assert deleted is not None
    assert deleted.status == "deleted"
    assert deleted.email is None
    assert deleted.display_name is None
    assert await db_session.scalar(
        select(func.count(AuthIdentity.id)).where(AuthIdentity.user_id == user_id)
    ) == 0
    await db_session.refresh(session_record)
    await db_session.refresh(refresh_record)
    assert session_record.revoked_at is not None
    assert refresh_record.revoked_at is not None
    original_audit = await db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.event_type == "account.created",
            AuditEvent.actor_user_id.is_(None),
        )
    )
    assert original_audit is not None
    deletion_audit = await db_session.scalar(
        select(AuditEvent).where(AuditEvent.event_type == "account.deleted")
    )
    assert deletion_audit is not None
    assert deletion_audit.actor_user_id is None
    assert deletion_audit.target_user_id is None
    with pytest.raises(ApplicationError):
        await get_active_session(db_session, access_token)
    with pytest.raises(ApplicationError):
        await rotate_refresh_token(db_session, refresh_token)



@pytest.mark.asyncio
async def test_audit_event_content_is_immutable_at_database_level(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900,
        refresh_ttl_seconds=86400,
        admin_google_subs=[],
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    user, _, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-audit-sub", "audit@example.test", "Audit User"),
        "browser",
    )
    event = await db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.actor_user_id == user.id,
            AuditEvent.event_type == "account.created",
        )
    )
    assert event is not None

    with pytest.raises(DBAPIError):
        await db_session.execute(
            update(AuditEvent)
            .where(AuditEvent.id == event.id)
            .values(event_type="account.tampered")
        )
    await db_session.rollback()


@pytest.mark.asyncio
async def test_google_login_and_refresh_issuance_share_one_transaction(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900,
        refresh_ttl_seconds=86400,
        admin_google_subs=[],
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)

    user, access_token, _ = await login_with_google(
        db_session,
        GoogleIdentity("google-atomic-sub", None, "Atomic User"),
        "browser",
        commit=False,
    )
    refresh_token, _ = await issue_refresh_token(
        db_session, user, "browser", commit=False
    )

    assert access_token
    assert refresh_token
    assert await db_session.scalar(
        select(func.count(User.id)).where(User.id == user.id)
    ) == 1

    await db_session.rollback()

    assert await db_session.scalar(
        select(func.count(User.id)).where(User.id == user.id)
    ) == 0


@pytest.mark.asyncio
async def test_device_sessions_are_listed_and_revoked_independently(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900, refresh_ttl_seconds=86400, admin_google_subs=[]
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)

    first_family = uuid.uuid4()
    user, first_access, _ = await login_with_google(
        db_session, GoogleIdentity("google-device-sub", None, "Device User"),
        "browser", device_session_id=first_family,
    )
    first_refresh, _ = await issue_refresh_token(
        db_session, user, "browser", family_id=first_family
    )

    second_family = uuid.uuid4()
    _, second_access, _ = await login_with_google(
        db_session, GoogleIdentity("google-device-sub", None, "Device User"),
        "telegram_mini_app", device_session_id=second_family,
    )
    second_refresh, _ = await issue_refresh_token(
        db_session, user, "telegram_mini_app", family_id=second_family
    )

    devices = await list_device_sessions(db_session, user)
    assert {item["family_id"] for item in devices} == {first_family, second_family}

    await revoke_device_session(db_session, user, first_family)
    with pytest.raises(ApplicationError):
        await get_active_session(db_session, first_access)
    with pytest.raises(ApplicationError):
        await rotate_refresh_token(db_session, first_refresh)

    active_user, _ = await get_active_session(db_session, second_access)
    assert active_user.id == user.id
    rotated_user, *_ = await rotate_refresh_token(
        db_session, second_refresh, expected_channel="telegram_mini_app"
    )
    assert rotated_user.id == user.id


@pytest.mark.asyncio
async def test_logout_revokes_only_current_device_family(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900, refresh_ttl_seconds=86400, admin_google_subs=[]
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    family_one, family_two = uuid.uuid4(), uuid.uuid4()
    user, token_one, _ = await login_with_google(
        db_session, GoogleIdentity("google-logout-device", None, "User"),
        "browser", device_session_id=family_one,
    )
    refresh_one, _ = await issue_refresh_token(db_session, user, "browser", family_id=family_one)
    _, token_two, _ = await login_with_google(
        db_session, GoogleIdentity("google-logout-device", None, "User"),
        "browser", device_session_id=family_two,
    )
    refresh_two, _ = await issue_refresh_token(db_session, user, "browser", family_id=family_two)

    active_user, active_session = await get_active_session(db_session, token_one)
    await revoke_session(db_session, active_user, active_session)

    with pytest.raises(ApplicationError):
        await get_active_session(db_session, token_one)
    with pytest.raises(ApplicationError):
        await rotate_refresh_token(db_session, refresh_one)
    still_active, _ = await get_active_session(db_session, token_two)
    assert still_active.id == user.id
    rotated_user, *_ = await rotate_refresh_token(db_session, refresh_two)
    assert rotated_user.id == user.id


@pytest.mark.asyncio
async def test_revoke_all_device_sessions_revokes_every_family(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        session_ttl_seconds=900, refresh_ttl_seconds=86400, admin_google_subs=[]
    )
    monkeypatch.setattr("wanger_architect.users.service.get_settings", lambda: settings)
    user, access_one, _ = await login_with_google(
        db_session, GoogleIdentity("google-revoke-all", None, "User"), "browser"
    )
    first = await db_session.scalar(
        select(UserSession).where(UserSession.user_id == user.id)
    )
    assert first is not None
    refresh_one, _ = await issue_refresh_token(
        db_session, user, "browser", family_id=first.family_id
    )
    refresh_record_one = await db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_session_token(refresh_one)
        )
    )
    assert refresh_record_one is not None

    family_two = uuid.uuid4()
    _, access_two, _ = await login_with_google(
        db_session, GoogleIdentity("google-revoke-all", None, "User"), "browser",
        device_session_id=family_two,
    )
    second = await db_session.scalar(
        select(UserSession).where(
            UserSession.user_id == user.id, UserSession.family_id == family_two
        )
    )
    assert second is not None
    refresh_two, _ = await issue_refresh_token(
        db_session, user, "browser", family_id=family_two
    )
    refresh_record_two = await db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_session_token(refresh_two)
        )
    )
    assert refresh_record_two is not None

    await revoke_all_device_sessions(db_session, user)

    await db_session.refresh(first)
    await db_session.refresh(second)
    await db_session.refresh(refresh_record_one)
    await db_session.refresh(refresh_record_two)
    assert first.revoked_at is not None
    assert second.revoked_at is not None
    assert refresh_record_one.revoked_at is not None
    assert refresh_record_two.revoked_at is not None

    with pytest.raises(ApplicationError):
        await get_active_session(db_session, access_one)
    with pytest.raises(ApplicationError):
        await get_active_session(db_session, access_two)
    with pytest.raises(ApplicationError):
        await rotate_refresh_token(db_session, refresh_one)
    with pytest.raises(ApplicationError):
        await rotate_refresh_token(db_session, refresh_two)

    revoke_event = await db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.event_type == "session.all_revoked",
            AuditEvent.actor_user_id == user.id,
            AuditEvent.target_user_id == user.id,
        )
    )
    assert revoke_event is not None
