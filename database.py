import sqlite3
import time
from typing import Any

from config import DATABASE_PATH


SCORE_COLUMNS = {
    "clicks",
    "superclicks",
    "sosatel_clicks",
}
COOLDOWN_COLUMNS = {
    "last_click",
    "last_superclick",
    "last_sosatel",
}


def connect() -> sqlite3.Connection:
    """Open a configured SQLite connection with safe concurrent writes."""
    conn = sqlite3.connect(DATABASE_PATH, timeout=30)
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def _add_missing_user_columns(conn: sqlite3.Connection) -> None:
    """Apply small, idempotent migrations for databases from older releases."""
    columns = _table_columns(conn, "users")
    migrations = {
        "sosatel_clicks": (
            "ALTER TABLE users ADD COLUMN sosatel_clicks INTEGER DEFAULT 0"
        ),
        "last_sosatel": "ALTER TABLE users ADD COLUMN last_sosatel REAL DEFAULT 0",
    }
    for column, statement in migrations.items():
        if column not in columns:
            conn.execute(statement)


def init_db() -> None:
    conn = connect()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL DEFAULT '',
                clicks INTEGER NOT NULL DEFAULT 0,
                fast_clicks INTEGER NOT NULL DEFAULT 0,
                superclicks INTEGER NOT NULL DEFAULT 0,
                sosatel_clicks INTEGER NOT NULL DEFAULT 0,
                exp INTEGER NOT NULL DEFAULT 0,
                last_click REAL NOT NULL DEFAULT 0,
                last_superclick REAL NOT NULL DEFAULT 0,
                last_sosatel REAL NOT NULL DEFAULT 0,
                last_chat_id INTEGER
            )
            """
        )
        _add_missing_user_columns(conn)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chats (
                chat_id INTEGER PRIMARY KEY
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS investments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT,
                chat_id INTEGER,
                amount INTEGER NOT NULL CHECK(amount > 0),
                hours INTEGER NOT NULL CHECK(hours > 0),
                start_time REAL NOT NULL,
                end_time REAL NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


# ----- users / chats -----

def touch_user(user_id: int, name: str, chat_id: int | None = None) -> None:
    conn = connect()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id, name) VALUES (?, ?)",
            (user_id, name),
        )
        if chat_id is None:
            conn.execute("UPDATE users SET name=? WHERE user_id=?", (name, user_id))
        else:
            conn.execute(
                "UPDATE users SET name=?, last_chat_id=? WHERE user_id=?",
                (name, chat_id, user_id),
            )
        conn.commit()
    finally:
        conn.close()


def add_chat(chat_id: int) -> None:
    conn = connect()
    try:
        conn.execute("INSERT OR IGNORE INTO chats (chat_id) VALUES (?)", (chat_id,))
        conn.commit()
    finally:
        conn.close()


def get_all_chats() -> list[int]:
    conn = connect()
    try:
        return [row[0] for row in conn.execute("SELECT chat_id FROM chats")]
    finally:
        conn.close()


# ----- scores -----

def inc_score(user_id: int, column: str, delta: int = 1) -> None:
    if column not in SCORE_COLUMNS:
        raise ValueError(f"Unknown score column: {column}")
    conn = connect()
    try:
        conn.execute(
            f"UPDATE users SET {column}=MAX(0, {column} + ?) WHERE user_id=?",
            (delta, user_id),
        )
        conn.commit()
    finally:
        conn.close()


def inc_click(user_id: int, delta: int = 1) -> None:
    inc_score(user_id, "clicks", delta)


def inc_superclick(user_id: int, delta: int = 1) -> None:
    inc_score(user_id, "superclicks", delta)


def inc_sosatel(user_id: int, delta: int = 1) -> None:
    inc_score(user_id, "sosatel_clicks", delta)


def inc_fast(user_id: int, delta: int = 1) -> None:
    """Retain the old counter API for compatibility with older integrations."""
    # fast_clicks predates the named leaderboards but remains part of profiles.
    conn = connect()
    try:
        conn.execute(
            "UPDATE users SET fast_clicks=MAX(0, fast_clicks + ?) WHERE user_id=?",
            (delta, user_id),
        )
        conn.commit()
    finally:
        conn.close()


def inc_exp(user_id: int, delta: int = 1) -> None:
    conn = connect()
    try:
        conn.execute(
            "UPDATE users SET exp=MAX(0, exp + ?) WHERE user_id=?",
            (delta, user_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_counts(user_id: int) -> tuple[int, int, int, int, int]:
    conn = connect()
    try:
        row = conn.execute(
            "SELECT clicks, fast_clicks, superclicks, sosatel_clicks, exp "
            "FROM users WHERE user_id=?",
            (user_id,),
        ).fetchone()
        return row or (0, 0, 0, 0, 0)
    finally:
        conn.close()


def get_user_clicks(user_id: int) -> int:
    conn = connect()
    try:
        row = conn.execute(
            "SELECT clicks FROM users WHERE user_id=?", (user_id,)
        ).fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def update_clicks(user_id: int, delta: int) -> None:
    inc_score(user_id, "clicks", delta)


def get_top(column: str, limit: int = 10) -> list[tuple[str | None, int]]:
    if column not in SCORE_COLUMNS:
        raise ValueError(f"Unknown score column: {column}")
    if limit <= 0:
        return []
    conn = connect()
    try:
        return conn.execute(
            f"SELECT name, {column} FROM users "
            f"ORDER BY {column} DESC, exp DESC, user_id ASC LIMIT ?",
            (limit,),
        ).fetchall()
    finally:
        conn.close()


# ----- cooldowns -----

def set_cooldown(user_id: int, field: str) -> None:
    if field not in COOLDOWN_COLUMNS:
        raise ValueError(f"Unknown cooldown column: {field}")
    conn = connect()
    try:
        conn.execute(
            f"UPDATE users SET {field}=? WHERE user_id=?",
            (time.time(), user_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_remaining_cd(user_id: int, field: str, cooldown: int) -> int:
    if field not in COOLDOWN_COLUMNS:
        raise ValueError(f"Unknown cooldown column: {field}")
    conn = connect()
    try:
        row = conn.execute(
            f"SELECT {field} FROM users WHERE user_id=?", (user_id,)
        ).fetchone()
    finally:
        conn.close()
    last = row[0] if row and row[0] else 0
    return max(0, int(cooldown - (time.time() - last)))


def can_use(user_id: int, field: str, cooldown: int) -> bool:
    return get_remaining_cd(user_id, field, cooldown) <= 0


def try_use_cooldown(user_id: int, field: str, cooldown: int) -> bool:
    """Atomically reserve a cooldown slot to prevent duplicate scoring."""
    if field not in COOLDOWN_COLUMNS:
        raise ValueError(f"Unknown cooldown column: {field}")
    now = time.time()
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        updated = conn.execute(
            f"UPDATE users SET {field}=? WHERE user_id=? "
            f"AND (? - COALESCE({field}, 0)) >= ?",
            (now, user_id, now, cooldown),
        ).rowcount
        conn.commit()
        return updated == 1
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ----- investments -----

def create_investment(
    user_id: int,
    name: str,
    chat_id: int,
    amount: int,
    hours: int,
) -> bool:
    """Debit clicks and create an investment in one transaction."""
    if amount <= 0 or hours <= 0:
        return False
    now = time.time()
    end_time = now + hours * 3600
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        updated = conn.execute(
            "UPDATE users SET clicks=clicks-? WHERE user_id=? AND clicks>=?",
            (amount, user_id, amount),
        ).rowcount
        if updated != 1:
            conn.rollback()
            return False
        conn.execute(
            """
            INSERT INTO investments
                (user_id, name, chat_id, amount, hours, start_time, end_time, completed)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (user_id, name, chat_id, amount, hours, now, end_time),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_investment(
    user_id: int,
    name: str,
    chat_id: int,
    amount: int,
    hours: int,
) -> None:
    """Backward-compatible insertion helper for older integrations."""
    now = time.time()
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO investments
                (user_id, name, chat_id, amount, hours, start_time, end_time, completed)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (user_id, name, chat_id, amount, hours, now, now + hours * 3600),
        )
        conn.commit()
    finally:
        conn.close()


