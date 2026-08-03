from __future__ import annotations

import os
import sqlite3
import threading
import time
from typing import Dict, List, Optional

from . import notify  # noqa: E402（延迟导入：notify 不依赖 events）

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sev TEXT,
  who TEXT,
  action TEXT,
  msg TEXT,
  agent_id TEXT,
  trace_id TEXT,
  owasp TEXT,
  taint INTEGER DEFAULT 0,
  risk INTEGER DEFAULT 0,
  cost REAL DEFAULT 0,
  latency_ms INTEGER DEFAULT 0,
  cwd TEXT,
  session_id TEXT,
  ts TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_id ON events(id);
"""


def _migrate(conn: sqlite3.Connection) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(events)").fetchall()}
    if "cwd" not in cols:
        conn.execute("ALTER TABLE events ADD COLUMN cwd TEXT")
    if "session_id" not in cols:
        conn.execute("ALTER TABLE events ADD COLUMN session_id TEXT")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    _migrate(conn)
    return conn


def _ts() -> str:
    t = time.localtime()
    return f"{t.tm_hour:02d}:{t.tm_min:02d}:{t.tm_sec:02d}"


def add(
    *,
    sev: str,
    who: str,
    action: str,
    msg: str,
    agent_id: str,
    trace_id: str,
    owasp: Optional[str] = None,
    taint: bool = False,
    risk: int = 0,
    cost: float = 0.0,
    latency_ms: int = 0,
    cwd: Optional[str] = None,
    session_id: Optional[str] = None,
) -> None:
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                "INSERT INTO events "
                "(sev,who,action,msg,agent_id,trace_id,owasp,taint,risk,cost,latency_ms,cwd,session_id,ts) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    sev,
                    who,
                    action,
                    msg,
                    agent_id,
                    trace_id,
                    owasp,
                    1 if taint else 0,
                    risk,
                    cost,
                    latency_ms,
                    cwd,
                    session_id,
                    _ts(),
                ),
            )
            conn.commit()
        finally:
            conn.close()
    # 事件通知：crit 及以上 → webhook（后台线程，未配置自动跳过）
    if sev in ("crit", "warn") or risk >= 60:
        notify.notify_async(
            sev=sev,
            who=who,
            action=action,
            msg=msg,
            agent_id=agent_id,
            owasp=owasp,
            risk=risk,
            trace_id=trace_id,
        )


def activity() -> Dict[str, Dict[str, object]]:
    with _lock:
        conn = _connect()
        try:
            counts = conn.execute(
                "SELECT agent_id, COUNT(*) FROM events GROUP BY agent_id"
            ).fetchall()
            last_seen = {}
            for row in conn.execute(
                "SELECT agent_id, ts FROM events ORDER BY id DESC"
            ).fetchall():
                if row[0] not in last_seen:
                    last_seen[row[0]] = row[1]
        finally:
            conn.close()
    return {
        aid: {"events": c, "last_seen": last_seen.get(aid)}
        for aid, c in counts
    }


def list_events(limit: int = 50) -> List[dict]:
    with _lock:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT id,sev,who,action,msg,agent_id,trace_id,owasp,taint,risk,cost,latency_ms,cwd,session_id,ts "
                "FROM events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                {
                    "id": r[0],
                    "sev": r[1],
                    "who": r[2],
                    "action": r[3],
                    "msg": r[4],
                    "agent_id": r[5],
                    "trace_id": r[6],
                    "owasp": r[7],
                    "taint": bool(r[8]),
                    "risk": r[9],
                    "cost": r[10],
                    "latency_ms": r[11],
                    "cwd": r[12],
                    "session_id": r[13],
                    "ts": r[14],
                }
                for r in rows
            ]
        finally:
            conn.close()
