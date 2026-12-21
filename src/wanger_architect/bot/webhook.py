import hmac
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

    try:
        payload = await request.json()
        update_id = payload["update_id"]
        if type(update_id) is not int or update_id < 0:
            raise ValueError("invalid update id")
    except (KeyError, TypeError, ValueError):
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
        # A concurrent worker (or a previous worker that has not yet lost its
        # lease) owns this update. A 503 asks Telegram to retry instead of
        # acknowledging an update that may not have been processed.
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
