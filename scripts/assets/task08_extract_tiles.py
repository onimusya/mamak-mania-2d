#!/usr/bin/env python3
"""Extract anchor tiles for task-20261129-08.
For each character, splits the .cells.png strip into stand_crop, action_crop, face_crop,
then runs process.py to create the tile_snapped version.
Usage: python scripts/assets/task08_extract_tiles.py
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TASK = "task-20261129-08"
RAW = ROOT / "assets" / "_raw" / TASK
MAGENTA = (255, 0, 255, 255)

# Character → (cell_w, cell_h, frame_size, k, process_scale)
# cell dimensions are frame_size * k
CHARS = {
    "ateh":   ("64x80",  6,  6),   # cells 384x480, scale 6
    "oyen":   ("32x24", 12, 12),   # cells 384x288, scale 12
    "cust_a": ("48x64",  8,  8),   # cells 384x512, scale 8
    "cust_b": ("48x64",  8,  8),
    "cust_c": ("48x64",  8,  8),
    "cust_d": ("48x64",  8,  8),
    "burger": ("64x80",  6,  6),
}

PYTHON = sys.executable


def split_cells(cells_png: Path, n_cells: int, cell_w: int, cell_h: int) -> list[Image.Image]:
    img = Image.open(cells_png).convert("RGBA")
    result = []
    for i in range(n_cells):
        x0 = i * cell_w
        cell = img.crop((x0, 0, x0 + cell_w, cell_h))
        result.append(cell)
    return result


def run_process(src: Path, name: str, frame_size: str, scale: int, out_dir: Path) -> int:
    fw, fh = (int(v) for v in frame_size.split("x"))
    cmd = [PYTHON, "scripts/assets/process.py", str(src), "--name", name,
           "--kind", "character", "--frames", "1",
           "--frame-size", f"{fw}x{fh}",
           "--scale", str(scale), "--key", "magenta", "--key-holes",
           "--loop", "false",
           "--fps", "1",
           "--out-dir", str(out_dir), "--overwrite"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        print(f"  process error: {r.stdout[-400:]} {r.stderr[-200:]}", file=sys.stderr)
    return r.returncode


def main() -> int:
    for char, (frame_size, k, snap_scale) in CHARS.items():
        fw, fh = (int(v) for v in frame_size.split("x"))
        cell_w, cell_h = fw * k, fh * k
        cells_png = RAW / f"{char}_anchor.take1.cells.png"
        if not cells_png.exists():
            print(f"  SKIP {char}: {cells_png.name} not found")
            continue

        tile_dir = RAW / "anchor" / char
        tile_dir.mkdir(parents=True, exist_ok=True)

        # Determine how many cells the strip has
        img_w = Image.open(cells_png).width
        n_cells = img_w // cell_w
        if n_cells < 1:
            print(f"  ERROR {char}: unexpected strip width {img_w}")
            continue

        cells = split_cells(cells_png, n_cells, cell_w, cell_h)

        # Save tiles
        stand_path = tile_dir / "stand_crop.png"
        cells[0].save(stand_path)
        if n_cells >= 2:
            cells[1].save(tile_dir / "action_crop.png")
        if n_cells >= 3:
            cells[2].save(tile_dir / "face_crop.png")

        # Create a small single-frame PNG for process.py (just the stand_crop)
        snap_src = tile_dir / "stand_for_snap.png"
        cells[0].save(snap_src)
        snap_out = tile_dir / "tile_snapped.png"
        # Run process.py on the stand_crop to get the game-size snapped version
        # The output goes to tile_dir/stand_for_snap.png → tile_dir/stand_for_snap_snapped.png
        # We'll use --out-dir and rename
        rc = run_process(snap_src, "tile_snapped_src", frame_size, snap_scale, tile_dir)
        # process.py writes tile_snapped_src.png in tile_dir
        snapped = tile_dir / "tile_snapped_src.png"
        if snapped.exists():
            snapped.rename(snap_out)
            (tile_dir / "tile_snapped_src.json").unlink(missing_ok=True)
            print(f"  {char}: tiles saved ({n_cells} cells, snap scale {snap_scale})")
        else:
            # Fallback: just copy the small stand crop
            cells[0].save(snap_out)
            print(f"  {char}: tiles saved (snap fallback)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
