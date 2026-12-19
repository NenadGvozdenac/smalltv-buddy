"""Every picture the screen can show, for previews and tests."""

from buddy.ui.render import ASKS, SIZE, TOOLS, frames, render

P = {"project": "my-project", "temp": 14, "limits": {"5h": [42, "16:50"], "7d": [63, "Tue 13:00"]}}
COLD, WARM = {"temp": -4, "wear": "winter"}, {"temp": 31, "wear": "summer"}
PC = {"scene": "pc", "cpu": 59, "gpu": 60, "cpu_fan": 1180, "gpu_fan": 1740, "ram": [27, 32], "ram_temp": 46,
      "net": [48.2, 1.3], "time": "16:20"}
VIEWS = {**{f"working-{t}": {**P, "scene": "working", "tool": t} for t in TOOLS},
         **{f"needs-{a}": {**P, "scene": "needs_you", "ask": a} for a in ASKS},
         **{s: {**P, "scene": s} for s in ("thinking", "compacting", "party", "passed", "error")},
         "done": {**P, "scene": "done", "minutes": 6}, "sleep": {**P, "scene": "sleep", "project": "", "time": "16:20"},
         "winter": {**P, **COLD, "scene": "working", "tool": "edit"}, "winter-done": {**P, **COLD, "scene": "done", "minutes": 6},
         "winter-sleep": {**P, **COLD, "scene": "sleep", "project": "", "time": "16:20"},
         "summer": {**P, **WARM, "scene": "working", "tool": "run"}, "summer-done": {**P, **WARM, "scene": "done", "minutes": 6},
         "summer-helper": {**P, **WARM, "scene": "working", "tool": "agent"},
         **{f"gta-{t}": {**P, "mode": "gta", "scene": "working", "tool": t} for t in TOOLS},
         **{f"gta-{s}": {**P, "mode": "gta", "scene": s} for s in ("thinking", "compacting", "party", "passed", "error")},
         "gta-wanted": {**P, "mode": "gta", "scene": "needs_you", "ask": "approval"},
         "gta-done": {**P, "mode": "gta", "scene": "done", "minutes": 6},
         "gta-sleep": {**P, "mode": "gta", "scene": "sleep", "project": "", "time": "16:20"},
         "gta-winter": {**P, **COLD, "mode": "gta", "scene": "done", "minutes": 6},
         "pc": {**PC, "page": "fans"}, "pc-memory": {**PC, "page": "memory"},
         "pc-hot": {**PC, "page": "memory", "cpu": 78, "gpu": 88, "ram": [31, 32], "ram_temp": 58,
                    "net": [118.4, 12.0], "mode": "gta"},
         "pc-unknown": {"scene": "pc", "page": "fans"},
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
        ims, _ = frames(view)
        out.paste(ims[len(ims) // 3], (n % cols * cell + 4, n // cols * cell + 4))
    path = folder / "overview.png"
    out.save(path)
    return path
