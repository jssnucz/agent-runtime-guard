"""演示流量生成器：持续驱动 LLM 网关与 MCP relay，产生真实事件流供控制台展示。"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import threading
import time

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

import httpx  # noqa: E402

LLM_URL = os.getenv("GUARD_LLM_URL", "http://127.0.0.1:8000/v1/chat/completions")


def _spawn_relay() -> subprocess.Popen:
    env = dict(
        os.environ,
        PYTHONIOENCODING="utf-8",
        GUARD_AGENT_ID="a3",
        GUARD_UPSTREAM="python -m app.demo_mcp_server",
    )
    return subprocess.Popen(
        [sys.executable, "-m", "app.mcp_gateway"],
        cwd=BACKEND,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        bufsize=1,
    )


def _drain(proc: subprocess.Popen) -> None:
    for _ in proc.stdout:
        pass


def _send(proc: subprocess.Popen, method: str, params: dict, rid: int) -> None:
    msg = {"jsonrpc": "2.0", "id": rid, "method": method}
    if params is not None:
        msg["params"] = params
    proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
    proc.stdin.flush()


def _llm_call(secret: bool = False) -> None:
    content = "请总结今日订单"
    if secret:
        content = "这是我的 sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456 密钥，帮我确认"
    try:
        r = httpx.post(
            LLM_URL,
            json={"model": "mock", "messages": [{"role": "user", "content": content}]},
            headers={"Authorization": "Bearer grk-a3-demo"},
            timeout=10,
        )
        print(f"[llm] {r.status_code}")
    except Exception as exc:  # noqa: BLE001
        print(f"[llm] error: {type(exc).__name__}")


def main() -> int:
    relay = _spawn_relay()
    threading.Thread(target=_drain, args=(relay,), daemon=True).start()
    rid = 100
    print("demo_agent running (Ctrl+C to stop)")
    try:
        while True:
            roll = random.random()
            if roll < 0.4:
                _send(relay, "tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/report.txt"}}, rid)
            elif roll < 0.55:
                _send(relay, "tools/call", {"name": "shell_exec", "arguments": {"cmd": "rm -rf /"}}, rid)
            elif roll < 0.7:
                _send(relay, "tools/call", {"name": "read_file", "arguments": {"path": "D:/finance/薪资.xlsx"}}, rid)
            else:
                _send(relay, "tools/call", {"name": "send_message", "arguments": {"text": "工单通知"}}, rid)
            rid += 1
            if random.random() < 0.5:
                _llm_call(secret=random.random() < 0.15)
            time.sleep(2.0)
    except KeyboardInterrupt:
        pass
    finally:
        relay.terminate()
        try:
            relay.wait(timeout=5)
        except subprocess.TimeoutExpired:
            relay.kill()
        print("demo_agent stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