def get_active_investments(user_id: int) -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, amount, end_time FROM investments "
            "WHERE user_id=? AND completed=0 ORDER BY end_time ASC",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    return [{"id": row[0], "amount": row[1], "end_time": row[2]} for row in rows]


def get_finished_investments() -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, user_id, name, chat_id, amount, hours, start_time, end_time "
            "FROM investments WHERE completed=0 AND end_time<=? ORDER BY end_time ASC",
            (time.time(),),
        ).fetchall()
    finally:
        conn.close()
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "name": row[2],
            "chat_id": row[3],
            "amount": row[4],
            "hours": row[5],
            "start_time": row[6],
            "end_time": row[7],
        }
        for row in rows
    ]


def complete_investment(investment_id: int, user_id: int, payout: int = 0) -> bool:
    """Settle an investment once and optionally credit its payout atomically."""
    payout = max(0, payout)
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        completed = conn.execute(
            "UPDATE investments SET completed=1 "
            "WHERE id=? AND user_id=? AND completed=0",
            (investment_id, user_id),
        ).rowcount
        if completed != 1:
            conn.rollback()
            return False
        if payout:
            conn.execute(
                "UPDATE users SET clicks=clicks+? WHERE user_id=?",
                (payout, user_id),
            )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def pop_finished_investments() -> list[dict[str, Any]]:
    """Compatibility alias; settlement is now performed per investment."""
    return get_finished_investments()
