#!/usr/bin/env python3
"""task08_fix6_ateh_sleeves.py – add rolled short sleeves to Abang Teh (iteration 5).

Round-4 critic finding: all 3 Abang Teh sheets show a sleeveless tank top.
DESIGN.md 6.3 requires 'rolled sleeves'. Reference R06 shows cream/white short
sleeves covering shoulder to just above the elbow.

Fix strategy (code-drawn, $0 API cost):
  For each frame of each sheet, paint arm-skin pixels in the shoulder/upper-arm
  zone with cream-2.  The warm wood/dough/satay colours serve dual duty as both
  the arm skin and the shirt's warm shadow side; painting the shoulder zone cream
  simultaneously adds the sleeve cap and makes the shirt uniformly cream
  (correct for a white shirt, as in reference R06).

  Sleeve zone per frame:
    rows  char_top + SKIP  ..  char_top + DEPTH   (see SLEEVE_CONFIG)
    full column width, but outlines (ink-warm) are never repainted.

  Fold line: the last 2 rows of the zone use cream-3 to indicate the rolled cuff.

Usage:
  python scripts/art/task08_fix6_ateh_sleeves.py [--dry-run] [--evidence-dir DIR]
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

# ── palette constants ─────────────────────────────────────────────────────────
# Arm/body skin colours (wood, dough, satay family) used as arm skin on Abang Teh.
# These also appear as the warm shadow side of the shirt; painting them cream is
# correct for a cream/white shirt with rolled sleeves.
ARM_SKIN: frozenset[tuple[int, int, int]] = frozenset({
    (217, 145, 74),   # wood-1  #D9914A  — dominant arm/shirt-shadow colour
    (201, 129, 58),   # dough-3 #C9813A
    (201, 119, 58),   # satay-1 #C9773A
    (169,  98, 47),   # wood-2  #A9622F
    (143,  74, 37),   # satay-2 #8F4A25
})

# Never repaint ink outlines.
INK_WARM = (43, 27, 23)   # #2B1B17
INK_COOL = (28, 34, 51)   # #1C2233

# Sleeve fabric colours (both already present in every ateh frame).
CREAM_2 = (242, 217, 174)  # #F2D9AE  — sleeve base
CREAM_3 = (217, 180, 127)  # #D9B47F  — rolled-cuff fold line (last 2 rows)

# ── sleeve-zone configuration ─────────────────────────────────────────────────
# skip:  rows from char_top to skip over the face/towel before painting begins.
# depth: total height of the sleeve zone (shoulder + upper arm to above elbow).
SLEEVE_CONFIG: dict[str, dict[str, int]] = {
    "ateh_idle_pull": {"skip": 9, "depth": 32},
    "ateh_throw":     {"skip": 5, "depth": 26},
    "ateh_cheer":     {"skip": 5, "depth": 26},
}


def _is_ink(r: int, g: int, b: int) -> bool:
    return (r, g, b) in {INK_WARM, INK_COOL} or (r < 50 and g < 45 and b < 60)


def fix_ateh_sleeve(png_path: Path, dry_run: bool, evidence_dir: Path | None) -> int:
    """Add cream sleeve fabric to Abang Teh's shoulder/upper-arm zone.

    Returns the count of pixels repainted.
    """
    stem = png_path.stem
    cfg = SLEEVE_CONFIG[stem]
    skip, depth = cfg["skip"], cfg["depth"]

    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    total_painted = 0

    for fi in range(nf):
        x0 = fi * fw
        frame = arr[:fh, x0:x0 + fw]

        # Find the topmost opaque row (char_top).
        opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
        if len(opaque_rows) == 0:
            continue
        char_top = int(opaque_rows[0])

        sleeve_start = char_top + skip
        sleeve_end   = min(char_top + depth, fh - 1)
        fold_start   = max(sleeve_start, sleeve_end - 2)

        frame_painted = 0
        for row in range(sleeve_start, sleeve_end + 1):
            for col in range(fw):
                ac = x0 + col
                px = arr[row, ac]
                if px[3] == 0:
                    continue
                r, g, b = int(px[0]), int(px[1]), int(px[2])
                if _is_ink(r, g, b):
                    continue
                if (r, g, b) not in ARM_SKIN:
                    continue
                # Choose sleeve colour: fold line at the bottom, fabric above.
                colour = CREAM_3 if row >= fold_start else CREAM_2
                arr[row, ac] = (colour[0], colour[1], colour[2], 255)
                frame_painted += 1

        total_painted += frame_painted
        print(f"    {stem} F{fi}: sleeve_rows={sleeve_start}-{sleeve_end}, "
              f"painted={frame_painted} px")

    if dry_run:
        print(f"  [dry-run] would save {png_path.name} ({total_painted} px total)")
        # Still write evidence if requested.
        if evidence_dir:
            _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run=True)
        return total_painted

    Image.fromarray(arr).save(png_path)
    print(f"  saved {png_path.name} ({total_painted} px painted)")

    if evidence_dir:
        _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run=False)

    return total_painted


def _write_evidence(arr: np.ndarray, nf: int, fw: int, fh: int,
                    stem: str, evidence_dir: Path, dry_run: bool) -> None:
    """Write a zoomed frame strip (8x nearest-neighbour) to evidence_dir."""
    ZOOM = 8
    strip_w = nf * fw * ZOOM
    strip_h = fh * ZOOM
    strip = Image.new("RGBA", (strip_w, strip_h), (0, 0, 0, 0))
    for fi in range(nf):
        x0 = fi * fw
        frame_img = Image.fromarray(arr[:fh, x0:x0 + fw])
        frame_z = frame_img.resize((fw * ZOOM, fh * ZOOM), Image.NEAREST)
        strip.paste(frame_z, (fi * fw * ZOOM, 0))
    suffix = "_dryrun" if dry_run else ""
    out_path = evidence_dir / f"{stem}_sleeve_v5{suffix}.png"
    strip.convert("RGB").save(out_path)
    print(f"  evidence → {out_path.relative_to(Path(__file__).resolve().parents[2])}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="Preview only, do not write PNG")
    ap.add_argument("--evidence-dir", default=None,
                    help="Write 8x zoomed strip here (default: progress/evidence/task-20261129-08/)")
    args = ap.parse_args(argv)

    ev_dir: Path | None = None
    if args.evidence_dir:
        ev_dir = Path(args.evidence_dir).resolve()
        ev_dir.mkdir(parents=True, exist_ok=True)
    else:
        default_ev = ROOT / "progress" / "evidence" / "task-20261129-08"
        default_ev.mkdir(parents=True, exist_ok=True)
        ev_dir = default_ev

    total = 0
    for stem in SLEEVE_CONFIG:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"  MISSING {png.name}")
            continue
        print(f"=== {stem} ===")
        total += fix_ateh_sleeve(png, args.dry_run, ev_dir)

    print(f"\nTotal pixels painted: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
