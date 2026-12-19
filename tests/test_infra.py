"""The outside world, with stand-ins for the screen, Claude Code and the weather service."""

import os
import struct
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import TMP, Sandbox, WithScreen

from buddy.infra import autostart, computer, hardware_monitor, sessions, store, usage, weather
from buddy.infra.screen import LIVE, MAX_FILES, Screen, is_smalltv

FAKE_CLAUDE = '''
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    print("not json")
    r = {"subtype": "success", "request_id": m["request_id"], "response": {}}
    if m["request"]["subtype"] == "get_usage":
        r["response"] = {"rate_limits": %s}
    print(json.dumps({"type": "control_response", "response": r}), flush=True)
'''


def name(n):
    return f"bd_{n:012x}.gif"


class OnScreen(WithScreen):
    def setUp(self):
        super().setUp()
        self.screen = Screen(self.address)

    def test_recognised(self):
        self.assertTrue(is_smalltv(self.address))

    def test_stored_pictures_are_reused(self):
        self.assertTrue(self.screen.show(name(1), lambda: b"x"))
        self.assertTrue(self.screen.show(name(2), lambda: b"x"))
        self.assertFalse(self.screen.show(name(1), lambda: self.fail("rendered again")))
        self.assertEqual((self.s["uploads"], self.s["img"], self.s["theme"]), (2, f"/image/{name(1)}", 3))

    def test_full_storage_drops_the_oldest_of_ours_only(self):
        for n in range(MAX_FILES + 5):
            self.screen.show(name(n), lambda: b"x")
        self.assertEqual(len(self.s["files"]), MAX_FILES + 1)
        self.assertNotIn(name(0), self.s["files"])
        self.s["total"] = 400_000
        self.screen.show(name(99), lambda: b"x" * 90_000)
        self.assertIn("users-own.jpg", self.s["files"])

    def test_live_pictures_overwrite_each_other(self):
        for _ in range(5):
            self.screen.show_live(b"x")
        self.assertEqual(set(self.s["files"]), {"users-own.jpg", *LIVE})
        self.assertEqual((self.s["theme"], self.s["uploads"]), (3, 5))
        self.assertIn(self.s["img"].removeprefix("/image/"), LIVE)

    def test_the_screens_clock_comes_two_minutes_after_the_last_sign(self):
        """i_i is when it comes, counted in seconds since the picture came up."""
        with mock.patch("buddy.infra.screen.time.time") as clock:
            def at(t, do=self.screen.stay):
                clock.return_value = t
                do()
                self.assertEqual((self.s["clock"], self.s["sw_en"], self.s["autoplay"]), (False, "1", 0))
                return self.s["i_i"], self.s["entered"]
            self.assertEqual(at(1000.0, lambda: self.screen.show(name(1), lambda: b"x")), (120, 1))
            self.assertEqual(at(1039.0), (120, 1))                      # not time for a sign yet
            self.assertEqual(at(1041.0), (161, 1))
            self.assertEqual(at(1082.0, lambda: self.screen.show_live(b"x")), (202, 1))
            for t in range(1123, 4600, 41):
                self.assertEqual(at(t), (t - 1000 + 120, 1))
            self.assertEqual(at(4605.0), (120, 2))                      # starts over every hour
            for n, do in enumerate((lambda: self.screen.show(name(1), lambda: b"x"), lambda: self.screen.show_live(b"x"),
                                    self.screen.stay)):
                self.s["clock"] = True                                  # the computer slept, or was off
                self.assertEqual(at(10_000.0 + n * 500, do), (120, 3 + n))

    def test_the_screens_clock_shows_our_time(self):
        self.screen.show_live(b"x")
        self.assertEqual(self.s["tz"], time.localtime().tm_gmtoff // 60)
        self.screen.clock()
        self.screen.show_live(b"x")                     # it was already on its way
        self.screen.stay()
        self.assertEqual((self.s["theme"], self.s["list"], self.s["clock"]), (4, "0,0,0,1,0,0,0", True))
        self.screen.leaving = False
        self.screen.stay()
        self.assertEqual((self.s["theme"], self.s["clock"]), (3, False))

    def test_never_deletes_what_isnt_ours(self):
        with self.assertRaises(ValueError):
            self.screen.delete("users-own.jpg")

    def test_gives_the_screen_back(self):
        self.screen.show(name(1), lambda: b"x")
        self.screen.give_back()
        self.assertEqual((self.s["theme"], self.s["autoplay"], self.s["i_i"]), (1, 1, 5))
        self.assertEqual((self.s["list"], self.s["sw_en"], self.s["sw_i"], self.s["clock"]), ("1,0,0,0,0,0,0", "0", "10", True))


def afterburner(**sensors):
    """A block of shared memory like the one MSI Afterburner publishes."""
    entries = b"".join(struct.pack("<260s1040xf20x", n.replace("_", " ").encode(), v) for n, v in sensors.items())
    return struct.pack("<8I", computer.SIGNATURE, 0x20000, 32, len(sensors), 1324, 0, 1, 0) + entries


class ThisComputer(unittest.TestCase):
    def test_reads_afterburner(self):
        got = computer.parse(afterburner(CPU1_temperature=70, CPU_temperature=59.25, GPU_temperature=60, GPU_usage=97,
                                         Fan_speed=47, Fan_tachometer=1742, Fan_tachometer_2=1750))
        self.assertEqual(got, {"cpu": 59.25, "gpu": 60, "gpu_fan": 1750})

    def test_missing_or_empty_sensors(self):
        self.assertEqual(computer.parse(b""), {})
        block = afterburner(CPU3_temperature=51, CPU4_temperature=52, GPU_temperature=3.4e38)
        self.assertEqual(computer.parse(block), {"cpu": 52})

    def test_network_speed(self):
        looks = iter([(0, 1000, 0), (2, 5_001_000, 1_000_000), (100, 9e9, 9e9), (101, 0, 9e9)])
        state = {}

        def counters():
            return state["now"][1:]
        net = computer.NetworkSpeed(counters, lambda: state["now"][0])
        got = []
        for state["now"] in looks:
            got.append(net.read())
        # nothing yet; 2.5 and 0.5 MB/s; too long ago to mean anything; a counter that started over
        self.assertEqual(got, [None, [2.5, 0.5], None, [0, 0]])

    def test_hardware_monitor(self):
        def sensor(where, kind, name, value):
            return {"SensorId": where, "Type": kind, "Text": name, "RawValue": value, "Children": []}

        def tree(*sensors):
            return {"Text": "Sensor", "Children": [{"Text": "PC", "Children": list(sensors)}]}
        known = tree(sensor("/lpc/it8696e/0/fan/0", "Fan", "System Fan #1", "700 RPM"),
                     sensor("/lpc/it8696e/0/fan/2", "Fan", "CPU Fan", "1200 RPM"),
                     sensor("/gpu-nvidia/0/fan/1", "Fan", "GPU Fan 1", "1700 RPM"),
                     sensor("/memory/dimm/1/temperature/0", "Temperature", "DIMM #1", "44.5 °C"),
                     sensor("/memory/dimm/3/temperature/0", "Temperature", "DIMM #3", "46,3 °C"),
                     sensor("/memory/dimm/3/temperature/3", "Temperature", "Critical High Limit", "95.0 °C"))
        self.assertEqual(hardware_monitor.parse(known), {"cpu_fan": 1200, "ram_temp": 46.3})
        unknown = tree(sensor("/lpc/it8696e/0/fan/1", "Fan", "Fan #2", "700 RPM"),
                       sensor("/lpc/it8696e/0/fan/0", "Fan", "Fan #1", 1100.0),
                       sensor("/memory/dimm/1/temperature/0", "Temperature", "DIMM #1", ""))
        self.assertEqual(hardware_monitor.parse(unknown), {"cpu_fan": 1100.0})
        self.assertEqual(hardware_monitor.parse(tree()), {})

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_on_this_windows(self):
        self.assertTrue(all(n >= 0 for n in computer.network_bytes()))
        used, total = computer.sensors()["ram"]
        self.assertTrue(0 < used < total)
        self.assertTrue(computer.editor_open(["nope.exe", Path(getattr(sys, "_base_executable", sys.executable)).name.upper()]))
        self.assertFalse(computer.editor_open(["no-such-program.exe"]))

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_autostart(self):
        import winreg
        with mock.patch.object(autostart, "KEY", r"Software\smalltv-buddy-test"):
            self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, autostart.KEY)
            for on in (True, True, False, False):
                autostart.turn(on)
                self.assertEqual(autostart.enabled(), on)


