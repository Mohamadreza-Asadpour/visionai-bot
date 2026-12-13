from __future__ import annotations

import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from ..context import get_context
from ..keyboards.menus import AdmCB, admin_main, admin_pages
from ..texts import t
from ..utils.formatting import DIVIDER, esc
from ..utils.logger import get_logger

log = get_logger("admin")

router = Router(name="admin")

FEATURE_LABELS = {
    "detect": "🎯 Object Detection",
    "ocr": "📝 OCR",
    "describe": "🧠 AI Analysis",
    "screenshot": "🖥 Screenshot Analysis",
    "chart": "📊 Chart Analysis",
    "compare": "🆚 Comparison",
    "inspect": "🛠 Inspection",
    "question": "❓ Q&A",
}

PAGE_SIZE = 8


def _is_admin(user_id: int) -> bool:
    return get_context().settings.is_admin(user_id)


@router.message(Command("admin"))
async def cmd_admin(message: Message, lang: str = "en") -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(t(lang, "admin_denied"))
        return
    await message.answer(t(lang, "admin_title"), reply_markup=admin_main(lang))


@router.message(Command("stats"))
async def cmd_stats(message: Message, lang: str = "en") -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(t(lang, "admin_denied"))
        return
    app = get_context()
    await message.answer(await _dashboard_text(lang))


