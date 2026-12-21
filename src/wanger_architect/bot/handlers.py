from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from wanger_architect.core.config import get_settings
from wanger_architect.users.models import User

router = Router(name="wanger-architect")


def _is_persian(user: User | None, message: Message) -> bool:
    if user is not None:
        return user.preferred_language == "fa"
    language_code = message.from_user.language_code if message.from_user else None
    return language_code == "fa"


def _login_keyboard(is_persian: bool) -> InlineKeyboardMarkup | None:
    url = get_settings().telegram_mini_app_url
    if not url:
        return None
    label = "ورود با گوگل" if is_persian else "Continue with Google"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, web_app=WebAppInfo(url=url))]
        ]
    )


def _workspace_keyboard(is_persian: bool) -> InlineKeyboardMarkup | None:
    url = get_settings().telegram_mini_app_url
    if not url:
        return None
    label = "باز کردن فضای وانگر" if is_persian else "Open Wanger workspace"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, web_app=WebAppInfo(url=url))]
        ]
    )


@router.message(CommandStart())
async def start(message: Message, wanger_user: User | None = None) -> None:
    is_persian = _is_persian(wanger_user, message)
    if wanger_user is not None:
        text = (
            "خوش آمدی. حساب وانگر شما متصل است."
            if is_persian
            else "Welcome back. Your Wanger account is connected."
        )
        await message.answer(text)
        return

    text = (
        "برای استفاده از امکانات، ابتدا با حساب گوگل وارد شوید. "
        "عضویت در هیچ کانالی اجباری نیست."
        if is_persian
        else "Sign in with Google to connect your Wanger account. "
        "Joining any Telegram channel is never required."
    )
    await message.answer(text, reply_markup=_login_keyboard(is_persian))


@router.message(Command("account"))
async def account(message: Message, wanger_user: User | None = None) -> None:
    is_persian = _is_persian(wanger_user, message)
    if wanger_user is None:
        text = (
            "حساب وانگر شما هنوز متصل نشده است. ابتدا با گوگل وارد شوید."
            if is_persian
            else "Your Wanger account is not connected yet. Sign in with Google first."
        )
        await message.answer(text, reply_markup=_login_keyboard(is_persian))
        return

    text = (
        f"حساب شما متصل است. زبان: {wanger_user.preferred_language}"
        if is_persian
        else f"Your account is connected. Language: {wanger_user.preferred_language}"
    )
    await message.answer(text)


@router.message(Command("help"))
async def help_command(message: Message, wanger_user: User | None = None) -> None:
    is_persian = _is_persian(wanger_user, message)
    text = (
        (
            "دستورات: /start برای شروع، /account برای وضعیت حساب، "
            "/architect برای باز کردن معمار هوشمند، /help برای راهنما."
        )
        if is_persian
        else (
            "Commands: /start to begin, /account for account status, "
            "/architect for AI Architect, /help for help."
        )
    )
    await message.answer(text)


@router.message(Command("architect"))
async def architect_command(message: Message, wanger_user: User | None = None) -> None:
    is_persian = _is_persian(wanger_user, message)
    if wanger_user is None:
        text = (
            "برای استفاده از معمار هوشمند ابتدا با گوگل از طریق برنامه کوچک تلگرام وارد شوید."
            if is_persian
            else "Sign in with Google through the Telegram Mini App before using AI Architect."
        )
        await message.answer(text, reply_markup=_login_keyboard(is_persian))
        return
    text = (
        (
            "برای گفت‌وگو با معمار هوشمند، فضای کار را باز کنید. "
            "پیش از ارسال هر پیام، رضایت پردازش خارجی را جداگانه تأیید می‌کنید."
        )
        if is_persian
        else (
            "Open the workspace to chat with AI Architect. "
            "You will separately confirm external processing before each message."
        )
    )
    await message.answer(text, reply_markup=_workspace_keyboard(is_persian))


@router.message()
async def protected_message(message: Message, wanger_user: User | None = None) -> None:
    is_persian = _is_persian(wanger_user, message)
    if wanger_user is None:
        text = (
            "برای ادامه، ابتدا با گوگل از طریق برنامه کوچک تلگرام وارد شوید."
            if is_persian
            else "To continue, sign in with Google through the Telegram Mini App first."
        )
        await message.answer(text, reply_markup=_login_keyboard(is_persian))
        return

    text = (
        (
            "حساب شما متصل است. برای استفاده از معمار هوشمند و ابزارهای وانگر، "
            "فضای کار را باز کنید."
        )
        if is_persian
        else (
            "Your account is connected. Open the Wanger workspace "
            "to use AI Architect and the shared tools."
        )
    )
    await message.answer(text, reply_markup=_workspace_keyboard(is_persian))


