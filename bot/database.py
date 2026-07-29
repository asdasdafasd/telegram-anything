"""Асинхронный слой доступа к SQLite: пользователи, заметки, напоминания, задачи, история."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Optional

import aiosqlite


class DB:
    def __init__(self, path: Path):
        self.path = path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA foreign_keys=ON;")
        await self._init_schema()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        assert self._conn is not None, "DB not connected"
        return self._conn

    async def _init_schema(self) -> None:
        await self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id      INTEGER PRIMARY KEY,
                username     TEXT,
                full_name    TEXT,
                lang         TEXT DEFAULT 'ru',
                tz           TEXT DEFAULT 'Europe/Moscow',
                city         TEXT,
                created_at   INTEGER NOT NULL,
                last_seen    INTEGER NOT NULL,
                actions_cnt  INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS notes (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                title        TEXT,
                body         TEXT NOT NULL,
                created_at   INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_notes_user ON notes(user_id);

            CREATE TABLE IF NOT EXISTS tasks (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                text         TEXT NOT NULL,
                done         INTEGER DEFAULT 0,
                created_at   INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);

            CREATE TABLE IF NOT EXISTS reminders (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                text         TEXT NOT NULL,
                fire_at      INTEGER NOT NULL,
                fired        INTEGER DEFAULT 0,
                created_at   INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_rem_fire ON reminders(fire_at, fired);

            CREATE TABLE IF NOT EXISTS ai_history (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                role         TEXT NOT NULL,
                content      TEXT NOT NULL,
                created_at   INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_ai_user ON ai_history(user_id, created_at);

            CREATE TABLE IF NOT EXISTS favorites (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                kind         TEXT NOT NULL,
                payload      TEXT NOT NULL,
                created_at   INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_fav_user ON favorites(user_id, kind);
            """
        )
        await self.conn.commit()

    # ============ USERS ============
    async def upsert_user(self, user_id: int, username: str | None, full_name: str) -> None:
        now = int(time.time())
        await self.conn.execute(
            """
            INSERT INTO users (user_id, username, full_name, created_at, last_seen)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username=excluded.username,
                full_name=excluded.full_name,
                last_seen=excluded.last_seen,
                actions_cnt=actions_cnt+1
            """,
            (user_id, username, full_name, now, now),
        )
        await self.conn.commit()

    async def get_user(self, user_id: int) -> aiosqlite.Row | None:
        async with self.conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)) as cur:
            return await cur.fetchone()

    async def set_user_field(self, user_id: int, field: str, value: Any) -> None:
        assert field in {"lang", "tz", "city"}, "unsafe field"
        await self.conn.execute(f"UPDATE users SET {field}=? WHERE user_id=?", (value, user_id))
        await self.conn.commit()

    async def count_users(self) -> int:
        async with self.conn.execute("SELECT COUNT(*) FROM users") as cur:
            row = await cur.fetchone()
            return row[0] if row else 0

    # ============ NOTES ============
    async def add_note(self, user_id: int, title: str, body: str) -> int:
        cur = await self.conn.execute(
            "INSERT INTO notes(user_id,title,body,created_at) VALUES(?,?,?,?)",
            (user_id, title, body, int(time.time())),
        )
        await self.conn.commit()
        return cur.lastrowid or 0

    async def list_notes(self, user_id: int, limit: int = 50) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM notes WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)
        ) as cur:
            return list(await cur.fetchall())

    async def get_note(self, user_id: int, note_id: int) -> aiosqlite.Row | None:
        async with self.conn.execute(
            "SELECT * FROM notes WHERE id=? AND user_id=?", (note_id, user_id)
        ) as cur:
            return await cur.fetchone()

    async def delete_note(self, user_id: int, note_id: int) -> None:
        await self.conn.execute("DELETE FROM notes WHERE id=? AND user_id=?", (note_id, user_id))
        await self.conn.commit()

    # ============ TASKS ============
    async def add_task(self, user_id: int, text: str) -> int:
        cur = await self.conn.execute(
            "INSERT INTO tasks(user_id,text,created_at) VALUES(?,?,?)",
            (user_id, text, int(time.time())),
        )
        await self.conn.commit()
        return cur.lastrowid or 0

    async def list_tasks(self, user_id: int) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM tasks WHERE user_id=? ORDER BY done ASC, id DESC", (user_id,)
        ) as cur:
            return list(await cur.fetchall())

    async def toggle_task(self, user_id: int, task_id: int) -> None:
        await self.conn.execute(
            "UPDATE tasks SET done=1-done WHERE id=? AND user_id=?", (task_id, user_id)
        )
        await self.conn.commit()

    async def delete_task(self, user_id: int, task_id: int) -> None:
        await self.conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, user_id))
        await self.conn.commit()

    async def clear_done_tasks(self, user_id: int) -> int:
        cur = await self.conn.execute("DELETE FROM tasks WHERE user_id=? AND done=1", (user_id,))
        await self.conn.commit()
        return cur.rowcount or 0

    # ============ REMINDERS ============
    async def add_reminder(self, user_id: int, text: str, fire_at: int) -> int:
        cur = await self.conn.execute(
            "INSERT INTO reminders(user_id,text,fire_at,created_at) VALUES(?,?,?,?)",
            (user_id, text, fire_at, int(time.time())),
        )
        await self.conn.commit()
        return cur.lastrowid or 0

    async def list_reminders(self, user_id: int) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM reminders WHERE user_id=? AND fired=0 ORDER BY fire_at ASC",
            (user_id,),
        ) as cur:
            return list(await cur.fetchall())

    async def delete_reminder(self, user_id: int, rid: int) -> None:
        await self.conn.execute("DELETE FROM reminders WHERE id=? AND user_id=?", (rid, user_id))
        await self.conn.commit()

    async def due_reminders(self, now_ts: int) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM reminders WHERE fired=0 AND fire_at<=?", (now_ts,)
        ) as cur:
            return list(await cur.fetchall())

    async def mark_reminder_fired(self, rid: int) -> None:
        await self.conn.execute("UPDATE reminders SET fired=1 WHERE id=?", (rid,))
        await self.conn.commit()

    # ============ AI HISTORY ============
    async def add_ai_msg(self, user_id: int, role: str, content: str) -> None:
        await self.conn.execute(
            "INSERT INTO ai_history(user_id,role,content,created_at) VALUES(?,?,?,?)",
            (user_id, role, content, int(time.time())),
        )
        await self.conn.commit()

    async def get_ai_history(self, user_id: int, limit: int = 10) -> list[dict]:
        async with self.conn.execute(
            "SELECT role, content FROM ai_history WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ) as cur:
            rows = await cur.fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    async def clear_ai_history(self, user_id: int) -> None:
        await self.conn.execute("DELETE FROM ai_history WHERE user_id=?", (user_id,))
        await self.conn.commit()

    # ============ FAVORITES ============
    async def add_favorite(self, user_id: int, kind: str, payload: dict) -> int:
        cur = await self.conn.execute(
            "INSERT INTO favorites(user_id,kind,payload,created_at) VALUES(?,?,?,?)",
            (user_id, kind, json.dumps(payload, ensure_ascii=False), int(time.time())),
        )
        await self.conn.commit()
        return cur.lastrowid or 0

    async def list_favorites(self, user_id: int, kind: str | None = None) -> list[dict]:
        if kind:
            sql, params = (
                "SELECT * FROM favorites WHERE user_id=? AND kind=? ORDER BY id DESC",
                (user_id, kind),
            )
        else:
            sql, params = (
                "SELECT * FROM favorites WHERE user_id=? ORDER BY id DESC",
                (user_id,),
            )
        async with self.conn.execute(sql, params) as cur:
            rows = await cur.fetchall()
        return [
            {"id": r["id"], "kind": r["kind"], "payload": json.loads(r["payload"])} for r in rows
        ]

    async def delete_favorite(self, user_id: int, fid: int) -> None:
        await self.conn.execute("DELETE FROM favorites WHERE id=? AND user_id=?", (fid, user_id))
        await self.conn.commit()


db = DB(Path("data/bot.db"))  # путь корректируется в main.py
