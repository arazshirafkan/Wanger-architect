from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.workers.models import BackgroundJob


async def enqueue_job(
    session: AsyncSession,
    task_name: str,
    payload: dict[str, object],
    *,
    owner_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    max_attempts: int = 5,
    available_at: datetime | None = None,
) -> uuid.UUID | None:
    """Enqueue inside the caller's transaction; duplicate idempotency keys are no-ops."""
    if not task_name or len(task_name) > 120 or any(c.isspace() for c in task_name):
        raise ValueError("invalid_task_name")
    if not 1 <= max_attempts <= 20:
        raise ValueError("invalid_max_attempts")
    values = {
        "id": uuid.uuid4(),
        "task_name": task_name,
        "payload": payload,
        "owner_id": owner_id,
        "idempotency_key": idempotency_key,
        "max_attempts": max_attempts,
        "available_at": available_at or datetime.now(UTC),
        "status": "queued",
        "attempts": 0,
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }
    statement: Any = insert(BackgroundJob).values(**values)
    if idempotency_key is not None:
        statement = statement.on_conflict_do_nothing(
            index_elements=[BackgroundJob.idempotency_key]
        )
    statement = statement.returning(BackgroundJob.id)
    result = await session.execute(statement)
    inserted = result.scalar_one_or_none()
    if inserted is not None:
        return inserted
    if idempotency_key is None:
        return None
    existing = await session.execute(
        text("SELECT id FROM background_jobs WHERE idempotency_key = :key"),
        {"key": idempotency_key},
    )
    return existing.scalar_one_or_none()


async def claim_job(
    session: AsyncSession, worker_id: str, *, lease_seconds: int = 300
) -> dict[str, object] | None:
    """Atomically claim one available job; SKIP LOCKED allows multiple worker replicas."""
    if not worker_id or len(worker_id) > 120:
        raise ValueError("invalid_worker_id")
    if not 30 <= lease_seconds <= 3600:
        raise ValueError("invalid_lease_seconds")
    now = datetime.now(UTC)
    await session.execute(
        text("""
            UPDATE background_jobs
            SET status = 'dead', locked_by = NULL, locked_until = NULL,
                finished_at = :now, updated_at = :now,
                last_error_code = 'lease_expired_after_final_attempt'
            WHERE status = 'running' AND locked_until < :now
              AND attempts >= max_attempts
        """),
        {"now": now},
    )
    result = await session.execute(
        text("""
            WITH candidate AS (
                SELECT id
                FROM background_jobs
                WHERE attempts < max_attempts
                  AND available_at <= :now
                  AND (
                    status = 'queued'
                    OR (status = 'running' AND locked_until < :now)
                  )
                ORDER BY available_at, created_at
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            UPDATE background_jobs AS job
            SET status = 'running',
                attempts = job.attempts + 1,
                locked_by = :worker_id,
                locked_until = :locked_until,
                updated_at = :now
            FROM candidate
            WHERE job.id = candidate.id
            RETURNING job.id, job.task_name, job.payload, job.owner_id,
                      job.attempts, job.max_attempts
        """),
        {
            "now": now,
            "worker_id": worker_id,
            "locked_until": now + timedelta(seconds=lease_seconds),
        },
    )
    row = result.mappings().one_or_none()
    return dict(row) if row else None


async def complete_job(
    session: AsyncSession, job_id: uuid.UUID, worker_id: str
) -> bool:
    result = cast(
        CursorResult[Any],
        await session.execute(
            text("""
                UPDATE background_jobs
                SET status = 'succeeded', locked_by = NULL, locked_until = NULL,
                    finished_at = :now, updated_at = :now, last_error_code = NULL
                WHERE id = :job_id AND status = 'running' AND locked_by = :worker_id
            """),
            {"job_id": job_id, "worker_id": worker_id, "now": datetime.now(UTC)},
        ),
    )
    return result.rowcount == 1


async def fail_job(
    session: AsyncSession,
    job_id: uuid.UUID,
    worker_id: str,
    *,
    attempts: int,
    max_attempts: int,
    error_code: str,
) -> bool:
    now = datetime.now(UTC)
    terminal = attempts >= max_attempts
    delay = min(3600, 2 ** min(attempts, 10))
    result = cast(
        CursorResult[Any],
        await session.execute(
            text("""
                UPDATE background_jobs
                SET status = :status,
                    available_at = :available_at,
                    locked_by = NULL,
                    locked_until = NULL,
                    finished_at = CASE WHEN :terminal THEN :now ELSE NULL END,
                    last_error_code = :error_code,
                    updated_at = :now
                WHERE id = :job_id AND status = 'running' AND locked_by = :worker_id
            """),
            {
                "status": "dead" if terminal else "queued",
                "available_at": now if terminal else now + timedelta(seconds=delay),
                "terminal": terminal,
                "now": now,
                "error_code": error_code[:80],
                "job_id": job_id,
                "worker_id": worker_id,
            },
        ),
    )
    return result.rowcount == 1
