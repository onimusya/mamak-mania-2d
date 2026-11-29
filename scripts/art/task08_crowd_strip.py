#!/usr/bin/env python3
"""Task-20261129-08: code-drawn Pasar Malam crowd strip.
Three 128x48 tiles, bob 2@4 fps.
Crowd silhouettes: varied heights, diverse heads (tudung, cap, bare head), simple palette.
Usage: python scripts/art/task08_crowd_strip.py [--overwrite]
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "sprites" / "characters"

# Master palette colours used for crowd
NIGHT1 = (20, 26, 51, 255)      # night-1
NIGHT2 = (34, 43, 82, 255)      # night-2
NIGHT3 = (58, 63, 115, 255)     # night-3
DUSK   = (91, 74, 134, 255)     # dusk (lighter silhouettes)
INK_COOL = (28, 34, 51, 255)    # ink-cool
SKIN_D = (138, 90, 60, 255)     # skin-d (visible face edge highlight)
SKIN_C = (185, 126, 87, 255)    # skin-c

FW, FH = 128, 48


# Crowd figures: (x_centre, base_y, head_type, height, skin)
# head_types: 'bare', 'cap', 'tudung'
# Three layers (tiles 0, 1, 2) each with different density and height
LAYERS = {
    0: [  # back row - lowest, dullest
        (8,  FH, 'bare',   22, NIGHT3),
        (24, FH, 'tudung', 24, NIGHT3),
        (40, FH, 'bare',   20, NIGHT3),
        (56, FH, 'cap',    22, NIGHT3),
        (72, FH, 'bare',   21, NIGHT3),
        (88, FH, 'tudung', 23, NIGHT3),
        (104,FH, 'bare',   22, NIGHT3),
        (120,FH, 'cap',    21, NIGHT3),
    ],
    1: [  # mid row
        (4,  FH, 'tudung', 28, NIGHT2),
        (20, FH, 'bare',   30, NIGHT2),
        (34, FH, 'cap',    27, NIGHT2),
        (48, FH, 'bare',   29, NIGHT2),
        (64, FH, 'tudung', 31, NIGHT2),
        (80, FH, 'bare',   28, NIGHT2),
        (96, FH, 'cap',    30, NIGHT2),
        (112,FH, 'bare',   27, NIGHT2),
    ],
    2: [  # front row - tallest, slightly brighter, some skin visible
        (8,  FH, 'bare',   36, DUSK),
        (24, FH, 'tudung', 38, DUSK),
        (40, FH, 'cap',    34, DUSK),
        (56, FH, 'bare',   37, DUSK),
        (72, FH, 'tudung', 35, DUSK),
        (88, FH, 'bare',   38, DUSK),
        (104,FH, 'cap',    36, DUSK),
        (120,FH, 'bare',   37, DUSK),
    ],
}


def draw_figure(draw: ImageDraw.Draw, cx: int, base_y: int, head_type: str,
                height: int, body_col: tuple, dy: int = 0) -> None:
    """Draw a simple crowd silhouette."""
    head_r = max(4, height // 5)
    body_h = height - head_r * 2
    top_y = base_y - height + dy
    hx, hy = cx, top_y + head_r

    # Body (rectangle)
    bw = max(6, head_r * 2 - 2)
    draw.rectangle([cx - bw // 2, hy + head_r, cx + bw // 2, base_y + dy], fill=body_col)

    # Head (circle/oval)
    draw.ellipse([hx - head_r, hy - head_r, hx + head_r, hy + head_r], fill=body_col)

    if head_type == 'tudung':
        # Rounded cloth wrapping the head
        draw.ellipse([hx - head_r - 1, hy - head_r - 2, hx + head_r + 1, hy + head_r + 1],
                     outline=INK_COOL, width=1)
        # Slight chin extension
        draw.rectangle([hx - head_r + 1, hy, hx + head_r - 1, hy + head_r + 2], fill=body_col)

    elif head_type == 'cap':
        # Flat brim cap
        draw.rectangle([hx - head_r - 1, hy - head_r - 2, hx + head_r + 1, hy - head_r + 1],
                       fill=(min(body_col[0] + 15, 255), min(body_col[1] + 10, 255), min(body_col[2] + 20, 255), 255))

    # Thin ink outline on the top of the head
    draw.arc([hx - head_r, hy - head_r, hx + head_r, hy + head_r], 180, 0, fill=INK_COOL, width=1)


def make_tile(layer_idx: int, dy: int = 0) -> Image.Image:
    img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for cx, by, ht, h, col in LAYERS[layer_idx]:
        draw_figure(d, cx, by, ht, h, col, dy)
    return img


def make_all_frames() -> list[Image.Image]:
    """Create a 2-frame bob animation for 3 tiles = 6 total frames per row.
    Layout: tile0_f1, tile0_f2, tile1_f1, tile1_f2, tile2_f1, tile2_f2
    But the sheet format is a single animation strip of 2 frames, 128x48 each.
    Per DESIGN: "bob 2@4" - only 2 frames total (a single tile bobs up/down).
    We'll create ONE sheet per tile layer (3 sheets total).
    """
    frames = []
    for dy in [0, -1]:  # bob: at rest, 1px up
        img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Composite all 3 layers into one tile for the full crowd strip
        for layer_idx in range(3):
            for cx, by, ht, h, col in LAYERS[layer_idx]:
                draw_figure(d, cx, by, ht, h, col, dy)
        frames.append(img)
    return frames


def save_sheet_png(frames: list[Image.Image], name: str, fps: int, loop: bool, overwrite: bool) -> None:
    out_png = OUT_DIR / f"{name}.png"
    out_json = OUT_DIR / f"{name}.json"
    if out_png.exists() and not overwrite:
        print(f"  SKIP {name}")
        return
    n = len(frames)
    strip = Image.new("RGBA", (FW * n, FH), (255, 0, 255, 255))
    for i, f in enumerate(frames):
        # Composite frame onto magenta background
        bg = Image.new("RGBA", (FW, FH), (255, 0, 255, 255))
        bg.paste(f, (0, 0), f)
        strip.paste(bg, (i * FW, 0))
    strip.save(out_png)
    meta = {
        "frameWidth": FW, "frameHeight": FH, "frames": n,
        "fps": fps, "loop": loop,
        "anchor": {"x": FW // 2, "y": FH},
        "squashFrames": [], "ground": False, "tile": True,
    }
    out_json.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"  {name}: {n} frames @ {fps}fps")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args(argv)

    # Composite crowd: all layers, 2-frame bob
    frames = make_all_frames()
    save_sheet_png(frames, "crowd_bob", 4, True, a.overwrite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
