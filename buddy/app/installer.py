"""Connects Claude Code to the SmallTV (or disconnects it).

  python install.py --dry-run      show what would change, change nothing
  python install.py                add the hooks to ~/.claude/settings.json (a backup is made first)
  python install.py --uninstall    remove them and give the screen back

Only hook entries that run this smalltv.py are ever added, replaced or removed.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

from buddy.infra import autostart, process, store

SETTINGS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "settings.json"
MARK = "smalltv.py"
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PermissionRequest", "PostToolUse", "PostToolUseFailure",
          "Notification", "PreCompact", "Stop", "StopFailure", "SessionEnd")


def command():
    # -S skips what hooks don't need, so Python starts faster
    return f'"{Path(sys.executable).as_posix()}" -S "{store.ENTRY.as_posix()}" hook'


def without_ours(cfg):
    hooks = {}
    for event, groups in (cfg.get("hooks") or {}).items():
        kept = []
        for g in groups:
            mine = [h for h in g.get("hooks", []) if MARK in h.get("command", "")]
            rest = [h for h in g.get("hooks", []) if h not in mine]
            if rest or not mine:
                kept.append({**g, "hooks": rest} if mine else g)
        if kept:
            hooks[event] = kept
    out = {k: v for k, v in cfg.items() if k != "hooks"}
    return {**out, "hooks": hooks} if hooks else out


def with_ours(cfg):
    cfg = without_ours(cfg)
    hooks = {k: list(v) for k, v in cfg.get("hooks", {}).items()}
    for event in EVENTS:
        hooks.setdefault(event, []).append({"hooks": [{"type": "command", "command": command(), "timeout": 5}]})
    return {**cfg, "hooks": hooks}


def main(args):
    try:
        old = json.loads(SETTINGS.read_text(encoding="utf-8-sig")) if SETTINGS.exists() else {}
    except ValueError as e:
        print(f"{SETTINGS} is not valid JSON ({e}). Nothing was changed.")
        return 1
    remove = "--uninstall" in args
    new = without_ours(old) if remove else with_ours(old)
    if "--dry-run" in args:
        print(json.dumps(new, indent=2, ensure_ascii=False))
        return 0
    if new != old:
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        if SETTINGS.exists():
            backup = SETTINGS.with_name(f"settings.json.bak-smalltv-{time.strftime('%Y%m%d-%H%M%S')}")
            shutil.copy2(SETTINGS, backup)
            print("backup:", backup)
        tmp = SETTINGS.with_suffix(".smalltv-tmp")
        tmp.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, SETTINGS)
    if remove:
        process.stop()
        if autostart.supported():
            autostart.turn(False)
        print("Removed.")
    else:
        store.DISABLED.unlink(missing_ok=True)
        process.ensure_running()
        print("Connected. It applies to new Claude Code sessions.")
    return 0

