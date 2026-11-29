"""Process pipeline: grid detection, snapping, background removal and an end-to-end run that passes `check`."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

import synth
from pixelart import bg, grid as gridmod, meta as metamod
from pixelart.checks import check_sheet, format_report
from pixelart.pipeline import Options, PipelineError, process_image, write_result

MAGENTA = np.array([255, 0, 255], dtype=np.uint8)


def textured_frames() -> list[np.ndarray]:
    return [synth.textured_frame(seed=i) for i in range(synth.FRAMES)]


def fake_ai_strip(frames: list[np.ndarray], block: float = 12.0, pad: int = 3, seed: int = 3) -> np.ndarray:
    """Pixel art the way an image model paints it: blocks of about `block` px, blurred, noisy, on magenta."""
    art = np.concatenate(frames, axis=1)
    h, w = art.shape[:2]
    canvas = np.zeros((h + 2 * pad, w + 2 * pad, 4), dtype=np.uint8)
    canvas[pad : pad + h, pad : pad + w] = art
    rgb = np.where(canvas[..., 3:4] > 0, canvas[..., :3], MAGENTA).astype(np.uint8)
    size = (round(rgb.shape[0] * block), round(rgb.shape[1] * block))
    big = np.asarray(Image.fromarray(rgb).resize(size[::-1], Image.Resampling.NEAREST))
    blurred = ndimage.gaussian_filter(big.astype(np.float32), sigma=(block / 8, block / 8, 0))
    noisy = blurred + np.random.default_rng(seed).normal(0, 4, blurred.shape)
    return np.clip(noisy, 0, 255).astype(np.uint8)


class GridDetection(unittest.TestCase):
    def test_finds_the_block_size_of_blurred_noisy_pixel_art(self):
        rgb = fake_ai_strip(textured_frames(), block=12.0)
        opaque, key = bg.source_opacity(rgb, "magenta")
        found = gridmod.detect_grid(rgb, opaque)
        self.assertIsNotNone(found.x)
        self.assertIsNotNone(found.y)
        self.assertAlmostEqual(found.x.scale, 12.0, delta=0.4)  # type: ignore[union-attr]
        self.assertAlmostEqual(found.y.scale, 12.0, delta=0.4)  # type: ignore[union-attr]

    def test_prefers_the_whole_block_over_its_half(self):
        rgb = fake_ai_strip(textured_frames(), block=10.0)
        opaque, _ = bg.source_opacity(rgb, "magenta")
        found = gridmod.detect_grid(rgb, opaque)
        self.assertGreater(found.x.scale, 8.0)  # type: ignore[union-attr]

    def test_flat_image_has_no_grid(self):
        rgb = np.full((200, 200, 3), 120, dtype=np.uint8)
        self.assertFalse(gridmod.detect_grid(rgb).found)

    def test_snap_recovers_the_original_pixels(self):
        frames = textured_frames()
        rgb = fake_ai_strip(frames, block=12.0)
        opaque, _ = bg.source_opacity(rgb, "magenta")
        native, native_opaque = gridmod.snap(rgb, opaque, gridmod.detect_grid(rgb, opaque))
        original = np.concatenate(frames, axis=1)
        h, w = original.shape[:2]
        # find the offset of the art inside the padded native grid
        best = 0.0
        for dy in range(native.shape[0] - h + 1):
            for dx in range(native.shape[1] - w + 1):
                window = native_opaque[dy : dy + h, dx : dx + w]
                best = max(best, float((window == (original[..., 3] > 0)).mean()))
        self.assertGreater(best, 0.97)


class BackgroundRemoval(unittest.TestCase):
    def test_only_border_connected_key_colour_is_removed(self):
        rgb = np.zeros((20, 20, 3), dtype=np.uint8)
        rgb[:] = MAGENTA
        rgb[5:15, 5:15] = (200, 120, 40)
        rgb[8:10, 8:10] = MAGENTA  # a magenta hole inside the sprite stays opaque
        mask = bg.background_mask(rgb, (255, 0, 255))
        self.assertTrue(mask[0, 0])
        self.assertFalse(mask[6, 6])
        self.assertFalse(mask[8, 8])

    def test_small_enclosed_pockets_are_removed_on_request_but_big_ones_stay(self):
        rgb = np.full((40, 40, 3), MAGENTA, dtype=np.uint8)
        rgb[4:36, 4:36] = (200, 120, 40)
        rgb[8:10, 8:10] = MAGENTA  # 4 px pocket: a gap between letters
        rgb[16:30, 16:30] = MAGENTA  # 196 px pocket: a pink badge fill
        mask = bg.background_mask(rgb, (255, 0, 255), enclosed=50)
        self.assertTrue(mask[8, 8])
        self.assertFalse(mask[20, 20])
        self.assertFalse(bg.background_mask(rgb, (255, 0, 255))[8, 8])

    def test_auto_key_uses_the_border_colour(self):
        rgb = np.full((10, 10, 3), (0, 255, 0), dtype=np.uint8)
        rgb[3:7, 3:7] = (10, 10, 10)
        opaque, key = bg.source_opacity(rgb, "auto")
        self.assertEqual(key, (0, 255, 0))
        self.assertEqual(int(opaque.sum()), 16)


class EndToEnd(unittest.TestCase):
    def test_generated_strip_comes_out_aligned_palette_locked_and_passes_check(self):
        frames = textured_frames()
        rgb = fake_ai_strip(frames, block=12.0)
        opts = Options(name="hero_run", kind="character", frame_size=(synth.FW, synth.FH), frames=synth.FRAMES,
                       fps=10, key="magenta", scale=1.0)
        result = process_image(rgb, opts, synth.PALETTE)
        self.assertEqual(result.rgba.shape, (synth.FH, synth.FW * synth.FRAMES, 4))
        original = np.concatenate(frames, axis=1)
        agreement = (result.rgba == original).all(axis=2).mean()
        self.assertGreater(agreement, 0.95, f"only {agreement:.1%} of pixels match the source art")
        self.assertEqual(result.meta["frameWidth"], synth.FW)
        self.assertEqual(result.meta["frames"], synth.FRAMES)
        self.assertEqual(metamod.validate_meta(result.meta), [])
        with tempfile.TemporaryDirectory() as tmp:
            png, _ = write_result(result, Path(tmp) / "characters", "hero_run")
            report = check_sheet(png, palette=synth.PALETTE)
            self.assertTrue(report.ok, format_report(report))

    def test_frames_are_aligned_on_one_baseline_even_when_the_source_is_not(self):
        frames = [synth.textured_frame(3, 22, 1), synth.textured_frame(1, 19, 2), synth.textured_frame(3, 22, 3)]
        rgb = fake_ai_strip(frames, block=12.0)
        opts = Options(name="hero_run", kind="character", frame_size=(synth.FW, synth.FH), frames=3, fps=10,
                       key="magenta", scale=1.0, normalize_height=False)
        result = process_image(rgb, opts, synth.PALETTE)
        bottoms = []
        for i in range(3):
            alpha = result.rgba[:, i * synth.FW : (i + 1) * synth.FW, 3] > 0
            bottoms.append(int(np.nonzero(alpha.any(axis=1))[0][-1]))
        self.assertEqual(len(set(bottoms)), 1, bottoms)

    def test_height_normalisation_levels_frames_within_two_pixels(self):
        frames = [synth.textured_frame(3, 22, 1), synth.textured_frame(5, 22, 2), synth.textured_frame(3, 22, 3)]
        rgb = fake_ai_strip(frames, block=12.0)
        opts = Options(name="hero_run", kind="character", frame_size=(synth.FW, synth.FH), frames=3, fps=10, key="magenta")
        result = process_image(rgb, opts, synth.PALETTE)
        with tempfile.TemporaryDirectory() as tmp:
            png, _ = write_result(result, Path(tmp) / "characters", "hero_run")
            report = check_sheet(png, palette=synth.PALETTE)
            self.assertTrue(report.ok, format_report(report))

    def test_item_and_background_kinds(self):
        item = fake_ai_strip([synth.textured_frame()], block=10.0)
        result = process_image(item, Options(name="item_test", kind="item", frame_size=(24, 24), key="magenta"), synth.PALETTE)
        self.assertEqual(result.rgba.shape, (24, 24, 4))
        wall = (np.random.default_rng(5).integers(0, 255, (400, 1000, 3))).astype(np.uint8)
        result = process_image(wall, Options(name="bg_test", kind="background", frame_size=(864, 360)), synth.PALETTE)
        self.assertEqual(result.rgba.shape, (360, 864, 4))
        self.assertTrue((result.rgba[..., 3] == 255).all())
        with tempfile.TemporaryDirectory() as tmp:
            png, _ = write_result(result, Path(tmp), "bg_test")
            self.assertTrue(check_sheet(png, palette=synth.PALETTE).ok)

    def test_blank_input_is_a_clear_error(self):
        rgb = np.full((100, 100, 3), MAGENTA, dtype=np.uint8)
        with self.assertRaises(PipelineError):
            process_image(rgb, Options(name="item_x", kind="item", frame_size=(24, 24), key="magenta"), synth.PALETTE)


class Naming(unittest.TestCase):
    def test_kind_comes_from_the_name_or_folder(self):
        cases = {"item_roti_canai.png": "item", "hazard_bomb.png": "hazard", "vfx_explosion.png": "vfx",
                 "icon_heart.png": "icon", "ui_panel_songket.png": "ui", "bg_mamak_wall.png": "background",
                 "R05-gameplay-early.desktop.png": "reference", "ali_run.png": None}
        for name, kind in cases.items():
            self.assertEqual(metamod.infer_kind(Path(name)), kind, name)
        self.assertEqual(metamod.infer_kind(Path("assets/sprites/characters/ali_run.png")), "character")

    def test_palette_matches_design_section_4(self):
        self.assertEqual(len(synth.PALETTE), 88)
        self.assertIn("ink-warm", synth.PALETTE.names)
        self.assertEqual(tuple(synth.colour("ink-warm")), (0x2B, 0x1B, 0x17))


class ProcessCli(unittest.TestCase):
    """Invalid metadata inputs must exit non-zero and write nothing (a later `check` would reject the output)."""

    def run_cli(self, *extra: str) -> tuple[int, list[str]]:
        import contextlib
        import io
        import process as process_cli
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "raw.png"
            Image.fromarray(fake_ai_strip([synth.textured_frame()], block=10.0)).save(src)
            out = Path(tmp) / "out"
            argv = [str(src), "--name", "item_test", "--frame-size", "24x24", "--key", "magenta", "--out-dir", str(out), *extra]
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                try:
                    code = process_cli.main(argv)
                except SystemExit as exc:
                    code = int(exc.code or 0)
            written = sorted(p.name for p in out.glob("*")) if out.exists() else []
        return code, written

    def test_valid_call_writes_both_files(self):
        code, written = self.run_cli("--fps", "12")
        self.assertEqual(code, 0)
        self.assertEqual(written, ["item_test.json", "item_test.png"])

    def test_bad_values_exit_non_zero_and_write_nothing(self):
        for extra in (("--fps", "0"), ("--fps", "-3"), ("--fps", "nan"), ("--fps", "inf"), ("--frames", "0"),
                      ("--margin", "-1"), ("--scale", "0"), ("--max-colours", "0"), ("--squash", "5")):
            code, written = self.run_cli(*extra)
            self.assertNotEqual(code, 0, extra)
            self.assertEqual(written, [], extra)


if __name__ == "__main__":
    unittest.main()