#!/usr/bin/env python3
"""Check reference screens against DESIGN.md section 15.3 check 9 (and the palette check 2).

For every `assets/reference/R*.png` (not the @3x previews) this checks:
  1. size equals the logical size for its variant (desktop 640x360, phone 794x360, portrait 195x332);
  2. every pixel is one of the master palette colours (DESIGN.md section 4);
  3. the @3x preview exists, is exactly 3x the size and is a pure nearest-neighbour enlargement
     (every 3x3 block is one colour), so the grid check passes at scale 1;
  4. the share of isolated single pixels (no 4-neighbour of the same colour) is reported, so speckle can be compared.

Usage: python scripts/assets/verify-reference.py [--dir assets/reference] [--json out.json]
Exit code 1 if any image fails checks 1-3. Needs Python 3.10+, Pillow and numpy.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SIZES = {"desktop": (640, 360), "phone": (794, 360), "portrait": (195, 332)}


def load_palette() -> set[tuple[int, int, int]]:
    spec = importlib.util.spec_from_file_location("snap_reference", ROOT / "scripts" / "assets" / "snap-reference.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["snap_reference"] = mod
    spec.loader.exec_module(mod)
    return {tuple(int(v) for v in c) for c in mod.load_palette(ROOT / "docs" / "DESIGN.md")}


def check(path: Path, palette: set[tuple[int, int, int]]) -> dict:
    m = re.search(r"\.(desktop|phone|portrait)\.png$", path.name)
    result: dict = {"file": path.name, "ok": True, "problems": []}
    if m is None:
        result["ok"] = False
        result["problems"].append("name has no .desktop/.phone/.portrait suffix")
        return result
    expected = SIZES[m.group(1)]
    arr = np.asarray(Image.open(path).convert("RGB"))
    h, w = arr.shape[:2]
    result["size"] = [w, h]
    if (w, h) != expected:
        result["problems"].append(f"size {w}x{h}, expected {expected[0]}x{expected[1]}")
    packed = (arr[..., 0].astype(np.uint32) << 16) | (arr[..., 1].astype(np.uint32) << 8) | arr[..., 2]
    colours = np.unique(packed)
    pal_packed = {(r << 16) | (g << 8) | b for r, g, b in palette}
    outside = [int(c) for c in colours if int(c) not in pal_packed]
    result["coloursUsed"] = int(len(colours))
    if outside:
        result["problems"].append(f"{len(outside)} colours outside the master palette")
    # isolated pixels
    same = np.zeros((h, w), dtype=bool)
    same[1:, :] |= packed[1:, :] == packed[:-1, :]
    same[:-1, :] |= packed[:-1, :] == packed[1:, :]
    same[:, 1:] |= packed[:, 1:] == packed[:, :-1]
    same[:, :-1] |= packed[:, :-1] == packed[:, 1:]
    result["isolatedPixelPct"] = round(float((~same).mean() * 100), 3)
    preview = path.with_name(path.stem + "@3x.png")
    if not preview.exists():
        result["problems"].append("missing @3x preview")
    else:
        big = np.asarray(Image.open(preview).convert("RGB"))
        if big.shape[:2] != (h * 3, w * 3):
            result["problems"].append(f"@3x preview is {big.shape[1]}x{big.shape[0]}, expected {w * 3}x{h * 3}")
        elif not np.array_equal(big, np.repeat(np.repeat(arr, 3, axis=0), 3, axis=1)):
            result["problems"].append("@3x preview is not a nearest-neighbour enlargement")
    result["ok"] = not result["problems"]
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=ROOT / "assets" / "reference")
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    palette = load_palette()
    files = sorted(p for p in args.dir.glob("R*.png") if "@" not in p.name)
    results = [check(p, palette) for p in files]
    for r in results:
        print(("PASS " if r["ok"] else "FAIL ") + r["file"], r.get("size"), "colours", r.get("coloursUsed"),
              "isolated%", r.get("isolatedPixelPct"), "; ".join(r["problems"]))
    summary = {"images": len(results), "passed": sum(r["ok"] for r in results), "palette": len(palette), "results": results}
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
