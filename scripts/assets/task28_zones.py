#!/usr/bin/env python3
"""Generate zone JSON files for clean plates (task-20261129-28).

For each plate, produces a <plate>.zones.json next to it listing the UI zones
(id, x, y, w, h, kind) where live elements should go.

Two sources:
  1. DESIGN.md-based: canonical positions from the screen spec (section 11)
     and HUD layout (section 10), which are MEASURED in logical pixels.
  2. Diff-based: pixels that differ between the original reference and the
     plate identify where UI was actually removed. This is used to verify and
     refine the canonical positions.

The diff approach computes: load ref + plate (both 640x360 or 794x360), find
pixel differences, label connected components, filter small noise (<0.5% of
image area), output bounding boxes.

Usage:
  python scripts/assets/task28_zones.py          # all plates
  python scripts/assets/task28_zones.py --only R02,R10

Output: assets/backgrounds/plates/plate_<id>.<size>.zones.json
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

REPO   = Path(__file__).resolve().parents[2]
PLATES = REPO / "assets" / "backgrounds" / "plates"
REF    = REPO / "assets" / "reference"

SIZES = {
    "desktop":  (640, 360),
    "phone":    (794, 360),
    "portrait": (195, 332),
}

REF_NAMES = {
    "R01": {"desktop": "R01-preloader.desktop.png",   "phone": "R01-preloader.phone.png"},
    "R02": {"desktop": "R02-title.desktop.png",         "phone": "R02-title.phone.png"},
    "R03": {"desktop": "R03-mode-select.desktop.png",   "phone": "R03-mode-select.phone.png"},
    "R04": {"desktop": "R04-how-to-play.desktop.png",   "phone": "R04-how-to-play.phone.png"},
    "R04b":{"desktop": "R04b-how-to-play-p2.desktop.png","phone":"R04b-how-to-play-p2.phone.png"},
    "R09": {"desktop": "R09-pause.desktop.png",          "phone": "R09-pause.phone.png"},
    "R10": {"desktop": "R10-results.desktop.png",        "phone": "R10-results.phone.png"},
    "R11": {"desktop": "R11-high-scores.desktop.png",    "phone": "R11-high-scores.phone.png"},
    "R12": {"desktop": "R12-settings.desktop.png",       "phone": "R12-settings.phone.png"},
    "R13": {"portrait":"R13-rotate-prompt.portrait.png"},
}

class Zone(NamedTuple):
    id: str
    x: int
    y: int
    w: int
    h: int
    kind: str  # button | label | number | panel | icon-slot | logo


# DESIGN.md-based canonical zones in logical px.
# Coordinates are for the DESKTOP size (640x360) unless otherwise noted.
# Phone zones are scaled proportionally where layout stretches horizontally.
# Format: (id, x, y, w, h, kind)
CANONICAL: dict[str, dict[str, list[Zone]]] = {
    "R01": {
        "desktop": [
            Zone("progress_bar",   100, 295,  440,  24, "panel"),
            Zone("tap_to_start",   180, 326,  280,  20, "label"),
        ],
        "phone": [
            Zone("progress_bar",   120, 295,  554,  24, "panel"),
            Zone("tap_to_start",   220, 326,  354,  20, "label"),
        ],
    },
    "R02": {
        "desktop": [
            Zone("logo",           100,  10,  440,  90, "logo"),
            Zone("btn_play",       220, 155,  200,  36, "button"),
            Zone("btn_how_to_play",220, 200,  200,  36, "button"),
            Zone("btn_high_scores",220, 245,  200,  36, "button"),
            Zone("btn_settings",   220, 290,  200,  36, "button"),
            Zone("best_score_chip",  8,   8,  180,  28, "number"),
        ],
        "phone": [
            Zone("logo",           120,  10,  554,  90, "logo"),
            Zone("btn_play",       297, 155,  200,  36, "button"),
            Zone("btn_how_to_play",297, 200,  200,  36, "button"),
            Zone("btn_high_scores",297, 245,  200,  36, "button"),
            Zone("btn_settings",   297, 290,  200,  36, "button"),
            Zone("best_score_chip",  8,   8,  180,  28, "number"),
        ],
    },
    "R03": {
        "desktop": [
            Zone("card_mamak",      30,  20,  272, 290, "panel"),
            Zone("card_pasar",     338,  20,  272, 290, "panel"),
            Zone("btn_back",         8, 305,   80,  40, "button"),
        ],
        "phone": [
            Zone("card_mamak",      40,  20,  337, 290, "panel"),
            Zone("card_pasar",     417,  20,  337, 290, "panel"),
            Zone("btn_back",         8, 305,   80,  40, "button"),
        ],
    },
    "R04": {
        "desktop": [
            Zone("page_title",      40,   8,  560,  28, "label"),
            Zone("content_area",    30,  40,  580, 240, "panel"),
            Zone("btn_back",         8, 302,   80,  40, "button"),
            Zone("btn_next",       552, 302,   80,  40, "button"),
            Zone("page_dots",      280, 338,   80,  16, "label"),
        ],
        "phone": [
            Zone("page_title",      40,   8,  714,  28, "label"),
            Zone("content_area",    30,  40,  734, 240, "panel"),
            Zone("btn_back",         8, 302,   80,  40, "button"),
            Zone("btn_next",       706, 302,   80,  40, "button"),
            Zone("page_dots",      357, 338,   80,  16, "label"),
        ],
    },
    "R04b": {
        "desktop": [
            Zone("page_title",      40,   8,  560,  28, "label"),
            Zone("content_area",    30,  40,  580, 240, "panel"),
            Zone("btn_prev",         8, 302,   80,  40, "button"),
            Zone("btn_back",       552, 302,   80,  40, "button"),
            Zone("page_dots",      280, 338,   80,  16, "label"),
        ],
        "phone": [
            Zone("page_title",      40,   8,  714,  28, "label"),
            Zone("content_area",    30,  40,  734, 240, "panel"),
            Zone("btn_prev",         8, 302,   80,  40, "button"),
            Zone("btn_back",       706, 302,   80,  40, "button"),
            Zone("page_dots",      357, 338,   80,  16, "label"),
        ],
    },
    "R09": {
        "desktop": [
            Zone("panel_pause",    170,  48,  300, 264, "panel"),
            Zone("panel_title",    186,  52,  268,  24, "label"),
            Zone("btn_resume",     186,  86,  268,  36, "button"),
            Zone("btn_restart",    186, 132,  268,  36, "button"),
            Zone("btn_settings",   186, 178,  268,  36, "button"),
            Zone("btn_quit",       186, 224,  268,  36, "button"),
        ],
        "phone": [
            Zone("panel_pause",    227,  48,  340, 264, "panel"),
            Zone("panel_title",    243,  52,  308,  24, "label"),
            Zone("btn_resume",     243,  86,  308,  36, "button"),
            Zone("btn_restart",    243, 132,  308,  36, "button"),
            Zone("btn_settings",   243, 178,  308,  36, "button"),
            Zone("btn_quit",       243, 224,  308,  36, "button"),
        ],
    },
    "R10": {
        "desktop": [
            Zone("receipt_panel",  180,  12,  280, 304, "panel"),
            Zone("receipt_header", 188,  16,  264,  28, "label"),
            Zone("receipt_items",  188,  48,  264, 192, "panel"),
            Zone("score_total",    188, 244,  264,  36, "number"),
            Zone("new_best_stamp", 388, 162,  200,  60, "label"),
            Zone("ali_character",  440,  60,  160, 240, "icon-slot"),
            Zone("btn_retry",      188, 296,  116,  40, "button"),
            Zone("btn_menu",       316, 296,  116,  40, "button"),
        ],
        "phone": [
            Zone("receipt_panel",  237,  12,  320, 304, "panel"),
            Zone("receipt_header", 245,  16,  304,  28, "label"),
            Zone("receipt_items",  245,  48,  304, 192, "panel"),
            Zone("score_total",    245, 244,  304,  36, "number"),
            Zone("new_best_stamp", 490, 162,  240,  60, "label"),
            Zone("ali_character",  540,  60,  200, 240, "icon-slot"),
            Zone("btn_retry",      245, 296,  140,  40, "button"),
            Zone("btn_menu",       409, 296,  140,  40, "button"),
        ],
    },
    "R11": {
        "desktop": [
            Zone("screen_title",    40,   8,  560,  28, "label"),
            Zone("tab_mamak",       40,  44,  272,  28, "button"),
            Zone("tab_pasar",      328,  44,  272,  28, "button"),
            Zone("score_table",     40,  80,  560, 220, "panel"),
            Zone("initials_input", 100, 240,  440,  80, "panel"),
            Zone("btn_back",         8, 302,   80,  40, "button"),
        ],
        "phone": [
            Zone("screen_title",    40,   8,  714,  28, "label"),
            Zone("tab_mamak",       40,  44,  347,  28, "button"),
            Zone("tab_pasar",      407,  44,  347,  28, "button"),
            Zone("score_table",     40,  80,  714, 220, "panel"),
            Zone("initials_input", 120, 240,  554,  80, "panel"),
            Zone("btn_back",         8, 302,   80,  40, "button"),
        ],
    },
    "R12": {
        "desktop": [
            Zone("screen_title",    40,   8,  560,  28, "label"),
            Zone("setting_music",   30,  48,  580,  40, "panel"),
            Zone("setting_sfx",     30,  96,  580,  40, "panel"),
            Zone("setting_voice",   30, 144,  580,  40, "panel"),
            Zone("setting_shake",   30, 192,  580,  40, "panel"),
            Zone("setting_motion",  30, 240,  580,  40, "panel"),
            Zone("btn_reset",      220, 296,  200,  40, "button"),
            Zone("btn_back",         8, 302,   80,  40, "button"),
        ],
        "phone": [
            Zone("screen_title",    40,   8,  714,  28, "label"),
            Zone("setting_music",   30,  48,  734,  40, "panel"),
            Zone("setting_sfx",     30,  96,  734,  40, "panel"),
            Zone("setting_voice",   30, 144,  734,  40, "panel"),
            Zone("setting_shake",   30, 192,  734,  40, "panel"),
            Zone("setting_motion",  30, 240,  734,  40, "panel"),
            Zone("btn_reset",      297, 296,  200,  40, "button"),
            Zone("btn_back",         8, 302,   80,  40, "button"),
        ],
    },
    "R13": {
        "portrait": [
            Zone("rotate_instruction", 10, 100, 175, 48, "label"),
            Zone("pusing_sikit",        10, 155, 175, 32, "label"),
            Zone("ali_illustration",    35, 195, 125, 100,"icon-slot"),
        ],
    },
}

PLATES_LIST = [
    ("R01","desktop"), ("R01","phone"),
    ("R02","desktop"), ("R02","phone"),
    ("R03","desktop"), ("R03","phone"),
    ("R04","desktop"), ("R04","phone"),
    ("R04b","desktop"), ("R04b","phone"),
    ("R09","desktop"), ("R09","phone"),
    ("R10","desktop"), ("R10","phone"),
    ("R11","desktop"), ("R11","phone"),
    ("R12","desktop"), ("R12","phone"),
    ("R13","portrait"),
]


def find_diff_zones(ref_path: Path, plate_path: Path, min_px: int = 100) -> list[tuple[int,int,int,int]]:
    """Return bounding boxes of significant changed regions."""
    with Image.open(ref_path) as im:
        ref = np.asarray(im.convert("RGB"))
    with Image.open(plate_path) as im:
        plt = np.asarray(im.convert("RGB"))

    if ref.shape != plt.shape:
        # Different sizes after snap (shouldn't happen, but handle gracefully)
        return []

    diff = (ref != plt).any(axis=2)  # True where any channel differs

    # Label connected components (simple 4-connected flood fill via scipy)
    try:
        from scipy import ndimage
        labeled, n = ndimage.label(diff)
    except ImportError:
        # Fallback: return single bbox of all diff
        ys, xs = np.where(diff)
        if len(ys) == 0:
            return []
        return [(int(xs.min()), int(ys.min()), int(xs.max()-xs.min()+1), int(ys.max()-ys.min()+1))]

    bboxes = []
    for lbl in range(1, n + 1):
        mask = labeled == lbl
        if mask.sum() < min_px:
            continue
        ys, xs = np.where(mask)
        bboxes.append((int(xs.min()), int(ys.min()), int(xs.max()-xs.min()+1), int(ys.max()-ys.min()+1)))
    return bboxes


def merge_nearby_boxes(bboxes: list[tuple[int,int,int,int]], gap: int = 20) -> list[tuple[int,int,int,int]]:
    """Merge boxes that are within `gap` pixels of each other."""
    if not bboxes:
        return []
    changed = True
    merged = list(bboxes)
    while changed:
        changed = False
        result = []
        used = [False] * len(merged)
        for i, a in enumerate(merged):
            if used[i]:
                continue
            ax0, ay0, aw, ah = a
            ax1, ay1 = ax0+aw, ay0+ah
            for j in range(i+1, len(merged)):
                if used[j]:
                    continue
                b = merged[j]
                bx0, by0, bw, bh = b
                bx1, by1 = bx0+bw, by0+bh
                # Check if they're within gap pixels
                if ax0-gap <= bx1 and bx0-gap <= ax1 and ay0-gap <= by1 and by0-gap <= ay1:
                    ax0 = min(ax0, bx0); ay0 = min(ay0, by0)
                    ax1 = max(ax1, bx1); ay1 = max(ay1, by1)
                    aw, ah = ax1-ax0, ay1-ay0
                    used[j] = True
                    changed = True
            result.append((ax0, ay0, aw, ah))
            used[i] = True
        merged = result
    return merged


def infer_kind(x: int, y: int, w: int, h: int, screen_h: int) -> str:
    """Guess the zone kind from its position."""
    if y < screen_h * 0.12:
        return "number"   # top: score/HUD chips
    if y > screen_h * 0.80:
        return "button"   # bottom: buttons
    if w > 200 and h > 80:
        return "panel"    # large: panel
    if h <= 32:
        return "label"    # narrow strip: label
    return "button"       # default to button


def generate_zones(screen_id: str, size_name: str, use_diff: bool = True) -> list[Zone]:
    """Return canonical zones, optionally enriched with diff-detected zones."""
    canonical = CANONICAL.get(screen_id, {}).get(size_name, [])

    if not use_diff:
        return canonical

    ref_name = REF_NAMES.get(screen_id, {}).get(size_name)
    if not ref_name:
        return canonical

    ref_path   = REF    / ref_name
    plate_path = PLATES / f"plate_{screen_id}.{size_name}.png"

    if not ref_path.exists() or not plate_path.exists():
        return canonical

    w, h = SIZES[size_name]
    min_px = int(w * h * 0.005)  # 0.5% of image area
    diff_boxes = find_diff_zones(ref_path, plate_path, min_px)
    merged = merge_nearby_boxes(diff_boxes, gap=24)

    if not merged:
        return canonical

    # Build a set from diff zones for zones NOT already in canonical
    canon_set = {(z.x, z.y, z.w, z.h) for z in canonical}
    diff_zones: list[Zone] = []
    for i, (x, y, bw, bh) in enumerate(merged):
        # Check if already covered by a canonical zone
        covered = any(
            cz.x - 20 <= x and x + bw <= cz.x + cz.w + 20 and
            cz.y - 20 <= y and y + bh <= cz.y + cz.h + 20
            for cz in canonical
        )
        if not covered:
            kind = infer_kind(x, y, bw, bh, h)
            diff_zones.append(Zone(f"diff_{i+1:02d}", x, y, bw, bh, kind))

    return canonical + diff_zones


def write_zones(screen_id: str, size_name: str, zones: list[Zone]) -> Path:
    out_path = PLATES / f"plate_{screen_id}.{size_name}.zones.json"
    data = {
        "screen": screen_id,
        "size": size_name,
        "logicalWidth": SIZES[size_name][0],
        "logicalHeight": SIZES[size_name][1],
        "note": "Approximate UI zone positions. Verify against reference images before use.",
        "zones": [{"id": z.id, "x": z.x, "y": z.y, "w": z.w, "h": z.h, "kind": z.kind} for z in zones],
    }
    out_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="", help="comma-separated screen IDs to process (default: all)")
    ap.add_argument("--no-diff", action="store_true", help="use only canonical zones, skip diff analysis")
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else set()

    ok = 0
    for screen_id, size_name in PLATES_LIST:
        if only and screen_id not in only:
            continue

        zones = generate_zones(screen_id, size_name, use_diff=not args.no_diff)
        out_path = write_zones(screen_id, size_name, zones)
        print(f"{screen_id} {size_name}: {len(zones)} zones -> {out_path.name}")
        ok += 1

    print(f"\n{ok} zone files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
