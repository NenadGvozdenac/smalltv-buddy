"""The GTA mode: a neon beach at sunset, wanted stars and missions. An homage in the robot's own pixel style; nothing here
is art, a logo or a font from the game."""

import math
import random

from buddy.ui.palette import AMBER, BG, BLUE, GLASS, GREEN, GROUND, PINK, RED, SIZE, WHITE

TOP, SEA, SAND = 28, 88, 103
CYAN = (70, 225, 240)
SUNSET = ((52, 22, 92), (88, 28, 112), (134, 36, 124), (184, 48, 124), (226, 76, 112), (248, 120, 92))
NIGHT = ((10, 12, 34), (14, 16, 44), (20, 20, 56), (28, 24, 66), (36, 28, 76), (46, 34, 86))

TOOLS = {"edit": ("Writing code", "mission in progress"), "run": ("On the run", "command in progress"),
         "read": ("Casing the code", "looking for clues"), "web": ("Checking the map", "looking on the web"),
         "agent": ("Calling the crew", "a helper is on it"), "other": ("On a job", "using a tool")}
# scene -> (headline, detail or None to keep the usual one, colour)
SCENES = {"compacting": ("Laundering memory", "compacting the chat", CYAN),
          "thinking": ("Planning the heist", "just a moment", PINK),
          "needs_you": ("Wanted!", None, AMBER),
          "done": ("Mission passed!", None, AMBER),
          "passed": ("Respect +", "tests passed, all green", GREEN),
          "party": ("Cash secured!", "your changes are in git", GREEN),
          "error": ("Wasted", "a command failed", RED),
          "sleep": ("Safehouse", "send a message to wake me", CYAN)}


