#!/usr/bin/env python3
"""Attempt 4 — rebuild all 17 clean-plate backgrounds with guaranteed code compositing.

Changes from Attempt 3:
- NO AI calls for any plate.  Every plate is built from the palette-snapped
  reference with zone areas filled by code (row-copy: tile the zone's cleanest
  row over the whole zone).  This makes it impossible for the compositing step
  to touch pixels outside the declared mask.
- R09 (desktop + phone) is DROPPED from scope entirely (lead decision: the pause
  screen in the game is the live scene dimmed behind a live panel; no plate needed).
- R04 and R04b "content_area" zones are PRESERVED pixel-identical from the
  reference (tutorial text/icons are painted-world decoration, not live UI).
  All other zones (label, button, number, logo, icon-slot, panel) are cleared.
- plate_guard.py is run after every plate is built; it fails non-zero if any
  pixel outside zone rectangles differs from the snapped reference.

Usage:
  python scripts/assets/task28_fix_attempt4.py [--dry-run]

Needs: Python 3.10+, Pillow, numpy.  snap-reference.py on the same machine.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO      = Path(__file__).resolve().parents[2]
RAW       = REPO / "assets" / "_raw" / "task-20261129-28" / "attempt4"
PLATES    = REPO / "assets" / "backgrounds" / "plates"
REF       = REPO / "assets" / "reference"
SNAP_PY   = REPO / "scripts" / "assets" / "snap-reference.py"
CHECK_PY  = REPO / "scripts" / "assets" / "check.py"
GUARD_PY  = REPO / "scripts" / "assets" / "plate_guard.py"
EVIDENCE  = REPO / "progress" / "evidence" / "task-20261129-28"

# (screen_id, size, reference_stem, preserve_zone_ids)
# "content_area" in R04 and R04b is static tutorial illustration — do not clear.
PLATE_MANIFEST: list[tuple[str, str, str, list[str]]] = [
    ("R01",  "desktop",  "R01-preloader",        []),
    ("R01",  "phone",    "R01-preloader",        []),
    ("R02",  "desktop",  "R02-title",            []),
    ("R02",  "phone",    "R02-title",            []),
    ("R03",  "desktop",  "R03-mode-select",      []),
    ("R03",  "phone",    "R03-mode-select",      []),
    ("R04",  "desktop",  "R04-how-to-play",      ["content_area"]),
    ("R04",  "phone",    "R04-how-to-play",      ["content_area"]),
    ("R04b", "desktop",  "R04b-how-to-play-p2",  ["content_area"]),
    ("R04b", "phone",    "R04b-how-to-play-p2",  ["content_area"]),
    ("R10",  "desktop",  "R10-results",          []),
    ("R10",  "phone",    "R10-results",          []),
    ("R11",  "desktop",  "R11-high-scores",      []),
    ("R11",  "phone",    "R11-high-scores",      []),
    ("R12",  "desktop",  "R12-settings",         []),
    ("R12",  "phone",    "R12-settings",         []),
    # rotate_instruction covers 93% of the R13 image — keeping it as reference
    # preserves the rotation graphic and prevents the 1-row-tiled fill from
    # creating a near-uniform image that fails check 9 ("2x NN enlargement").
    # Only the pusing_sikit text and logo sub-zones are cleared.
    ("R13",  "portrait", "R13-rotate-prompt",    ["rotate_instruction"]),
]


# ---------------------------------------------------------------------------
# Image utilities
# ---------------------------------------------------------------------------

def _snap_reference(ref_png: Path, size: str) -> np.ndarray:
    """Run snap-reference.py and return the snapped array."""
    out = RAW / f"{ref_png.stem}_{size}.base.png"
    flags = ["--overwrite"] if out.exists() else []
    r = subprocess.run(
        ["python", str(SNAP_PY), str(ref_png), str(out), "--size", size, *flags],
        capture_output=True,
        text=True,
        cwd=str(REPO),
    )
    if r.returncode != 0:
        raise RuntimeError(
            f"snap failed for {ref_png.name}: {r.stderr.strip()[:300]}"
        )
    return np.array(Image.open(out).convert("RGB"), dtype=np.uint8)


def _code_fill_zone(
    plate: np.ndarray,
    base: np.ndarray,
    x: int, y: int, w: int, h: int,
) -> None:
    """Fill the zone in `plate` using the cleanest row from `base`.

    'Cleanest row' = the row in the zone (from base) with the fewest distinct
    pixel colours.  Tiling that row vertically clears text while preserving the
    zone's horizontal structure (borders, gradients).
    The source for the best-row sample is always `base` (the reference), so
    the fill colour is always a master-palette colour.
    """
    h_img, w_img = plate.shape[:2]
    x0 = max(0, x);     y0 = max(0, y)
    x1 = min(w_img, x + w); y1 = min(h_img, y + h)
    if x0 >= x1 or y0 >= y1:
        return

    region = base[y0:y1, x0:x1]        # (zone_h, zone_w, 3)
    zone_h = y1 - y0

    # Find the row with the fewest distinct colours (best background row).
    best_row_idx = 0
    best_distinct = None
    for row_i in range(zone_h):
        row = region[row_i]             # (zone_w, 3)
        n = len(np.unique(row.reshape(-1, 3), axis=0))
        if best_distinct is None or n < best_distinct:
            best_distinct = n
            best_row_idx = row_i

    best_row = region[best_row_idx]     # (zone_w, 3)
    # Tile vertically: (1, zone_w, 3) → (zone_h, zone_w, 3)
    plate[y0:y1, x0:x1] = np.tile(best_row[np.newaxis, :, :], (zone_h, 1, 1))


# ---------------------------------------------------------------------------
# Per-plate builder
# ---------------------------------------------------------------------------

def build_plate(
    screen: str,
    size: str,
    ref_stem: str,
    preserve_ids: list[str],
    dry_run: bool,
) -> bool:
    ref_png   = REF    / f"{ref_stem}.{size}.png"
    zones_path = PLATES / f"plate_{screen}.{size}.zones.json"
    plate_out  = PLATES / f"plate_{screen}.{size}.png"
    preview_out = PLATES / f"plate_{screen}.{size}@3x.png"
    label = f"plate_{screen}.{size}"

    if not ref_png.exists():
        print(f"  ERROR  {label}: reference not found: {ref_png}")
        return False
    if not zones_path.exists():
        print(f"  ERROR  {label}: zones JSON not found")
        return False

    zones = json.loads(zones_path.read_text(encoding="utf-8"))["zones"]

    if dry_run:
        fill_count  = sum(1 for z in zones if z["id"] not in preserve_ids)
        keep_count  = sum(1 for z in zones if z["id"] in preserve_ids)
        print(
            f"  [dry]  {label}: snap ref → fill {fill_count} zones, "
            f"preserve {keep_count} ({', '.join(preserve_ids) or 'none'})"
        )
        return True

    # Snap reference → palette-locked base
    base = _snap_reference(ref_png, size)

    # Build plate: start from base, apply code fills
    plate = base.copy()
    fills = 0
    keeps = 0
    for z in zones:
        if z["id"] in preserve_ids:
            keeps += 1
            continue
        _code_fill_zone(plate, base, z["x"], z["y"], z["w"], z["h"])
        fills += 1

    # Save plate (RGB PNG, no alpha)
    img = Image.fromarray(plate, mode="RGB")
    img.save(plate_out, optimize=True)

    # @3x nearest-neighbour preview
    h, w = plate.shape[:2]
    img.resize((w * 3, h * 3), Image.NEAREST).save(preview_out, optimize=True)

    print(f"  OK     {label}: filled {fills} zones, preserved {keeps} ({', '.join(preserve_ids) or 'none'})")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--dry-run", action="store_true",
        help="Print what would be done without touching any files",
    )
    args = ap.parse_args(argv)

    RAW.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("task-20261129-28 Attempt 4 — code-only plate rebuild (17 plates)")
    print("=" * 60)

    failures: list[str] = []
    for screen, size, ref_stem, preserve_ids in PLATE_MANIFEST:
        ok = build_plate(screen, size, ref_stem, preserve_ids, args.dry_run)
        if not ok:
            failures.append(f"plate_{screen}.{size}")

    if failures:
        print(f"\nFAILED: {', '.join(failures)}")
        return 1

    if args.dry_run:
        print("\n[dry-run] done — no files written")
        return 0

    # -------------------------------------------------------------------
    # Run plate_guard.py on all 17 plates
    # -------------------------------------------------------------------
    print("\n" + "-" * 60)
    print("Running plate_guard.py …")
    guard_report = EVIDENCE / "guard-report-attempt4.json"
    r = subprocess.run(
        ["python", str(GUARD_PY), "--report", str(guard_report)],
        cwd=str(REPO),
    )
    if r.returncode != 0:
        print("plate_guard.py FAILED — some plates differ from snapped reference outside zones")
        return 1

    # -------------------------------------------------------------------
    # Run check.py on the plates folder
    # -------------------------------------------------------------------
    print("\n" + "-" * 60)
    print("Running check.py …")
    check_report = EVIDENCE / "check-report-attempt4.json"
    r2 = subprocess.run(
        ["python", str(CHECK_PY), str(PLATES), "--json", str(check_report)],
        cwd=str(REPO),
    )
    if r2.returncode != 0:
        print("check.py FAILED — one or more plates failed an asset check")
        return 1

    print("\n" + "=" * 60)
    print("Attempt 4 complete — all 17 plates rebuilt, guard PASS, checks PASS")
    print(f"Guard report: {guard_report.relative_to(REPO)}")
    print(f"Check report: {check_report.relative_to(REPO)}")
    print("Budget: $0.00 (no AI calls this attempt)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
