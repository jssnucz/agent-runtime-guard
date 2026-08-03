from __future__ import annotations

import os
import sqlite3
import threading
import time
from typing import List, Optional

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()
_SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT, op TEXT, target TEXT, rule TEXT,
  status TEXT DEFAULT 'pending', created TEXT
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def create(agent_id: str, op: str, target: str, rule: str) -> int:
    with _lock:
        conn = _connect()
        try:
            cur = conn.execute(
                "INSERT INTO approvals (agent_id,op,target,rule,status,created) VALUES (?,?,?,?,?,?)",
                (agent_id, op, target, rule, "pending", time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()


def list_approvals(status: Optional[str] = None) -> List[dict]:
    with _lock:
        conn = _connect()
        try:
            sql = "SELECT id,agent_id,op,target,rule,status,created FROM approvals"
            args: tuple = ()
            if status:
                sql += " WHERE status=?"
                args = (status,)
            sql += " ORDER BY id DESC"
            rows = conn.execute(sql, args).fetchall()
            return [
                {
                    "id": r[0], "agent_id": r[1], "op": r[2], "target": r[3],
                    "rule": r[4], "status": r[5], "created": r[6],
                }
                for r in rows
            ]
        finally:
            conn.close()


def decide(approval_id: int, status: str) -> bool:
    if status not in ("allow", "deny"):
        return False
    with _lock:
        conn = _connect()
        try:
            cur = conn.execute(
                "UPDATE approvals SET status=? WHERE id=? AND status='pending'",
                (status, approval_id),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()
