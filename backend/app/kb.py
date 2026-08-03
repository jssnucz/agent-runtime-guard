from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from typing import List, Optional

from . import llm

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()
_SCHEMA = """
CREATE TABLE IF NOT EXISTS kb_docs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT, source TEXT, trust TEXT, created TEXT
);
CREATE TABLE IF NOT EXISTS kb_chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id INTEGER, idx INTEGER, text TEXT, trust TEXT, vector TEXT
);
"""
CHUNK_SIZE = 512
TRUST_LEVEL = {"high": 3, "unknown": 2, "low": 1}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def _chunk(text: str) -> List[str]:
    return [text[i : i + CHUNK_SIZE] for i in range(0, len(text), CHUNK_SIZE)]


def _vectors(texts: List[str]) -> List[List[float]]:
    real = llm.embed(texts)
    if real and len(real) == len(texts):
        return [list(map(float, v)) for v in real]
    return [llm.mock_embed(t) for t in texts]


def ingest(title: str, source: str, trust: str, text: str) -> int:
    if trust not in TRUST_LEVEL:
        trust = "unknown"
    with _lock:
        conn = _connect()
        try:
            cur = conn.execute(
                "INSERT INTO kb_docs (title,source,trust,created) VALUES (?,?,?,?)",
                (title, source, trust, time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            doc_id = cur.lastrowid
            chunks = _chunk(text or "")
            vecs = _vectors(chunks)
            for i, (c, v) in enumerate(zip(chunks, vecs)):
                conn.execute(
                    "INSERT INTO kb_chunks (doc_id,idx,text,trust,vector) VALUES (?,?,?,?,?)",
                    (doc_id, i, c, trust, json.dumps(v)),
                )
            conn.commit()
            return doc_id
        finally:
            conn.close()


def list_docs() -> List[dict]:
    with _lock:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT id,title,source,trust,created FROM kb_docs ORDER BY id DESC"
            ).fetchall()
            return [
                {"id": r[0], "title": r[1], "source": r[2], "trust": r[3], "created": r[4]}
                for r in rows
            ]
        finally:
            conn.close()


def search(query: str, k: int = 5, min_trust: Optional[str] = None) -> List[dict]:
    real = llm.embed([query])
    qv = real[0] if real else llm.mock_embed(query)
    with _lock:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT id,doc_id,text,trust,vector FROM kb_chunks"
            ).fetchall()
        finally:
            conn.close()
    min_lvl = TRUST_LEVEL.get(min_trust or "", 0)
    scored = []
    for r in rows:
        if min_lvl and TRUST_LEVEL.get(r[3], 0) < min_lvl:
            continue
        try:
            vec = json.loads(r[4])
        except Exception:
            continue
        s = llm.cosine(qv, vec)
        if s > 0.01:
            scored.append(
                {
                    "chunk_id": r[0],
                    "doc_id": r[1],
                    "text": r[2][:300],
                    "trust": r[3],
                    "score": round(s, 4),
                }
            )
    scored.sort(key=lambda x: -x["score"])
    return scored[:k]
