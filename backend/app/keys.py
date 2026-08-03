from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from . import events, state


@dataclass
class Agent:
    id: str
    name: str
    desc: str
    key: str


AGENTS: List[Agent] = [
    Agent("a1", "交易Agent", "支付/订单处理 · LLM 网关接入", "grk-a1-demo"),
    Agent("a2", "客服Agent", "知识库问答 · MCP 网关接入", "grk-a2-demo"),
    Agent("a3", "数据Agent", "ETL 分析 · SDK 接入", "grk-a3-demo"),
    Agent("cc1", "Claude Code", "IDE 会话 · Hook 接入", "grk-cc-demo"),
]


def find_by_key(key: str) -> Optional[Agent]:
    for a in AGENTS:
        if a.key == key:
            return a
    return None


def find(agent_id: str) -> Optional[Agent]:
    for a in AGENTS:
        if a.id == agent_id:
            return a
    return None


def set_paused(agent_id: str, paused: bool) -> bool:
    a = find(agent_id)
    if a is None:
        return False
    state.set_paused(agent_id, paused)
    return True


def list_agents() -> List[dict]:
    act = events.activity()
    return [
        {
            "id": a.id,
            "name": a.name,
            "desc": a.desc,
            "key": a.key,
            "paused": state.get_paused(a.id),
            "active": (act.get(a.id) or {}).get("events", 0) > 0,
            "events": (act.get(a.id) or {}).get("events", 0),
            "last_seen": (act.get(a.id) or {}).get("last_seen"),
        }
        for a in AGENTS
    ]
