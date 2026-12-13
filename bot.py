from __future__ import annotations

import asyncio
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, Update

from app import __version__
from app.context import build_context
from app.database.repository import UserRepository  # noqa: F401
from app.handlers import admin, callbacks, commands, images, questions
from app.middlewares.logging_mw import LoggingMiddleware
from app.middlewares.throttling import ThrottlingMiddleware
from app.middlewares.user_ctx import UserContextMiddleware
from app.texts import t
from app.utils.logger import get_logger, setup_logging

log = get_logger("bot")

# what shows up in the telegram / menu
PUBLIC_COMMANDS = [
    BotCommand(command="start", description="Main menu"),
    BotCommand(command="help", description="Usage instructions"),
    BotCommand(command="analyze", description="Analyze an image with AI"),
    BotCommand(command="detect", description="Detect objects"),
    BotCommand(command="ocr", description="Extract text"),
    BotCommand(command="compare", description="Compare two images"),
    BotCommand(command="settings", description="Language, detail, quality"),
    BotCommand(command="cancel", description="Cancel current process"),
    BotCommand(command="about", description="About VisionAI"),
]


# last resort, user should never see a traceback
async def _global_error_handler(dp: Dispatcher, update: Update, exception: Exception) -> bool:
    log.exception("unhandled error: %s", type(exception).__name__)
    message = update.message
    callback = update.callback_query
    lang = "en"
    try:
        if message is not None and message.from_user:
            lang = (message.from_user.language_code or "en")[:2]
    except Exception:
        pass
    friendly = t(lang, "err_generic")
    try:
        if message is not None:
            await message.answer(friendly)
        elif callback is not None:
            await callback.answer(friendly, show_alert=True)
    except Exception:
        pass
    return True


def build_dispatcher(ctx) -> Dispatcher:  # noqa: ANN001
    dp = Dispatcher()

    # order matters: log -> throttle -> user ctx
    dp.update.outer_middleware(LoggingMiddleware())
    dp.update.outer_middleware(ThrottlingMiddleware(
        per_minute=ctx.settings.rate_limit_per_minute,
        daily_limit=ctx.settings.max_daily_requests,
        admin_ids=ctx.settings.admin_id_list,
    ))
    dp.update.outer_middleware(UserContextMiddleware(ctx.repo))

    dp.include_router(commands.router)
    dp.include_router(callbacks.router)
    dp.include_router(images.router)
    dp.include_router(admin.router)
    # keep this one last, it catches all plain text
    dp.include_router(questions.router)

    dp.errors.register(_global_error_handler)
    return dp


async def main() -> None:
    from config import settings

    setup_logging(settings.log_level, settings.log_dir)
    settings.ensure_dirs()

    # no token = nothing to do
    if not settings.bot_token:
        log.critical(
            "BOT_TOKEN is not configured. Copy .env.example to .env and set your "
            "Telegram bot token (from @BotFather), then run again."
        )
        sys.exit(1)

    if not settings.vision_configured:
        log.warning(
            "Vision-language model is not configured (VISION_API_URL / "
            "VISION_API_KEY / VISION_MODEL). AI features will ask the admin to "
            "configure them; detection/OCR still work with local engines."
        )

    ctx = build_context(settings)
    await ctx.db.connect()
    ctx.sessions.start_cleanup()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=True,
        ),
    )
    dp = build_dispatcher(ctx)

    try:
        me = await bot.get_me()
        log.info("VisionAI v%s starting as @%s", __version__, me.username)
        log.info(
            "engines — vision: %s | detection: %s | ocr: %s",
            ctx.vision.provider_name, ctx.detector.engine or "none", ctx.ocr.engine_name,
        )
        await bot.set_my_commands(PUBLIC_COMMANDS)
        # polling, no webhook for now
        await dp.start_polling(
            bot,
            allowed_updates=["message", "callback_query"],
        )
    finally:
        log.info("shutting down — closing services")
        await ctx.sessions.stop_cleanup()
        await ctx.vision.close()
        await ctx.db.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
