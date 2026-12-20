"""Paths and small file helpers. Standard library only: hooks import this on every event."""

import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / "smalltv.py"

# Outside the project folder on purpose: it changes constantly and the project lives in OneDrive.
_default = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / "smalltv-buddy"
STATE = Path(os.environ.get("SMALLTV_DIR") or _default)
SESSIONS = STATE / "sessions"
LIMITS = STATE / "limits.json"
WEATHER = STATE / "weather.json"
CONFIG = STATE / "config.json"
ORIGINAL = STATE / "original.json"      # the screen's own theme settings, to give back later
LRU = STATE / "on_device.json"
DISABLED = STATE / "disabled"
LOG = STATE / "daemon.log"
PORT = int(os.environ.get("SMALLTV_PORT", "47923"))     # localhost only: one updater per computer

DEFAULTS = {
    "ip": "",
    "pc_stats": True,           # editor closed: show this computer's temperatures instead of the robot
    "away_sec": 120,            # without a sign of life from the computer, the screen shows its own clock and weather
    "spotify": True,            # in turn with those, the song Spotify is playing
    "swap_sec": 30,             # how long each of the two stays
    "pc_every_sec": 4,          # how often those numbers may change; every change wears the screen's memory a little
    "clock_brightness": 15,     # percent, for that clock after a shutdown
    "monitor_url": "http://127.0.0.1:8085/data.json",   # LibreHardwareMonitor's web server, for the memory's temperature
    "editors": ["Code.exe"],    # the programs that bring the robot out
    "mode": "normal",           # how it looks: "normal" or "gta"
    "city": None,               # for the robot's clothes; set with: python smalltv.py city Belgrade
    "cold_below": 0,            # degrees Celsius: colder than this, the robot wears a hat and a scarf
    "warm_from": 25,            # this warm or more: swimwear
    "sleep_after_min": 3,       # finished this long ago: the robot falls asleep (usage stays visible)
    "clock_after_min": 0,       # quiet this long: the screen goes back to its own clock (0 = never)
}


def load(path):
    for _ in range(5):
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except PermissionError:             # being replaced by another process right now
            time.sleep(0.01)
        except (OSError, ValueError):
            break
    return {}


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    for _ in range(40):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:             # Windows refuses while a reader has it open
            time.sleep(0.01)
    tmp.unlink(missing_ok=True)


def config():
    return {**DEFAULTS, **load(CONFIG)}


def log(*parts):
    STATE.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 500_000:
        LOG.unlink(missing_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(p) for p in parts) + "\n")
