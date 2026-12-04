#!/usr/bin/env python3
"""OCR probe on R01 preloaders and R04b.phone."""
from __future__ import annotations
from pathlib import Path
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

REPO = Path(__file__).resolve().parents[2]
REF  = REPO / "assets" / "reference"

PROBE = [
    ("R01-preloader.desktop.png",       "R01.desktop"),
    ("R01-preloader.phone.png",         "R01.phone"),
    ("R04b-how-to-play-p2.phone.png",   "R04b.phone"),
]

ocr = RapidOCR()
for fname, label in PROBE:
    img = Image.open(REF / fname).convert("RGB")
    w1, h1 = img.size
    arr3x = np.array(img.resize((w1 * 3, h1 * 3), Image.NEAREST))
    out, _ = ocr(arr3x, return_word_box=False)
    print(f"\n=== {label} ({w1}x{h1}) ===")
    if out:
        boxes = []
        for item in out:
            box, text, conf = item[0], item[1], item[2]
            xs = [p[0] for p in box]; ys = [p[1] for p in box]
            x0 = int(min(xs))//3; y0 = int(min(ys))//3
            x1 = int(max(xs))//3; y1 = int(max(ys))//3
            boxes.append((y0, x0, x1-x0, y1-y0, text, round(float(conf), 3)))
        for y0, x0, w, h, text, conf in sorted(boxes):
            print(f"  x={x0:4d} y={y0:4d} w={w:4d} h={h:4d}  '{text}'  conf={conf}")
