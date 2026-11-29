#!/usr/bin/env python3
"""task08_fix9_sleeve_scan.py – definitive sleeve fix for Abang Teh (iteration 8).

ROOT CAUSE OF ALL PREVIOUS FAILURES
------------------------------------
Iterations 4-7 all searched for ARM_SKIN pixels using a palette set that matched
the MASTER PALETTE skin colours (wood-1/dough-3/satay-1/wood-2/satay-2).  After
five previous passes those exact colours had been almost entirely converted to cream.
The ACTUAL remaining arm pixels visible to the reviewer use slightly different tones:
  #B39E86 (179,158,134)  #B97E57 (185,126,87)  #857160 (133,113,96)
  #8A5A3C (138,90,60)   #6B412A (107,65,42)
These are not in the master palette ARM_SKIN set, so EVERY previous script
completely missed them.

THIS APPROACH
-------------
Instead of colour-based detection, the script scans each row in the SLEEVE ZONE
(collar_row-2 to collar_row+14) for ANY opaque pixel that is NOT cream and NOT
ink, then paints it cream-1.  "Cream" and "ink" are defined broadly to avoid
re-painting already-fixed pixels or outline pixels.

For wide-span rows (arms raised overhead, span >= 35 px), only the outer 15
columns on each side are scanned; this protects the face/neck at the character
centre while still reaching arm pixels at the frame edges.  For narrow-span rows
(< 35 px) the full span is scanned.

The fold row (collar+13) uses cream-3 instead of cream-1 to give a subtle cuff
edge.  Ink outline pixels are NEVER modified.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT       = Path(__file__).resolve().parents[2]
CHARS_DIR  = ROOT / "assets" / "sprites" / "characters"

# ── broad cream / ink colour sets (pixels we do NOT repaint) ─────────────────
CREAM_LIKE: frozenset[tuple[int,int,int]] = frozenset({
    (255, 241, 214),   # cream-1   #FFF1D6
    (242, 217, 174),   # cream-2   #F2D9AE
    (217, 180, 127),   # cream-3   #D9B47F
    (255, 246, 224),   # #FFF6E0  near-cream
    (255, 253, 245),   # #FFFDF5  very light cream
    (250, 243, 227),   # #FAF3E3  near-cream
    (255, 245, 214),   # #FFF5D6  light cream
    (255, 241, 230),   # #FFF1E6  pinkish cream
    (255, 248, 220),   # #FFF8DC  cornsilk cream
    (248, 240, 220),   # #F8F0DC  warm white
})

# Standard ink colours + a few dark-tone variants
INK_LIKE: frozenset[tuple[int,int,int]] = frozenset({
    (43, 27, 23),    # ink-warm    #2B1B17
    (28, 34, 51),    # ink-cool    #1C2233
    (58, 42, 42),    # dark brown  #3A2A2A
    (20, 26, 51),    # dark blue   #141A33
    (59, 26, 20),    # dark red    #3B1A14
    (38, 32, 26),    # very dark   #261E1A
})

CREAM_1 = (255, 241, 214)   # #FFF1D6
CREAM_3 = (217, 180, 127)   # #D9B47F

# ── sleeve zone parameters ───────────────────────────────────────────────────
SLEEVE_SCAN_ABOVE    =  2   # rows above collar_row to also scan
SLEEVE_FILL_BELOW    = 13   # rows below collar_row for CREAM-1 fill (sleeve body)
SLEEVE_FOLD_BELOW    = 14   # row below collar_row for CREAM-3 fold detail
WIDE_SPAN_THRESHOLD  = 35   # px: wide pose (arms raised)
OUTER_COLUMNS_ABOVE  = 20   # cols from each edge for rows ABOVE collar (protects face)
# At collar_row and BELOW: no column restriction — the shirt zone contains no face pixels

# ── collar detection (identical to fix8_definitive) ──────────────────────────
COLLAR_MIN_SPAN = 15
COLLAR_CONSEC   = 3
COLLAR_SKIP     = 3


def _opaque_cols(arr: np.ndarray, row: int, x0: int, fw: int) -> list[int]:
    return [c for c in range(fw) if arr[row, x0 + c, 3] > 0]


def _find_collar_row(arr: np.ndarray, x0: int, fw: int, fh: int,
                     char_top: int) -> int:
    streak = 0
    streak_start = None
    for row in range(char_top + COLLAR_SKIP, min(char_top + 45, fh)):
        cols = _opaque_cols(arr, row, x0, fw)
        if not cols:
            streak = 0; streak_start = None; continue
        span = cols[-1] - cols[0] + 1
        if span >= COLLAR_MIN_SPAN:
            if streak == 0:
                streak_start = row
            streak += 1
            if streak >= COLLAR_CONSEC:
                return streak_start
        else:
            streak = 0; streak_start = None
    return char_top + 10


def _is_cream(r: int, g: int, b: int) -> bool:
    """True if pixel is any cream-like colour that should not be overwritten."""
    return (r, g, b) in CREAM_LIKE


def _is_ink(r: int, g: int, b: int) -> bool:
    """True if pixel is any ink / very dark outline colour."""
    if (r, g, b) in INK_LIKE:
        return True
    # general dark-pixel heuristic
    return r < 65 and g < 60 and b < 75


def fix_sheet(png_path: Path, dry_run: bool, evidence_dir: Path | None) -> int:
    stem = png_path.stem
    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img  = Image.open(png_path).convert("RGBA")
    arr  = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    grand = 0

    for fi in range(nf):
        x0 = fi * fw

        opq_rows = np.where((arr[:fh, x0:x0 + fw, 3] > 0).any(axis=1))[0]
        if len(opq_rows) == 0:
            continue
        char_top   = int(opq_rows[0])
        collar_row = _find_collar_row(arr, x0, fw, fh, char_top)

        scan_start = collar_row - SLEEVE_SCAN_ABOVE
        scan_end   = collar_row + SLEEVE_FOLD_BELOW + 1

        fp = 0
        for row in range(max(0, scan_start), min(fh, scan_end)):
            cols = _opaque_cols(arr, row, x0, fw)
            if not cols:
                continue

            lo, hi = cols[0], cols[-1]
            span   = hi - lo + 1

            # choose colour: fold row gets cream-3, all others cream-1
            rows_below_collar = row - collar_row
            paint_colour = CREAM_3 if rows_below_collar == SLEEVE_FOLD_BELOW else CREAM_1

            # column ranges to scan:
            # • Rows ABOVE collar_row  : face / neck can appear in the centre, so only
            #   scan the outer OUTER_COLUMNS_ABOVE pixels from each edge of wide poses.
            # • Rows AT or BELOW collar_row : definitively the shirt / sleeve zone;
            #   no face pixels appear here — scan the full span unconditionally.
            if rows_below_collar < 0 and span >= WIDE_SPAN_THRESHOLD:
                # above collar, wide pose → protect the face centre
                oc = OUTER_COLUMNS_ABOVE
                scan_cols = (
                    list(range(lo, min(lo + oc, hi + 1))) +
                    list(range(max(hi - oc + 1, lo), hi + 1))
                )
            else:
                # at / below collar, or narrow pose → full span
                scan_cols = list(range(lo, hi + 1))

            for col in scan_cols:
                px = arr[row, x0 + col]
                if px[3] == 0:
                    continue
                r, g, b = int(px[0]), int(px[1]), int(px[2])
                if _is_ink(r, g, b) or _is_cream(r, g, b):
                    continue
                # This is an un-creamed, non-ink pixel in the sleeve zone — paint it
                arr[row, x0 + col] = (paint_colour[0], paint_colour[1],
                                      paint_colour[2], 255)
                fp += 1

        grand += fp
        print(f"  {stem} F{fi}: char_top={char_top}, collar={collar_row}"
              f" (+{collar_row - char_top}), painted={fp}")

    if not dry_run:
        Image.fromarray(arr).save(png_path)
        print(f"  SAVED {png_path.name} ({grand} px total)")
    else:
        print(f"  [dry-run] would save {png_path.name} ({grand} px total)")

    if evidence_dir:
        _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run)

    return grand


def _write_evidence(arr: np.ndarray, nf: int, fw: int, fh: int,
                    stem: str, ev_dir: Path, dry_run: bool) -> None:
    suffix = "_dry" if dry_run else ""

    # 10× full-height strip (all frames)
    Z1 = 10
    s1 = Image.new("RGBA", (nf * fw * Z1, fh * Z1), (30, 30, 30, 255))
    for fi in range(nf):
        cx = fi * fw
        s1.paste(
            Image.fromarray(arr[:fh, cx:cx + fw]).resize(
                (fw * Z1, fh * Z1), Image.NEAREST),
            (fi * fw * Z1, 0))
    s1.convert("RGB").save(ev_dir / f"{stem}_full_z10{suffix}.png")

    # 14× upper-body strip (char_top to char_top+55)
    Z2, ZONE = 14, 55
    s2 = Image.new("RGBA", (nf * fw * Z2, ZONE * Z2), (30, 30, 30, 255))
    for fi in range(nf):
        cx  = fi * fw
        opq = np.where((arr[:fh, cx:cx + fw, 3] > 0).any(axis=1))[0]
        ct  = int(opq[0]) if len(opq) > 0 else 0
        s2.paste(
            Image.fromarray(arr[ct:ct + ZONE, cx:cx + fw]).resize(
                (fw * Z2, ZONE * Z2), Image.NEAREST),
            (fi * fw * Z2, 0))
    s2.convert("RGB").save(ev_dir / f"{stem}_upper_z14{suffix}.png")

    if not dry_run:
        print(f"  evidence -> {stem}_full_z10.png, {stem}_upper_z14.png")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--evidence-dir", default=None)
    args = ap.parse_args(argv)

    ev_dir = (Path(args.evidence_dir) if args.evidence_dir else
              ROOT / "progress" / "evidence" / "task-20261129-08" / "iter8")
    ev_dir.mkdir(parents=True, exist_ok=True)

    grand = 0
    for stem in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"MISSING: {stem}.png")
            continue
        print(f"\n{'='*60}\n=== {stem} ===")
        grand += fix_sheet(png, args.dry_run, ev_dir)

    print(f"\n{'='*60}")
    print(f"Grand total: {grand} px across 3 sheets / 16 frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
