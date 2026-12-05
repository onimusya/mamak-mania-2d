#!/usr/bin/env python3
"""Attempt 9: fix round-8 findings — btn_next/btn_prev/btn_back/page_dots zones
sized to full button visual bounds instead of OCR text box only.

Round-8 critic found that btn_next on R04 (desktop+phone) and btn_prev, btn_back,
page_dots on R04b (desktop+phone) were sized to only the OCR-detected caption.
The button's coloured face, bevelled border with rivets, and icon (arrow, dots)
remained pixel-identical to the reference.

Fix: re-measure all 8 zones using button-colour-pixel extent (red face, grey
border/rivets, gold icons) in the reference images.  No AI calls; $0.00 spend.

Measurement basis (colour scan on reference images using is_btn_red/grey/gold
per-pixel classification across the full nav row area):

  R04 desktop  btn_next:  art extent y=299-347, x=473-639  → zone x=466,y=295,w=174,h=55
  R04 phone    btn_next:  art extent y=303-341, x=550-793  → zone x=543,y=299,w=251,h=46
  R04b desktop btn_prev:  art extent y=311-349, x=0-212    → zone x=0,y=311,w=215,h=42
  R04b desktop page_dots: art extent y=310-348, x=295-415  → zone x=293,y=310,w=124,h=42
  R04b desktop btn_back:  art extent y=311-351, x=462-583  → zone x=458,y=311,w=128,h=43
  R04b phone   btn_prev:  art extent y=311-347, x=0-241    → zone x=0,y=311,w=244,h=39
  R04b phone   page_dots: art extent y=307-349, x=376-415  → zone x=360,y=307,w=78,h=46
  R04b phone   btn_back:  art extent y=307-349, x=547-695  → zone x=543,y=307,w=153,h=46

Additional change on R04b phone: content_area.h reduced from 245 to 241 (covers
y=65-305 instead of y=65-309) so the restore_preserve step does not overwrite the
newly expanded btn_back/page_dots fills at y=307-310.  Pixel analysis confirmed
y=306 is background (var=609) and tutorial content ends by y=305; the button
top-border starts at y=307 (var=7463 jump).

Usage:
  python scripts/assets/task28_fix_attempt9.py [--dry-run]
  python scripts/assets/task28_fix_attempt9.py --plates R04.desktop R04b.phone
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
RAW       = REPO / "assets" / "_raw" / "task-20261129-28" / "attempt9"
PLATES    = REPO / "assets" / "backgrounds" / "plates"
REF       = REPO / "assets" / "reference"
SNAP_PY   = REPO / "scripts" / "assets" / "snap-reference.py"
CHECK_PY  = REPO / "scripts" / "assets" / "check.py"
GUARD_PY  = REPO / "scripts" / "assets" / "plate_guard.py"
LEAK_PY   = REPO / "scripts" / "assets" / "plate_leak_detect.py"
EVIDENCE  = REPO / "progress" / "evidence" / "task-20261129-28"

# ---------------------------------------------------------------------------
# Zone edits per plate (overrides only — same schema as prior attempts)
# ---------------------------------------------------------------------------
ZONE_EDITS: dict[str, dict] = {
    # R04 desktop: btn_next zone expanded from OCR text box to full button visual
    # (face, bevelled border, rivets, right-arrow gold icon).
    # Art extent: y=299-347 x=473-639; with margin → y=295-350 x=466-640.
    "plate_R04.desktop": {
        "overrides": {
            "btn_next": {"x": 466, "y": 295, "w": 174, "h": 55},
        },
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "attempt 9: button-colour pixel scan on reference R04-how-to-play.desktop.png "
            "— btn art x=473-639 y=299-347; zone x=466,y=295,w=174,h=55 (7px left margin, "
            "extends to right image edge, 4px top/bottom margin)"
        ),
    },

    # R04 phone: same fix for phone size.
    # Art extent: y=303-341 x=550-793; with margin → y=299-345 x=543-794.
    "plate_R04.phone": {
        "overrides": {
            "btn_next": {"x": 543, "y": 299, "w": 251, "h": 46},
        },
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "attempt 9: button-colour pixel scan on reference R04-how-to-play.phone.png "
            "— btn art x=550-793 y=303-341; zone x=543,y=299,w=251,h=46 (extends to "
            "right image edge)"
        ),
    },

    # R04b desktop: btn_prev, page_dots, btn_back all expanded to full visual bounds.
    # btn_prev art: y=311-349 x=0-212 → zone x=0,y=311,w=215,h=42
    # page_dots art: y=310-348 x=295-415 → zone x=293,y=310,w=124,h=42
    # btn_back art: y=311-351 x=462-583 → zone x=458,y=311,w=128,h=43
    # No content_area change needed: content_area covers y=68-309 ([68:310)),
    # all three button zones start at y=310 or y=311 — no restore-step conflict.
    "plate_R04b.desktop": {
        "overrides": {
            "btn_prev":   {"x": 0,   "y": 311, "w": 215, "h": 42},
            "page_dots":  {"x": 293, "y": 310, "w": 124, "h": 42},
            "btn_back":   {"x": 458, "y": 311, "w": 128, "h": 43},
        },
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "attempt 9: button-colour pixel scans on R04b-how-to-play-p2.desktop.png — "
            "btn_prev art x=0-212 y=311-349; page_dots art x=295-415 y=310-348; "
            "btn_back art x=462-583 y=311-351; zones add 5-7px margin all sides"
        ),
    },

    # R04b phone: same fix for phone size.
    # content_area.h reduced 245→241 to prevent restore_preserve from overwriting
    # btn_back/page_dots fills at y=307-309 (confirmed: y=306 is background var=609,
    # tutorial content ends ≤y=305; button top-border starts y=307 var=7463).
    # btn_prev art: y=311-347 x=0-241 → zone x=0,y=311,w=244,h=39
    # page_dots art: y=307-349 x=376-415 → zone x=360,y=307,w=78,h=46
    # btn_back art: y=307-349 x=547-695 → zone x=543,y=307,w=153,h=46
    "plate_R04b.phone": {
        "overrides": {
            "content_area": {"h": 241},
            "btn_prev":     {"x": 0,   "y": 311, "w": 244, "h": 39},
            "page_dots":    {"x": 360, "y": 307, "w": 78,  "h": 46},
            "btn_back":     {"x": 543, "y": 307, "w": 153, "h": 46},
        },
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "attempt 9: button-colour pixel scans on R04b-how-to-play-p2.phone.png — "
            "btn_prev art x=0-241 y=311-347; page_dots art x=376-415 y=307-349; "
            "btn_back art x=547-695 y=307-349; content_area.h=241 (y=65-305) to free "
            "y=307-309 from restore_preserve; zones add 5-7px margin"
        ),
    },
}

PLATE_MANIFEST: list[tuple[str, str, str, list[str]]] = [
    ("R01",  "desktop",  "R01-preloader",        []),
    ("R01",  "phone",    "R01-preloader",         []),
    ("R02",  "desktop",  "R02-title",             []),
    ("R02",  "phone",    "R02-title",             []),
    ("R03",  "desktop",  "R03-mode-select",       []),
    ("R03",  "phone",    "R03-mode-select",        []),
    ("R04",  "desktop",  "R04-how-to-play",       ["content_area"]),
    ("R04",  "phone",    "R04-how-to-play",        ["content_area"]),
    ("R04b", "desktop",  "R04b-how-to-play-p2",   ["content_area"]),
    ("R04b", "phone",    "R04b-how-to-play-p2",   ["content_area"]),
    ("R10",  "desktop",  "R10-results",           []),
    ("R10",  "phone",    "R10-results",            []),
    ("R11",  "desktop",  "R11-high-scores",        []),
    ("R11",  "phone",    "R11-high-scores",        []),
    ("R12",  "desktop",  "R12-settings",          []),
    ("R12",  "phone",    "R12-settings",           []),
    ("R13",  "portrait", "R13-rotate-prompt",     ["rotate_instruction"]),
]


# ---------------------------------------------------------------------------
# Image utilities (unchanged from attempt 8)
# ---------------------------------------------------------------------------

def _snap_reference(ref_png: Path, size: str) -> np.ndarray:
    out = RAW / f"{ref_png.stem}_{size}.base.png"
    flags = ["--overwrite"] if out.exists() else []
    r = subprocess.run(
        ["python", str(SNAP_PY), str(ref_png), str(out), "--size", size, *flags],
        capture_output=True, text=True, cwd=str(REPO),
    )
    if r.returncode != 0:
        raise RuntimeError(f"snap failed for {ref_png.name}: {r.stderr.strip()[:300]}")
    return np.array(Image.open(out).convert("RGB"), dtype=np.uint8)


def _code_fill_zone(plate: np.ndarray, base: np.ndarray,
                    x: int, y: int, w: int, h: int) -> None:
    """Fill the zone in `plate` with the least-distinct row from `base`."""
    img_h, img_w = plate.shape[:2]
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(img_w, x + w); y1 = min(img_h, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    region = base[y0:y1, x0:x1]
    zone_h = y1 - y0
    best_row_idx = 0
    best_distinct: int | None = None
    for row_i in range(zone_h):
        n = len(np.unique(region[row_i].reshape(-1, 3), axis=0))
        if best_distinct is None or n < best_distinct:
            best_distinct = n
            best_row_idx = row_i
    best_row = region[best_row_idx]
    plate[y0:y1, x0:x1] = np.tile(best_row[np.newaxis, :, :], (zone_h, 1, 1))


def _restore_preserve_zone(plate: np.ndarray, base: np.ndarray,
                            x: int, y: int, w: int, h: int) -> None:
    """Copy the zone from `base` into `plate` (overrides any prior fill in that region)."""
    img_h, img_w = plate.shape[:2]
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(img_w, x + w); y1 = min(img_h, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    plate[y0:y1, x0:x1] = base[y0:y1, x0:x1]


# ---------------------------------------------------------------------------
# Apply zone edits to JSON files
# ---------------------------------------------------------------------------

def apply_zone_edits(plate_key: str, edits: dict, dry_run: bool) -> bool:
    zones_path = PLATES / f"{plate_key}.zones.json"
    if not zones_path.exists():
        print(f"  ERROR  {plate_key}: zones JSON not found")
        return False

    data = json.loads(zones_path.read_text(encoding="utf-8"))
    zones: list[dict] = data["zones"]

    # Removals
    before = len(zones)
    zones = [z for z in zones if z["id"] not in edits.get("removals", [])]
    removed = before - len(zones)

    # Overrides
    changed: list[str] = []
    for z in zones:
        if z["id"] in edits.get("overrides", {}):
            for field, val in edits["overrides"][z["id"]].items():
                old = z.get(field)
                z[field] = val
                changed.append(f"{z['id']}.{field}:{old}→{val}")

    not_found = [k for k in edits.get("overrides", {})
                 if not any(z["id"] == k for z in zones)]
    if not_found:
        print(f"  WARN   {plate_key}: override IDs not found in JSON: {not_found}")

    # Additions
    for new_z in edits.get("additions", []):
        zones.append(new_z)

    data["zones"] = zones
    if "measuredFrom" in edits:
        data["measuredFrom"] = edits["measuredFrom"]

    summary: list[str] = []
    if removed:
        summary.append(f"removed {removed}")
    if changed:
        summary.append(", ".join(changed))
    if edits.get("additions"):
        summary.append(f"added {[a['id'] for a in edits['additions']]}")

    if dry_run:
        print(f"  [dry]  {plate_key}: {'; '.join(summary) or 'no changes'}")
    else:
        zones_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"  OK     {plate_key}: {'; '.join(summary)}")
    return True


# ---------------------------------------------------------------------------
# Per-plate builder (with restore_preserve step, unchanged from attempt 8)
# ---------------------------------------------------------------------------

def build_plate(screen: str, size: str, ref_stem: str,
                preserve_ids: list[str], dry_run: bool) -> bool:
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
        fills = sum(1 for z in zones if z["id"] not in preserve_ids)
        keeps = sum(1 for z in zones if z["id"] in preserve_ids)
        print(f"  [dry]  {label}: fill {fills} zones, preserve {keeps}")
        return True

    base  = _snap_reference(ref_png, size)
    plate = base.copy()

    # Pass 1: row-copy fill for all non-preserve zones.
    fills = 0
    keeps = 0
    for z in zones:
        if z["id"] in preserve_ids:
            keeps += 1
            continue
        _code_fill_zone(plate, base, z["x"], z["y"], z["w"], z["h"])
        fills += 1

    # Pass 2: restore preserve zones from base.
    # Handles the R04b page_title/content_area overlap correctly.
    for z in zones:
        if z["id"] in preserve_ids:
            _restore_preserve_zone(plate, base, z["x"], z["y"], z["w"], z["h"])

    img = Image.fromarray(plate, "RGB")
    img.save(plate_out, optimize=True)
    h_px, w_px = plate.shape[:2]
    img.resize((w_px * 3, h_px * 3), Image.NEAREST).save(preview_out, optimize=True)
    print(f"  OK     {label}: filled {fills}, restored {keeps} from base")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--plates", nargs="*",
        help="Rebuild only these plates, e.g. R04.desktop R04b.phone",
    )
    args = ap.parse_args(argv)

    RAW.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    print("=" * 64)
    print("task-20261129-28 Attempt 9 — fix 8 button zone under-reach")
    print("=" * 64)

    # --- Determine which plates to process ---
    if args.plates:
        wanted = {f"plate_{p}" for p in args.plates}
        edit_keys = [k for k in ZONE_EDITS if k in wanted]
        targets = [(s, z, r, p) for s, z, r, p in PLATE_MANIFEST
                   if f"plate_{s}.{z}" in wanted]
    else:
        edit_keys = list(ZONE_EDITS.keys())
        affected = set(ZONE_EDITS.keys())
        targets = [(s, z, r, p) for s, z, r, p in PLATE_MANIFEST
                   if f"plate_{s}.{z}" in affected]

    # --- Step 1: apply zone JSON edits ---
    print("\n--- Applying zone edits ---")
    for k in edit_keys:
        if not apply_zone_edits(k, ZONE_EDITS[k], args.dry_run):
            return 1

    if args.dry_run:
        print("\n--- Plate builds (dry run) ---")
        for s, z, r, p in targets:
            build_plate(s, z, r, p, dry_run=True)
        print("\n[dry-run] done — no files written")
        return 0

    # --- Step 2: rebuild affected plates ---
    print(f"\n--- Rebuilding {len(targets)} plate(s) ---")
    failures: list[str] = []
    for s, z, r, p in targets:
        if not build_plate(s, z, r, p, dry_run=False):
            failures.append(f"plate_{s}.{z}")
    if failures:
        print(f"\nFAILED: {', '.join(failures)}")
        return 1

    # --- Step 3: plate_guard on ALL 17 plates ---
    print("\n--- Running plate_guard.py (all 17 plates) ---")
    guard_report = EVIDENCE / "guard-report-attempt9.json"
    rg = subprocess.run(
        ["python", str(GUARD_PY), "--report", str(guard_report)],
        cwd=str(REPO),
    )
    if rg.returncode != 0:
        print("plate_guard.py FAILED")
        return 1

    # --- Step 4: check.py ---
    print("\n--- Running check.py ---")
    check_report = EVIDENCE / "check-report-attempt9.json"
    rc = subprocess.run(
        ["python", str(CHECK_PY), str(PLATES), "--json", str(check_report)],
        cwd=str(REPO),
    )
    if rc.returncode != 0:
        print("check.py FAILED")
        return 1

    # --- Step 5: leak detector ---
    print("\n--- Running plate_leak_detect.py (all 17 plates) ---")
    leak_report = EVIDENCE / "leak-report-attempt9.json"
    rl = subprocess.run(
        ["python", str(LEAK_PY), "--report", str(leak_report)],
        cwd=str(REPO),
    )
    leak_pass = rl.returncode == 0

    print("\n" + "=" * 64)
    print("Attempt 9 complete — $0.00 AI spend")
    print(f"Guard report  : {guard_report.relative_to(REPO)}")
    print(f"Check report  : {check_report.relative_to(REPO)}")
    print(f"Leak report   : {leak_report.relative_to(REPO)}")
    print(f"Leak detector : {'PASS' if leak_pass else 'FAIL (see report)'}")
    return 0 if leak_pass else 1


if __name__ == "__main__":
    sys.exit(main())
