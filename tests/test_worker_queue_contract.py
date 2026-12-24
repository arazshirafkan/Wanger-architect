from __future__ import annotations

import pytest

from wanger_architect.workers.models import BackgroundJob
from wanger_architect.workers.runner import register_handler


def test_background_job_defaults_are_safe() -> None:
    job = BackgroundJob(task_name="example.task", payload={})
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
        import asyncio

        asyncio.run(run_worker(concurrency=concurrency))
