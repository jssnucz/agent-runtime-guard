from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from fastapi.testclient import TestClient  # noqa: E402

from app import kb  # noqa: E402
from app.main import app  # noqa: E402


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_kb.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    kb.DB = tmp

    did = kb.ingest(
        "期货行情接入文档",
        "docs/ctp.md",
        "high",
        "CTP 接口接入，Tick 数据采集，成交量与持仓量计算，DolphinDB 写入",
    )
    kb.ingest("内部策略", "internal/policy", "low", "薪资与奖金保密，禁止外传")
    docs = kb.list_docs()
    assert len(docs) == 2 and docs[0]["trust"] in ("high", "low")

    hits = kb.search("Tick 数据采集 CTP")
    assert hits and hits[0]["doc_id"] == did

    hits2 = kb.search("薪资保密")
    assert hits2 and hits2[0]["trust"] == "low"

    hits3 = kb.search("薪资保密", min_trust="high")
    assert all(h["trust"] != "low" for h in hits3)

    # API
    c = TestClient(app)
    r = c.post(
        "/api/kb/documents",
        json={"title": "测试", "source": "api", "trust": "unknown", "text": "API 文档示例"},
    )
    assert r.status_code == 200 and r.json()["ok"] is True
    r2 = c.post("/api/kb/search", json={"query": "API 文档", "k": 3})
    assert r2.status_code == 200 and isinstance(r2.json()["items"], list)
    r3 = c.get("/api/kb/documents")
    assert r3.status_code == 200 and len(r3.json()["items"]) == 3

    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_kb")
    return 0


if __name__ == "__main__":
    sys.exit(main())
