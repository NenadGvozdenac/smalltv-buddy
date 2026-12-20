"""Decides what the screen shows. Pure rules: everything it needs is passed in, so there is nothing to mock in tests.

The result is a small dict, the same for the same situation, so a picture already stored on the screen can be reused.
"""

import time

REACTION_SECS = 8
STALE = {"working": 60 * 60, "thinking": 15 * 60, "compacting": 15 * 60, "needs_you": 6 * 3600}
BUSY = ("working", "thinking", "compacting")
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LIMITS_OLD = 2 * 3600           # older than this and the numbers would mislead
WEATHER_OLD = 3 * 3600
MODES = ("normal", "gta")
COMPUTER = ("pc", "song")                       # these two take turns while the editor is closed and a song plays
QUIET = (*COMPUTER, "sleep")                    # these also show the time, so they change every minute


def current_state(session, now):
    state, age = session.get("state", "idle"), now - session.get("ts", 0)
    if state in STALE and (age > STALE[state] or session.get("interrupted")):
        return "idle"
    return state


def quiet_for(sessions, now):
    """Seconds since anything happened in Claude Code."""
    return now - max((s["ts"] for s in sessions), default=0)


def limits(reading, now):
    """{"5h": [percent, "15:50"], "7d": [percent, "Tue 13:00"]}, only what's known."""
    out = {}
    if now - reading.get("ts", 0) > LIMITS_OLD:
        return out
    for label in ("5h", "7d"):
        w = reading.get(label)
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


def temperature(reading, now, cfg):
    """Degrees Celsius, or None when no town is set or the last reading is too old."""
    if not cfg["city"] or reading.get("city") != cfg["city"] or now - reading.get("ts", 0) > WEATHER_OLD:
        return None
    return reading["temp"]


def outfit(temp, cfg):
    """Below freezing: a hat and a scarf. Warm: swimwear."""
    if temp is None:
        return None
    return "winter" if temp < cfg["cold_below"] else "summer" if temp >= cfg["warm_from"] else None


def steady(new, old):
    """The sensors, rounded, and only moving on a real change, or the screen would be redrawn for nothing."""
    out = {}
    for key in ("cpu", "gpu", "ram_temp"):
        if key in new:
            out[key] = old[key] if key in old and abs(new[key] - old[key]) < 1 else round(new[key])
    if "ram" in new:
        used, total = new["ram"]
        before = old.get("ram", [None])[0]
        out["ram"] = [before if before is not None and abs(used - before) < 1 else round(used), round(total)]
    if "net" in new:
        out["net"] = [was if was is not None and abs(now - was) < max(0.15, was * 0.1) else round(now, 1)
                      for now, was in zip(new["net"], old.get("net", (None, None)), strict=True)]
    return out


def take_turn(turn, now, playing, secs):
    """Whose turn it is while the editor is closed: ("pc" or "song", since when, was a song playing). turn: the last one, or
    None when the editor just closed. A song that starts gets its turn at once, and a full one."""
    scene, since, played = turn or ("pc", now, False)
    if playing != played:
        wanted = "song" if playing else "pc"
    elif playing and now - since >= secs:
        wanted = "pc" if scene == "song" else "song"
    else:
        wanted = scene
    return wanted, since if wanted == scene else now, playing


def build(now, cfg, sessions, usage, weather, pc=None, song=None):
    """The view, or None when the screen should go back to its own clock. pc: the steady sensors, while the editor is
    closed; then they're all it shows, unless it's the turn of the song that's playing."""
    temp, clock = temperature(weather, now, cfg), time.strftime("%H:%M", time.localtime(now))
    if pc is not None:
        view = {"scene": "pc", "time": clock, **pc}
        if song:
            view = {"scene": "song", "time": clock, **song, "at": int(song["at"]), "length": int(song["length"])}
        if cfg["mode"] in MODES[1:]:
            view["mode"] = cfg["mode"]
        return view
    live = [(current_state(s, now), s) for s in sessions]
    state, rec = max(live, key=lambda sr: (sr[0] == "needs_you", sr[0] in BUSY, sr[1]["ts"]), default=("idle", {}))
    active = sum(s in BUSY or s == "needs_you" for s, _ in live)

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
        if cfg["clock_after_min"] and quiet_for(sessions, now) > cfg["clock_after_min"] * 60:
            return None
        view = {"scene": "sleep", "project": "", "time": clock}
    if active > 1:
        view["sessions"] = min(active, 5)
    if cfg["mode"] in MODES[1:]:
        view["mode"] = cfg["mode"]
    view["limits"] = limits(usage, now)
    if outfit(temp, cfg):
        view["wear"] = outfit(temp, cfg)
    return view
