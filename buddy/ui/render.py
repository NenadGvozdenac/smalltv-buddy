"""Draws the pixel robot, what it's doing and the usage bars into one looping 240x240 GIF."""

import io
import math
import random
from functools import partial

from PIL import Image, ImageDraw, ImageFont

from buddy.ui import gta, pc, song
from buddy.ui.palette import (
    AMBER,
    BG,
    BLUE,
    FRAME_MS,
    FRAMES,
    GLASS,
    GLOW,
    GREEN,
    GROUND,
    INK,
    LINE,
    PANEL,
    PINK,
    RED,
    SHADE,
    SHELL,
    SIZE,
    SOFT,
    WHITE,
)

VERSION = 5                 # raise after changing how anything looks, so stored pictures are redrawn
ASLEEP_MS = 600
TOOLS = {"edit": ("Writing code", "editing files", BLUE), "run": ("Running", "command in progress", GREEN),
         "read": ("Reading", "looking through code", AMBER), "web": ("Browsing", "looking on the web", BLUE),
         "agent": ("Delegating", "a helper is on it", PINK), "other": ("Working", "using a tool", SHELL)}
ASKS = {"approval": "waiting for approval", "question": "I have a question", "plan": "the plan is ready"}


def font(size, bold=True):
    for name in (("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold else ("seguisb.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def fit(d, text, size, width, bold=True):
    """The largest font up to `size` that fits, shortening the text as a last resort."""
    for s in range(size, 13, -1):
        f = font(s, bold)
        if d.textlength(text, font=f) <= width:
            return text, f
    while len(text) > 1 and d.textlength(text + "...", font=f) > width:
        text = text[:-1]
    return text.rstrip() + "...", f


def wave(i, phase=0.0):
    return math.sin(2 * math.pi * (i / FRAMES + phase))


# ---------------------------------------------------------------- the robot

def robot(d, x, i, p=3, dy=0, eyes="open", left="down", right="down", step=None, tip=GLOW,
          wear=None):
    """x = its centre, p = pixel size, wear = "winter", "summer", "beach" or None.

    Everything sits on a grid of p-sized cells, measured up from its feet.
    """
    y = GROUND - dy

    def cell(gx, gy, w, h, color):
        d.rectangle([x + gx * p, y + gy * p, x + (gx + w) * p - 1, y + (gy + h) * p - 1], fill=color)

    w = int(9 * p * max(0.5, 1 - dy / 60))
    d.ellipse([x - w, GROUND - 2, x + w, GROUND + 3], fill=(5, 6, 9))
    lift = None if step is None else (i // step) % 2
    for side, gx in enumerate((-5, 2)):
        cell(gx, -3, 3, 2 if lift == side else 3, SHADE)
    for gx, pose in ((-1, left), (1, right)):
        if pose == "down":
            cell(-8 if gx < 0 else 6, -8, 2, 5, SHADE)
        elif pose == "hold":
            cell(-10 if gx < 0 else 6, -7, 4, 2, SHADE)
        else:                                       # raised; "wave" swings
            out = 1 if pose == "wave" and (i // 2) % 2 else 0
            cell(-11 if gx < 0 else 6, -8, 5, 2, SHADE)
            cell((-12 - out) if gx < 0 else (10 + out), -14, 2, 7, SHADE)
    cell(-6, -9, 12, 6, SHELL)
    cell(-2, -7, 4, 2, GLASS)
    cell(-2 + (i // 2) % 4, -7, 1, 2, tip)
    cell(-8, -22, 16, 13, SHELL)
    cell(-9, -21, 18, 11, SHELL)
    cell(-7, -20, 14, 9, GLASS)
    if wear != "winter":                            # (the hat goes over the antenna)
        cell(0, -25, 1, 3, SHADE)
        cell(-1, -27, 3, 2, tip if i % 6 < 3 else SHADE)
    look = {"right": 1, "left": -1}.get(eyes, 0)
    for gx in (-5, 2):
        gx += look
        if eyes == "closed" or (eyes in ("open", "right", "left") and i == 7):
            cell(gx, -15, 3, 1, GLOW)
        elif eyes == "happy":
            for a, b, h in ((1, -17, 1), (0, -16, 2), (2, -16, 2)):
                cell(gx + a, b, 1, h, GLOW)
        elif eyes == "up":
            cell(gx, -19, 3, 3, GLOW)
        elif eyes == "cross":
            for a, b in ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2)):
                cell(gx + a, -18 + b, 1, 1, RED)
        else:
            cell(gx, -18, 3, 4, GLOW)
    if eyes == "happy":
        cell(-2, -12, 4, 1, GLOW)
        cell(-3, -13, 1, 1, GLOW)
        cell(2, -13, 1, 1, GLOW)
    if wear == "winter":
        cell(-7, -26, 14, 4, RED)                   # hat: dome, knitted stripe, brim, pompom
        cell(-6, -27, 12, 1, RED)
        for k in range(-6, 7, 3):
            cell(k, -25, 1, 2, WHITE)
        cell(-9, -23, 18, 2, WHITE)
        cell(-2, -29, 4, 2, WHITE)
        cell(-8, -10, 16, 2, RED)                   # scarf, its end swaying
        cell(2 + (i // 3) % 2, -8, 3, 5, RED)
        cell(2 + (i // 3) % 2, -5, 3, 1, WHITE)
        for k in (-6, -2, 2, 6):
            cell(k, -10, 1, 2, WHITE)
    elif wear == "summer":
        cell(-6, -5, 12, 2, PINK)                   # swimming trunks
        cell(-5, -3, 3, 1, PINK)
        cell(2, -3, 3, 1, PINK)
        cell(-6, -5, 12, 1, WHITE)
        for k in (-4, 0, 4):
            cell(k, -4, 1, 1, AMBER)
    elif wear == "beach":
        for side, pose in ((-1, left), (1, right)):     # a flowery shirt, open over a gold chain
            cell(-6 if side < 0 else 3, -9, 3, 5, PINK)
            cell(-5 if side < 0 else 4, -8, 1, 1, WHITE)
            cell(-6 if side < 0 else 5, -6, 1, 1, AMBER)
            if pose == "down":
                cell(-8 if side < 0 else 6, -8, 2, 2, PINK)
        cell(-2, -9, 1, 1, AMBER)
        cell(1, -9, 1, 1, AMBER)
        cell(-1, -8, 2, 1, AMBER)
    if wear in ("summer", "beach"):
        for gx in (-8, 1):                          # sunglasses pushed up on its head
            cell(gx, -25, 7, 4, AMBER)
            cell(gx + 1, -24, 5, 2, INK)
            cell(gx + 1, -24, 2, 1, WHITE)
        cell(-1, -24, 2, 1, AMBER)


# ---------------------------------------------------------------- things it works with

def card(d, box, color):
    d.rounded_rectangle(box, 6, fill=PANEL, outline=color, width=2)


def tool_prop(d, tool, i, color, robot=robot):
    x0, y0, x1, y1 = 132, 38, 220, 110
    if tool == "edit":
        card(d, (x0, y0, x1, y1), color)
        n = i * 5.5 / FRAMES
        for k, w in enumerate((40, 58, 30, 50, 44)):
            part = max(0.0, min(1.0, n - k))
            if part > 0:
                y, ex = y0 + 11 + k * 12, x0 + 12 + w * part
                d.rectangle([x0 + 12, y, ex, y + 4], fill=(color, WHITE, SOFT)[k % 3])
                if part < 1:
                    d.line([ex, y + 2, ex + 13, y - 13], fill=AMBER, width=5)
    elif tool == "run":
        card(d, (x0, y0, x1, y1), color)
        d.rectangle([x0 + 2, y0 + 9, x1 - 2, y0 + 10], fill=color)
        for k in range(4):
            y, w = y0 + 18 + k * 11, (44, 26, 52, 34, 48, 20)[(k + i // 2) % 6]
            d.rectangle([x0 + 10, y, x0 + 10 + w, y + 4], fill=SOFT if k < 3 else color)
        if i % 4 < 2:
            d.rectangle([x0 + 10, y1 - 10, x0 + 18, y1 - 6], fill=WHITE)
    elif tool == "read":
        card(d, (x0, y0, x1, y1), LINE)
        for k, w in enumerate((56, 40, 60, 48, 30)):
            d.rectangle([x0 + 12, y0 + 11 + k * 12, x0 + 12 + w, y0 + 15 + k * 12], fill=SOFT)
        cx, cy = x0 + 40 + 20 * wave(i), y0 + 32 + 12 * wave(i, 0.25)
        d.line([cx + 11, cy + 11, cx + 23, cy + 23], fill=color, width=7)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(60, 70, 85), outline=color, width=4)
    elif tool == "web":
        cx, cy, r = 176, 74, 35
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 40, 84), outline=color, width=3)
        for k in range(3):
            w = r * math.cos(math.pi * (k + i / FRAMES) / 3)
            d.arc([cx - abs(w), cy - r, cx + abs(w), cy + r], 90 if w > 0 else 270, 270 if w > 0 else 90,
                  fill=color, width=2)
        for dy in (-17, 0, 17):
            w = math.sqrt(r * r - dy * dy)
            d.line([cx - w, cy + dy, cx + w, cy + dy], fill=color, width=2)
    elif tool == "agent":
        robot(d, 182, i, p=2, step=2, tip=color)
        t = (i % 6) / 6
        d.line([118, 92, 156, 92], fill=LINE, width=2)
        d.ellipse([116 + 36 * t, 88, 124 + 36 * t, 96], fill=color)
    else:
        for cx, cy, r, turn in ((164, 66, 22, 1), (195, 92, 14, -1)):
            for k in range(8):
                a = 2 * math.pi * (k + turn * i / FRAMES) / 8
                px, py = cx + r * math.cos(a), cy + r * math.sin(a)
                d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=color)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
            d.ellipse([cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2], fill=BG)


def check(d, cx, cy, s, color, width=9):
    d.line([cx - s, cy, cx - s * 0.25, cy + s * 0.7, cx + s, cy - s * 0.75], fill=color, width=width, joint="curve")


def confetti(d, i):
    rnd, span = random.Random(7), GROUND - 30
    for _ in range(30):
        x, y0, c = rnd.randrange(8, 232), rnd.randrange(span), rnd.choice((AMBER, GREEN, RED, BLUE, PINK, WHITE))
        y = 28 + (y0 + i * span / FRAMES) % span
        d.rectangle([x, y, x + (5 if (i + x) % 4 < 2 else 2), y + 5], fill=c)


# ---------------------------------------------------------------- scenes: (headline, detail, colour, draw)

def scene_of(view):
    gta_mode = view.get("mode") == "gta"
    s, bot = view["scene"], partial(robot, wear=view.get("wear") or ("beach" if gta_mode else None))
    if s == "working":
        tool = view.get("tool", "other")
        head, detail, color = TOOLS[tool]

        def draw(d, i):
            tool_prop(d, tool, i, color, bot)
            bot(d, 72, i, dy=2 * (i // 3 % 2), eyes="right", right="hold", tip=color)
    elif s == "compacting":
        head, detail, color = "Tidying memory", "compacting the chat", SHELL

        def draw(d, i):
            tool_prop(d, "other", i, color)
            bot(d, 72, i, eyes="right", right="hold", tip=color)
    elif s == "thinking":
        head, detail, color = "Thinking", "just a moment", PINK

        def draw(d, i):
            bot(d, 92, i, dy=1 + round(wave(i)), eyes="up", tip=color)
            for x, y, r in ((130, 66, 3), (140, 58, 5)):
                d.ellipse([x - r, y - r, x + r, y + r], fill=PANEL, outline=color)
            d.rounded_rectangle([150, 34, 216, 68], 14, fill=PANEL, outline=color, width=2)
            for k in range(3):
                up = 4 if i // 2 % 3 == k else 0
                d.ellipse([163 + k * 16, 47 - up, 171 + k * 16, 55 - up], fill=WHITE if up else SOFT)
    elif s == "needs_you":
        head, detail, color = "I need you!", ASKS[view.get("ask", "approval")], AMBER

        def draw(d, i):
            bot(d, 92, i, dy=abs(round(4 * wave(i))), right="wave", tip=AMBER)
            big = 2 if i % 6 < 3 else 0
            d.rounded_rectangle([162 - big, 40 - big, 202 + big, 102 + big], 12, fill=AMBER)
            d.rounded_rectangle([177, 49, 187, 77], 3, fill=BG)
            d.rectangle([177, 83, 187, 93], fill=BG)
    elif s == "done":
        m = int(view.get("minutes", 0))
        took = "in under a minute" if m < 1 else f"in {m} min" if m < 60 else f"in {m // 60} h {m % 60} min"
        head, detail, color = "Done!", took, GREEN

        def draw(d, i):
            bot(d, 92, i, dy=max(0, round(7 * wave(i))), eyes="happy", left="up", right="up", tip=GREEN)
            check(d, 184, 72, 21, GREEN)
    elif s == "passed":
        head, detail, color = "Tests passed", "all green", GREEN

        def draw(d, i):
            bot(d, 80, i, dy=max(0, round(6 * wave(i))), eyes="happy", right="up", tip=GREEN)
            r = 31 + (2 if i % 6 < 3 else 0)
            d.ellipse([176 - r, 72 - r, 176 + r, 72 + r], fill=(18, 70, 34), outline=GREEN, width=3)
            check(d, 176, 73, 15, WHITE, 8)
    elif s == "party":
        head, detail, color = "Committed!", "your changes are in git", PINK

        def draw(d, i):
            confetti(d, i)
            bot(d, 120, i, dy=abs(round(6 * wave(i))), eyes="happy", left="up", right="up", tip=PINK)
    elif s == "error":
        head, detail, color = "Oops, an error", "a command failed", RED

        def draw(d, i):
            bot(d, 80 + (2 if i % 2 and i < 6 else 0), i, eyes="cross", tip=RED)
            d.polygon([(176, 40), (212, 104), (140, 104)], fill=RED if i % 6 < 4 else (150, 35, 35))
            d.rectangle([172, 62, 180, 84], fill=WHITE)
            d.rectangle([172, 89, 180, 96], fill=WHITE)
    else:
        head, detail, color = "Sleeping", "send a message to wake me", SHELL

        def draw(d, i):
            bot(d, 100, i, dy=0 if wave(i) < 0 else 1, eyes="closed", tip=SHADE)
            for k in range(3):
                t = (i / FRAMES + k / 3) % 1
                shade = tuple(int(b + (c - b) * math.sin(math.pi * t)) for b, c in zip(BG, WHITE, strict=True))
                d.text((138 + 44 * t + 4 * math.sin(6 * t), 66 - 40 * t), "Z", font=font(13 + int(12 * t)), fill=shade)
    if gta_mode:
        return gta.restyle(view, head, detail, color, draw, bot)
    return head, detail, color, draw


def usage_bars(d, lim):
    """The two limits: how much is used, and when each starts over."""
    d.rectangle([0, 178, SIZE, SIZE], fill=PANEL)
    for k, label in enumerate(("5h", "7d")):
        y = 193 + k * 29
        pct, reset = lim.get(label) or (None, "")
        d.text((10, y), label, font=font(16), fill=WHITE, anchor="lm")
        d.rounded_rectangle([38, y - 7, 112, y + 7], 4, fill=LINE)
        if pct is None:
            d.text((168, y), "--", font=font(18), fill=SOFT, anchor="rm")
            continue
        color = GREEN if pct < 60 else AMBER if pct < 85 else RED
        if pct > 0:
            d.rounded_rectangle([38, y - 7, 38 + max(8, 74 * min(pct, 100) / 100), y + 7], 4, fill=color)
        d.text((168, y), f"{pct}%", font=font(18), fill=color, anchor="rm")
        d.text((234, y), reset, font=font(13, bold=False), fill=SOFT, anchor="rm")


def base(view, head, detail, color):
    """The parts that don't move: project, text, usage."""
    im = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(im)
    if view.get("mode") == "gta":
        gta.backdrop(d, view["scene"])
    n = view.get("sessions", 0)
    right = 232
    corner = view.get("time") or (f"{view['temp']}°C" if view.get("temp") is not None else None)
    if corner:
        f = font(16)
        d.text((right, 14), corner, font=f, fill=WHITE, anchor="rm")
        right -= int(d.textlength(corner, font=f)) + 8
    text, f = fit(d, view.get("project") or "Claude Code", 16, right - 16 - n * 12, bold=False)
    d.text((10, 14), text, font=f, fill=SOFT, anchor="lm")
    for k in range(n):
        d.ellipse([right - 7 - k * 12, 10, right - k * 12, 17], fill=color)
    d.rectangle([0, GROUND + 4, SIZE, GROUND + 5], fill=color)
    text, f = fit(d, head, 25, 224)
    d.text((120, 138), text, font=f, fill=WHITE, anchor="mm")
    text, f = fit(d, detail, 15, 224, bold=False)
    d.text((120, 162), text, font=f, fill=SOFT, anchor="mm")
    usage_bars(d, view.get("limits") or {})
    return im


def draw(view):
    if view["scene"] == "pc":
        return pc.frames(view, font)
    head, detail, color, draw = scene_of(view)
    still, out = base(view, head, detail, color), []
    for i in range(FRAMES):
        im = still.copy()
        d = ImageDraw.Draw(im)
        draw(d, i)
        if view["scene"] == "needs_you":
            d.rectangle([0, 0, SIZE - 1, SIZE - 1], outline=AMBER, width=5 if i % 6 < 3 else 2)
        out.append(im)
    return out


def frames(view, cover=b""):
    """The pictures, and how long each one shows. Asleep or on the computer's screen there are at most two: only then can the
    screen switch to its own clock by itself once the computer is gone (see Screen)."""
    if view["scene"] == "pc":
        return pc.frames(view, font), FRAME_MS
    if view["scene"] == "song":
        return song.frames(view, font, fit, cover), FRAME_MS
    ims = draw(view)
    return ([ims[0], ims[len(ims) // 2]], ASLEEP_MS) if view["scene"] == "sleep" else (ims, FRAME_MS)


def render(view, cover=b""):
    """The finished GIF. One palette for all frames, so still areas stay perfectly still. cover: the song's, as a file."""
    ims, ms = frames(view, cover)
    sheet = Image.new("RGB", (SIZE * 4, SIZE))
    for k in range(4):
        sheet.paste(ims[k * len(ims) // 4], (SIZE * k, 0))
    pal = sheet.quantize(colors=200 if view["scene"] == "song" else 96, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    buf = io.BytesIO()
    q[0].save(buf, "GIF", save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False, disposal=1)
    return buf.getvalue()
