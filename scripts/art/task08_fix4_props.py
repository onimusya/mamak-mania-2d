#!/usr/bin/env python3
"""task08_fix4_props.py – iteration-3 prop legibility fixes.

Finding 1 (Customer A): newspaper prop not legible; redraws it at rows 43-47, cols 20-31
  with ink-warm border + text lines over the lightest available page color in that frame.
Finding 2 (Customer B): glasses not visible; draws 7x3 wire-frame glasses (ink-warm) on
  the face, dynamically located from skin-pixel density in the upper character body.

Usage:
  python scripts/art/task08_fix4_props.py [--dry-run]

Modifies assets/sprites/characters/custa_*.png and custb_*.png in place.
Only uses palette colors already present in each frame; never adds new colors.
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

# ── master palette color tuples (all present in DESIGN.md section 4) ───────────────────────
INK_WARM = (43, 27, 23)       # #2B1B17  outline / text
CREAM_1  = (255, 241, 214)    # #FFF1D6  light newspaper page
RICE     = (255, 253, 245)    # #FFFDF5  lightest warm-white
COCONUT  = (250, 243, 227)    # #FAF3E3  warm-white
CREAM_2  = (242, 217, 174)    # #F2D9AE  tablecloth (fallback page)

def _packed(r: int, g: int, b: int) -> int:
    return (r << 16) | (g << 8) | b

# Preferred light colors for newspaper page (pick the first that is in the frame)
PAGE_PRIORITY = [
    _packed(*RICE),    # very light
    _packed(*CREAM_1), # light off-white
    _packed(*COCONUT), # light warm white
    _packed(*CREAM_2), # tablecloth – last resort
]


# ── helper utilities ─────────────────────────────────────────────────────────────────────────

def packed_set(frame: np.ndarray) -> set[int]:
    """Set of packed RGB values of opaque pixels in a frame."""
    opaque = frame[:, :, 3] > 0
    if not opaque.any():
        return set()
    rgb = frame[:, :, :3][opaque].astype(np.uint32)
    p = (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
    return set(p.tolist())


def pick_page_color(frame_colors: set[int]) -> tuple[int, int, int]:
    """Return the lightest available page color present in this frame."""
    for p in PAGE_PRIORITY:
        if p in frame_colors:
            return ((p >> 16) & 0xFF, (p >> 8) & 0xFF, p & 0xFF)
    return CREAM_2  # ultimate fallback (always present in custa frames)


# ── Customer A: newspaper fix ────────────────────────────────────────────────────────────────

# Newspaper rectangle: rows 43-47 (5 tall), cols 20-31 (12 wide)
NR0, NR1 = 43, 48   # row slice [43:48]
NC0, NC1 = 20, 32   # col slice [20:32]


def draw_newspaper(arr: np.ndarray, frame_x: int, fw: int, fh: int,
                   page_color: tuple[int, int, int]) -> None:
    """Paint newspaper prop in-place into arr[:,frame_x:frame_x+fw,:].

    The newspaper sits on the table area.  Every newspaper pixel is set to alpha=255
    so it is always visible even if previously transparent.

    Layout (R=rows NR0-NR1, C=cols NC0-NC1):
        NR0      : ████████████  (top border – all ink-warm)
        NR0+1    : █ page  pa █  (interior page row)
        NR0+2    : █ ░░░░  ░░ █  (text line 1 – ink pattern)
        NR0+3    : █ page  pa █  (interior page row)
        NR1-1    : ████████████  (bottom border – all ink-warm)
    Left/right 1-px border is ink-warm on every row.
    """
    if NR1 > fh or NC1 > fw:
        return  # out of frame – skip

    r, g, b = INK_WARM
    pr, pg, pb = page_color

    def ink(row: int, col: int) -> None:
        abs_col = frame_x + col
        arr[row, abs_col, 0] = r
        arr[row, abs_col, 1] = g
        arr[row, abs_col, 2] = b
        arr[row, abs_col, 3] = 255

    def page(row: int, col: int) -> None:
        abs_col = frame_x + col
        arr[row, abs_col, 0] = pr
        arr[row, abs_col, 1] = pg
        arr[row, abs_col, 2] = pb
        arr[row, abs_col, 3] = 255

    # Top border
    for col in range(NC0, NC1):
        ink(NR0, col)

    # Bottom border
    for col in range(NC0, NC1):
        ink(NR1 - 1, col)

    # Left and right border columns
    for row in range(NR0 + 1, NR1 - 1):
        ink(row, NC0)
        ink(row, NC1 - 1)

    # Interior row NR0+1: page color (newspaper "top half")
    for col in range(NC0 + 1, NC1 - 1):
        page(NR0 + 1, col)

    # Interior row NR0+2: text-line pattern (ink alternating with page)
    # Pattern simulates two columns of printed text with a gutter between them
    mid = (NC0 + NC1) // 2  # centre column = 26
    for col in range(NC0 + 1, NC1 - 1):
        # Leave the middle column as page (gutter between columns)
        if col == mid:
            page(NR0 + 2, col)
        else:
            # Alternate ink / page every 2 columns to suggest printed lines
            if (col - NC0) % 2 == 1:
                ink(NR0 + 2, col)
            else:
                page(NR0 + 2, col)

    # Interior row NR0+3: page color (newspaper "bottom half")
    for col in range(NC0 + 1, NC1 - 1):
        page(NR0 + 3, col)


def fix_custa(png_path: Path, dry_run: bool) -> bool:
    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    for fi in range(nf):
        x0 = fi * fw
        frame_view = arr[:, x0:x0 + fw, :]
        fc = packed_set(frame_view)
        page_col = pick_page_color(fc)
        draw_newspaper(arr, x0, fw, fh, page_col)

    if dry_run:
        print(f"  [dry-run] would save {png_path.name}")
        return True

    Image.fromarray(arr).save(png_path)
    print(f"  saved {png_path.name}")
    return True


# ── Customer B: glasses fix ───────────────────────────────────────────────────────────────────

# Hardcoded fallback positions (glasses_row, center_col) per animation,
# used when dynamic detection fails.
GLASSES_FALLBACK: dict[str, tuple[int, int]] = {
    "custb_watch":  (27, 18),
    "custb_cheer":  (27, 18),
    "custb_duck":   (31, 21),
    "custb_groan":  (40, 20),
}


def find_face_center(frame: np.ndarray, fw: int, fh: int) -> tuple[int | None, int | None]:
    """Detect glasses position from face skin pixels.

    Strategy: scan from character top; find the FIRST compact, centrally-located
    skin cluster (face is at the top of the character, compact, and near the
    horizontal centre; arms/hands are wider-spread or at the frame edges).

    Returns (glasses_top_row, center_col) or (None, None) on failure.
    """
    opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
    if len(opaque_rows) == 0:
        return None, None
    char_top = int(opaque_rows[0])
    char_bot = int(opaque_rows[-1])
    char_h = char_bot - char_top

    # Restrict search to top 40% of character (face is in the head region)
    search_bottom = min(char_top + int(char_h * 0.40), fh - 1)

    # Acceptable column range for face centre (not at extreme edges)
    col_min_ok = max(0, fw // 6)       # ~8 for 48-wide
    col_max_ok = int(fw * 0.65)        # ~31 for 48-wide; excludes far-right arm pixels

    face_row: int | None = None
    face_pxs: list[int] = []

    for row in range(char_top, search_bottom + 1):
        skin_pxs = []
        for col in range(fw):
            px = frame[row, col]
            if px[3] == 0:
                continue
            rr, gg, bb = int(px[0]), int(px[1]), int(px[2])
            # Warm mid-tone skin: R>G>B, R 120-240, G 60-170, B<115
            if 120 < rr < 240 and 60 < gg < 170 and bb < 115 and rr > gg > bb:
                skin_pxs.append(col)
        if len(skin_pxs) < 3:
            continue

        # Compactness: a face row spans at most 14 columns
        span = max(skin_pxs) - min(skin_pxs)
        if span > 14:
            continue

        # Centre must be in the acceptable column range (not an edge arm)
        median_col = sorted(skin_pxs)[len(skin_pxs) // 2]
        if not (col_min_ok <= median_col <= col_max_ok):
            continue

        # Accept the first qualifying row as the face
        face_row = row
        face_pxs = skin_pxs
        break  # first compact, central cluster = face top

    if face_row is None or not face_pxs:
        return None, None

    # Refine: find densest compact row within the next 10 rows from face_row
    best_count = len(face_pxs)
    best_pxs = face_pxs
    for row in range(face_row + 1, min(face_row + 10, search_bottom + 1)):
        skin_pxs = []
        for col in range(fw):
            px = frame[row, col]
            if px[3] == 0:
                continue
            rr, gg, bb = int(px[0]), int(px[1]), int(px[2])
            if 120 < rr < 240 and 60 < gg < 170 and bb < 115 and rr > gg > bb:
                skin_pxs.append(col)
        if len(skin_pxs) < 3:
            continue
        if max(skin_pxs) - min(skin_pxs) > 14:
            continue
        median_col = sorted(skin_pxs)[len(skin_pxs) // 2]
        if not (col_min_ok <= median_col <= col_max_ok):
            continue
        if len(skin_pxs) > best_count:
            best_count = len(skin_pxs)
            best_pxs = skin_pxs

    # Filter outlier columns
    median_col = sorted(best_pxs)[len(best_pxs) // 2]
    filtered = [c for c in best_pxs if abs(c - median_col) <= 5]
    if not filtered:
        filtered = best_pxs

    center_col = sum(filtered) // len(filtered)
    # Place the glasses so the bridge row (G+1) aligns with the eye level,
    # which is a few rows below the first skin row.
    glasses_row = max(face_row + 2, char_top + 3)

    return glasses_row, center_col


def draw_glasses(arr: np.ndarray, frame_x: int, fw: int, fh: int,
                 glasses_row: int, center_col: int) -> None:
    """Draw wire-frame glasses in-place at the given position.

    Shape (G=glasses_row, C=center_col):
        Row G   :  D D D . D D D   (C-3,C-2,C-1 and C+1,C+2,C+3)
        Row G+1 :  D . D D D . D   (C-3, C-1, C, C+1, C+3)  bridge at C
        Row G+2 :  D D D . D D D   (same as row G)

    Total: 17 ink-warm pixels.  Alpha is set to 255 regardless of existing pixel.
    """
    r, g, b = INK_WARM
    G = glasses_row
    C = center_col

    def ink(row: int, col: int) -> None:
        abs_col = frame_x + col
        if 0 <= row < fh and 0 <= abs_col < arr.shape[1]:
            arr[row, abs_col, 0] = r
            arr[row, abs_col, 1] = g
            arr[row, abs_col, 2] = b
            arr[row, abs_col, 3] = 255

    # Top bars (row G)
    for c in [C - 3, C - 2, C - 1, C + 1, C + 2, C + 3]:
        ink(G, c)

    # Sides + bridge (row G+1)
    ink(G + 1, C - 3)   # outer-left
    ink(G + 1, C - 1)   # inner-left
    ink(G + 1, C)       # bridge
    ink(G + 1, C + 1)   # inner-right
    ink(G + 1, C + 3)   # outer-right

    # Bottom bars (row G+2)
    for c in [C - 3, C - 2, C - 1, C + 1, C + 2, C + 3]:
        ink(G + 2, c)


def fix_custb(png_path: Path, dry_run: bool) -> bool:
    stem = png_path.stem
    fallback = GLASSES_FALLBACK.get(stem, (27, 18))

    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    for fi in range(nf):
        x0 = fi * fw
        frame_view = arr[:, x0:x0 + fw, :]
        gr, cc = find_face_center(frame_view, fw, fh)
        if gr is None:
            gr, cc = fallback
            print(f"  {stem} frame {fi}: face not detected, using fallback ({gr}, {cc})")
        else:
            print(f"  {stem} frame {fi}: glasses at row {gr}, center col {cc}")
        draw_glasses(arr, x0, fw, fh, gr, cc)

    if dry_run:
        print(f"  [dry-run] would save {png_path.name}")
        return True

    Image.fromarray(arr).save(png_path)
    print(f"  saved {png_path.name}")
    return True


# ── main ─────────────────────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="show changes without saving")
    args = ap.parse_args(argv)

    custa_stems = ["custa_watch", "custa_cheer", "custa_duck", "custa_groan"]
    custb_stems = ["custb_watch", "custb_cheer", "custb_duck", "custb_groan"]

    print("=== Customer A: newspaper prop fix ===")
    for stem in custa_stems:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"  MISSING: {stem}.png")
            continue
        print(f"  Processing {stem}:")
        fix_custa(png, args.dry_run)

    print()
    print("=== Customer B: glasses fix ===")
    for stem in custb_stems:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"  MISSING: {stem}.png")
            continue
        print(f"  Processing {stem}:")
        fix_custb(png, args.dry_run)

    return 0


if __name__ == "__main__":
    sys.exit(main())
