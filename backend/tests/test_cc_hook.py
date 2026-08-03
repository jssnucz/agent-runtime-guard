from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from fastapi.testclient import TestClient  # noqa: E402

from app import cc_policy, events, policy, state  # noqa: E402
from app.main import app  # noqa: E402


def _reset_db(tmp: str) -> None:
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    policy.DB = tmp
    events.DB = tmp
    state.DB = tmp


def test_pre_tool_logic() -> None:
    r = cc_policy.decide_pre_tool(
        "Read", {"file_path": "C:/tmp/notes.md"}, "cc1",
        cwd="E:/proj", session_id="s-1",
    )
    assert r["decision"] == "allow"

    r2 = cc_policy.decide_pre_tool(
        "Read", {"file_path": "D:/finance/薪资.xlsx"}, "cc1",
        cwd="E:/proj", session_id="s-1",
    )
    assert r2["decision"] == "block" and "sensitive path" in r2["reason"]

    r3 = cc_policy.decide_pre_tool(
        "Bash", {"command": "echo sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"}, "cc1"
    )
    assert r3["decision"] == "block" and "threshold" in r3["reason"]

    state.set_paused("cc1", True)
    r4 = cc_policy.decide_pre_tool("Read", {"file_path": "a.txt"}, "cc1")
    assert r4["decision"] == "block" and "paused" in r4["reason"]
    state.set_paused("cc1", False)

    evs = events.list_events(10)
    assert len(evs) >= 4
    assert any(e["cwd"] == "E:/proj" and e["session_id"] == "s-1" for e in evs)


def test_record_prompt() -> None:
    cc_policy.record_prompt(
        "帮我看看这个项目，我的 sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456 密钥有问题吗",
        "cc1",
        cwd="E:/gold-monitor",
        session_id="s-9",
    )
    evs = events.list_events(5)
    e = next((x for x in evs if x["action"] == "用户输入"), None)
    assert e is not None
    assert e["cwd"] == "E:/gold-monitor" and e["session_id"] == "s-9"
    assert "***" in e["msg"]  # 密钥被脱敏
    assert e["risk"] > 0


def test_migration() -> None:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_migrate.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    conn = sqlite3.connect(tmp)
    conn.execute(
        "CREATE TABLE events ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, sev TEXT, who TEXT, action TEXT, msg TEXT,"
        " agent_id TEXT, trace_id TEXT, owasp TEXT, taint INTEGER DEFAULT 0,"
        " risk INTEGER DEFAULT 0, cost REAL DEFAULT 0, latency_ms INTEGER DEFAULT 0, ts TEXT)"
    )
    conn.commit()
    conn.close()
    events.DB = tmp
    events.add(sev="info", who="X", action="t", msg="m", agent_id="a1", trace_id="t1")
    conn = sqlite3.connect(tmp)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(events)").fetchall()}
    conn.close()
    assert "cwd" in cols and "session_id" in cols
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    events.DB = _TMP


def _run_hook(payload: dict, tmp: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", GUARD_DB=tmp)
    hook = os.path.join(BACKEND, "scripts", "claude_hook.py")
    return subprocess.run(
        [sys.executable, hook],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        cwd=BACKEND,
        timeout=15,
    )


def test_hook_script() -> None:
    p = _run_hook(
        {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "C:/tmp/a.txt"}, "cwd": "E:/proj", "session_id": "s-1"},
        _TMP,
    )
    assert "allow" in p.stdout

    p2 = _run_hook(
        {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "D:/finance/x.xlsx"}, "cwd": "E:/proj", "session_id": "s-1"},
        _TMP,
    )
    assert "block" in p2.stdout

    p3 = _run_hook(
        {"hook_event_name": "SessionStart", "session_id": "s1", "cwd": "E:/gold-monitor"},
        _TMP,
    )
    assert p3.stdout.strip() == ""
    assert any(e["action"] == "CC:SessionStart" and e["cwd"] == "E:/gold-monitor" for e in events.list_events(30))

    p4 = _run_hook(
        {"hook_event_name": "UserPromptSubmit", "prompt": "这是什么项目", "cwd": "E:/gold-monitor", "session_id": "s-9"},
        _TMP,
    )
    assert p4.stdout.strip() == ""
    assert any(
        e["action"] == "用户输入" and e["cwd"] == "E:/gold-monitor" and e["session_id"] == "s-9" and "这是什么项目" in e["msg"]
        for e in events.list_events(40)
    )


def test_api() -> None:
    c = TestClient(app)
    r = c.post(
        "/api/hooks/claude/pre-tool",
        json={"tool_name": "Bash", "tool_input": {"command": "ls"}, "agent_id": "cc1"},
    )
    assert r.status_code == 200 and r.json()["decision"] in ("allow", "block")
    r2 = c.post(
        "/api/events/ingest",
        json={"who": "Claude Code", "action": "test", "msg": "hello", "cwd": "E:/p", "session_id": "s-8"},
    )
    assert r2.status_code == 200 and r2.json()["ok"] is True
    assert any(e["cwd"] == "E:/p" and e["session_id"] == "s-8" for e in events.list_events(50))


_TMP = os.path.join(tempfile.gettempdir(), "guard_test_cc.db")


def main() -> int:
    _reset_db(_TMP)
    test_pre_tool_logic()
    test_record_prompt()
    test_migration()
    test_hook_script()
    test_api()
    for f in (_TMP, _TMP + "-wal", _TMP + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_cc_hook")
    return 0


if __name__ == "__main__":
    sys.exit(main())
