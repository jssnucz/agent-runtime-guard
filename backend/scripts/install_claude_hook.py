"""把 Claude Code hooks 安装到 ~/.claude/settings.json（带备份，可卸载）。"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Install Agent Runtime Guard hooks into Claude Code")
    parser.add_argument("--uninstall", action="store_true", help="remove installed hooks")
    args = parser.parse_args()

    settings = Path.home() / ".claude" / "settings.json"
    script = Path(__file__).resolve().with_name("claude_hook.py")
    cmd = f'"{sys.executable}" "{script}"'

    data = {}
    if settings.exists():
        try:
            data = json.loads(settings.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            bak = settings.with_name(f"settings.json.bak-{int(time.time())}")
            shutil.copy(settings, bak)
            print(f"invalid JSON, backed up to {bak}")
            data = {}

    hooks = data.get("hooks", {})

    if args.uninstall:
        removed = []
        for ev in ("SessionStart", "PreToolUse", "PostToolUse", "Stop", "SessionEnd", "UserPromptSubmit"):
            entries = hooks.get(ev) or []
            kept = [e for e in entries if cmd not in json.dumps(e, ensure_ascii=False)]
            if len(kept) != len(entries):
                removed.append(ev)
            if kept:
                hooks[ev] = kept
            else:
                hooks.pop(ev, None)
        data["hooks"] = hooks
        settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"uninstalled from {settings}: {removed or 'nothing'}")
        return 0

    entries = {
        "SessionStart": [{"hooks": [{"type": "command", "command": cmd}]}],
        "PreToolUse": [{"hooks": [{"type": "command", "command": cmd}]}],
        "PostToolUse": [{"hooks": [{"type": "command", "command": cmd}]}],
        "Stop": [{"hooks": [{"type": "command", "command": cmd}]}],
        "SessionEnd": [{"hooks": [{"type": "command", "command": cmd}]}],
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": cmd}]}],
    }
    for ev, e in entries.items():
        hooks[ev] = e
    data["hooks"] = hooks
    settings.parent.mkdir(parents=True, exist_ok=True)
    if settings.exists():
        bak = settings.with_name(f"settings.json.bak-{int(time.time())}")
        shutil.copy(settings, bak)
        print(f"backed up to {bak}")
    settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"installed hooks to {settings}")
    print(f"command: {cmd}")
    print("uninstall: python scripts/install_claude_hook.py --uninstall")
    return 0


if __name__ == "__main__":
    sys.exit(main())
