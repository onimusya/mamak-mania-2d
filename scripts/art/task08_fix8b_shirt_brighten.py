#!/usr/bin/env python3
"""task08_fix8b_shirt_brighten.py – shirt-zone brightening pass for Abang Teh.

The iter-7 fix added cream-1 sleeve caps + ink outlines.  But the character still
reads as bare-chested because the ENTIRE TORSO body was generated in cream-2
(#F2D9AE), which at display size looks like a warm skin tone, not shirt fabric.

This pass converts every cream-2 pixel in the shirt zone to cream-1 (#FFF1D6, the
lighter cream) so the shirt body becomes unmistakably "white/cream garment fabric",
distinct from the darker trousers below and the face above.

Scope: for each frame, row collar_row+3 (past the collar V) through collar_row+25.
Only cream-2 pixels are changed; glass, steel, teh, ink and all other colours are
preserved.  cream-3 fold-detail pixels (from the sleeve fix) are also preserved.

No new palette colour is added: cream-1 is already present in all 16 frames.
check.py check 7 (colour count ≤ 24) is unaffected because cream-2 also remains
in the lower half of every frame (legs, feet) and is not removed from the palette.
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

INK_WARM = (43, 27, 23)
INK_COOL = (28, 34, 51)
INK_SET  = frozenset({INK_WARM, INK_COOL, (58, 42, 42), (20, 26, 51)})

CREAM_1 = (255, 241, 214)   # #FFF1D6  — target shirt colour (lighter)
CREAM_2 = (242, 217, 174)   # #F2D9AE  — current body tone (reads as skin → convert)

# How far below collar_row to brighten (skipping the collar V rows at the top)
SHIRT_SKIP   = 3   # skip first 3 rows of collar zone (collar V lives here)
SHIRT_HEIGHT = 25  # total shirt zone below collar_row (collar_row+3..collar_row+27)

COLLAR_MIN_SPAN = 15
COLLAR_CONSEC   = 3
COLLAR_SKIP     = 3


def _is_ink(px: np.ndarray) -> bool:
    r, g, b = int(px[0]), int(px[1]), int(px[2])
    return (r, g, b) in INK_SET or (r < 55 and g < 50 and b < 65)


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
        if cols[-1] - cols[0] + 1 >= COLLAR_MIN_SPAN:
            if streak == 0:
                streak_start = row
            streak += 1
            if streak >= COLLAR_CONSEC:
                return streak_start
        else:
            streak = 0; streak_start = None
    return char_top + 10


def brighten_sheet(png_path: Path, dry_run: bool,
                   evidence_dir: Path | None) -> int:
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

        zone_start = collar_row + SHIRT_SKIP
        zone_end   = min(collar_row + SHIRT_HEIGHT, fh)
        fp = 0

        for row in range(zone_start, zone_end):
            for col in range(fw):
                px = arr[row, x0 + col]
                if px[3] == 0:
                    continue
                if _is_ink(px):
                    continue
                if (int(px[0]), int(px[1]), int(px[2])) == CREAM_2:
                    arr[row, x0 + col] = (CREAM_1[0], CREAM_1[1], CREAM_1[2], 255)
                    fp += 1

        print(f"  F{fi}: collar={collar_row}, zone=[{zone_start}-{zone_end}],"
              f" brightened={fp}")
        total += fp

    if not dry_run:
        Image.fromarray(arr).save(png_path)
        print(f"  SAVED {png_path.name}")

    if evidence_dir:
        _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run)

    return total


def _write_evidence(arr: np.ndarray, nf: int, fw: int, fh: int,
                    stem: str, ev_dir: Path, dry_run: bool) -> None:
    suffix = "_dry" if dry_run else "_b"
    Z1, Z2, ZONE = 10, 14, 50

    s1 = Image.new("RGBA", (nf * fw * Z1, fh * Z1), (30, 30, 30, 255))
    for fi in range(nf):
        cx = fi * fw
        s1.paste(
            Image.fromarray(arr[:fh, cx:cx + fw]).resize(
                (fw * Z1, fh * Z1), Image.NEAREST),
            (fi * fw * Z1, 0))
    s1.convert("RGB").save(ev_dir / f"{stem}_full_z10{suffix}.png")
    print(f"  evidence -> {stem}_full_z10{suffix}.png")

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
        grand += brighten_sheet(png, args.dry_run, ev_dir)

    print(f"\n{'='*60}")
    print(f"Grand total: {grand} cream-2→cream-1 conversions across 3 sheets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
