"""The temperature outside, from Open-Meteo (free, no account). Only the town's name and coordinates are sent."""

import json
import time
import urllib.parse
import urllib.request

from buddy.infra.store import WEATHER, config, load, log, save

EVERY, RETRY = 30 * 60, 5 * 60


def _get(url, **params):
    with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(params)}", timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def find_city(name):
    """{"name", "code", "lat", "lon"} of the best match, or None."""
    hits = _get("https://geocoding-api.open-meteo.com/v1/search", name=name, count=1, language="en").get("results")
    if not hits:
        return None
    h = hits[0]
    return {"name": f"{h['name']}, {h.get('country', '')}".rstrip(", "), "code": h.get("country_code", ""),
            "lat": round(h["latitude"], 2), "lon": round(h["longitude"], 2)}


def fetch(city):
    got = _get("https://api.open-meteo.com/v1/forecast", latitude=city["lat"], longitude=city["lon"],
               current="temperature_2m")
    return float(got["current"]["temperature_2m"])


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
