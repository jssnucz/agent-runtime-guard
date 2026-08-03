from __future__ import annotations

import json
import os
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
    r = cc_policy.decide_pre_tool("Read", {"file_path": "C:/tmp/notes.md"}, "cc1")
    assert r["decision"] == "allow"

    r2 = cc_policy.decide_pre_tool("Read", {"file_path": "D:/finance/薪资.xlsx"}, "cc1")
    assert r2["decision"] == "block" and "sensitive path" in r2["reason"]

    r3 = cc_policy.decide_pre_tool(
        "Bash", {"command": "echo sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"}, "cc1"
    )
    assert r3["decision"] == "block" and "threshold" in r3["reason"]

    state.set_paused("cc1", True)
    r4 = cc_policy.decide_pre_tool("Read", {"file_path": "a.txt"}, "cc1")
    assert r4["decision"] == "block" and "paused" in r4["reason"]
    state.set_paused("cc1", False)

    assert len(events.list_events(10)) >= 4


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
        {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "C:/tmp/a.txt"}},
        _TMP,
    )
    assert "allow" in p.stdout

    p2 = _run_hook(
        {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "D:/finance/x.xlsx"}},
        _TMP,
    )
    assert "block" in p2.stdout

    p3 = _run_hook(
        {"hook_event_name": "SessionStart", "session_id": "s1", "cwd": "/tmp"},
        _TMP,
    )
    assert p3.stdout.strip() == ""  # 非 PreToolUse 不输出
    assert any(e["action"] == "CC:SessionStart" for e in events.list_events(20))


def test_api() -> None:
    c = TestClient(app)
    r = c.post(
        "/api/hooks/claude/pre-tool",
        json={"tool_name": "Bash", "tool_input": {"command": "ls"}, "agent_id": "cc1"},
    )
    assert r.status_code == 200 and r.json()["decision"] in ("allow", "block")
    r2 = c.post(
        "/api/events/ingest",
        json={"who": "Claude Code", "action": "test", "msg": "hello"},
    )
    assert r2.status_code == 200 and r2.json()["ok"] is True


_TMP = os.path.join(tempfile.gettempdir(), "guard_test_cc.db")


def main() -> int:
    _reset_db(_TMP)
    test_pre_tool_logic()
    test_hook_script()
    test_api()
    for f in (_TMP, _TMP + "-wal", _TMP + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_cc_hook")
    return 0


if __name__ == "__main__":
    sys.exit(main())
