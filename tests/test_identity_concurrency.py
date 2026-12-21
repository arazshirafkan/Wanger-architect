import asyncio
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wanger_architect.core.config import get_settings
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.google import GoogleIdentity
from wanger_architect.users.models import AuthIdentity, User
from wanger_architect.users.service import link_telegram_identity, login_with_google


@pytest.mark.asyncio
async def test_concurrent_link_cannot_assign_one_telegram_identity_to_two_accounts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    telegram_id = str(8_000_000_000 + uuid.uuid4().int % 1_000_000_000)
    monkeypatch.setattr(
        "wanger_architect.users.service.verify_telegram_init_data",
        lambda _: telegram_id,
    )
    engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    suffix = uuid.uuid4().hex

    try:
        async with factory() as session:
            first, _, _ = await login_with_google(
                session,
                GoogleIdentity(f"race-google-a-{suffix}", None, "Race A"),
                "browser",
            )
            first_id = first.id

        async with factory() as session:
            second, _, _ = await login_with_google(
                session,
                GoogleIdentity(f"race-google-b-{suffix}", None, "Race B"),
                "browser",
            )
            second_id = second.id

        async def attempt_link(user_id: uuid.UUID) -> Exception | None:
            async with factory() as session:
                user = await session.get(User, user_id)
                assert user is not None
                try:
                    await link_telegram_identity(session, user, "signed-init-data")
                except ApplicationError as exc:
                    return exc
            return None

        outcomes = await asyncio.gather(
            attempt_link(first_id),
            attempt_link(second_id),
        )
        successes = sum(outcome is None for outcome in outcomes)
        conflicts = [
            outcome
            for outcome in outcomes
            if isinstance(outcome, ApplicationError)
        ]

        assert successes == 1
        assert len(conflicts) == 1
        assert conflicts[0].status_code == 409

        async with factory() as session:
            linked_count = await session.scalar(
                select(func.count(AuthIdentity.id)).where(
                    AuthIdentity.provider == "telegram",
                    AuthIdentity.external_id == telegram_id,
                )
            )
            assert linked_count == 1
            await session.execute(
                User.__table__.delete().where(User.id.in_([first_id, second_id]))
            )
            await session.commit()
    finally:
        await engine.dispose()
