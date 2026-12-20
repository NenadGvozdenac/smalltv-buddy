"""The program as it really runs: the hook, the installer, and the updater from event to screen."""

import ast
import json
import os
import subprocess
import sys
import threading
import unittest
from unittest import mock

from helpers import ROOT, TMP, Sandbox, WithScreen, wait_until

from buddy.app import cli, daemon, installer
from buddy.infra import autostart, computer, hardware_monitor, leaving, music, process, sessions, store, usage, weather


class Hook(Sandbox):
    def hook(self, text):
        r = subprocess.run([sys.executable, "-S", str(ROOT / "smalltv.py"), "hook"], input=text.encode("utf-8"),
                           capture_output=True, timeout=20)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))      # silent, whatever happens

    def test_saves_the_session_then_removes_it(self):
        ev = {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Read", "cwd": "C:\\a\\Čačak"}
        self.hook(json.dumps(ev, ensure_ascii=False))
        self.assertEqual(store.load(store.SESSIONS / "s1.json")["project"], "Čačak")
        self.hook(json.dumps({"hook_event_name": "SessionEnd", "session_id": "s1"}))
        self.assertEqual(sessions.read_all(), [])

    def test_bad_input(self):
        for text in ("", "not json", "[]", "{}"):
            self.hook(text)


class Commands(Sandbox):
    def test_mode(self):
        store.save(store.CONFIG, {"ip": "x"})
        with mock.patch("builtins.print"):
            self.assertEqual(cli.main(["mode", "gta"]), 0)
            self.assertEqual(cli.main(["mode", "nonsense"]), 1)
        self.assertEqual(store.load(store.CONFIG), {"ip": "x", "mode": "gta"})


class Installer(Sandbox):
    OTHERS = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}

    def test_keeps_everything_else(self):
        once = installer.with_ours(self.OTHERS)
        self.assertEqual(installer.with_ours(once), once)
        self.assertEqual(len(once["hooks"]["Stop"]), 2)
        self.assertEqual(installer.without_ours(once), self.OTHERS)
        self.assertEqual(installer.without_ours(installer.with_ours({"model": "x"})), {"model": "x"})

    def test_install_and_uninstall(self):
        self.assertIn(TMP, installer.SETTINGS.parents)
        installer.SETTINGS.parent.mkdir(exist_ok=True)
        installer.SETTINGS.write_text(json.dumps(self.OTHERS), encoding="utf-8")
        with (mock.patch.object(process, "ensure_running") as start, mock.patch("builtins.print"),
              mock.patch.object(autostart, "turn")):
            self.assertEqual(installer.main([]), 0)
            self.assertEqual(set(store.load(installer.SETTINGS)["hooks"]), set(installer.EVENTS))
            self.assertEqual(len(list(installer.SETTINGS.parent.glob("*.bak-smalltv-*"))), 1)
            installer.main(["--uninstall"])
        start.assert_called_once()
        self.assertEqual(store.load(installer.SETTINGS), self.OTHERS)

    def test_broken_settings_are_left_alone(self):
        installer.SETTINGS.parent.mkdir(exist_ok=True)
        installer.SETTINGS.write_text("{oops", encoding="utf-8")
        with mock.patch("builtins.print"):
            self.assertEqual(installer.main([]), 1)
        self.assertEqual(installer.SETTINGS.read_text(encoding="utf-8"), "{oops")


class Updater(WithScreen):
    def shows(self, scene):
        """The updater logs each view it puts on the screen."""
        wait_until(lambda: store.LOG.exists() and f'"scene": "{scene}"' in store.LOG.read_text(encoding="utf-8"), scene)
        self.assertIn(self.s["img"].removeprefix("/image/"), self.s["files"])

    def test_from_event_to_screen_and_back(self):
        store.save(store.CONFIG, {"ip": self.address, "away_sec": 3})
        editor = {"open": True}
        with (mock.patch.object(usage, "keep_fresh"), mock.patch.object(weather, "keep_fresh"),
              mock.patch.object(hardware_monitor, "keep_fresh"),
              mock.patch.object(music, "keep_fresh"), mock.patch.object(daemon, "LOOK_EVERY", 0.1),
              mock.patch.object(daemon, "MIN_AWAY", 3), mock.patch.object(daemon, "LEAVING", 0.5),
              mock.patch.object(computer, "editor_open", lambda names: editor["open"]),
              mock.patch.object(computer, "sensors", lambda: {"cpu": 59.0, "gpu": 60.0})):
            t = threading.Thread(target=daemon.daemon, daemon=True)
            t.start()
            self.addCleanup(process.stop)
            self.shows("sleep")
            self.assertEqual(self.s["theme"], 3)
            wait_until(lambda: self.s["i_i"] >= 5 and self.s["entered"] == 1, "signs of life while nothing changes")
            sessions.update("s", lambda rec: {"state": "needs_you", "ask": "plan", "ts": 9e9, "project": "P"})
            self.shows("needs_you")
            editor["open"] = False
            self.shows("pc")
            editor["open"] = True
            wait_until(lambda: store.LOG.read_text(encoding="utf-8").count('"needs_you"') == 2, "the robot to return")
            if os.name == "nt":
                wait_until(leaving.pretend, "the updater to listen for a shutdown")
                self.assertEqual((self.s["theme"], self.s["clock"], self.s["brt"]), (4, True, 15))     # at once
                wait_until(lambda: self.s["theme"] == 3 and not self.s["clock"], "the robot, as it stayed on after all")
                self.assertEqual(self.s["brt"], 80)
            self.assertTrue(process.stop())
            t.join(10)
        self.assertFalse(t.is_alive())
        self.assertEqual((self.s["theme"], self.s["autoplay"], self.s["i_i"]), (1, 1, 5))


class Architecture(unittest.TestCase):
    """Dependencies point inwards: app -> ui, infra -> domain."""
    ALLOWED = {"domain": {"domain"}, "infra": {"infra", "domain"}, "ui": {"ui", "domain"},
               "app": {"app", "ui", "infra", "domain"}}

    def test_layers(self):
        for layer, allowed in self.ALLOWED.items():
            for f in (ROOT / "buddy" / layer).glob("*.py"):
                for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                    names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                             else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
                    for n in names:
                        if n.startswith("buddy."):
                            self.assertIn(n.split(".")[1], allowed, f"{f.name} must not import {n}")

    def test_hook_stays_light(self):
        code = "import sys, buddy.app.hook; sys.exit('PIL' in sys.modules or 'urllib.request' in sys.modules)"
        self.assertEqual(subprocess.run([sys.executable, "-c", code], cwd=ROOT, timeout=20).returncode, 0)


if __name__ == "__main__":
    unittest.main()
