from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field

from ..utils.images import safe_delete
from ..utils.logger import get_logger

log = get_logger("session")

SESSION_TTL = 30 * 60
CLEANUP_INTERVAL = 120
# sessions are kept in memory only
MAX_SESSIONS = 500
MAX_HISTORY_TURNS = 6


@dataclass
class Session:
    user_id: int
    file_id: str | None = None
    temp_path: str | None = None
    width: int = 0
    height: int = 0
    is_screenshot: bool = False
    mode: str | None = None
    last_report: str | None = None
    history: list[dict[str, str]] = field(default_factory=list)
    created_at: float = field(default_factory=time.monotonic)
    updated_at: float = field(default_factory=time.monotonic)

    def touch(self) -> None:
        self.updated_at = time.monotonic()

    def expired(self) -> bool:
        return time.monotonic() - self.updated_at > SESSION_TTL


class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[int, Session] = {}
        self._pending: dict[int, str] = {}
        self._compare_first: dict[int, dict] = {}
        self._cleanup_task: asyncio.Task | None = None

    def get(self, user_id: int) -> Session | None:
        session = self._sessions.get(user_id)
        if session is None:
            return None
        if session.expired():
            self.clear(user_id)
            return None
        return session

    def create(
        self,
        user_id: int,
        file_id: str | None,
        temp_path: str | None,
        width: int,
        height: int,
        is_screenshot: bool,
    ) -> Session:
        old = self._sessions.pop(user_id, None)
        if old is not None:
            safe_delete(old.temp_path)
        self._pending.pop(user_id, None)
        self._compare_first.pop(user_id, None)
        session = Session(
            user_id=user_id,
            file_id=file_id,
            temp_path=temp_path,
            width=width,
            height=height,
            is_screenshot=is_screenshot,
        )
        self._sessions[user_id] = session
        self._evict_overflow()
        return session

    def clear(self, user_id: int) -> None:
        session = self._sessions.pop(user_id, None)
        if session is not None:
            safe_delete(session.temp_path)
        self._pending.pop(user_id, None)
        self._compare_first.pop(user_id, None)

    def add_history(self, user_id: int, question: str, answer: str) -> None:
        session = self.get(user_id)
        if session is None:
            return
        session.history.append({"q": question, "a": answer})
        session.history = session.history[-MAX_HISTORY_TURNS:]
        session.touch()

    def set_report(self, user_id: int, mode: str, report_html: str) -> None:
        session = self.get(user_id)
        if session is not None:
            session.mode = mode
            session.last_report = report_html
            session.touch()

    def active_count(self) -> int:
        return sum(1 for s in self._sessions.values() if not s.expired())

    def set_pending(self, user_id: int, pending: str | None) -> None:
        if pending is None:
            self._pending.pop(user_id, None)
        else:
            self._pending[user_id] = pending

    def get_pending(self, user_id: int) -> str | None:
        return self._pending.get(user_id)

    def stage_compare_first(self, user_id: int, payload: dict) -> None:
        self._compare_first[user_id] = payload

    def pop_compare_first(self, user_id: int) -> dict | None:
        return self._compare_first.pop(user_id, None)

    # kick out the least recently used when we pass the cap
    def _evict_overflow(self) -> None:
        while len(self._sessions) > MAX_SESSIONS:
            oldest_uid, _ = min(
                self._sessions.items(), key=lambda kv: kv[1].updated_at
            )
            self.clear(oldest_uid)

    async def cleanup_loop(self) -> None:
        while True:
            try:
                await asyncio.sleep(CLEANUP_INTERVAL)
                expired = [
                    uid for uid, s in self._sessions.items() if s.expired()
                ]
                for uid in expired:
                    self.clear(uid)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # pragma: no cover
                log.warning("session cleanup error: %s", exc)

    def start_cleanup(self) -> None:
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self.cleanup_loop())

    async def stop_cleanup(self) -> None:
        if self._cleanup_task is not None:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
