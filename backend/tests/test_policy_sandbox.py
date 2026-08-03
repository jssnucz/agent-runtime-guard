from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from fastapi.testclient import TestClient  # noqa: E402

from app import events, policy, policy_sandbox, state  # noqa: E402
from app.main import app  # noqa: E402


def fake_event(sev, who, action, msg, agent_id, risk=0):
    return {
        "id": 0,
        "sev": sev,
        "who": who,
        "action": action,
        "msg": msg,
        "agent_id": agent_id,
        "risk": risk,
    }


def test_replay_logic() -> None:
    evs = [
        fake_event("info", "数据Agent", "工具调用", "read_file :: C:/tmp/a.txt", "a3"),
        fake_event("info", "数据Agent", "工具调用", "shell_exec :: rm -rf /", "a3"),
        fake_event("warn", "数据Agent", "工具调用", "read_file :: D:/finance/x.xlsx", "a3"),
        fake_event("info", "交易Agent", "工具调用", "send_message :: hi", "a1", risk=70),
        fake_event("info", "客服Agent", "LLM 调用", "hello", "a2"),
    ]
    r = policy_sandbox.replay(evs, ["read_file", "send_message"], ["finance", ".env"], 60)
    assert r["total"] == 4
    assert r["would_block"] == 3
    assert r["would_alert"] == 2
    assert len(r["examples"]) == 3
    assert r["per_agent"]["a3"]["would_block"] == 2


def test_api() -> None:
    c = TestClient(app)
    cur = c.get("/api/policy/sandbox/current")
    assert cur.status_code == 200
    assert "allow_tools" in cur.json()
    r = c.post(
        "/api/policy/sandbox",
        json={"allow_tools": ["read_file"], "sensitive_paths": ["finance"], "risk_threshold": 60},
    )
    assert r.status_code == 200
    assert "would_block" in r.json()

    g = c.get("/api/policy")
    assert g.status_code == 200
    assert "risk_threshold" in g.json()
    a = c.post(
        "/api/policy/apply",
        json={"allow_tools": ["read_file"], "sensitive_paths": ["finance"], "risk_threshold": 30},
    )
    assert a.status_code == 200
    assert a.json()["allow_tools"] == ["read_file"]
    assert a.json()["risk_threshold"] == 30
    assert c.get("/api/policy").json()["risk_threshold"] == 30


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_policy.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    events.DB = tmp
    policy.DB = tmp
    test_replay_logic()
    test_api()
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_policy_sandbox")
    return 0


if __name__ == "__main__":
    sys.exit(main())
