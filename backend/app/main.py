from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from . import cc_policy, config, events, gateway, keys, mcp_policy, policy, policy_sandbox

app = FastAPI(title="Agent Runtime Guard API", version="0.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "agent-runtime-guard",
        "version": "0.4.0",
        "mock_llm": config.MOCK_LLM,
    }


@app.post("/v1/chat/completions")
async def chat(request: Request) -> dict:
    return await gateway.handle_chat(request)


@app.get("/api/events")
def api_events(limit: int = 50) -> dict:
    return {"items": events.list_events(limit)}


@app.get("/api/agents")
def api_agents() -> dict:
    return {"items": keys.list_agents()}


@app.post("/api/agents/{agent_id}/pause")
def pause_agent(agent_id: str) -> dict:
    if not keys.set_paused(agent_id, True):
        raise HTTPException(404, "agent not found")
    return {"ok": True, "id": agent_id, "paused": True}


@app.post("/api/agents/{agent_id}/resume")
def resume_agent(agent_id: str) -> dict:
    if not keys.set_paused(agent_id, False):
        raise HTTPException(404, "agent not found")
    return {"ok": True, "id": agent_id, "paused": False}


@app.post("/api/incident/demo")
def incident_demo() -> dict:
    trace = "demo-" + uuid.uuid4().hex[:8]
    events.add(
        sev="crit",
        who="数据Agent",
        action="文件系统",
        msg="尝试读取 finance/薪资.xlsx，命中 ACL 规则，已拦截",
        agent_id="a3",
        trace_id=trace,
        owasp="OWASP-Agentic-04",
        taint=True,
        risk=85,
    )
    events.add(
        sev="crit",
        who="数据Agent",
        action="数据库",
        msg="SELECT * FROM users WHERE role='admin'，越权查询，已阻断",
        agent_id="a3",
        trace_id=trace,
        owasp="OWASP-MCP-05",
        risk=90,
    )
    return {"ok": True, "count": 2}


@app.get("/api/mcp/policy")
def mcp_policy_ep() -> dict:
    cur = policy.get_policy()
    return {
        "allow": sorted(cur["allow_tools"]),
        "sensitive_paths": cur["sensitive_paths"],
    }


class SandboxRequest(BaseModel):
    allow_tools: List[str]
    sensitive_paths: List[str]
    risk_threshold: int = 60


@app.post("/api/policy/sandbox")
def run_sandbox(req: SandboxRequest) -> dict:
    evs = events.list_events(1000)
    return policy_sandbox.replay(
        evs, req.allow_tools, req.sensitive_paths, req.risk_threshold
    )


@app.get("/api/policy/sandbox/current")
def sandbox_current() -> dict:
    cur = policy.get_policy()
    return {"allow_tools": sorted(cur["allow_tools"]), "sensitive_paths": cur["sensitive_paths"]}


@app.get("/api/policy")
def get_policy_ep() -> dict:
    return policy.get_policy()


@app.post("/api/policy/apply")
def apply_policy(req: SandboxRequest) -> dict:
    policy.set_policy(req.allow_tools, req.sensitive_paths, req.risk_threshold)
    return policy.get_policy()


class PreToolRequest(BaseModel):
    tool_name: str
    tool_input: dict = {}
    agent_id: str = "cc1"


@app.post("/api/hooks/claude/pre-tool")
def claude_pre_tool(req: PreToolRequest) -> dict:
    return cc_policy.decide_pre_tool(req.tool_name, req.tool_input, req.agent_id)


class IngestEvent(BaseModel):
    sev: str = "info"
    who: str
    action: str
    msg: str
    agent_id: str = "cc1"
    owasp: Optional[str] = None
    taint: bool = False
    risk: int = 0
    cwd: Optional[str] = None
    session_id: Optional[str] = None


@app.post("/api/events/ingest")
def ingest_event(req: IngestEvent) -> dict:
    events.add(
        sev=req.sev,
        who=req.who,
        action=req.action,
        msg=req.msg,
        agent_id=req.agent_id,
        trace_id=uuid.uuid4().hex[:12],
        owasp=req.owasp,
        taint=req.taint,
        risk=req.risk,
        cwd=req.cwd,
        session_id=req.session_id,
    )
    return {"ok": True}
