"""Draw pixel steam curls onto the finished logo sheets (task 11, DESIGN section 9.5 asks for them).

The generated art has no usable steam: curls sit on the key colour and break up when keyed. So they are
code-drawn here, palette-locked (cream-1 body, dough-3 edge; both already in the logo art, which sits at the 32-colour limit) and binary alpha. Steam only lands on
fully transparent pixels, so the logo art is never overpainted and running this twice changes nothing.

Usage: python scripts/assets/uikit/logo_steam.py [--dir assets/ui]
"""
from __future__ import annotations
import argparse
import math
from pathlib import Path
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, C  # noqa: E402

BODY = C("cream-1")
EDGE = C("dough-3")

# (x of the curl's centre line, y of its base, height, sideways swing, phase in turns, width)
CURLS: dict[str, list[tuple[int, int, int, float, float, int]]] = {
    "logo_large": [
        (13, 70, 34, 5.0, 0.00, 3), (27, 56, 40, 5.0, 0.35, 3), (45, 22, 20, 3.5, 0.10, 3),
        (307, 68, 34, 5.0, 0.50, 3), (293, 54, 40, 5.0, 0.85, 3), (275, 20, 20, 3.5, 0.60, 3),
    ],
    "logo_small": [
        (5, 38, 22, 3.0, 0.00, 2), (14, 18, 14, 2.5, 0.30, 2),
        (112, 36, 22, 3.0, 0.50, 2), (105, 16, 14, 2.5, 0.80, 2),
    ],
}


def curl_pixels(x0: int, base: int, height: int, swing: float, phase: float, width: int) -> set[tuple[int, int]]:
    """Cells of one S-shaped curl rising from `base`; the swing fades out toward the tip."""
    pts: list[tuple[int, int]] = []
    for i in range(height):
        t = i / max(1, height - 1)
        x = x0 + swing * math.sin(2 * math.pi * (phase + 1.15 * t)) * (1.0 - 0.45 * t)
        pts.append((round(x), base - i))
    cells: set[tuple[int, int]] = set()
    for i, (x, y) in enumerate(pts):
        w = width if i < height * 0.8 else 1
        px = x
        # fill the gap to the previous row so the stroke stays 4-connected
        prev = pts[i - 1][0] if i else x
        lo, hi = min(prev, px), max(prev, px)
        for xx in range(lo, hi + w):
            cells.add((xx, y))
    return cells


def draw(png: Path, curls: list[tuple[int, int, int, float, float, int]]) -> int:
    img = Image.open(png).convert("RGBA")
    px = img.load()
    w, h = img.size
    body: set[tuple[int, int]] = set()
    for c in curls:
        body |= curl_pixels(*c)
    body = {(x, y) for x, y in body if 0 <= x < w and 0 <= y < h and px[x, y][3] == 0}
    edge: set[tuple[int, int]] = set()
    for x, y in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in body and 0 <= n[0] < w and 0 <= n[1] < h and px[n][3] == 0:
                edge.add(n)
    for x, y in edge:
        px[x, y] = EDGE
    for x, y in body:
        px[x, y] = BODY
    img.save(png, optimize=True)
    return len(body) + len(edge)


def add_steam(out_dir: Path) -> None:
    for name, curls in CURLS.items():
        n = draw(out_dir / f"{name}.png", curls)
        print(f"{name}: steam {n} px")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=REPO / "assets" / "ui")
    add_steam(ap.parse_args().dir)
