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
    count = await _client.eval(script, 1, key, window_seconds)
    return int(count) <= limit


async def close_redis() -> None:
    await _client.aclose()
