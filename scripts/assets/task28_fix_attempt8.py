#!/usr/bin/env python3
"""Attempt 8: fix 3 round-7 zone under-reach findings.

Round-7 critic found text leaking in R03 desktop, R04b desktop+phone, and R11 phone
because a zone's box ended several pixels above the actual last ink row of the element
it was meant to remove.

Changes:
  R03.desktop  title_banner.h      36 → 50   (last text row y=52; h=50 → y=5-54)
  R04b.desktop content_area.y      82 → 68   (restore step ensures page_title overlap
  R04b.desktop content_area.h     228 → 242   region y=68-81 is preserved from base)
  R04b.phone   content_area.y      82 → 65
  R04b.phone   content_area.h     228 → 245
  R11.phone    title_panel.h       36 → 57   (last text row y=48, border to y=55, gap y=56-62)

Pipeline change (this script only): after all row-copy fills, restore every preserve_id
zone from base.  For non-overlapping zones this is a no-op; for R04b it restores the
y=68-81 / y=65-81 overlap between page_title fill and content_area preserve.

Measurement basis:
  R03 desktop: row-variance (std) in zone x-range on the reference — variance drops
    below 20 at y=53 (std=18.0), to 8.4 at y=54, to 0 at y=55; last text row is y=52.
    h=50 (covers y=5-54) gives 2-row margin past last text.

  R04b: compared R04 (page-1, same banner) vs R04b (page-2) row-variance in
    x=68-572.  R04b spikes relative to R04 at y=72 (std 81.8 vs 75.7), indicating
    "PERFECT CATCH +10" ink starts at y≈72.  content_area.y = 68 (4px before spike,
    desktop) and y = 65 (phone, spike at y=69).  page_title zone unchanged (h=76,
    fills y=5-81); restore step copies base[content_area] into plate after all fills,
    so y=68-81 / y=65-81 overlap is preserved from the reference.

  R11 phone: row-variance in zone x=240-554 — high variance (text) from y=21-48,
    border elements y=49-55, gap y=56-62 (std<9), next structure y=63+.
    h=57 (covers y=5-61) includes text, border and stops before y=63 clean gap.

$0.00 AI spend.  All 17 plates re-verified with plate_guard and check after the fix.

Usage:
  python scripts/assets/task28_fix_attempt8.py [--dry-run]
  python scripts/assets/task28_fix_attempt8.py --plates R03.desktop R04b.desktop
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
RAW       = REPO / "assets" / "_raw" / "task-20261129-28" / "attempt8"
PLATES    = REPO / "assets" / "backgrounds" / "plates"
REF       = REPO / "assets" / "reference"
SNAP_PY   = REPO / "scripts" / "assets" / "snap-reference.py"
CHECK_PY  = REPO / "scripts" / "assets" / "check.py"
GUARD_PY  = REPO / "scripts" / "assets" / "plate_guard.py"
LEAK_PY   = REPO / "scripts" / "assets" / "plate_leak_detect.py"
EVIDENCE  = REPO / "progress" / "evidence" / "task-20261129-28"

# ---------------------------------------------------------------------------
# Zone edits per plate (overrides only — same schema as attempt 7)
# ---------------------------------------------------------------------------
ZONE_EDITS: dict[str, dict] = {
    # R03 desktop: title_banner runs to y=52 (row-variance drops below 20 at y=53).
    # h=50 covers y=5-54, giving 2px margin past the last text row.
    "plate_R03.desktop": {
        "overrides": {"title_banner": {"h": 50}},
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "row-variance analysis (attempt 8): std<20 at y=53, std=0 at y=55; "
            "h=50 (y=5-54) covers all banner text with 2px margin"
        ),
    },

    # R04b desktop: content_area moved up from y=82 to y=68 so the restore step
    # preserves "PERFECT CATCH +10" first ink (at y≈72) from the reference.
    # page_title unchanged (y=5, h=76); overlap y=68-81 handled by restore step.
    "plate_R04b.desktop": {
        "overrides": {
            "content_area": {"y": 68, "h": 242},
        },
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "attempt 8: R04 vs R04b row-variance comparison shows content spike at y=72; "
            "content_area.y=68 (4px margin), restore_preserve step handles page_title overlap"
        ),
    },

    # R04b phone: same fix, phone spike at y≈69, use y=65 (4px margin).
    "plate_R04b.phone": {
        "overrides": {
            "content_area": {"y": 65, "h": 245},
        },
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "attempt 8: R04b phone variance spike at y=69; "
            "content_area.y=65 (4px margin), restore_preserve step handles page_title overlap"
        ),
    },

    # R11 phone: title_panel text runs to y=48, border to y=55, gap y=56-62.
    # h=57 covers y=5-61, stopping before the gap.
    "plate_R11.phone": {
        "overrides": {"title_panel": {"h": 57}},
        "removals": [],
        "additions": [],
        "measuredFrom": (
            "row-variance analysis (attempt 8) in zone x=240-554: "
            "text ends y=48, border y=49-55, gap y=56-62 (std<9); h=57 (y=5-61)"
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
# Image utilities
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
# Per-plate builder (with restore_preserve step)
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
    # This is a no-op when zones don't overlap, but correctly handles the R04b case
    # where content_area (preserve) overlaps with page_title (fill) after the y-shift.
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
        help="Rebuild only these plates, e.g. R03.desktop R04b.phone",
    )
    args = ap.parse_args(argv)

    RAW.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    print("=" * 64)
    print("task-20261129-28 Attempt 8 — fix 3 round-7 zone under-reach")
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
    guard_report = EVIDENCE / "guard-report-attempt8.json"
    rg = subprocess.run(
        ["python", str(GUARD_PY), "--report", str(guard_report)],
        cwd=str(REPO),
    )
    if rg.returncode != 0:
        print("plate_guard.py FAILED")
        return 1

    # --- Step 4: check.py ---
    print("\n--- Running check.py ---")
    check_report = EVIDENCE / "check-report-attempt8.json"
    rc = subprocess.run(
        ["python", str(CHECK_PY), str(PLATES), "--json", str(check_report)],
        cwd=str(REPO),
    )
    if rc.returncode != 0:
        print("check.py FAILED")
        return 1

    # --- Step 5: leak detector ---
    print("\n--- Running plate_leak_detect.py (all 17 plates) ---")
    leak_report = EVIDENCE / "leak-report-attempt8.json"
    rl = subprocess.run(
        ["python", str(LEAK_PY), "--report", str(leak_report)],
        cwd=str(REPO),
    )
    leak_pass = rl.returncode == 0

    print("\n" + "=" * 64)
    print("Attempt 8 complete — $0.00 AI spend")
    print(f"Guard report  : {guard_report.relative_to(REPO)}")
    print(f"Check report  : {check_report.relative_to(REPO)}")
    print(f"Leak report   : {leak_report.relative_to(REPO)}")
    print(f"Leak detector : {'PASS' if leak_pass else 'FAIL (see report)'}")
    return 0 if leak_pass else 1


if __name__ == "__main__":
    sys.exit(main())
