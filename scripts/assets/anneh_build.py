#!/usr/bin/env python3
"""Build the ten Anneh Rajan sheets (task 07) from the raw pose-board edits.
Usage: python scripts/assets/anneh_build.py [--raw DIR] [--out-dir DIR] [sheet ...]
Per sheet: take the cut cells of each chunk (optionally with --recentre or --shift), join them, close the narrow
background-coloured slits the model leaves inside hair and cloth (`prefill`), then run process.py at the one fixed scale
(--scale 6, a 384x480 source cell is exactly one 64x80 frame) so Anneh is the same size in every sheet.
Loops: the five looping sheets are then rebuilt from locked pixels by scripts/art/anneh_loops.py (task 07, critic round 1).
The raw files live in the main checkout's git-ignored assets/_raw/task-20261129-07.
"""
from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_log  # noqa: E402
import pose_board  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TASK = "task-20261129-07"
SCALE = 6
MAGENTA = np.array([255, 0, 255])

# sheet -> frames, fps, loop, squashFrames, chunks [(chunk, take, {"range": (a, b), "recentre": bool, "shift": [(i, dx)]})]
SHEETS: dict[str, dict] = {
    "anneh_idle_flip": {"frames": 6, "fps": 8, "loop": True, "squash": [], "chunks": [("idle_flip_a", 1, {}), ("idle_flip_b", 1, {})]},
    "anneh_walk": {"frames": 6, "fps": 10, "loop": True, "squash": [], "chunks": [("walk_a", 1, {}), ("walk_b", 1, {})]},
    "anneh_windup": {"frames": 3, "fps": 12, "loop": False, "squash": [], "chunks": [("windup", 2, {})]},
    "anneh_throw": {"frames": 3, "fps": 16, "loop": False, "squash": [], "chunks": [("throw", 3, {})]},
    "anneh_react_drop": {"frames": 3, "fps": 10, "loop": False, "squash": [], "scale": 6.5, "chunks": [("react_drop", 2, {})]},
    "anneh_amuk_transform": {"frames": 6, "fps": 12, "loop": False, "squash": [], "chunks": [("amuk_transform_a", 1, {}), ("amuk_transform_b", 2, {})]},
    "anneh_amuk_idle": {"frames": 4, "fps": 12, "loop": True, "squash": [], "dx": [-6, 6, -6, 6], "chunks": [("amuk_idle", 1, {})]},
    "anneh_rapid_throw": {"frames": 4, "fps": 20, "loop": True, "squash": [], "chunks": [("rapid_throw", 1, {})]},
    "anneh_pant": {"frames": 4, "fps": 8, "loop": True, "squash": [], "chunks": [("pant", 1, {})]},
    "anneh_happy": {"frames": 4, "fps": 8, "loop": False, "squash": [], "chunks": [("happy", 1, {})]},
}
LOOP_SHEETS = ("anneh_idle_flip", "anneh_walk", "anneh_amuk_idle", "anneh_rapid_throw", "anneh_pant")  # rebuilt in anneh_loops.py
CONFIG = Path(__file__).with_name("anneh_build.json")  # optional overrides written by the builder: {"sheet": {...}}


def _closed_fill(mask: np.ndarray, key: np.ndarray, radius: int) -> np.ndarray:
    pad = radius + 2
    yy, xx = np.ogrid[-radius:radius + 1, -radius:radius + 1]
    disk = (yy * yy + xx * xx) <= radius * radius
    closed = ndimage.binary_closing(np.pad(mask, pad, constant_values=False), structure=disk)[pad:-pad, pad:-pad]
    return closed & key


def prefill(img: Image.Image, radius: int = 4, hair_radius: int = 13, head_rows: int = 190) -> Image.Image:
    """Fill background-coloured slits that sit between drawn pixels with the nearest drawn colour. The model draws hair
    strands and the sarong knot with magenta gaps. Everywhere: slits up to 2*radius+1 source px. In the top `head_rows`
    rows of each 384 px cell: wider slits (2*hair_radius+1) that lie between dark brown hair pixels."""
    rgb = np.asarray(img.convert("RGB")).astype(int)
    key = np.abs(rgb - MAGENTA).sum(axis=2) < 150
    fg = ~key
    fill = _closed_fill(fg, key, radius)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    luma = 0.3 * r + 0.59 * g + 0.11 * b
    hair = fg & (luma < 115) & (r >= 40) & (r - b >= 18) & (r >= g)
    for x0 in range(0, rgb.shape[1], 384):
        cell = np.zeros(fg.shape, dtype=bool)
        rows = np.where(fg[:, x0:x0 + 384].any(axis=1))[0]
        if not len(rows):
            continue
        cell[rows.min():rows.min() + head_rows, x0:x0 + 384] = True
        fill |= _closed_fill(hair & cell, key & cell, hair_radius)
    if not fill.any():
        return img.convert("RGB")
    _, (iy, ix) = ndimage.distance_transform_edt(key, return_indices=True)
    out = rgb.copy()
    out[fill] = rgb[iy[fill], ix[fill]]
    return Image.fromarray(out.astype(np.uint8), "RGB")

def silhouette_heights(png: Path, frames: int) -> list[int]:
    a = np.asarray(Image.open(png).convert("RGBA"))[..., 3] > 0
    fw = a.shape[1] // frames
    out = []
    for i in range(frames):
        rows = np.where(a[:, i * fw:(i + 1) * fw].any(axis=1))[0]
        out.append(int(rows.max() - rows.min() + 1) if len(rows) else 0)
    return out


