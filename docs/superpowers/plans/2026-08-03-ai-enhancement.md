# AI 增强层 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** LLM 语义研判 + 知识库 RAG（来源分级）+ 行为基线 + HITL 后端化。

**Architecture:** llm.py 统一客户端（Mock 兜底）→ kb/baseline/approvals 模块 + API → 前端 /kb 页与审批真实化。

**Tech Stack:** Python 3.8、SQLite、纯 Python 余弦、FastAPI、Next.js。

## Global Constraints

- 零新增依赖；LLM fail-open（无 key 走 Mock）
- 向量 < 数千块规模用纯 Python 余弦
- GUARD_AI_SEMANTIC 默认 0（不动现有行为）
- 测试沿用 python tests\xxx.py；CI 追加

---

### Task 1: llm.py 统一客户端 + 测试

**Files:** Create `backend/app/llm.py`、`backend/tests/test_llm.py`

- [ ] chat_json / embed / classify_prompt（真实 API + Mock 兜底 + fail-open）
- [ ] 测试：确定性 Mock、无 key 不抛错

### Task 2: kb.py 知识库 + 测试

**Files:** Create `backend/app/kb.py`、`backend/tests/test_kb.py`

- [ ] ingest（分块 512 字符 → embed → 落库）/ search（余弦 + trust）
- [ ] 测试：ingest 分块、search 命中、trust 返回

### Task 3: baseline.py + approvals.py + 测试

**Files:** Create `backend/app/baseline.py`、`backend/app/approvals.py`、`backend/tests/test_baseline.py`、`backend/tests/test_approvals.py`

- [ ] baseline：统计/评估/run_analyzer（去重写事件）
- [ ] approvals：建表 + 三个接口逻辑

### Task 4: main.py 路由 + 语义接入

**Files:** Modify `backend/app/main.py`、`backend/app/cc_policy.py`

- [ ] KB/analytics/approvals 路由（含 SandboxRequest 风格 pydantic 模型）
- [ ] cc_policy：GUARD_AI_SEMANTIC=1 时 classify_prompt 二次研判

### Task 5: 前端 /kb 页 + 审批真实化

**Files:** Create `web/src/app/kb/page.tsx`；Modify `web/src/components/Sidebar.tsx`、`web/src/components/ApprovalPanel.tsx`

- [ ] KB 页（列表/上传/检索 + 可信度徽标）
- [ ] 审批接真实 API（失败回退模拟）

### Task 6: 回归 + CI + 提交

- [ ] 后端 10 套测试全绿；npm build 通过
- [ ] CI workflow 追加 4 个测试
- [ ] README 更新；commit + push
