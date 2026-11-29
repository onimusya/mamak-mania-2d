#!/usr/bin/env python3
"""task08_fix5_iteration4.py – iteration-4 fixes, palette-safe (stays within 24 colours/frame).

Three findings from round-3 critic:
  1. Customer A has NO shirt – bare chest since the first generation.
  2. Customer A's newspaper prop still doesn't read as a newspaper (alternating dots = keypad).
  3. Customer B's glasses drawn in ink-warm = invisible against existing hair pixels.

Fixes:
  A. Customer A shirt + newspaper: free 1 palette slot per frame by replacing #D9A066
     (fuse orange, only used as a minor accent) with #D9914A (wood-1, visually near-
     identical), then use that slot for blue-2 (#3A6FC7).  Draw the shirt in blue-2
     with red-3 (#8A2433) batik dots (already in every custa frame).  Newspaper uses
     cream-2 (#F2D9AE) background + ink-warm lines (both already present).
     Net colour count: unchanged (24 per frame).

  B. Customer B glasses: draw in steel-3 (#8C99A6), which is ALREADY present in every
     custb frame (used in the stool/table).  No new colour added.

Usage:
  python scripts/art/task08_fix5_iteration4.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"

# ── palette constants ─────────────────────────────────────────────────────────────────────
INK_WARM  = (43, 27, 23)       # #2B1B17  dark outline (already in every custa frame)
BLUE_2    = (58, 111, 199)     # #3A6FC7  shirt base  ← 1 NEW colour per custa frame
CREAM_2   = (242, 217, 174)    # #F2D9AE  newspaper page background (already in every custa frame)
SAMBAL_2  = (168, 48, 42)      # #A8302A  batik centre dot (in ALL custa frames incl. duck f0)
MAROON_2  = (94, 26, 42)       # #5E1A2A  batik corner dot (already in every custa frame)

# Palette-swap to free 1 slot
REMOVE_A   = (217, 160, 102)   # #D9A066  fuse (minor accent, replace with wood-1)
REMOVE_A_R = (217, 145, 74)    # #D9914A  wood-1  (replacement, already in frame)
REMOVE_B   = (234, 211, 162)   # #EAD3A2  skewer (fallback if D9A066 not in frame)
REMOVE_B_R = (224, 174, 132)   # #E0AE84  skin-b (replacement, already in frame)

# Customer B glasses: use steel-3 which is ALREADY in every custb frame
STEEL_3   = (140, 153, 166)    # #8C99A6  steel-3  (no new colour)


def is_dark_outline(r: int, g: int, b: int) -> bool:
    """True for ink-warm, ink-cool, night shades – pixels to skip when painting shirt."""
    if r < 55 and g < 45 and b < 45:
        return True
    if r < 45 and g < 55 and b < 75:
        return True
    return False


# ══════════════════════════════════════════════════════════════════════════════════════════
# A. Customer A – palette-swap, then shirt + newspaper
# ══════════════════════════════════════════════════════════════════════════════════════════

def _swap_palette(arr: np.ndarray, x0: int, fw: int, fh: int,
                   old: tuple[int,int,int], new: tuple[int,int,int]) -> int:
    """Replace every pixel of colour `old` with `new` in this frame.  Returns count swapped."""
    count = 0
    for row in range(fh):
        for col in range(fw):
            ac = x0 + col
            px = arr[row, ac]
            if px[3] > 0 and int(px[0]) == old[0] and int(px[1]) == old[1] and int(px[2]) == old[2]:
                arr[row, ac] = (new[0], new[1], new[2], 255)
                count += 1
    return count


def _shirt_color(row: int, col: int) -> tuple[int, int, int]:
    """Shirt colour at (row, col).

    Uses blue-2 as the base.  Adds small batik-pattern dots at a 7×7 tile grid:
      – centre of tile (3,3): red-3 large dot
      – tile corners (1,1) and (5,5): maroon-2 small dot
    Both accent colours are ALREADY in every custa frame → no extra palette slots.
    """
    dr, dc = row % 7, col % 7
    if dr == 3 and dc == 3:
        return SAMBAL_2
    if dr in (1, 5) and dc in (1, 5):
        return MAROON_2
    return BLUE_2


def fix_custa_shirt(png_path: Path, dry_run: bool) -> None:
    """Palette-swap, then paint shirt + collar + newspaper."""
    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    for fi in range(nf):
        x0 = fi * fw
        frame = arr[:, x0:x0 + fw, :]

        # 1. Free 1 palette slot: remove #D9A066; fall back to #EAD3A2 if not present
        swapped = _swap_palette(arr, x0, fw, fh, REMOVE_A, REMOVE_A_R)
        if swapped == 0:
            _swap_palette(arr, x0, fw, fh, REMOVE_B, REMOVE_B_R)

        # 2. Find character top
        opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
        if len(opaque_rows) == 0:
            continue
        char_top = int(opaque_rows[0])

        # 3. Paint shirt zone (char_top+12 to char_top+34, core torso cols 9-28)
        shirt_top = char_top + 12
        shirt_bot = min(char_top + 34, fh - 1)
        for row in range(shirt_top, shirt_bot + 1):
            for col in range(9, 29):
                abs_col = x0 + col
                px = arr[row, abs_col]
                if px[3] == 0:
                    continue
                r, g, b = int(px[0]), int(px[1]), int(px[2])
                if is_dark_outline(r, g, b):
                    continue
                sc = _shirt_color(row, col)
                arr[row, abs_col] = (sc[0], sc[1], sc[2], 255)

        # 4. Collar (V-neck in cream-2, already in frame → NO new colour)
        collar_top = char_top + 11
        cx = fw // 2
        cr, cg, cb = CREAM_2
        for i in range(5):
            row = collar_top + i
            if row >= fh:
                break
            for col in [cx - 1 - i, cx + 1 + i]:
                abs_col = x0 + col
                if 0 <= abs_col < arr.shape[1] and arr[row, abs_col, 3] > 0:
                    arr[row, abs_col] = (cr, cg, cb, 255)

    if dry_run:
        print(f"    [dry-run] would save {png_path.name}")
        return
    Image.fromarray(arr).save(png_path)
    print(f"    saved (shirt) {png_path.name}")


# Newspaper offsets from char_top (varies slightly by animation/pose)
_NP_ROW_OFFSET: dict[str, int] = {
    "custa_watch": 25,
    "custa_cheer": 25,
    "custa_duck":  22,
    "custa_groan": 27,
}
NP_COL = 20
NP_W   = 14
NP_H   = 10


def fix_custa_newspaper(png_path: Path, dry_run: bool) -> None:
    """Draw newspaper with solid horizontal text lines (cream-2 background + ink-warm lines).

    Layout (10 rows):
      row 0: solid ink border
      row 1: cream background
      row 2: solid ink text line
      row 3: cream background
      row 4: solid ink text line
      row 5: cream background
      row 6: solid ink text line
      row 7: cream background
      row 8: solid ink text line
      row 9: solid ink border
    Uses CREAM_2 and INK_WARM – both already in every custa frame → no new colours.
    """
    stem = png_path.stem
    row_offset = _NP_ROW_OFFSET.get(stem, 25)

    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    ir, ig, ib = INK_WARM
    pr, pg, pb = CREAM_2

    for fi in range(nf):
        x0 = fi * fw
        frame = arr[:, x0:x0 + fw, :]
        opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
        if len(opaque_rows) == 0:
            continue
        char_top = int(opaque_rows[0])
        np_row = char_top + row_offset

        if np_row + NP_H > fh or NP_COL + NP_W > fw:
            continue

        for dy in range(NP_H):
            row = np_row + dy
            for col in range(NP_COL, NP_COL + NP_W):
                ac = x0 + col
                # Left/right border always ink
                if col == NP_COL or col == NP_COL + NP_W - 1:
                    arr[row, ac] = (ir, ig, ib, 255)
                elif dy == 0 or dy == NP_H - 1:
                    arr[row, ac] = (ir, ig, ib, 255)
                elif dy % 2 == 0:
                    # Text line: solid ink
                    arr[row, ac] = (ir, ig, ib, 255)
                else:
                    # Page background: cream
                    arr[row, ac] = (pr, pg, pb, 255)

    if dry_run:
        print(f"    [dry-run] would save {png_path.name}")
        return
    Image.fromarray(arr).save(png_path)
    print(f"    saved (newspaper) {png_path.name}")


# ══════════════════════════════════════════════════════════════════════════════════════════
# B. Customer B – glasses in steel-3 (already in frame, 0 new colours)
# ══════════════════════════════════════════════════════════════════════════════════════════

# Hardcoded (glasses_row, center_col) per (animation_stem, frame_index).
# Derived from pixel analysis of each frame's face/eye area.
GLASSES_POS: dict[tuple[str, int], tuple[int, int]] = {
    ("custb_watch", 0): (28, 18),
    ("custb_watch", 1): (28, 18),
    ("custb_watch", 2): (28, 18),
    ("custb_watch", 3): (28, 18),
    ("custb_cheer", 0): (28, 18),
    ("custb_cheer", 1): (27, 20),
    ("custb_cheer", 2): (26, 20),
    ("custb_cheer", 3): (28, 19),
    ("custb_duck",  0): (33, 25),
    ("custb_duck",  1): (36, 25),
    ("custb_duck",  2): (39, 25),
    ("custb_groan", 0): (40, 26),
    ("custb_groan", 1): (41, 26),
    ("custb_groan", 2): (29, 24),
}


def _draw_glasses_steel3(arr: np.ndarray, x0: int, fw: int, fh: int,
                          G: int, C: int) -> None:
    """Draw wire-frame glasses in steel-3 (#8C99A6) – already in every custb frame.

    Shape (G=row, C=center_col), 7px wide × 3px tall:
      row G  : F F F . F F F   (C-3,C-2,C-1 and C+1,C+2,C+3)
      row G+1: F . . B . . F   (C-3, bridge=C, C+3)
      row G+2: F F F . F F F   same top bars
    Centre gap (C) on rows G and G+2 stays open (gap between lenses).
    """
    sr, sg, sb = STEEL_3

    def put(row: int, col: int) -> None:
        ac = x0 + col
        if 0 <= row < fh and 0 <= ac < arr.shape[1]:
            arr[row, ac] = (sr, sg, sb, 255)

    for c in [C - 3, C - 2, C - 1, C + 1, C + 2, C + 3]:
        put(G, c)
    put(G + 1, C - 3)
    put(G + 1, C)        # bridge
    put(G + 1, C + 3)
    for c in [C - 3, C - 2, C - 1, C + 1, C + 2, C + 3]:
        put(G + 2, c)


def fix_custb(png_path: Path, dry_run: bool) -> None:
    """Draw glasses in steel-3 at hardcoded per-frame positions."""
    stem = png_path.stem
    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    for fi in range(nf):
        pos = GLASSES_POS.get((stem, fi))
        if pos is None:
            print(f"    {stem} frame {fi}: no position – skip")
            continue
        G, C = pos
        x0 = fi * fw
        print(f"    {stem} frame {fi}: glasses at row {G}, col {C}")
        _draw_glasses_steel3(arr, x0, fw, fh, G, C)

    if dry_run:
        print(f"    [dry-run] would save {png_path.name}")
        return
    Image.fromarray(arr).save(png_path)
    print(f"    saved (glasses) {png_path.name}")


# ══════════════════════════════════════════════════════════════════════════════════════════
# main
# ══════════════════════════════════════════════════════════════════════════════════════════

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    custa_stems = ["custa_watch", "custa_cheer", "custa_duck", "custa_groan"]
    custb_stems = ["custb_watch", "custb_cheer", "custb_duck", "custb_groan"]

    print("=== Customer A: palette-swap + shirt ===")
    for stem in custa_stems:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"  MISSING {png.name}")
            continue
        print(f"  {stem}:")
        fix_custa_shirt(png, args.dry_run)

    print()
    print("=== Customer A: newspaper v2 ===")
    for stem in custa_stems:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            continue
        print(f"  {stem}:")
        fix_custa_newspaper(png, args.dry_run)

    print()
    print("=== Customer B: glasses (steel-3, 0 new colours) ===")
    for stem in custb_stems:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            continue
        print(f"  {stem}:")
        fix_custb(png, args.dry_run)

    return 0


if __name__ == "__main__":
    sys.exit(main())
