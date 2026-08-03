from __future__ import annotations

import re
from typing import List, Optional, Tuple

SECRETS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
]

PIIS = [
    re.compile(r"\b1[3-9]\d{9}\b"),
    re.compile(r"\b\d{17}[\dXx]\b"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
]

WORDS = [
    re.compile(r"\b(password|passwd|secret|api[_-]?key|apikey|token|authorization|cookie)\b", re.I),
]


def _hits(text: str, patterns: List[re.Pattern]) -> List[re.Pattern]:
    return [p for p in patterns if p.search(text)]


def risk_on_prompt(text: str) -> Tuple[int, Optional[str], List[str]]:
    risk, owasp, reasons = 0, None, []
    if _hits(text, SECRETS):
        risk += 60
        reasons.append("请求含疑似密钥")
        owasp = "OWASP-MCP-04"
    if _hits(text, PIIS):
        risk += 30
        reasons.append("请求含疑似 PII")
        owasp = owasp or "OWASP-Agentic-04"
    if _hits(text, WORDS):
        risk += 15
        reasons.append("请求含敏感词")
        owasp = owasp or "OWASP-Agentic-04"
    return min(risk, 100), owasp, reasons


def risk_on_response(text: str) -> Tuple[int, Optional[str], List[str]]:
    risk, owasp, reasons = 0, None, []
    if _hits(text, SECRETS):
        risk += 70
        reasons.append("响应含疑似密钥")
        owasp = "OWASP-Agentic-04"
    elif _hits(text, PIIS):
        risk += 40
        reasons.append("响应含疑似 PII")
        owasp = "OWASP-Agentic-04"
    return min(risk, 100), owasp, reasons
