"""Each of the 9 automated checks (DESIGN.md section 15.3) catches a synthetic bad sheet and passes a good one.

Every bad sheet breaks exactly one rule, so the test also asserts that no other check fails."""
from __future__ import annotations

import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

import synth
from pixelart.checks import FAIL, NA, PASS, check_sheet, format_report

CHECK_CLI = synth.ROOT / "scripts" / "assets" / "check.py"


class CheckCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def sheet(self, frames=None, meta=None, name="hero_run"):
        frames = frames if frames is not None else synth.good_frames()
        meta = meta if meta is not None else synth.good_meta()
        return synth.write_sheet(self.dir, frames, meta, name)

    def failed(self, png: Path, **kwargs) -> set[int]:
        report = check_sheet(png, palette=synth.PALETTE, **kwargs)
        return {r.id for r in report.results if r.status == FAIL}

    def assertBreaksOnly(self, png: Path, check_id: int, **kwargs) -> None:
        report = check_sheet(png, palette=synth.PALETTE, **kwargs)
        failed = {r.id for r in report.results if r.status == FAIL}
        self.assertEqual(failed, {check_id}, format_report(report))


class GoodSheet(CheckCase):
    def test_good_character_sheet_passes_every_applicable_check(self):
        report = check_sheet(self.sheet(), palette=synth.PALETTE)
        status = {r.id: r.status for r in report.results}
        self.assertTrue(report.ok, format_report(report))
        self.assertEqual([status[i] for i in range(1, 9)], [PASS] * 8)
        self.assertEqual(status[9], NA)

    def test_report_is_readable_and_names_the_problem(self):
        frames = synth.good_frames()
        frames[1][12, 8, :3] = (1, 2, 3)
        report = check_sheet(self.sheet(frames), palette=synth.PALETTE)
        text = format_report(report)
        self.assertIn("FAIL", text)
        self.assertIn("2. every opaque colour is in the master palette", text)
        self.assertIn("#010203", text)


class Check1AlphaBinary(CheckCase):
    def test_soft_alpha_is_caught(self):
        frames = synth.good_frames()
        frames[0][12, 8, 3] = 128
        self.assertBreaksOnly(self.sheet(frames), 1)


class Check2Palette(CheckCase):
    def test_colour_outside_the_master_palette_is_caught(self):
        frames = synth.good_frames()
        frames[2][12, 8, :3] = (1, 2, 3)
        self.assertBreaksOnly(self.sheet(frames), 2)

    def test_one_step_off_a_palette_colour_is_still_caught(self):
        frames = synth.good_frames()
        r, g, b = synth.colour("dough-2")
        frames[0][12, 8, :3] = (r, g, b - 1)
        self.assertBreaksOnly(self.sheet(frames), 2)


class Check3Size(CheckCase):
    def test_size_that_disagrees_with_the_json_is_caught(self):
        meta = synth.good_meta()
        meta["frameHeight"] = synth.FH + 1
        self.assertBreaksOnly(self.sheet(meta=meta), 3)

    def test_missing_json_is_caught_for_a_character(self):
        png = synth.write_sheet(self.dir, synth.good_frames(), None)
        self.assertIn(3, self.failed(png))

    def test_json_without_a_required_key_is_caught(self):
        meta = synth.good_meta()
        del meta["squashFrames"]
        self.assertIn(3, self.failed(self.sheet(meta=meta)))


    def test_non_finite_numbers_in_the_json_are_caught(self):
        # json.loads accepts the non-standard NaN and Infinity tokens; preview cannot render such a sheet.
        for key, value in (("fps", float("nan")), ("fps", float("inf")), ("anchor", {"x": float("nan"), "y": 1})):
            with self.subTest(key=key, value=value):
                meta = synth.good_meta()
                meta[key] = value
                self.assertBreaksOnly(self.sheet(meta=meta), 3)


class Check4Baseline(CheckCase):
    def test_feet_on_a_different_row_are_caught(self):
        frames = synth.good_frames()
        frames[1] = synth.frame(top=2, bottom=21)  # same height, one row higher
        self.assertBreaksOnly(self.sheet(frames), 4)

    def test_airborne_animations_are_exempt(self):
        frames = synth.good_frames()
        frames[1] = synth.frame(top=2, bottom=21)
        png = self.sheet(frames, name="hero_jump_up")
        self.assertEqual(self.failed(png), set())


class Check5Height(CheckCase):
    def test_height_change_over_two_pixels_is_caught(self):
        frames = synth.good_frames()
        frames[1] = synth.frame(top=0, bottom=22)  # 23 rows against 20, same bottom row
        self.assertBreaksOnly(self.sheet(frames), 5)

    def test_two_pixel_change_is_allowed(self):
        frames = synth.good_frames()
        frames[1] = synth.frame(top=1, bottom=22)  # 22 rows against 20
        self.assertEqual(self.failed(self.sheet(frames)), set())

    def test_squash_frames_are_excepted(self):
        frames = synth.good_frames()
        frames[1] = synth.frame(top=0, bottom=22)
        meta = synth.good_meta()
        meta["squashFrames"] = [1]
        self.assertEqual(self.failed(self.sheet(frames, meta)), set())


