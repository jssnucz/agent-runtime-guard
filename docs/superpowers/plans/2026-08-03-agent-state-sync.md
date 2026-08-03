# 跨进程 Kill Switch 状态同步 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让控制台的"暂停/恢复"通过共享 SQLite 状态实时作用于 LLM 网关与所有运行中的 MCP relay，且跨重启持久。

**Architecture:** 新增 `agent_state` 表（与事件同库 `guard_events.db`）；API 的 pause/resume 写表；LLM 网关每次 chat 请求、MCP relay 每次 `tools/call` 读表判断。状态读失败 fail-open（放行 + warn 事件）。

**Tech Stack:** Python 3.8（`from __future__ import annotations`）、SQLite（WAL）、FastAPI、零新增第三方依赖；测试沿用仓库现有风格（`python tests/xxx.py` 直接运行，不引入 pytest）。

## Global Constraints

- Python 3.8 兼容：所有新文件首行 `from __future__ import annotations`，不用 `X | None` 注解
- 零新增第三方依赖
- 状态与事件同库：`guard_events.db`（`PRAGMA journal_mode=WAL`）
- API 响应结构不变（前端零改动）
- 状态读取失败 → fail-open：返回未暂停 + 记 warn 事件
- 终端编码：涉及子进程时保持 `PYTHONIOENCODING=utf-8`
- 提交：`git add`/`commit` 若被沙箱拦截（`.git` 只读），跳过并在收尾统一说明

---

### Task 1: 状态存储模块 `state.py`

**Files:**
- Create: `backend/app/state.py`
- Test: `backend/tests/test_state.py`

**Interfaces:**
- Consumes: 无
- Produces: `state.get_paused(agent_id: str) -> bool`；`state.set_paused(agent_id: str, paused: bool) -> None`；模块级 `state.DB`（测试可覆盖）

- [ ] **Step 1: Write the failing test** `backend/tests/test_state.py`

```python
from __future__ import annotations
import os, sys, tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)
from app import state

def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_state.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    assert state.get_paused("a1") is False
    state.set_paused("a1", True)
    assert state.get_paused("a1") is True
    state.set_paused("a1", False)
    assert state.get_paused("a1") is False
    state.set_paused("a2", True)
    assert state.get_paused("a2") is True  # 重连仍读到（持久化）
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_state")
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python tests\test_state.py`
Expected: `ModuleNotFoundError: No module named 'app.state'`

- [ ] **Step 3: Write minimal implementation** `backend/app/state.py`

```python
from __future__ import annotations

import os
import sqlite3
import threading
import time

_BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.getenv("GUARD_DB", os.path.join(_BASE, "..", "guard_events.db"))
_lock = threading.Lock()
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS agent_state ("
    " agent_id TEXT PRIMARY KEY, paused INTEGER DEFAULT 0, updated_at TEXT)"
)


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=1.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def get_paused(agent_id: str) -> bool:
    try:
        with _lock:
            conn = _connect()
            try:
                row = conn.execute(
                    "SELECT paused FROM agent_state WHERE agent_id=?", (agent_id,)
                ).fetchone()
                return bool(row and row[0])
            finally:
                conn.close()
    except sqlite3.Error:
        return False  # fail-open：状态读失败视为未暂停


def set_paused(agent_id: str, paused: bool) -> None:
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                "INSERT INTO agent_state (agent_id,paused,updated_at) VALUES (?,?,?) "
                "ON CONFLICT(agent_id) DO UPDATE SET paused=excluded.paused, "
                "updated_at=excluded.updated_at",
                (agent_id, 1 if paused else 0, time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
        finally:
            conn.close()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python tests\test_state.py`
Expected: `PASS test_state`

- [ ] **Step 5: Commit**

```bash
git add backend/app/state.py backend/tests/test_state.py
git commit -m "feat: add shared agent_state store (cross-process kill switch)"
```

---

### Task 2: `keys.py` 切换为共享状态

**Files:**
- Modify: `backend/app/keys.py`
- Test: `backend/tests/test_state.py`（追加）

