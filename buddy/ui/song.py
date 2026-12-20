"""What Spotify is playing. Takes turns with the computer's temperatures."""

import io

from PIL import Image, ImageDraw, ImageOps

from buddy.ui.palette import BG, GREEN, LINE, PANEL, PINK, SIZE, SOFT, WHITE

COVER, LEFT, TOP = 130, 55, 27


def minutes(secs):
    return f"{int(secs) // 60}:{int(secs) % 60:02}"


def artwork(data):
    """The cover, or a note when there is none."""
    try:
        return ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (COVER, COVER), Image.Resampling.LANCZOS)
    except (OSError, ValueError):
        im = Image.new("RGB", (COVER, COVER), PANEL)
        d = ImageDraw.Draw(im)
        for x in (38, 78):
            d.ellipse([x - 14, 82, x + 10, 102], fill=GREEN)
            d.rectangle([x + 5, 36, x + 10, 92], fill=GREEN)
        d.rectangle([43, 30, 88, 44], fill=GREEN)
        return im


def frames(view, font, fit, cover=b""):
    """One still picture: see render.frames."""
    im = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(im)
    d.text((10, 14), "Now playing", font=font(16, bold=False), fill=SOFT, anchor="lm")
    d.text((232, 14), view["time"], font=font(18), fill=WHITE, anchor="rm")
    mask = Image.new("L", (COVER, COVER), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, COVER - 1, COVER - 1], 8, fill=255)
    im.paste(artwork(cover), (LEFT, TOP), mask)
    for text, y, size, bold, color in ((view["title"], 172, 21, True, WHITE), (view["artist"], 194, 16, False, SOFT)):
        text, f = fit(d, text, size, 222, bold)
        d.text((120, y), text, font=f, fill=color, anchor="mm")
    if view["length"]:
        at, accent = min(view["at"], view["length"]), PINK if view.get("mode") == "gta" else GREEN
        d.rounded_rectangle([10, 210, 229, 215], 2, fill=LINE)
        d.rounded_rectangle([10, 210, 10 + max(4, 219 * at / view["length"]), 215], 2, fill=accent)
        d.text((10, 228), minutes(at), font=font(14, bold=False), fill=SOFT, anchor="lm")
        d.text((229, 228), minutes(view["length"]), font=font(14, bold=False), fill=SOFT, anchor="rm")
    return [im]
