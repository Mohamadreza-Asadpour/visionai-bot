from __future__ import annotations

import io

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, Message, PhotoSize

from config import settings
from ..context import get_context
from ..keyboards.menus import (
    MODES,
    after_analysis,
    after_compare,
    compare_waiting,
    image_menu,
    main_menu,
)
from ..services.analysis import AnalysisResult
from ..services.vision_ai import VisionError, VisionUnavailableError
from ..texts import mode_title, t
from ..utils.formatting import chunk_message, progress_message
from ..utils.images import (
    ImageValidationError,
    save_temp,
    validate_and_prepare,
)
from ..utils.logger import get_logger

log = get_logger("images")

router = Router(name="images")

_seen_albums: set[str] = set()


@router.message(F.photo)
async def handle_photo(message: Message, lang: str = "en") -> None:
    photo: PhotoSize = message.photo[-1]
    if message.media_group_id:
        if message.media_group_id in _seen_albums:
            return
        _seen_albums.add(message.media_group_id)
        if len(_seen_albums) > 128:
            _seen_albums.clear()
        await message.answer(t(lang, "err_album"))
        return

    app = get_context()
    uid = message.from_user.id
    try:
        prepared = await _download_and_prepare(message, photo.file_id, lang)
    except ImageValidationError as exc:
        await message.answer(_validation_message(exc, lang))
        return
    except Exception:
        log.exception("photo download failed")
        await message.answer(t(lang, "err_download"))
        return

    await _route_image(message, lang, prepared, photo.file_id)


@router.message(F.document)
async def handle_document(message: Message, lang: str = "en") -> None:
    document = message.document
    mime = document.mime_type or ""
    if mime and mime not in {
        "image/jpeg", "image/jpg", "image/png", "image/webp",
        "image/bmp", "image/tiff", "image/gif",
    }:
        await message.answer(t(lang, "err_invalid_image"))
        return
    if document.file_size and document.file_size > settings.max_image_size_bytes:
        await message.answer(t(lang, "err_too_large", max=settings.max_image_size_mb))
        return

    app = get_context()
    uid = message.from_user.id
    try:
        prepared = await _download_and_prepare(
            message, document.file_id, lang, filename=document.file_name or ""
        )
    except ImageValidationError as exc:
        await message.answer(_validation_message(exc, lang))
        return
    except Exception:
        log.exception("document download failed")
        await message.answer(t(lang, "err_download"))
        return

    await _route_image(message, lang, prepared, document.file_id)


async def _download_and_prepare(
    message: Message, file_id: str, lang: str, filename: str = ""
):
    bot = message.bot
    file = await bot.get_file(file_id)
    buffer = io.BytesIO()
    await bot.download(file, destination=buffer)
    data = buffer.getvalue()
    if not data:
        raise ImageValidationError("empty")
    return validate_and_prepare(
        data,
        filename,
        max_bytes=settings.max_image_size_bytes,
        max_dimension=settings.max_image_dimension,
    )


def _validation_message(exc: ImageValidationError, lang: str) -> str:
    if exc.args and exc.args[0] == "too_large":
        return t(lang, "err_too_large", max=settings.max_image_size_mb)
    if exc.args and exc.args[0] == "empty":
        return t(lang, "err_download")
    return t(lang, "err_invalid_image")


def _size_label(prepared) -> str:  # noqa: ANN001
    return f"{prepared.width}×{prepared.height}"


async def _route_image(message: Message, lang: str, prepared, file_id: str) -> None:
    app = get_context()
    uid = message.from_user.id

    pending = app.sessions.get_pending(uid)
    if pending == "compare:1":
        await _stage_compare_first(message, lang, prepared, file_id)
        return
    if pending == "compare:2":
        await _run_compare(message, lang, prepared, file_id)
        return

    if pending in MODES:
        session = app.sessions.create(
            uid, file_id, None, prepared.width, prepared.height, prepared.is_screenshot
        )
        temp_path = save_temp(prepared.image, settings.temp_dir)
        session.temp_path = str(temp_path)
        await _execute_and_deliver(message, lang, pending, prepared.image, session=session)
        return

    session = app.sessions.create(
        uid, file_id, None, prepared.width, prepared.height, prepared.is_screenshot
    )
    temp_path = save_temp(prepared.image, settings.temp_dir)
    session.temp_path = str(temp_path)

    text = t(lang, "image_received", size=_size_label(prepared))
    if prepared.is_screenshot:
        text += t(lang, "screenshot_note")
    await message.answer(text, reply_markup=image_menu(lang, prepared.is_screenshot))


async def _stage_compare_first(message: Message, lang: str, prepared, file_id: str) -> None:
    app = get_context()
    uid = message.from_user.id
    app.sessions.stage_compare_first(uid, {
        "image": prepared.image,
        "file_id": file_id,
        "label": _size_label(prepared),
    })
    app.sessions.set_pending(uid, "compare:2")
    await message.answer(
        t(lang, "compare_received_first", size=_size_label(prepared))
        + "\n\n" + t(lang, "compare_second"),
        reply_markup=compare_waiting(lang),
    )


