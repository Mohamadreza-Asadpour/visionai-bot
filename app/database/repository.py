from __future__ import annotations

from datetime import datetime, timezone

from aiosqlite import Row

from .db import Database


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today_start_iso() -> str:
    now = datetime.now(timezone.utc)
    return now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")


class UserRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def ensure_user(
        self, tg_id: int, username: str | None, first_name: str | None, language_code: str | None
    ) -> Row:
        now = utcnow_iso()
        await self._db.execute(
            """
            INSERT INTO users (tg_id, username, first_name, language, created_at, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(tg_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_seen = excluded.last_seen
            """,
            (tg_id, username, first_name, (language_code or "en")[:2], now, now),
        )
        return await self.get_user(tg_id)  # type: ignore[return-value]

    async def get_user(self, tg_id: int) -> Row | None:
        return await self._db.fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_id,))

    async def set_pref(self, tg_id: int, key: str, value: str | int) -> None:
        allowed = {"language", "detail", "quality", "updates"}
        if key not in allowed:
            raise ValueError(f"unsupported preference key: {key}")
        await self._db.execute(
            f"UPDATE users SET {key} = ? WHERE tg_id = ?", (value, tg_id)
        )

    async def set_blocked(self, tg_id: int, blocked: bool) -> None:
        await self._db.execute(
            "UPDATE users SET is_blocked = ? WHERE tg_id = ?",
            (1 if blocked else 0, tg_id),
        )

    async def is_blocked(self, tg_id: int) -> bool:
        row = await self._db.fetchone("SELECT is_blocked FROM users WHERE tg_id = ?", (tg_id,))
        return bool(row and row["is_blocked"])

    async def bump_total_images(self, tg_id: int) -> None:
        await self._db.execute(
            "UPDATE users SET total_images = total_images + 1 WHERE tg_id = ?", (tg_id,)
        )

    async def log_usage(self, tg_id: int, feature: str) -> None:
        await self._db.execute(
            "INSERT INTO usage (tg_id, feature, created_at) VALUES (?, ?, ?)",
            (tg_id, feature, utcnow_iso()),
        )

    async def total_users(self) -> int:
        row = await self._db.fetchone("SELECT COUNT(*) AS c FROM users")
        return int(row["c"]) if row else 0

    async def active_today(self) -> int:
        row = await self._db.fetchone(
            "SELECT COUNT(DISTINCT tg_id) AS c FROM usage WHERE created_at >= ?",
            (today_start_iso(),),
        )
        return int(row["c"]) if row else 0

    async def usage_by_feature(self) -> dict[str, int]:
        rows = await self._db.fetchall(
            "SELECT feature, COUNT(*) AS c FROM usage GROUP BY feature ORDER BY c DESC"
        )
        return {r["feature"]: int(r["c"]) for r in rows}

    async def total_usage(self) -> int:
        row = await self._db.fetchone("SELECT COUNT(*) AS c FROM usage")
        return int(row["c"]) if row else 0

    async def usage_today(self) -> int:
        row = await self._db.fetchone(
            "SELECT COUNT(*) AS c FROM usage WHERE created_at >= ?", (today_start_iso(),)
        )
        return int(row["c"]) if row else 0

    async def most_used_feature(self) -> str | None:
        row = await self._db.fetchone(
            "SELECT feature, COUNT(*) AS c FROM usage GROUP BY feature ORDER BY c DESC LIMIT 1"
        )
        return row["feature"] if row else None

    async def recent_users(self, limit: int = 10, offset: int = 0) -> list[Row]:
        return await self._db.fetchall(
            "SELECT * FROM users ORDER BY last_seen DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )

    async def recent_usage(self, limit: int = 15, offset: int = 0) -> list[Row]:
        return await self._db.fetchall(
            "SELECT u.*, us.username FROM usage u LEFT JOIN users us ON us.tg_id = u.tg_id "
            "ORDER BY u.created_at DESC, u.id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )

    async def count_users(self) -> int:
        return await self.total_users()

    async def user_usage(self, tg_id: int) -> dict[str, int]:
        rows = await self._db.fetchall(
            "SELECT feature, COUNT(*) AS c FROM usage WHERE tg_id = ? GROUP BY feature",
            (tg_id,),
        )
        return {r["feature"]: int(r["c"]) for r in rows}
