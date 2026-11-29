#!/usr/bin/env python3
"""task08_fix7_ateh_sleeves_v2.py – add rolled short sleeves to Abang Teh (iteration 6).

Root-cause analysis of iteration-5 failure
-------------------------------------------
The previous fix script (task08_fix6_ateh_sleeves.py) targeted a zone calculated
from char_top + skip (9 or 5 rows), which covers the mug/tea-stream area.  The
ARM_SKIN colours that exist in that zone belong to the warm-amber tea stream VFX,
not the character's body.  The script painted ~2500 pixels of tea stream cream
(which were already cream-adjacent), not a sleeve.

Actual arm location (from pixel diagnostics)
--------------------------------------------
  ateh_throw / ateh_cheer : ARM_SKIN cluster starts at char_top + 27
  ateh_idle_pull          : ARM_SKIN cluster starts at char_top + 33
                            (there is also a small cluster at char_top+5..+10,
                             the forearm visible above the upper mug)

Fix strategy
------------
For each frame:
  1. Find char_top (topmost opaque row).
  2. Main arm cluster  = all ARM_SKIN pixels in rows >= char_top + MAIN_ARM_SKIP.
  3. Find the MIN row of the main arm cluster = the shoulder junction.
  4. Paint ARM_SKIN pixels in rows shoulder_row .. shoulder_row + SLEEVE_DEPTH - 1
     cream-2 (#F2D9AE, light sleeve fabric).
  5. Paint ARM_SKIN pixels in row shoulder_row + SLEEVE_DEPTH (fold row) cream-3
     (#D9B47F, slightly darker = visible rolled-cuff fold line).
  6. For idle_pull only: also paint ALL ARM_SKIN pixels in the UPPER zone
     (rows char_top+5 .. char_top+MAIN_ARM_SKIP-1) cream-2.
     These are the 2–6 pixels of the forearm visible above the upper mug.

Both cream-2 and cream-3 are already present in every Abang Teh frame, so the
per-frame palette count is unchanged.  INK outline pixels are never repainted.

Usage:
  python scripts/art/task08_fix7_ateh_sleeves_v2.py [--dry-run] [--evidence-dir DIR]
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

# ── palette constants ──────────────────────────────────────────────────────────
# Arm/body skin colours used by Abang Teh's visible arm/forearm.
ARM_SKIN: frozenset[tuple[int, int, int]] = frozenset({
    (217, 145, 74),   # wood-1  #D9914A
    (201, 129, 58),   # dough-3 #C9813A
    (201, 119, 58),   # satay-1 #C9773A
    (169,  98, 47),   # wood-2  #A9622F
    (143,  74, 37),   # satay-2 #8F4A25
})

INK_WARM = (43, 27, 23)   # #2B1B17
INK_COOL = (28, 34, 51)   # #1C2233

# Sleeve fabric colours.
CREAM_2 = (242, 217, 174)   # #F2D9AE  — sleeve base colour
CREAM_3 = (217, 180, 127)   # #D9B47F  — rolled-cuff fold line (slightly darker)

# ── per-sheet arm zone configuration ──────────────────────────────────────────
# main_arm_skip  : offset from char_top where the actual arm cluster begins.
# sleeve_frac    : fraction of total arm height (rows) to paint as sleeve fabric.
#                  0.45 = cover ~shoulder to just above elbow (the rolled-up part).
# min_sleeve     : minimum sleeve rows regardless of fraction.
# upper_zone     : for idle_pull, also handle the small arm cluster above the mugs.
# upper_skip     : start of upper zone = char_top + upper_skip.
SHEET_CONFIG: dict[str, dict] = {
    "ateh_idle_pull": {
        "main_arm_skip": 33,
        "sleeve_frac":   0.45,
        "min_sleeve":    2,
        "upper_zone":    True,
        "upper_skip":    5,
    },
    "ateh_throw": {
        "main_arm_skip": 27,
        "sleeve_frac":   0.45,
        "min_sleeve":    2,
        "upper_zone":    False,
    },
    "ateh_cheer": {
        "main_arm_skip": 27,
        "sleeve_frac":   0.45,
        "min_sleeve":    2,
        "upper_zone":    False,
    },
}


def _is_ink(r: int, g: int, b: int) -> bool:
    return (r, g, b) in {INK_WARM, INK_COOL} or (r < 50 and g < 45 and b < 60)


def _paint_region(arr: np.ndarray, x0: int, fh: int,
                  row_range: range, fw: int,
                  fold_row: int | None,
                  label: str) -> int:
    """Paint all ARM_SKIN pixels in row_range cream.  Returns pixel count."""
    painted = 0
    for row in row_range:
        if row < 0 or row >= fh:
            continue
        colour = CREAM_3 if (fold_row is not None and row == fold_row) else CREAM_2
        for col in range(fw):
            ac = x0 + col
            px = arr[row, ac]
            if px[3] == 0:
                continue
            rgb = (int(px[0]), int(px[1]), int(px[2]))
            if rgb not in ARM_SKIN:
                continue
            arr[row, ac] = (colour[0], colour[1], colour[2], 255)
            painted += 1
    if painted:
        print(f"      {label}: {painted} px painted")
    return painted


def fix_ateh_sleeve_v2(png_path: Path, dry_run: bool,
                       evidence_dir: Path | None) -> int:
    stem = png_path.stem
    cfg = SHEET_CONFIG[stem]

    meta = json.loads(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png_path).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    total_painted = 0

    for fi in range(nf):
        x0 = fi * fw
        frame = arr[:fh, x0:x0 + fw]

        # Locate char_top.
        opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
        if len(opaque_rows) == 0:
            print(f"    F{fi}: empty frame, skipped")
            continue
        char_top = int(opaque_rows[0])

        frame_painted = 0
        main_arm_start = char_top + cfg["main_arm_skip"]

        # ── upper zone (idle_pull only) ────────────────────────────────────────
        if cfg["upper_zone"]:
            upper_start = char_top + cfg["upper_skip"]
            upper_end   = main_arm_start  # exclusive
            # Find ARM_SKIN pixels in this zone.
            has_upper = False
            for row in range(upper_start, min(upper_end, fh)):
                for col in range(fw):
                    px = arr[row, x0 + col]
                    if px[3] > 0 and (int(px[0]), int(px[1]), int(px[2])) in ARM_SKIN:
                        has_upper = True
                        break
                if has_upper:
                    break
            if has_upper:
                n = _paint_region(arr, x0, fh,
                                  range(upper_start, upper_end), fw,
                                  fold_row=None,
                                  label=f"F{fi} upper-arm zone (rows {upper_start}-{upper_end-1})")
                frame_painted += n

        # ── main arm cluster ──────────────────────────────────────────────────
        # Find the CONTIGUOUS ARM_SKIN cluster starting at main_arm_start.
        # We stop counting when we see GAP_THRESHOLD consecutive rows with no ARM_SKIN
        # (separates the arm from the lower-body / legs further down).
        GAP_THRESHOLD  = 4   # rows
        MAX_ARM_HEIGHT = 20  # cap to avoid merging with legs if gap detection fails

        min_arm_row: int | None = None
        max_arm_row: int | None = None
        consecutive_gap = 0

        for row in range(main_arm_start, fh):
            has_arm = False
            for col in range(fw):
                px = arr[row, x0 + col]
                if px[3] > 0 and (int(px[0]), int(px[1]), int(px[2])) in ARM_SKIN:
                    has_arm = True
                    break

            if has_arm:
                if min_arm_row is None:
                    min_arm_row = row
                max_arm_row = row
                consecutive_gap = 0
                # Cap arm height to avoid merging with legs.
                if max_arm_row - min_arm_row + 1 >= MAX_ARM_HEIGHT:
                    break
            else:
                if min_arm_row is not None:
                    consecutive_gap += 1
                    if consecutive_gap >= GAP_THRESHOLD:
                        break  # end of contiguous arm cluster

        if min_arm_row is None:
            print(f"    F{fi}: no main arm ARM_SKIN found (char_top={char_top})")
            continue

        # Compute sleeve rows using fraction of total contiguous arm height.
        total_arm_rows = max_arm_row - min_arm_row + 1
        sleeve_depth   = max(cfg["min_sleeve"], int(total_arm_rows * cfg["sleeve_frac"]))
        sleeve_end_row = min_arm_row + sleeve_depth   # exclusive
        fold_row       = sleeve_end_row               # one extra fold-line row

        n = _paint_region(arr, x0, fh,
                          range(min_arm_row, fold_row + 1),
                          fw,
                          fold_row=fold_row,
                          label=f"F{fi} sleeve rows {min_arm_row}-{fold_row} "
                                f"({sleeve_depth}/{total_arm_rows} arm rows)")
        frame_painted += n

        print(f"  {stem} F{fi}: char_top={char_top}, arm_rows={min_arm_row}-{max_arm_row} "
              f"(total={total_arm_rows}), sleeve={min_arm_row}-{sleeve_end_row-1}, "
              f"fold={fold_row}, painted={frame_painted}")
        total_painted += frame_painted

    if dry_run:
        print(f"  [dry-run] would save {png_path.name} ({total_painted} px)")
        if evidence_dir:
            _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run=True)
        return total_painted

    Image.fromarray(arr).save(png_path)
    print(f"  SAVED {png_path.name} (total {total_painted} px painted)")

    if evidence_dir:
        _write_evidence(arr, nf, fw, fh, stem, evidence_dir, dry_run=False)

    return total_painted


def _write_evidence(arr: np.ndarray, nf: int, fw: int, fh: int,
                    stem: str, evidence_dir: Path, dry_run: bool) -> None:
    """Write 10x nearest-neighbour zoom strip for the shoulder region only."""
    ZOOM = 10
    # Show only the rows around the arm zone (char_top+20 to char_top+60).
    # We'll dynamically find char_top from the first frame.
    x0 = 0
    opaque = np.where((arr[:fh, x0:x0 + fw, 3] > 0).any(axis=1))[0]
    char_top = int(opaque[0]) if len(opaque) else 0
    zone_start = max(0, char_top + 20)
    zone_end   = min(fh, char_top + 70)
    zone_h     = zone_end - zone_start

    strip_w = nf * fw * ZOOM
    strip_h = zone_h * ZOOM
    strip = Image.new("RGBA", (strip_w, strip_h), (30, 30, 30, 255))
    for fi in range(nf):
        cx = fi * fw
        region = arr[zone_start:zone_end, cx:cx + fw]
        region_img = Image.fromarray(region)
        region_z = region_img.resize((fw * ZOOM, zone_h * ZOOM), Image.NEAREST)
        strip.paste(region_z, (fi * fw * ZOOM, 0))

    suffix = "_dryrun" if dry_run else ""
    out_path = evidence_dir / f"{stem}_sleeve_v6{suffix}.png"
    strip.convert("RGB").save(out_path)
    print(f"  evidence -> {out_path.name}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--evidence-dir", default=None)
    args = ap.parse_args(argv)

    ev_dir: Path | None = None
    if args.evidence_dir:
        ev_dir = Path(args.evidence_dir).resolve()
        ev_dir.mkdir(parents=True, exist_ok=True)
    else:
        ev_dir = ROOT / "progress" / "evidence" / "task-20261129-08" / "iter6"
        ev_dir.mkdir(parents=True, exist_ok=True)

    total = 0
    for stem in SHEET_CONFIG:
        png = CHARS_DIR / f"{stem}.png"
        if not png.exists():
            print(f"MISSING: {stem}.png")
            continue
        print(f"\n=== {stem} ===")
        total += fix_ateh_sleeve_v2(png, args.dry_run, ev_dir)

    print(f"\nTotal pixels painted: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
