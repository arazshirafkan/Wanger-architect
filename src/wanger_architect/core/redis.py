import hashlib
import secrets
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


async def record_public_event(event: str, day: str) -> int:
    """Store only a daily aggregate counter, never a user-level event record."""
    if not await consume_rate_limit(f"analytics:ingest:{day}", 10000, 24 * 60 * 60):
        return 0
    key = f"analytics:daily:{day}:{event}"
    count = await cast(Awaitable[int], _client.incr(key))
    if count == 1:
        await _client.expire(key, 90 * 24 * 60 * 60)
    return count


async def get_public_event_summary(days: int = 30) -> list[dict[str, str | int]]:
    """Read allowlisted daily totals; never expose individual events or identities."""
    from datetime import UTC, datetime, timedelta

    event_names = (
        "landing_view",
        "workspace_open",
        "calculators_open",
        "projects_open",
        "documents_open",
        "help_open",
    )
    today = datetime.now(UTC).date()
    keys: list[str] = []
    labels: list[tuple[str, str]] = []
    for offset in range(days):
        day = (today - timedelta(days=offset)).isoformat()
        for event in event_names:
            keys.append(f"analytics:daily:{day}:{event}")
            labels.append((day, event))
    values = await _client.mget(keys)
    return [
        {"day": day, "event": event, "count": int(value)}
        for (day, event), value in zip(labels, values, strict=True)
        if value is not None
    ]


async def issue_google_nonce() -> str:
    nonce = secrets.token_urlsafe(32)
    nonce_hash = hashlib.sha256(nonce.encode()).hexdigest()
    result = await _client.set(f"auth:google:nonce:{nonce_hash}", "1", ex=300, nx=True)
    if result is None:
        raise RuntimeError("Unable to issue a unique Google nonce")
    return nonce


async def consume_google_nonce(nonce: str) -> bool:
    nonce_hash = hashlib.sha256(nonce.encode()).hexdigest()
    script = (
        "if redis.call('GET', KEYS[1]) then "
        "return redis.call('DEL', KEYS[1]); end; return 0"
    )
    result = _client.eval(script, 1, f"auth:google:nonce:{nonce_hash}")
    consumed = await cast(Awaitable[int], result)
    return consumed == 1


async def claim_telegram_update(update_id: int) -> str:
    """Atomically return a claim token, 'done', or 'processing'.

    An update already being processed must not be dispatched by a second
    worker. The five-minute lease permits recovery if the owning worker dies.
    """
    claim_token = secrets.token_urlsafe(18)
    script = (
        "local current = redis.call('GET', KEYS[1]); "
        "if current == 'done' then return 'done'; end; "
        "if current then return 'processing'; end; "
        "redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[2], 'NX'); "
        "return ARGV[1]"
    )
    result = _client.eval(
        script, 1, f"telegram:update:{update_id}", claim_token, "300"
    )
    return await cast(Awaitable[str], result)


async def complete_telegram_update(update_id: int, claim_token: str) -> None:
    script = (
        "if redis.call('GET', KEYS[1]) == ARGV[1] then "
        "redis.call('SET', KEYS[1], 'done', 'EX', ARGV[2]); return 1; "
        "end; return 0"
    )
    result = _client.eval(
        script, 1, f"telegram:update:{update_id}", claim_token, "86400"
    )
    await cast(Awaitable[int], result)


async def release_telegram_update(update_id: int, claim_token: str) -> None:
    script = (
        "if redis.call('GET', KEYS[1]) == ARGV[1] then "
        "return redis.call('DEL', KEYS[1]); end; return 0"
    )
    result = _client.eval(script, 1, f"telegram:update:{update_id}", claim_token)
    await cast(Awaitable[int], result)


async def close_redis() -> None:
    await _client.aclose()
