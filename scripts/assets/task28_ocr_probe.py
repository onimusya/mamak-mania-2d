#!/usr/bin/env python3
"""Quick OCR probe: run rapidocr at 1x and 3x on 3 reference images.

Outputs a JSON with detected boxes and text strings, used to decide
protected regions and compare recall between 1x vs 3x approaches.

Usage:
  python scripts/assets/task28_ocr_probe.py
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

REPO = Path(__file__).resolve().parents[2]
REF  = REPO / "assets" / "reference"

PROBE_SCREENS = [
    ("R02-title.phone.png",       "R02.phone"),
    ("R10-results.desktop.png",   "R10.desktop"),
    ("R11-high-scores.phone.png", "R11.phone"),
]

ocr = RapidOCR()

results = {}
for fname, label in PROBE_SCREENS:
    img_path = REF / fname
    img = Image.open(img_path).convert("RGB")
    arr1x = np.array(img)
    w1, h1 = img.size

    # 3x NN upscale
    arr3x = np.array(img.resize((w1 * 3, h1 * 3), Image.NEAREST))

    boxes_1x = []
    boxes_3x = []

    # --- 1x ---
    out1, _ = ocr(arr1x, return_word_box=False)
    if out1:
        for item in out1:
            box, text, conf = item[0], item[1], item[2]
            # box is [[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
            xs = [p[0] for p in box]; ys = [p[1] for p in box]
            x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
            boxes_1x.append({"x": x0, "y": y0, "w": x1-x0, "h": y1-y0,
                              "text": text, "conf": round(float(conf), 3)})

    # --- 3x ---
    out3, _ = ocr(arr3x, return_word_box=False)
    if out3:
        for item in out3:
            box, text, conf = item[0], item[1], item[2]
            xs = [p[0] for p in box]; ys = [p[1] for p in box]
            x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
            # scale back to 1x
            x0, y0, x1, y1 = x0//3, y0//3, x1//3, y1//3
            boxes_3x.append({"x": x0, "y": y0, "w": x1-x0, "h": y1-y0,
                              "text": text, "conf": round(float(conf), 3)})

    results[label] = {"size": [w1, h1], "ocr_1x": boxes_1x, "ocr_3x": boxes_3x}
    print(f"{label}: 1x found {len(boxes_1x)} boxes, 3x found {len(boxes_3x)} boxes")
    for b in boxes_3x:
        print(f"  3x  x={b['x']:4d} y={b['y']:4d} w={b['w']:4d} h={b['h']:4d}  '{b['text']}'  conf={b['conf']}")

out_path = REPO / "assets" / "_raw" / "task-20261129-28" / "ocr_probe.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nFull results → {out_path}")
