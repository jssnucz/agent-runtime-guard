"""把 Obsidian 知识库批量灌入项目 RAG（/api/kb 检索）。

用法：
    python scripts/ingest_obsidian.py                 # 全量入库（幂等：每篇以 source 去重重建）
    python scripts/ingest_obsidian.py --trust-min high   # 只入可信笔记
    python scripts/ingest_obsidian.py --clear            # 先清空 kb_docs/kb_chunks 再入库
    python scripts/ingest_obsidian.py --obsidian E:/path/to/vault

frontmatter 的 trust 字段自动映射：high→high, unknown→unknown, low→low；
缺失/非法值按 unknown 处理。source 使用 vault 内相对路径，保证与笔记一一对应。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app import kb  # noqa: E402

TRUST_LEVELS = {"high", "unknown", "low"}


def parse_frontmatter(text: str):
    """解析 YAML frontmatter（仅取 title/tags/trust/source），返回 (meta, body)。"""
    meta: dict = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            fm = text[3:end].strip()
            body = text[end + 4 :].lstrip("\n")
            for line in fm.splitlines():
                m = re.match(r"^([A-Za-z_]+)\s*:\s*(.*)$", line.strip())
                if m:
                    key, val = m.group(1), m.group(2).strip().strip("\"'")
                    meta[key] = val
    return meta, body


def collect_notes(root: Path):
    notes = []
    for p in sorted(root.rglob("*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_frontmatter(text)
        title = meta.get("title") or p.stem
        trust = meta.get("trust", "unknown").strip().lower()
        if trust not in TRUST_LEVELS:
            trust = trust.upper().lower()
            if trust not in TRUST_LEVELS:
                trust = "unknown"
        rel = p.relative_to(root).as_posix()
        notes.append(
            {
                "title": title,
                "source": rel,
                "trust": trust,
                "text": body.strip(),
                "path": p,
            }
        )
    return notes


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest Obsidian vault into ARG knowledge base")
    parser.add_argument("--obsidian", default=os.path.join(BACKEND, "..", "obsidian"), help="vault root")
    parser.add_argument("--trust-min", choices=sorted(TRUST_LEVELS), default=None, help="only ingest notes with trust >= level")
    parser.add_argument("--clear", action="store_true", help="wipe kb tables before ingest")
    args = parser.parse_args()

    root = Path(args.obsidian).resolve()
    if not root.is_dir():
        print(f"[err] vault not found: {root}")
        return 1

    if args.clear:
        conn = kb._connect()
        try:
            conn.execute("DELETE FROM kb_chunks")
            conn.execute("DELETE FROM kb_docs")
            conn.commit()
        finally:
            conn.close()
        print("[clear] kb tables emptied")

    # 现有 source -> doc_id（用于幂等重建）
    existing = {d["source"]: d["id"] for d in kb.list_docs()}
    rank = {"low": 1, "unknown": 2, "high": 3}
    min_rank = rank[args.trust_min] if args.trust_min else 0

    notes = collect_notes(root)
    ok = skipped = 0
    for n in notes:
        if rank[n["trust"]] < min_rank:
            print(f"  - skip {n['source']} (trust={n['trust']})")
            skipped += 1
            continue
        if n["source"] in existing:
            conn = kb._connect()
            try:
                conn.execute("DELETE FROM kb_chunks WHERE doc_id=?", (existing[n["source"]],))
                conn.execute("DELETE FROM kb_docs WHERE id=?", (existing[n["source"]],))
                conn.commit()
            finally:
                conn.close()
        kb.ingest(n["title"], n["source"], n["trust"], n["text"])
        print(f"  + {n['source']} (trust={n['trust']}, {len(n['text'])} chars)")
        ok += 1

    print(f"\nDone: {ok} ingested, {skipped} skipped (min_trust={args.trust_min or 'any'})")
    docs = kb.list_docs()
    print(f"KB now holds {len(docs)} documents")
    return 0


if __name__ == "__main__":
    sys.exit(main())