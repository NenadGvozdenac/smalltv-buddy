"""The computer's own screen, shown while the editor is closed: temperatures, fan and memory."""

import math

from buddy.ui.palette import AMBER, BG, GREEN, LINE, PANEL, PINK, RED, SHELL, SIZE, SOFT, WHITE

FRAMES = 4              # the fan has four blades, so a quarter turn already loops; small pictures upload fast
WARM, HOT = 70, 85      # degrees


def heat(t):
    return GREEN if t < WARM else AMBER if t < HOT else RED


def tile(d, box, label, accent, font):
    d.rounded_rectangle(box, 8, fill=PANEL)
    d.rectangle([box[0] + 10, box[1] + 25, box[0] + 34, box[1] + 26], fill=accent)
    d.text((box[0] + 10, box[1] + 14), label, font=font(15), fill=SOFT, anchor="lm")


def still(d, view, font):
    """Everything but the fan's blades."""
    accent = PINK if view.get("mode") == "gta" else SHELL
    d.text((10, 14), "This PC", font=font(16, bold=False), fill=SOFT, anchor="lm")
    if view.get("temp") is not None:
        d.text((232, 14), f"outside {view['temp']}°C", font=font(14, bold=False), fill=SOFT, anchor="rm")

    for x, key, label in ((6, "cpu", "CPU"), (123, "gpu", "GPU")):
        tile(d, (x, 30, x + 111, 144), label, accent, font)
        t = view.get(key)
        d.text((x + 56, 88), "--" if t is None else f"{t}°", font=font(50), fill=SOFT if t is None else heat(t), anchor="mm")
        d.rounded_rectangle([x + 10, 124, x + 101, 134], 4, fill=LINE)
        if t:
            d.rounded_rectangle([x + 10, 124, x + 10 + max(8, 91 * min(t, 100) / 100), 134], 4, fill=heat(t))

    tile(d, (6, 151, 117, 234), "GPU FAN", accent, font)
    fan = view.get("fan")
    d.text((82, 197), "--" if fan is None else str(fan), font=font(24), fill=WHITE, anchor="mm")
    d.text((82, 218), "RPM", font=font(13, bold=False), fill=SOFT, anchor="mm")

    tile(d, (123, 151, 234, 234), "RAM", accent, font)
    used, total = view.get("ram") or (None, None)
    d.text((179, 195), "--" if used is None else f"{used}/{total} GB", font=font(20), fill=WHITE, anchor="mm")
    d.rounded_rectangle([133, 214, 224, 224], 4, fill=LINE)
    if used:
        share = min(1, used / total)
        color = GREEN if share < 0.75 else AMBER if share < 0.9 else RED
        d.rounded_rectangle([133, 214, 133 + max(8, 91 * share), 224], 4, fill=color)


def blades(d, view, i):
    """The fan turns, unless it's standing still."""
    cx, cy, r = 32, 205, 19
    turn = i / FRAMES if view.get("fan") else 0
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BG, outline=SOFT, width=2)
    for k in range(4):
        a = math.pi / 2 * (k + turn)
        d.polygon([(cx, cy), (cx + 15 * math.cos(a), cy + 15 * math.sin(a)),
                   (cx + 14 * math.cos(a + 0.75), cy + 14 * math.sin(a + 0.75))], fill=SHELL)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=WHITE)


def draw_all(image, draw, view, font):
    """The finished frames. image() makes an empty one, draw(im) a pen for it."""
    base = image()
    assert base.size == (SIZE, SIZE)
    still(draw(base), view, font)
    out = []
    for i in range(FRAMES):
        im = base.copy()
        blades(draw(im), view, i)
        out.append(im)
    return out
