#!/usr/bin/env python3
"""OCR probe round 2: probe remaining affected screens."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

REPO = Path(__file__).resolve().parents[2]
REF  = REPO / "assets" / "reference"

PROBE_SCREENS = [
    ("R02-title.desktop.png",          "R02.desktop"),
    ("R03-mode-select.phone.png",      "R03.phone"),
    ("R04-how-to-play.desktop.png",    "R04.desktop"),
    ("R04-how-to-play.phone.png",      "R04.phone"),
    ("R04b-how-to-play-p2.desktop.png","R04b.desktop"),
    ("R10-results.phone.png",          "R10.phone"),
    ("R11-high-scores.desktop.png",    "R11.desktop"),
]

ocr = RapidOCR()

for fname, label in PROBE_SCREENS:
    img_path = REF / fname
    img = Image.open(img_path).convert("RGB")
    arr = np.array(img)
    w1, h1 = img.size
    arr3x = np.array(img.resize((w1 * 3, h1 * 3), Image.NEAREST))
    out3, _ = ocr(arr3x, return_word_box=False)
    boxes = []
    if out3:
        for item in out3:
            box, text, conf = item[0], item[1], item[2]
            xs = [p[0] for p in box]; ys = [p[1] for p in box]
            x0, y0, x1, y1 = int(min(xs))//3, int(min(ys))//3, int(max(xs))//3, int(max(ys))//3
            boxes.append({"x": x0, "y": y0, "w": x1-x0, "h": y1-y0, "text": text, "conf": round(float(conf), 3)})
    print(f"\n=== {label} ({w1}x{h1}) — {len(boxes)} boxes ===")
    for b in sorted(boxes, key=lambda b: b['y']):
        print(f"  x={b['x']:4d} y={b['y']:4d} w={b['w']:4d} h={b['h']:4d}  '{b['text']}'")
