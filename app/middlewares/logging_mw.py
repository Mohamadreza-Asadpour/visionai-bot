from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, Update

from ..utils.logger import get_logger

log = get_logger("updates")


class LoggingMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[Update, dict[str, Any]], Awaitable[Any]],
        event: Update,
        data: dict[str, Any],
    ) -> Any:
        kind = next(
            (f for f in ("message", "callback_query", "edited_message",
                         "channel_post", "my_chat_member")
             if getattr(event, f, None) is not None),
            "other",
        )
        from_user = None
        if isinstance(event.message, Message):
            from_user = event.message.from_user
        elif isinstance(event.callback_query, CallbackQuery):
            from_user = event.callback_query.from_user
        log.debug("update %s from %s", kind, from_user.id if from_user else "?")
        return await handler(event, data)
