"""Preview GIFs play at the fps in the sheet JSON."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import synth
from pixelart import preview

PREVIEW_CLI = synth.ROOT / "scripts" / "assets" / "preview.py"


def varied_frames(n: int):
    frames = []
    for i in range(n):
        f = synth.frame()
        f[10 + i % 5, 6, :3] = synth.colour("red-2")  # make every frame different so none is merged
        f[14, 5 + i % 6, :3] = synth.colour("blue-2")
        frames.append(f)
    return frames


class Durations(unittest.TestCase):
    def test_loop_length_matches_the_fps_even_when_a_frame_is_not_a_multiple_of_10_ms(self):
        for frames, fps in [(8, 16), (4, 14), (6, 12), (8, 20), (3, 7), (4, 10)]:
            d = preview.frame_durations_ms(frames, fps)
            self.assertTrue(all(v >= preview.MIN_FRAME_MS for v in d), d)
            self.assertAlmostEqual(sum(d), frames * 1000 / fps, delta=5, msg=f"{frames}@{fps}: {d}")

    def test_unroll_brings_the_speed_error_under_a_fifth_of_a_percent(self):
        repeats = preview.unroll_count(4, 14)
        total = sum(preview.frame_durations_ms(4 * repeats, 14))
        self.assertLess(abs(total - repeats * 4 * 1000 / 14) / (repeats * 4 * 1000 / 14), 0.002)

    def test_gifs_cannot_play_faster_than_50_fps(self):
        with self.assertRaises(ValueError):
            preview.frame_durations_ms(4, 60)


class Gif(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def sheet(self, frames: int, fps: float, loop: bool = True) -> Path:
        meta = synth.good_meta()
        meta.update(frames=frames, fps=fps, loop=loop)
        return synth.write_sheet(self.dir, varied_frames(frames), meta, "hero_run")

    def test_each_sheet_plays_at_its_own_json_fps(self):
        for frames, fps in [(4, 14), (8, 16), (6, 12), (4, 10)]:
            png = self.sheet(frames, fps)
            gif = preview.write_gif(png, self.dir / "_preview")
            ok, text = preview.verify_gif(png, gif)
            self.assertTrue(ok, text)
            timing = preview.read_gif_timing(gif)
            self.assertAlmostEqual(timing["frames"] * 1000 / timing["totalMs"], fps, delta=fps * 0.005, msg=text)

    def test_loop_flag_is_written(self):
        looping = preview.write_gif(self.sheet(4, 10, loop=True), self.dir / "a")
        once = preview.write_gif(self.sheet(4, 10, loop=False), self.dir / "b")
        self.assertTrue(preview.read_gif_timing(looping)["loopForever"])
        self.assertFalse(preview.read_gif_timing(once)["loopForever"])

    def test_one_shot_sheets_pass_verify_within_the_10_ms_delay_step(self):
        for frames, fps in [(3, 16), (2, 12), (5, 12), (4, 14), (2, 16)]:
            png = self.sheet(frames, fps, loop=False)
            ok, text = preview.verify_gif(png, preview.write_gif(png, self.dir / "_preview"))
            self.assertTrue(ok, text)

    def test_one_shot_that_is_really_too_slow_still_fails_verify(self):
        png = self.sheet(4, 10, loop=False)
        gif = preview.write_gif(png, self.dir / "_preview")
        meta = json.loads(png.with_suffix(".json").read_text())
        meta["fps"] = 12
        png.with_suffix(".json").write_text(json.dumps(meta))
        gif2 = preview.write_gif(png, self.dir / "_other")
        self.assertFalse(preview.verify_gif(png, gif)[0])
        self.assertTrue(preview.verify_gif(png, gif2)[0])

    def test_verify_catches_a_gif_that_no_longer_matches_the_json(self):
        png = self.sheet(4, 10)
        gif = preview.write_gif(png, self.dir / "_preview")
        meta = json.loads(png.with_suffix(".json").read_text())
        meta["fps"] = 20
        png.with_suffix(".json").write_text(json.dumps(meta))
        ok, text = preview.verify_gif(png, gif)
        self.assertFalse(ok)
        self.assertIn("JSON says 20", text)

    def test_single_frame_sheets_get_no_gif_but_are_in_the_contact_sheet(self):
        meta = synth.good_meta()
        meta.update(frames=1)
        png = synth.write_sheet(self.dir, [synth.frame()], meta, "item_roti")
        with self.assertRaises(ValueError):
            preview.write_gif(png, self.dir / "_preview")
        out = preview.contact_sheet([png], self.dir / "_preview" / "_contact-sheet.png")
        self.assertTrue(out.exists())

    def test_command_line_writes_gif_and_contact_sheet_and_verifies(self):
        png = self.sheet(8, 16)
        out_dir = self.dir / "_preview"
        run = subprocess.run([sys.executable, str(PREVIEW_CLI), str(png), "--out-dir", str(out_dir)],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertTrue((out_dir / "hero_run.gif").exists())
        self.assertTrue((out_dir / "_contact-sheet.png").exists())
        again = subprocess.run([sys.executable, str(PREVIEW_CLI), str(png), "--out-dir", str(out_dir), "--verify"],
                               capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn("16 fps", again.stdout)


if __name__ == "__main__":
    unittest.main()
