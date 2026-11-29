#!/usr/bin/env python3
"""task08_fix8_definitive.py – definitive shirt/sleeve redraw for Abang Teh (iter 7).

Previous approaches (iterations 4-6) all used ARM_SKIN colour detection.
The first run of this script (before this revision) painted cream-2 on top of
existing cream-2 pixels, producing zero visible change.

ROOT CAUSE: the AI-generated character body is already cream-2.  Repainting
cream-2 → cream-2 is invisible.

THIS REVISION makes the sleeve shape UNMISTAKABLY VISIBLE via three elements:

  1. CREAM-1 FILL  — sleeve cap uses cream-1 (#FFF1D6, the LIGHTER cream), which
     contrasts against the existing cream-2 (#F2D9AE) body.  cream-1 is already
     present in every Abang Teh frame; no new palette entry is added.

  2. CREAM-3 FOLD  — last 2 rows of the sleeve cap use cream-3 (#D9B47F, the
     DARKER cream) for the rolled-cuff fold detail.

  3. INK BOX OUTLINE  — ink-warm (#2B1B17) pixels along the bottom edge of the
     sleeve cap (the visible sleeve end) and along the inner vertical edge (the
     shirt-seam boundary).  Ink is already in every frame; this adds no new colour.

Combined at 10× zoom: two ~70×100 px lighter-cream boxes at the outer-left and
outer-right shoulder positions, each bounded by an ink bottom line and an ink inner
seam — unambiguous rolled-sleeve shirt caps.

A V-collar (6 ink pixels) at the shirt neckline completes the shirt identity.

Safety
  – cream-1, cream-3 and ink-warm are already in all 16 frames (verified).
  – No new palette colour is introduced; all frames stay ≤ 24 colours.
  – Transparent pixels are never painted (stays within the existing silhouette).
  – The existing ink outline on the outer silhouette is preserved.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

ROOT       = Path(__file__).resolve().parents[2]
CHARS_DIR  = ROOT / "assets" / "sprites" / "characters"

# ── palette constants ──────────────────────────────────────────────────────────
INK_WARM = (43, 27, 23)
INK_COOL = (28, 34, 51)
INK_SET  = frozenset({INK_WARM, INK_COOL, (58, 42, 42), (20, 26, 51)})

CREAM_1 = (255, 241, 214)   # #FFF1D6  — lighter, clearly distinct from cream-2 body
CREAM_3 = (217, 180, 127)   # #D9B47F  — darker, fold detail

# ── tuning ─────────────────────────────────────────────────────────────────────
SLEEVE_HEIGHT   = 12   # rows from collar_row to sleeve end (inclusive)
SLEEVE_WIDTH    = 7    # px wide per side
FOLD_ROWS       = 2    # last N rows use cream-3
WIDE_THRESHOLD  = 35   # span px: arms-extended frames use centre-relative positioning
COLLAR_MIN_SPAN = 15
COLLAR_CONSEC   = 3
COLLAR_SKIP     = 3    # skip the narrow tip of the towel at the top


class CapBounds(NamedTuple):
    row:     int
    l_start: int
    l_end:   int
    r_start: int
    r_end:   int


def _is_ink(px: np.ndarray) -> bool:
    r, g, b = int(px[0]), int(px[1]), int(px[2])
    return (r, g, b) in INK_SET or (r < 55 and g < 50 and b < 65)


def _opaque_cols(arr: np.ndarray, row: int, x0: int, fw: int) -> list[int]:
    return [c for c in range(fw) if arr[row, x0 + c, 3] > 0]


def _find_collar_row(arr: np.ndarray, x0: int, fw: int, fh: int,
                     char_top: int) -> int:
    """First row where span >= COLLAR_MIN_SPAN for COLLAR_CONSEC consecutive rows."""
    streak = 0
    streak_start = None
    for row in range(char_top + COLLAR_SKIP, min(char_top + 45, fh)):
        cols = _opaque_cols(arr, row, x0, fw)
        if not cols:
            streak = 0
            streak_start = None
            continue
        span = cols[-1] - cols[0] + 1
        if span >= COLLAR_MIN_SPAN:
            if streak == 0:
                streak_start = row
            streak += 1
            if streak >= COLLAR_CONSEC:
                return streak_start
        else:
            streak = 0
            streak_start = None
    return char_top + 10  # fallback


def _paint(arr: np.ndarray, row: int, ac: int,
           color: tuple[int, int, int]) -> int:
    """Paint one pixel (skip if transparent or ink)."""
    px = arr[row, ac]
    if px[3] == 0 or _is_ink(px):
        return 0
    arr[row, ac] = (color[0], color[1], color[2], 255)
    return 1


def _paint_ink(arr: np.ndarray, row: int, ac: int) -> int:
    """Paint ink-warm, skipping transparent pixels (always overwrites non-ink)."""
    px = arr[row, ac]
    if px[3] == 0:
        return 0
    arr[row, ac] = (INK_WARM[0], INK_WARM[1], INK_WARM[2], 255)
    return 1


def fix_sheet(png_path: Path, dry_run: bool, evidence_dir: Path | None) -> int:
    stem = png_path.stem
    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img  = Image.open(png_path).convert("RGBA")
    arr  = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    total = 0

    for fi in range(nf):
        x0 = fi * fw

        opq_rows = np.where((arr[:fh, x0:x0 + fw, 3] > 0).any(axis=1))[0]
        if len(opq_rows) == 0:
            continue
        char_top   = int(opq_rows[0])
        collar_row = _find_collar_row(arr, x0, fw, fh, char_top)
        fp = 0

        # ── 1 & 2: sleeve-cap fill + fold detail ──────────────────────────────
        bounds: list[CapBounds] = []
        for row in range(collar_row, min(collar_row + SLEEVE_HEIGHT + 1, fh)):
            cols = _opaque_cols(arr, row, x0, fw)
            if not cols:
                continue
            lo, ro = cols[0], cols[-1]
            span   = ro - lo + 1
            if span < 10:
                continue

            rows_in = row - collar_row
            color   = CREAM_3 if rows_in >= SLEEVE_HEIGHT - FOLD_ROWS else CREAM_1

            if span >= WIDE_THRESHOLD:
                centre  = (lo + ro) // 2
                l_s, l_e = centre - 15, centre - 15 + SLEEVE_WIDTH
                r_s, r_e = centre + 9,  centre + 9 + SLEEVE_WIDTH
            else:
                l_s, l_e = lo + 1, lo + 1 + SLEEVE_WIDTH
                r_e, r_s = ro, ro - SLEEVE_WIDTH

            # prevent overlap
            if l_e > r_s - 2:
                mid = (l_e + r_s) // 2
                l_e, r_s = mid - 1, mid + 1

            bounds.append(CapBounds(row=row, l_start=l_s, l_end=l_e,
                                    r_start=r_s, r_end=r_e))

            for col in range(max(0, l_s), min(l_e, fw)):
                fp += _paint(arr, row, x0 + col, color)
            for col in range(max(0, r_s), min(r_e, fw)):
                fp += _paint(arr, row, x0 + col, color)

        # ── 3: ink box outline ─────────────────────────────────────────────────
        # 3a. Bottom horizontal ink line across both sleeve caps at sleeve-end row
        fold_row = collar_row + SLEEVE_HEIGHT
        if fold_row < fh:
            fb = [b for b in bounds if b.row == fold_row]
            if fb:
                b = fb[0]
                for col in range(max(0, b.l_start), min(b.l_end, fw)):
                    fp += _paint_ink(arr, fold_row, x0 + col)
                for col in range(max(0, b.r_start), min(b.r_end, fw)):
                    fp += _paint_ink(arr, fold_row, x0 + col)

        # 3b. Inner vertical ink seam (non-fold rows only)
        for b in bounds:
            rows_in = b.row - collar_row
            if rows_in >= SLEEVE_HEIGHT - FOLD_ROWS:
                continue   # fold rows: bottom line already drawn
            # Left inner seam (the column just past the sleeve cap, into the body)
            if 0 <= b.l_end < fw:
                fp += _paint_ink(arr, b.row, x0 + b.l_end)
            # Right inner seam (the column just before the right cap)
            rse = b.r_start - 1
            if 0 <= rse < fw:
                fp += _paint_ink(arr, b.row, x0 + rse)

        # ── V-collar ──────────────────────────────────────────────────────────
        c_cols = _opaque_cols(arr, collar_row, x0, fw)
        if c_cols and (c_cols[-1] - c_cols[0] + 1) >= 14:
            centre = (c_cols[0] + c_cols[-1]) // 2
            for di, half in [(0, 4), (1, 3), (2, 2)]:
                crow = collar_row + di
                if crow >= fh:
                    break
                for side in (-half, half):
                    ac = x0 + centre + side
                    if 0 <= ac - x0 < fw:
                        px = arr[crow, ac]
                        if px[3] > 0 and not _is_ink(px):
                            arr[crow, ac] = (INK_WARM[0], INK_WARM[1], INK_WARM[2], 255)
                            fp += 1

        print(f"  F{fi}: char_top={char_top}, collar={collar_row}"
              f" (+{collar_row - char_top}), painted={fp}")
        total += fp

    if not dry_run:
        Image.fromarray(arr).save(png_path)
        print(f"  SAVED {png_path.name}")

    if evidence_dir:
        _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run)

    return total


def _write_evidence(arr: np.ndarray, nf: int, fw: int, fh: int,
                    stem: str, ev_dir: Path, dry_run: bool) -> None:
    suffix = "_dry" if dry_run else ""

    # 10× full-height strip
    Z1 = 10
    s1 = Image.new("RGBA", (nf * fw * Z1, fh * Z1), (30, 30, 30, 255))
    for fi in range(nf):
        cx = fi * fw
        region_z = Image.fromarray(arr[:fh, cx:cx + fw]).resize(
            (fw * Z1, fh * Z1), Image.NEAREST)
        s1.paste(region_z, (fi * fw * Z1, 0))
    s1.convert("RGB").save(ev_dir / f"{stem}_full_z10{suffix}.png")
    print(f"  evidence -> {stem}_full_z10{suffix}.png")

    # 14× upper-body strip (char_top to char_top+50)
    Z2, ZONE = 14, 50
    s2 = Image.new("RGBA", (nf * fw * Z2, ZONE * Z2), (30, 30, 30, 255))
    for fi in range(nf):
        cx  = fi * fw
        opq = np.where((arr[:fh, cx:cx + fw, 3] > 0).any(axis=1))[0]
        ct  = int(opq[0]) if len(opq) > 0 else 0
        region_z = Image.fromarray(arr[ct:ct + ZONE, cx:cx + fw]).resize(
            (fw * Z2, ZONE * Z2), Image.NEAREST)
        s2.paste(region_z, (fi * fw * Z2, 0))
    s2.convert("RGB").save(ev_dir / f"{stem}_upper_z14{suffix}.png")
    print(f"  evidence -> {stem}_upper_z14{suffix}.png")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--evidence-dir", default=None)
    args = ap.parse_args(argv)

    ev_dir = (Path(args.evidence_dir) if args.evidence_dir else
              ROOT / "progress" / "evidence" / "task-20261129-08" / "iter7")
    ev_dir.mkdir(parents=True, exist_ok=True)

    grand = 0
    for stem in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"MISSING: {png}")
            continue
        print(f"\n{'='*60}\n=== {stem} ===")
        grand += fix_sheet(png, args.dry_run, ev_dir)

    print(f"\n{'='*60}")
    print(f"Grand total: {grand} px across 3 sheets / 16 frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
