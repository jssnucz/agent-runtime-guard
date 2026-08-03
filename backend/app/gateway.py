from __future__ import annotations

import random
import time
import uuid

import httpx
from fastapi import HTTPException, Request

from . import config, detect, events, keys, policy as guard_policy, state


async def _forward(body: dict) -> dict:
    headers = {
        "Authorization": f"Bearer {config.UPSTREAM_KEY}",
        "Content-Type": "application/json",
    }
    url = config.UPSTREAM_BASE.rstrip("/") + "/chat/completions"
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(url, json=body, headers=headers)
        resp.raise_for_status()
        return resp.json()


def _mock_completion(body: dict, agent: "keys.Agent", trace_id: str) -> dict:
    model = body.get("model") or config.UPSTREAM_MODEL
    content = f"[mock:{model}] {agent.name} 已处理请求（trace={trace_id}）"
    return {
        "id": "chatcmpl-mock-" + trace_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": random.randint(60, 240),
            "completion_tokens": random.randint(20, 120),
            "total_tokens": 0,
        },
    }


def _estimate_cost(usage: dict) -> float:
    p = usage.get("prompt_tokens", 0)
    c = usage.get("completion_tokens", 0)
    return round(p / 1e6 * config.RATE_INPUT + c / 1e6 * config.RATE_OUTPUT, 6)


def _extract_text(completion: dict) -> str:
    parts = []
    for ch in completion.get("choices", []):
        msg = ch.get("message") or {}
        if isinstance(msg.get("content"), str):
            parts.append(msg["content"])
        if isinstance(msg.get("tool_calls"), list):
            for tc in msg["tool_calls"]:
                fn = (tc.get("function") or {}).get("arguments")
                if isinstance(fn, str):
                    parts.append(fn)
    return "\n".join(parts)


def _summary(text: str, limit: int = 90) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "…"


async def handle_chat(request: Request) -> dict:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(401, "missing bearer token")
    token = auth.split(" ", 1)[1].strip()
    agent = keys.find_by_key(token)
    if agent is None:
        raise HTTPException(401, "invalid virtual key")
    if state.get_paused(agent.id):
        raise HTTPException(403, "agent paused by operator (kill switch)")

    body = await request.json()
    messages = body.get("messages") or []
    prompt = "\n".join(
        m.get("content") or ""
        for m in messages
        if isinstance(m, dict) and isinstance(m.get("content"), str)
    )
    trace_id = uuid.uuid4().hex[:12]

    risk, owasp, reasons = detect.risk_on_prompt(prompt)
    threshold = guard_policy.get_policy()["risk_threshold"]
    if risk >= threshold:
        events.add(
            sev="crit",
            who=agent.name,
            action="LLM 调用",
            msg=f"prompt risk {risk} >= threshold {threshold}，已拦截",
            agent_id=agent.id,
            trace_id=trace_id,
            owasp=owasp or "OWASP-MCP-04",
            taint=True,
            risk=risk,
        )
        raise HTTPException(
            400, f"blocked by policy: risk {risk} >= threshold {threshold}"
        )
    t0 = time.perf_counter()
    try:
        if config.MOCK_LLM:
            completion = _mock_completion(body, agent, trace_id)
        else:
            completion = await _forward(body)
    except Exception as exc:  # noqa: BLE001
        events.add(
            sev="crit",
            who=agent.name,
            action="LLM 调用",
            msg=f"上游请求失败: {type(exc).__name__}",
            agent_id=agent.id,
            trace_id=trace_id,
            risk=50,
            latency_ms=0,
        )
        raise HTTPException(502, f"upstream error: {exc}") from exc

    latency_ms = int((time.perf_counter() - t0) * 1000)
    usage = completion.get("usage") or {}
    usage["total_tokens"] = usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0)
    cost = _estimate_cost(usage)

    resp_text = _extract_text(completion)
    r_risk, r_owasp, _ = detect.risk_on_response(resp_text)
    total = max(risk, r_risk)
    if total >= 70:
        sev = "crit"
    elif total >= 40:
        sev = "warn"
    else:
        sev = "info"

    events.add(
        sev=sev,
        who=agent.name,
        action="LLM 调用",
        msg=_summary(prompt),
        agent_id=agent.id,
        trace_id=trace_id,
        owasp=owasp or r_owasp,
        taint=bool(risk or r_risk),
        risk=total,
        cost=cost,
        latency_ms=latency_ms,
    )
    return completion
