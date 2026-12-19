"""The processor's fan and the memory's temperature, from LibreHardwareMonitor's own web server (optional).

Reading the motherboard's chip needs a driver and admin rights, so that program does it and this one only asks it, on this
computer. Without it these two sensors are simply missing.
"""

import json
import re
import time
import urllib.request

from buddy.infra.store import config

EVERY, RETRY, OLD = 2, 30, 10       # seconds
_latest = {"ts": 0.0}


def _sensors(node):
    if node.get("SensorId"):
        yield node
    for child in node.get("Children") or []:
        yield from _sensors(child)


def _number(value):
    """It writes numbers as text in the language of Windows: "1015 RPM", "44,3 °C"."""
    m = re.match(r"-?\d+(?:[.,]\d+)?", str(value))
    return float(m[0].replace(",", ".")) if m else None


def parse(tree):
    """{"cpu_fan": rpm, "ram_temp": degrees}, only what's there."""
    out, fans, dimms = {}, {}, []
    for s in _sensors(tree):
        value, where, name = _number(s.get("RawValue")), s["SensorId"], s.get("Text", "").lower()
        if value is None:
            continue
        if s.get("Type") == "Fan" and where.startswith("/lpc/"):
            fans[name] = value
            if where.endswith("/fan/0"):            # boards it doesn't know by name: the first header is the processor's
                fans.setdefault("", value)
        elif s.get("Type") == "Temperature" and where.startswith("/memory/"):
            if not any(word in name for word in ("limit", "critical", "resolution")):
                dimms.append(value)
    fan = fans.get("cpu fan", fans.get(""))
    if fan is not None:
        out["cpu_fan"] = fan
    if dimms:
        out["ram_temp"] = max(dimms)
    return out


def latest():
    """The last reading, or {} when there's none from the last few seconds."""
    got = dict(_latest)
    return got if time.time() - got.pop("ts") < OLD else {}


def keep_fresh(stopped, wanted):
    """Background loop: a missing program takes seconds to not answer, so it's never asked from the main loop."""
    global _latest
    wait = 0
    while not stopped.wait(wait or 1):
        if not wanted():
            wait = 1
            continue
        try:
            with urllib.request.urlopen(config()["monitor_url"], timeout=4) as r:
                _latest = {**parse(json.loads(r.read().decode("utf-8"))), "ts": time.time()}
            wait = EVERY
        except (OSError, ValueError, KeyError, AttributeError):
            wait = RETRY
