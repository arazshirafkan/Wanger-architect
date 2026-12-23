from aiogram import Dispatcher

from wanger_architect.bot.handlers import router
from wanger_architect.bot.middleware import WangerAccountMiddleware

dispatcher = Dispatcher()
router.message.outer_middleware(WangerAccountMiddleware())
dispatcher.include_router(router)
