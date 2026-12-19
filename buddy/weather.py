"""The temperature outside, from Open-Meteo (free, no account). Only the town's name and coordinates are sent."""

import json
import time
import urllib.parse
import urllib.request

from buddy.store import STATE, config, load, log, save

WEATHER = STATE / "weather.json"
EVERY, RETRY, OLD = 30 * 60, 5 * 60, 3 * 3600


def _get(url, **params):
    with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(params)}", timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def find_city(name):
    """{"name", "lat", "lon"} of the best match, or None."""
    hits = _get("https://geocoding-api.open-meteo.com/v1/search", name=name, count=1, language="en").get("results")
    if not hits:
        return None
    h = hits[0]
    return {"name": f"{h['name']}, {h.get('country', '')}".rstrip(", "),
            "lat": round(h["latitude"], 2), "lon": round(h["longitude"], 2)}


def fetch(city):
    got = _get("https://api.open-meteo.com/v1/forecast", latitude=city["lat"], longitude=city["lon"],
               current="temperature_2m")
    return float(got["current"]["temperature_2m"])


def temperature(now, cfg):
    """Degrees Celsius, or None when no town is set or the last reading is too old."""
    w = load(WEATHER)
    if not cfg["city"] or w.get("city") != cfg["city"] or now - w.get("ts", 0) > OLD:
        return None
    return w["temp"]


def outfit(temp, cfg):
    """Below freezing: a hat and a scarf. Warm: swimwear."""
    if temp is None:
        return None
    return "winter" if temp < cfg["cold_below"] else "summer" if temp >= cfg["warm_from"] else None


def keep_fresh(stopped):
    """Background loop: refreshes weather.json, at once when the town changes."""
    tried, tried_city = 0.0, None
    while not stopped.wait(2):
        now, city, w = time.time(), config()["city"], load(WEATHER)
        if not city or (w.get("city") == city and now - w.get("ts", 0) < EVERY):
            continue
        if city == tried_city and now - tried < RETRY:
            continue
        tried, tried_city = now, city
        try:
            save(WEATHER, {"ts": now, "city": city, "temp": fetch(city)})
        except (OSError, ValueError, KeyError, TypeError) as e:
            log("temperature not available:", repr(e))
