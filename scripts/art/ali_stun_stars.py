#!/usr/bin/env python3
"""Redraw the three circling gold stars of ali_stun in code (palette-indexed).
The generated stun frames (stun.take2) have the durian on Ali's head but the model drew the stars as 6-12 px specks
that the palette lock turned dark. This removes those specks and draws three 7x7 gold sparkles on an ellipse around
the durian. Each frame advances the orbit by 30 degrees, so four frames are one third of a turn and the loop is
seamless (the three stars are 120 degrees apart). Stars on the far side go behind the head, near ones in front.
Usage: python scripts/art/ali_stun_stars.py [sheet.png]   (edits the sheet in place; run after process.py)
"""
from __future__ import annotations
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

FW, FH = 48, 64
OUTLINE, GOLD_2, SHINE = (0x2B, 0x1B, 0x17), (0xFF, 0xD4, 0x47), (0xFF, 0xF1, 0xD6)  # outline ink and gold-2 from DESIGN 4; SHINE is the shirt highlight (keeps the frame at 24 colours)
STAR = ["...O...",
        "...O...",
        "..OYO..",
        "OOYWYOO",
        "..OYO..",
        "...O...",
        "...O..."]
COLOURS = {"O": OUTLINE, "Y": GOLD_2, "W": SHINE}
CX, CY, RX, RY = 24, 10, 20, 6
START_DEG, STEP_DEG = 200.0, 30.0


def draw_star(img: np.ndarray, cx: int, cy: int, front: bool) -> None:
    for r, row in enumerate(STAR):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = cx - 3 + c, cy - 3 + r
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0] and (front or img[y, x, 3] == 0):
                img[y, x] = (*COLOURS[ch], 255)


def reduce_colours(fr: np.ndarray, limit: int = 24) -> None:
    """Character frames may use 24 colours. Merge the rarest non-star colour into its nearest other colour until it fits."""
    protected = set(COLOURS.values())
    while True:
        op = fr[..., 3] > 0
        cols, counts = np.unique(fr[op][:, :3], axis=0, return_counts=True)
        if len(cols) <= limit:
            return
        order = [i for i in np.argsort(counts) if tuple(int(v) for v in cols[i]) not in protected]
        src = cols[order[0]]
        others = np.array([c for i, c in enumerate(cols) if i != order[0]]).astype(int)
        dst = others[np.argmin(((others - src.astype(int)) ** 2).sum(axis=1))]
        fr[op & np.all(fr[..., :3] == src, axis=-1), :3] = dst.astype(np.uint8)

def main(argv: list[str]) -> int:
    path = Path(argv[0] if argv else "assets/sprites/characters/ali_stun.png")
    sheet = np.array(Image.open(path).convert("RGBA"))
    for f in range(sheet.shape[1] // FW):
        fr = sheet[:, f * FW:(f + 1) * FW]
        lab, n = ndimage.label(fr[..., 3] > 0, structure=np.ones((3, 3)))
        if n > 1:  # keep only Ali, drop the generated star specks
            sizes = ndimage.sum(fr[..., 3] > 0, lab, range(1, n + 1))
            fr[~(lab == 1 + int(np.argmax(sizes)))] = 0
        stars = []
        for k in range(3):
            a = math.radians(START_DEG + STEP_DEG * f + 120 * k)
            stars.append((math.sin(a), round(CX + RX * math.cos(a)), round(CY + RY * math.sin(a))))
        for s, x, y in sorted(stars):  # far stars first
            draw_star(fr, x, y, front=s > 0)
        reduce_colours(fr)
        sheet[:, f * FW:(f + 1) * FW] = fr
    Image.fromarray(sheet, "RGBA").save(path)
    print(f"stars redrawn in {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))