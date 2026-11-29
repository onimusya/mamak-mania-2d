#!/usr/bin/env python3
"""Detailed color diagnostic: show ALL colors in shoulder zone per frame.
Focus on identifying the actual skin/body colors used on Abang Teh's shoulder.
"""
from __future__ import annotations
import json
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"

ARM_SKIN = {
    (217, 145, 74), (201, 129, 58), (201, 119, 58), (169, 98, 47), (143, 74, 37),
}
INK = {(43, 27, 23), (28, 34, 51)}
CREAM_2 = (242, 217, 174)
CREAM_3 = (217, 180, 127)
CREAMS = {CREAM_2, CREAM_3}


def analyze_frame_colors(arr: np.ndarray, fw: int, fh: int, fi: int, stem: str) -> None:
    x0 = fi * fw
    frame = arr[:fh, x0:x0 + fw]

    opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
    if len(opaque_rows) == 0:
        return
    char_top = int(opaque_rows[0])

    # Shoulder zone: rows char_top to char_top+30
    zone_start = char_top
    zone_end = min(char_top + 35, fh)

    color_count: Counter = Counter()
    for row in range(zone_start, zone_end):
        for col in range(fw):
            px = frame[row, col]
            if px[3] == 0:
                continue
            rgb = (int(px[0]), int(px[1]), int(px[2]))
            if rgb not in INK:
                color_count[rgb] += 1

    print(f"\n  F{fi} (char_top={char_top}) shoulder zone colors (top {zone_end-zone_start} rows, non-ink):")
    for rgb, count in color_count.most_common(20):
        tag = ""
        if rgb in ARM_SKIN:
            tag = " [ARM_SKIN]"
        elif rgb in CREAMS:
            tag = " [CREAM]"
        hex_str = "#{:02X}{:02X}{:02X}".format(*rgb)
        print(f"    {hex_str} = {count:4d} px{tag}")

    # Also show col-by-col profile for shoulder zone (first 30 rows from char_top)
    # to find where the skin/body pixels are
    print(f"\n  F{fi} col profile (rows {zone_start} to {zone_end}, non-ink, non-cream, non-arm):")
    for col in range(fw):
        other_colors = Counter()
        arm_px = 0
        cream_px = 0
        for row in range(zone_start, zone_end):
            px = frame[row, col]
            if px[3] == 0:
                continue
            rgb = (int(px[0]), int(px[1]), int(px[2]))
            if rgb in INK:
                continue
            if rgb in ARM_SKIN:
                arm_px += 1
            elif rgb in CREAMS:
                cream_px += 1
            else:
                other_colors[rgb] += 1
        if arm_px + cream_px + sum(other_colors.values()) > 0:
            others_str = " ".join(f"#{r:02X}{g:02X}{b:02X}x{c}" for (r,g,b), c in other_colors.most_common(3))
            print(f"    col {col:2d}: ARM={arm_px:2d} CREAM={cream_px:2d} other: {others_str}")


def analyze(stem: str, frames: list[int]) -> None:
    png = CHARS_DIR / f"{stem}.png"
    jpath = png.with_suffix(".json")
    meta = json.loads(jpath.read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    print(f"\n{'='*70}")
    print(f"SHEET: {stem} ({nf} frames, {fw}x{fh})")
    print(f"{'='*70}")
    for fi in frames:
        if fi < nf:
            analyze_frame_colors(arr, fw, fh, fi, stem)


def main() -> None:
    analyze("ateh_idle_pull", [0, 4])
    analyze("ateh_throw", [0, 2])
    analyze("ateh_cheer", [0, 3])


if __name__ == "__main__":
    main()
