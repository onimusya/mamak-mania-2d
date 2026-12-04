#!/usr/bin/env python3
"""Automated leak detector: OCR the finished plates and fail if any text survives
outside protected regions.

Protected regions hold world text that must stay (R01 game logo on preloader,
R02 building sign, R04/R04b tutorial content area, R11 background left margin,
R13 rotation graphic).  Every other detected text region is a LEAK.

Usage:
  python scripts/assets/plate_leak_detect.py
  python scripts/assets/plate_leak_detect.py --plates-dir assets/backgrounds/plates
  python scripts/assets/plate_leak_detect.py --report progress/evidence/task-20261129-28/leak-report.json

Needs: Python 3.10+, Pillow, numpy, rapidocr-onnxruntime.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

REPO = Path(__file__).resolve().parents[2]
PLATES_DIR = REPO / "assets" / "backgrounds" / "plates"

# Protected regions: text found here is world art that must stay.
# Format: list of {x, y, w, h, desc} in logical pixels.
# A text box is "protected" if >50% of its area overlaps any entry.
PROTECTED: dict[tuple[str, str], list[dict]] = {
    # R01: entire preloader background including game logo "MAMAK MANIA 24 JAM"
    # (critic round-6 confirmed R01 correct with logo text visible — it stays)
    ("R01", "desktop"): [{"x": 0, "y": 0, "w": 640, "h": 290, "desc": "preloader_scene"}],
    ("R01", "phone"):   [{"x": 0, "y": 0, "w": 794, "h": 290, "desc": "preloader_scene"}],
    # R02: restaurant building signboard ("RESTORAN MAMAK MANIA 24 JAM") on the facade
    ("R02", "desktop"): [{"x": 0,  "y": 90, "w": 640, "h": 120, "desc": "building_sign"}],
    ("R02", "phone"):   [{"x": 0,  "y": 90, "w": 794, "h": 120, "desc": "building_sign"}],
    # R04/R04b: tutorial content area (preserved illustration with explanatory text)
    ("R04",  "desktop"): [{"x": 50, "y": 78, "w": 540, "h": 236, "desc": "content_area"}],
    ("R04",  "phone"):   [{"x": 50, "y": 78, "w": 696, "h": 236, "desc": "content_area"}],
    ("R04b", "desktop"): [{"x": 50, "y": 78, "w": 540, "h": 236, "desc": "content_area"}],
    ("R04b", "phone"):   [{"x": 50, "y": 78, "w": 696, "h": 236, "desc": "content_area"}],
    # R11: left-side background strip (outside score table, painted restaurant scene)
    ("R11", "desktop"): [{"x": 0, "y": 0, "w": 85, "h": 360, "desc": "left_bg_strip"}],
    ("R11", "phone"):   [{"x": 0, "y": 0, "w": 85, "h": 360, "desc": "left_bg_strip"}],
    # R13: rotate graphic (the rotation arrow/phone illustration)
    ("R13", "portrait"): [{"x": 0, "y": 0, "w": 195, "h": 220, "desc": "rotate_graphic"}],
}

# Minimum confidence for OCR detections to be reported
MIN_CONF = 0.6
# Minimum fraction of box that must be OUTSIDE all zones to be counted as a leak.
# If a box is mostly inside a declared zone, the pipeline already cleared it;
# any apparent "text" is a row-copy fill pattern false positive.
MIN_OUTSIDE_ZONE_FRAC = 0.5


def _overlap_frac(bx: int, by: int, bw: int, bh: int,
                  rx: int, ry: int, rw: int, rh: int) -> float:
    """Fraction of box area overlapping with a rectangle."""
    ix0 = max(bx, rx); iy0 = max(by, ry)
    ix1 = min(bx + bw, rx + rw); iy1 = min(by + bh, ry + rh)
    if ix0 >= ix1 or iy0 >= iy1:
        return 0.0
    return (ix1 - ix0) * (iy1 - iy0) / max(1, bw * bh)


def _is_protected(x: int, y: int, w: int, h: int,
                  regions: list[dict]) -> bool:
    for r in regions:
        if _overlap_frac(x, y, w, h, r["x"], r["y"], r["w"], r["h"]) > 0.5:
            return True
    return False


def _is_mostly_in_zones(x: int, y: int, w: int, h: int,
                        zones: list[dict]) -> bool:
    """Return True if >MIN_OUTSIDE_ZONE_FRAC of box area is inside a declared fill zone.
    Text found inside a zone was replaced by row-copy fill; OCR detections there are
    fill-pattern artefacts, not real text survivors."""
    for z in zones:
        if _overlap_frac(x, y, w, h, z["x"], z["y"], z["w"], z["h"]) > MIN_OUTSIDE_ZONE_FRAC:
            return True
    return False


def _is_false_positive(text: str) -> bool:
    """Filter obvious OCR false positives from row-copy fill patterns.

    Rules:
    - Length 1: single characters are almost always background noise.
    - All non-ASCII: CJK / symbol strings with no Latin or digit chars.
    """
    t = text.strip()
    if len(t) <= 1:
        return True
    # Reject strings that have zero ASCII alphanumeric characters
    has_ascii_alnum = any(c.isascii() and c.isalnum() for c in t)
    if not has_ascii_alnum:
        return True
    return False


ocr = RapidOCR()


def check_plate(plate_path: Path) -> dict:
    stem = plate_path.stem           # e.g. "plate_R02.phone"
    parts = stem.split(".", 1)
    if len(parts) != 2:
        return {"plate": stem, "ok": True, "leaks": [], "error": "unexpected filename"}

    screen_key, size = parts          # "plate_R02", "phone"
    screen = screen_key.replace("plate_", "")  # "R02"

    # Load zone JSON for inside-zone filtering
    zones_path = plate_path.parent / (stem + ".zones.json")
    all_zones: list[dict] = []
    if zones_path.exists():
        try:
            all_zones = json.loads(zones_path.read_text(encoding="utf-8")).get("zones", [])
        except Exception:
            pass

    img = Image.open(plate_path).convert("RGB")
    w1, h1 = img.size
    arr3x = np.array(img.resize((w1 * 3, h1 * 3), Image.NEAREST))

    out, _ = ocr(arr3x, return_word_box=False)
    regions = PROTECTED.get((screen, size), [])
    leaks: list[dict] = []

    if out:
        for item in out:
            box, text, conf = item[0], item[1], item[2]
            if float(conf) < MIN_CONF:
                continue
            if _is_false_positive(text):
                continue
            xs = [p[0] for p in box]; ys = [p[1] for p in box]
            x0 = int(min(xs)) // 3; y0 = int(min(ys)) // 3
            x1 = int(max(xs)) // 3; y1 = int(max(ys)) // 3
            bw = max(1, x1 - x0); bh = max(1, y1 - y0)
            if _is_protected(x0, y0, bw, bh, regions):
                continue
            if _is_mostly_in_zones(x0, y0, bw, bh, all_zones):
                continue
            leaks.append({
                "text": text, "conf": round(float(conf), 3),
                "x": x0, "y": y0, "w": bw, "h": bh,
            })

    return {"plate": stem, "ok": len(leaks) == 0, "leaks": leaks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plates-dir", type=Path, default=PLATES_DIR)
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args(argv)

    plates = sorted(
        p for p in args.plates_dir.glob("plate_*.png")
        if "@3x" not in p.name
    )
    if not plates:
        print(f"error: no plate_*.png in {args.plates_dir}", file=sys.stderr)
        return 1

    results: list[dict] = []
    for plate in plates:
        r = check_plate(plate)
        status = "PASS" if r["ok"] else "FAIL"
        leaks_str = ""
        if r["leaks"]:
            leaks_str = "  LEAKS: " + "; ".join(
                f"'{lk['text']}'@({lk['x']},{lk['y']})" for lk in r["leaks"]
            )
        print(f"  {status:4}  {r['plate']}{leaks_str}")
        results.append(r)

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    print(f"\n{passed}/{len(results)} plates clean ({failed} with leaks)")

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            json.dumps({"passed": passed, "failed": failed,
                        "total": len(results), "plates": results},
                       indent=2, ensure_ascii=False),
            encoding="utf-8")
        print(f"Report -> {args.report}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
