#!/usr/bin/env python3
"""Targeted row-by-row dump of cheer frames to find raised arm positions."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"
ARM_SKIN = {(217,145,74),(201,129,58),(201,119,58),(169,98,47),(143,74,37)}
INK = {(43,27,23),(28,34,51)}
CREAM_2 = (242,217,174)
CREAM_3 = (217,180,127)
CREAMS = {CREAM_2, CREAM_3}

def dump(stem, frames):
    png = CHARS_DIR / f"{stem}.png"
    meta = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    for fi in frames:
        x0 = fi * fw
        frame = arr[:fh, x0:x0 + fw]
        opaque_rows = np.where((frame[:,:,3]>0).any(axis=1))[0]
        char_top = int(opaque_rows[0]) if len(opaque_rows) > 0 else 0
        char_bot = int(opaque_rows[-1]) if len(opaque_rows) > 0 else fh-1

        print(f"\n=== {stem} F{fi} (char_top={char_top}, char_bot={char_bot}) ===")
        print(f"{'Row':>4} | {'#op':>3} | {'ARM cols':30} | {'CREAM cols':30}")
        print("-" * 75)
        for row in range(char_top, min(char_bot+1, fh)):
            arm_cols = []
            cream_cols = []
            for col in range(fw):
                px = frame[row, col]
                if px[3] == 0: continue
                rgb = (int(px[0]),int(px[1]),int(px[2]))
                if rgb in ARM_SKIN: arm_cols.append(str(col))
                elif rgb in CREAMS: cream_cols.append(str(col))
            if arm_cols or cream_cols:
                n_op = int((frame[row,:,3]>0).sum())
                arm_str = ",".join(arm_cols)[:30]
                cream_str = ",".join(cream_cols)[:30]
                print(f"{row:>4} | {n_op:>3} | {arm_str:30} | {cream_str:30}")

dump("ateh_cheer", [0, 1, 2, 3])
