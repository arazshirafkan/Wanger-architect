from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.documents.models import StoredFile
from wanger_architect.documents.storage import get_storage
from wanger_architect.users.models import AuditEvent

MAX_DELETE_ATTEMPTS = 10
MAX_BACKOFF_SECONDS = 24 * 60 * 60


async def process_pending_file_deletions(
    session: AsyncSession, *, batch_size: int = 25
) -> dict[str, int]:
    """Process a bounded batch of durable deletion records.

    The stored_files row is the durable job record. It is never removed before
    the storage provider confirms the idempotent delete operation succeeded.
    """
    now = datetime.now(UTC)
    rows = await session.scalars(
        select(StoredFile)
        .where(
            StoredFile.status == "pending_deletion",
            StoredFile.next_deletion_attempt_at <= now,
        )
        .order_by(StoredFile.next_deletion_attempt_at, StoredFile.created_at)
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    )
    selected = list(rows)
    completed = 0
    retried = 0
    failed = 0
    storage = get_storage()

    for record in selected:
        try:
            # S3 DeleteObject and the local adapter are idempotent for absent keys.
            await storage.delete(record.storage_key)
        except Exception as exc:
            record.deletion_attempts += 1
            record.deletion_last_error = type(exc).__name__[:100]
            if record.deletion_attempts >= MAX_DELETE_ATTEMPTS:
                record.status = "deletion_failed"
                failed += 1
            else:
                delay = min(60 * (2 ** (record.deletion_attempts - 1)), MAX_BACKOFF_SECONDS)
                record.next_deletion_attempt_at = now + timedelta(seconds=delay)
                retried += 1
            continue

        record.status = "deleted"
        record.deleted_at = now
        record.deletion_last_error = None
        record.next_deletion_attempt_at = None
        # Keep a minimal tombstone only after storage deletion succeeds.
        record.original_name = "deleted"
        record.storage_key = f"deleted/{record.id}"
        record.sha256 = "0" * 64
        record.owner_id = None
        record.project_id = None
        session.add(
            AuditEvent(
                actor_user_id=None,
                target_user_id=record.owner_id,
                event_type="file.deletion_completed",
                metadata_json={"file_id": str(record.id)},
            )
        )
        completed += 1

    await session.commit()
    return {"selected": len(selected), "completed": completed, "retried": retried, "failed": failed}


async def retry_failed_file_deletions(session: AsyncSession, *, limit: int = 100) -> int:
    """Explicit operator recovery: requeue failed rows without erasing history."""
    rows = await session.scalars(
        select(StoredFile)
        .where(StoredFile.status == "deletion_failed")
        .order_by(StoredFile.created_at)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    now = datetime.now(UTC)
    count = 0
    for record in rows:
        previous_attempts = record.deletion_attempts
        record.status = "pending_deletion"
        record.deletion_attempts = 0
        record.next_deletion_attempt_at = now
        record.deletion_last_error = None
        session.add(AuditEvent(\n            actor_user_id=None, target_user_id=None, event_type="file.deletion_requeued",\n            metadata_json={"file_id": str(record.id), "previous_attempts": previous_attempts},\n        ))\n        count += 1
    await session.commit()
    return count
