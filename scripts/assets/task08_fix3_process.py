#!/usr/bin/env python3
"""Task-20261129-08 Iteration 2: process take2 raw outputs into game sprites.

For each new raw PNG (take2):
1. Extract cells using the existing board layout JSON
2. Build the processed game sprite using process.py
3. For burger_rush: remove blanket squashFrames (was [0,1,2,3], now only genuinely squashed frames)
4. Rebuild custa_watch from new custa_cheer frame 0

Also handles the JSON squashFrames fix for burger_rush.

Usage:
  python scripts/assets/task08_fix3_process.py [--check]
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]  # worktree root
MAIN_CHECKOUT = ROOT.parent.parent
TASK = "task-20261129-08"
RAW = MAIN_CHECKOUT / "assets" / "_raw" / TASK
BOARDS = RAW / "boards"
OUT_DIR = ROOT / "assets" / "sprites" / "characters"
PYTHON = sys.executable

MAGENTA = (255, 0, 255, 255)

# Sheets to process from take2 raw files
# (raw_png_id, board_layout_id, sheet_name, fps, loop, frame_size, scale, squash, ground)
SHEETS = [
    ("burger_rush.take2",   "burger_rush.take1",   "burger_rush",  20, True,  "64x80", 6, "",    True),
    ("cust_a_anchor.take2", "cust_a_anchor.take1", None,           None,None, "48x64", 8, None,  None),  # anchor only, no sprite
    ("custa_cheer.take2",   "custa_cheer.take1",   "custa_cheer",  10, True,  "48x64", 8, "",    True),
    ("custa_duck.take2",    "custa_duck.take1",     "custa_duck",   12, False, "48x64", 8, "0,1,2",    False),
    ("custa_groan.take2",   "custa_groan.take1",    "custa_groan",   8, False, "48x64", 8, "",    True),
]


def extract_cells(raw_png: Path, layout_json: Path) -> Path | None:
    """Extract cells from a raw generation PNG using the board layout."""
    if not raw_png.exists():
        print(f"  ERROR: {raw_png.name} not found", file=sys.stderr)
        return None
    if not layout_json.exists():
        print(f"  ERROR: layout {layout_json.name} not found", file=sys.stderr)
        return None
    with open(layout_json, encoding="utf-8") as f:
        layout = json.load(f)

    img = Image.open(raw_png).convert("RGBA")
    cells = layout["cells"]
    fw, fh = layout["frame"][0] * layout["k"], layout["frame"][1] * layout["k"]

    # Build strip of extracted cells
    n = len(cells)
    strip = Image.new("RGBA", (fw * n, fh), MAGENTA)
    for i, (x0, y0, x1, y1) in enumerate(cells):
        cell = img.crop((x0, y0, x1, y1))
        cell_w, cell_h = cell.size
        # Crop to inner content (remove outline/border - inset from layout)
        inset = layout.get("inset", 3)
        cell = cell.crop((inset, inset, cell_w - inset, cell_h - inset))
        # Resize to expected frame size (should already be close)
        cell = cell.resize((fw, fh), Image.NEAREST)
        strip.paste(cell, (i * fw, 0))

    out_path = RAW / f"{raw_png.stem}.cells.png"
    strip.save(out_path)
    return out_path


def run_process(cells_png: Path, sheet_name: str, fps: int, loop: bool,
                frame_size: str, scale: int, squash: str, ground: bool) -> int:
    fw, fh = (int(v) for v in frame_size.split("x"))
    img = Image.open(cells_png)
    n_frames = img.width // (fw * scale)
    cmd = [
        PYTHON, "scripts/assets/process.py", str(cells_png),
        "--name", sheet_name,
        "--kind", "character",
        "--frames", str(n_frames),
        "--frame-size", frame_size,
        "--scale", str(scale),
        "--key", "magenta", "--key-holes",
        "--fps", str(fps),
        "--loop", "true" if loop else "false",
        "--ground", "true" if ground else "false",
        "--out-dir", str(OUT_DIR),
        "--overwrite",
    ]
    if squash:
        cmd += ["--squash", squash]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        for line in (r.stdout + r.stderr).splitlines():
            if any(w in line.lower() for w in ["error", "fail", "warn"]):
                print(f"    {line}")
    return r.returncode


def rebuild_custa_watch() -> bool:
    """Rebuild custa_watch from custa_cheer frame 0 (new, newspaper-aware version)."""
    cheer_png = OUT_DIR / "custa_cheer.png"
    if not cheer_png.exists():
        print("  SKIP custa_watch: custa_cheer.png not found")
        return False

    meta = json.loads(cheer_png.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(cheer_png).convert("RGBA")
    fw, fh = meta["frameWidth"], meta["frameHeight"]
    frame0 = np.asarray(img.crop((0, 0, fw, fh))).copy()

    # Blink frame: darken the eye-white pixels (same method as task08_fix_checks.py)
    INK_WARM = (43, 27, 23, 255)
    blink = frame0.copy()
    h, w = blink.shape[:2]
    alpha = blink[:, :, 3]
    opaque_rows = np.where((alpha > 128).any(axis=1))[0]
    if len(opaque_rows):
        top = opaque_rows[0]
        bot = opaque_rows[-1]
        char_h = bot - top
        eye_top = top + max(0, int(char_h * 0.14))
        eye_bot = top + max(1, int(char_h * 0.30))
        region = blink[eye_top:eye_bot, :]
        r, g, b, a = (region[..., i].astype(int) for i in range(4))
        lightness = (r * 299 + g * 587 + b * 114) // 1000
        eye_mask = (lightness > 190) & (a > 128)
        region_copy = region.copy()
        region_copy[eye_mask] = list(INK_WARM)
        blink[eye_top:eye_bot, :] = region_copy

    frames = [frame0, frame0, blink, frame0]
    strip = Image.new("RGBA", (fw * 4, fh), (255, 0, 255, 255))
    for i, arr in enumerate(frames):
        strip.paste(Image.fromarray(arr, "RGBA"), (i * fw, 0))
    strip.save(OUT_DIR / "custa_watch.png")

    watch_meta = {
        "frameWidth": fw, "frameHeight": fh, "frames": 4,
        "fps": 6, "loop": True,
        "anchor": {"x": fw // 2, "y": fh},
        "squashFrames": [], "ground": True,
    }
    (OUT_DIR / "custa_watch.json").write_text(
        json.dumps(watch_meta, indent=1), encoding="utf-8"
    )
    print("  custa_watch: rebuilt from new custa_cheer frame 0")
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Run check.py after processing")
    args = ap.parse_args(argv)

    errors = []
    for (raw_id, layout_id, sheet_name, fps, loop, frame_size, scale, squash, ground) in SHEETS:
        raw_png = RAW / f"{raw_id}.png"
        layout_json = BOARDS / f"{layout_id}.layout.json"

        print(f"\n--- Processing {raw_id} ---")
        cells = extract_cells(raw_png, layout_json)
        if cells is None:
            errors.append(raw_id)
            continue
        print(f"  Extracted cells: {cells.name}")

        if sheet_name is None:
            # Anchor only - save cells for reference, no sprite needed
            print(f"  (anchor only, no sprite output)")
            continue

        rc = run_process(cells, sheet_name, fps, loop, frame_size, scale, squash, ground)
        if rc != 0:
            errors.append(raw_id)
            print(f"  FAILED: process.py returned {rc}")
        else:
            print(f"  OK: {sheet_name}.png")

    # Rebuild custa_watch from new custa_cheer
    print("\n--- Rebuilding custa_watch ---")
    if not rebuild_custa_watch():
        errors.append("custa_watch")

    # Run checks if requested
    if args.check and not errors:
        targets = ["burger_rush", "custa_cheer", "custa_duck", "custa_groan", "custa_watch"]
        for t in targets:
            png = OUT_DIR / f"{t}.png"
            if png.exists():
                r = subprocess.run(
                    [PYTHON, "scripts/assets/check.py", str(png)],
                    capture_output=True, text=True, cwd=ROOT
                )
                print(r.stdout.strip())
                if r.returncode != 0:
                    errors.append(t)

    if errors:
        print(f"\nFailed: {errors}")
        return 1
    print("\nAll sheets processed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
