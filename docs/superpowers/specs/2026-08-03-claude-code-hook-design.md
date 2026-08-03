# 设计：Claude Code Hook 监控

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策）

## 1. 目标

通过 Claude Code hooks 系统把真实 IDE 会话接入 Agent Runtime Guard：所有工具调用/会话事件进统一事件流；PreToolUse 由共享策略实时裁决（敏感路径/密钥/暂停 → block）；控制台可暂停"Claude Code"。

## 2. 机制

`~/.claude/settings.json` 配置 hooks（SessionStart/PreToolUse/PostToolUse/Stop/SessionEnd）→ 每条命令执行 `python <backend>/scripts/claude_hook.py`，事件 JSON 经 stdin 传入 → 脚本转统一事件写共享 SQLite；PreToolUse 输出 `{"decision":"block|allow","reason":...}` 给 Claude Code 执行拦截。

## 3. 组件

- `app/cc_policy.py`：`decide_pre_tool(tool_name, tool_input, agent_id) -> dict`；规则：暂停 → block；敏感路径（共享 policy.sensitive_paths）→ block；风险 >= 阈值 → block；均记录事件（crit/warn/info）
- `app/main.py`：`POST /api/hooks/claude/pre-tool`、`POST /api/events/ingest`
- `app/keys.py`：新增 Agent("cc1", "Claude Code", ..., "grk-cc-demo")
- `scripts/claude_hook.py`：独立脚本（sys.path 注入 backend），按 hook_event_name 分发；PreToolUse 输出决策；其他事件 best-effort 记录；异常 → fail-open（输出 allow）
- `scripts/install_claude_hook.py`：写/备份/卸载 `~/.claude/settings.json`

## 4. 安全姿态

默认"观察为主"：不拦正常工具（Bash/Read/Write 照常）；只拦敏感路径/密钥/风险超阈值/已暂停。策略经共享 policy 表，控制台"⚡应用策略"同步影响 Claude Code。

## 5. 测试

- `tests/test_cc_hook.py`：决策逻辑（allow/敏感路径 block/密钥 block/暂停 block）、hook 脚本子进程 E2E（stdin JSON → stdout 决策 + DB 事件）、API（pre-tool + ingest）
- CI 追加该测试

## 6. 验收

- [ ] 决策逻辑 4 场景测试通过
- [ ] hook 脚本 E2E：stdin PreToolUse → stdout 决策；DB 有事件
- [ ] 控制台可暂停 Claude Code（cc1）
- [ ] CI 全绿