class Check6Strays(CheckCase):
    def test_single_pixel_island_is_caught(self):
        frames = synth.good_frames()
        frames[0][12, 0, :3] = synth.colour("dough-2")
        frames[0][12, 0, 3] = 255
        self.assertBreaksOnly(self.sheet(frames), 6)

    def test_sparkle_vfx_may_have_single_pixels(self):
        frame = np.zeros((synth.FH, synth.FW, 4), dtype=np.uint8)
        frame[5, 5] = (*synth.colour("spark-1"), 255)
        frame[15, 9] = (*synth.colour("spark-2"), 255)
        out = self.dir / "vfx"
        out.mkdir()
        from PIL import Image  # noqa: PLC0415
        Image.fromarray(frame, "RGBA").save(out / "vfx_sparkle.png")
        report = check_sheet(out / "vfx_sparkle.png", kind="vfx", palette=synth.PALETTE)
        self.assertEqual([r.status for r in report.results if r.id == 6], [NA])


class Check7ColourCount(CheckCase):
    def test_too_many_colours_in_a_frame_are_caught(self):
        frames = synth.good_frames()
        palette_ids = [i for i, n in enumerate(synth.PALETTE.names) if n not in ("ink-warm", "ink-cool", "shadow")]
        block = frames[1][6:11, 5:10]  # 25 interior pixels, none on the silhouette edge
        for k in range(25):
            block[k // 5, k % 5, :3] = synth.PALETTE.rgb[palette_ids[k]]
        self.assertBreaksOnly(self.sheet(frames), 7)

    def test_items_have_a_lower_limit_than_characters(self):
        frames = synth.good_frames()
        palette_ids = list(range(20))
        block = frames[0][6:10, 5:10]  # 20 colours: fine for a character, too many for an item
        for k in range(20):
            block[k // 5, k % 5, :3] = synth.PALETTE.rgb[palette_ids[k]]
        meta = synth.good_meta()
        char = self.sheet(frames, meta)
        self.assertNotIn(7, self.failed(char))
        item = synth.write_sheet(self.dir / "items", frames, meta, "item_test")
        self.assertIn(7, self.failed(item, kind="item"))


class Check8Outline(CheckCase):
    def test_edge_without_an_outline_or_darkest_shade_is_caught(self):
        frames = [synth.frame(ring="dough-1", fill="dough-3") for _ in range(synth.FRAMES)]
        self.assertBreaksOnly(self.sheet(frames), 8)

    def test_darkest_shade_edge_counts_as_outline(self):
        frames = [synth.frame(ring="wood-3", fill="wood-1") for _ in range(synth.FRAMES)]
        self.assertEqual(self.failed(self.sheet(frames)), set())

    def test_seamless_tile_is_exempt_because_its_edges_are_seams(self):
        frames = [synth.frame(ring="dough-1", fill="dough-3") for _ in range(synth.FRAMES)]
        meta = synth.good_meta()
        self.assertEqual(self.failed(self.sheet(frames, meta)), {8})
        meta["tile"] = True
        self.assertEqual(self.failed(self.sheet(frames, meta, name="ui_tile_test")), set())

    def test_ninety_percent_threshold(self):
        frames = synth.good_frames()
        # 56 edge pixels per frame; 7 light ones leave 87.5%, 4 leave 92.9%.
        for x in range(4, 11):
            frames[0][3, x, :3] = synth.colour("steel-1")
        self.assertIn(8, self.failed(self.sheet(frames)))
        frames = synth.good_frames()
        for x in range(4, 8):
            frames[0][3, x, :3] = synth.colour("steel-1")
        self.assertEqual(self.failed(self.sheet(frames)), set())


class Check9Reference(CheckCase):
    def test_true_pixel_art_at_the_logical_size_passes(self):
        png = synth.write_reference(self.dir, synth.reference_image())
        report = check_sheet(png, palette=synth.PALETTE)
        self.assertTrue(report.ok, format_report(report))
        self.assertEqual([r.status for r in report.results if r.id == 9], [PASS])

    def test_enlarged_image_at_the_right_size_is_caught(self):
        png = synth.write_reference(self.dir, synth.reference_image(upscale=2))  # 640x360 made of 2x2 blocks
        self.assertBreaksOnly(png, 9)

    def test_wrong_size_is_caught(self):
        png = synth.write_reference(self.dir, synth.reference_image(size=(639, 360)))
        self.assertBreaksOnly(png, 9)

    def test_unknown_logical_size_is_caught(self):
        png = synth.write_reference(self.dir, synth.reference_image(), name="R99-test.png")
        report = check_sheet(png, kind="reference", palette=synth.PALETTE)
        self.assertIn(9, {r.id for r in report.results if r.status == FAIL})
        report = check_sheet(png, kind="reference", logical=(640, 360), palette=synth.PALETTE)
        self.assertTrue(report.ok, format_report(report))


class CommandLine(CheckCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CHECK_CLI), *args], capture_output=True, text=True, encoding="utf-8")

    def test_exit_code_is_zero_for_a_good_sheet_and_non_zero_for_a_bad_one(self):
        good = self.sheet()
        result = self.run_cli(str(good))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        frames = synth.good_frames()
        frames[0][12, 8, :3] = (1, 2, 3)
        bad = synth.write_sheet(self.dir / "bad", frames, synth.good_meta())
        result = self.run_cli(str(bad), "--json", str(self.dir / "report.json"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stdout)
        self.assertIn("outside the master palette", result.stdout)
        self.assertTrue((self.dir / "report.json").exists())

    def test_unreadable_kind_is_reported_not_crashed(self):
        png = synth.write_sheet(self.dir, synth.good_frames(), synth.good_meta(), "mystery")
        other = png.parent.parent / "mystery.png"
        png.rename(other)
        result = self.run_cli(str(other))
        self.assertEqual(result.returncode, 1)
        self.assertIn("pass --kind", result.stdout)

    def test_missing_path_exits_non_zero(self):
        self.assertEqual(self.run_cli(str(self.dir / "nope.png")).returncode, 1)


if __name__ == "__main__":
    unittest.main()
