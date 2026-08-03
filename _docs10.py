import io, sys
sys.stdout.reconfigure(encoding="utf-8")

spec = """# 设计：Claude Code hook 升级（prompt 摘要 + cwd/session_id）

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策）

## 1. 目标

上次监控暴露缺口：hook 只记工具名+参数，无对话内容、无项目路径。本次升级：UserPromptSubmit 钩子捕获用户输入（脱敏摘要），所有 CC 事件记录 cwd 与 session_id。

## 2. 隐私姿态

- 默认只存 prompt **摘要**（脱敏密钥/PII + 截断 200 字符）
- `GUARD_CC_STORE_FULL=1` 才存全文（显式开启）
- 用户输入按风险标记（含密钥/PII → warn + taint），不拦截

## 3. 改动

- `events.py`：表加 `cwd TEXT` / `session_id TEXT`；`_connect` 内自动迁移（PRAGMA table_info 检查 + ALTER TABLE）；add/list 支持新字段
- `cc_policy.py`：`decide_pre_tool(..., cwd, session_id)` 透传；新增 `record_prompt(prompt, agent_id, cwd, session_id)`
- `main.py`：IngestEvent 加 cwd/session_id 可选字段
- `claude_hook.py`：所有事件带 cwd/session_id；新增 UserPromptSubmit 处理
- `install_claude_hook.py`：钩子清单加 UserPromptSubmit（含卸载）
- 前端：EventItem 加 cwd/session_id（api 映射 + 回放详情展示）

## 4. 测试

- 迁移：旧 schema 库 add() 后自动加列
- decide_pre_tool 带 cwd/session 透传到事件
- hook 脚本 UserPromptSubmit 子进程 → 事件含 prompt 摘要 + cwd + session_id
- 全量回归

## 5. 验收

- [ ] 控制台事件可见 cwd（哪个项目）与 session_id
- [ ] 用户输入以"用户输入"事件出现（脱敏摘要）
- [ ] 旧库不丢数据（迁移成功）
- [ ] CI 全绿
"""

plan = """# Claude Code hook 升级 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CC 事件记录 cwd/session_id + UserPromptSubmit 捕获 prompt 摘要。

**Architecture:** 事件表迁移加列 → cc_policy.record_prompt → hook 分发 UserPromptSubmit → 前端展示。

**Tech Stack:** Python 3.8、SQLite 迁移、Claude Code hooks。

## Global Constraints

- 默认只存摘要（GUARD_CC_STORE_FULL=1 存全文）；prompt 不拦截
- 迁移不丢数据；测试隔离临时库

---

### Task 1: 事件表迁移 + cc_policy 扩展

**Files:** Modify `backend/app/events.py`、`backend/app/cc_policy.py`

- [ ] **Step 1: events.py**（建表含 cwd/session_id；_connect 自动 ALTER；add/list 支持）
- [ ] **Step 2: cc_policy.py**（decide_pre_tool 透传 cwd/session；record_prompt 新增）

### Task 2: hook 脚本 + 安装器 + API

**Files:** Modify `backend/scripts/claude_hook.py`、`backend/scripts/install_claude_hook.py`、`backend/app/main.py`

- [ ] **Step 1: claude_hook.py**（_record 带 cwd/session；UserPromptSubmit 处理）
- [ ] **Step 2: install_claude_hook.py**（加 UserPromptSubmit 钩子）
- [ ] **Step 3: main.py**（IngestEvent 加字段）

### Task 3: 前端

**Files:** Modify `web/src/lib/types.ts`、`web/src/lib/api.ts`、`web/src/components/TimeTravelReplay.tsx`

- [ ] EventItem 加 cwd/session_id；api 映射；回放详情展示

### Task 4: 测试 + 安装 + 提交

- [ ] test_cc_hook 增补（迁移/透传/UserPromptSubmit）
- [ ] 全量回归；重启 API；重跑安装器（settings.json 加 UserPromptSubmit）
- [ ] README 更新；commit + push
"""

io.open(r"E:\project_AI\docs\superpowers\specs\2026-08-03-cc-hook-upgrade-design.md", "w", encoding="utf-8", newline="\n").write(spec)
io.open(r"E:\project_AI\docs\superpowers\plans\2026-08-03-cc-hook-upgrade.md", "w", encoding="utf-8", newline="\n").write(plan)
print("spec + plan written")
