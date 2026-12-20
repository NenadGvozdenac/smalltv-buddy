"""The rules: events in, records and views out."""

import time
import unittest

from helpers import CFG

from buddy.domain import events, view

CITY = {"name": "X", "lat": 1, "lon": 2}


def play(steps, rec=None, t=1000.0):
    """Feeds events one second apart."""
    rec = rec or {}
    for n, (kind, extra) in enumerate(steps):
        rec = events.apply(rec, {"hook_event_name": kind, "cwd": "C:\\x\\Proj", **extra}, t + n) or rec
    return rec


def show(now, *sessions, usage=None, weather=None, **cfg):
    return view.build(now, {**CFG, **cfg}, list(sessions), usage or {}, weather or {})


class Events(unittest.TestCase):
    def test_a_turn(self):
        r = play([("SessionStart", {}), ("UserPromptSubmit", {})])
        self.assertEqual((r["state"], r["project"]), ("thinking", "Proj"))
        r = play([("PreToolUse", {"tool_name": "Edit"})], r)
        self.assertEqual((r["state"], r["tool"]), ("working", "edit"))
        r = play([("Stop", {})], r, 1400)
        self.assertEqual((r["state"], r["took"]), ("done", 399))

    def test_tool_categories(self):
        for tool, want in {"Write": "edit", "PowerShell": "run", "Grep": "read", "WebSearch": "web", "Agent": "agent",
                           "mcp__playwright__browser_click": "web", "Skill": "other"}.items():
            with self.subTest(tool):
                self.assertEqual(events.category(tool), want)

    def test_needs_you_ends_when_answered(self):
        r = play([("PreToolUse", {"tool_name": "Bash"}), ("PermissionRequest", {"tool_name": "Bash"})])
        self.assertEqual((r["state"], r["ask"]), ("needs_you", "approval"))
        self.assertEqual(play([("PostToolUse", {"tool_name": "Bash"})], r)["state"], "thinking")

    def test_a_question_stays_a_question(self):
        ask = {"tool_name": "AskUserQuestion"}
        r = play([("PreToolUse", ask), ("PermissionRequest", ask), ("Notification", {"notification_type": "permission_prompt"})])
        self.assertEqual((r["state"], r["ask"]), ("needs_you", "question"))

    def test_compacting_returns_to_work(self):
        r = play([("PreCompact", {})])
        self.assertEqual(r["state"], "compacting")
        self.assertEqual(play([("SessionStart", {"source": "compact"})], r)["state"], "thinking")

    def test_subagents_dont_disturb(self):
        sub = {"hook_event_name": "PreToolUse", "tool_name": "Read", "agent_id": "a"}
        self.assertIsNone(events.apply(play([("UserPromptSubmit", {}), ("Stop", {})]), sub, 5))
        self.assertIsNone(events.apply(play([("PermissionRequest", {"tool_name": "Bash"})]), sub, 5))

    def test_unknown_event_changes_nothing(self):
        self.assertIsNone(events.apply({"state": "done"}, {"hook_event_name": "SomethingNew"}, 5))

    def test_reactions(self):
        for cmd, out, failed, want in (
                ("git commit -m x", "", False, "party"), ("git -C dir push", "", False, "party"),
                ("git commit -m x", "nothing to commit", False, None), ("git stash push", "", False, None),
                ("python -m pytest", "5 passed, 0 failed", False, "passed"), ("npm test", "2 failed", False, None),
                ("ls", "", False, None), ("ls nope", "", True, "error")):
            with self.subTest(cmd=cmd, out=out):
                ev = {"tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": out}
                self.assertEqual(events.reaction(ev, failed), want)


def clock(now):
    return time.strftime("%H:%M", time.localtime(now))


class Views(unittest.TestCase):
    def test_nothing_running_sleeps(self):
        self.assertEqual(show(1000), {"scene": "sleep", "project": "", "time": clock(1000), "limits": {}})

    def test_waiting_session_wins(self):
        v = show(1000, {"state": "needs_you", "ask": "plan", "ts": 900, "project": "A"},
                 {"state": "working", "tool": "run", "ts": 999, "project": "B"})
        self.assertEqual((v["scene"], v["ask"], v["project"], v["sessions"]), ("needs_you", "plan", "A", 2))

    def test_done_then_sleep_then_clock(self):
        s = {"state": "done", "took": 130, "ts": 1000, "project": "A"}
        self.assertEqual(show(1010, s)["minutes"], 2)
        self.assertEqual(show(1600, s)["scene"], "sleep")
        self.assertIsNone(show(1600, s, clock_after_min=5))

    def test_reaction_is_short(self):
        s = {"state": "thinking", "ts": 1000, "reaction": {"kind": "party", "ts": 1000}}
        self.assertEqual(show(1003, s)["scene"], "party")
        self.assertEqual(show(1020, s)["scene"], "thinking")

    def test_mode(self):
        self.assertNotIn("mode", show(1000))            # (so pictures stored before modes existed are still reused)
        self.assertNotIn("mode", show(1000, mode="typo"))
        self.assertEqual(show(1000, mode="gta")["mode"], "gta")

    def test_interrupted_or_stale_work_is_over(self):
        self.assertEqual(show(1000, {"state": "thinking", "ts": 999, "interrupted": True})["scene"], "sleep")
        self.assertEqual(show(1000 + 2 * 3600, {"state": "working", "ts": 1000})["scene"], "sleep")

    def test_limits(self):
        now = time.time()
        usage = {"ts": now, "5h": {"pct": 44, "reset": now + 60}, "7d": {"pct": 90, "reset": now - 1}}
        got = view.limits(usage, now)
        self.assertEqual((got["5h"][0], got["7d"]), (44, [0, ""]))      # the second window has started over
        self.assertRegex(got["5h"][1], r"^\d\d:\d\d$")
        self.assertEqual(view.limits(usage, now + 3 * 3600), {})        # too old to trust


