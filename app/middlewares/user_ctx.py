from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, Update

from config import settings
from ..database.repository import UserRepository
from ..utils.logger import get_logger

log = get_logger("users")


class UserContextMiddleware(BaseMiddleware):
    def __init__(self, repo: UserRepository) -> None:
        self._repo = repo

    async def __call__(
        self,
        handler: Callable[[Update, dict[str, Any]], Awaitable[Any]],
        event: Update,
        data: dict[str, Any],
    ) -> Any:
        message = event.message if isinstance(event.message, Message) else None
        callback = event.callback_query if isinstance(event.callback_query, CallbackQuery) else None

        if message is not None:
            chat_type = message.chat.type
            tg_user = message.from_user
        elif callback is not None:
            chat_type = callback.message.chat.type if callback.message else "private"
            tg_user = callback.from_user
        else:
            return None

        if chat_type != "private" or tg_user is None:
            return None

        try:
            user = await self._repo.ensure_user(
                tg_user.id, tg_user.username, tg_user.first_name, tg_user.language_code
            )
        except Exception as exc:
            log.error("failed to load user %s: %s", tg_user.id, exc)
            return None

        if user["is_blocked"]:
            return None

        language = user["language"] or settings.default_language
        data["lang"] = language
        data["user_row"] = user
        data["is_admin"] = settings.is_admin(tg_user.id)
        return await handler(event, data)
