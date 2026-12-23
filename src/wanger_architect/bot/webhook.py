import hmac
import json
from typing import Annotated

from aiogram import Bot
from aiogram.types import Update
from fastapi import APIRouter, Header, HTTPException, Request, status

from wanger_architect.bot.dispatcher import dispatcher
from wanger_architect.core.config import get_settings
from wanger_architect.core.redis import (
    claim_telegram_update,
    complete_telegram_update,
    release_telegram_update,
)

router = APIRouter(tags=["telegram"])
MAX_WEBHOOK_BODY_BYTES = 1_048_576


@router.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    secret_header: Annotated[
        str | None, Header(alias="X-Telegram-Bot-Api-Secret-Token")
    ] = None,
) -> dict[str, str]:
    settings = get_settings()
    expected_secret = settings.telegram_webhook_secret.get_secret_value()
    bot_token = settings.telegram_bot_token.get_secret_value()
    if not expected_secret or not bot_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram webhook is not configured",
        )
    if secret_header is None or not hmac.compare_digest(secret_header, expected_secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret",
        )
    media_type = request.headers.get("content-type", "").split(";", maxsplit=1)[0].strip()
    if media_type.lower() != "application/json":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Telegram updates must use application/json",
        )

    # Enforce the limit while streaming, not only from Content-Length: clients
    # can omit that header or send a misleading value.
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_WEBHOOK_BODY_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Telegram update body is too large",
            )
        body.extend(chunk)

    try:
        payload = json.loads(body)
        update_id = payload["update_id"]
        if type(update_id) is not int or update_id < 0:
            raise ValueError("invalid update id")
    except (KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Telegram update",
        ) from None

    try:
        claim_token = await claim_telegram_update(update_id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram update processing is temporarily unavailable",
        ) from exc
    if claim_token == "done":
        return {"status": "duplicate"}
    if claim_token == "processing":
        # Do not acknowledge an update owned by another worker. Ask Telegram
        # to retry after the current claim is completed or its lease expires.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram update is still processing; retry later",
            headers={"Retry-After": "5"},
        )

    bot = Bot(token=bot_token)
    try:
        update = Update.model_validate(payload, context={"bot": bot})
        await dispatcher.feed_update(bot, update)
        await complete_telegram_update(update_id, claim_token)
    except Exception:
        await release_telegram_update(update_id, claim_token)
        raise
    finally:
        await bot.session.close()
    return {"status": "ok"}
