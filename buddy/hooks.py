"""Claude Code side: each hook event updates one small file per session. Prints nothing, never fails loudly."""

import json
import re
import sys
import time
from pathlib import PureWindowsPath

from buddy.store import SESSIONS, load, save

SHELLS = ("Bash", "PowerShell")
TEST_RE = re.compile(r"\b(pytest|unittest|jest|vitest|phpunit|ctest|(npm|pnpm|yarn|bun)\s+(run\s+)?test"
                     r"|(go|cargo|dotnet|mvn|gradle)\s+test)\b")
GIT_RE = re.compile(r"\bgit\s+(?:-C\s+(?:\"[^\"]*\"|\S+)\s+)?(commit|push)\b|\bgh\s+pr\s+(?:create|merge)\b")


def category(tool):
    if tool in ("Edit", "MultiEdit", "Write", "NotebookEdit"):
        return "edit"
    if tool in SHELLS:
        return "run"
    if tool in ("Read", "Grep", "Glob", "ToolSearch"):
        return "read"
    if tool in ("WebFetch", "WebSearch") or "browser" in tool:
        return "web"
    if tool in ("Agent", "Task", "Workflow"):
        return "agent"
    return "other"


def reaction(ev, failed):
    if ev.get("tool_name") not in SHELLS or ev.get("is_interrupt"):
        return None
    if failed:
        return "error"
    cmd = str((ev.get("tool_input") or {}).get("command") or "")
    out = json.dumps(ev.get("tool_response") or "").lower()
    if TEST_RE.search(cmd):
        return None if re.search(r"\b[1-9]\d* (failed|failing|errors?)\b", out) else "passed"
    if GIT_RE.search(cmd) and not re.search(r"nothing to commit|fatal:|error:|rejected", out):
        return "party"
    return None


def apply(rec, ev, now):
    """The session's new record after this event, or None when nothing changes."""
    kind, tool = ev.get("hook_event_name", ""), ev.get("tool_name", "")
    rec = dict(rec)
    state = rec.get("state")
    sub = bool(ev.get("agent_id"))
    if sub and state == "done":             # a background agent carrying on after the turn ended
        return None
    if kind == "SessionStart":
        if ev.get("source") == "compact" and state == "compacting":
            state = "thinking"
        else:
            state = "idle"
    elif kind == "UserPromptSubmit":
        state = "thinking"
        rec["turn_start"] = now
        rec.pop("reaction", None)
    elif kind == "PreToolUse":
        if sub and state == "needs_you":    # another agent is still waiting for you
            return None
        if tool in ("AskUserQuestion", "ExitPlanMode"):
            state, rec["ask"] = "needs_you", "question" if tool == "AskUserQuestion" else "plan"
        else:
            state, rec["tool"] = "working", category(tool)
    elif kind == "PermissionRequest":
        if tool in ("AskUserQuestion", "ExitPlanMode") and state == "needs_you":
            return None
        state, rec["ask"] = "needs_you", "approval"
    elif kind == "Notification":
        if ev.get("notification_type") != "permission_prompt" or state == "needs_you":
            return None
        state, rec["ask"] = "needs_you", "approval"
    elif kind in ("PostToolUse", "PostToolUseFailure"):
        react = reaction(ev, kind == "PostToolUseFailure")
        if react:
            rec["reaction"] = {"kind": react, "ts": now}
        if state == "needs_you":            # answered
            state = "thinking"
    elif kind == "PreCompact":
        state = "compacting"
    elif kind in ("Stop", "StopFailure"):
        state = "done"
        rec["took"] = now - rec.pop("turn_start", now)
    else:
        return None
    if ev.get("cwd") and (not rec.get("project") or kind in ("SessionStart", "UserPromptSubmit")):
        rec["project"] = PureWindowsPath(ev["cwd"]).name
    if ev.get("transcript_path"):
        rec["transcript"] = ev["transcript_path"]
    rec["state"], rec["ts"] = state, now
    return rec


def hook():
    ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    sid = "".join(c for c in str(ev.get("session_id") or "") if c.isalnum() or c in "-_")[:64]
    if not sid:
        return
    path = SESSIONS / f"{sid}.json"
    if ev.get("hook_event_name") == "SessionEnd":
        path.unlink(missing_ok=True)
        return
    rec = apply(load(path), ev, time.time())
    if rec:
        save(path, rec)
    if ev.get("hook_event_name") in ("SessionStart", "UserPromptSubmit"):
        from buddy.process import ensure_running
        ensure_running()
