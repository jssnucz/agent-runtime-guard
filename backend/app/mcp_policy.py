from __future__ import annotations

from typing import Tuple

from . import policy


def get_allow_tools():
    return list(policy.get_policy().get("allow_tools") or [])


def get_sensitive_paths():
    return list(policy.get_policy().get("sensitive_paths") or [])


def get_sanitize_paths():
    """智能降级路径：命中放行但返回内容脱敏。"""
    return list(policy.get_policy().get("sanitize_paths") or [])


def check_tool(name: str) -> bool:
    return name in get_allow_tools()


def hits_sensitive(text: str) -> Tuple[bool, str]:
    for s in get_sensitive_paths():
        if s in text:
            return True, s
    return False, ""


def hits_sanitize(text: str) -> Tuple[bool, str]:
    for s in get_sanitize_paths():
        if s in text:
            return True, s
    return False, ""
