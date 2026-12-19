"""The updater: one quiet background process that keeps the screen in step with Claude Code."""

import hashlib
import json
import socket
import threading
import time
import traceback

from buddy import usage, weather
from buddy.device import Device, discover
from buddy.store import CONFIG, DISABLED, PORT, config, load, log, save
from buddy.view import BUSY, build, quiet_for

HOLD = 4            # seconds a working picture stays, so quick tool changes don't flicker


def picture_name(view):
    from buddy.render import VERSION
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
    try:
        lock.bind(("127.0.0.1", PORT))
    except OSError:
        return                              # another updater is already running
    lock.listen(16)
    lock.setblocking(False)
    from buddy.render import render
    stopped = threading.Event()
    threading.Thread(target=usage.keep_fresh, args=(stopped, quiet_for), daemon=True).start()
    threading.Thread(target=weather.keep_fresh, args=(stopped,), daemon=True).start()
    dev, shown, since, fails = Device(config()["ip"]), "nothing yet", 0.0, 0
    log("updater started, screen at", dev.ip or "(searching)")
    while not stop_requested(lock):
        try:
            if not dev.ip or fails >= 3:
                found = discover()
                fails = 0
                if not found:
                    log("screen not found on this network, trying again in 2 minutes")
                    if pause(lock, 120):
                        break
                    continue
                if found != dev.ip:
                    dev.ip, shown = found, "nothing yet"
                    save(CONFIG, {**load(CONFIG), "ip": found})
                    log("screen found at", found)
            view = build(time.time(), config())
            both_busy = view and isinstance(shown, dict) and view["scene"] in BUSY and shown["scene"] in BUSY
            if view != shown and not (both_busy and time.time() - since < HOLD):
                t0 = time.time()
                if view is None:
                    dev.give_back()
                    log("quiet: back to the screen's own clock")
                else:
                    fresh = dev.show(picture_name(view), lambda: render(view))
                    log(json.dumps(view, ensure_ascii=False), "uploaded" if fresh else "reused",
                        f"in {time.time() - t0:.1f}s")
                shown, since = view, time.time()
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
        dev.give_back()
    except (OSError, ValueError, KeyError) as e:
        log("could not restore the screen's theme:", repr(e))
    log("updater stopped")
    lock.close()
