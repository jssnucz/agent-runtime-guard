from __future__ import annotations

import os
import sys
from unittest import mock

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from app import notify  # noqa: E402


class _FakeResp:
    def raise_for_status(self):
        pass


class _FakeClient:
    captured = {}

    def __init__(self, *a, **kw):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def post(self, url, **kw):
        _FakeClient.captured["url"] = url
        _FakeClient.captured["json"] = kw.get("json")
        _FakeClient.captured["headers"] = kw.get("headers")
        return _FakeResp()


def test_not_configured_noop() -> None:
    with mock.patch.object(notify, "WEBHOOK_URL", ""):
        assert notify.send(sev="crit", who="a", action="x", msg="m") is False
        assert notify.notify_async(sev="crit", who="a", action="x", msg="m") is None


def test_generic_payload() -> None:
    _FakeClient.captured.clear()
    with mock.patch.object(notify, "WEBHOOK_URL", "https://hook.example.com/g"), \
            mock.patch.object(notify, "WEBHOOK_TYPE", "generic"), \
            mock.patch.object(notify, "_last_sent", {}), \
            mock.patch("httpx.Client", _FakeClient):
        ok = notify.send(sev="crit", who="数据Agent", action="工具调用", msg="命中敏感路径",
                         agent_id="a3", owasp="OWASP-MCP-04", risk=80, trace_id="abc")
    assert ok is True
    body = _FakeClient.captured["json"]
    assert "[CRIT]" in body["text"] and "OWASP-MCP-04" in body["text"] and "trace: abc" in body["text"]


def test_feishu_card() -> None:
    _FakeClient.captured.clear()
    with mock.patch.object(notify, "WEBHOOK_URL", "https://open.feishu.cn/hook"), \
            mock.patch.object(notify, "WEBHOOK_TYPE", "feishu"), \
            mock.patch.object(notify, "MIN_SEV", "warn"), \
            mock.patch.object(notify, "_last_sent", {}), \
            mock.patch("httpx.Client", _FakeClient):
        ok = notify.send(sev="warn", who="b", action="y", msg="hello")
    assert ok is True
    body = _FakeClient.captured["json"]
    assert body["msg_type"] == "interactive"
    assert body["card"]["header"]["template"] == "orange"
    assert "hello" in body["card"]["elements"][0]["text"]["content"]


def test_min_sev_filter() -> None:
    _FakeClient.captured.clear()
    with mock.patch.object(notify, "WEBHOOK_URL", "https://hook.example.com/g"), \
            mock.patch.object(notify, "WEBHOOK_TYPE", "generic"), \
            mock.patch.object(notify, "MIN_SEV", "crit"), \
            mock.patch.object(notify, "_last_sent", {}), \
            mock.patch("httpx.Client", _FakeClient):
        assert notify.send(sev="info", who="c", action="z", msg="low") is False
        assert _FakeClient.captured == {}


def test_dedup_window() -> None:
    _FakeClient.captured.clear()
    with mock.patch.object(notify, "WEBHOOK_URL", "https://hook.example.com/g"), \
            mock.patch.object(notify, "WEBHOOK_TYPE", "generic"), \
            mock.patch.object(notify, "_last_sent", {}), \
            mock.patch.object(notify, "_DEDUP_WINDOW", 60), \
            mock.patch("httpx.Client", _FakeClient):
        assert notify.send(sev="crit", who="agent1", action="x", msg="m1", owasp="OWASP-1") is True
        assert notify.send(sev="crit", who="agent1", action="x", msg="m2", owasp="OWASP-1") is False
        assert notify.send(sev="crit", who="agent2", action="x", msg="m3", owasp="OWASP-1") is True


def main() -> int:
    test_not_configured_noop()
    test_generic_payload()
    test_feishu_card()
    test_min_sev_filter()
    test_dedup_window()
    print("PASS test_notify")
    return 0


if __name__ == "__main__":
    sys.exit(main())