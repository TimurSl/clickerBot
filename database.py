import sqlite3
import time
from typing import List, Tuple, Dict, Any
from config import DATABASE_PATH

def connect():
    return sqlite3.connect(DATABASE_PATH)

def init_db():
    conn = connect()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        clicks INTEGER DEFAULT 0,
        fast_clicks INTEGER DEFAULT 0,
        superclicks INTEGER DEFAULT 0,
        exp INTEGER DEFAULT 0,
        last_click REAL DEFAULT 0,
        last_superclick REAL DEFAULT 0,
        last_chat_id INTEGER
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS chats (
        chat_id INTEGER PRIMARY KEY
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS investments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT,
        chat_id INTEGER,
        amount INTEGER NOT NULL,
        hours INTEGER NOT NULL,
        start_time REAL NOT NULL,
        end_time REAL NOT NULL,
        completed INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()

# ----- users / chats -----

def touch_user(user_id: int, name: str, chat_id: int | None = None):
    conn = connect()
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, name) VALUES (?, ?)", (user_id, name))
    c.execute("UPDATE users SET name=? WHERE user_id=?", (name, user_id))
    if chat_id is not None:
        c.execute("UPDATE users SET last_chat_id=? WHERE user_id=?", (chat_id, user_id))
    conn.commit()
    conn.close()

def add_chat(chat_id: int):
    conn = connect()
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO chats (chat_id) VALUES (?)", (chat_id,))
    conn.commit()
    conn.close()

def get_all_chats() -> List[int]:
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT chat_id FROM chats")
    res = [row[0] for row in c.fetchall()]
    conn.close()
    return res

# ----- counters -----

def inc_click(user_id: int, delta: int = 1):
    conn = connect()
    c = conn.cursor()
    c.execute("UPDATE users SET clicks = clicks + ? WHERE user_id=?", (delta, user_id))
    conn.commit()
    conn.close()

def inc_superclick(user_id: int, delta: int = 1):
    conn = connect()
    c = conn.cursor()
    c.execute("UPDATE users SET superclicks = superclicks + ? WHERE user_id=?", (delta, user_id))
    conn.commit()
    conn.close()

def inc_fast(user_id: int, delta: int = 1):
    conn = connect()
    c = conn.cursor()
    c.execute("UPDATE users SET fast_clicks = fast_clicks + ? WHERE user_id=?", (delta, user_id))
    conn.commit()
    conn.close()

def inc_exp(user_id: int, delta: int = 1):
    conn = connect()
    c = conn.cursor()
    c.execute("UPDATE users SET exp = exp + ? WHERE user_id=?", (delta, user_id))
    conn.commit()
    conn.close()

def get_counts(user_id: int) -> Tuple[int, int, int, int]:
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT clicks, fast_clicks, superclicks, exp FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone() or (0, 0, 0, 0)
    conn.close()
    return row

def update_clicks(user_id: int, delta: int):
    conn = connect()
    c = conn.cursor()
    c.execute("UPDATE users SET clicks = MAX(0, clicks + ?) WHERE user_id=?", (delta, user_id))
    conn.commit()
    conn.close()

def get_user_clicks(user_id: int) -> int:
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT clicks FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0

def get_top(column: str, limit: int = 10) -> List[Tuple[str, int]]:
    if column not in {"clicks", "superclicks"}:
        column = "clicks"
    conn = connect()
    c = conn.cursor()
    c.execute(f"SELECT name, {column} FROM users ORDER BY {column} DESC, exp DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

# ----- cooldowns -----

def set_cooldown(user_id: int, field: str):
    conn = connect()
    c = conn.cursor()
    c.execute(f"UPDATE users SET {field}=? WHERE user_id=?", (time.time(), user_id))
    conn.commit()
    conn.close()

def get_remaining_cd(user_id: int, field: str, cooldown: int) -> int:
    conn = connect()
    c = conn.cursor()
    c.execute(f"SELECT {field} FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    last = row[0] if row and row[0] else 0
    left = int(cooldown - (time.time() - last))
    return max(0, left)

def can_use(user_id: int, field: str, cooldown: int) -> bool:
    return get_remaining_cd(user_id, field, cooldown) <= 0

def add_investment(user_id: int, name: str, chat_id: int, amount: int, hours: int):
    end_time = time.time() + hours * 3600
    conn = connect()
    c = conn.cursor()
    c.execute("""INSERT INTO investments
        (user_id, name, chat_id, amount, hours, start_time, end_time, completed)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0)
    """, (user_id, name, chat_id, amount, hours, time.time(), end_time))
    conn.commit()
    conn.close()

def get_active_investments(user_id: int) -> List[Dict[str, Any]]:
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT id, amount, end_time FROM investments WHERE user_id=? AND completed=0", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "amount": r[1], "end_time": r[2]} for r in rows]

def pop_finished_investments() -> List[Dict[str, Any]]:
    """Fetch finished & mark completed in one step; return full rows for processing."""
    now = time.time()
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT id, user_id, name, chat_id, amount, hours, start_time, end_time FROM investments WHERE completed=0 AND end_time<=?", (now,))
    rows = c.fetchall()
    ids = [r[0] for r in rows]
    if ids:
        q = f"UPDATE investments SET completed=1 WHERE id IN ({','.join(['?']*len(ids))})"
        c.execute(q, ids)
    conn.commit()
    conn.close()
    result = []
    for r in rows:
        result.append({
            "id": r[0],
            "user_id": r[1],
            "name": r[2],
            "chat_id": r[3],
            "amount": r[4],
            "hours": r[5],
            "start_time": r[6],
            "end_time": r[7]
        })
    return result
