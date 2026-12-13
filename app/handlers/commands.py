from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from ..context import get_context
from ..keyboards.menus import main_menu, settings_text
from ..texts import t

router = Router(name="commands")


@router.message(CommandStart())
async def cmd_start(message: Message, lang: str = "en") -> None:
    await message.answer(t(lang, "welcome"), reply_markup=main_menu(lang))


@router.message(Command("help"))
async def cmd_help(message: Message, lang: str = "en") -> None:
    await message.answer(t(lang, "help"))


@router.message(Command("about"))
async def cmd_about(message: Message, lang: str = "en") -> None:
    await message.answer(await _about_text(lang))


async def _about_text(lang: str) -> str:
    app = get_context()
    vision_status = (
        t(lang, "status_configured", model=app.vision.model_name, provider=app.vision.provider_name)
        if app.vision.available else t(lang, "status_missing")
    )
    yolo_status = (
        t(lang, "status_yolo", model=app.settings.yolo_model)
        if app.detector.engine == "yolo" else t(lang, "status_yolo_missing")
    )
    ocr_status = t(lang, "status_ocr", engine=app.ocr.engine_name)

    try:
        users = await app.repo.total_users()
    except Exception:
        users = 0

    from .. import __version__
    return t(
        lang, "about",
        version=__version__,
        vision_status=vision_status,
        yolo_status=yolo_status,
        ocr_status=ocr_status,
        users=users,
    )


@router.message(Command("analyze"))
async def cmd_analyze(message: Message, lang: str = "en") -> None:
    await _set_pending(message, lang, "describe")


@router.message(Command("detect"))
async def cmd_detect(message: Message, lang: str = "en") -> None:
    await _set_pending(message, lang, "detect")


@router.message(Command("ocr"))
async def cmd_ocr(message: Message, lang: str = "en") -> None:
    await _set_pending(message, lang, "ocr")


@router.message(Command("chart"))
async def cmd_chart(message: Message, lang: str = "en") -> None:
    await _set_pending(message, lang, "chart")


@router.message(Command("inspect"))
async def cmd_inspect(message: Message, lang: str = "en") -> None:
    await _set_pending(message, lang, "inspect")


@router.message(Command("screenshot"))
async def cmd_screenshot(message: Message, lang: str = "en") -> None:
    await _set_pending(message, lang, "screenshot")


@router.message(Command("compare"))
async def cmd_compare(message: Message, lang: str = "en") -> None:
    app = get_context()
    app.sessions.set_pending(message.from_user.id, "compare:1")
    await message.answer(t(lang, "compare_first"))


@router.message(Command("settings"))
async def cmd_settings(message: Message, lang: str = "en", user_row=None) -> None:  # noqa: ANN001
    await message.answer(settings_text(lang), reply_markup=_settings_kb(lang, user_row))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, lang: str = "en") -> None:
    app = get_context()
    uid = message.from_user.id
    had_something = (
        app.sessions.get(uid) is not None
        or app.sessions.get_pending(uid) is not None
    )
    app.sessions.clear(uid)
    if had_something:
        await message.answer(t(lang, "cancel_done"), reply_markup=main_menu(lang))
    else:
        await message.answer(t(lang, "cancel_nothing"), reply_markup=main_menu(lang))


async def _set_pending(message: Message, lang: str, mode: str) -> None:
    app = get_context()
    uid = message.from_user.id
    session = app.sessions.get(uid)
    if session is not None and session.temp_path:
        from .images import run_tool_on_session
        await run_tool_on_session(message, lang, mode)
        return
    app.sessions.set_pending(uid, mode)
    await message.answer(t(lang, f"pending_{mode}"))


def _settings_kb(lang: str, user_row) -> "InlineKeyboardMarkup | None":  # noqa: F821
    from aiogram.types import InlineKeyboardMarkup  # noqa: F401
    from ..keyboards.menus import settings_menu

    if user_row is None:
        from ..keyboards.menus import main_menu
        return main_menu(lang)
    return settings_menu(
        lang,
        language=user_row["language"],
        detail=user_row["detail"],
        quality=user_row["quality"],
        updates=bool(user_row["updates"]),
    )
