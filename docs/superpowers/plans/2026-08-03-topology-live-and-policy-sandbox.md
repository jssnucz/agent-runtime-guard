# 拓扑实时化 + 策略沙箱 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 拓扑图由真实工具调用事件驱动动画；策略沙箱在历史事件上回放候选策略预览影响。

**Architecture:** 前端从已有 /api/events 轮询派生拓扑活动（byAgent/byTool）；后端 policy_sandbox.replay() 在最近 1000 条事件上计算候选策略影响，经 /api/policy/sandbox 暴露。

**Tech Stack:** Python 3.8（from __future__ import annotations）、FastAPI、SQLite；前端 Next.js 16 + React 19 + Tailwind v4 + 原生 SVG/CSS 动画。

## Global Constraints

- Python 3.8 兼容；零新增第三方依赖
- 后端事件/状态同库 guard_events.db；测试用临时库隔离（GUARD_DB 传递）
- 前端拓扑解析依赖事件 msg 格式 `<tool> :: ...`；解析失败仅闪 agent 连线
- 沙箱仅预览，不实时下发策略
- 测试沿用 `python tests\xxx.py` 风格；前端以 `npm run build` 验证
- 无 git 仓库：跳过 commit 步骤，收尾统一说明

---

### Task 1: 策略沙箱核心逻辑 + 单元测试

**Files:**
- Create: `backend/app/policy_sandbox.py`
- Test: `backend/tests/test_policy_sandbox.py`

**Interfaces:**
- Consumes: 无
- Produces: `policy_sandbox.replay(events: List[dict], allow_tools: List[str], sensitive_paths: List[str], risk_threshold: int) -> dict`，返回 `{total, would_block, would_alert, per_agent, examples}`

- [ ] **Step 1: Write failing test**（`tests/test_policy_sandbox.py` 含 replay 逻辑断言）

```python
def fake_event(sev, who, action, msg, agent_id, risk=0):
    return {"id": 0, "sev": sev, "who": who, "action": action, "msg": msg,
            "agent_id": agent_id, "risk": risk}

def test_replay_logic():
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
```

- [ ] **Step 2: Run to verify fail**（ImportError）
- [ ] **Step 3: Implement** `policy_sandbox.py`（规则：工具不在白名单 / 敏感路径命中 / risk>=threshold → would_block；sev in (warn,crit) 或 risk>0 → would_alert）
- [ ] **Step 4: Run to verify pass**（`python tests\test_policy_sandbox.py`）

---

### Task 2: 沙箱 API + API 测试

**Files:**
- Modify: `backend/app/main.py`（新增 pydantic model + 两个路由）
- Test: `backend/tests/test_policy_sandbox.py`（追加 TestClient 段）

**Interfaces:**
- Consumes: `policy_sandbox.replay`、`events.list_events(1000)`、`mcp_policy`
- Produces: `POST /api/policy/sandbox`（body `{allow_tools, sensitive_paths, risk_threshold}`）；`GET /api/policy/sandbox/current`（`{allow_tools, sensitive_paths}`）

- [ ] **Step 1: 追加测试**（TestClient：GET current 200 且含 allow_tools；POST sandbox 200 且含 would_block）
- [ ] **Step 2: Run to verify fail**
- [ ] **Step 3: Implement** main.py 路由
- [ ] **Step 4: Run to verify pass**

---

### Task 3: 演示流量生成器 demo_agent.py

**Files:**
- Create: `backend/scripts/demo_agent.py`

**Interfaces:**
- Consumes: `app.mcp_gateway`（子进程）、LLM 网关 `/v1/chat/completions`
- Produces: 持续真实事件流（LLM 正常/密钥触发；MCP read_file 放行 / shell_exec 拦截 / 敏感路径拦截）

- [ ] **Step 1: Implement**：spawn relay（a3, demo server, GUARD_DB 继承 env）→ 循环每 2s：LLM 调用（偶发带密钥）；relay 发 tools/call（read_file 放行 / shell_exec 拦截 / 敏感路径拦截 / send_message 正常）；后台线程排空 relay stdout；Ctrl+C 清理
- [ ] **Step 2: Smoke test**：`python -c "import scripts.demo_agent"` 无语法错误；手动跑 6 秒后 Ctrl+C 退出干净

---

### Task 4: 前端拓扑接真实事件

**Files:**
- Modify: `web/src/components/Topology.tsx`（events prop + 派生 + 渲染）
- Modify: `web/src/app/globals.css`（edge-active / node-flash-ok / node-flash-block / 工具标签）
- Test: `npm run build`

**Interfaces:**
- Consumes: `events: EventItem[]`（含 action/msg/sev/id）
- Produces: 无新接口；拓扑随事件动画

- [ ] **Step 1: globals.css** 新增动画类（edge-active 更亮更快流动；node-flash-ok/block 1.2s 闪环；@keyframes nodeFlash/nodeFlashRed）
- [ ] **Step 2: Topology.tsx**：
  - props 增加 `events`
  - `secOfDay(ts)` 工具函数；useMemo 派生 `byAgent`（近 6s 工具/LLM 调用）与 `byTool`（最近一次工具调用 eventId/sev/secondsAgo，msg 以 `" :: "` 切分）
  - agent 连线：最近活动 → `edge-active`；暂停 → `edge-off`；crit → `edge-crit`（保留）
  - 工具节点：外层加 `circle` 闪环（`key={eventId}` 重放动画，绿 ok/红 block），节点下加 `X 秒前` 标签
- [ ] **Step 3: page.tsx** 传 `events={events}` 给 Topology
- [ ] **Step 4: npm run build** 通过

---

### Task 5: 策略沙箱面板

**Files:**
- Create: `web/src/components/PolicySandbox.tsx`
- Modify: `web/src/app/page.tsx`（挂载面板）
- Test: `npm run build`

**Interfaces:**
- Consumes: `GET/POST /api/policy/sandbox*`
- Produces: 无新接口

- [ ] **Step 1: PolicySandbox.tsx**：挂载 GET current 预填；工具勾选（read_file/shell_exec/send_message）+ 敏感路径 chips（finance/薪资/.env//var/secrets/C:\Windows）+ 阈值滑杆(0-100)；运行回放 POST；结果（would_block/would_alert 大数字 + per_agent 条 + examples 列表）；API 失败显示"需要后端数据"
- [ ] **Step 2: page.tsx** 底部新增 Panel
- [ ] **Step 3: npm run build** 通过

---

### Task 6: 全量回归 + 联调

- [ ] 后端三测试全绿（test_state / test_llm_sync / test_mcp_gateway 8/8 / test_policy_sandbox）
- [ ] 重启 API；GET /api/policy/sandbox/current 有值
- [ ] 起 demo_agent 6 秒 → GET /api/events 出现真实 LLM/工具调用事件
- [ ] npm run build 通过
