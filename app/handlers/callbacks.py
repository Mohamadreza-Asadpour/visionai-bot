from __future__ import annotations

import datetime as dt

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery

from ..context import get_context
from ..keyboards.menus import (
    ActCB,
    MenuCB,
    SetCB,
    ToolCB,
    main_menu,
    qa_only,
    settings_menu,
    settings_text,
)
from ..texts import t
from ..utils.formatting import strip_html
from ..utils.logger import get_logger
from .images import run_tool_on_session

log = get_logger("callbacks")

router = Router(name="callbacks")


async def _answer(cb: CallbackQuery) -> None:
    try:
        await cb.answer()
    except Exception:
        pass


@router.callback_query(MenuCB.filter(F.action == "home"))
async def cb_home(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    if cb.message is None:
        return
    try:
        await cb.message.edit_text(t(lang, "welcome"), reply_markup=main_menu(lang))
    except Exception:
        await cb.message.answer(t(lang, "welcome"), reply_markup=main_menu(lang))


@router.callback_query(MenuCB.filter(F.action == "about"))
async def cb_about(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    from .commands import _about_text
    if cb.message is None:
        return
    text = await _about_text(lang)
    try:
        await cb.message.edit_text(text, reply_markup=admin_home_or_main(lang))
    except Exception:
        await cb.message.answer(text, reply_markup=admin_home_or_main(lang))


def admin_home_or_main(lang: str):  # noqa: ANN201
    return main_menu(lang)


@router.callback_query(MenuCB.filter(F.action == "settings"))
async def cb_settings(cb: CallbackQuery, lang: str = "en", user_row=None) -> None:  # noqa: ANN001
    await _answer(cb)
    if cb.message is None:
        return
    markup = settings_menu(
        lang,
        language=user_row["language"],
        detail=user_row["detail"],
        quality=user_row["quality"],
        updates=bool(user_row["updates"]),
    )
    try:
        await cb.message.edit_text(settings_text(lang), reply_markup=markup)
    except Exception:
        await cb.message.answer(settings_text(lang), reply_markup=markup)


@router.callback_query(ToolCB.filter())
async def cb_tool(cb: CallbackQuery, callback_data: ToolCB, lang: str = "en") -> None:
    await _answer(cb)
    if cb.message is None:
        return
    app = get_context()
    uid = cb.from_user.id
    mode = callback_data.mode

    if mode == "compare":
        app.sessions.set_pending(uid, "compare:1")
        await _send(cb, t(lang, "compare_first"))
        return
    if mode == "question":
        session = app.sessions.get(uid)
        if session is None:
            await _send(cb, t(lang, "qa_no_image"), main_menu(lang))
        else:
            await _send(cb, t(lang, "ask_hint"), qa_only(lang))
        return

    if mode in {"detect", "ocr", "describe", "chart", "inspect", "screenshot"}:
        session = app.sessions.get(uid)
        if session is not None and session.temp_path:
            await run_tool_on_session(cb, lang, mode)
        else:
            app.sessions.set_pending(uid, mode)
            await _send(cb, t(lang, f"pending_{mode}"))


async def _send(cb: CallbackQuery, text: str, markup=None) -> None:
    if cb.message is None:
        return
    try:
        await cb.message.edit_text(text, reply_markup=markup)
    except Exception:
        try:
            await cb.message.answer(text, reply_markup=markup)
        except Exception:
            log.warning("could not deliver callback reply")


@router.callback_query(ActCB.filter(F.action == "again"))
async def cb_again(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    if cb.message is None:
        return
    app = get_context()
    uid = cb.from_user.id
    session = app.sessions.get(uid)
    if session is None or not session.mode:
        await _send(cb, t(lang, "qa_no_image"), main_menu(lang))
        return
    await run_tool_on_session(cb, lang, session.mode)


@router.callback_query(ActCB.filter(F.action == "ask"))
async def cb_ask(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    await _send(cb, t(lang, "ask_hint"), qa_only(lang))


@router.callback_query(ActCB.filter(F.action == "report"))
async def cb_report(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    if cb.message is None:
        return
    app = get_context()
    session = app.sessions.get(cb.from_user.id)
    if session is None or not session.last_report:
        await _send(cb, t(lang, "qa_no_image"), main_menu(lang))
        return
    plain = strip_html(session.last_report)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = t(lang, "report_file", ts=stamp)
    caption = t(lang, "report_caption", ts=stamp)
    document = BufferedInputFile(plain.encode("utf-8"), filename=filename)
    try:
        await cb.message.answer_document(document, caption=caption)
    except Exception:
        log.exception("report download failed")


@router.callback_query(ActCB.filter(F.action == "compare_again"))
async def cb_compare_again(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    app = get_context()
    app.sessions.set_pending(cb.from_user.id, "compare:1")
    await _send(cb, t(lang, "compare_first"))


@router.callback_query(ActCB.filter(F.action == "cancel"))
async def cb_cancel(cb: CallbackQuery, lang: str = "en") -> None:
    await _answer(cb)
    app = get_context()
    app.sessions.clear(cb.from_user.id)
    await _send(cb, t(lang, "cancel_done"), main_menu(lang))


@router.callback_query(SetCB.filter())
async def cb_setting(cb: CallbackQuery, callback_data: SetCB, lang: str = "en", user_row=None) -> None:  # noqa: ANN001
    await _answer(cb)
    if cb.message is None or user_row is None:
        return
    app = get_context()
    uid = cb.from_user.id
    key = callback_data.key
    value = callback_data.value

    if key == "clear":
        app.sessions.clear(uid)
        await _answer_with_toast(cb, t(lang, "cleared_context"))
        return
    if key not in {"language", "detail", "quality", "updates"}:
        return

    try:
        stored = int(value) if key == "updates" else value
        await app.repo.set_pref(uid, key, stored)
    except Exception:
        log.exception("failed to persist preference")
        return

    if key == "language":
        lang = value

    row = await app.repo.get_user(uid)
    markup = settings_menu(
        lang,
        language=row["language"],
        detail=row["detail"],
        quality=row["quality"],
        updates=bool(row["updates"]),
    )
    try:
        await cb.message.edit_text(settings_text(lang), reply_markup=markup)
    except Exception:
        pass


async def _answer_with_toast(cb: CallbackQuery, text: str) -> None:
    try:
        await cb.answer(text, show_alert=False)
    except Exception:
        pass
