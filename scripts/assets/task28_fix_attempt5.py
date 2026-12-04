#!/usr/bin/env python3
"""Attempt 5 — fix 6 round-4 findings: zones too small or mis-positioned.

Round-4 critic found that on 6 of 9 screens a zone was too small or placed in the
wrong position, leaving the caption/number/name it should hide fully legible just
outside the zone box.  All fixes are pure zone-coordinate corrections + plate
rebuild (code-only, $0.00 AI spend).

Findings fixed:
1. R02 desktop  btn_settings     — shifted y down by 25 px (zone covered empty wood grain)
2. R03 phone    title_banner     — h expanded 6→56, x/w widened to cover full banner incl. right edge
3. R04 desktop  page_title       — h expanded 36→76; content_area start moved to y=82 to avoid overlap
4. R04 phone    page_title       — same fix as R04 desktop
5. R04b desktop page_title       — same fix (banner also at y≈42-75)
6. R04b phone   page_title       — same fix
7. R10 desktop  receipt_panel    — y raised 88→72, h extended 107→160 to cover all item lines
8. R11 desktop  score_table      — y raised 189→84, h extended 79→210 to cover all 10 rows

Zone measurement basis:
- R02: plaque sequence spacing → actual SETTINGS plaque at y≈300-332
- R03: row-variance analysis of reference (y=12-57, x=185-680)
- R04/R04b: row-variance confirms banner at y≈42-75; content_area shifted down to y=82
- R10: row-variance confirms content at y=76-226
- R11: row-variance shows 10 rows at y≈100-288

Usage:
  python scripts/assets/task28_fix_attempt5.py [--dry-run]
  python scripts/assets/task28_fix_attempt5.py --plates R02.desktop R03.phone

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
RAW       = REPO / "assets" / "_raw" / "task-20261129-28" / "attempt5"
PLATES    = REPO / "assets" / "backgrounds" / "plates"
REF       = REPO / "assets" / "reference"
SNAP_PY   = REPO / "scripts" / "assets" / "snap-reference.py"
CHECK_PY  = REPO / "scripts" / "assets" / "check.py"
GUARD_PY  = REPO / "scripts" / "assets" / "plate_guard.py"
EVIDENCE  = REPO / "progress" / "evidence" / "task-20261129-28"

# ---------------------------------------------------------------------------
# Zone corrections — only the specific zone IDs that need fixing
# ---------------------------------------------------------------------------
# Format: plate_key → {zone_id: {field: new_value, ...}}
ZONE_CORRECTIONS: dict[str, dict[str, dict]] = {
    "plate_R02.desktop": {
        "btn_settings": {"y": 300, "h": 32},         # was y=275,h=28 — covered empty wood grain above actual plaque
    },
    "plate_R03.phone": {
        "title_banner": {"x": 183, "y": 5, "w": 512, "h": 56},  # was x=254,y=0,w=385,h=6 — only covered sky
    },
    "plate_R04.desktop": {
        "page_title":   {"y": 5, "h": 76},            # was h=36 — banner runs y≈42-75
        "content_area": {"y": 82, "h": 228},          # was y=44,h=266 — moved below the banner
    },
    "plate_R04.phone": {
        "page_title":   {"y": 5, "h": 76},
        "content_area": {"y": 82, "h": 228},
    },
    "plate_R04b.desktop": {
        "page_title":   {"y": 5, "h": 76},
        "content_area": {"y": 82, "h": 228},
    },
    "plate_R04b.phone": {
        "page_title":   {"y": 5, "h": 76},
        "content_area": {"y": 82, "h": 228},
    },
    "plate_R10.desktop": {
        "receipt_panel": {"y": 72, "h": 160},         # was y=88,h=107 — missed first item + bottom stats
    },
    "plate_R11.desktop": {
        "score_table": {"y": 84, "w": 279, "h": 210}, # was y=189,h=79 — only covered 5 of 10 rows
    },
}

# Plates that need rebuilding (derived from ZONE_CORRECTIONS keys)
AFFECTED_PLATES: list[str] = sorted(ZONE_CORRECTIONS.keys())

# Full PLATE_MANIFEST (same as Attempt 4 — to run guard on all 17)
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
    ("R13",  "portrait", "R13-rotate-prompt",    ["rotate_instruction"]),
]


# ---------------------------------------------------------------------------
# Image utilities (same as Attempt 4)
# ---------------------------------------------------------------------------

def _snap_reference(ref_png: Path, size: str) -> np.ndarray:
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
    """Fill zone in `plate` with the cleanest row from `base` (fewest distinct colours)."""
    h_img, w_img = plate.shape[:2]
    x0 = max(0, x);     y0 = max(0, y)
    x1 = min(w_img, x + w); y1 = min(h_img, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    region = base[y0:y1, x0:x1]
    zone_h = y1 - y0
    best_row_idx = 0
    best_distinct = None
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
    for plate_key, corrections in ZONE_CORRECTIONS.items():
        zones_path = PLATES / f"{plate_key}.zones.json"
        if not zones_path.exists():
            print(f"  ERROR  {plate_key}: zones JSON not found")
            all_ok = False
            continue
        data = json.loads(zones_path.read_text(encoding="utf-8"))
        changed: list[str] = []
        for zone in data["zones"]:
            zone_id = zone["id"]
            if zone_id in corrections:
                for field, new_val in corrections[zone_id].items():
                    old_val = zone.get(field)
                    zone[field] = new_val
                    changed.append(f"{zone_id}.{field}: {old_val}→{new_val}")
        if not changed:
            print(f"  WARN   {plate_key}: no matching zone IDs found — check ZONE_CORRECTIONS")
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
    ref_png    = REF    / f"{ref_stem}.{size}.png"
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
        help="Rebuild only these plates (e.g. R02.desktop R03.phone). Default: all 8 affected.",
    )
    args = ap.parse_args(argv)

    RAW.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    print("=" * 64)
    print("task-20261129-28 Attempt 5 — zone-correction rebuild")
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
        affected_set = {k for k in ZONE_CORRECTIONS}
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
    guard_report = EVIDENCE / "guard-report-attempt5.json"
    r = subprocess.run(
        ["python", str(GUARD_PY), "--report", str(guard_report)],
        cwd=str(REPO),
    )
    if r.returncode != 0:
        print("plate_guard.py FAILED")
        return 1

    # --- Step 4: run check.py on the plates folder ---
    print("\n--- Running check.py ---")
    check_report = EVIDENCE / "check-report-attempt5.json"
    r2 = subprocess.run(
        ["python", str(CHECK_PY), str(PLATES), "--json", str(check_report)],
        cwd=str(REPO),
    )
    if r2.returncode != 0:
        print("check.py FAILED")
        return 1

    print("\n" + "=" * 64)
    print("Attempt 5 complete — zone corrections applied, plates rebuilt")
    print(f"Guard report : {guard_report.relative_to(REPO)}")
    print(f"Check report : {check_report.relative_to(REPO)}")
    print("Budget delta : $0.00 (no AI calls)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
