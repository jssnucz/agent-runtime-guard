from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from fastapi.testclient import TestClient  # noqa: E402

from app import approvals  # noqa: E402
from app.main import app  # noqa: E402


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_approvals.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    approvals.DB = tmp

    aid = approvals.create("a3", "git push --force", "repo: x", "OWASP-MCP-08")
    assert aid > 0
    items = approvals.list_approvals()
    assert items and items[0]["status"] == "pending"
    assert approvals.decide(aid, "allow") is True
    assert approvals.decide(aid, "allow") is False
    assert approvals.list_approvals(status="allow")[0]["id"] == aid

    c = TestClient(app)
    r = c.post(
        "/api/approvals",
        json={"agent_id": "a3", "op": "写库 DELETE", "target": "t", "rule": "OWASP-MCP-05"},
    )
    assert r.status_code == 200
    aid2 = r.json()["id"]
    r2 = c.post(f"/api/approvals/{aid2}/decide?status=deny")
    assert r2.status_code == 200 and r2.json()["status"] == "deny"

    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_approvals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
