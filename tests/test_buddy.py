"""python -m unittest discover -s tests    (no real screen and no real settings are touched)"""

import io
import json
import os
import re
import subprocess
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
_tmp = tempfile.TemporaryDirectory()
os.environ["SMALLTV_DIR"] = _tmp.name
os.environ["SMALLTV_PORT"] = "47999"

import install  # noqa: E402
from buddy import hooks, store, usage, view, weather  # noqa: E402
from buddy.daemon import picture_name  # noqa: E402
from buddy.demo import VIEWS  # noqa: E402
from buddy.device import MAX_FILES, Device  # noqa: E402

CFG = dict(store.DEFAULTS)


def run(events, rec=None, t=1000.0):
    rec = rec or {}
    for n, (kind, extra) in enumerate(events):
        rec = hooks.apply(rec, {"hook_event_name": kind, "cwd": "C:\\x\\Proj", **extra}, t + n) or rec
    return rec


class FakeScreen(BaseHTTPRequestHandler):
    """Answers like the stock firmware does."""
    def log_message(self, *a):
        pass

    def reply(self, text):
        data = text.encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        s, u = self.server.s, urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path == "/app.json":
            return self.reply(json.dumps({"theme": s["theme"]}))
        if u.path == "/album.json":
            return self.reply(json.dumps({"autoplay": s["autoplay"], "i_i": s["i_i"]}))
        if u.path == "/space.json":
            return self.reply(json.dumps({"total": s["total"], "free": s["total"] - sum(s["files"].values())}))
        if u.path == "/filelist":
            return self.reply("".join(f"<a href='/image/{n}'>{n}</a>" for n in s["files"]))
        if u.path == "/delete":
            s["files"].pop(q["file"].removeprefix("/image/"))
        if u.path == "/set":
            for k in ("theme", "autoplay", "i_i"):
                if k in q:
                    s[k] = int(q[k])
            s["img"] = q.get("img", s["img"])
        self.reply("OK")

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        name = re.search(rb'filename="([^"]+)"', body).group(1).decode()
        self.server.s["files"][name] = len(body)
        self.server.s["uploads"] += 1
        self.reply("OK")


class Sandbox(unittest.TestCase):
    def setUp(self):
        for f in Path(_tmp.name).rglob("*.json"):
            f.unlink()

    def session(self, name, **rec):
        store.save(store.SESSIONS / f"{name}.json", rec)


class Hooks(unittest.TestCase):
    def test_a_turn(self):
        r = run([("SessionStart", {}), ("UserPromptSubmit", {})])
        self.assertEqual((r["state"], r["project"]), ("thinking", "Proj"))
        r = run([("PreToolUse", {"tool_name": "Edit"})], r)
        self.assertEqual((r["state"], r["tool"]), ("working", "edit"))
        r = run([("Stop", {})], r, 1400)
        self.assertEqual((r["state"], r["took"]), ("done", 399))

    def test_needs_you_ends_when_answered(self):
        r = run([("PreToolUse", {"tool_name": "Bash"}), ("PermissionRequest", {"tool_name": "Bash"})])
        self.assertEqual((r["state"], r["ask"]), ("needs_you", "approval"))
        self.assertEqual(run([("PostToolUse", {"tool_name": "Bash"})], r)["state"], "thinking")
        r = run([("PreToolUse", {"tool_name": "AskUserQuestion"}), ("PermissionRequest", {"tool_name": "AskUserQuestion"}),
                 ("Notification", {"notification_type": "permission_prompt"})])
        self.assertEqual(r["ask"], "question")

    def test_subagents_dont_disturb(self):
        done = run([("UserPromptSubmit", {}), ("Stop", {})])
        self.assertIsNone(hooks.apply(done, {"hook_event_name": "PreToolUse", "tool_name": "Read", "agent_id": "a"}, 5))
        ask = run([("PermissionRequest", {"tool_name": "Bash"})])
        self.assertIsNone(hooks.apply(ask, {"hook_event_name": "PreToolUse", "tool_name": "Read", "agent_id": "a"}, 5))

    def test_reactions(self):
        def react(cmd, out="", failed=False):
            return hooks.reaction({"tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": out}, failed)
        self.assertEqual(react("git commit -m x"), "party")
        self.assertIsNone(react("git commit -m x", "nothing to commit"))
        self.assertIsNone(react("git stash push"))
        self.assertEqual(react("python -m pytest", "5 passed, 0 failed"), "passed")
        self.assertIsNone(react("npm test", "2 failed"))
        self.assertEqual(react("ls nope", failed=True), "error")


class Views(Sandbox):
    def test_waiting_session_wins(self):
        self.session("a", state="needs_you", ask="plan", ts=900, project="A")
        self.session("b", state="working", tool="run", ts=999, project="B")
        v = view.build(1000, CFG)
        self.assertEqual((v["scene"], v["ask"], v["project"], v["sessions"]), ("needs_you", "plan", "A", 2))

    def test_done_then_sleep_then_clock(self):
        self.session("a", state="done", took=130, ts=1000, project="A")
        self.assertEqual(view.build(1010, CFG)["minutes"], 2)
        self.assertEqual(view.build(1000 + 600, CFG)["scene"], "sleep")
        self.assertIsNone(view.build(1000 + 600, {**CFG, "clock_after_min": 5}))

    def test_reaction_is_short(self):
        self.session("a", state="thinking", ts=1000, reaction={"kind": "party", "ts": 1000})
        self.assertEqual(view.build(1003, CFG)["scene"], "party")
        self.assertEqual(view.build(1020, CFG)["scene"], "thinking")

    def test_esc(self):
        t = Path(_tmp.name) / "t.jsonl"
        t.write_text('{"type":"user","message":{"content":[{"type":"text","text":"[Request interrupted by user]"}]}}\n')
        self.session("a", state="thinking", ts=time.time() - 5, transcript=str(t))
        self.assertEqual(view.build(time.time(), CFG)["scene"], "sleep")

    def test_limits(self):
        now = time.time()
        store.save(store.LIMITS, {"ts": now, "5h": {"pct": 44, "reset": now + 60}, "7d": {"pct": 90, "reset": now - 1}})
        got = view.limits(now)
        self.assertEqual((got["5h"][0], got["7d"]), (44, [0, ""]))      # the second window has started over
        self.assertEqual(view.limits(now + 3 * 3600), {})               # too old to trust


