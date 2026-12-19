"""Usage limits, asked from Claude Code itself.

The status line (the documented source) belongs to the terminal, so in VS Code we start Claude Code for a moment and
ask it the same question its own usage panel asks (get_usage). No prompt is sent, so it uses no tokens, and this
program never touches the sign-in. The request isn't a documented API: if an update changes it, the bars show "--".
"""

import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from buddy.infra.store import LIMITS, STATE, log, save

ACTIVE_EVERY, QUIET_EVERY = 3 * 60, 15 * 60
WINDOWS = {"5h": "five_hour", "7d": "seven_day"}


def find_claude():
    """The newest Claude Code that came with the VS Code extension, else the one on PATH."""
    exe = "claude.exe" if os.name == "nt" else "claude"
    found = []
    for p in Path.home().glob(f".vscode*/extensions/anthropic.claude-code-*/resources/native-binary/{exe}"):
        m = re.search(r"claude-code-(\d+)\.(\d+)\.(\d+)", str(p))
        if m:
            found.append((tuple(map(int, m.groups())), str(p)))
    return max(found)[1] if found else shutil.which("claude")


def parse(rate_limits):
    out = {}
    for label, key in WINDOWS.items():
        w = rate_limits.get(key) or {}
        if w.get("utilization") is not None:
            reset = w.get("resets_at")
            out[label] = {"pct": round(w["utilization"]),
                          "reset": datetime.fromisoformat(reset.replace("Z", "+00:00")).timestamp() if reset else None}
    return out


def fetch(timeout=40, command=None):
    """{"5h": {"pct", "reset"}, "7d": {...}}. Raises OSError or ValueError when it can't be read."""
    command = command or [find_claude()]
    if not command[0]:
        raise OSError("Claude Code not found")
    STATE.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE" and not k.startswith("CLAUDE_CODE_")}
    # no settings (so none of the hooks, ours included), no MCP servers, nothing saved to the session history
    p = subprocess.Popen([*command, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                          "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                         cwd=str(STATE), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    try:
        for rid, req in (("init", {"subtype": "initialize"}),
                         ("usage", {"subtype": "get_usage", "skip_behaviors": True})):
            p.stdin.write((json.dumps({"type": "control_request", "request_id": rid, "request": req}) + "\n").encode())
        p.stdin.flush()
        for raw in p.stdout:
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            r = msg.get("response") or {}
            if msg.get("type") == "control_response" and r.get("request_id") == "usage":
                limits = parse((r.get("response") or {}).get("rate_limits") or {})
                if not limits:
                    raise ValueError(f"no limits in the answer: {r.get('error') or r.get('subtype')}")
                return limits
        raise OSError("Claude Code closed without an answer")
    finally:
        timer.cancel()
        try:
            p.stdin.close()
            p.wait(5)
        except (OSError, subprocess.TimeoutExpired):
            p.kill()
        p.stdout.close()


def keep_fresh(stopped, quiet_for, wanted):
    """Background loop: refreshes limits.json, often while Claude works, rarely while it's quiet, not at all while
    the screen shows something else."""
    last, problem = 0.0, ""
    while not stopped.wait(2):
        now = time.time()
        if not wanted() or now - last < (ACTIVE_EVERY if quiet_for(now) < 600 else QUIET_EVERY):
            continue
        last = now
        try:
            save(LIMITS, {"ts": now, **fetch()})
            problem = ""
        except (OSError, ValueError, KeyError, AttributeError) as e:
            if repr(e) != problem:              # (once, not every few minutes)
                problem = repr(e)
                log("usage not available:", problem)
