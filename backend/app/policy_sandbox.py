from __future__ import annotations

from typing import Dict, List


def _tool_name(msg: str) -> str:
    if " :: " in msg:
        return msg.split(" :: ", 1)[0].strip()
    return ""


def replay(
    events: List[dict],
    allow_tools: List[str],
    sensitive_paths: List[str],
    risk_threshold: int,
    sanitize_paths: List[str] = None,
) -> dict:
    allow = set(allow_tools)
    paths = [p for p in sensitive_paths if p]
    s_paths = [p for p in (sanitize_paths or []) if p]
    total = 0
    would_block = 0
    would_alert = 0
    would_sanitize = 0
    per_agent: Dict[str, dict] = {}
    examples: List[str] = []

    for ev in events:
        if ev.get("action") != "工具调用":
            continue
        total += 1
        msg = ev.get("msg") or ""
        tool = _tool_name(msg)
        risk = int(ev.get("risk") or 0)
        sev = ev.get("sev") or "info"

        blocked = False
        reason = ""
        if tool and tool not in allow:
            blocked, reason = True, f"tool not in allowlist: {tool}"
        elif any(s in msg for s in paths):
            blocked, reason = True, "sensitive path hit"
        elif risk >= risk_threshold:
            blocked, reason = True, f"risk {risk} >= threshold {risk_threshold}"

        if blocked:
            would_block += 1
            if len(examples) < 5:
                examples.append(f"{tool or '-'} :: {reason} [{ev.get('who')}]")
        elif any(s in msg for s in s_paths):
            would_sanitize += 1
        if sev in ("warn", "crit") or risk > 0:
            would_alert += 1

        aid = ev.get("agent_id") or "?"
        pa = per_agent.setdefault(aid, {"events": 0, "would_block": 0})
        pa["events"] += 1
        if blocked:
            pa["would_block"] += 1

    return {
        "total": total,
        "would_block": would_block,
        "would_alert": would_alert,
        "would_sanitize": would_sanitize,
        "per_agent": per_agent,
        "examples": examples,
    }
