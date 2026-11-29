#!/usr/bin/env python3
"""Build R12b (Reset data confirm) from the exact R12 settings screen.
R12b must be the reachable modal state: the same settings screen, dimmed, with a
confirmation dialog on top (DESIGN.md section 11, R12). This script:
  1. dims the true-size R12 image toward the night navy and snaps it back to the master palette;
  2. takes the dialog rectangle from an earlier generated R12b (frame, plaque, warning sign,
     text, buttons), removes the character that was drawn inside it (Ali is on the settings
     screen, not in the dialog), re-centres the content and restores the left frame band;
  3. pastes the dialog onto the dimmed R12.
Every pixel stays a master palette colour. Usage:
  python scripts/assets/compose-reset-confirm.py --variant desktop|phone --dialog-source SNAPPED_R12B.png
"""
from __future__ import annotations
import argparse
import importlib.util
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "assets" / "reference"
FILL = np.array([59, 36, 22], dtype=np.uint8)  # dialog interior brown
DIM_TO = np.array([20, 24, 56], dtype=np.float32)
DIM_KEEP = 0.45


def load_snap():
    spec = importlib.util.spec_from_file_location("snap_reference", ROOT / "scripts" / "assets" / "snap-reference.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["snap_reference"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=("desktop", "phone"), required=True)
    ap.add_argument("--dialog-source", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    snap = load_snap()
    palette = snap.load_palette(ROOT / "docs" / "DESIGN.md")
    base = np.array(Image.open(REF / f"R12-settings.{args.variant}.png").convert("RGB"))
    src = np.array(Image.open(args.dialog_source).convert("RGB"))
    h, w, _ = base.shape
    ox, oy = w // 2 - 130, 100  # origin of the inspection crop used to measure the rectangles below

    # 1. dim R12 and snap to the palette
    dim = base.astype(np.float32) * DIM_KEEP + DIM_TO * (1.0 - DIM_KEEP)
    idx = snap.nearest_palette(snap.srgb_to_oklab(np.clip(dim, 0, 255).astype(np.uint8)), snap.srgb_to_oklab(palette))
    out = palette[idx].copy()

    # 2. clean dialog (crop coordinates are relative to (ox, oy))
    d = src.copy()

    def box(a, x0, y0, x1, y1):  # inclusive-exclusive crop rect -> abs slices
        return a[oy + y0 : oy + y1, ox + x0 : ox + x1]

    if args.variant == "desktop":
        dx0, dy0, dx1, dy1 = 40, 12, 229, 163
        box(d, 51, 25, 84, 40)[:] = FILL
        box(d, 51, 40, 86, 150)[:] = FILL
        # restore the left frame band from the mirrored right band (same rows)
        for x in range(dx0, 51):
            mirror = dx0 + (dx1 - 1) - x
            box(d, x, 25, x + 1, 150)[:] = box(src, mirror, 25, mirror + 1, 150)
    else:
        dx0, dy0, dx1, dy1 = 7, 7, 259, 166
        box(d, 18, 33, 77, 150)[:] = FILL
        block = box(src, 78, 70, 244, 146).copy()
        box(d, 78, 70, 244, 146)[:] = FILL
        box(d, 50, 70, 216, 146)[:] = block
        tri = box(src, 120, 36, 157, 68).copy()
        box(d, 120, 36, 157, 68)[:] = FILL
        box(d, 115, 36, 152, 68)[:] = tri

    # 3. paste the dialog rectangle
    sl = (slice(oy + dy0, oy + dy1), slice(ox + dx0, ox + dx1))
    out[sl] = d[sl]
    target = args.out or REF / f"R12b-settings-reset-confirm.{args.variant}.png"
    Image.fromarray(out).save(target)
    big = Image.fromarray(out).resize((w * 3, h * 3), Image.NEAREST)
    big.save(target.with_name(target.name.replace(".png", "@3x.png")))
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
