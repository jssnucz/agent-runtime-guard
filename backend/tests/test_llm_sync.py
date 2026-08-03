from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from fastapi.testclient import TestClient  # noqa: E402

from app import events, policy, state  # noqa: E402
from app.main import app  # noqa: E402


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_llm.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    events.DB = tmp
    policy.DB = tmp
    c = TestClient(app)
    body = {"model": "mock", "messages": [{"role": "user", "content": "hi"}]}
    h = {"Authorization": "Bearer grk-a2-demo"}
    assert c.post("/v1/chat/completions", json=body, headers=h).status_code == 200
    state.set_paused("a2", True)
    assert c.post("/v1/chat/completions", json=body, headers=h).status_code == 403
    state.set_paused("a2", False)
    assert c.post("/v1/chat/completions", json=body, headers=h).status_code == 200
    policy.set_policy(["read_file"], ["finance"], 30)
    body_pii = {"model": "mock", "messages": [{"role": "user", "content": "查一下 13812345678 这个号码"}]}
    assert c.post("/v1/chat/completions", json=body_pii, headers=h).status_code == 400
    policy.set_policy(["read_file"], ["finance"], 100)
    assert c.post("/v1/chat/completions", json=body_pii, headers=h).status_code == 200
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_llm_sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())
