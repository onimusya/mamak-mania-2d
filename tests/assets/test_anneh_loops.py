"""Loop rebuild helpers for the Anneh loops (task 07, critic round 1): rigid motion, arm swing, colour limit, edges."""
from __future__ import annotations
import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "art"))
import anneh_loops as al  # noqa: E402

CHARACTERS = Path(__file__).resolve().parents[2] / "assets" / "sprites" / "characters"


def blank() -> np.ndarray:
    return np.zeros((al.FH, al.FW, 4), np.uint8)


class Helpers(unittest.TestCase):
    def test_band_shift_up_repeats_the_seam_row_and_keeps_what_is_below(self):
        f = blank()
        for y in range(10, 20):
            f[y, 5:9] = (y, 0, 0, 255)
        up = al.band_shift_y(f, 0, 20, 0, al.FW, -1)
        self.assertEqual(up[10, 5, 0], 11)
        self.assertEqual(up[19, 5, 0], 19)  # the seam row stays
        self.assertEqual(up[18, 5, 0], 19)  # and is repeated
        self.assertEqual(int(up[20:].sum()), 0)

    def test_swing_piece_with_no_motion_returns_the_same_pixels(self):
        f = blank()
        f[30:34, 47:60] = (200, 50, 50, 255)
        out = al.swing_piece(f, (47, 28, al.FW, 46), "right", 0, 0)
        self.assertTrue((out == f).all())

    def test_swing_piece_stretch_moves_the_hand_and_fills_the_seam(self):
        f = blank()
        f[30:34, 47:60] = (200, 50, 50, 255)
        out = al.swing_piece(f, (47, 28, al.FW, 46), "right", 3, 0)
        self.assertEqual(out[31, 62, 3], 255)  # the tip moved 3 px out
        self.assertTrue((out[30:34, 47:50, 3] == 255).all())  # no gap at the seam

    def test_limit_colours_merges_the_rarest(self):
        f = blank()
        for i in range(30):
            f[i, 0] = (i * 8, 0, 0, 255)
            f[i, 1] = (i * 8, 0, 0, 255)
        f[40, 0] = (250, 250, 250, 255)
        out = al.limit_colours(f, 24)
        self.assertLessEqual(len({tuple(p[:3]) for p in out[out[..., 3] > 0]}), 24)

    def test_fix_edges_outlines_the_border_only(self):
        f = blank()
        f[10:20, 10:20] = (200, 150, 100, 255)
        out = al.fix_edges(f)
        self.assertEqual(tuple(out[10, 10, :3]), al.INK)
        self.assertEqual(tuple(out[15, 15, :3]), (200, 150, 100))


class Sheets(unittest.TestCase):
    def test_every_rebuilt_loop_keeps_its_frame_count_and_palette_limit(self):
        from PIL import Image
        for name, n in (("anneh_idle_flip", 6), ("anneh_walk", 6), ("anneh_amuk_idle", 4), ("anneh_rapid_throw", 4), ("anneh_pant", 4)):
            path = CHARACTERS / f"{name}.png"
            if not path.exists():
                self.skipTest("sheets not built")
            a = np.array(Image.open(path).convert("RGBA"))
            self.assertEqual(a.shape[1], al.FW * n, name)
            for i in range(n):
                fr = a[:, i * al.FW:(i + 1) * al.FW]
                self.assertLessEqual(len({tuple(p[:3]) for p in fr[fr[..., 3] > 0]}), 24, (name, i))

    def test_the_head_box_does_not_change_between_frames_of_a_locked_loop(self):
        from PIL import Image
        for name, box in (("anneh_walk", (18, 12, 44, 32)), ("anneh_rapid_throw", (20, 12, 42, 34)), ("anneh_amuk_idle", (22, 12, 42, 34))):
            path = CHARACTERS / f"{name}.png"
            if not path.exists():
                self.skipTest("sheets not built")
            a = np.array(Image.open(path).convert("RGBA"))
            x0, y0, x1, y1 = box
            n = a.shape[1] // al.FW
            full = [a[:, i * al.FW:(i + 1) * al.FW] for i in range(n)]
            # the head moves rigidly (bob, shake), so after the best 1 px alignment the pixels are the same
            for i in range(n):
                best = min(int((np.roll(np.roll(full[(i + 1) % n], dy, 0), dx, 1)[y0:y1, x0:x1] != full[i][y0:y1, x0:x1]).any(axis=2).sum())
                           for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2))
                self.assertLessEqual(best, 12, (name, i))


if __name__ == "__main__":
    unittest.main()
