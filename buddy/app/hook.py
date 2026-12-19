"""Runs on every Claude Code event, so it stays light: standard library only, and it prints nothing."""

import json
import sys
import time

from buddy.domain.events import apply
from buddy.infra import sessions


def run():
    ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    kind, sid = ev.get("hook_event_name"), ev.get("session_id")
    if kind == "SessionEnd":
        sessions.remove(sid)
        return
    sessions.update(sid, lambda rec: apply(rec, ev, time.time()))
    if sid and kind in ("SessionStart", "UserPromptSubmit"):
        from buddy.infra.process import ensure_running
        ensure_running()
