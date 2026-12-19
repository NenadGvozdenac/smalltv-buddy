"""Turns the session files into what the screen should show: a small dict, the same for the same situation,
so a picture already stored on the screen can be reused."""

import os
import time

from buddy.store import LIMITS, SESSIONS, load
from buddy.weather import outfit, temperature

REACTION_SECS = 8
STALE = {"working": 60 * 60, "thinking": 15 * 60, "compacting": 15 * 60, "needs_you": 6 * 3600}
BUSY = ("working", "thinking", "compacting")
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LIMITS_OLD = 2 * 3600           # older than this and the numbers would mislead


def interrupted(rec):
    """Esc runs no hook, but it leaves a line in the transcript."""
    path = rec.get("transcript")
    try:
        if not path or os.path.getmtime(path) < rec["ts"]:
            return False
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 30_000))
            lines = f.read().decode("utf-8", "ignore").strip().splitlines()
    except OSError:
        return False
    for line in reversed(lines):
        if '"type":"user"' in line or '"type":"assistant"' in line:
            return '"text":"[Request interrupted by user' in line
    return False


def current_state(rec, now):
    state, age = rec.get("state", "idle"), now - rec.get("ts", 0)
    if state in STALE and (age > STALE[state] or interrupted(rec)):
        return "idle"
    return state


def limits(now):
    """{"5h": [percent, "15:50"], "7d": [percent, "Tue 13:00"]}, only what's known."""
    saved, out = load(LIMITS), {}
    if now - saved.get("ts", 0) > LIMITS_OLD:
        return out
    for label in ("5h", "7d"):
        w = saved.get(label)
        if not w:
            continue
        reset = w.get("reset")
        if not reset or reset <= now:           # this window has ended: a new one starts empty
            out[label] = [w["pct"] if not reset else 0, ""]
            continue
        t = time.localtime(reset + 30)          # (resets a second before the hour would read 15:59)
        at = time.strftime("%H:%M", t)
        out[label] = [w["pct"], at if label == "5h" else f"{DAYS[t.tm_wday]} {at}"]
    return out


def records():
    return [r for r in (load(p) for p in SESSIONS.glob("*.json")) if r.get("ts")]


def quiet_for(now):
    """Seconds since anything happened in Claude Code."""
    return now - max((r["ts"] for r in records()), default=0)


def build(now, cfg):
    """The view, or None when the screen should go back to its own clock."""
    live = [(current_state(r, now), r) for r in records()]
    state, rec = max(live, key=lambda sr: (sr[0] == "needs_you", sr[0] in BUSY, sr[1]["ts"]), default=("idle", {}))
    active = sum(s in BUSY or s == "needs_you" for s, _ in live)
    quiet = now - max((r["ts"] for _, r in live), default=0)

    view = {"scene": state, "project": rec.get("project", "")}
    react = rec.get("reaction") or {}
    if state in (*BUSY, "done") and now - react.get("ts", 0) < REACTION_SECS:
        view["scene"] = react["kind"]
    elif state == "working":
        view["tool"] = rec.get("tool", "other")
    elif state == "needs_you":
        view["ask"] = rec.get("ask", "approval")
    elif state == "done" and now - rec["ts"] < cfg["sleep_after_min"] * 60:
        view["minutes"] = int(rec.get("took", 0) // 60)
    elif state in ("done", "idle"):
        if cfg["clock_after_min"] and quiet > cfg["clock_after_min"] * 60:
            return None
        view = {"scene": "sleep", "project": ""}
    if active > 1:
        view["sessions"] = min(active, 5)
    view["limits"] = limits(now)
    temp = temperature(now, cfg)
    if temp is not None:
        view["temp"] = round(temp)
        if outfit(temp, cfg):
            view["wear"] = outfit(temp, cfg)
    return view