def squash_frames(heights: list[int], tol: int = 2) -> list[int]:
    """Frames outside the 2 px height window that holds most frames (ties: the lowest window start)."""
    best = max(range(min(heights), max(heights) + 1), key=lambda lo: (sum(lo <= h <= lo + tol for h in heights), -lo))
    return [i for i, h in enumerate(heights) if not best <= h <= best + tol]

def shift_cells(strip: Image.Image, dx: list[int] | None) -> Image.Image:
    """Move each 384 px cell sideways by dx[i] source px (6 px = 1 game px), for a shake the model drew too faintly."""
    if not dx:
        return strip
    out = Image.new("RGBA", strip.size, (255, 0, 255, 255))
    for i, d in enumerate(dx):
        out.paste(strip.crop((i * 384, 0, (i + 1) * 384, strip.height)), (i * 384 + d, 0))
    return out

def load_cells(raw: Path, chunk: str, take: int, opts: dict) -> Image.Image:
    cid = f"{chunk}.take{take}"
    if not (opts.get("recentre") or opts.get("shift")):
        im = Image.open(raw / f"{cid}.cells.png").convert("RGBA")
    else:
        layout = json.loads((raw / "boards" / f"{cid}.layout.json").read_text(encoding="utf-8"))
        for i, dx in opts.get("shift", []):
            layout["cells"][i][0] += dx
            layout["cells"][i][2] += dx
        edit = Image.open(raw / f"{cid}.png")
        im = pose_board.cut_cells_recentred(edit, layout) if opts.get("recentre") else pose_board.cut_cells(edit, layout)
    if opts.get("range"):
        a, b = opts["range"]
        im = pose_board.select_range(im, im.width // 384, a, b)
    return im


def build(name: str, raw: Path, out_dir: Path, report_dir: Path) -> int:
    cfg = dict(SHEETS[name])
    if CONFIG.exists():
        cfg.update(json.loads(CONFIG.read_text(encoding="utf-8")).get(name, {}))
    strips = [load_cells(raw, c, t, o) for c, t, o in cfg["chunks"]]
    strip = pose_board.join_strips(strips)
    assert strip.width == 384 * cfg["frames"], (name, strip.size, cfg["frames"])
    src = raw / "built" / f"{name}.src.png"
    src.parent.mkdir(parents=True, exist_ok=True)
    strip = shift_cells(strip, cfg.get("dx"))
    prefill(strip).save(src)
    report_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(ROOT / "scripts/assets/process.py"), str(src), "--name", name, "--kind", "character",
           "--frames", str(cfg["frames"]), "--frame-size", "64x80", "--scale", str(cfg.get("scale", SCALE)), "--fps", str(cfg["fps"]),
           "--loop", "true" if cfg["loop"] else "false", "--key", "magenta", "--key-enclosed", "100000000",
           "--out-dir", str(out_dir), "--report", str(report_dir / f"{name}.process.json"), "--overwrite"]
    # No height normalisation: it would rescale single frames and break the one fixed scale (same size in every sheet).
    cmd += ["--normalize-height", "false"]
    if cfg.get("extra_args"):
        cmd += cfg["extra_args"]
    squash = list(cfg["squash"])
    for attempt in range(2):
        run = cmd + (["--squash", ",".join(str(i) for i in squash)] if squash else [])
        proc = subprocess.run(run, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            print(proc.stdout[-2000:], proc.stderr[-2000:])
            return proc.returncode
        heights = silhouette_heights(out_dir / f"{name}.png", cfg["frames"])
        auto = squash_frames(heights)
        if attempt == 0 and auto and not cfg["squash"]:
            squash = auto  # frames that change height on purpose (stretch, crouch, raised arms) are listed in squashFrames
            continue
        break
    rep = json.loads((report_dir / f"{name}.process.json").read_text(encoding="utf-8"))
    print(f"{name}: ok, warnings: {rep.get('warnings')}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sheets", nargs="*")
    ap.add_argument("--raw", type=Path, default=gen_log.main_checkout(ROOT) / "assets" / "_raw" / TASK)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "assets" / "sprites" / "characters")
    ap.add_argument("--report-dir", type=Path, default=ROOT / "progress" / "evidence" / TASK / "process")
    a = ap.parse_args(argv)
    rc = 0
    names = a.sheets or list(SHEETS)
    stage = a.raw / "built" / "sheets"  # processed sheets straight from process.py, before the loop rebuild
    for name in names:
        rc |= build(name, a.raw, stage, a.report_dir)
    if rc:
        return rc
    # The five looping sheets are rebuilt from locked pixels (scripts/art/anneh_loops.py); the others are copied.
    loops = [n for n in names if n in LOOP_SHEETS]
    a.out_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name not in LOOP_SHEETS:
            shutil.copyfile(stage / f"{name}.png", a.out_dir / f"{name}.png")
            shutil.copyfile(stage / f"{name}.json", a.out_dir / f"{name}.json")
    if loops:
        rc |= subprocess.run([sys.executable, str(ROOT / "scripts/art/anneh_loops.py"), "--src", str(stage), "--out", str(a.out_dir), *loops]).returncode
    return rc


if __name__ == "__main__":
    sys.exit(main())
