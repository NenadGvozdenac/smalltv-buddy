"""Every picture draws, fits the screen, and comes out the same each time."""

import io
import unittest

import helpers  # noqa: F401
from PIL import Image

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

    def test_only_the_computers_lower_half_takes_turns(self):
        fans, memory = frames(VIEWS["pc"])[0][0], frames(VIEWS["pc-memory"])[0][0]
        self.assertEqual(fans.crop((0, 0, 240, 145)).tobytes(), memory.crop((0, 0, 240, 145)).tobytes())
        self.assertNotEqual(fans.crop((0, 148, 240, 232)).tobytes(), memory.crop((0, 148, 240, 232)).tobytes())

    def test_quiet_pictures_let_the_screens_clock_take_over(self):
        """Its countdown never runs out while more than two frames play."""
        for name, view in VIEWS.items():
            if view["scene"] in ("pc", "sleep"):
                self.assertLessEqual(Image.open(io.BytesIO(render(view))).n_frames, 2, name)

    def test_clothes_change_the_picture(self):
        v = VIEWS["thinking"]
        self.assertEqual(len({render({**v, "wear": w}) for w in (None, "winter", "summer")}), 3)


if __name__ == "__main__":
    unittest.main()
