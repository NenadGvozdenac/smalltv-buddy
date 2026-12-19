"""The computer's own screen, shown while the editor is closed. The temperatures always stay on top; below them the fans
and memory + network take turns (view["page"])."""

import math

from PIL import Image, ImageDraw

from buddy.ui.palette import AMBER, BG, GREEN, LINE, PANEL, PINK, RED, SHELL, SIZE, SOFT, WHITE

# Short frames on purpose: the screen only takes in a new picture between two frames, so a still one would be slow to replace
# (measured: 2 s with 130 ms frames, 4.5 s with 1 s frames). The fans have four blades, so a quarter turn already loops.
FRAMES = 4
WARM, HOT = 70, 85      # degrees
LEFT, RIGHT, TOP, BOTTOM = 6, 123, 150, 231


def heat(t):
    return GREEN if t < WARM else AMBER if t < HOT else RED


def tile(d, box, label, accent, font):
    d.rounded_rectangle(box, 8, fill=PANEL)
    d.rectangle([box[0] + 10, box[1] + 25, box[0] + 34, box[1] + 26], fill=accent)
    d.text((box[0] + 10, box[1] + 14), label, font=font(15), fill=SOFT, anchor="lm")


def fan_tile(d, x, label, rpm, accent, font, i):
    tile(d, (x, TOP, x + 111, BOTTOM), label, accent, font)
    cx, cy, r = x + 26, 203, 19
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BG, outline=SOFT, width=2)
    for k in range(4):
        a = math.pi / 2 * (k + (i / FRAMES if rpm else 0)) + 0.3
        d.polygon([(cx, cy), (cx + 15 * math.cos(a), cy + 15 * math.sin(a)),
                   (cx + 14 * math.cos(a + 0.75), cy + 14 * math.sin(a + 0.75))], fill=SHELL if rpm else SOFT)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=WHITE)
    d.text((x + 77, 196), "--" if rpm is None else str(rpm), font=font(24), fill=WHITE, anchor="mm")
    d.text((x + 77, 217), "RPM", font=font(13, bold=False), fill=SOFT, anchor="mm")


def ram_tile(d, x, view, accent, font):
    tile(d, (x, TOP, x + 111, BOTTOM), "RAM", accent, font)
    if view.get("ram_temp") is not None:
        d.text((x + 102, TOP + 14), f"{view['ram_temp']}°", font=font(17), fill=heat(view["ram_temp"] + 15), anchor="rm")
    used, total = view.get("ram") or (None, None)
    d.text((x + 56, 193), "--" if used is None else f"{used}/{total} GB", font=font(20), fill=WHITE, anchor="mm")
    d.rounded_rectangle([x + 10, 211, x + 101, 221], 4, fill=LINE)
    if used:
        share = min(1, used / total)
        color = GREEN if share < 0.75 else AMBER if share < 0.9 else RED
        d.rounded_rectangle([x + 10, 211, x + 10 + max(8, 91 * share), 221], 4, fill=color)


def network_tile(d, x, net, accent, font):
    tile(d, (x, TOP, x + 111, BOTTOM), "NETWORK", accent, font)
    for speed, y, way, color in zip(net or (None, None), (193, 215), (1, -1), (GREEN, SHELL), strict=True):
        d.polygon([(x + 11, y - 5 * way), (x + 23, y - 5 * way), (x + 17, y + 5 * way)], fill=color)
        text = "--" if speed is None else f"{speed:.1f}" if speed < 100 else f"{speed:.0f}"
        d.text((x + 69, y), text, font=font(18), fill=WHITE, anchor="rm")
        d.text((x + 104, y), "MB/s", font=font(13, bold=False), fill=SOFT, anchor="rm")


def still(view, font, accent):
    """The upper half, which both pages share."""
    im = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(im)
    d.text((10, 14), "This PC", font=font(16, bold=False), fill=SOFT, anchor="lm")
    if view.get("temp") is not None:
        d.text((232, 14), f"outside {view['temp']}°C", font=font(14, bold=False), fill=SOFT, anchor="rm")
    for x, key, label in ((LEFT, "cpu", "CPU"), (RIGHT, "gpu", "GPU")):
        tile(d, (x, 30, x + 111, 143), label, accent, font)
        t = view.get(key)
        d.text((x + 56, 88), "--" if t is None else f"{t}°", font=font(50), fill=SOFT if t is None else heat(t), anchor="mm")
        d.rounded_rectangle([x + 10, 123, x + 101, 133], 4, fill=LINE)
        if t:
            d.rounded_rectangle([x + 10, 123, x + 10 + max(8, 91 * min(t, 100) / 100), 133], 4, fill=heat(t))
    return im


def frames(view, font):
    accent = PINK if view.get("mode") == "gta" else SHELL
    base, fans, out = still(view, font, accent), view.get("page") != "memory", []
    for i in range(FRAMES):
        im = base.copy()
        d = ImageDraw.Draw(im)
        if fans:
            fan_tile(d, LEFT, "CPU FAN", view.get("cpu_fan"), accent, font, i)
            fan_tile(d, RIGHT, "GPU FAN", view.get("gpu_fan"), accent, font, i)
        else:
            ram_tile(d, LEFT, view, accent, font)
            network_tile(d, RIGHT, view.get("net"), accent, font)
        for x, on in ((112, fans), (124, not fans)):            # which page this is; the dot's pulse keeps the frames short
            d.rectangle([x, 235, x + 3, 238], fill=(SOFT, accent, WHITE, accent)[i] if on else LINE)
        out.append(im)
    return out
