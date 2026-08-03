from __future__ import annotations

import os
import sqlite3
import threading
import time

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS agent_state ("
    " agent_id TEXT PRIMARY KEY, paused INTEGER DEFAULT 0, updated_at TEXT)"
)


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def get_paused(agent_id: str) -> bool:
    try:
        with _lock:
            conn = _connect()
            try:
                row = conn.execute(
                    "SELECT paused FROM agent_state WHERE agent_id=?", (agent_id,)
                ).fetchone()
                return bool(row and row[0])
            finally:
                conn.close()
    except sqlite3.Error:
        return False  # fail-open：状态读失败视为未暂停


def set_paused(agent_id: str, paused: bool) -> None:
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                "INSERT INTO agent_state (agent_id,paused,updated_at) VALUES (?,?,?) "
                "ON CONFLICT(agent_id) DO UPDATE SET paused=excluded.paused, "
                "updated_at=excluded.updated_at",
                (agent_id, 1 if paused else 0, time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
        finally:
            conn.close()
