from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from app import keys, state  # noqa: E402


def test_state_crud() -> None:
    assert state.get_paused("a1") is False
    state.set_paused("a1", True)
    assert state.get_paused("a1") is True
    state.set_paused("a1", False)
    assert state.get_paused("a1") is False
    state.set_paused("a2", True)
    assert state.get_paused("a2") is True  # 重连仍读到（持久化）


def test_keys_use_shared_state() -> None:
    assert keys.set_paused("a2", True) is True
    assert keys.set_paused("nope", True) is False
    ags = keys.list_agents()
    assert any(a["id"] == "a2" and a["paused"] for a in ags)
    assert all(not a["paused"] for a in ags if a["id"] != "a2")


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_state.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    test_state_crud()
    test_keys_use_shared_state()
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_state")
    return 0


if __name__ == "__main__":
    sys.exit(main())