class Sessions(Sandbox):
    def test_round_trip(self):
        sessions.update("a/../b", lambda rec: {"state": "working", "ts": 5})
        self.assertEqual([p.name for p in store.SESSIONS.iterdir()], ["ab.json"])
        sessions.update("ab", lambda rec: None)         # no change
        self.assertEqual(sessions.read_all(), [{"state": "working", "ts": 5}])
        sessions.remove("ab")
        self.assertEqual(sessions.read_all(), [])

    def test_esc_is_seen_in_the_transcript(self):
        t = TMP / "t.jsonl"
        for text, want in (("[Request interrupted by user]", True), ("hello", None)):
            t.write_text('{"type":"user","message":{"content":[{"type":"text","text":"' + text + '"}]}}\n')
            sessions.update("a", lambda rec: {"state": "thinking", "ts": time.time() - 5, "transcript": str(t)})
            self.assertEqual(sessions.read_all()[0].get("interrupted"), want)


class Usage(Sandbox):
    def ask(self, limits):
        script = TMP / "claude.py"
        script.write_text(FAKE_CLAUDE % limits, encoding="utf-8")
        return usage.fetch(command=[sys.executable, str(script)])

    def test_asks_claude_code(self):
        got = self.ask({"five_hour": {"utilization": 6.8, "resets_at": "2026-12-19T15:50:00+00:00"}})
        self.assertEqual(got, {"5h": {"pct": 7, "reset": 1797695400.0}})

    def test_no_limits_is_an_error_not_zero(self):
        with self.assertRaises(ValueError):
            self.ask({})


class Weather(Sandbox):
    def test_find_city_and_fetch(self):
        with mock.patch.object(weather, "_get", return_value={"results": [
                {"name": "Belgrade", "country": "Serbia", "latitude": 44.80401, "longitude": 20.46513}]}):
            city = weather.find_city("Belgrade")
        self.assertEqual(city, {"name": "Belgrade, Serbia", "lat": 44.8, "lon": 20.47})
        with mock.patch.object(weather, "_get", return_value={"current": {"temperature_2m": -3.4}}) as get:
            self.assertEqual(weather.fetch(city), -3.4)
        self.assertEqual((get.call_args.kwargs["latitude"], get.call_args.kwargs["longitude"]), (44.8, 20.47))

    def test_unknown_city(self):
        with mock.patch.object(weather, "_get", return_value={}):
            self.assertIsNone(weather.find_city("Nowhere"))


if __name__ == "__main__":
    unittest.main()
