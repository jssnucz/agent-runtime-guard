# Claude Code Hook 监控 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Claude Code 会话经 hooks 接入统一监控，PreToolUse 由共享策略实时裁决。

**Architecture:** hooks → claude_hook.py（stdin JSON）→ cc_policy 裁决 + events 写库；API 暴露 pre-tool/ingest。

**Tech Stack:** Python 3.8、Claude Code hooks（settings.json）、SQLite。

## Global Constraints

- 脚本独立可跑（sys.path 注入 backend）；异常 fail-open
- 不自动修改用户 ~/.claude（installer 由用户执行）
- 零新增依赖；测试沿用 python tests\xxx.py

---

### Task 1: cc_policy.py + keys cc1 + API

**Files:** Create `backend/app/cc_policy.py`；Modify `backend/app/keys.py`、`backend/app/main.py`

- [ ] **Step 1: cc_policy.py**（decide_pre_tool：暂停/敏感路径/风险阈值 → block；事件记录）
- [ ] **Step 2: keys.py 加 cc1**（"Claude Code", grk-cc-demo）
- [ ] **Step 3: main.py**（POST /api/hooks/claude/pre-tool、POST /api/events/ingest）

### Task 2: hook 脚本 + 安装器

**Files:** Create `backend/scripts/claude_hook.py`、`backend/scripts/install_claude_hook.py`

- [ ] **Step 1: claude_hook.py**（分发 SessionStart/PreToolUse/PostToolUse/Stop/SessionEnd；fail-open）
- [ ] **Step 2: install_claude_hook.py**（备份/写入/卸载 hooks；打印命令）

### Task 3: 测试 + CI

**Files:** Create `backend/tests/test_cc_hook.py`；Modify `.github/workflows/ci.yml`

- [ ] **Step 1: 测试**（决策 4 场景 + 脚本子进程 E2E + API）
- [ ] **Step 2: CI 追加** `python tests/test_cc_hook.py`
- [ ] **Step 3: 全量回归**（6 套测试全绿）

### Task 4: 文档 + 提交

- [ ] README 增"Claude Code 监控"章节（安装/卸载/验证）
- [ ] commit + push
