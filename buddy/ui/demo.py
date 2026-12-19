"""Every picture the screen can show, for previews and tests."""

from buddy.ui.render import ASKS, SIZE, TOOLS, frames, render

P = {"project": "my-project", "temp": 14, "limits": {"5h": [42, "16:50"], "7d": [63, "Tue 13:00"]}}
COLD, WARM = {"temp": -4, "wear": "winter"}, {"temp": 31, "wear": "summer"}
VIEWS = {**{f"working-{t}": {**P, "scene": "working", "tool": t} for t in TOOLS},
         **{f"needs-{a}": {**P, "scene": "needs_you", "ask": a} for a in ASKS},
         **{s: {**P, "scene": s} for s in ("thinking", "compacting", "party", "passed", "error")},
         "done": {**P, "scene": "done", "minutes": 6}, "sleep": {**P, "scene": "sleep", "project": ""},
         "winter": {**P, **COLD, "scene": "working", "tool": "edit"}, "winter-done": {**P, **COLD, "scene": "done", "minutes": 6},
         "winter-sleep": {**P, **COLD, "scene": "sleep", "project": ""},
         "summer": {**P, **WARM, "scene": "working", "tool": "run"}, "summer-done": {**P, **WARM, "scene": "done", "minutes": 6},
         "summer-helper": {**P, **WARM, "scene": "working", "tool": "agent"},
         **{f"gta-{t}": {**P, "mode": "gta", "scene": "working", "tool": t} for t in TOOLS},
         **{f"gta-{s}": {**P, "mode": "gta", "scene": s} for s in ("thinking", "compacting", "party", "passed", "error")},
         "gta-wanted": {**P, "mode": "gta", "scene": "needs_you", "ask": "approval"},
         "gta-done": {**P, "mode": "gta", "scene": "done", "minutes": 6},
         "gta-sleep": {**P, "mode": "gta", "scene": "sleep", "project": ""},
         "gta-winter": {**P, **COLD, "mode": "gta", "scene": "done", "minutes": 6},
         "pc": {"scene": "pc", "cpu": 59, "gpu": 60, "fan": 1740, "ram": [27, 32], "temp": 14},
         "pc-hot": {"scene": "pc", "cpu": 78, "gpu": 88, "fan": 2950, "ram": [31, 32], "temp": -12, "mode": "gta"},
         "pc-unknown": {"scene": "pc"},
         "full": {"scene": "working", "tool": "edit", "project": "a-project-with-a-very-long-name", "temp": -12, "wear": "winter",
                  "sessions": 3, "limits": {"5h": [72, "23:50"], "7d": [100, "Wed 23:00"]}},
         "unknown": {"scene": "thinking", "project": "my-project", "limits": {}}}


def sheet(folder):
    """Saves each animation, and one picture with a frame of every one. Returns the latter."""
    from PIL import Image
    folder.mkdir(parents=True, exist_ok=True)
    cols, cell = 5, SIZE + 8
    out = Image.new("RGB", (cell * cols, cell * -(-len(VIEWS) // cols)), (90, 90, 90))
    for n, (name, view) in enumerate(VIEWS.items()):
        (folder / f"{name}.gif").write_bytes(render(view))
        ims = frames(view)
        out.paste(ims[len(ims) // 3], (n % cols * cell + 4, n // cols * cell + 4))
    path = folder / "overview.png"
    out.save(path)
    return path
