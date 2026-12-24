from __future__ import annotations

import asyncio
import logging
import os
import signal
import socket
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from wanger_architect.core.config import get_settings
from wanger_architect.workers.queue import claim_job, complete_job, fail_job

logger = logging.getLogger("wanger_architect.worker")
JobHandler = Callable[[dict[str, Any]], Awaitable[None]]
_HANDLERS: dict[str, JobHandler] = {}


def register_handler(task_name: str) -> Callable[[JobHandler], JobHandler]:
    if not task_name or len(task_name) > 120 or any(char.isspace() for char in task_name):
        raise ValueError("invalid_task_name")

    def decorate(handler: JobHandler) -> JobHandler:
        if task_name in _HANDLERS:
            raise RuntimeError(f"duplicate_worker_handler:{task_name}")
        _HANDLERS[task_name] = handler
        return handler

    return decorate


def load_handlers() -> None:
    """Import only explicitly registered task modules; never import a payload-selected module."""
    from wanger_architect.workers.tasks import maintenance  # noqa: F401


async def run_worker(
    *,
    concurrency: int = 2,
    poll_seconds: float = 2.0,
    lease_seconds: int = 300,
    stop_event: asyncio.Event | None = None,
) -> None:
    if not 1 <= concurrency <= 16:
        raise ValueError("worker_concurrency_must_be_between_1_and_16")
    if not 0.25 <= poll_seconds <= 30:
        raise ValueError("worker_poll_seconds_out_of_range")
    if not 30 <= lease_seconds <= 3600:
        raise ValueError("worker_lease_seconds_out_of_range")

    settings = get_settings()
    engine = create_async_engine(
        settings.database_url, pool_pre_ping=True, pool_size=concurrency
    )
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    stop = stop_event or asyncio.Event()
    worker_prefix = f"{socket.gethostname()}-{os.getpid()}"

    async def process_one(worker_id: str) -> bool:
        async with factory() as session:
            async with session.begin():
                job = await claim_job(session, worker_id, lease_seconds=lease_seconds)
        if job is None:
            return False

        job_id = job["id"]
        if not isinstance(job_id, uuid.UUID):
            raise RuntimeError("claimed_job_id_invalid")
        task_name = str(job["task_name"])
        attempts = job["attempts"]
        max_attempts = job["max_attempts"]
        if (
            not isinstance(attempts, int)
            or isinstance(attempts, bool)
            or not isinstance(max_attempts, int)
            or isinstance(max_attempts, bool)
        ):
            raise RuntimeError("claimed_job_attempts_invalid")
        handler = _HANDLERS.get(task_name)
        try:
            if handler is None:
                raise LookupError("handler_not_registered")
            payload = job["payload"]
            if not isinstance(payload, dict):
                raise ValueError("invalid_job_payload")
            await asyncio.wait_for(handler(payload), timeout=lease_seconds - 10)
        except Exception as exc:
            code = (
                "handler_not_registered"
                if isinstance(exc, LookupError)
                else "job_timeout"
                if isinstance(exc, TimeoutError)
                else "job_handler_failed"
            )
            logger.warning(
                "background job failed job_id=%s task=%s error_code=%s",
                job_id, task_name, code,
            )
            async with factory() as session:
                async with session.begin():
                    await fail_job(
                        session,
                        job_id,
                        worker_id,
                        attempts=attempts,
                        max_attempts=max_attempts,
                        error_code=code,
                    )
            return True

        async with factory() as session:
            async with session.begin():
                completed = await complete_job(session, job_id, worker_id)
        if not completed:
            logger.warning("background job lease lost before completion job_id=%s", job_id)
        else:
            logger.info("background job completed job_id=%s task=%s", job_id, task_name)
        return True

    async def worker_loop(index: int) -> None:
        worker_id = f"{worker_prefix}-{index}-{uuid.uuid4().hex[:8]}"
        while not stop.is_set():
            processed = await process_one(worker_id)
            if not processed:
                try:
                    await asyncio.wait_for(stop.wait(), timeout=poll_seconds)
                except TimeoutError:
                    pass

    try:
        load_handlers()
        await asyncio.gather(*(worker_loop(index) for index in range(concurrency)))
    finally:
        await engine.dispose()


def main() -> None:
    logging.basicConfig(level=get_settings().log_level)
    stop = asyncio.Event()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    try:
        loop.run_until_complete(run_worker(stop_event=stop))
    finally:
        loop.close()


if __name__ == "__main__":
    main()
