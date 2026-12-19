"""Every picture draws, fits the screen, and comes out the same each time."""

import io
import unittest

import helpers  # noqa: F401
from PIL import Image

from buddy.ui.demo import VIEWS
from buddy.ui.render import FRAME_MS, frames, render


class Pictures(unittest.TestCase):
    def test_every_picture(self):
        for name, view in VIEWS.items():
            with self.subTest(name):
                data = render(view)
                im = Image.open(io.BytesIO(data))
                ms = 0
                for n in range(im.n_frames):        # (equal neighbours are merged into one longer frame)
                    im.seek(n)
                    ms += im.info["duration"]
                self.assertEqual((im.size, ms), ((240, 240), len(frames(view)) * FRAME_MS))
                self.assertLess(len(data), 60_000)
                self.assertEqual(data, render(view))

    def test_only_the_computers_lower_half_takes_turns(self):
        fans, memory = frames(VIEWS["pc"])[0], frames(VIEWS["pc-memory"])[0]
        self.assertEqual(fans.crop((0, 0, 240, 145)).tobytes(), memory.crop((0, 0, 240, 145)).tobytes())
        self.assertNotEqual(fans.crop((0, 148, 240, 232)).tobytes(), memory.crop((0, 148, 240, 232)).tobytes())

    def test_the_computers_picture_is_quick_to_replace(self):
        for name in ("pc", "pc-memory", "pc-unknown"):
            im = Image.open(io.BytesIO(render(VIEWS[name])))
            self.assertEqual((im.n_frames, im.info["duration"]), (len(frames(VIEWS[name])), FRAME_MS), name)    # none merged

    def test_clothes_change_the_picture(self):
        v = VIEWS["thinking"]
        self.assertEqual(len({render({**v, "wear": w}) for w in (None, "winter", "summer")}), 3)


if __name__ == "__main__":
    unittest.main()
