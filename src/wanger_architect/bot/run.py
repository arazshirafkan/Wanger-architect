import asyncio

from aiogram import Bot
from aiogram.types import BotCommand

from wanger_architect.bot.dispatcher import create_dispatcher
from wanger_architect.core.config import get_settings


async def run_polling() -> None:
    settings = get_settings()
    token = settings.telegram_bot_token.get_secret_value()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to run the Telegram bot")

    bot = Bot(token=token)
    try:
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Start Wanger Architect"),
                BotCommand(command="account", description="Account status"),
                BotCommand(command="help", description="Help"),
            ]
        )
        await create_dispatcher().start_polling(bot)
    finally:
        await bot.session.close()


def main() -> None:
    asyncio.run(run_polling())


if __name__ == "__main__":
    main()
