from redis.asyncio import Redis, from_url

from wanger_architect.core.config import get_settings

# redis-py's from_url factory is not fully typed in the installed release.
_client: Redis = from_url(  # type: ignore[no-untyped-call]
    get_settings().redis_url,
    decode_responses=True,
)


async def check_redis() -> None:
    await _client.ping()


async def close_redis() -> None:
    await _client.aclose()
