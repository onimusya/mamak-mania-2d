#!/usr/bin/env python3
"""Create an RGBA mask image for the gpt-image-2 edit endpoint (task-20261129-28).

Transparent regions (alpha=0) indicate where the model should inpaint / edit.
Opaque regions (alpha=255) are preserved exactly.

Usage:
  python scripts/assets/task28_make_mask.py <screen_id> <size> <output.png>
  # size: desktop | phone | portrait

The screen-id is the reference screen identifier (R01, R02, R03, R04, R04b,
R09, R10, R11, R12, R13).

The mask regions are approximate rectangles derived from the screen specs in
docs/DESIGN.md sections 10 and 11. They cover only baked-in UI text that must
be removed: button captions, score numbers, HUD chips, panel titles, callouts.
The painted scene, characters, decorations and signboards are NOT masked.

Needs Python 3.10+, Pillow.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

SIZES = {
    "desktop": (640, 360),
    "phone": (794, 360),
    "portrait": (195, 332),
}

# Approximate text/UI regions to erase, as fractions of (width, height).
# (x_frac, y_frac, w_frac, h_frac) all 0-1.
# Conservative: only cover clear text labels / button faces / HUD chips.
# The painted restaurant scene, characters and signboard are NOT masked.
MASK_REGIONS: dict[str, dict[str, list[tuple[float, float, float, float]]]] = {
    "R01": {  # Preloader: flipping roti animation in the center; progress bar + "Tap to start"
        "desktop": [
            (0.10, 0.75, 0.80, 0.08),   # progress bar fill + label area
            (0.22, 0.86, 0.56, 0.09),   # "Tap to start" / "Click to start"
        ],
        "phone": [
            (0.10, 0.75, 0.80, 0.08),
            (0.22, 0.86, 0.56, 0.09),
        ],
    },
    "R02": {  # Title: logo, 4 buttons, best-score chip
        "desktop": [
            (0.09, 0.03, 0.82, 0.24),   # "MAMAK MANIA" logo text area
            (0.27, 0.42, 0.46, 0.11),   # Play button face
            (0.27, 0.54, 0.46, 0.11),   # How to play button face
            (0.27, 0.66, 0.46, 0.11),   # High scores button face
            (0.27, 0.78, 0.46, 0.11),   # Settings button face
            (0.02, 0.03, 0.22, 0.09),   # Best score chip
        ],
        "phone": [
            (0.09, 0.03, 0.82, 0.24),
            (0.29, 0.42, 0.42, 0.11),
            (0.29, 0.54, 0.42, 0.11),
            (0.29, 0.66, 0.42, 0.11),
            (0.29, 0.78, 0.42, 0.11),
            (0.02, 0.03, 0.22, 0.09),
        ],
    },
    "R03": {  # Mode select: two mode cards with text, best-score, back button
        "desktop": [
            (0.08, 0.06, 0.40, 0.12),   # "Restoran Mamak" card title + best score
            (0.52, 0.06, 0.40, 0.12),   # "Pasar Malam" card title
            (0.08, 0.72, 0.40, 0.12),   # bottom labels / score on first card
            (0.52, 0.72, 0.40, 0.12),   # lock description text
            (0.02, 0.84, 0.18, 0.12),   # Back button face
        ],
        "phone": [
            (0.08, 0.06, 0.40, 0.12),
            (0.52, 0.06, 0.40, 0.12),
            (0.08, 0.72, 0.40, 0.12),
            (0.52, 0.72, 0.40, 0.12),
            (0.02, 0.84, 0.18, 0.12),
        ],
    },
    "R04": {  # How to play page 1: controls, food table, back/next
        "desktop": [
            (0.08, 0.04, 0.84, 0.12),   # page title
            (0.08, 0.14, 0.84, 0.60),   # table content (labels, numbers)
            (0.02, 0.84, 0.18, 0.12),   # Back button
            (0.80, 0.84, 0.18, 0.12),   # Next button
            (0.42, 0.90, 0.16, 0.08),   # page dots "1/2"
        ],
        "phone": [
            (0.08, 0.04, 0.84, 0.12),
            (0.08, 0.14, 0.84, 0.60),
            (0.02, 0.84, 0.18, 0.12),
            (0.80, 0.84, 0.18, 0.12),
            (0.42, 0.90, 0.16, 0.08),
        ],
    },
    "R04b": {  # How to play page 2: combo, meter, lives rules
        "desktop": [
            (0.08, 0.04, 0.84, 0.12),   # page title
            (0.08, 0.14, 0.84, 0.60),   # table content
            (0.02, 0.84, 0.18, 0.12),   # Prev button
            (0.80, 0.84, 0.18, 0.12),   # Back button
            (0.42, 0.90, 0.16, 0.08),   # page dots "2/2"
        ],
        "phone": [
            (0.08, 0.04, 0.84, 0.12),
            (0.08, 0.14, 0.84, 0.60),
            (0.02, 0.84, 0.18, 0.12),
            (0.80, 0.84, 0.18, 0.12),
            (0.42, 0.90, 0.16, 0.08),
        ],
    },
    "R09": {  # Pause: dimmed scene + songket panel with 4 options
        "desktop": [
            (0.28, 0.14, 0.44, 0.10),   # panel title "PAUSED" / "JEDA"
            (0.28, 0.28, 0.44, 0.10),   # Resume button
            (0.28, 0.42, 0.44, 0.10),   # Restart button
            (0.28, 0.56, 0.44, 0.10),   # Settings button
            (0.28, 0.70, 0.44, 0.10),   # Quit to title button
        ],
        "phone": [
            (0.30, 0.14, 0.40, 0.10),
            (0.30, 0.28, 0.40, 0.10),
            (0.30, 0.42, 0.40, 0.10),
            (0.30, 0.56, 0.40, 0.10),
            (0.30, 0.70, 0.40, 0.10),
        ],
    },
    "R10": {  # Results: receipt panel with text, NEW BEST, Retry/Menu buttons
        "desktop": [
            (0.26, 0.04, 0.48, 0.08),   # "RESTORAN MAMAK MANIA 24 JAM / RESIT" header
            (0.26, 0.12, 0.48, 0.60),   # receipt line items + JUMLAH score
            (0.60, 0.42, 0.34, 0.14),   # NEW BEST stamp / Ali celebrating
            (0.26, 0.76, 0.22, 0.12),   # Retry button face
            (0.52, 0.76, 0.22, 0.12),   # Menu button face
        ],
        "phone": [
            (0.28, 0.04, 0.44, 0.08),
            (0.28, 0.12, 0.44, 0.60),
            (0.60, 0.42, 0.32, 0.14),
            (0.28, 0.76, 0.20, 0.12),
            (0.52, 0.76, 0.20, 0.12),
        ],
    },
    "R11": {  # High scores: tabs, score table, initials entry
        "desktop": [
            (0.08, 0.04, 0.84, 0.10),   # title + tabs
            (0.08, 0.14, 0.84, 0.70),   # score rows + initials slots
            (0.02, 0.84, 0.18, 0.12),   # Back button
        ],
        "phone": [
            (0.08, 0.04, 0.84, 0.10),
            (0.08, 0.14, 0.84, 0.70),
            (0.02, 0.84, 0.18, 0.12),
        ],
    },
    "R12": {  # Settings: sliders, toggles, Reset, back
        "desktop": [
            (0.08, 0.04, 0.84, 0.10),   # title
            (0.08, 0.14, 0.84, 0.66),   # all setting rows (labels + control faces)
            (0.28, 0.82, 0.44, 0.12),   # Reset data button
            (0.02, 0.84, 0.18, 0.12),   # Back button
        ],
        "phone": [
            (0.08, 0.04, 0.84, 0.10),
            (0.08, 0.14, 0.84, 0.66),
            (0.28, 0.82, 0.44, 0.12),
            (0.02, 0.84, 0.18, 0.12),
        ],
    },
    "R13": {  # Rotate prompt: single portrait plate
        "portrait": [
            (0.08, 0.30, 0.84, 0.14),   # "Rotate your phone to play"
            (0.08, 0.46, 0.84, 0.10),   # "Pusing sikit!"
        ],
    },
}


def make_mask(screen_id: str, size_name: str, output: Path) -> None:
    w, h = SIZES[size_name]
    # Start fully opaque (preserve everything)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    pix = img.load()

    regions = MASK_REGIONS.get(screen_id, {}).get(size_name, [])
    for xf, yf, wf, hf in regions:
        x0 = int(xf * w)
        y0 = int(yf * h)
        x1 = min(w, x0 + int(wf * w))
        y1 = min(h, y0 + int(hf * h))
        for y in range(y0, y1):
            for x in range(x0, x1):
                pix[x, y] = (0, 0, 0, 0)  # transparent = "edit here"

    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output)
    total_px = w * h
    transparent_px = sum(1 for x in range(w) for y in range(h) if pix[x, y][3] == 0)
    print(f"mask {output.name}: {transparent_px}/{total_px} px transparent ({100*transparent_px/total_px:.1f}%) over {len(regions)} regions")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("screen_id", help="Screen ID: R01, R02, R03, R04, R04b, R09, R10, R11, R12, R13")
    ap.add_argument("size", choices=list(SIZES), help="desktop | phone | portrait")
    ap.add_argument("output", type=Path, help="Output mask PNG path")
    args = ap.parse_args()

    if args.screen_id not in MASK_REGIONS:
        ap.error(f"Unknown screen_id '{args.screen_id}'. Known: {', '.join(MASK_REGIONS)}")
    if args.size not in MASK_REGIONS.get(args.screen_id, {}):
        ap.error(f"No mask defined for {args.screen_id} {args.size}. Available: {list(MASK_REGIONS.get(args.screen_id, {}))}")

    make_mask(args.screen_id, args.size, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
