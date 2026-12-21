from collections.abc import Awaitable
from typing import cast

from redis.asyncio import Redis, from_url

from wanger_architect.core.config import get_settings

# redis-py's from_url factory is not fully typed in the installed release.
_client: Redis = from_url(  # type: ignore[no-untyped-call]
    get_settings().redis_url,
    decode_responses=True,
)


async def check_redis() -> None:
    await _client.ping()


async def consume_rate_limit(key: str, limit: int, window_seconds: int) -> bool:
    script = (
        "local count = redis.call('INCR', KEYS[1]); "
        "if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]); end; "
        "return count"
    )
    result = _client.eval(script, 1, key, str(window_seconds))
    count = await cast(Awaitable[int], result)
    return count <= limit


async def claim_telegram_update(update_id: int) -> bool:
    result = await _client.set(
        f"telegram:update:{update_id}",
        "1",
        ex=86_400,
        nx=True,
    )
    return result is not None


async def close_redis() -> None:
    await _client.aclose()
