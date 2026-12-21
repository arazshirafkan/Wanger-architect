from redis.asyncio import Redis, from_url

from wanger_architect.core.config import get_settings

_client: Redis = from_url(get_settings().redis_url, decode_responses=True)


async def check_redis() -> None:
    await _client.ping()


async def close_redis() -> None:
    await _client.aclose()
