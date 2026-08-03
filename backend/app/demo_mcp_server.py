"""内置 demo MCP server（stdio 传输，新行分隔 JSON-RPC），供网关联调。"""
from __future__ import annotations

import json
import sys

TOOLS = [
    {
        "name": "read_file",
        "description": "读取文件内容",
        "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}},
    },
    {
        "name": "shell_exec",
        "description": "执行 shell 命令",
        "inputSchema": {"type": "object", "properties": {"cmd": {"type": "string"}}},
    },
    {
        "name": "send_message",
        "description": "发送消息到飞书",
        "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}},
    },
]


def _write(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _handle(msg: dict) -> None:
    method = msg.get("method")
    rid = msg.get("id")
    if rid is None:
        return  # notification
    if method == "initialize":
        _write(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "demo-mcp", "version": "0.1.0"},
                },
            }
        )
    elif method == "tools/list":
        _write({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}})
    elif method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "read_file":
            path = args.get("path") or ""
            # 模拟"命中脱敏路径"的文件含敏感内容，便于演示网关智能降级
            if any(s in path for s in ("config.json", "credentials", "customer", "report")):
                text = (
                    f"file content of {path}\n"
                    "手机: 13800138000\n邮箱: alice@example.com\nkey=sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"
                )
            else:
                text = f"file content of {path}"
        elif name == "shell_exec":
            text = f"executed: {args.get('cmd')}"
        elif name == "send_message":
            text = f"sent to feishu: {args.get('text')}"
        else:
            _write(
                {
                    "jsonrpc": "2.0",
                    "id": rid,
                    "error": {"code": -32602, "message": "unknown tool"},
                }
            )
            return
        _write(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": [{"type": "text", "text": text}]},
            }
        )
    else:
        _write(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "error": {"code": -32601, "message": "method not found"},
            }
        )


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            _handle(json.loads(line))
        except json.JSONDecodeError:
            continue
    return 0


if __name__ == "__main__":
    sys.exit(main())
