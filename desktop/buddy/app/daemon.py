"""The updater: one quiet background process that keeps the screen in step with Claude Code."""

import hashlib
import json
import os
import socket
import threading
import time
import traceback

from buddy.domain.view import BUSY, COMPUTER, QUIET, build, quiet_for, steady, take_turn
from buddy.infra import computer, hardware_monitor, leaving, music, sessions, usage, weather
from buddy.infra.screen import Screen, discover
from buddy.infra.store import CONFIG, DISABLED, LIMITS, PORT, WEATHER, config, load, log, save

HOLD = 4            # seconds a working picture stays, so quick tool changes don't flicker
MIN_AWAY = 30       # seconds; the screen's clock must not come up between two signs of life
LEAVING = 15        # seconds to keep the screen's clock up once the computer said it's going
LOOK_EVERY = 1      # seconds between looks at the running programs and the sensors


def picture_name(view):
    from buddy.ui.render import VERSION
    key = json.dumps([VERSION, view], sort_keys=True, ensure_ascii=False)
    return f"bd_{hashlib.sha1(key.encode('utf-8')).hexdigest()[:12]}.gif"


def stop_requested(lock):
    while True:
        try:
            conn, _ = lock.accept()
        except BlockingIOError:
            return DISABLED.exists()
        with conn:
            conn.settimeout(0.3)
            try:
                if conn.recv(8) == b"stop":
                    return True
            except OSError:
                pass


def pause(lock, secs):
    """Wait, still listening. True if asked to stop."""
    end = time.time() + secs
    while time.time() < end:
        if stop_requested(lock):
            return True
        time.sleep(0.4)
    return False


def daemon():
    lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":                   # (on Windows this would let two updaters share the port)
        lock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        lock.bind(("127.0.0.1", PORT))
    except OSError:
        return                              # another updater is already running
    lock.listen(16)
    lock.setblocking(False)
    from buddy.ui.render import render
    stopped, now_showing = threading.Event(), {"buddy": True}
    quiet = lambda now: quiet_for(sessions.read_all(), now)     # noqa: E731
    threading.Thread(target=usage.keep_fresh, args=(stopped, quiet, lambda: now_showing["buddy"]), daemon=True).start()
    threading.Thread(target=weather.keep_fresh, args=(stopped,), daemon=True).start()
    threading.Thread(target=hardware_monitor.keep_fresh, args=(stopped, lambda: not now_showing["buddy"]), daemon=True).start()
    threading.Thread(target=music.keep_fresh, args=(stopped, lambda: config()["spotify"], lambda: not now_showing["buddy"]),
                     daemon=True).start()
    screen, shown, since, fails = Screen(config()["ip"]), "nothing yet", 0.0, 0
    looked, pc, turn = 0.0, None, None
    gone, settled = threading.Event(), threading.Event()

    def leave():
        """At once, whatever the loop below is doing; it does the same when it gets there, in case it was sending a picture."""
        gone.set()
        try:
            screen.clock()
        except OSError:
            pass                                    # the screen's own countdown is still there
        settled.wait(3)                             # (Windows allows five seconds, then ends us)
    threading.Thread(target=leaving.watch, args=(leave,), daemon=True).start()
    log("updater started, screen at", screen.ip or "(searching)")
    while not stop_requested(lock):
        try:
            if not screen.ip or fails >= 3:
                found = discover()
                fails = 0
                if not found:
                    log("screen not found on this network, trying again in 2 minutes")
                    if pause(lock, 120):
                        break
                    continue
                if found != screen.ip:
                    screen.ip, shown = found, "nothing yet"
                    save(CONFIG, {**load(CONFIG), "ip": found})
                    log("screen found at", found)
            if gone.is_set():
                screen.clock()
                settled.set()
                shown = "its own clock"
                log("the computer is shutting down or going to sleep: the screen shows its own clock")
                stop = pause(lock, LEAVING)         # usually that's the end; otherwise it woke up, or stayed after all
                gone.clear()
                settled.clear()
                screen.leaving = False
                if stop:
                    break
                continue
            now, cfg = time.time(), config()
            screen.away, screen.dim = max(MIN_AWAY, int(cfg["away_sec"])), int(cfg["clock_brightness"])
            if now - looked >= LOOK_EVERY:
                looked = now
                now_showing["buddy"] = not cfg["pc_stats"] or computer.editor_open(cfg["editors"])
                pc = None if now_showing["buddy"] else steady(computer.sensors(), pc or {})
            song = music.latest() if cfg["spotify"] and pc is not None else None
            turn = None if pc is None else take_turn(turn, now, song is not None, max(1, cfg["swap_sec"]))
            song = song if turn and turn[0] == "song" else None
            view = build(now, cfg, sessions.read_all(), load(LIMITS), load(WEATHER), pc, song)
            hold = 0
            if view and isinstance(shown, dict):
                both = {view["scene"], shown["scene"]}
                if both <= set(BUSY):
                    hold = HOLD
                elif len(both) == 1 and both <= set(COMPUTER):
                    hold = cfg["pc_every_sec"]
            if view != shown and now - since >= hold:
                t0 = time.time()
                if view is None:
                    screen.give_back()
                    log("quiet: back to the screen's own clock")
                elif view["scene"] in QUIET:
                    screen.show_live(render(view, music.cover(view.get("cover"))))
                    if not (isinstance(shown, dict) and (shown["scene"] == view["scene"] or both <= set(COMPUTER))):
                        log(json.dumps(view, ensure_ascii=False), f"in {time.time() - t0:.1f}s, then kept up to date")
                else:
                    fresh = screen.show(picture_name(view), lambda view=view: render(view))
                    log(json.dumps(view, ensure_ascii=False), "uploaded" if fresh else "reused",
                        f"in {time.time() - t0:.1f}s")
                shown, since = view, t0 if view and view["scene"] in COMPUTER else time.time()
            elif isinstance(shown, dict):
                screen.stay()
            fails = 0
        except (OSError, ValueError, KeyError) as e:
            fails, shown = fails + 1, "nothing yet"
            log("screen problem:", repr(e))
            if pause(lock, 5):
                break
        except Exception:
            log("updater error:\n" + traceback.format_exc())
            if pause(lock, 30):
                break
        time.sleep(0.4)
    stopped.set()
    try:
        screen.give_back()
    except (OSError, ValueError, KeyError) as e:
        log("could not restore the screen's theme:", repr(e))
    log("updater stopped")
    lock.close()
