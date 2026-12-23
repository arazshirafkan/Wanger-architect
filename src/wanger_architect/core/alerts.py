from __future__ import annotations

import asyncio
import logging
import time

import httpx

from wanger_architect.core.config import get_settings

logger = logging.getLogger(__name__)
_last_alert_at = 0.0
_alert_lock = asyncio.Lock()


async def notify_unhandled_error(request_id: str, method: str, error: Exception) -> None:
    """Send a rate-limited, data-minimal alert to an optional HTTPS webhook."""
    global _last_alert_at

    settings = get_settings()
    webhook = settings.error_alert_webhook_url.get_secret_value()
    if not webhook:
        return

    async with _alert_lock:
        now = time.monotonic()
        if now - _last_alert_at < settings.error_alert_min_interval_seconds:
            return
        _last_alert_at = now

    payload = {
        "text": "Wanger Architect encountered an unhandled server error.",
        "request_id": request_id,
        "method": method,
        "error_type": type(error).__name__,
    }
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.post(webhook, json=payload)
            response.raise_for_status()
    except httpx.HTTPError:
        logger.warning("Error alert delivery failed request_id=%s", request_id)
