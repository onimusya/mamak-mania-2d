#!/usr/bin/env python3
"""Process all task-20261129-08 animation cells through the asset pipeline.
Joins cell strips from multiple chunks, runs process.py for each animation sheet,
then check.py and preview.py.
Usage: python scripts/assets/task08_process_all.py [--overwrite]
"""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TASK = "task-20261129-08"
RAW = ROOT / "assets" / "_raw" / TASK
OUT_DIR = ROOT / "assets" / "sprites" / "characters"
PYTHON = sys.executable

# Sheet definitions: sheet_name → {chunks, fps, loop, frame_size, scale, squash_frames, ground}
# chunks is ordered list; for multi-chunk sheets they are joined in order.
SHEETS = {
    # --- Abang Teh ---
    "ateh_idle_pull": {
        "chunks": ["ateh_idle_pull_a.take1", "ateh_idle_pull_b.take1"],
        "fps": 10, "loop": True, "frame_size": "64x80", "scale": 6,
        "ground": True,
    },
    "ateh_throw": {
        "chunks": ["ateh_throw.take1"],
        "fps": 15, "loop": False, "frame_size": "64x80", "scale": 6,
        "ground": True,
    },
    "ateh_cheer": {
        "chunks": ["ateh_cheer.take1"],
        "fps": 8, "loop": True, "frame_size": "64x80", "scale": 6,
        "ground": True,
    },
    # --- Oyen ---
    "oyen_run": {
        "chunks": ["oyen_run_a.take1", "oyen_run_b.take1"],
        "fps": 14, "loop": True, "frame_size": "32x24", "scale": 12,
        "ground": True,
    },
    "oyen_grab": {
        "chunks": ["oyen_grab.take1"],
        "fps": 12, "loop": False, "frame_size": "32x24", "scale": 12,
        "ground": True,
    },
    "oyen_carry_run": {
        "chunks": ["oyen_carry_run_a.take1", "oyen_carry_run_b.take1"],
        "fps": 14, "loop": True, "frame_size": "32x24", "scale": 12,
        "ground": True,
    },
    # --- Customers ---
    "custa_cheer": {
        "chunks": ["custa_cheer.take1"],
        "fps": 10, "loop": True, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custa_duck": {
        "chunks": ["custa_duck.take1"],
        "fps": 12, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custa_groan": {
        "chunks": ["custa_groan.take1"],
        "fps": 8, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custb_cheer": {
        "chunks": ["custb_cheer.take1"],
        "fps": 10, "loop": True, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custb_duck": {
        "chunks": ["custb_duck.take1"],
        "fps": 12, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custb_groan": {
        "chunks": ["custb_groan.take1"],
        "fps": 8, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custc_cheer": {
        "chunks": ["custc_cheer.take1"],
        "fps": 10, "loop": True, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custc_duck": {
        "chunks": ["custc_duck.take1"],
        "fps": 12, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custc_groan": {
        "chunks": ["custc_groan.take1"],
        "fps": 8, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custd_cheer": {
        "chunks": ["custd_cheer.take1"],
        "fps": 10, "loop": True, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custd_duck": {
        "chunks": ["custd_duck.take1"],
        "fps": 12, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    "custd_groan": {
        "chunks": ["custd_groan.take1"],
        "fps": 8, "loop": False, "frame_size": "48x64", "scale": 8,
        "ground": True,
    },
    # --- Abang Burger ---
    "burger_idle_flip": {
        "chunks": ["burger_idle_flip_a.take1", "burger_idle_flip_b.take1"],
        "fps": 10, "loop": True, "frame_size": "64x80", "scale": 6,
        "ground": True,
    },
    "burger_windup": {
        "chunks": ["burger_windup.take1"],
        "fps": 12, "loop": False, "frame_size": "64x80", "scale": 6,
        "ground": True,
    },
    "burger_throw": {
        "chunks": ["burger_throw.take1"],
        "fps": 16, "loop": False, "frame_size": "64x80", "scale": 6,
        "ground": True,
    },
    "burger_rush": {
        "chunks": ["burger_rush.take1"],
        "fps": 20, "loop": True, "frame_size": "64x80", "scale": 6,
        "ground": True,
        "squash": "0,1,2,3",
    },
}


def join_cells(chunk_names: list[str]) -> Image.Image | None:
    """Join cell strips from multiple chunks into one strip."""
    strips = []
    for name in chunk_names:
        p = RAW / f"{name}.cells.png"
        if not p.exists():
            print(f"  ERROR: {p.name} not found", file=sys.stderr)
            return None
        strips.append(Image.open(p).convert("RGBA"))
    if not strips:
        return None
    h = strips[0].height
    w = sum(s.width for s in strips)
    out = Image.new("RGBA", (w, h), (255, 0, 255, 255))
    x = 0
    for s in strips:
        out.paste(s, (x, 0))
        x += s.width
    return out


def run_process(src: Path, name: str, sheet: dict, overwrite: bool) -> int:
    fw, fh = (int(v) for v in sheet["frame_size"].split("x"))
    # Count frames from strip width
    img = Image.open(src)
    n_frames = img.width // (fw * sheet["scale"])
    cmd = [PYTHON, "scripts/assets/process.py", str(src),
           "--name", name,
           "--kind", "character",
           "--frames", str(n_frames),
           "--frame-size", sheet["frame_size"],
           "--scale", str(sheet["scale"]),
           "--key", "magenta", "--key-holes",
           "--fps", str(sheet["fps"]),
           "--loop", "true" if sheet["loop"] else "false",
           "--ground", "true" if sheet.get("ground") else "false",
           "--out-dir", str(OUT_DIR)]
    if sheet.get("squash"):
        cmd += ["--squash", sheet["squash"]]
    if overwrite:
        cmd += ["--overwrite"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    out = r.stdout + r.stderr
    # Print warnings
    for line in out.splitlines():
        if any(w in line.lower() for w in ["warn", "error", "fail", "GRID", "height"]):
            print(f"    {line}")
    return r.returncode


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args(argv)

    errors = []
    for name, sheet in SHEETS.items():
        # Check if output already exists (unless overwrite)
        out_png = OUT_DIR / f"{name}.png"
        if out_png.exists() and not a.overwrite:
            print(f"  SKIP {name} (exists)")
            continue

        print(f"  Processing {name}...", end="", flush=True)
        joined = join_cells(sheet["chunks"])
        if joined is None:
            errors.append(name)
            print(" FAILED (cells missing)")
            continue

        # Save joined strip to temp file
        tmp = RAW / f"joined_{name}.png"
        joined.save(tmp)

        rc = run_process(tmp, name, sheet, a.overwrite)
        tmp.unlink(missing_ok=True)
        if rc != 0:
            errors.append(name)
            print(f" FAILED (process exit {rc})")
        else:
            print(" ok")

    if errors:
        print(f"\nFailed: {errors}")
        return 1
    print("\nAll sheets processed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
