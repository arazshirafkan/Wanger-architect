from uuid import uuid4

import pytest
from redis.asyncio import Redis

from wanger_architect.core.config import get_settings
from wanger_architect.core.redis import (
    claim_telegram_update,
    complete_telegram_update,
    consume_google_nonce,
    consume_rate_limit,
    issue_google_nonce,
    release_telegram_update,
)


@pytest.mark.asyncio
async def test_google_nonce_is_single_use(monkeypatch: pytest.MonkeyPatch) -> None:
    client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    monkeypatch.setattr("wanger_architect.core.redis._client", client)
    try:
        nonce = await issue_google_nonce()
        assert len(nonce) >= 32
        assert await consume_google_nonce(nonce) is True
        assert await consume_google_nonce(nonce) is False
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_redis_rate_limit_enforces_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    monkeypatch.setattr("wanger_architect.core.redis._client", client)
    key = f"test:rate:{uuid4()}"
    try:
        assert await consume_rate_limit(key, 2, 60) is True
        assert await consume_rate_limit(key, 2, 60) is True
        assert await consume_rate_limit(key, 2, 60) is False
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_telegram_update_claim_is_retryable_then_deduplicated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    monkeypatch.setattr("wanger_architect.core.redis._client", client)
    update_id = uuid4().int
    try:
        first_claim = await claim_telegram_update(update_id)
        assert first_claim not in {"done", "processing"}
        assert await claim_telegram_update(update_id) == "processing"

        await release_telegram_update(update_id, first_claim)
        retry_claim = await claim_telegram_update(update_id)
        assert retry_claim not in {"done", "processing"}

        await complete_telegram_update(update_id, retry_claim)
        assert await claim_telegram_update(update_id) == "done"
    finally:
        await client.aclose()