**Interfaces:**
- Consumes: `state.set_paused` / `state.get_paused`（Task 1）
- Produces: `keys.set_paused(agent_id, paused) -> bool`（保持签名）；`keys.list_agents() -> List[dict]` 每项含 `paused`；`keys.find(agent_id) -> Optional[Agent]`（Agent 无 paused 字段）

- [ ] **Step 1: Write the failing test**（追加到 `backend/tests/test_state.py`）

```python
from app import keys

def test_keys_use_shared_state() -> None:
    assert keys.set_paused("a2", True) is True
    assert keys.set_paused("nope", True) is False
    ags = keys.list_agents()
    assert any(a["id"] == "a2" and a["paused"] for a in ags)
    assert all(not a["paused"] for a in ags if a["id"] != "a2")
```

并在 `main()` 中、清理语句前调用 `test_keys_use_shared_state()`。

- [ ] **Step 2: Run test to verify it fails**

Run: `python tests\test_state.py`
Expected: 失败（`keys.list_agents` 仍在用已删除字段，或 `set_paused` 语义不符）

- [ ] **Step 3: Implement** `backend/app/keys.py`

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from . import state


@dataclass
class Agent:
    id: str
    name: str
    desc: str
    key: str


AGENTS: List[Agent] = [
    Agent("a1", "交易Agent", "支付/订单处理 · LLM 网关接入", "grk-a1-demo"),
    Agent("a2", "客服Agent", "知识库问答 · MCP 网关接入", "grk-a2-demo"),
    Agent("a3", "数据Agent", "ETL 分析 · SDK 接入", "grk-a3-demo"),
]


def find_by_key(key: str) -> Optional[Agent]:
    for a in AGENTS:
        if a.key == key:
            return a
    return None


def find(agent_id: str) -> Optional[Agent]:
    for a in AGENTS:
        if a.id == agent_id:
            return a
    return None


def set_paused(agent_id: str, paused: bool) -> bool:
    a = find(agent_id)
    if a is None:
        return False
    state.set_paused(agent_id, paused)
    return True


def list_agents() -> List[dict]:
    return [
        {
            "id": a.id,
            "name": a.name,
            "desc": a.desc,
            "key": a.key,
            "paused": state.get_paused(a.id),
        }
        for a in AGENTS
    ]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python tests\test_state.py`
Expected: `PASS test_state`

- [ ] **Step 5: Commit**

```bash
git add backend/app/keys.py backend/tests/test_state.py
git commit -m "refactor: pause state moved to shared store"
```

---

### Task 3: LLM 网关读共享状态（chat 403）

**Files:**
- Modify: `backend/app/gateway.py`
- Test: `backend/tests/test_llm_sync.py`（新建）

**Interfaces:**
- Consumes: `state.get_paused`（Task 1）
- Produces: 无新接口；`POST /v1/chat/completions` 在暂停时返回 403

- [ ] **Step 1: Write the failing test** `backend/tests/test_llm_sync.py`

```python
from __future__ import annotations
import os, sys, tempfile

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)
from fastapi.testclient import TestClient

from app import events, state
from app.main import app

def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_llm.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    events.DB = tmp
    c = TestClient(app)
    body = {"model": "mock", "messages": [{"role": "user", "content": "hi"}]}
    h = {"Authorization": "Bearer grk-a2-demo"}
    assert c.post("/v1/chat/completions", json=body, headers=h).status_code == 200
    state.set_paused("a2", True)
    assert c.post("/v1/chat/completions", json=body, headers=h).status_code == 403
    state.set_paused("a2", False)
    assert c.post("/v1/chat/completions", json=body, headers=h).status_code == 200
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    print("PASS test_llm_sync")
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python tests\test_llm_sync.py`
Expected: 失败（暂停后仍 200，因为读的是内存字段）

- [ ] **Step 3: Implement** `backend/app/gateway.py`

```python
# 顶部 import 增加：
from . import config, detect, events, keys, state