@router.callback_query(AdmCB.filter(F.section == "root"))
async def adm_root(cb: CallbackQuery, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is not None:
        try:
            await cb.message.edit_text(t(lang, "admin_title"), reply_markup=admin_main(lang))
        except Exception:
            await cb.message.answer(t(lang, "admin_title"), reply_markup=admin_main(lang))


@router.callback_query(AdmCB.filter(F.section == "dash"))
async def adm_dash(cb: CallbackQuery, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is None:
        return
    text = await _dashboard_text(lang)
    await _render(cb, text, admin_pages(lang, "dash", 0, 1))


@router.callback_query(AdmCB.filter(F.section == "stats"))
async def adm_stats(cb: CallbackQuery, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is None:
        return
    app = get_context()
    try:
        by_feature = await app.repo.usage_by_feature()
        total_usage = await app.repo.total_usage()
        usage_today = await app.repo.usage_today()
        most_used = await app.repo.most_used_feature()
    except Exception:
        log.exception("stats query failed")
        await _render(cb, esc(t(lang, "admin_empty")), admin_main(lang))
        return

    lines = [
        f"📈 <b>Usage Statistics</b>\n{DIVIDER}",
        f"• Total requests: <b>{total_usage}</b>",
        f"• Requests today: <b>{usage_today}</b>",
        f"• Most used feature: <b>{FEATURE_LABELS.get(most_used, most_used or '—')}</b>",
        "",
        "<b>By feature</b>",
    ]
    if by_feature:
        for feature, count in by_feature.items():
            label = FEATURE_LABELS.get(feature, feature)
            pct = (count / total_usage * 100) if total_usage else 0
            bar = "▰" * max(1, round(pct / 10)) if count else "▱"
            lines.append(f"• {label} — <b>{count}</b> ({pct:.0f}%) {bar}")
    else:
        lines.append(f"• {esc(t(lang, 'admin_empty'))}")
    await _render(cb, "\n".join(lines), admin_pages(lang, "stats", 0, 1))


@router.callback_query(AdmCB.filter(F.section == "users"))
async def adm_users(cb: CallbackQuery, callback_data: AdmCB, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is None:
        return
    app = get_context()
    page = callback_data.page
    try:
        total = await app.repo.total_users()
        rows = await app.repo.recent_users(limit=PAGE_SIZE, offset=page * PAGE_SIZE)
    except Exception:
        log.exception("users query failed")
        await _render(cb, esc(t(lang, "admin_empty")), admin_main(lang))
        return

    lines = [f"👥 <b>Users</b> — total <b>{total}</b>\n{DIVIDER}"]
    if not rows:
        lines.append(esc(t(lang, "admin_empty")))
    for row in rows:
        name = row["username"] and f"@{row['username']}" or (row["first_name"] or "")
        blocked = " ⛔" if row["is_blocked"] else ""
        lines.append(
            f"• <b>{row['tg_id']}</b> {esc(name)}{blocked} · "
            f"{row['total_images']} images · {row['language']}"
        )
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    await _render(cb, "\n".join(lines), admin_pages(lang, "users", page, pages))


@router.callback_query(AdmCB.filter(F.section == "ai"))
async def adm_ai(cb: CallbackQuery, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is None:
        return
    app = get_context()
    vision = (
        t(lang, "status_configured", model=app.vision.model_name, provider=app.vision.provider_name)
        if app.vision.available else t(lang, "status_missing")
    )
    yolo = (
        t(lang, "status_yolo", model=app.settings.yolo_model)
        if app.detector.engine == "yolo" else t(lang, "status_yolo_missing")
    )
    ocr = t(lang, "status_ocr", engine=app.ocr.engine_name)
    uptime = _uptime(app)
    lines = [
        f"🧠 <b>AI Service Status</b>\n{DIVIDER}",
        f"• {vision}",
        f"• {yolo}",
        f"• {ocr}",
        f"• ⏱ Uptime: {uptime}",
        "",
        f"💡 {esc(t(lang, 'adm_test'))} performs an end-to-end model call.",
    ]
    await _render(cb, "\n".join(lines), admin_pages(lang, "ai", 0, 1))


@router.callback_query(AdmCB.filter(F.section == "cfg"))
async def adm_cfg(cb: CallbackQuery, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is None:
        return
    app = get_context()
    s = app.settings
    lines = [
        f"⚙️ <b>Bot Configuration</b> <i>(non-secret)</i>\n{DIVIDER}",
        f"• MAX_IMAGE_SIZE_MB: <b>{s.max_image_size_mb}</b>",
        f"• MAX_IMAGE_DIMENSION: <b>{s.max_image_dimension}</b>",
        f"• RATE_LIMIT_PER_MINUTE: <b>{s.rate_limit_per_minute}</b>",
        f"• MAX_DAILY_REQUESTS: <b>{s.max_daily_requests or '∞'}</b>",
        f"• YOLO_MODEL: <b>{esc(s.yolo_model)}</b> (conf {s.yolo_confidence})",
        f"• OCR_ENGINE: <b>{esc(s.ocr_engine)}</b> (active: {esc(app.ocr.engine_name)})",
        f"• DEFAULT_LANGUAGE: <b>{esc(s.default_language)}</b>",
        f"• VISION_PROVIDER: <b>{esc(s.vision_provider)}</b>",
        f"• Admins: <b>{len(s.admin_id_list)}</b>",
        f"• Version: <b>1.0.0</b>",
    ]
    await _render(cb, "\n".join(lines), admin_pages(lang, "cfg", 0, 1))


@router.callback_query(AdmCB.filter(F.section == "logs"))
async def adm_logs(cb: CallbackQuery, callback_data: AdmCB, lang: str = "en") -> None:
    await cb.answer()
    if cb.message is None:
        return
    app = get_context()
    page = callback_data.page
    try:
        rows = await app.repo.recent_usage(limit=PAGE_SIZE, offset=page * PAGE_SIZE)
        total = await app.repo.total_usage()
    except Exception:
        log.exception("logs query failed")
        await _render(cb, esc(t(lang, "admin_empty")), admin_main(lang))
        return

    lines = [f"📋 <b>Activity Logs</b>\n{DIVIDER}"]
    if not rows:
        lines.append(esc(t(lang, "admin_empty")))
    for row in rows:
        feature = FEATURE_LABELS.get(row["feature"], row["feature"])
        user = row["username"] and f"@{row['username']}" or str(row["tg_id"])
        lines.append(f"• <code>{row['created_at']}</code> · {feature} · {esc(user)}")
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    await _render(cb, "\n".join(lines), admin_pages(lang, "logs", page, pages))


@router.callback_query(AdmCB.filter(F.section == "test"))
async def adm_test(cb: CallbackQuery, lang: str = "en") -> None:
    if cb.message is None:
        await cb.answer()
        return
    app = get_context()
    if not app.vision.available:
        await cb.answer(t(lang, "err_vlm_missing"), show_alert=True)
        return
    await cb.answer("🧪 Testing…")
    ok, latency, answer = await app.vision.ping()
    if ok:
        text = t(lang, "test_ok", model=esc(app.vision.model_name), ms=latency, answer=esc(answer))
    else:
        text = t(lang, "test_fail", error=esc(answer))
    try:
        await cb.message.answer(text, reply_markup=admin_pages(lang, "test", 0, 1))
    except Exception:
        log.exception("admin test reply failed")


async def _dashboard_text(lang: str) -> str:
    app = get_context()
    try:
        total_users = await app.repo.total_users()
        active = await app.repo.active_today()
        total_usage = await app.repo.total_usage()
        by_feature = await app.repo.usage_by_feature()
        most_used = await app.repo.most_used_feature()
    except Exception:
        log.exception("dashboard query failed")
        return esc(t(lang, "admin_empty"))

    sessions = app.sessions.active_count()
    top = FEATURE_LABELS.get(most_used, most_used or "—")
    lines = [
        f"{t(lang, 'admin_title')}",
        f"👥 Users: <b>{total_users}</b> · active today: <b>{active}</b>",
        f"🔁 Total requests: <b>{total_usage}</b>",
        f"⭐ Top feature: <b>{top}</b>",
        f"🖼 Active image sessions: <b>{sessions}</b>",
        "",
        "<b>Feature breakdown</b>",
    ]
    if by_feature:
        for feature, count in sorted(by_feature.items(), key=lambda kv: -kv[1]):
            lines.append(f"• {FEATURE_LABELS.get(feature, feature)} — <b>{count}</b>")
    else:
        lines.append(f"• {esc(t(lang, 'admin_empty'))}")
    lines.append("")
    lines.append(f"⏱ Uptime: {_uptime(app)}")
    return "\n".join(lines)


def _uptime(app) -> str:  # noqa: ANN001
    seconds = int(time.monotonic() - app.started_at)
    hours, rem = divmod(seconds, 3600)
    minutes, _secs = divmod(rem, 60)
    return f"{hours}h {minutes}m"


async def _render(cb: CallbackQuery, text: str, markup) -> None:  # noqa: ANN001
    if cb.message is None:
        return
    try:
        await cb.message.edit_text(text, reply_markup=markup)
    except Exception:
        try:
            await cb.message.answer(text, reply_markup=markup)
        except Exception:
            log.warning("admin render failed")
