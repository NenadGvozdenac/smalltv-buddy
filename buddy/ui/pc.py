"""The computer's own screen, shown while the editor is closed: temperatures, memory and network."""

from PIL import Image, ImageDraw

from buddy.ui.palette import AMBER, BG, GREEN, LINE, PANEL, PINK, RED, SHELL, SIZE, SOFT, WHITE

WARM, HOT = 70, 85      # degrees
LEFT, RIGHT, TOP, BOTTOM = 6, 123, 150, 231


def heat(t):
    return GREEN if t < WARM else AMBER if t < HOT else RED


def tile(d, box, label, accent, font):
    d.rounded_rectangle(box, 8, fill=PANEL)
    d.rectangle([box[0] + 10, box[1] + 25, box[0] + 34, box[1] + 26], fill=accent)
    d.text((box[0] + 10, box[1] + 14), label, font=font(15), fill=SOFT, anchor="lm")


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


def frames(view, font):
    """One still picture, so it's quick to replace and lets the screen's clock take over: see render.frames."""
    accent = PINK if view.get("mode") == "gta" else SHELL
    im = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(im)
    d.text((10, 14), "This PC", font=font(16, bold=False), fill=SOFT, anchor="lm")
    if view.get("time"):
        d.text((232, 14), view["time"], font=font(18), fill=WHITE, anchor="rm")
    for x, key, label in ((LEFT, "cpu", "CPU"), (RIGHT, "gpu", "GPU")):
        tile(d, (x, 30, x + 111, 143), label, accent, font)
        t = view.get(key)
        d.text((x + 56, 88), "--" if t is None else f"{t}°", font=font(50), fill=SOFT if t is None else heat(t), anchor="mm")
        d.rounded_rectangle([x + 10, 123, x + 101, 133], 4, fill=LINE)
        if t:
            d.rounded_rectangle([x + 10, 123, x + 10 + max(8, 91 * min(t, 100) / 100), 133], 4, fill=heat(t))
    ram_tile(d, LEFT, view, accent, font)
    network_tile(d, RIGHT, view.get("net"), accent, font)
    return [im]
