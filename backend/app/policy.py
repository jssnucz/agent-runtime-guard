from __future__ import annotations

import json
import os
import sqlite3
import threading
import time

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS policy ("
    " id INTEGER PRIMARY KEY CHECK (id = 1), payload TEXT, updated_at TEXT)"
)

DEFAULT_SENSITIVE_PATHS = [
    "C:\\Windows",
    "/etc",
    "/var/secrets",
    ".env",
    "finance",
    "薪资",
    "passwd",
    "shadow",
]
DEFAULT_THRESHOLD = 60
# 智能降级：命中这些路径的工具调用放行，但返回内容自动脱敏（PII/密钥打码）
DEFAULT_SANITIZE_PATHS = [
    "config.json",
    "credentials",
    "customer",
    "report",
]


def _default_allow_tools():
    return sorted(
        t.strip()
        for t in os.getenv("GUARD_ALLOW_TOOLS", "read_file,send_message").split(",")
        if t.strip()
    )


def _defaults() -> dict:
    return {
        "allow_tools": _default_allow_tools(),
        "sensitive_paths": list(DEFAULT_SENSITIVE_PATHS),
        "sanitize_paths": list(DEFAULT_SANITIZE_PATHS),
        "risk_threshold": DEFAULT_THRESHOLD,
    }


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def get_policy() -> dict:
    try:
        with _lock:
            conn = _connect()
            try:
                row = conn.execute("SELECT payload FROM policy WHERE id=1").fetchone()
            finally:
                conn.close()
        if row is None:
            return _defaults()
        data = json.loads(row[0])
        base = _defaults()
        base.update(data)
        return base
    except (sqlite3.Error, ValueError):
        return _defaults()


def set_policy(allow_tools, sensitive_paths, risk_threshold, sanitize_paths=None) -> None:
    payload = json.dumps(
        {
            "allow_tools": list(allow_tools),
            "sensitive_paths": list(sensitive_paths),
            "sanitize_paths": list(sanitize_paths or DEFAULT_SANITIZE_PATHS),
            "risk_threshold": int(risk_threshold),
        },
        ensure_ascii=False,
    )
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                "INSERT INTO policy (id,payload,updated_at) VALUES (1,?,?) "
                "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, "
                "updated_at=excluded.updated_at",
                (payload, time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
        finally:
            conn.close()
