import aiosqlite
from pathlib import Path
from typing import Any

class Database:
    def __init__(self, path: str):
        self.path = path

    async def connect(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        return await aiosqlite.connect(self.path)

    async def init(self):
        async with await self.connect() as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tracks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    requested_by INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS chat_settings (
                    chat_id INTEGER PRIMARY KEY,
                    is_enabled INTEGER NOT NULL DEFAULT 1,
                    announce_requests INTEGER NOT NULL DEFAULT 1
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_favorites (
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(user_id, title)
                )
            """)
            await db.execute("CREATE INDEX IF NOT EXISTS idx_tracks_chat ON tracks(chat_id, id)")
            await db.commit()

    async def add_track(self, chat_id: int, user_id: int, title: str, max_queue: int) -> int:
        async with await self.connect() as db:
            cur = await db.execute("SELECT COUNT(*) FROM tracks WHERE chat_id=?", (chat_id,))
            count = (await cur.fetchone())[0]
            if count >= max_queue:
                raise ValueError("queue_full")
            cur = await db.execute(
                "INSERT INTO tracks(chat_id, requested_by, title) VALUES(?,?,?)",
                (chat_id, user_id, title[:250]),
            )
            await db.commit()
            return cur.lastrowid

    async def queue(self, chat_id: int, limit: int = 50):
        async with await self.connect() as db:
            cur = await db.execute(
                "SELECT id, requested_by, title, created_at FROM tracks WHERE chat_id=? ORDER BY id LIMIT ?",
                (chat_id, limit),
            )
            return await cur.fetchall()

    async def remove_track(self, chat_id: int, track_id: int) -> bool:
        async with await self.connect() as db:
            cur = await db.execute("DELETE FROM tracks WHERE chat_id=? AND id=?", (chat_id, track_id))
            await db.commit()
            return cur.rowcount > 0

    async def clear_queue(self, chat_id: int) -> int:
        async with await self.connect() as db:
            cur = await db.execute("DELETE FROM tracks WHERE chat_id=?", (chat_id,))
            await db.commit()
            return cur.rowcount

    async def stats(self) -> dict[str, int]:
        async with await self.connect() as db:
            a = await (await db.execute("SELECT COUNT(*) FROM tracks")).fetchone()
            b = await (await db.execute("SELECT COUNT(DISTINCT chat_id) FROM tracks")).fetchone()
            c = await (await db.execute("SELECT COUNT(*) FROM user_favorites")).fetchone()
            return {"queued_tracks": a[0], "active_groups": b[0], "favorites": c[0]}

    async def is_enabled(self, chat_id: int) -> bool:
        async with await self.connect() as db:
            cur = await db.execute("SELECT is_enabled FROM chat_settings WHERE chat_id=?", (chat_id,))
            row = await cur.fetchone()
            return bool(row[0]) if row else True

    async def set_enabled(self, chat_id: int, enabled: bool):
        async with await self.connect() as db:
            await db.execute(
                "INSERT INTO chat_settings(chat_id,is_enabled) VALUES(?,?) "
                "ON CONFLICT(chat_id) DO UPDATE SET is_enabled=excluded.is_enabled",
                (chat_id, int(enabled)),
            )
            await db.commit()

    async def add_favorite(self, user_id: int, title: str):
        async with await self.connect() as db:
            await db.execute("INSERT OR IGNORE INTO user_favorites(user_id,title) VALUES(?,?)",
                             (user_id, title[:250]))
            await db.commit()

    async def favorites(self, user_id: int):
        async with await self.connect() as db:
            cur = await db.execute("SELECT title FROM user_favorites WHERE user_id=? ORDER BY created_at DESC LIMIT 20",
                                   (user_id,))
            return [row[0] for row in await cur.fetchall()]
