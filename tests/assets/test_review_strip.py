"""review_strip: zoomed frame rows."""
from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
import synth
import review_strip as rs


def sheet(n: int) -> tuple[Image.Image, dict]:
    img = Image.fromarray(np.concatenate([synth.frame() for _ in range(n)], axis=1), "RGBA")
    meta = synth.good_meta()
    meta["frames"] = n
    return img, meta


class Render(unittest.TestCase):
    def test_rows_hold_four_frames(self):
        img, meta = sheet(6)
        out = rs.render(img, meta, zoom=2)
        # 2 rows of (24 px * 2 zoom + label) and 4 frames of two backgrounds
        self.assertGreater(out.height, 2 * 24 * 2)
        self.assertEqual(out.width, 4 * (16 * 2 * 2 + 4) + 4)

    def test_reference_widens_the_image(self):
        img, meta = sheet(2)
        ref = Image.new("RGBA", (30, 40), (255, 0, 0, 255))
        self.assertGreater(rs.render(img, meta, 2, ref, 1.0).width, rs.render(img, meta, 2).width)

    def test_baseline_is_the_lowest_opaque_row(self):
        img, _ = sheet(2)
        self.assertEqual(rs.baseline_row(img), 22)

    def test_cli_writes_a_small_webp_and_missing_json_fails(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            img, meta = sheet(3)
            img.save(d / "s.png")
            (d / "s.json").write_text(json.dumps(meta), encoding="utf-8")
            self.assertEqual(rs.main([str(d / "s.png"), "--out", str(d / "o.webp")]), 0)
            self.assertLess((d / "o.webp").stat().st_size, rs.MAX_BYTES)
            img.save(d / "t.png")
            self.assertEqual(rs.main([str(d / "t.png"), "--out", str(d / "p.webp")]), 1)


if __name__ == "__main__":
    unittest.main()