def palm(d, x, height, color, lean=1):
    """A palm's silhouette, its foot on the sand."""
    top = SAND + 4 - height
    for k in range(height):
        d.rectangle([x + lean * (k * k) // (height * 5), SAND + 4 - k, x + lean * (k * k) // (height * 5) + 3, SAND + 5 - k],
                    fill=color)
    cx = x + lean * height // 5 + 1
    for reach, drop in ((-20, 9), (-15, -3), (-6, -9), (7, -9), (16, -3), (21, 9)):
        d.line([cx, top, cx + reach * 0.6, top + drop * 0.2 - 5, cx + reach, top + drop], fill=color, width=4, joint="curve")


def backdrop(d, scene):
    """What doesn't move: sky, sun or moon, skyline, sea, sand, palms. Grey when things went wrong."""
    night = scene == "sleep"

    def tone(c):
        if scene != "error":
            return c
        g = int((c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11) * 0.8)
        return g, g, g

    bands, dark = (NIGHT if night else SUNSET), tone((16, 10, 34) if night else (34, 14, 58))
    step = (SEA - TOP) / len(bands)
    for k, c in enumerate(bands):
        d.rectangle([0, TOP + k * step, SIZE, TOP + (k + 1) * step], fill=tone(c))
    if night:
        rnd = random.Random(3)
        for _ in range(16):
            x, y = rnd.randrange(SIZE), rnd.randrange(TOP + 2, SEA - 20)
            d.rectangle([x, y, x + 1, y + 1], fill=WHITE)
        d.ellipse([196, 34, 218, 56], fill=WHITE)
        d.ellipse([190, 31, 211, 52], fill=bands[0])
    else:
        d.ellipse([92, 46, 152, 106], fill=tone((255, 206, 84)))
        for k, y in enumerate((68, 76, 83)):                    # the slats across a neon sun
            d.rectangle([92, y, 152, y + 1 + k], fill=tone(bands[4]))
    for x, w, h in ((0, 12, 14), (13, 9, 22), (23, 14, 11), (204, 10, 17), (215, 8, 27), (224, 16, 13)):
        d.rectangle([x, SEA - h, x + w, SEA], fill=dark)
        for wy in range(SEA - h + 3, SEA - 2, 5):
            d.rectangle([x + 3, wy, x + 4, wy + 1], fill=tone(AMBER))
    d.rectangle([0, SEA, SIZE, SAND], fill=tone((24, 34, 84) if night else (112, 44, 132)))
    d.rectangle([0, SAND, SIZE, GROUND + 3], fill=tone((52, 46, 84) if night else (222, 138, 104)))
    palm(d, 14, 58, dark, 1)
    palm(d, 222, 48, dark, -1)


def glints(d, i, scene):
    """Light on the water."""
    color = {"error": (120, 120, 120), "sleep": (120, 130, 190)}.get(scene, (255, 170, 130))
    for k, (x, w) in enumerate(((104, 26), (60, 14), (126, 18), (168, 14), (36, 10), (110, 20))):
        x += 6 * math.sin(2 * math.pi * (i / 12 + k / 6))
        d.rectangle([x, SEA + 3 + (k % 4) * 3, x + w, SEA + 3 + (k % 4) * 3], fill=color)


def star(d, cx, cy, r, color):
    pts = []
    for k in range(10):
        a, rr = math.pi * (k / 5 - 0.5), r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def police_car(d, x, i):
    on = i % 4 < 2
    d.rectangle([x + 24, 82, x + 33, 86], fill=RED if on else (90, 20, 30))
    d.rectangle([x + 34, 82, x + 43, 86], fill=(30, 40, 110) if on else BLUE)
    d.polygon([(x + 14, 98), (x + 22, 87), (x + 48, 87), (x + 58, 98)], fill=WHITE)
    d.polygon([(x + 19, 97), (x + 24, 90), (x + 33, 90), (x + 33, 97)], fill=GLASS)
    d.polygon([(x + 36, 97), (x + 36, 90), (x + 46, 90), (x + 52, 97)], fill=GLASS)
    d.rectangle([x, 97, x + 72, 109], fill=BG)
    d.rectangle([x + 20, 97, x + 50, 109], fill=WHITE)
    d.rectangle([x, 100, x + 3, 103], fill=AMBER)
    for wx in (x + 9, x + 51):
        d.ellipse([wx, 103, wx + 13, 116], fill=(8, 8, 12))
        d.ellipse([wx + 4, 107, wx + 9, 112], fill=(165, 170, 180))


def cash(d, i):
    """Banknotes raining down."""
    rnd, span = random.Random(11), GROUND - TOP - 12
    for k in range(16):
        x, y = 8 + k * 14 + rnd.randrange(6), TOP + 2 + (rnd.randrange(span) + i * span / 12) % span
        w = (14, 10, 5, 10)[(i // 2 + k) % 4]
        d.rectangle([x - w // 2, y, x + w // 2, y + 8], fill=(30, 130, 66), outline=(150, 235, 160))
        if w > 5:
            d.rectangle([x - 1, y + 3, x + 1, y + 5], fill=(150, 235, 160))


def restyle(view, head, detail, color, draw, bot):
    """The usual scene, retold: (headline, detail, colour, draw)."""
    scene = view["scene"]
    if scene == "working":
        head, detail = TOOLS[view.get("tool", "other")]
    else:
        head, other, color = SCENES[scene]
        detail = other or detail

    def moving(d, i):
        glints(d, i, scene)
        if scene == "needs_you":
            for k in range(5):
                star(d, 136 + k * 20, 50, 10, BG)
                star(d, 136 + k * 20, 50, 8, AMBER if i % 6 < 3 else WHITE)
            police_car(d, 148, i)
            bot(d, 78, i, left="up", right="up", tip=RED if i % 4 < 2 else BLUE)
        elif scene == "party":
            cash(d, i)
            bot(d, 120, i, dy=abs(round(6 * math.sin(math.pi * i / 6))), eyes="happy", left="up", right="up", tip=GREEN)
        else:
            draw(d, i)

    return head, detail, color, moving
