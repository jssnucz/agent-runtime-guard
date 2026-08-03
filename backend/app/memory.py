"""Agent 记忆防护（PDF 记忆投毒维度落地）。

- 记忆写入带来源元数据 + 信任分级（high / unknown / low）
- SHA-256 完整性校验：verify() 检出被外部篡改的条目
- wipe()：按 agent / 单条擦除（处置记忆投毒的"遗忘窗口"）

表 agent_memory：id, agent_id, source, trust, content, content_hash, created
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
import threading
import time
from typing import List, Optional

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()
_TRUST = {"high", "unknown", "low"}
_SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_memory (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT, source TEXT, trust TEXT, content TEXT,
  content_hash TEXT, created TEXT
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def _hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def write(agent_id: str, source: str, trust: str, content: str) -> int:
    if trust not in _TRUST:
        trust = "unknown"
    with _lock:
        conn = _connect()
        try:
            cur = conn.execute(
                "INSERT INTO agent_memory (agent_id,source,trust,content,content_hash,created) VALUES (?,?,?,?,?,?)",
                (agent_id, source, trust, content, _hash(content), time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            conn.close()


def list_memories(agent_id: Optional[str] = None) -> List[dict]:
    with _lock:
        conn = _connect()
        try:
            if agent_id:
                rows = conn.execute(
                    "SELECT id,agent_id,source,trust,content,content_hash,created FROM agent_memory WHERE agent_id=?",
                    (agent_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id,agent_id,source,trust,content,content_hash,created FROM agent_memory"
                ).fetchall()
            return [
                {
                    "id": r[0],
                    "agent_id": r[1],
                    "source": r[2],
                    "trust": r[3],
                    "content": r[4][:300],
                    "content_hash": r[5],
                    "created": r[6],
                }
                for r in rows
            ]
        finally:
            conn.close()


def verify() -> List[dict]:
    """完整性校验：返回 hash 不匹配（被篡改）的条目。"""
    with _lock:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT id,agent_id,source,trust,content,content_hash FROM agent_memory"
            ).fetchall()
        finally:
            conn.close()
    bad = []
    for r in rows:
        if _hash(r[4]) != r[5]:
            bad.append(
                {"id": r[0], "agent_id": r[1], "source": r[2], "trust": r[3], "content": r[4][:200]}
            )
    return bad


def wipe(agent_id: Optional[str] = None, memory_id: Optional[int] = None) -> int:
    with _lock:
        conn = _connect()
        try:
            if memory_id is not None:
                cur = conn.execute("DELETE FROM agent_memory WHERE id=?", (memory_id,))
            elif agent_id:
                cur = conn.execute("DELETE FROM agent_memory WHERE agent_id=?", (agent_id,))
            else:
                cur = conn.execute("DELETE FROM agent_memory")
            conn.commit()
            return int(cur.rowcount)
        finally:
            conn.close()