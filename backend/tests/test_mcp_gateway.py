from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)

from app import events, state  # noqa: E402

RESULTS = []


def spawn_relay(agent_id: str = "a3", db: str = "") -> subprocess.Popen:
    env = dict(
        os.environ,
        PYTHONIOENCODING="utf-8",
        GUARD_AGENT_ID=agent_id,
        GUARD_UPSTREAM="python -m app.demo_mcp_server",
    )
    if db:
        env["GUARD_DB"] = db
    return subprocess.Popen(
        [sys.executable, "-m", "app.mcp_gateway"],
        cwd=BACKEND,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
    )


class Client:
    def __init__(self, proc: subprocess.Popen):
        self.proc = proc
        self.q = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            line = line.strip()
            if line:
                self.q.put(line)

    def call(self, method: str, params: dict = None, rid: int = 1) -> dict:
        msg = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        deadline = time.time() + 5
        while time.time() < deadline:
            try:
                raw = self.q.get(timeout=0.5)
            except queue.Empty:
                continue
            resp = json.loads(raw)
            if resp.get("id") == rid:
                return resp
        return {"error": {"message": "timeout"}}


def check(name: str, cond: bool, detail: str = "") -> None:
    RESULTS.append((name, cond, detail))
    print(("PASS" if cond else "FAIL"), name, detail)


def main() -> int:
    tmp = os.path.join(tempfile.gettempdir(), "guard_test_mcp.db")
    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    state.DB = tmp
    events.DB = tmp

    proc = spawn_relay("a3", tmp)
    c = Client(proc)

    r = c.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}, rid=1)
    check("initialize 透传", "result" in r and r.get("result", {}).get("serverInfo", {}).get("name") == "demo-mcp")

    r = c.call("tools/list", rid=2)
    tools = r.get("result", {}).get("tools", [])
    check("tools/list 透传", len(tools) == 3, f"got {len(tools)} tools")

    r = c.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/report.txt"}}, rid=3)
    check("read_file 放行", "result" in r, str(r)[:80])

    r = c.call("tools/call", {"name": "shell_exec", "arguments": {"cmd": "rm -rf /"}}, rid=4)
    check("shell_exec 白名单拦截", "error" in r and "blocked by policy" in r["error"]["message"], str(r)[:100])

    r = c.call("tools/call", {"name": "read_file", "arguments": {"path": "D:/finance/薪资.xlsx"}}, rid=5)
    check("敏感路径拦截", "error" in r and "sensitive path" in r["error"]["message"], str(r)[:100])

    r = c.call("tools/call", {"name": "send_message", "arguments": {"text": "key=sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"}}, rid=6)
    check("密钥参数拦截", "error" in r and "sensitive data" in r["error"]["message"], str(r)[:100])

    r = c.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/config.json"}}, rid=9)
    txt = ""
    if "result" in r:
        txt = "".join(x.get("text", "") for x in r["result"].get("content", []) if x.get("type") == "text")
    check("脱敏路径放行", "result" in r, f"len={len(txt)}")
    check("返回内容已脱敏", "13800138000" not in txt and "sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456" not in txt and "***" in txt, txt[:80])

    r = c.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/plain.txt"}}, rid=10)
    txt2 = ""
    if "result" in r:
        txt2 = "".join(x.get("text", "") for x in r["result"].get("content", []) if x.get("type") == "text")
    check("普通文件无脱敏", "result" in r and "***" not in txt2, txt2[:80])

    proc.terminate()
    proc.wait(timeout=5)

    state.set_paused("a3", True)
    p2 = spawn_relay("a3", tmp)
    c2 = Client(p2)
    r = c2.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/a.txt"}}, rid=7)
    check("暂停 Agent 拦截", "error" in r and "paused" in r["error"]["message"], str(r)[:100])
    p2.terminate()
    p2.wait(timeout=5)

    state.set_paused("a3", False)
    p3 = spawn_relay("a3", tmp)
    c3 = Client(p3)
    r = c3.call("tools/call", {"name": "read_file", "arguments": {"path": "C:/tmp/b.txt"}}, rid=8)
    check("恢复后放行", "result" in r, str(r)[:100])
    p3.terminate()
    p3.wait(timeout=5)

    for f in (tmp, tmp + "-wal", tmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    fails = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(fails)}/{len(RESULTS)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
