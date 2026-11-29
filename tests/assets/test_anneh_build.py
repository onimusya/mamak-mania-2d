"""Anneh sheet build helpers (task 07): slit prefill, squash frame choice, sideways shake, hand finder."""
from __future__ import annotations
import unittest
import numpy as np
from PIL import Image
import synth  # noqa: F401  (puts scripts/assets on sys.path)
import anneh_build as ab
import anneh_hands as ah
MAGENTA = (255, 0, 255)
HAIR = (96, 62, 45)
class Prefill(unittest.TestCase):
    def test_narrow_slit_between_drawn_pixels_is_filled(self):
        img = Image.new("RGB", (60, 40), MAGENTA)
        a = np.asarray(img).copy()
        a[10:30, 10:25] = (200, 150, 100)
        a[10:30, 29:44] = (200, 150, 100)  # 4 px wide slit between two blocks
        out = np.asarray(ab.prefill(Image.fromarray(a, "RGB")))
        self.assertTrue((np.abs(out[15, 25:29].astype(int) - MAGENTA).sum(axis=1) > 150).all())

    def test_wide_gap_stays_background(self):
        a = np.full((60, 80, 3), MAGENTA, dtype=np.uint8)
        a[10:30, 5:20] = (200, 150, 100)
        a[10:30, 50:65] = (200, 150, 100)  # 30 px gap: a real gap between an arm and the body
        out = np.asarray(ab.prefill(Image.fromarray(a, "RGB")))
        self.assertTrue((out[20, 30:40] == MAGENTA).all())

    def test_wide_slit_between_hair_strands_is_filled_in_the_head_rows(self):
        a = np.full((100, 384, 3), MAGENTA, dtype=np.uint8)
        a[10:60, 100:120] = HAIR
        a[10:60, 136:156] = HAIR  # 16 px slit, hair on both sides
        out = np.asarray(ab.prefill(Image.fromarray(a, "RGB")))
        self.assertTrue((np.abs(out[30, 120:136].astype(int) - MAGENTA).sum(axis=1) > 150).all())

class Heights(unittest.TestCase):
    def test_squash_frames_are_the_ones_outside_the_common_window(self):
        self.assertEqual(ab.squash_frames([63, 64, 75, 75, 63, 62]), [2, 3])
        self.assertEqual(ab.squash_frames([69, 69, 70, 69]), [])

    def test_shift_cells_moves_each_cell_by_its_own_offset(self):
        strip = Image.new("RGBA", (768, 10), (255, 0, 255, 255))
        strip.putpixel((100, 5), (1, 2, 3, 255))
        strip.putpixel((384 + 100, 5), (4, 5, 6, 255))
        out = ab.shift_cells(strip, [-6, 6])
        self.assertEqual(out.getpixel((94, 5))[:3], (1, 2, 3))
        self.assertEqual(out.getpixel((384 + 106, 5))[:3], (4, 5, 6))

class Hands(unittest.TestCase):
    def test_right_hand_is_the_right_most_skin(self):
        f = np.zeros((20, 30, 4), dtype=np.uint8)
        skin = ah.hexrgb(ah.SKIN[1])
        f[8:11, 20:27, :3] = skin
        f[8:11, 20:27, 3] = 255
        f[2:5, 3:6, :3] = skin  # another skin patch further left
        f[2:5, 3:6, 3] = 255
        self.assertEqual(ah.find_hand(f, ah.SKIN, "right"), (25, 9))
        self.assertEqual(ah.find_hand(f, ah.SKIN, "left"), (4, 3))

if __name__ == "__main__":
    unittest.main()
