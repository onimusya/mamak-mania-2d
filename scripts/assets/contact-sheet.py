#!/usr/bin/env python3
"""Build assets/reference/_contact-sheet.png from the true-size reference screens.

Four columns, one cell per image in file-name order (R01 desktop, R01 phone, R02 desktop, ...),
each scaled to fit a 472x266 cell with a label underneath. For the user's style checkpoint.

Usage: python scripts/assets/contact-sheet.py [--dir assets/reference] [--out assets/reference/_contact-sheet.png]
Needs Python 3.10+ and Pillow.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
COLS, CELL_W, CELL_H, LABEL_H, GAP = 4, 472, 266, 18, 8
BG = (20, 26, 51)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=ROOT / "assets" / "reference")
    ap.add_argument("--out", type=Path, default=ROOT / "assets" / "reference" / "_contact-sheet.png")
    args = ap.parse_args()
    files = sorted(p for p in args.dir.glob("R*.png") if "@" not in p.name)
    rows = (len(files) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * (CELL_W + GAP) + GAP, rows * (CELL_H + LABEL_H + GAP) + GAP), BG)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for i, path in enumerate(files):
        col, row = i % COLS, i // COLS
        x0 = GAP + col * (CELL_W + GAP)
        y0 = GAP + row * (CELL_H + LABEL_H + GAP)
        with Image.open(path) as im:
            im = im.convert("RGB")
            scale = min(CELL_W / im.width, CELL_H / im.height)
            size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
            thumb = im.resize(size, Image.Resampling.LANCZOS)
            w, h = im.size
        sheet.paste(thumb, (x0 + (CELL_W - size[0]) // 2, y0))
        draw.text((x0, y0 + CELL_H + 3), f"{path.stem}  {w}x{h}", fill=(255, 246, 224), font=font)
    sheet.save(args.out, optimize=True)
    print(f"{args.out} {sheet.width}x{sheet.height} {len(files)} images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
