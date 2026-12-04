#!/usr/bin/env python3
"""Guard: verify every plate is pixel-identical to its palette-snapped reference outside zones.

For each plate in assets/backgrounds/plates/, snaps the matching reference image
to the same logical size with the master palette, then compares every pixel
*outside* the declared zone rectangles.  Any differing pixel is a failure.

Exits 0 only when every plate passes (zero changed pixels outside zones).

Usage:
  python scripts/assets/plate_guard.py
  python scripts/assets/plate_guard.py --plates-dir assets/backgrounds/plates
  python scripts/assets/plate_guard.py --report progress/evidence/task-20261129-28/guard-report.json

This guard makes it structurally impossible for the compositing pipeline to alter
characters, protected painted decoration (menu signs, wall art, the R02 signboard,
the R04/R04b tutorial illustrations) or any other background detail.

Needs: Python 3.10+, Pillow, numpy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

REPO      = Path(__file__).resolve().parents[2]
PLATES_DIR = REPO / "assets" / "backgrounds" / "plates"
REF_DIR   = REPO / "assets" / "reference"
SNAP_PY   = REPO / "scripts" / "assets" / "snap-reference.py"

SIZE_PRESETS: dict[str, tuple[int, int]] = {
    "desktop":  (640, 360),
    "phone":    (794, 360),
    "portrait": (195, 332),
}

# plate filename prefix → reference filename prefix
REF_MAP: dict[str, str] = {
    "plate_R01":  "R01-preloader",
    "plate_R02":  "R02-title",
    "plate_R03":  "R03-mode-select",
    "plate_R04":  "R04-how-to-play",
    "plate_R04b": "R04b-how-to-play-p2",
    "plate_R10":  "R10-results",
    "plate_R11":  "R11-high-scores",
    "plate_R12":  "R12-settings",
    "plate_R13":  "R13-rotate-prompt",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _snap_reference(ref_png: Path, size: str, cache_dir: Path) -> Path:
    """Palette-snap ref_png to logical size; cache by content hash so we only
    run snap-reference.py once per unique (input, size) pair in a guard run."""
    h = hashlib.md5(ref_png.read_bytes()).hexdigest()[:12]
    cached = cache_dir / f"{ref_png.stem}_{size}_{h}.png"
    if cached.exists():
        return cached
    r = subprocess.run(
        ["python", str(SNAP_PY), str(ref_png), str(cached), "--size", size],
        capture_output=True,
        text=True,
        cwd=str(REPO),
    )
    if r.returncode != 0:
        raise RuntimeError(
            f"snap-reference.py failed for {ref_png.name} ({size}): "
            f"{r.stderr.strip()[:300]}"
        )
    return cached


def _zone_mask(w: int, h: int, zones: list[dict]) -> np.ndarray:
    """Return boolean array (h, w): True = inside at least one zone.
    Guard only checks pixels where the mask is False."""
    mask = np.zeros((h, w), dtype=bool)
    for z in zones:
        x0 = max(0, z["x"])
        y0 = max(0, z["y"])
        x1 = min(w, z["x"] + z["w"])
        y1 = min(h, z["y"] + z["h"])
        if x0 < x1 and y0 < y1:
            mask[y0:y1, x0:x1] = True
    return mask


# ---------------------------------------------------------------------------
# Per-plate check
# ---------------------------------------------------------------------------

def check_plate(plate_path: Path, cache_dir: Path) -> dict:
    """Check one plate file against its palette-snapped reference.

    Returns a dict with keys:
      plate, ok, changed_pixels, total_outside_pixels, changed_pct, zone_count
    or error (string) on a configuration problem.
    """
    stem = plate_path.stem           # e.g. "plate_R01.desktop"
    parts = stem.split(".", 1)
    if len(parts) != 2:
        return {"plate": stem, "ok": False, "error": "unexpected filename format"}

    screen_key, size = parts          # "plate_R01", "desktop"

    if size not in SIZE_PRESETS:
        return {"plate": stem, "ok": False, "error": f"unknown size '{size}'"}

    ref_stem = REF_MAP.get(screen_key)
    if ref_stem is None:
        return {"plate": stem, "ok": False, "error": f"no reference mapping for '{screen_key}'"}

    ref_png = REF_DIR / f"{ref_stem}.{size}.png"
    if not ref_png.exists():
        return {"plate": stem, "ok": False, "error": f"reference not found: {ref_png.name}"}

    zones_path = plate_path.parent / (stem + ".zones.json")
    if not zones_path.exists():
        return {"plate": stem, "ok": False, "error": f"zones JSON not found: {zones_path.name}"}

    try:
        zones = json.loads(zones_path.read_text(encoding="utf-8"))["zones"]
    except Exception as exc:
        return {"plate": stem, "ok": False, "error": f"bad zones JSON: {exc}"}

    try:
        snapped = _snap_reference(ref_png, size, cache_dir)
    except RuntimeError as exc:
        return {"plate": stem, "ok": False, "error": str(exc)}

    plate_arr = np.array(Image.open(plate_path).convert("RGB"), dtype=np.uint8)
    ref_arr   = np.array(Image.open(snapped).convert("RGB"), dtype=np.uint8)

    if plate_arr.shape != ref_arr.shape:
        return {
            "plate": stem,
            "ok": False,
            "error": f"size mismatch: plate {plate_arr.shape[:2]} vs ref {ref_arr.shape[:2]}",
        }

    h, w = plate_arr.shape[:2]
    zone_mask = _zone_mask(w, h, zones)
    outside   = ~zone_mask

    diff    = np.any(plate_arr != ref_arr, axis=2)   # (h, w) bool
    changed = diff & outside

    total_outside  = int(outside.sum())
    total_changed  = int(changed.sum())
    pct            = (total_changed / total_outside * 100) if total_outside > 0 else 0.0

    return {
        "plate":               stem,
        "ok":                  total_changed == 0,
        "changed_pixels":      total_changed,
        "total_outside_pixels": total_outside,
        "changed_pct":         round(pct, 4),
        "zone_count":          len(zones),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--plates-dir", type=Path, default=PLATES_DIR,
        help="folder containing plate_*.png files",
    )
    ap.add_argument(
        "--report", type=Path, default=None,
        help="write full JSON report to this path",
    )
    args = ap.parse_args(argv)

    plates = sorted(
        p for p in args.plates_dir.glob("plate_*.png")
        if "@3x" not in p.name
    )
    if not plates:
        print(f"error: no plate_*.png files found in {args.plates_dir}", file=sys.stderr)
        return 1

    results: list[dict] = []

    with tempfile.TemporaryDirectory() as tmp:
        cache_dir = Path(tmp)
        for plate in plates:
            r = check_plate(plate, cache_dir)
            if "error" in r:
                status = "ERROR"
                detail = r["error"]
            elif r.get("ok"):
                status = "PASS"
                detail = (
                    f"{r['changed_pixels']} changed / "
                    f"{r['total_outside_pixels']} outside-zone pixels "
                    f"({r['changed_pct']:.4f}%)"
                )
            else:
                status = "FAIL"
                detail = (
                    f"{r['changed_pixels']} changed / "
                    f"{r['total_outside_pixels']} outside-zone pixels "
                    f"({r['changed_pct']:.4f}%)"
                )
            print(f"  {status:5}  {r['plate']}: {detail}")
            results.append(r)

    passed = sum(1 for r in results if r.get("ok"))
    failed = sum(1 for r in results if not r.get("ok"))
    total  = len(results)
    print(f"\n{passed}/{total} plates passed the guard ({failed} failed)")

    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        report = {
            "passed": passed,
            "failed": failed,
            "total":  total,
            "plates": results,
        }
        args.report.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"Report → {args.report}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