class ThisComputer(unittest.TestCase):
    def test_replaces_the_robot_whatever_claude_does(self):
        pc = {"cpu": 59, "gpu": 60}
        v = view.build(1000, CFG, [{"state": "needs_you", "ts": 999}], {}, {}, pc)
        self.assertEqual(v, {"scene": "pc", "time": clock(1000), **pc})
        nothing = view.build(1000, CFG, [], {}, {}, {})             # closed, but no sensors
        self.assertEqual(nothing, {"scene": "pc", "time": clock(1000)})

    def test_takes_turns_with_the_song(self):
        def scenes(*looks):
            turn, got = None, []
            for now, playing in looks:
                turn = view.take_turn(turn, now, playing, 30)
                got.append(turn[0])
            return got
        # it starts at 47 and gets a full turn, whatever the time is; then 30 seconds each; gone as soon as it stops
        self.assertEqual(scenes((0, False), (46, False), (47, True), (76, True), (77, True), (106, True), (107, True),
                                (110, False)), ["pc", "pc", "song", "song", "pc", "pc", "song", "pc"])
        self.assertEqual(scenes((5, True), (34, True), (35, True)), ["song", "song", "pc"])     # the editor closes to music
        self.assertEqual(scenes((0, False), (900, False)), ["pc", "pc"])

    def test_the_song(self):
        song = {"title": "T", "artist": "A", "cover": "c", "at": 12.7, "length": 200.2}
        self.assertEqual(view.build(1050, CFG, [], {}, {}, {"cpu": 59}, song),
                         {"scene": "song", "time": clock(1050), **song, "at": 12, "length": 200})
        self.assertEqual(view.build(1050, CFG, [], {}, {}, None, song)["scene"], "sleep")      # the editor is open

    def test_small_changes_are_ignored(self):
        first = view.steady({"cpu": 59.4, "gpu": 60.0, "ram": [26.6, 31.1], "net": [0.04, 20.0]}, {})
        self.assertEqual(first, {"cpu": 59, "gpu": 60, "ram": [27, 31], "net": [0.0, 20.0]})
        self.assertEqual(view.steady({"cpu": 59.9, "gpu": 59.1, "ram": [27.9, 31.1], "net": [0.1, 21.5]},
                                     first), first)
        self.assertEqual(view.steady({"cpu": 60.0, "gpu": 70.0, "ram": [12.2, 31.1], "net": [3.0, 25.0]},
                                     first), {"cpu": 60, "gpu": 70, "ram": [12, 31], "net": [3.0, 25.0]})

    def test_a_lost_sensor_is_not_kept(self):
        self.assertEqual(view.steady({"gpu": 60.0}, {"cpu": 59, "gpu": 60}), {"gpu": 60})


class Weather(unittest.TestCase):
    def wears(self, temp, city=CITY, age=10, **cfg):
        now = 1000 + age
        v = show(now, {"state": "thinking", "ts": now}, weather={"ts": 1000, "city": CITY, "temp": temp}, city=city, **cfg)
        self.assertNotIn("temp", v)                     # it only decides the clothes
        return v.get("wear")

    def test_dressed_for_the_weather(self):
        self.assertEqual(self.wears(-0.6), "winter")
        self.assertIsNone(self.wears(0.0))
        self.assertIsNone(self.wears(24.9))
        self.assertEqual(self.wears(25.0), "summer")
        self.assertEqual(self.wears(21, warm_from=20), "summer")

    def test_no_town_another_town_or_old_reading(self):
        self.assertIsNone(self.wears(-5, city=None))
        self.assertIsNone(self.wears(-5, city={**CITY, "name": "Y"}))
        self.assertIsNone(self.wears(-5, age=4 * 3600))


if __name__ == "__main__":
    unittest.main()
