from __future__ import annotations

import asyncio
import logging
import signal
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wanger_architect.core.config import get_settings
from wanger_architect.workers.queue import enqueue_job

logger = logging.getLogger("wanger_architect.scheduler")


async def run_scheduler(
    *, poll_seconds: float = 30.0, stop_event: asyncio.Event | None = None
) -> None:
    if not 5 <= poll_seconds <= 300:
        raise ValueError("scheduler_poll_seconds_out_of_range")
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True, pool_size=1)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    stop = stop_event or asyncio.Event()
    last_enqueued_hour: str | None = None
    try:
        while not stop.is_set():
            now = datetime.now(UTC)
            hour_key = now.strftime("%Y%m%d%H")
            if hour_key != last_enqueued_hour:
                async with factory() as session:
                    async with session.begin():
                        job_id = await enqueue_job(
                            session,
                            "maintenance.purge_expired_ai_conversations",
                            {},
                            idempotency_key=f"maintenance:purge-expired-ai:{hour_key}",
                            max_attempts=5,
                        )
                last_enqueued_hour = hour_key
                logger.info("maintenance job scheduled hour=%s job_id=%s", hour_key, job_id)
            try:
                await asyncio.wait_for(stop.wait(), timeout=poll_seconds)
            except TimeoutError:
                pass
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
        loop.run_until_complete(run_scheduler(stop_event=stop))
    finally:
        loop.close()


if __name__ == "__main__":
    main()
