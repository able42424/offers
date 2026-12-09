import os
import aiosqlite
import time
DB_PATH = os.getenv("DB_PATH", "bot.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id     INTEGER PRIMARY KEY,
                username    TEXT,
                first_name  TEXT,
                balance     INTEGER DEFAULT 0,
                vip         INTEGER DEFAULT 0,
                premium     INTEGER DEFAULT 0,
                lucky       INTEGER DEFAULT 0,
                shield      INTEGER DEFAULT 0,
                warns       INTEGER DEFAULT 0,
                banned      INTEGER DEFAULT 0,
                reg_date    INTEGER,
                last_daily  INTEGER DEFAULT 0,
                last_work   INTEGER DEFAULT 0,
                wins        INTEGER DEFAULT 0,
                losses      INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                text        TEXT,
                created     INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                amount      INTEGER,
                reason      TEXT,
                ts          INTEGER
            )
        """)
        await db.commit()


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
        if not row:
            return None
        cols = ["user_id", "username", "first_name", "balance", "vip", "premium",
                "lucky", "shield", "warns", "banned", "reg_date", "last_daily",
                "last_work", "wins", "losses"]
        return dict(zip(cols, row))


async def create_user(user_id: int, username: str, first_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name, reg_date) "
            "VALUES (?, ?, ?, ?)",
            (user_id, username or "", first_name or "", int(time.time()))
        )
        await db.commit()


async def update_user(user_id: int, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [user_id]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE users SET {fields} WHERE user_id = ?", values)
        await db.commit()


async def change_balance(user_id: int, amount: int, reason: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.execute(
            "INSERT INTO transactions (user_id, amount, reason, ts) VALUES (?, ?, ?, ?)",
            (user_id, amount, reason, int(time.time()))
        )
        await db.commit()


async def add_note(user_id: int, text: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO notes (user_id, text, created) VALUES (?, ?, ?)",
            (user_id, text, int(time.time()))
        )
        await db.commit()


async def get_notes(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, text, created FROM notes WHERE user_id = ? ORDER BY id DESC",
            (user_id,)
        ) as cur:
            return await cur.fetchall()


async def delete_note(note_id: int, user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id)
        )
        await db.commit()
        return cur.rowcount > 0


async def top_users(limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, first_name, username, balance FROM users "
            "ORDER BY balance DESC LIMIT ?", (limit,)
        ) as cur:
            return await cur.fetchall()


async def all_users_count() -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cur:
            (n,) = await cur.fetchone()
            return n


async def all_users_ids():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT user_id FROM users WHERE banned = 0") as cur:
            rows = await cur.fetchall()
            return [r[0] for r in rows]
