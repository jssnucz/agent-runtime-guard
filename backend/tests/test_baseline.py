from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from app import baseline, events  # noqa: E402


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_baseline.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    events.DB = tmp

    for i in range(10):
        events.add(
            sev="info", who="x", action="工具调用（CC:Read）",
            msg="Read :: x", agent_id="cc1", trace_id="t%d" % i,
        )
    events.add(
        sev="info", who="x", action="工具调用（CC:Bash）",
        msg="Bash :: x", agent_id="cc1", trace_id="t-new",
    )
    an = baseline.evaluate("cc1")
    assert any(a["type"] == "unknown_tool" for a in an)

    r = baseline.run_analyzer()
    assert r["anomalies_written"] >= 1
    r2 = baseline.run_analyzer()
    assert r2["anomalies_written"] == 0  # 去重

    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_baseline")
    return 0


if __name__ == "__main__":
    sys.exit(main())
