from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from . import approvals, baseline, cc_policy, config, events, gateway, kb, keys, mcp_policy, memory, policy, policy_sandbox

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
        "sanitize_paths": cur.get("sanitize_paths") or [],
    }


class SandboxRequest(BaseModel):
    allow_tools: List[str]
    sensitive_paths: List[str]
    sanitize_paths: Optional[List[str]] = None
    risk_threshold: int = 60


@app.post("/api/policy/sandbox")
def run_sandbox(req: SandboxRequest) -> dict:
    evs = events.list_events(1000)
    return policy_sandbox.replay(
        evs, req.allow_tools, req.sensitive_paths, req.risk_threshold, req.sanitize_paths
    )


@app.get("/api/policy/sandbox/current")
def sandbox_current() -> dict:
    cur = policy.get_policy()
    return {
        "allow_tools": sorted(cur["allow_tools"]),
        "sensitive_paths": cur["sensitive_paths"],
        "sanitize_paths": cur.get("sanitize_paths") or [],
    }


@app.get("/api/policy")
def get_policy_ep() -> dict:
    return policy.get_policy()


class KbIngest(BaseModel):
    title: str
    source: str = ""
    trust: str = "unknown"
    text: str


@app.post("/api/kb/documents")
def kb_ingest(req: KbIngest) -> dict:
    doc_id = kb.ingest(req.title, req.source, req.trust, req.text)
    return {"ok": True, "doc_id": doc_id}


@app.get("/api/kb/documents")
def kb_list() -> dict:
    return {"items": kb.list_docs()}


class KbSearch(BaseModel):
    query: str
    k: int = 5
    min_trust: Optional[str] = None


@app.post("/api/kb/search")
def kb_search(req: KbSearch) -> dict:
    return {"items": kb.search(req.query, req.k, req.min_trust)}


@app.post("/api/analytics/run")
def analytics_run() -> dict:
    return baseline.run_analyzer()


@app.get("/api/analytics/status")
def analytics_status() -> dict:
    return {"enabled": True}


class ApprovalCreate(BaseModel):
    agent_id: str
    op: str
    target: str = ""
    rule: str = ""


@app.get("/api/approvals")
def approvals_list(status: Optional[str] = None) -> dict:
    return {"items": approvals.list_approvals(status)}


@app.post("/api/approvals")
def approvals_create(req: ApprovalCreate) -> dict:
    aid = approvals.create(req.agent_id, req.op, req.target, req.rule)
    return {"ok": True, "id": aid}


@app.post("/api/approvals/{approval_id}/decide")
def approvals_decide(approval_id: int, status: Optional[str] = None) -> dict:
    if not status:
        raise HTTPException(400, "status required (allow|deny)")
    if not approvals.decide(approval_id, status):
        raise HTTPException(404, "not found or already decided")
    return {"ok": True, "id": approval_id, "status": status}


@app.post("/api/policy/apply")
def apply_policy(req: SandboxRequest) -> dict:
    policy.set_policy(req.allow_tools, req.sensitive_paths, req.risk_threshold, req.sanitize_paths)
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


class MemoryWrite(BaseModel):
    agent_id: str
    source: str = "manual"
    trust: str = "unknown"
    content: str


class MemoryWipe(BaseModel):
    agent_id: Optional[str] = None
    memory_id: Optional[int] = None


@app.get("/api/memories")
def api_memories(agent_id: Optional[str] = None) -> dict:
    """记忆防护：列出记忆条目（来源/信任分级）。"""
    return {"items": memory.list_memories(agent_id)}


@app.post("/api/memories")
def api_memory_write(req: MemoryWrite) -> dict:
    """记忆防护：写入记忆（带来源元数据 + 信任分级）。"""
    mid = memory.write(req.agent_id, req.source, req.trust, req.content)
    events.add(
        sev="info",
        who=req.agent_id,
        action="记忆写入",
        msg=f"来源={req.source} 分级={req.trust} (id={mid})",
        agent_id=req.agent_id,
        trace_id=uuid.uuid4().hex[:12],
        owasp="OWASP-Agentic-06 · MEMORY",
        taint=req.trust == "low",
    )
    return {"ok": True, "id": mid}


@app.post("/api/memories/verify")
def api_memory_verify() -> dict:
    """记忆防护：完整性校验，检出被篡改条目并触发告警。"""
    bad = memory.verify()
    for b in bad:
        events.add(
            sev="crit",
            who=b["agent_id"],
            action="记忆篡改",
            msg=f"记忆完整性校验失败 id={b['id']} source={b['source']}",
            agent_id=b["agent_id"],
            trace_id=uuid.uuid4().hex[:12],
            owasp="OWASP-Agentic-06 · TAMPER",
            taint=True,
            risk=80,
        )
    return {"ok": True, "tampered": bad, "count": len(bad)}


@app.post("/api/memories/wipe")
def api_memory_wipe(req: MemoryWipe) -> dict:
    """记忆防护：擦除记忆（按 agent 或单条，处置记忆投毒）。"""
    n = memory.wipe(req.agent_id, req.memory_id)
    return {"ok": True, "deleted": n}