# handle_chat 内暂停判断改为：
    if state.get_paused(agent.id):
        raise HTTPException(403, "agent paused by operator (kill switch)")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python tests\test_llm_sync.py`
Expected: `PASS test_llm_sync`

- [ ] **Step 5: Commit**

```bash
git add backend/app/gateway.py backend/tests/test_llm_sync.py
git commit -m "feat: LLM gateway reads shared pause state"
```

---

### Task 4: MCP relay 读共享状态（tools/call 拦截）

**Files:**
- Modify: `backend/app/mcp_gateway.py`
- Modify: `backend/tests/test_mcp_gateway.py`

**Interfaces:**
- Consumes: `state.get_paused`（Task 1）
- Produces: 无新接口；`tools/call` 在暂停时返回 `-32600 agent paused by operator`

- [ ] **Step 1: Update tests** `backend/tests/test_mcp_gateway.py`

```python
# 顶部 import 增加：
from app import events, state

# spawn_relay 删除 paused 参数与 GUARD_PAUSED 分支：
def spawn_relay(agent_id: str = "a3") -> subprocess.Popen:
    env = dict(
        os.environ,
        PYTHONIOENCODING="utf-8",
        GUARD_AGENT_ID=agent_id,
        GUARD_UPSTREAM="python -m app.demo_mcp_server",
    )
    return subprocess.Popen(...)  # 其余不变

# main() 顶部加临时库隔离：
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_mcp.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    events.DB = tmp

# 暂停场景改为共享状态（替换原有 p2 段落）：
    state.set_paused("a3", True)
    p2 = spawn_relay("a3")
    c2 = Client(p2)
    r = c2.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/a.txt"}}, rid=7)
    check("暂停 Agent 拦截", "error" in r and "paused" in r["error"]["message"], str(r)[:100])
    p2.terminate()
    p2.wait(timeout=5)
    state.set_paused("a3", False)
    p3 = spawn_relay("a3")
    c3 = Client(p3)
    r = c3.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/b.txt"}}, rid=8)
    check("恢复后放行", "result" in r, str(r)[:100])
    p3.terminate()
    p3.wait(timeout=5)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python tests\test_mcp_gateway.py`
Expected: 暂停场景失败（relay 仍用启动快照，读不到共享状态）

- [ ] **Step 3: Implement** `backend/app/mcp_gateway.py`

```python
# 顶部 import 增加 state：
from . import detect, events, keys, mcp_policy, state

# main() 删除 GUARD_PAUSED 快照块：
#     if os.environ.get("GUARD_PAUSED") == "1":
#         agent.paused = True

# tools/call 暂停判断改为：
        if state.get_paused(agent.id):
            _block(agent, rid, params, -32600, "agent paused by operator (kill switch)", "OWASP-MCP-01 · PAUSED", 90)
            continue
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python tests\test_mcp_gateway.py`
Expected: `7/7 passed`（含"恢复后放行"第 8 项则 `8/8 passed`）

- [ ] **Step 5: Commit**

```bash
git add backend/app/mcp_gateway.py backend/tests/test_mcp_gateway.py
git commit -m "feat: MCP relay reads shared pause state"
```

---

### Task 5: README 更新 + 全量回归

**Files:**
- Modify: `README.md`（删除 W2 章节"说明"段，改为状态同步说明）
- 无新测试

- [ ] **Step 1: 更新 README**

将 W2 章节末尾：

```markdown
> 说明：relay 的暂停状态当前为启动时快照（`GUARD_PAUSED`）；API 的 `/api/agents/{id}/pause` 目前作用于 LLM 网关层。跨进程状态同步（共享 DB / Redis）列为下一步。
```

替换为：

```markdown
> 状态同步：控制台"暂停/恢复"写入共享 `agent_state` 表，LLM 网关（每次请求）与 MCP relay（每次 tools/call）实时读取，一个按钮全停；状态跨重启持久。读取失败 fail-open（放行 + warn 事件）。
```

- [ ] **Step 2: 全量回归**

Run:
```bash
cd backend
python tests\test_state.py
python tests\test_llm_sync.py
python tests\test_mcp_gateway.py
```

Expected: 三个脚本全部 PASS

- [ ] **Step 3: 重启 API 并手动验证**

```powershell
# 重启 uvicorn 后：
curl http://127.0.0.1:8000/api/agents          # paused 反映共享状态
curl -X POST http://127.0.0.1:8000/api/agents/a1/pause
curl http://127.0.0.1:8000/api/agents          # a1 paused=true
curl -X POST http://127.0.0.1:8000/api/agents/a1/resume
```

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: state sync across gateways"
```
