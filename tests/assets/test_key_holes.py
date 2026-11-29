"""--key-holes and the pose-board clean-ups that guard against the model's habits."""
from __future__ import annotations
import unittest
import numpy as np
from PIL import Image
import synth  # noqa: F401  (puts scripts/assets on sys.path)
import pose_board as pb
from pixelart import bg

KEY = (255, 0, 255)


def ring() -> np.ndarray:
    """A skin-coloured ring on magenta whose inside is also magenta (like the gap between an arm and the head)."""
    img = np.zeros((20, 20, 3), dtype=np.uint8)
    img[:] = KEY
    img[4:16, 4:16] = (200, 140, 80)
    img[8:12, 8:12] = KEY
    return img


class KeyHoles(unittest.TestCase):
    def test_enclosed_key_pixels_survive_by_default(self):
        mask = bg.background_mask(ring(), KEY)
        self.assertFalse(mask[10, 10])

    def test_key_holes_clear_the_enclosed_gap(self):
        mask = bg.background_mask(ring(), KEY, holes=True)
        self.assertTrue(mask[10, 10])
        self.assertFalse(mask[5, 5])  # the skin stays


class CleanUps(unittest.TestCase):
    def test_header_colour_and_white_lines_are_painted_magenta(self):
        a = np.zeros((100, 60, 4), dtype=np.uint8)
        a[...] = (255, 0, 255, 255)
        a[0:10, :, :3] = pb.HEADER_RGB
        a[:, 30, :3] = (255, 255, 255)
        out = np.asarray(pb.clear_header(Image.fromarray(a, "RGBA")))
        self.assertTrue((out[..., :3] == KEY).all())

    def test_recentre_centres_a_figure_that_crossed_the_cell_edge(self):
        img, layout = pb.make_board([], 2, (48, 64), 8, "x")
        arr = np.asarray(img).copy()
        top = layout["cells"][0][1]
        arr[top:top + 512, :] = (255, 0, 255, 255)
        arr[top + 100:top + 300, 300:460, :3] = (200, 140, 80)  # 160 px wide, centre at 380: cell 1 / cell 2 boundary
        out = np.asarray(pb.cut_cells_recentred(Image.fromarray(arr, "RGBA"), layout))
        cols = np.where((out[..., :3] != KEY).any(axis=(0, 2)))[0]
        self.assertEqual(cols.max() - cols.min() + 1, 160)
        self.assertTrue(cols.max() < 384 or cols.min() >= 384)  # the whole figure sits inside one cell


if __name__ == "__main__":
    unittest.main()