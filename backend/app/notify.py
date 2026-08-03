"""通用通知：事件 → Webhook（飞书 / 通用 JSON）。

配置（环境变量）：
    GUARD_WEBHOOK_URL=...             必填（不设置则不发送）
    GUARD_WEBHOOK_TYPE=generic|feishu  默认 generic（feishu 输出交互卡片）
    GUARD_WEBHOOK_MIN_SEV=crit|warn|info 默认 crit
    GUARD_WEBHOOK_DEDUP_SECONDS=60    同 agent+owasp 去重窗口

行为：后台线程发送、fail-open（异常静默），不阻塞事件主流程。
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from typing import Optional

import httpx

WEBHOOK_URL = os.getenv("GUARD_WEBHOOK_URL", "")
WEBHOOK_TYPE = os.getenv("GUARD_WEBHOOK_TYPE", "generic")
MIN_SEV = os.getenv("GUARD_WEBHOOK_MIN_SEV", "crit")
_SEV_ORDER = {"info": 0, "warn": 1, "crit": 2}
_DEDUP_WINDOW = float(os.getenv("GUARD_WEBHOOK_DEDUP_SECONDS", "60"))
_lock = threading.Lock()
_last_sent: dict = {}


def configured() -> bool:
    return bool(WEBHOOK_URL)


def _should_send(sev: str) -> bool:
    return _SEV_ORDER.get(sev, 0) >= _SEV_ORDER.get(MIN_SEV, 2)


def _dedup_key(sev: str, who: str, owasp: Optional[str]) -> str:
    return hashlib.md5(f"{who}|{owasp}|{sev}".encode("utf-8")).hexdigest()


def _payload(
    sev: str,
    who: str,
    action: str,
    msg: str,
    agent_id: Optional[str] = None,
    owasp: Optional[str] = None,
    risk: Optional[int] = None,
    trace_id: Optional[str] = None,
) -> dict:
    title = f"[{sev.upper()}] {who} :: {action}"
    if owasp:
        title += f" [{owasp}]"
    lines = [msg or ""]
    if agent_id:
        lines.append(f"agent: {agent_id}")
    if risk is not None:
        lines.append(f"risk: {risk}")
    if trace_id:
        lines.append(f"trace: {trace_id}")
    text = "\n".join(lines)
    if WEBHOOK_TYPE == "feishu":
        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "red" if sev == "crit" else "orange",
                },
                "elements": [{"tag": "div", "text": {"tag": "lark_md", "content": text}}],
            },
        }
    return {"text": f"{title}\n{text}"}


def send(
    *,
    sev: str,
    who: str,
    action: str,
    msg: str,
    agent_id: Optional[str] = None,
    owasp: Optional[str] = None,
    risk: Optional[int] = None,
    trace_id: Optional[str] = None,
) -> bool:
    """同步发送；返回是否实际发出（未配置/低于级别/去重窗口内返回 False）。"""
    if not configured() or not _should_send(sev):
        return False
    key = _dedup_key(sev, who, owasp)
    now = time.time()
    with _lock:
        if now - _last_sent.get(key, 0) < _DEDUP_WINDOW:
            return False
        _last_sent[key] = now
    try:
        with httpx.Client(timeout=5) as client:
            r = client.post(
                WEBHOOK_URL,
                json=_payload(sev, who, action, msg, agent_id, owasp, risk, trace_id),
            )
            r.raise_for_status()
        return True
    except Exception:
        return False


def notify_async(**kw) -> None:
    """后台线程发送，不阻塞调用方（事件写入路径）。"""
    if not configured():
        return
    threading.Thread(target=send, kwargs=kw, daemon=True).start()