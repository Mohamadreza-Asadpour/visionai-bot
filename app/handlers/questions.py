from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from ..keyboards.menus import after_analysis, main_menu, qa_only
from ..services.vision_ai import VisionError, VisionUnavailableError
from ..texts import t
from ..utils.formatting import chunk_message, progress_message
from ..utils.logger import get_logger
from .images import _load_session_image

log = get_logger("questions")

router = Router(name="questions")


# any normal text = a question about the last image
@router.message(F.text & ~F.text.startswith("/"))
async def handle_question(
    message: Message, lang: str = "en", user_row=None  # noqa: ANN001
) -> None:
    app = get_context()
    uid = message.from_user.id
    session = app.sessions.get(uid)

    if session is None or not session.temp_path:
        await message.answer(t(lang, "qa_no_image"), reply_markup=main_menu(lang))
        return

    pil = await _load_session_image(message.bot, session)
    if pil is None:
        await message.answer(t(lang, "err_download"), reply_markup=main_menu(lang))
        return

    detail = user_row["detail"] if user_row is not None else "concise"
    status = await message.answer(progress_message(t(lang, "note_question")))
    try:
        answer = await app.orchestrator.answer_question(
            message.text or "", pil, lang, detail, session.history,
        )
    except VisionUnavailableError:
        await _edit(status, t(lang, "err_vlm_missing"), lang)
        return
    except VisionError as exc:
        log.error("question failed: %s", exc)
        await _edit(status, t(lang, "err_generic"), lang)
        return
    except Exception:
        log.exception("question processing failed")
        await _edit(status, t(lang, "err_generic"), lang)
        return
    else:
        try:
            await status.delete()
        except Exception:
            pass

    app.sessions.add_history(uid, message.text or "", answer)
    try:
        await app.repo.log_usage(uid, "question")
    except Exception:
        log.warning("usage logging failed", exc_info=True)

    chunks = chunk_message(answer)
    for i, chunk in enumerate(chunks):
        is_last = i == len(chunks) - 1
        await message.answer(
            chunk,
            reply_markup=after_analysis(lang, "question") if is_last else qa_only(lang),
        )


async def _edit(status: Message, text: str, lang: str) -> None:
    try:
        await status.edit_text(text, reply_markup=main_menu(lang))
    except Exception:
        pass


@router.message(F.photo & F.media_group_id)
async def album_fallback(message: Message, lang: str = "en") -> None:
    await message.answer(t(lang, "err_album"))


@router.message()
async def unsupported_fallback(message: Message, lang: str = "en") -> None:
    if message.media_group_id:
        await message.answer(t(lang, "err_album"))
        return
    await message.answer(t(lang, "err_unsupported"), reply_markup=main_menu(lang))
