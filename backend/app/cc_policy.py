from __future__ import annotations

import json
import os
import uuid
from typing import Optional

from . import detect, events, llm, policy, state


def _redact(text: str) -> str:
    for pat in detect.SECRETS + detect.PIIS:
        text = pat.sub("***", text)
    return text


def _summary(text: str, n: int = 90) -> str:
    text = _redact(text)
    return text if len(text) <= n else text[:n] + "…"


def decide_pre_tool(
    tool_name: str,
    tool_input: dict,
    agent_id: str = "cc1",
    cwd: Optional[str] = None,
    session_id: Optional[str] = None,
) -> dict:
    serialized = json.dumps(tool_input or {}, ensure_ascii=False)
    risk, owasp, _ = detect.risk_on_prompt(serialized)
    reason = ""

    if state.get_paused(agent_id):
        reason = "agent paused by operator (kill switch)"
    else:
        cur = policy.get_policy()
        for s in cur["sensitive_paths"]:
            if s and s in serialized:
                reason = f"tool input touches sensitive path: {s}"
                owasp = owasp or "OWASP-MCP-04"
                risk = max(risk, 65)
                break
        if not reason and risk >= cur["risk_threshold"]:
            reason = f"tool input risk {risk} >= threshold {cur['risk_threshold']}"
        if not reason and os.getenv("GUARD_AI_SEMANTIC") == "1" and 10 <= risk < 60:
            verdict = llm.classify_prompt(serialized)
            if verdict.get("verdict") in ("suspicious", "malicious"):
                risk = max(risk, min(90, int(verdict.get("score", 0))))
                if risk >= cur["risk_threshold"]:
                    reason = f"AI 语义研判: {verdict.get('reason', '')}"

    blocked = bool(reason)
    sev = "crit" if (blocked or risk >= 70) else ("warn" if risk > 0 else "info")
    events.add(
        sev=sev,
        who="Claude Code",
        action=f"工具调用（CC:{tool_name}）",
        msg=f"{tool_name} :: {_summary(serialized)}" + (f" ({reason})" if reason else ""),
        agent_id=agent_id,
        trace_id=uuid.uuid4().hex[:12],
        owasp=owasp,
        taint=risk > 0,
        risk=risk,
        cwd=cwd,
        session_id=session_id,
    )
    if blocked:
        return {"decision": "block", "reason": reason}
    return {"decision": "allow", "reason": reason}


def record_prompt(
    prompt: str,
    agent_id: str = "cc1",
    cwd: Optional[str] = None,
    session_id: Optional[str] = None,
) -> None:
    full = os.environ.get("GUARD_CC_STORE_FULL") == "1"
    shown = prompt if full else prompt[:200]
    risk, owasp, _ = detect.risk_on_prompt(prompt)
    events.add(
        sev="warn" if risk > 0 else "info",
        who="Claude Code",
        action="用户输入",
        msg=_summary(shown, 240),
        agent_id=agent_id,
        trace_id=uuid.uuid4().hex[:12],
        owasp=owasp,
        taint=risk > 0,
        risk=risk,
        cwd=cwd,
        session_id=session_id,
    )
