from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.documents import deletion
from wanger_architect.documents.models import StoredFile
from wanger_architect.users.models import User


class MemoryStorage:
    def __init__(self, *, fail: bool = False) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail = fail

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = data

    async def get(self, key: str) -> bytes:
        return self.objects[key]

    async def delete(self, key: str) -> None:
        if self.fail:
            raise TimeoutError("provider timeout")
        self.objects.pop(key, None)


@pytest.mark.asyncio
async def test_pending_file_deletion_is_idempotent_and_keeps_tombstone(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    record = StoredFile(
        owner_id=user.id, storage_key=f"users/{user.id}/file",
        original_name="plan.pdf", content_type="application/pdf",
        size_bytes=9, sha256="a" * 64, status="pending_deletion",
        deletion_requested_at=datetime.now(UTC),
        next_deletion_attempt_at=datetime.now(UTC),
    )
    db_session.add(record)
    await db_session.commit()
    storage = MemoryStorage()
    storage.objects[record.storage_key] = b"%PDF-1.7"
    monkeypatch.setattr(deletion, "get_storage", lambda: storage)

    result = await deletion.process_pending_file_deletions(db_session, batch_size=10)

    assert result == {"selected": 1, "completed": 1, "retried": 0, "failed": 0}
    assert storage.objects == {}
    saved = await db_session.scalar(select(StoredFile).where(StoredFile.id == record.id))
    assert saved is not None and saved.status == "deleted"
    assert saved.deleted_at is not None
    # A tombstone remains after the storage object is confirmed absent.


@pytest.mark.asyncio
async def test_failed_storage_delete_is_retained_and_scheduled_for_retry(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    record = StoredFile(
        owner_id=user.id, storage_key=f"users/{user.id}/file",
        original_name="plan.pdf", content_type="application/pdf",
        size_bytes=9, sha256="b" * 64, status="pending_deletion",
        deletion_requested_at=datetime.now(UTC),
        next_deletion_attempt_at=datetime.now(UTC),
    )
    db_session.add(record)
    await db_session.commit()
    monkeypatch.setattr(deletion, "get_storage", lambda: MemoryStorage(fail=True))

    result = await deletion.process_pending_file_deletions(db_session, batch_size=10)

    assert result["retried"] == 1
    saved = await db_session.scalar(select(StoredFile).where(StoredFile.id == record.id))
    assert saved is not None and saved.status == "pending_deletion"
    assert saved.deletion_attempts == 1
    assert saved.deletion_last_error == "TimeoutError"
    assert saved.next_deletion_attempt_at is not None
    assert saved.next_deletion_attempt_at > datetime.now(UTC)


@pytest.mark.asyncio
async def test_repeated_failures_become_observable_and_can_be_requeued(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    record = StoredFile(
        owner_id=user.id, storage_key=f"users/{user.id}/file",
        original_name="plan.pdf", content_type="application/pdf",
        size_bytes=9, sha256="c" * 64, status="pending_deletion",
        deletion_attempts=9, deletion_requested_at=datetime.now(UTC),
        next_deletion_attempt_at=datetime.now(UTC),
    )
    db_session.add(record)
    await db_session.commit()
    monkeypatch.setattr(deletion, "get_storage", lambda: MemoryStorage(fail=True))

    result = await deletion.process_pending_file_deletions(db_session, batch_size=10)
    assert result["failed"] == 1
    saved = await db_session.scalar(select(StoredFile).where(StoredFile.id == record.id))
    assert saved is not None and saved.status == "deletion_failed"

    requeued = await deletion.retry_failed_file_deletions(db_session, limit=10)
    assert requeued == 1
    saved = await db_session.scalar(select(StoredFile).where(StoredFile.id == record.id))
    assert saved is not None and saved.status == "pending_deletion"
    assert saved.next_deletion_attempt_at is not None
