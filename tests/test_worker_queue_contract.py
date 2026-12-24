from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.workers.models import BackgroundJob
from wanger_architect.workers.queue import claim_job, complete_job, enqueue_job
from wanger_architect.workers.runner import register_handler


@pytest.mark.asyncio
async def test_background_job_defaults_are_safe(db_session: AsyncSession) -> None:
    job = BackgroundJob(task_name="example.task", payload={})
    db_session.add(job)
    await db_session.flush()
    assert job.status == "queued"
    assert job.attempts == 0
    assert job.max_attempts == 5
    assert job.locked_by is None


def test_worker_handler_registry_rejects_duplicate_names() -> None:
    @register_handler("tests.unique")
    async def first(_: dict[str, object]) -> None:
        return None

    with pytest.raises(RuntimeError, match="duplicate_worker_handler"):
        register_handler("tests.unique")(first)


@pytest.mark.parametrize("concurrency", [0, 17])
def test_worker_concurrency_bounds_are_explicit(concurrency: int) -> None:
    from wanger_architect.workers.runner import run_worker

    with pytest.raises(ValueError, match="worker_concurrency"):
        asyncio.run(run_worker(concurrency=concurrency))


@pytest.mark.asyncio
async def test_enqueue_is_idempotent_without_rolling_back_outer_transaction(
    db_session: AsyncSession,
) -> None:
    first = await enqueue_job(
        db_session, "tests.idempotent", {"record_id": "one"},
        idempotency_key="test-idempotency-key",
    )
    second = await enqueue_job(
        db_session, "tests.idempotent", {"record_id": "two"},
        idempotency_key="test-idempotency-key",
    )
    assert first == second
    rows = (await db_session.execute(select(BackgroundJob))).scalars().all()
    assert len(rows) == 1
    assert rows[0].payload == {"record_id": "one"}


@pytest.mark.asyncio
async def test_claim_and_complete_job_are_owned_by_worker(db_session: AsyncSession) -> None:
    job_id = await enqueue_job(db_session, "tests.claim", {})
    assert job_id is not None
    claimed = await claim_job(db_session, "worker-test")
    assert claimed is not None
    assert claimed["id"] == job_id
    assert claimed["attempts"] == 1
    assert await complete_job(db_session, job_id, "another-worker") is False
    assert await complete_job(db_session, job_id, "worker-test") is True
    assert await complete_job(db_session, job_id, "worker-test") is False


@pytest.mark.asyncio
async def test_expired_lease_after_final_attempt_is_dead_lettered(
    db_session: AsyncSession,
) -> None:
    job_id = await enqueue_job(db_session, "tests.crash", {}, max_attempts=1)
    assert job_id is not None
    claimed = await claim_job(db_session, "worker-crashed")
    assert claimed is not None
    await db_session.execute(
        text(
            "UPDATE background_jobs SET locked_until = now() - interval '1 minute' "
            "WHERE id = :id"
        ),
        {"id": job_id},
    )
    assert await claim_job(db_session, "replacement-worker") is None
    job = await db_session.get(BackgroundJob, job_id)
    assert job is not None
    assert job.status == "dead"
    assert job.last_error_code == "lease_expired_after_final_attempt"
