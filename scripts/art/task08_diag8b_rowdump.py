#!/usr/bin/env python3
"""task08_diag8b_rowdump.py – per-pixel row dump of the shoulder zone.

Shows EVERY opaque pixel's color at each row in collar_row-5 to collar_row+20.
Also identifies which colors are non-cream/non-ink (potential arm skin pixels).
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"
EV_DIR = ROOT / "progress" / "evidence" / "task-20261129-08" / "diag8b"
EV_DIR.mkdir(parents=True, exist_ok=True)

INK_SET = frozenset({(43,27,23),(28,34,51),(58,42,42),(20,26,51)})

CREAM_COLORS = frozenset({
    (255,241,214),  # cream-1
    (242,217,174),  # cream-2
    (217,180,127),  # cream-3
})

COLLAR_MIN_SPAN = 15
COLLAR_CONSEC   = 3
COLLAR_SKIP     = 3


def _opaque_cols(arr, row, x0, fw):
    return [c for c in range(fw) if arr[row, x0+c, 3] > 0]


def _find_collar_row(arr, x0, fw, fh, char_top):
    streak = 0; streak_start = None
    for row in range(char_top + COLLAR_SKIP, min(char_top + 45, fh)):
        cols = _opaque_cols(arr, row, x0, fw)
        if not cols:
            streak = 0; streak_start = None; continue
        span = cols[-1] - cols[0] + 1
        if span >= COLLAR_MIN_SPAN:
            if streak == 0: streak_start = row
            streak += 1
            if streak >= COLLAR_CONSEC: return streak_start
        else:
            streak = 0; streak_start = None
    return char_top + 10


def _color_type(r, g, b):
    rgb = (r,g,b)
    if rgb in INK_SET or (r < 55 and g < 50 and b < 65): return "INK"
    if rgb in CREAM_COLORS: return "CREAM"
    # Heuristic: warm tones with high R, medium-to-high G, lower B = skin-like
    if r > 150 and g > 90 and b < 160 and r > g and r - b > 30: return "SKIN?"
    if r > 100 and g > 70 and b < 100 and r > g > b: return "WARM?"
    return "OTHER"


def analyze_sheet(stem, frames_to_show=None):
    png = CHARS_DIR / f"{stem}.png"
    meta = json.loads(png.with_suffix(".json").read_text())
    img = Image.open(png).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    if frames_to_show is None:
        frames_to_show = list(range(nf))

    print(f"\n{'='*70}")
    print(f"=== {stem} (fw={fw}, fh={fh}) ===")

    for fi in frames_to_show:
        x0 = fi * fw
        opq_rows = np.where((arr[:fh, x0:x0+fw, 3] > 0).any(axis=1))[0]
        if len(opq_rows) == 0: continue
        char_top = int(opq_rows[0])
        collar_row = _find_collar_row(arr, x0, fw, fh, char_top)

        print(f"\n  F{fi}: char_top={char_top}, collar_row={collar_row}")
        print(f"  Row  | Type | Span | LeftMost-RightMost | Non-cream/ink pixels")
        print(f"  -----|------|------|---------------------|--------------------")

        scan_start = max(0, collar_row - 5)
        scan_end = min(fh, collar_row + 25)

        for row in range(scan_start, scan_end):
            cols = _opaque_cols(arr, row, x0, fw)
            if not cols: continue
            span = cols[-1] - cols[0] + 1
            rel = row - collar_row

            # Collect non-cream, non-ink pixels with their colors and positions
            interesting = []
            for col in cols:
                px = arr[row, x0+col]
                r,g,b = int(px[0]),int(px[1]),int(px[2])
                ct = _color_type(r,g,b)
                if ct in ("SKIN?", "WARM?", "OTHER"):
                    interesting.append(f"c{col}={ct}#{r:02X}{g:02X}{b:02X}")

            # Dominant color in row
            row_colors: dict = {}
            for col in cols:
                px = arr[row, x0+col]
                r,g,b = int(px[0]),int(px[1]),int(px[2])
                key = f"#{r:02X}{g:02X}{b:02X}"
                row_colors[key] = row_colors.get(key, 0) + 1
            dominant = max(row_colors.items(), key=lambda x:x[1])
            dom_note = f" dom={dominant[0]}x{dominant[1]}"

            rel_str = f"{rel:+d}"
            row_type = "COLLAR" if rel == 0 else ("SLEEVE" if 0 < rel <= 15 else ("ABOVE" if rel < 0 else "LOWER"))
            print(f"  r{row}({rel_str}) {row_type:6s}| span={span:2d} | "
                  f"lo={cols[0]:2d} hi={cols[-1]:2d} |{dom_note} | "
                  + (", ".join(interesting[:5]) if interesting else "(all cream/ink)"))


def main():
    # Focus on the most problematic frames per critic: throw f0/f2, cheer f0/f3, idle_pull f0/f4
    analyze_sheet("ateh_throw", frames_to_show=[0, 2])
    analyze_sheet("ateh_cheer", frames_to_show=[0, 3])
    analyze_sheet("ateh_idle_pull", frames_to_show=[0, 4])
    return 0

if __name__ == "__main__":
    sys.exit(main())
