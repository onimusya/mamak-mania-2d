"""Pose-board tooling: board layout, cell cutting, strip joining."""
from __future__ import annotations
import tempfile
import unittest
from pathlib import Path
from PIL import Image
import synth  # noqa: F401  (puts scripts/assets on sys.path)
import pose_board as pb


class Board(unittest.TestCase):
    def test_four_cells_of_384x512_fit_the_canvas(self):
        img, layout = pb.make_board([], 4, (48, 64), 8, "idle")
        self.assertEqual(img.size, (1536, 1024))
        self.assertEqual(len(layout["cells"]), 4)
        self.assertEqual(layout["cells"][3], [1152, 448, 1536, 960])

    def test_more_than_four_frames_is_refused(self):
        with self.assertRaises(pb.BoardError):
            pb.make_board([], 5, (48, 64), 8, "x")

    def test_cells_that_do_not_fit_are_refused(self):
        with self.assertRaises(pb.BoardError):
            pb.make_board([], 4, (64, 80), 8, "x")


class Cells(unittest.TestCase):
    def test_cells_cut_the_grid_into_a_strip(self):
        img, layout = pb.make_board([], 2, (48, 64), 8, "x")
        strip = pb.cut_cells(img, layout)
        self.assertEqual(strip.size, (768, 512))

    def test_output_of_another_size_is_refused(self):
        _, layout = pb.make_board([], 2, (48, 64), 8, "x")
        with self.assertRaises(pb.BoardError):
            pb.cut_cells(Image.new("RGBA", (1024, 1024)), layout)


class Strips(unittest.TestCase):
    def test_join_and_range(self):
        a, b = Image.new("RGBA", (96, 32)), Image.new("RGBA", (48, 32))
        joined = pb.join_strips([a, b])
        self.assertEqual(joined.size, (144, 32))
        self.assertEqual(pb.select_range(joined, 3, 1, 3).size, (96, 32))

    def test_join_of_different_heights_is_refused(self):
        with self.assertRaises(pb.BoardError):
            pb.join_strips([Image.new("RGBA", (8, 8)), Image.new("RGBA", (8, 9))])

    def test_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertEqual(pb.main(["board", "--out", str(d / "b.png"), "--frames", "3", "--label", "t"]), 0)
            self.assertTrue((d / "b.layout.json").exists())
            self.assertEqual(pb.main(["cells", "--image", str(d / "b.png"), "--layout", str(d / "b.layout.json"),
                                      "--out", str(d / "c.png")]), 0)
            self.assertEqual(Image.open(d / "c.png").size, (1152, 512))
            self.assertEqual(pb.main(["board", "--out", str(d / "x.png"), "--frames", "5"]), 1)


if __name__ == "__main__":
    unittest.main()