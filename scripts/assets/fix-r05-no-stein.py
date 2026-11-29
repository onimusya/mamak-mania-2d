#!/usr/bin/env python3
"""Review round 3: R05 desktop had a handled glass of amber drink with a thick foam head on the right drinks shelf,
which reads as a beer stein (DESIGN.md section 5, no alcohol). This paints the stein out with the wall pixels
beside it and puts two of the shelf's own handleless steel tumblers in its place (palette stays exact, no scaling,
so the pixel grid is untouched). Then rewrites the @3x preview. Deterministic (fixed seed). Cost $0.
Run once on the unpatched file. Usage: python scripts/assets/fix-r05-no-stein.py [--out-dir DIR]  (dry run to DIR)
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "assets" / "reference"
NAME = "R05-gameplay-early.desktop"

# inclusive logical box that holds the stein, its handle and its foam
X0, X1, Y0, Y1 = 527, 557, 160, 193
# handleless steel tumbler on the lower shelf (third from the left), copied as is
SRC_X0, SRC_X1, SRC_Y0, SRC_Y1 = 499, 510, 159, 174
PANEL_Y0 = 150   # first row of the plain back panel above the stein (rows to 149 hold the upper shelf board edge)
BOARD_Y0 = 173   # first row of the lower shelf board


def top2(pool):
    cols, cnt = np.unique(pool.reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort(-cnt)
    c = [cols[i] for i in order[:2]]
    return c if len(c) == 2 else c * 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None, help="write here instead of assets/reference")
    out_dir = ap.parse_args().out_dir or REF
    im = np.array(Image.open(REF / f"{NAME}.png").convert("RGB"))
    rng = np.random.default_rng(20261129)
    tumbler = im[SRC_Y0:SRC_Y1 + 1, SRC_X0:SRC_X1 + 1].copy()
    # rows above the lower shelf board: continue the shelf's back panel and posts straight down from the rows above
    for y in range(Y0, BOARD_Y0):
        for x in range(X0, X1 + 1):
            im[y, x] = im[PANEL_Y0 + (y - Y0) % (Y0 - PANEL_Y0), x]
    # board and the dark area under it: extend the pixels just left of the box, picked at random from 6 columns
    for y in range(BOARD_Y0, Y1 + 1):
        pool = im[y, X0 - 7:X0 - 1].copy()
        for x in range(X0, X1 + 1):
            im[y, x] = pool[rng.integers(len(pool))]
    th, tw = tumbler.shape[:2]
    base = Y1 - 1  # bottom row of the tumblers, standing on the shelf tray
    for k, x in enumerate((530, 530 + tw)):
        im[base - th + 1:base + 1, x:x + tw] = tumbler
    Image.fromarray(im).save(out_dir / f"{NAME}.png")
    Image.fromarray(im).resize((im.shape[1] * 3, im.shape[0] * 3), Image.NEAREST).save(out_dir / f"{NAME}@3x.png")
    print("patched", NAME, "->", out_dir)


main()
