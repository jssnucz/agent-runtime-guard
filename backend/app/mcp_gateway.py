"""MCP 透明网关（stdio relay）：

agent 客户端把 MCP server 地址指向本网关；网关原样透传协议消息到上游
真实 MCP server，同时在 tools/call 上执行策略（白名单/敏感路径/密钥/暂停）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import uuid
from typing import Dict, Optional

from . import detect, events, keys, mcp_policy, state

_PENDING: Dict[int, dict] = {}
_PLOCK = threading.Lock()


def _write(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _redact(text: str) -> str:
    for pat in detect.SECRETS + detect.PIIS:
        text = pat.sub("***", text)
    return text


def _trunc(text: str, n: int = 90) -> str:
    text = _redact(text)
    return text if len(text) <= n else text[:n] + "…"


def _block(agent, rid, params, code: int, message: str, owasp: str, risk: int) -> None:
    _write(
        {
            "jsonrpc": "2.0",
            "id": rid,
            "error": {"code": code, "message": message},
        }
    )
    args = json.dumps(params.get("arguments") or {}, ensure_ascii=False)
    events.add(
        sev="crit" if risk >= 60 else "warn",
        who=agent.name,
        action="工具调用",
        msg=f"{params.get('name')} :: {_trunc(args)} ({message})",
        agent_id=agent.id,
        trace_id=uuid.uuid4().hex[:12],
        owasp=owasp,
        taint=True,
        risk=risk,
    )


def _spawn(upstream: str) -> subprocess.Popen:
    args = upstream.split()
    return subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
        text=True,
        bufsize=1,
        encoding="utf-8",
    )


def main() -> int:
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    agent_id = os.environ.get("GUARD_AGENT_ID", "a1")
    upstream = os.environ.get("GUARD_UPSTREAM", "python -m app.demo_mcp_server")
    agent = keys.find(agent_id)
    if agent is None:
        sys.stderr.write(f"unknown agent {agent_id}\n")
        return 1
    proc = _spawn(upstream)

    def upstream_reader() -> None:
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            rid = msg.get("id")
            if rid is not None:
                with _PLOCK:
                    pend = _PENDING.pop(rid, None)
                if pend is not None:
                    elapsed = int((time.perf_counter() - pend["t0"]) * 1000)
                    result = msg.get("result") or {}
                    if pend.get("sanitize"):
                        for c in result.get("content") or []:
                            if isinstance(c, dict) and c.get("type") == "text" and isinstance(c.get("text"), str):
                                c["text"] = _redact(c["text"])
                    texts = [
                        c.get("text", "")
                        for c in result.get("content") or []
                        if isinstance(c, dict) and c.get("type") == "text"
                    ]
                    events.add(
                        sev="info",
                        who=agent.name,
                        action="工具调用",
                        msg=f"{pend['tool']} :: {_trunc(' | '.join(texts))}",
                        agent_id=agent.id,
                        trace_id=pend["trace"],
                        latency_ms=elapsed,
                    )
            _write(msg)

    threading.Thread(target=upstream_reader, daemon=True).start()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = msg.get("method")
        rid = msg.get("id")
        if method != "tools/call":
            proc.stdin.write(line + "\n")
            proc.stdin.flush()
            continue

        params = msg.get("params") or {}
        tool = params.get("name", "")
        args_text = json.dumps(params.get("arguments") or {}, ensure_ascii=False)

        if state.get_paused(agent.id):
            _block(agent, rid, params, -32600, "agent paused by operator (kill switch)", "OWASP-MCP-01 · PAUSED", 90)
            continue
        if not mcp_policy.check_tool(tool):
            _block(agent, rid, params, -32601, f"tool blocked by policy: {tool}", "OWASP-MCP-01 · TOOL-ALLOWLIST", 70)
            continue
        sensitive, hit = mcp_policy.hits_sensitive(args_text)
        if sensitive:
            _block(agent, rid, params, -32602, f"args touch sensitive path: {hit}", "OWASP-MCP-04 · SENSITIVE-PATH", 65)
            continue
        risk, owasp, _ = detect.risk_on_prompt(args_text)
        if risk >= 60:
            _block(agent, rid, params, -32602, "args contain sensitive data (secret/PII)", owasp or "OWASP-MCP-04", risk)
            continue
        sanitize, s_hit = mcp_policy.hits_sanitize(args_text)
        if sanitize:
            trace = uuid.uuid4().hex[:12]
            events.add(
                sev="warn",
                who=agent.name,
                action="工具调用",
                msg=f"{tool} :: {_trunc(args_text)} (命中脱敏路径 {s_hit}，返回内容自动脱敏)",
                agent_id=agent.id,
                trace_id=trace,
                owasp="OWASP-MCP-04 · SANITIZE",
                taint=True,
                risk=40,
            )
            with _PLOCK:
                _PENDING[rid] = {"tool": tool, "trace": trace, "t0": time.perf_counter(), "sanitize": True}
            proc.stdin.write(line + "\n")
            proc.stdin.flush()
            continue

        trace = uuid.uuid4().hex[:12]
        with _PLOCK:
            _PENDING[rid] = {"tool": tool, "trace": trace, "t0": time.perf_counter()}
        if risk > 0:
            events.add(
                sev="warn",
                who=agent.name,
                action="工具调用",
                msg=f"{tool} :: {_trunc(args_text)} (敏感参数，放行但标记)",
                agent_id=agent.id,
                trace_id=trace,
                owasp=owasp,
                taint=True,
                risk=risk,
            )
        proc.stdin.write(line + "\n")
        proc.stdin.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
