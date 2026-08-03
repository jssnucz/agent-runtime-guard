from __future__ import annotations

import time
import uuid
from typing import Dict, List

from . import events


def _seconds(ts: str) -> int:
    try:
        p = ts.split(":")
        return int(p[0]) * 3600 + int(p[1]) * 60 + int(p[2])
    except Exception:
        return -1


def evaluate(agent_id: str) -> List[dict]:
    evs = [
        e
        for e in events.list_events(500)
        if e.get("agent_id") == agent_id and e.get("action") != "异常行为"
    ]
    if len(evs) < 5:
        return []
    anomalies: List[dict] = []

    known = set()
    for e in evs[1:]:
        a = e.get("action") or ""
        if "工具调用" in a or "（CC:" in a:
            known.add(a)
    latest_action = evs[0].get("action") or ""
    if ("工具调用" in latest_action or "（CC:" in latest_action) and latest_action not in known:
        anomalies.append(
            {"type": "unknown_tool", "detail": f"首次出现的动作: {latest_action}", "score": 70}
        )

    times = [_seconds(e.get("ts") or "") for e in evs[:60]]
    times = [t for t in times if t >= 0]
    if len(times) >= 6:
        gaps = [(times[i - 1] - times[i]) % 86400 for i in range(1, len(times))]
        gaps = [g for g in gaps if 0 < g < 300]
        if gaps:
            mean = sum(gaps) / len(gaps)
            sd = (sum((g - mean) ** 2 for g in gaps) / len(gaps)) ** 0.5 or 1e-9
            if gaps[0] < mean - 3 * sd:
                anomalies.append(
                    {
                        "type": "rate_surge",
                        "detail": f"事件间隔 {gaps[0]:.0f}s 显著小于基线 {mean:.0f}s±{sd:.0f}s",
                        "score": 60,
                    }
                )

    risks = [int(e.get("risk") or 0) for e in evs[:60]]
    if len(risks) >= 8:
        latest_risk = risks[0]
        m = sum(risks) / len(risks)
        s = (sum((r - m) ** 2 for r in risks) / len(risks)) ** 0.5 or 1e-9
        if latest_risk > m + 3 * s:
            anomalies.append(
                {
                    "type": "risk_spike",
                    "detail": f"风险 {latest_risk} 显著高于基线 {m:.0f}+3σ",
                    "score": 65,
                }
            )
    return anomalies


def run_analyzer() -> Dict[str, int]:
    all_evs = events.list_events(500)
    agent_ids = sorted({e.get("agent_id") for e in all_evs if e.get("agent_id")})
    written = 0
    for aid in agent_ids:
        for an in evaluate(aid):
            prefix = f"异常行为:{an['type']}"
            recent = events.list_events(200)
            dup = any(
                (x.get("msg") or "").startswith(prefix) and x.get("agent_id") == aid
                for x in recent
            )
            if dup:
                continue
            events.add(
                sev="warn",
                who="基线分析",
                action="异常行为",
                msg=f"{prefix} :: {an['detail']} [{aid}]",
                agent_id=aid,
                trace_id="an-" + uuid.uuid4().hex[:10],
                risk=an["score"],
            )
            written += 1
    return {"agents": len(agent_ids), "anomalies_written": written}
