"""Every picture draws, fits the screen, and comes out the same each time."""

import io
import unittest

import helpers  # noqa: F401
from PIL import Image

from buddy.domain.view import QUIET
from buddy.ui.demo import VIEWS
from buddy.ui.render import frames, render


class Pictures(unittest.TestCase):
    def test_every_picture(self):
        for name, view in VIEWS.items():
            with self.subTest(name):
                data, (ims, each) = render(view), frames(view)
                im = Image.open(io.BytesIO(data))
                ms = 0
                for n in range(im.n_frames):        # (equal neighbours are merged into one longer frame)
                    im.seek(n)
                    ms += im.info["duration"]
                self.assertEqual((im.size, ms), ((240, 240), len(ims) * each))
                self.assertLess(len(data), 60_000)
                self.assertEqual(data, render(view))

    def test_quiet_pictures_let_the_screens_clock_take_over(self):
        """Its countdown never runs out while more than two frames play."""
        for name, view in VIEWS.items():
            if view["scene"] in QUIET:
                self.assertLessEqual(Image.open(io.BytesIO(render(view))).n_frames, 2, name)

    def test_the_cover_is_shown_and_a_broken_one_is_not(self):
        picture = io.BytesIO()
        Image.new("RGB", (300, 200), (200, 30, 30)).save(picture, "PNG")
        song = VIEWS["song"]
        red = Image.open(io.BytesIO(render(song, picture.getvalue()))).convert("RGB").getpixel((120, 90))
        self.assertTrue(red[0] > 180 and red[1] < 60, red)
        self.assertEqual(render(song, b"not a picture"), render(song))

    def test_clothes_change_the_picture(self):
        v = VIEWS["thinking"]
        self.assertEqual(len({render({**v, "wear": w}) for w in (None, "winter", "summer")}), 3)


if __name__ == "__main__":
    unittest.main()
