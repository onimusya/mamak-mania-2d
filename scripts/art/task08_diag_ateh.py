#!/usr/bin/env python3
"""Diagnostic: show pixel layout of Abang Teh frames to find arm/shoulder region.

Outputs:
  - Per-frame colour summary for the shoulder zone
  - Row-by-row pixel dump showing RGBA values
  - Identifies where ARM_SKIN colours appear vs where they don't
  - Shows the full column profile to find the tea stream
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"

ARM_SKIN = {
    (217, 145, 74),   # wood-1
    (201, 129, 58),   # dough-3
    (201, 119, 58),   # satay-1
    (169,  98, 47),   # wood-2
    (143,  74, 37),   # satay-2
}
INK = {(43, 27, 23), (28, 34, 51)}

CREAM_2 = (242, 217, 174)
CREAM_3 = (217, 180, 127)

def dump_frame(arr: np.ndarray, fw: int, fh: int, fi: int, label: str) -> None:
    x0 = fi * fw
    frame = arr[:fh, x0:x0 + fw]

    # Find char_top
    opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
    if len(opaque_rows) == 0:
        print(f"  F{fi}: empty")
        return
    char_top = int(opaque_rows[0])
    char_bot = int(opaque_rows[-1])
    
    # Find opaque columns
    opaque_cols = np.where((frame[:, :, 3] > 0).any(axis=0))[0]
    char_left = int(opaque_cols[0]) if len(opaque_cols) > 0 else 0
    char_right = int(opaque_cols[-1]) if len(opaque_cols) > 0 else fw - 1

    print(f"\n  === {label} F{fi}: char_top={char_top}, char_bot={char_bot}, "
          f"char_left={char_left}, char_right={char_right}, "
          f"height={char_bot-char_top+1}, width={char_right-char_left+1} ===")
    
    # Row-by-row colour summary: rows from char_top to char_top+40
    print(f"  {'Row':>4} | {'#opaque':>7} | {'ARM_SKIN':>8} | {'CREAM':>6} | {'INK':>5} | summary")
    print(f"  {'-'*4}-+-{'-'*7}-+-{'-'*8}-+-{'-'*6}-+-{'-'*5}-+-{'-'*40}")
    
    for row in range(char_top, min(char_top + 45, fh)):
        row_px = frame[row, :, :]
        opaque_mask = row_px[:, 3] > 0
        n_opaque = int(opaque_mask.sum())
        if n_opaque == 0:
            continue
        
        n_arm = 0
        n_cream = 0
        n_ink = 0
        col_positions = []
        
        for col in range(fw):
            px = row_px[col]
            if px[3] == 0:
                continue
            rgb = (int(px[0]), int(px[1]), int(px[2]))
            if rgb in ARM_SKIN:
                n_arm += 1
                col_positions.append(f"A{col}")
            elif rgb in {CREAM_2, CREAM_3}:
                n_cream += 1
                col_positions.append(f"C{col}")
            elif rgb in INK:
                n_ink += 1
            # else: other color
        
        marker = ""
        if row == char_top + 9:  marker += " <- SLEEVE_START(idle)"
        if row == char_top + 32: marker += " <- SLEEVE_END(idle)"
        if row == char_top + 5:  marker += " <- SLEEVE_START(throw/cheer)"
        if row == char_top + 26: marker += " <- SLEEVE_END(throw/cheer)"
        
        col_summary = " ".join(col_positions[:20])
        print(f"  {row:>4} | {n_opaque:>7} | {n_arm:>8} | {n_cream:>6} | {n_ink:>5} | {col_summary}{marker}")
    
    # Column profile: for each column, count how many rows have ARM_SKIN
    print(f"\n  Column ARM_SKIN profile (rows {char_top} to {char_top+40}):")
    col_arm_counts = []
    col_cream_counts = []
    for col in range(fw):
        arm_count = 0
        cream_count = 0
        for row in range(char_top, min(char_top + 40, fh)):
            px = frame[row, col]
            if px[3] == 0:
                continue
            rgb = (int(px[0]), int(px[1]), int(px[2]))
            if rgb in ARM_SKIN:
                arm_count += 1
            elif rgb in {CREAM_2, CREAM_3}:
                cream_count += 1
        col_arm_counts.append(arm_count)
        col_cream_counts.append(cream_count)
    
    # Show only columns with nonzero counts
    print(f"  Col: ARM / CREAM")
    for col in range(fw):
        if col_arm_counts[col] > 0 or col_cream_counts[col] > 0:
            print(f"    col {col:>2}: {col_arm_counts[col]:>3} ARM, {col_cream_counts[col]:>3} CREAM")


def analyze_sheet(stem: str, frames_to_check: list[int]) -> None:
    png = CHARS_DIR / f"{stem}.png"
    jpath = png.with_suffix(".json")
    if not png.exists():
        print(f"MISSING: {png}")
        return
    
    meta = json.loads(jpath.read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]
    
    print(f"\n{'='*70}")
    print(f"SHEET: {stem} ({nf} frames, {fw}x{fh})")
    print(f"{'='*70}")
    
    for fi in frames_to_check:
        if fi < nf:
            dump_frame(arr, fw, fh, fi, stem)


def main() -> None:
    analyze_sheet("ateh_idle_pull", [0, 2, 4])
    analyze_sheet("ateh_throw", [0, 2])
    analyze_sheet("ateh_cheer", [0, 3])


if __name__ == "__main__":
    main()
