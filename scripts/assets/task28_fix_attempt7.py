#!/usr/bin/env python3
"""Attempt 7: OCR-derived zone corrections for 8 plates with round-6 leaks.

Method change (round-7, per lead notes): zone coordinates derived from
rapidocr-onnxruntime at 3x NN upscale on each reference image, 6px padding.
Manual overrides only where OCR would hit world-text (R02 building sign) or
misses a rotated stamp corner (R10 desktop NEW BEST!).

Affected plates (8):
  R02.phone    btn_how_to_play ends 9px short (text y=227-245, zone ends y=234)
  R03.phone    SELECTED badge (y=309) has no zone
  R04.desktop  btn_next/page_dots misplaced into content_area; btn_back too narrow
  R04.phone    btn_back/btn_next/page_dots all mis-measured
  R04b.desktop btn_back/page_dots inside content_area (regression); real BACK/pg missing
  R10.desktop  new_best_stamp undersized for rotated stamp (corners at y=292-299)
  R10.phone    score_total/new_best_stamp/receipt_panel too small
  R11.phone    tab zones 16px short (text at y=72-88, zones end y=78)

All corrections: $0.00 AI spend.  Pipeline unchanged (plate = snapped ref outside
zones + row-copy fill inside zones; content_area and rotate_instruction are
preserve_ids and are never filled).

Usage:
  python scripts/assets/task28_fix_attempt7.py [--dry-run]
  python scripts/assets/task28_fix_attempt7.py --plates R02.phone R03.phone
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

REPO     = Path(__file__).resolve().parents[2]
RAW      = REPO / "assets" / "_raw" / "task-20261129-28" / "attempt7"
PLATES   = REPO / "assets" / "backgrounds" / "plates"
REF      = REPO / "assets" / "reference"
SNAP_PY  = REPO / "scripts" / "assets" / "snap-reference.py"
CHECK_PY = REPO / "scripts" / "assets" / "check.py"
GUARD_PY = REPO / "scripts" / "assets" / "plate_guard.py"
LEAK_PY  = REPO / "scripts" / "assets" / "plate_leak_detect.py"
EVIDENCE = REPO / "progress" / "evidence" / "task-20261129-28"

# ---------------------------------------------------------------------------
# Zone edits per plate
# overrides: existing zone_id -> {field: new_value, ...}
# removals:  zone IDs to delete entirely from the JSON
# additions: new zone dicts to append
# All coordinates measured from OCR at 3x on the reference, padded by 6px.
# ---------------------------------------------------------------------------
ZONE_EDITS: dict[str, dict] = {

    # R02.phone: OCR detects "HOW TO PLAY" at y=227 h=18 -> with 6px: y=221 h=30.
    # Current zone starts at y=206 (button face top); keep x/w, extend h to cover text.
    # New h=43: y=206 to y=249 (OCR text ends y=245 + 4px extra).
    "plate_R02.phone": {
        "overrides": {"btn_how_to_play": {"h": 43}},
        "removals": [],
        "additions": [],
    },

    # R03.phone: OCR detects "SELECTED" badge at x=246 y=309 w=73 h=16.
    # Pad 6px: x=240 y=303 w=85 h=28.  No existing zone covers this.
    "plate_R03.phone": {
        "overrides": {},
        "removals": [],
        "additions": [
            {"id": "selected_badge", "x": 240, "y": 303, "w": 85, "h": 28, "kind": "label"},
        ],
    },

    # R04.desktop: OCR on reference:
    #   NEXT  x=493 y=312 w=67 h=24  =>  pad6: x=487 y=306 w=79 h=36
    #   BACK  x= 66 y=315 w=58 h=18  =>  extend btn_back width to 135 (K at x=124 + margin)
    #   1/2   x=298 y=318 w=37 h=19  =>  pad6: x=292 y=312 w=49 h=31
    # Previous btn_next (x=577,y=239) and page_dots (x=152,y=294) were inside content_area.
    "plate_R04.desktop": {
        "overrides": {
            "btn_back":  {"w": 135},
            "btn_next":  {"x": 487, "y": 306, "w": 79, "h": 36},
            "page_dots": {"x": 292, "y": 312, "w": 49, "h": 31},
        },
        "removals": [],
        "additions": [],
    },

    # R04.phone: OCR on reference:
    #   BACK  x=146 y=314 w=54 h=19  =>  pad6: x=140 y=308 w=66 h=31
    #   NEXT  x=594 y=312 w=61 h=21  =>  pad6: x=588 y=306 w=73 h=33
    #   1/2   x=380 y=324 w=32 h=17  =>  pad6: x=374 y=318 w=44 h=29
    "plate_R04.phone": {
        "overrides": {
            "btn_back":  {"x": 140, "y": 308, "w": 66, "h": 31},
            "btn_next":  {"x": 588, "y": 306, "w": 73, "h": 33},
            "page_dots": {"x": 374, "y": 318, "w": 44, "h": 29},
        },
        "removals": [],
        "additions": [],
    },

    # R04b.desktop: existing btn_back (x=449,y=217) and page_dots (x=256,y=263) are both
    # inside content_area (y=82-310) and corrupt tutorial text — remove them.
    # OCR on reference:
    #   BACK  x=490 y=321 w=71 h=23  =>  pad6: x=484 y=315 w=83 h=35
    #   PREV  x=146 y=324 w=42 h=15  =>  pad6: x=140 y=318 w=54 h=27
    #   2/2   x=305 y=331 w=34 h=18  =>  pad6: x=299 y=325 w=46 h=30
    "plate_R04b.desktop": {
        "overrides": {
            "btn_prev": {"x": 140, "y": 318, "w": 54, "h": 27},
        },
        "removals": ["btn_back", "page_dots"],
        "additions": [
            {"id": "btn_back",  "x": 484, "y": 315, "w": 83, "h": 35, "kind": "button"},
            {"id": "page_dots", "x": 299, "y": 325, "w": 46, "h": 30, "kind": "label"},
        ],
    },

    # R10.desktop: OCR detects NEW BEST! at x=364 y=247 w=97 h=41.  Stamp is rotated
    # so axis-aligned pixel extent is wider; critic found rows 292-299 still leaked.
    # Extend generously: x=350 y=235 w=125 h=75 (ends y=310).
    "plate_R10.desktop": {
        "overrides": {
            "new_best_stamp": {"x": 350, "y": 235, "w": 125, "h": 75},
        },
        "removals": [],
        "additions": [],
    },

    # R10.phone: OCR on reference:
    #   JUMLAH 004800  x=280 y=235 w=184 h=20  =>  score_total x=273 y=215 w=200 h=55
    #   NEW            x=486 y=218 w= 64 h=17  }
    #   BEST!          x=485 y=236 w= 77 h=36  }  =>  new_best_stamp x=476 y=208 w=96 h=74
    # Also extend receipt_panel from h=136 (ends y=152) to h=200 (ends y=216) to cover
    # PERFECT/MAX COMBO/LEVEL/TIME items at y=155-202 (not flagged but unzoned).
    "plate_R10.phone": {
        "overrides": {
            "receipt_panel":  {"h": 200},
            "score_total":    {"x": 273, "y": 215, "w": 200, "h": 55},
            "new_best_stamp": {"x": 476, "y": 208, "w":  96, "h": 74},
        },
        "removals": [],
        "additions": [],
    },

    # R11.phone: OCR detects MAMAK at y=72 h=16 (ends y=88); PASAR MALAM at y=74 h=13.
    # Current zones h=28 end at y=78, missing y=78-88.  Extend h to 44 (y=50-94).
    "plate_R11.phone": {
        "overrides": {
            "tab_mamak": {"h": 44},
            "tab_pasar": {"h": 44},
        },
        "removals": [],
        "additions": [],
    },

    # R04b.phone: same misplacement as R04b.desktop — btn_prev (x=12) misses actual
    # PREV text at x=162; btn_back (x=670) misses actual BACK text at x=583;
    # page_dots (y=338) misses 2/2 text at y=329.
    # OCR 3x on reference:
    #   BACK  x=583 y=317 w=75 h=25  =>  pad6: x=577 y=311 w=87 h=37
    #   PREV  x=162 y=320 w=51 h=20  =>  pad6: x=156 y=314 w=63 h=32
    #   2/2   x=377 y=329 w=38 h=19  =>  pad6: x=371 y=323 w=50 h=31
    "plate_R04b.phone": {
        "overrides": {
            "btn_prev":  {"x": 156, "y": 314, "w": 63, "h": 32},
            "btn_back":  {"x": 577, "y": 311, "w": 87, "h": 37},
            "page_dots": {"x": 371, "y": 323, "w": 50, "h": 31},
        },
        "removals": [],
        "additions": [],
    },

    # R10.desktop: receipt_panel starts at y=72 but receipt header text sits at y=18-60.
    # OCR 3x on reference:
    #   "RESTORAN MAMAK MANIA 24 JAM"  y=25  =>  extend panel up to y=18
    #   "RESIT"                         y=42  =>  within extended range
    # New: y=18, h=214 (covers y=18-232, overlapping score_total start).
    "plate_R10.desktop": {
        "overrides": {
            "receipt_panel":  {"y": 18, "h": 214},
            "new_best_stamp": {"x": 350, "y": 235, "w": 125, "h": 75},
        },
        "removals": [],
        "additions": [],
    },

    # R11.desktop: OCR detects PASARMALAM at x=267 w=118, ending at x=385.
    # tab_pasar zone ends at x=178+186=364, missing x=364-385.
    # Extend w from 186 to 210 (x=178+210=388, covers full PASAR MALAM text).
    "plate_R11.desktop": {
        "overrides": {
            "tab_pasar": {"w": 210},
        },
        "removals": [],
        "additions": [],
    },
}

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

SIZE_PRESETS = {"desktop": (640, 360), "phone": (794, 360), "portrait": (195, 332)}


# ---------------------------------------------------------------------------
# Image utilities (unchanged from previous attempts)
# ---------------------------------------------------------------------------

def _snap_reference(ref_png: Path, size: str) -> np.ndarray:
    out = RAW / f"{ref_png.stem}_{size}.base.png"
    flags = ["--overwrite"] if out.exists() else []
    r = subprocess.run(
        ["python", str(SNAP_PY), str(ref_png), str(out), "--size", size, *flags],
        capture_output=True, text=True, cwd=str(REPO))
    if r.returncode != 0:
        raise RuntimeError(f"snap failed for {ref_png.name}: {r.stderr.strip()[:300]}")
    return np.array(Image.open(out).convert("RGB"), dtype=np.uint8)


def _code_fill_zone(plate: np.ndarray, base: np.ndarray,
                    x: int, y: int, w: int, h: int) -> None:
    h_img, w_img = plate.shape[:2]
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(w_img, x + w); y1 = min(h_img, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    region = base[y0:y1, x0:x1]
    zone_h = y1 - y0
    best_row_idx = 0; best_distinct = None
    for row_i in range(zone_h):
        n = len(np.unique(region[row_i].reshape(-1, 3), axis=0))
        if best_distinct is None or n < best_distinct:
            best_distinct = n; best_row_idx = row_i
    best_row = region[best_row_idx]
    plate[y0:y1, x0:x1] = np.tile(best_row[np.newaxis, :, :], (zone_h, 1, 1))


# ---------------------------------------------------------------------------
# Apply zone edits to JSON
# ---------------------------------------------------------------------------

def apply_zone_edits(plate_key: str, edits: dict, dry_run: bool) -> bool:
    zones_path = PLATES / f"{plate_key}.zones.json"
    if not zones_path.exists():
        print(f"  ERROR  {plate_key}: zones JSON not found"); return False
    data = json.loads(zones_path.read_text(encoding="utf-8"))
    zones: list[dict] = data["zones"]

    before = len(zones)
    zones = [z for z in zones if z["id"] not in edits.get("removals", [])]
    removed = before - len(zones)

    changed: list[str] = []
    for z in zones:
        if z["id"] in edits.get("overrides", {}):
            for field, val in edits["overrides"][z["id"]].items():
                old = z.get(field)
                z[field] = val
                changed.append(f"{z['id']}.{field}:{old}->{val}")

    not_found = [k for k in edits.get("overrides", {})
                 if not any(z["id"] == k for z in zones)]
    if not_found:
        print(f"  WARN   {plate_key}: override IDs not found: {not_found}")

    for new_z in edits.get("additions", []):
        zones.append(new_z)

    data["zones"] = zones
    data["measuredFrom"] = (
        "OCR at 3x NN upscale (rapidocr-onnxruntime 1.4.4), "
        "6px padding per side, attempt 7"
    )

    summary: list[str] = []
    if removed:
        summary.append(f"removed {removed}")
    if changed:
        summary.append(f"changed: {', '.join(changed)}")
    if edits.get("additions"):
        summary.append(f"added: {', '.join(a['id'] for a in edits['additions'])}")

    if dry_run:
        print(f"  [dry]  {plate_key}: {'; '.join(summary) or 'no changes'}")
    else:
        zones_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        print(f"  OK     {plate_key}: {'; '.join(summary)}")
    return True


# ---------------------------------------------------------------------------
# Per-plate builder
# ---------------------------------------------------------------------------

def build_plate(screen: str, size: str, ref_stem: str,
                preserve_ids: list[str], dry_run: bool) -> bool:
    ref_png     = REF    / f"{ref_stem}.{size}.png"
    zones_path  = PLATES / f"plate_{screen}.{size}.zones.json"
    plate_out   = PLATES / f"plate_{screen}.{size}.png"
    preview_out = PLATES / f"plate_{screen}.{size}@3x.png"
    label = f"plate_{screen}.{size}"

    if not ref_png.exists():
        print(f"  ERROR  {label}: ref not found: {ref_png}"); return False
    if not zones_path.exists():
        print(f"  ERROR  {label}: zones JSON not found"); return False

    zones = json.loads(zones_path.read_text(encoding="utf-8"))["zones"]

    if dry_run:
        fills = sum(1 for z in zones if z["id"] not in preserve_ids)
        keeps = sum(1 for z in zones if z["id"] in preserve_ids)
        print(f"  [dry]  {label}: fill {fills}, preserve {keeps}")
        return True

    base  = _snap_reference(ref_png, size)
    plate = base.copy()
    fills = 0; keeps = 0
    for z in zones:
        if z["id"] in preserve_ids:
            keeps += 1; continue
        _code_fill_zone(plate, base, z["x"], z["y"], z["w"], z["h"])
        fills += 1

    img = Image.fromarray(plate, "RGB")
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
    ap.add_argument("--plates", nargs="*",
                    help="Rebuild only these plates, e.g. R02.phone R03.phone")
    args = ap.parse_args(argv)

    RAW.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    print("=" * 64)
    print("task-20261129-28 Attempt 7 — OCR-derived zone corrections")
    print("=" * 64)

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

    # Step 1: apply zone JSON edits
    print("\n--- Applying zone edits ---")
    for k in edit_keys:
        if not apply_zone_edits(k, ZONE_EDITS[k], args.dry_run):
            return 1

    if args.dry_run:
        print("\n--- Plate builds (dry run) ---")
        for s, z, r, p in targets:
            build_plate(s, z, r, p, dry_run=True)
        print("\n[dry-run] done")
        return 0

    # Step 2: rebuild affected plates
    print(f"\n--- Rebuilding {len(targets)} plate(s) ---")
    failures: list[str] = []
    for s, z, r, p in targets:
        if not build_plate(s, z, r, p, dry_run=False):
            failures.append(f"plate_{s}.{z}")
    if failures:
        print(f"\nFAILED: {', '.join(failures)}")
        return 1

    # Step 3: plate_guard on ALL 17
    print("\n--- plate_guard.py (all 17 plates) ---")
    guard_report = EVIDENCE / "guard-report-attempt7.json"
    rg = subprocess.run(
        ["python", str(GUARD_PY), "--report", str(guard_report)], cwd=str(REPO))
    if rg.returncode != 0:
        print("plate_guard.py FAILED"); return 1

    # Step 4: check.py
    print("\n--- check.py ---")
    check_report = EVIDENCE / "check-report-attempt7.json"
    rc = subprocess.run(
        ["python", str(CHECK_PY), str(PLATES), "--json", str(check_report)], cwd=str(REPO))
    if rc.returncode != 0:
        print("check.py FAILED"); return 1

    # Step 5: leak detector
    print("\n--- plate_leak_detect.py (all 17 plates) ---")
    leak_report = EVIDENCE / "leak-report-attempt7.json"
    rl = subprocess.run(
        ["python", str(LEAK_PY), "--report", str(leak_report)], cwd=str(REPO))
    leak_pass = rl.returncode == 0

    print("\n" + "=" * 64)
    print("Attempt 7 complete — $0.00 AI spend")
    print(f"Guard report  : {guard_report.relative_to(REPO)}")
    print(f"Check report  : {check_report.relative_to(REPO)}")
    print(f"Leak report   : {leak_report.relative_to(REPO)}")
    print(f"Leak detector : {'PASS' if leak_pass else 'FAIL (see report)'}")
    return 0 if leak_pass else 1


if __name__ == "__main__":
    sys.exit(main())
