from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, Update

from ..texts import t
from ..utils.logger import get_logger

log = get_logger("throttle")

# counters live in memory, restart = reset
WINDOW_SECONDS = 60


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, per_minute: int, daily_limit: int, admin_ids: list[int]) -> None:
        self._per_minute = max(1, per_minute)
        self._daily_limit = daily_limit
        self._admins = set(admin_ids)
        self._hits: dict[int, deque[float]] = defaultdict(deque)
        self._warned: dict[int, float] = {}
        self._daily: dict[str, dict[int, int]] = {}

    def _over_rate(self, user_id: int) -> bool:
        now = time.monotonic()
        hits = self._hits[user_id]
        while hits and now - hits[0] > WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= self._per_minute:
            return True
        hits.append(now)
        return False

    def _over_daily(self, user_id: int) -> bool:
        if self._daily_limit <= 0:
            return False
        today = time.strftime("%Y-%m-%d")
        counter = self._daily.setdefault(today, {})
        if counter.get(user_id, 0) >= self._daily_limit:
            return True
        counter[user_id] = counter.get(user_id, 0) + 1
        # dont keep old days around
        if len(self._daily) > 7:
            oldest = sorted(self._daily.keys())[0]
            self._daily.pop(oldest, None)
        return False

    def _warned_recently(self, user_id: int) -> bool:
        return time.monotonic() - self._warned.get(user_id, 0) < WINDOW_SECONDS

    async def __call__(
        self,
        handler: Callable[[Update, dict[str, Any]], Awaitable[Any]],
        event: Update,
        data: dict[str, Any],
    ) -> Any:
        user_id, lang, message, callback = self._extract(event)
        # admins are never limited
        if user_id is None or user_id in self._admins:
            return await handler(event, data)

        over_minute = self._over_rate(user_id)
        over_day = self._over_daily(user_id)
        if over_minute or over_day:
            # warn once a minute, otherwise we spam the user
            if not self._warned_recently(user_id):
                self._warned[user_id] = time.monotonic()
                text = (
                    t(lang, "err_daily_limit", max=self._daily_limit)
                    if over_day
                    else t(lang, "err_rate_limit")
                )
                if message is not None:
                    try:
                        await message.answer(text)
                    except Exception:
                        pass
                elif callback is not None:
                    try:
                        await callback.answer(text, show_alert=False)
                    except Exception:
                        pass
                log.info("rate limited user %s", user_id)
            return None

        return await handler(event, data)

    @staticmethod
    def _extract(event: Update):
        message = event.message if isinstance(event.message, Message) else None
        callback = event.callback_query if isinstance(event.callback_query, CallbackQuery) else None
        from_user = (message.from_user if message else callback.from_user if callback else None)
        lang = "en"
        if from_user is not None and from_user.language_code:
            lang = from_user.language_code[:2]
        return (from_user.id if from_user else None), lang, message, callback