async def _run_compare(message: Message, lang: str, prepared, file_id: str) -> None:
    app = get_context()
    uid = message.from_user.id
    first = app.sessions.pop_compare_first(uid)
    app.sessions.set_pending(uid, None)
    if first is None:
        app.sessions.set_pending(uid, "compare:1")
        await message.answer(t(lang, "compare_first"))
        return

    status = await message.answer(progress_message(t(lang, "note_compare")))
    try:
        result = await app.orchestrator.run_compare(
            first["image"], prepared.image, lang, "concise"
        )
    except VisionError as exc:
        await _report_vision_error(message, lang, exc, status)
        return
    except Exception:
        log.exception("compare failed")
        await _edit_status(status, t(lang, "err_generic"))
        return

    await _deliver(message, lang, "compare", result, status=status)
    await app.repo.log_usage(uid, "compare")


async def run_tool_on_session(update: Message | CallbackQuery, lang: str, mode: str) -> None:
    app = get_context()
    uid = update.from_user.id
    session = app.sessions.get(uid)
    message = update if isinstance(update, Message) else update.message
    if message is None:
        return
    if session is None or not session.temp_path:
        await message.answer(t(lang, "qa_no_image"), reply_markup=main_menu(lang))
        return
    pil = await _load_session_image(message.bot, session)
    if pil is None:
        await message.answer(t(lang, "err_download"), reply_markup=main_menu(lang))
        return
    await _execute_and_deliver(message, lang, mode, pil)


async def _execute_and_deliver(
    message: Message,
    lang: str,
    mode: str,
    pil,  # noqa: ANN001
    *,
    session=None,  # noqa: ANN001
) -> None:
    app = get_context()
    uid = message.from_user.id
    user_row = await app.repo.get_user(uid)
    detail = user_row["detail"] if user_row else "concise"
    quality = user_row["quality"] if user_row else "standard"

    status = await message.answer(progress_message(t(lang, f"note_{mode}")))
    try:
        result = await app.orchestrator.run(mode, pil, lang, detail)
    except VisionUnavailableError:
        await _edit_status(status, t(lang, "err_vlm_missing"), lang)
        return
    except VisionError as exc:
        await _report_vision_error(message, lang, exc, status)
        return
    except TimeoutError:
        await _edit_status(status, t(lang, "err_timeout"), lang)
        return
    except Exception:
        log.exception("analysis mode %s failed", mode)
        await _edit_status(status, t(lang, "err_generic"), lang)
        return

    try:
        await status.delete()
    except Exception:
        pass

    if session is not None:
        app.sessions.set_report(uid, mode, result.text)

    try:
        await app.repo.log_usage(uid, mode)
        if mode != "question":
            await app.repo.bump_total_images(uid)
    except Exception:
        log.warning("usage logging failed", exc_info=True)

    await _deliver(message, lang, mode, result)


async def _deliver(
    message: Message,
    lang: str,
    mode: str,
    result: AnalysisResult,
    *,
    status: Message | None = None,
) -> None:
    text = result.text
    chunks = chunk_message(text)
    last = chunks[-1] if chunks else text

    if result.photo:
        try:
            photo = BufferedInputFile(result.photo, filename="visionai_result.jpg")
            caption = last if len(last) <= 1024 else None
            if caption:
                chunks = chunks[:-1]
            await message.answer_photo(photo, caption=caption)
        except Exception:
            log.exception("failed to send annotated photo")

    for i, chunk in enumerate(chunks):
        is_last = i == len(chunks) - 1
        markup = (
            after_compare(lang) if mode == "compare" else after_analysis(lang, mode)
        ) if is_last else None
        await message.answer(chunk, reply_markup=markup)

    if status is not None:
        try:
            await status.delete()
        except Exception:
            pass


async def _report_vision_error(
    message: Message, lang: str, exc: VisionError, status: Message | None = None
) -> None:
    log.error("vision error: %s", exc)
    text = t(lang, "err_generic")
    if status is not None:
        await _edit_status(status, text, lang)
        return
    await message.answer(text, reply_markup=main_menu(lang))


async def _edit_status(status: Message, text: str, lang: str = "en") -> None:
    try:
        await status.edit_text(text, reply_markup=main_menu(lang))
    except Exception:
        pass


async def _load_session_image(bot, session):  # noqa: ANN001
    import asyncio

    from PIL import Image

    if session.temp_path:
        def _open():
            try:
                return Image.open(session.temp_path).convert("RGB")
            except Exception:
                return None

        pil = await asyncio.to_thread(_open)
        if pil is not None:
            return pil

    if session.file_id:
        try:
            file = await bot.get_file(session.file_id)
            buffer = io.BytesIO()
            await bot.download(file, destination=buffer)
            data = buffer.getvalue()
            if data:
                return Image.open(io.BytesIO(data)).convert("RGB")
        except Exception:
            log.exception("session image re-download failed")
    return None
