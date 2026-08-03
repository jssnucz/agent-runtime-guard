# 共享策略存储 + 实时下发 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 沙箱"应用"的候选策略写入共享 SQLite，LLM 网关与 MCP relay 运行时实时采用，跨重启持久。

**Architecture:** 新增 policy.py（单行 JSON 表）；mcp_policy 变动态门面；gateway 增加风险阈值拦截；API 增加 GET /api/policy 与 POST /api/policy/apply。

**Tech Stack:** Python 3.8、SQLite(WAL)、FastAPI、前端 Next.js 16 + Tailwind v4。

## Global Constraints

- Python 3.8（from __future__ import annotations）；零新增依赖
- policy 与 agent_state 同库 guard_events.db；测试用 GUARD_DB 传递临时库
- 空表/损坏回退 env 默认；读库失败 fail-open
- 测试沿用 python tests\xxx.py；前端 npm run build 验证
- 无 git 仓库：跳过 commit，收尾统一说明

---

### Task 1: policy.py 存储 + 单测

**Files:** Create `backend/app/policy.py`；Test `backend/tests/test_policy.py`

**Interfaces:** Consumes 无；Produces `policy.get_policy() -> dict`、`policy.set_policy(allow_tools, sensitive_paths, risk_threshold)`、`policy.DB`（测试覆盖）

- [ ] **Step 1: 失败测试**（默认回退含 read_file；set 后 get 一致；check_tool 随存储变化）
- [ ] **Step 2: 运行确认失败**（ImportError）
- [ ] **Step 3: 实现**（表 id=1 单行；默认值含 env GUARD_ALLOW_TOOLS / SENSITIVE_PATHS 常量 / risk_threshold=60）
- [ ] **Step 4: 运行通过**（`python tests\test_policy.py`）

---

### Task 2: mcp_policy 动态化 + relay 回归

**Files:** Modify `backend/app/mcp_policy.py`

**Interfaces:** Consumes `policy.get_policy`；Produces `get_allow_tools()` / `get_sensitive_paths()` / `check_tool` / `hits_sensitive`（每次读库）

- [ ] **Step 1: 重构**（删模块级常量，改动态读取；默认值迁至 policy.py）
- [ ] **Step 2: 回归** `python tests\test_mcp_gateway.py`（应仍 8/8）

---

### Task 3: LLM 网关阈值拦截

**Files:** Modify `backend/app/gateway.py`；Test `backend/tests/test_llm_sync.py`

**Interfaces:** Consumes `policy.get_policy`；Produces 无新接口（超阈值 400 + crit 事件）

- [ ] **Step 1: 追加测试**（policy.DB=tmp；threshold=30 拦手机号 PII prompt(risk=30) -> 400；threshold=100 同 prompt -> 200）
- [ ] **Step 2: 运行确认失败**
- [ ] **Step 3: 实现**（风险检测后按阈值拦截）
- [ ] **Step 4: 运行通过**

---

### Task 4: API 端点 + 测试

**Files:** Modify `backend/app/main.py`；Test `backend/tests/test_policy_sandbox.py`

**Interfaces:** Consumes `policy.get_policy/set_policy`；Produces `GET /api/policy`、`POST /api/policy/apply`；`/api/mcp/policy` 与 `/api/policy/sandbox/current` 改读共享策略

- [ ] **Step 1: 追加测试**（GET /api/policy 200；POST /api/policy/apply 后 GET 反映新策略）
- [ ] **Step 2: 运行确认失败**
- [ ] **Step 3: 实现**（路由 + 现有两接口改读共享策略；版本号 0.4.0）
- [ ] **Step 4: 运行通过**

---

### Task 5: 前端"应用策略"

**Files:** Modify `web/src/components/PolicySandbox.tsx`

- [ ] **Step 1: 新增"应用策略"按钮**（POST /api/policy/apply，成功后内联"已生效并实时下发"反馈）
- [ ] **Step 2: npm run build 通过**

---

### Task 6: 全量回归 + 联调验证

- [ ] 四套后端测试全绿（state / llm_sync / mcp_gateway 8/8 / policy_sandbox / policy）
- [ ] 重启 API；GET /api/policy 有值
- [ ] 联调：POST /api/policy/apply（allow_tools=["read_file"]）-> 运行中 relay 调 shell_exec 被拦；改回含 shell_exec -> 放行（用测试进程模拟或手动脚本）
- [ ] npm run build 通过