class Weather(Sandbox):
    def wears(self, temp, **cfg):
        city = {"name": "X", "lat": 1, "lon": 2}
        store.save(weather.WEATHER, {"ts": 1000, "city": city, "temp": temp})
        v = view.build(1010, {**CFG, "city": city, **cfg})
        return v.get("temp"), v.get("wear")

    def test_dressed_for_the_weather(self):
        self.assertEqual(self.wears(-0.6), (-1, "winter"))
        self.assertEqual(self.wears(0.0), (0, None))
        self.assertEqual(self.wears(24.9), (25, None))
        self.assertEqual(self.wears(25.0), (25, "summer"))
        self.assertEqual(self.wears(21, warm_from=20), (21, "summer"))

    def test_no_town_or_another_town(self):
        self.assertEqual(self.wears(-5, city=None), (None, None))
        self.assertEqual(self.wears(-5, city={"name": "Y", "lat": 3, "lon": 4}), (None, None))

    def test_old_reading_is_not_shown(self):
        self.wears(-5)
        self.assertIsNone(weather.temperature(1000 + 4 * 3600, {**CFG, "city": {"name": "X", "lat": 1, "lon": 2}}))


class Usage(unittest.TestCase):
    def test_parse(self):
        got = usage.parse({"five_hour": {"utilization": 6.8, "resets_at": "2026-12-19T15:50:00+00:00"}, "seven_day": None})
        self.assertEqual(got, {"5h": {"pct": 7, "reset": 1797695400.0}})


class Screen(Sandbox):
    def setUp(self):
        super().setUp()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeScreen)
        self.s = self.server.s = {"theme": 1, "autoplay": 1, "i_i": 5, "img": "", "uploads": 0, "total": 3_000_000,
                                  "files": {"moja-slika.jpg": 20_000}}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.dev = Device(f"127.0.0.1:{self.server.server_port}")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def name(self, n):
        return picture_name({"n": n})

    def test_stored_pictures_are_reused(self):
        self.assertTrue(self.dev.show(self.name(1), lambda: b"x"))
        self.assertTrue(self.dev.show(self.name(2), lambda: b"x"))
        self.assertFalse(self.dev.show(self.name(1), lambda: self.fail("rendered again")))
        self.assertEqual((self.s["uploads"], self.s["img"], self.s["theme"]), (2, f"/image/{self.name(1)}", 3))

    def test_full_storage_drops_the_oldest_of_ours_only(self):
        for n in range(MAX_FILES + 5):
            self.dev.show(self.name(n), lambda: b"x")
        self.assertEqual(len(self.s["files"]), MAX_FILES + 1)
        self.assertIn("moja-slika.jpg", self.s["files"])
        self.assertNotIn(self.name(0), self.s["files"])
        self.s["total"] = 400_000
        self.dev.show(self.name(99), lambda: b"x" * 90_000)
        self.assertIn("moja-slika.jpg", self.s["files"])
        with self.assertRaises(ValueError):
            self.dev.delete("moja-slika.jpg")

    def test_gives_the_screen_back(self):
        self.dev.show(self.name(1), lambda: b"x")
        self.dev.give_back()
        self.assertEqual((self.s["theme"], self.s["autoplay"], self.s["i_i"]), (1, 1, 5))


class Pictures(unittest.TestCase):
    def test_every_picture(self):
        from PIL import Image
        from buddy.render import FRAMES, FRAME_MS, render
        for name, v in VIEWS.items():
            with self.subTest(name):
                data = render(v)
                im = Image.open(io.BytesIO(data))
                ms = 0
                for n in range(im.n_frames):        # (equal neighbours are merged into one longer frame)
                    im.seek(n)
                    ms += im.info["duration"]
                self.assertEqual((im.size, ms), ((240, 240), FRAMES * FRAME_MS))
                self.assertLess(len(data), 60_000)
                self.assertEqual(data, render(v))


class Program(Sandbox):
    def hook(self, text):
        return subprocess.run([sys.executable, "-S", str(ROOT / "smalltv.py"), "hook"], input=text.encode("utf-8"),
                              capture_output=True, timeout=20)

    def test_hook_is_silent_and_saves(self):
        ev = {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Read", "cwd": "C:\\a\\Čačak"}
        r = self.hook(json.dumps(ev, ensure_ascii=False))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        self.assertEqual(store.load(store.SESSIONS / "s1.json")["project"], "Čačak")
        r = self.hook("not json")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))

    def test_install_keeps_everything_else(self):
        mine = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}
        once = install.with_ours(mine)
        self.assertEqual(install.with_ours(once), once)
        self.assertEqual(len(once["hooks"]["Stop"]), 2)
        self.assertEqual(install.without_ours(once), mine)
        self.assertEqual(install.without_ours(install.with_ours({"model": "x"})), {"model": "x"})


if __name__ == "__main__":
    unittest.main()
