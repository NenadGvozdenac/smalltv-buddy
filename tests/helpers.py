"""Shared by all tests. Import this first: it points the program at a throwaway folder and port, so no test touches
the real screen, the real settings or a running updater."""

import atexit
import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
_tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
atexit.register(_tmp.cleanup)
TMP = Path(_tmp.name)
os.environ["SMALLTV_DIR"] = str(TMP / "state")
os.environ["SMALLTV_PORT"] = "47999"
os.environ["CLAUDE_CONFIG_DIR"] = str(TMP / "claude")

from buddy.infra import store  # noqa: E402

CFG = dict(store.DEFAULTS)


def wait_until(check, what, timeout=20):
    """Returns as soon as check() is true; fails loudly otherwise."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if check():
            return
        time.sleep(0.05)
    raise AssertionError(f"timed out waiting for {what}")


class Sandbox(unittest.TestCase):
    """Starts every test with empty state."""
    def setUp(self):
        for f in [p for p in TMP.rglob("*") if p.is_file()]:
            f.unlink()


class FakeScreen(BaseHTTPRequestHandler):
    """Answers like the stock firmware does."""
    def log_message(self, *args):
        pass

    def reply(self, text):
        data = text.encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        s, url = self.server.s, urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        if url.path == "/v.json":
            return self.reply('{"m": "SmallTV-Ultra","v":"Ultra-V9.0.54"}')
        if url.path == "/app.json":
            return self.reply(json.dumps({"theme": s["theme"]}))
        if url.path == "/album.json":
            return self.reply(json.dumps({"autoplay": s["autoplay"], "i_i": s["i_i"]}))
        if url.path == "/theme_list.json":
            return self.reply(json.dumps({k: s[k] for k in ("list", "sw_en", "sw_i")}))
        if url.path == "/brt.json":
            return self.reply(json.dumps({"brt": str(s["brt"])}))
        if url.path == "/space.json":
            return self.reply(json.dumps({"total": s["total"], "free": s["total"] - sum(s["files"].values())}))
        if url.path == "/filelist":
            return self.reply("".join(f"<a href='/image/{n}'>{n}</a>" for n in s["files"]))
        if url.path == "/delete":
            s["files"].pop(q["file"].removeprefix("/image/"))
        if url.path == "/set":
            for k in ("theme", "autoplay", "i_i", "brt"):
                if k in q:
                    s[k] = int(q[k])
            s["img"] = q.get("img", s["img"])
            s["tz"] = int(q.get("tz_offset", s["tz"]))
            if "theme_list" in q:
                s["list"], s["sw_en"], s["sw_i"] = q["theme_list"], q["sw_en"], q["theme_interval"]
            if "theme" in q and s["theme"] != 3:
                s["clock"] = True
            elif "theme" in q and s["sw_en"] == "0" and s["clock"]:         # (with switching on, it wouldn't come back)
                s["clock"], s["entered"] = False, s["entered"] + 1
        self.reply("OK")

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        name = re.search(rb'filename="([^"]+)"', body).group(1).decode()
        self.server.s["files"][name] = len(body)
        self.server.s["uploads"] += 1
        self.reply("OK")


class WithScreen(Sandbox):
    """self.s is what the fake screen holds, self.address where it listens. s["clock"]: its own clock shows."""
    def setUp(self):
        super().setUp()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeScreen)
        self.s = self.server.s = {"theme": 1, "autoplay": 1, "i_i": 5, "img": "", "uploads": 0, "tz": 480, "brt": 80,
                                  "list": "1,0,0,0,0,0,0", "sw_en": "0", "sw_i": "10", "clock": True, "entered": 0,
                                  "total": 3_000_000, "files": {"users-own.jpg": 20_000}}
        self.address = f"127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
