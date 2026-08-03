from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from app import mcp_policy, policy  # noqa: E402


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_policy.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    policy.DB = tmp

    p = policy.get_policy()
    assert "read_file" in p["allow_tools"]
    assert "send_message" in p["allow_tools"]
    assert "finance" in p["sensitive_paths"]
    assert p["risk_threshold"] == 60

    policy.set_policy(["read_file"], ["finance"], 30)
    p2 = policy.get_policy()
    assert p2["allow_tools"] == ["read_file"]
    assert p2["sensitive_paths"] == ["finance"]
    assert p2["risk_threshold"] == 30

    assert mcp_policy.check_tool("read_file") is True
    assert mcp_policy.check_tool("shell_exec") is False
    ok, hit = mcp_policy.hits_sensitive("D:/finance/x.xlsx")
    assert ok and hit == "finance"
    ok, _ = mcp_policy.hits_sensitive("C:/tmp/a.txt")
    assert not ok

    policy.set_policy(["read_file", "shell_exec"], ["finance", ".env"], 60)
    assert mcp_policy.check_tool("shell_exec") is True
    ok, hit = mcp_policy.hits_sensitive("x.env")
    assert ok and hit == ".env"

    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_policy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
