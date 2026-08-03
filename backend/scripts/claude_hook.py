"""Claude Code hook：把会话事件接入 Agent Runtime Guard。

用法：在 ~/.claude/settings.json 的 hooks 中配置，事件 JSON 经 stdin 传入。
PreToolUse 输出 {"decision": "block|allow", "reason": ...}；其余事件 best-effort 记录
（含 cwd / session_id；UserPromptSubmit 记录用户输入脱敏摘要，GUARD_CC_STORE_FULL=1 存全文）。
任何异常 fail-open（输出 allow），绝不阻塞 Claude Code。
"""
from __future__ import annotations

import json
import os
import sys
import uuid

_HERE = os.path.dirname(os.path.abspath(__file__))
_BACKEND = os.path.dirname(_HERE)
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from app import cc_policy, events  # noqa: E402


def _fail_open() -> None:
    try:
        sys.stdout.write(json.dumps({"decision": "allow"}) + "\n")
        sys.stdout.flush()
    except Exception:
        pass


def _record(ev: str, hook: dict, agent_id: str) -> None:
    cwd = hook.get("cwd")
    session_id = hook.get("session_id")
    if ev == "SessionStart":
        msg = "Claude Code 会话开始"
    elif ev == "SessionEnd":
        msg = "Claude Code 会话结束"
    elif ev == "Stop":
        msg = "Claude Code 停止响应（等待输入）"
    elif ev == "PostToolUse":
        tool = hook.get("tool_name", "?")
        out = hook.get("tool_response", {})
        msg = f"{tool} :: {json.dumps(out, ensure_ascii=False)[:80]}"
    elif ev == "UserPromptSubmit":
        prompt = hook.get("prompt") or ""
        cc_policy.record_prompt(prompt, agent_id, cwd, session_id)
        return
    else:
        msg = f"hook event: {ev}"
    events.add(
        sev="info",
        who="Claude Code",
        action=f"CC:{ev}",
        msg=msg[:120],
        agent_id=agent_id,
        trace_id=uuid.uuid4().hex[:12],
        cwd=cwd,
        session_id=session_id,
    )


def main() -> int:
    agent_id = os.environ.get("GUARD_AGENT_ID", "cc1")
    try:
        raw = sys.stdin.read()
        hook = json.loads(raw) if raw.strip() else {}
        ev = hook.get("hook_event_name", "")
        if ev == "PreToolUse":
            tool = hook.get("tool_name", "?")
            tin = hook.get("tool_input") or {}
            decision = cc_policy.decide_pre_tool(
                tool,
                tin,
                agent_id,
                cwd=hook.get("cwd"),
                session_id=hook.get("session_id"),
            )
            sys.stdout.write(json.dumps(decision, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            return 0
        if ev:
            _record(ev, hook, agent_id)
    except Exception:
        _fail_open()
    return 0


if __name__ == "__main__":
    sys.exit(main())
