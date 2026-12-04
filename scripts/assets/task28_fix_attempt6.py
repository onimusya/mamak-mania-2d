#!/usr/bin/env python3
"""Attempt 6 — fix 5 round-5 findings: zones misaligned, too wide, or missing.

Round-5 critic found five defect classes:
1. R02 desktop  btn_play/btn_how_to_play/btn_high_scores  — zone chain off by one button-height
2. R02 phone    btn_high_scores / btn_settings            — zones short of real plaques
3. R03 desktop  card_mamak / card_pasar                  — zones too wide, erasing Ali + scene
4. R03 phone    card_mamak / card_pasar                  — same issue, Ali at x=36 inside zone
5. R10 desktop  receipt_panel / score_total              — left item-name column + JUMLAH uncovered
6. R11 desktop  tab_mamak / tab_pasar                    — zones a few px short of captions

All fixes are pure zone-coordinate corrections + plate rebuild (code-only, $0.00 AI spend).

Measurement basis:
- R02 desktop: reviewer-confirmed plaque pixel bounds: PLAY y191-234, HOW-TO-PLAY y240-268,
  HIGH-SCORES y271-299, SETTINGS y300-332 (settings was already correct from attempt 5).
- R02 phone: reviewer-confirmed plaque bounds: HIGH-SCORES y265-300, SETTINGS y300-335.
- R03: consistent-vertical-edge analysis (avg gradient over y=50-310 for each col).
  Desktop: strong edge clusters at x=138-160 (left card L-edge), x=300 (left card R-edge),
  x=335 (right card L-edge), x=508-510 (right card R-edge).
  Phone (794px): strong clusters at x=165-187 (left card L-edge), x=421-427 (right card L-edge),
  x=628 (right card R-edge). Left card right edge estimated proportionally ~x367.
  Fixing to cover only the card area, not the painted waiter character Ali at x~36-162.
- R10 desktop: pixel-brightness scan of ref vs plate. Item-name column starts at x≈100-121
  (y72-231); zone extended left from x=248 to x=96. JUMLAH total at y=232-251 x=194-439 has
  no zone — fixed by extending score_total up from y=252 to y=230, and widening from x=200 to x=136.
- R11 desktop: per-row brightness scan of tab area. MAMAK text spans y=44-83 x=50-199;
  PASAR text spans y=44-83 x=180-359. Current zones start at y=50 and end at y=78. Extended
  to y=43 and h=41 (y43-83), and widened x/w to cover full text extents.

Usage:
  python scripts/assets/task28_fix_attempt6.py [--dry-run]
  python scripts/assets/task28_fix_attempt6.py --plates R02.desktop R03.phone

Needs: Python 3.10+, Pillow, numpy.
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
RAW       = REPO / "assets" / "_raw" / "task-20261129-28" / "attempt6"
PLATES    = REPO / "assets" / "backgrounds" / "plates"
REF       = REPO / "assets" / "reference"
SNAP_PY   = REPO / "scripts" / "assets" / "snap-reference.py"
CHECK_PY  = REPO / "scripts" / "assets" / "check.py"
GUARD_PY  = REPO / "scripts" / "assets" / "plate_guard.py"
EVIDENCE  = REPO / "progress" / "evidence" / "task-20261129-28"

# ---------------------------------------------------------------------------
# Zone corrections — specific zone IDs that need fixing
# ---------------------------------------------------------------------------
# Format: plate_key → {zone_id: {field: new_value, ...}}
ZONE_CORRECTIONS: dict[str, dict[str, dict]] = {
    # --- R02 desktop: button chain was off by one button-height ---
    # Reviewer-confirmed real plaque bounds:
    #   PLAY ~y191-234, HOW TO PLAY ~y240-268, HIGH SCORES ~y271-299, SETTINGS y300-332 (unchanged)
    "plate_R02.desktop": {
        "btn_play":        {"y": 191, "h": 43},   # was y=163, h=42
        "btn_how_to_play": {"y": 240, "h": 28},   # was y=206, h=28
        "btn_high_scores": {"y": 271, "h": 28},   # was y=240, h=28
        # btn_settings stays y=300, h=32 (already correct)
    },

    # --- R02 phone: HIGH SCORES and SETTINGS zones short of real plaques ---
    # Reviewer-confirmed real plaque bounds: HIGH-SCORES ~y265-300, SETTINGS ~y300-335
    "plate_R02.phone": {
        "btn_high_scores": {"y": 265, "h": 35},   # was y=240, h=28
        "btn_settings":    {"y": 300, "h": 35},   # was y=275, h=28
    },

    # --- R03 desktop: card zones too wide, erasing painted scene including Ali ---
    # Consistent vertical-edge analysis (avg gradient over y=50-310):
    #   Left card: edge cluster at x=138-160 (L-frame), x=300 (R-frame)
    #   Right card: edge cluster at x=335 (L-frame), x=508-510 (R-frame)
    "plate_R03.desktop": {
        "card_mamak": {"x": 140, "y": 48, "w": 160, "h": 268},  # was x=28, w=272
        "card_pasar":  {"x": 335, "y": 48, "w": 176, "h": 268},  # was x=340, w=272
    },

    # --- R03 phone: same issue, Ali starts at x=36 inside zone ---
    # Phone edge analysis (794px): left card frame at x=165-187, right card at x=421-427, x=628.
    # Left card right edge ~x367 (proportional from desktop width ratio).
    "plate_R03.phone": {
        "card_mamak": {"x": 163, "y": 48, "w": 204, "h": 268},  # was x=36, w=322
        "card_pasar":  {"x": 419, "y": 48, "w": 211, "h": 268},  # was x=436, w=322
    },

    # --- R10 desktop: item-name column left of receipt_panel + JUMLAH line uncovered ---
    # Pixel-brightness scan: item names at y=72-231, x=100-247 (outside old zone x=248-414).
    # JUMLAH total at y=232-251, x=194-439 — gap between old receipt_panel (ends y=232)
    # and score_total (starts y=252). Fixed by extending receipt_panel left and score_total up.
    "plate_R10.desktop": {
        "receipt_panel": {"x": 96, "y": 72, "w": 320, "h": 160},  # was x=248, w=166
        "score_total":   {"x": 136, "y": 230, "w": 278, "h": 50}, # was x=200, y=252, w=240, h=28
    },

    # --- R11 desktop: tab zones a few pixels short of real caption extents ---
    # Per-row brightness scan: MAMAK text at y=44-83, x=50-199; PASAR text at y=44-83, x=180-359.
    # Current zones start y=50 (miss y=44-49) and end y=78 (miss y=78-83).
    # score_table starts at y=84 — no overlap with new zones ending at y=83 (y+h=43+41=84).
    "plate_R11.desktop": {
        "tab_mamak": {"x": 48, "y": 43, "w": 156, "h": 41},   # was x=68, y=50, w=116, h=28
        "tab_pasar":  {"x": 178, "y": 43, "w": 186, "h": 41}, # was x=192, y=50, w=152, h=28
    },
}

# Plates that need rebuilding (derived from ZONE_CORRECTIONS keys)
AFFECTED_PLATES: list[str] = sorted(ZONE_CORRECTIONS.keys())

# Full PLATE_MANIFEST (same as Attempt 5 — to run guard on all 17)
PLATE_MANIFEST: list[tuple[str, str, str, list[str]]] = [
    ("R01",  "desktop",  "R01-preloader",        []),
    ("R01",  "phone",    "R01-preloader",         []),
    ("R02",  "desktop",  "R02-title",             []),
    ("R02",  "phone",    "R02-title",             []),
    ("R03",  "desktop",  "R03-mode-select",       []),
    ("R03",  "phone",    "R03-mode-select",       []),
    ("R04",  "desktop",  "R04-how-to-play",       ["content_area"]),
    ("R04",  "phone",    "R04-how-to-play",       ["content_area"]),
    ("R04b", "desktop",  "R04b-how-to-play-p2",   ["content_area"]),
    ("R04b", "phone",    "R04b-how-to-play-p2",   ["content_area"]),
    ("R10",  "desktop",  "R10-results",           []),
    ("R10",  "phone",    "R10-results",           []),
    ("R11",  "desktop",  "R11-high-scores",       []),
    ("R11",  "phone",    "R11-high-scores",       []),
    ("R12",  "desktop",  "R12-settings",          []),
    ("R12",  "phone",    "R12-settings",          []),
    ("R13",  "portrait", "R13-rotate-prompt",     ["rotate_instruction"]),
]

SIZE_PRESETS: dict[str, tuple[int, int]] = {
    "desktop":  (640, 360),
    "phone":    (794, 360),
    "portrait": (195, 332),
}

REF_NAMES: dict[str, str] = {
    r: ref_stem
    for r, size, ref_stem, _ in PLATE_MANIFEST
    for _ in [None]  # just for the dict comprehension
}
# Build a lookup: (screen, size) → ref_stem
REF_LOOKUP: dict[tuple[str, str], str] = {
    (r, size): ref_stem for r, size, ref_stem, _ in PLATE_MANIFEST
}


# ---------------------------------------------------------------------------
# Image utilities (same pattern as Attempt 5)
# ---------------------------------------------------------------------------

def _snap_reference(ref_png: Path, size: str) -> np.ndarray:
    """Snap reference to logical size via snap-reference.py and return as uint8 array."""
    out = RAW / f"{ref_png.stem}_{size}.base.png"
    flags = ["--overwrite"] if out.exists() else []
    r = subprocess.run(
        ["python", str(SNAP_PY), str(ref_png), str(out), "--size", size, *flags],
        capture_output=True,
        text=True,
        cwd=str(REPO),
    )
    if r.returncode != 0:
        raise RuntimeError(f"snap failed for {ref_png.name}: {r.stderr.strip()[:300]}")
    return np.array(Image.open(out).convert("RGB"), dtype=np.uint8)


def _code_fill_zone(plate: np.ndarray, base: np.ndarray, x: int, y: int, w: int, h: int) -> None:
    """Fill zone in `plate` with the least-distinct row from `base` within the zone."""
    h_img, w_img = plate.shape[:2]
    x0 = max(0, x);     y0 = max(0, y)
    x1 = min(w_img, x + w); y1 = min(h_img, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    region = base[y0:y1, x0:x1]
    zone_h = y1 - y0
    best_row_idx = 0
    best_distinct: int | None = None
    for row_i in range(zone_h):
        row = region[row_i]
        n = len(np.unique(row.reshape(-1, 3), axis=0))
        if best_distinct is None or n < best_distinct:
            best_distinct = n
            best_row_idx = row_i
    best_row = region[best_row_idx]
    plate[y0:y1, x0:x1] = np.tile(best_row[np.newaxis, :, :], (zone_h, 1, 1))


# ---------------------------------------------------------------------------
# Apply zone corrections to JSON files
# ---------------------------------------------------------------------------

def apply_zone_corrections(dry_run: bool) -> bool:
    """Update zone JSON files with the corrected coordinates."""
    print("\n--- Applying zone corrections ---")
    all_ok = True
    for plate_key, corrections in sorted(ZONE_CORRECTIONS.items()):
        zones_path = PLATES / f"{plate_key}.zones.json"
        if not zones_path.exists():
            print(f"  ERROR  {plate_key}: zones JSON not found")
            all_ok = False
            continue
        data = json.loads(zones_path.read_text(encoding="utf-8"))
        changed: list[str] = []
        not_found: list[str] = []
        for zone in data["zones"]:
            zone_id = zone["id"]
            if zone_id in corrections:
                for field, new_val in corrections[zone_id].items():
                    old_val = zone.get(field)
                    zone[field] = new_val
                    changed.append(f"{zone_id}.{field}: {old_val}→{new_val}")
        # Check for zone IDs in corrections that weren't found
        found_ids = {z["id"] for z in data["zones"]}
        for corr_id in corrections:
            if corr_id not in found_ids:
                not_found.append(corr_id)
        if not_found:
            print(f"  WARN   {plate_key}: zone IDs not found: {not_found}")
        if not changed:
            print(f"  WARN   {plate_key}: no changes applied — check ZONE_CORRECTIONS")
        else:
            if dry_run:
                print(f"  [dry]  {plate_key}: {', '.join(changed)}")
            else:
                zones_path.write_text(
                    json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                print(f"  OK     {plate_key}: {', '.join(changed)}")
    return all_ok


# ---------------------------------------------------------------------------
# Per-plate builder
# ---------------------------------------------------------------------------

def build_plate(screen: str, size: str, ref_stem: str, preserve_ids: list[str], dry_run: bool) -> bool:
    ref_png     = REF    / f"{ref_stem}.{size}.png"
    zones_path  = PLATES / f"plate_{screen}.{size}.zones.json"
    plate_out   = PLATES / f"plate_{screen}.{size}.png"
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
        fill_count = sum(1 for z in zones if z["id"] not in preserve_ids)
        keep_count = sum(1 for z in zones if z["id"] in preserve_ids)
        print(f"  [dry]  {label}: fill {fill_count} zones, preserve {keep_count}")
        return True

    base  = _snap_reference(ref_png, size)
    plate = base.copy()
    fills = 0
    keeps = 0
    for z in zones:
        if z["id"] in preserve_ids:
            keeps += 1
            continue
        _code_fill_zone(plate, base, z["x"], z["y"], z["w"], z["h"])
        fills += 1

    img = Image.fromarray(plate, mode="RGB")
    img.save(plate_out, optimize=True)
    h, w = plate.shape[:2]
    img.resize((w * 3, h * 3), Image.NEAREST).save(preview_out, optimize=True)
    print(f"  OK     {label}: filled {fills} zones, preserved {keeps}")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--plates", nargs="*",
        help="Rebuild only these plates (e.g. R02.desktop R03.phone). Default: all 7 affected.",
    )
    args = ap.parse_args(argv)

    RAW.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    print("=" * 64)
    print("task-20261129-28 Attempt 6 — zone-correction rebuild")
    print("Fixing: R02 desktop+phone button chain, R03 desktop+phone")
    print("        card zones (too wide → Ali erased), R10 desktop")
    print("        receipt+JUMLAH, R11 desktop tab zones")
    print("=" * 64)

    # --- Step 1: apply zone JSON corrections ---
    if not apply_zone_corrections(args.dry_run):
        return 1

    # --- Step 2: determine which plates to rebuild ---
    if args.plates:
        wanted = {f"plate_{p}" for p in args.plates}
        targets = [(s, z, r, p) for s, z, r, p in PLATE_MANIFEST if f"plate_{s}.{z}" in wanted]
        if not targets:
            print(f"\nError: none of {args.plates} match PLATE_MANIFEST")
            return 1
    else:
        # Rebuild only affected plates
        affected_set = set(ZONE_CORRECTIONS.keys())
        targets = [
            (s, z, r, p) for s, z, r, p in PLATE_MANIFEST
            if f"plate_{s}.{z}" in affected_set
        ]

    print(f"\n--- Rebuilding {len(targets)} plate(s) ---")
    if args.dry_run:
        for s, z, r, p in targets:
            build_plate(s, z, r, p, dry_run=True)
        print("\n[dry-run] done — no files written")
        return 0

    failures: list[str] = []
    for s, z, r, p in targets:
        ok = build_plate(s, z, r, p, dry_run=False)
        if not ok:
            failures.append(f"plate_{s}.{z}")
    if failures:
        print(f"\nFAILED: {', '.join(failures)}")
        return 1

    # --- Step 3: run plate_guard on ALL 17 plates ---
    print("\n--- Running plate_guard.py (all 17 plates) ---")
    guard_report = EVIDENCE / "guard-report-attempt6.json"
    r = subprocess.run(
        ["python", str(GUARD_PY), "--report", str(guard_report)],
        cwd=str(REPO),
    )
    if r.returncode != 0:
        print("plate_guard.py FAILED")
        return 1

    # --- Step 4: run check.py on the plates folder ---
    print("\n--- Running check.py ---")
    check_report = EVIDENCE / "check-report-attempt6.json"
    r2 = subprocess.run(
        ["python", str(CHECK_PY), str(PLATES), "--json", str(check_report)],
        cwd=str(REPO),
    )
    if r2.returncode != 0:
        print("check.py FAILED")
        return 1

    print("\n" + "=" * 64)
    print("Attempt 6 complete — zone corrections applied, plates rebuilt")
    print(f"Affected plates : {', '.join(k.replace('plate_', '') for k in sorted(ZONE_CORRECTIONS.keys()))}")
    print(f"Guard report    : {guard_report.relative_to(REPO)}")
    print(f"Check report    : {check_report.relative_to(REPO)}")
    print("Budget delta    : $0.00 (no AI calls)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
