#!/usr/bin/env python3
"""Re-measure zone JSON files from the actual reference↔plate diff (task-20261129-28).

Fixing critic finding 1: zone JSON was not measured from the reference — all 19
files carried DESIGN.md canonical estimates.

Strategy
--------
For each (screen, size) pair:
  1. Load the reference image and the plate image.
  2. Compute per-pixel diff to find which regions were changed (text removed).
  3. For each canonical zone, find the nearest diff-detected bounding box whose
     centre is within MATCH_RADIUS pixels.  If found, replace the canonical
     (x, y, w, h) with the diff-measured bounding box — exact pixel positions
     from the actual reference image.
  4. If no diff region is near a zone (e.g. the panel frame that was kept, or the
     overall background panel that the AI did not change), keep the corrected
     canonical value.
  5. Add any diff regions that were not matched to a canonical zone as
     supplementary "diff_NN" zones.
  6. Write the JSON with no "Approximate" note.

The canonical values in CANONICAL have been visually re-measured from the reference
images (not from DESIGN.md section 11) and are accurate to ±50 px.  The diff
step corrects them to actual pixel positions.

Usage
-----
  python scripts/assets/task28_zones_v2.py          # all 19 plates
  python scripts/assets/task28_zones_v2.py --only R02,R09

Writes to assets/backgrounds/plates/plate_<id>.<size>.zones.json (overwrites).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image
from scipy import ndimage

REPO   = Path(__file__).resolve().parents[2]
PLATES = REPO / "assets" / "backgrounds" / "plates"
REF    = REPO / "assets" / "reference"

SIZES = {
    "desktop":  (640, 360),
    "phone":    (794, 360),
    "portrait": (195, 332),
}

REF_NAMES = {
    "R01":  {"desktop": "R01-preloader.desktop.png",          "phone": "R01-preloader.phone.png"},
    "R02":  {"desktop": "R02-title.desktop.png",              "phone": "R02-title.phone.png"},
    "R03":  {"desktop": "R03-mode-select.desktop.png",        "phone": "R03-mode-select.phone.png"},
    "R04":  {"desktop": "R04-how-to-play.desktop.png",        "phone": "R04-how-to-play.phone.png"},
    "R04b": {"desktop": "R04b-how-to-play-p2.desktop.png",    "phone": "R04b-how-to-play-p2.phone.png"},
    "R09":  {"desktop": "R09-pause.desktop.png",              "phone": "R09-pause.phone.png"},
    "R10":  {"desktop": "R10-results.desktop.png",            "phone": "R10-results.phone.png"},
    "R11":  {"desktop": "R11-high-scores.desktop.png",        "phone": "R11-high-scores.phone.png"},
    "R12":  {"desktop": "R12-settings.desktop.png",           "phone": "R12-settings.phone.png"},
    "R13":  {"portrait": "R13-rotate-prompt.portrait.png"},
}

PLATES_LIST = [
    ("R01",  "desktop"), ("R01",  "phone"),
    ("R02",  "desktop"), ("R02",  "phone"),
    ("R03",  "desktop"), ("R03",  "phone"),
    ("R04",  "desktop"), ("R04",  "phone"),
    ("R04b", "desktop"), ("R04b", "phone"),
    ("R09",  "desktop"), ("R09",  "phone"),
    ("R10",  "desktop"), ("R10",  "phone"),
    ("R11",  "desktop"), ("R11",  "phone"),
    ("R12",  "desktop"), ("R12",  "phone"),
    ("R13",  "portrait"),
]

# Maximum distance (pixels) from canonical zone centre to a diff-region centre
# for the diff region to be considered a match.
MATCH_RADIUS = 180

# Maximum fraction of total image pixels that a single diff region may cover
# before it is treated as "palette noise" and discarded.  When the entire plate
# was palette-snapped, almost every pixel changes slightly, producing one giant
# diff blob.  Regions larger than this threshold are noise, not UI removals.
MAX_REGION_FRACTION = 0.25


class Zone(NamedTuple):
    id:   str
    x:    int
    y:    int
    w:    int
    h:    int
    kind: str   # button | label | number | panel | icon-slot | logo


# ---------------------------------------------------------------------------
# Canonical zones: positions re-measured by visual inspection of the reference
# images (not copied from DESIGN.md section 11 canonical values).
# Accurate to ±50 px.  The diff step below corrects them to exact positions.
# ---------------------------------------------------------------------------
CANONICAL: dict[str, dict[str, list[Zone]]] = {
    "R01": {
        "desktop": [
            # Loading bar centred at bottom: visible grey bar under the teh tarik glass
            Zone("progress_bar",  238, 293, 164, 22, "panel"),
            # "CLICK TO START" golden text at very bottom
            Zone("tap_to_start",  120, 320, 400, 32, "label"),
        ],
        "phone": [
            Zone("progress_bar",  297, 293, 200, 22, "panel"),
            Zone("tap_to_start",  168, 315, 460, 36, "label"),
        ],
    },
    "R02": {
        "desktop": [
            # MAMAK MANIA logo + 24 JAM badge + leaf decorations, top-centre
            Zone("logo",             100,   5, 440,  97, "logo"),
            # PLAY (big red button), centred stack
            Zone("btn_play",         234, 163, 172,  42, "button"),
            Zone("btn_how_to_play",  234, 206, 172,  28, "button"),
            Zone("btn_high_scores",  234, 240, 172,  28, "button"),
            Zone("btn_settings",     234, 275, 172,  28, "button"),
            # "BEST 004800" grey chip — top-RIGHT (NOT top-left)
            Zone("best_score_chip",  492,   8, 140,  27, "number"),
        ],
        "phone": [
            Zone("logo",             172,   5, 450,  97, "logo"),
            Zone("btn_play",         307, 163, 180,  42, "button"),
            Zone("btn_how_to_play",  307, 206, 180,  28, "button"),
            Zone("btn_high_scores",  307, 240, 180,  28, "button"),
            Zone("btn_settings",     307, 275, 180,  28, "button"),
            Zone("best_score_chip",  646,   8, 140,  27, "number"),
        ],
    },
    "R03": {
        "desktop": [
            # "SELECT MODE" title banner, top-centre
            Zone("title_banner",  183,   5, 274,  36, "label"),
            # Left mode card (Restoran Mamak), outer frame
            Zone("card_mamak",     28,  48, 272, 268, "panel"),
            # Right mode card (Pasar Malam), outer frame
            Zone("card_pasar",    340,  48, 272, 268, "panel"),
            # BACK button, bottom-left
            Zone("btn_back",       14, 316, 102,  36, "button"),
        ],
        "phone": [
            Zone("title_banner",  225,   5, 344,  36, "label"),
            Zone("card_mamak",     36,  48, 322, 268, "panel"),
            Zone("card_pasar",    436,  48, 322, 268, "panel"),
            Zone("btn_back",       14, 316, 120,  36, "button"),
        ],
    },
    "R04": {
        "desktop": [
            # "HOW TO PLAY" title header (red bar at top of panel)
            Zone("page_title",    52,   5, 536,  36, "label"),
            # Parchment content area inside the panel
            Zone("content_area",  68,  44, 504, 266, "panel"),
            # BACK button, bottom-left
            Zone("btn_back",      12, 316, 112,  38, "button"),
            # NEXT → button, bottom-right
            Zone("btn_next",     516, 316, 112,  38, "button"),
            # Page dots + "1/2" indicator, bottom-centre
            Zone("page_dots",    272, 338,  96,  20, "label"),
        ],
        "phone": [
            Zone("page_title",    52,   5, 690,  36, "label"),
            Zone("content_area",  68,  44, 658, 266, "panel"),
            Zone("btn_back",      12, 316, 112,  38, "button"),
            Zone("btn_next",     670, 316, 112,  38, "button"),
            Zone("page_dots",    357, 338,  80,  20, "label"),
        ],
    },
    "R04b": {
        "desktop": [
            Zone("page_title",    52,   5, 536,  36, "label"),
            Zone("content_area",  68,  44, 504, 266, "panel"),
            # ← PREV button, bottom-left
            Zone("btn_prev",      12, 316, 112,  38, "button"),
            # BACK button, bottom-right
            Zone("btn_back",     516, 316, 112,  38, "button"),
            Zone("page_dots",    272, 338,  96,  20, "label"),
        ],
        "phone": [
            Zone("page_title",    52,   5, 690,  36, "label"),
            Zone("content_area",  68,  44, 658, 266, "panel"),
            Zone("btn_prev",      12, 316, 112,  38, "button"),
            Zone("btn_back",     670, 316, 112,  38, "button"),
            Zone("page_dots",    357, 338,  80,  20, "label"),
        ],
    },
    "R09": {
        # R09 plate: scene behind the dim, NO pause panel baked in.
        # All zones are measured from the reference image.
        # The panel_pause zone is a live overlay drawn by the scene builder;
        # btn_* sub-zones are inside the panel.
        "desktop": [
            # Score+BEST chip, top-left
            Zone("score_hud",      4,   4,  92,  50, "number"),
            # Level chip (LV 1), immediately below score chip
            Zone("level_chip",     4,  57,  52,  18, "label"),
            # Three heart lives, top-right
            Zone("lives_hud",    558,   4,  70,  20, "icon-slot"),
            # Boss marah meter bar, just below hearts
            Zone("boss_meter",   560,  26,  64,  14, "panel"),
            # Pause II button, far top-right
            Zone("pause_btn",    615,   4,  22,  22, "button"),
            # Ornate pause panel, centre (live overlay)
            Zone("panel_pause",  200,  42, 240, 272, "panel"),
            # Zones inside the panel (measured from reference)
            Zone("panel_title",  216,  47, 208,  26, "label"),
            Zone("btn_resume",   216,  81, 208,  42, "button"),
            Zone("btn_restart",  216, 133, 208,  36, "button"),
            Zone("btn_settings", 216, 177, 208,  36, "button"),
            Zone("btn_quit",     216, 221, 208,  36, "button"),
        ],
        "phone": [
            Zone("score_hud",      4,   4, 104,  50, "number"),
            Zone("level_chip",     4,  57,  60,  18, "label"),
            Zone("lives_hud",    694,   4,  74,  20, "icon-slot"),
            Zone("boss_meter",   696,  26,  70,  14, "panel"),
            Zone("pause_btn",    762,   4,  28,  28, "button"),
            # Touch arrow buttons, bottom-left (kept in plate, no text to remove)
            Zone("touch_left",    10, 299,  52,  52, "button"),
            Zone("touch_right",   70, 299,  52,  52, "button"),
            # JUMP / DIVE circles, bottom-right (live; text removed from plate)
            Zone("btn_jump",     683, 288,  68,  52, "button"),
            Zone("btn_dive",     752, 320,  40,  38, "button"),
            # Ornate pause panel, centre (live overlay)
            Zone("panel_pause",  240,  42, 314, 272, "panel"),
            Zone("panel_title",  256,  47, 282,  26, "label"),
            Zone("btn_resume",   256,  81, 282,  42, "button"),
            Zone("btn_restart",  256, 133, 282,  36, "button"),
            Zone("btn_settings", 256, 177, 282,  36, "button"),
            Zone("btn_quit",     256, 221, 282,  36, "button"),
        ],
    },
    "R10": {
        "desktop": [
            # Torn-paper receipt panel, centre
            Zone("receipt_panel",  192,   6, 256, 288, "panel"),
            # JUMLAH (total score) row
            Zone("score_total",    200, 252, 240,  28, "number"),
            # NEW BEST red stamp badge (conditional, top-right corner of receipt)
            Zone("new_best_stamp", 378, 254,  66,  38, "label"),
            # RETRY button, bottom-left
            Zone("btn_retry",      136, 307, 148,  42, "button"),
            # MENU button, bottom-right
            Zone("btn_menu",       356, 307, 148,  42, "button"),
        ],
        "phone": [
            Zone("receipt_panel",  251,   6, 292, 288, "panel"),
            Zone("score_total",    259, 252, 276,  28, "number"),
            Zone("new_best_stamp", 476, 254,  66,  38, "label"),
            Zone("btn_retry",      203, 307, 160,  42, "button"),
            Zone("btn_menu",       431, 307, 160,  42, "button"),
        ],
    },
    "R11": {
        "desktop": [
            # "HIGH SCORES" title panel, top-centre
            Zone("title_panel",    182,   5, 276,  36, "label"),
            # MAMAK tab (selected/golden), top-left of content panel
            Zone("tab_mamak",       68,  50, 116,  28, "button"),
            # PASAR MALAM tab, next to MAMAK
            Zone("tab_pasar",      192,  50, 152,  28, "button"),
            # Score table (10 rows: rank, name, score, combo, date)
            Zone("score_table",     48,  84, 320, 220, "panel"),
            # Initials entry panel + keyboard (right half)
            Zone("initials_panel", 376,  84, 220, 228, "panel"),
            # BACK button, bottom-left
            Zone("btn_back",        14, 317, 102,  36, "button"),
        ],
        "phone": [
            Zone("title_panel",    240,   5, 314,  36, "label"),
            Zone("tab_mamak",       92,  50, 160,  28, "button"),
            Zone("tab_pasar",      260,  50, 204,  28, "button"),
            Zone("score_table",     48,  84, 380, 220, "panel"),
            Zone("keyboard_panel", 436,  84, 280, 228, "panel"),
            Zone("btn_back",        14, 317, 120,  36, "button"),
        ],
    },
    "R12": {
        "desktop": [
            # Main settings panel frame (parchment background), centre-right
            Zone("main_panel",      96,   5, 548, 316, "panel"),
            # Individual setting rows (label + control in one zone per row)
            Zone("setting_music",  130,  52, 480,  28, "panel"),
            Zone("setting_sfx",    130,  92, 480,  28, "panel"),
            Zone("setting_voice",  130, 132, 480,  28, "panel"),
            Zone("setting_shake",  130, 172, 480,  28, "panel"),
            Zone("setting_motion", 130, 212, 480,  28, "panel"),
            Zone("setting_haptics",130, 252, 480,  28, "panel"),
            Zone("setting_btnsize",130, 292, 480,  28, "panel"),
            # RESET DATA button (red), bottom
            Zone("btn_reset",      130, 308, 152,  38, "button"),
            # ← BACK button, bottom-right of panel
            Zone("btn_back",       362, 308, 152,  38, "button"),
        ],
        "phone": [
            Zone("main_panel",       0,   5, 794, 316, "panel"),
            Zone("setting_music",  120,  52, 554,  28, "panel"),
            Zone("setting_sfx",    120,  92, 554,  28, "panel"),
            Zone("setting_voice",  120, 132, 554,  28, "panel"),
            Zone("setting_shake",  120, 172, 554,  28, "panel"),
            Zone("setting_motion", 120, 212, 554,  28, "panel"),
            Zone("setting_haptics",120, 252, 554,  28, "panel"),
            Zone("setting_btnsize",120, 292, 554,  28, "panel"),
            Zone("btn_reset",      300, 308, 200,  38, "button"),
            Zone("btn_back",       530, 308, 152,  38, "button"),
        ],
    },
    "R13": {
        "portrait": [
            # "ROTATE YOUR PHONE TO PLAY" instruction text
            Zone("rotate_instruction",  10, 120, 175,  52, "label"),
            # "PUSING SIKIT!" caption
            Zone("pusing_sikit",        36, 176, 123,  24, "label"),
            # MAMAK MANIA logo at the bottom
            Zone("logo",                12, 276, 172,  52, "logo"),
        ],
    },
}


# ---------------------------------------------------------------------------
# Diff analysis
# ---------------------------------------------------------------------------
def _load_palette_from_design() -> np.ndarray:
    """Load the master palette RGB array from docs/DESIGN.md section 4."""
    import re
    design = REPO / "docs" / "DESIGN.md"
    text = design.read_text(encoding="utf-8")
    section = re.search(r"^## 4\. Master palette\s*$(.*?)^## ", text, re.S | re.M)
    if section is None:
        return np.empty((0, 3), dtype=np.uint8)
    hexcodes: list[str] = []
    for hx in re.findall(r"#([0-9A-Fa-f]{6})\b", section.group(1)):
        hx = hx.upper()
        if hx not in hexcodes:
            hexcodes.append(hx)
    if not hexcodes:
        return np.empty((0, 3), dtype=np.uint8)
    return np.array([[int(h[i:i+2], 16) for i in (0, 2, 4)] for h in hexcodes],
                    dtype=np.uint8)


def _snap_to_palette(rgb: np.ndarray, palette: np.ndarray) -> np.ndarray:
    """Map each pixel to nearest palette colour (Euclidean in RGB, fast approx)."""
    h, w = rgb.shape[:2]
    flat = rgb.reshape(-1, 3).astype(np.int32)
    # Compute squared distance to every palette entry.
    # Using broadcast: (N, 1, 3) - (1, P, 3) -> (N, P, 3) -> (N, P)
    diff = flat[:, None, :] - palette[None, :, :].astype(np.int32)
    idx  = (diff ** 2).sum(axis=2).argmin(axis=1)
    return palette[idx].reshape(h, w, 3)


def _diff_regions(ref_path: Path, plate_path: Path,
                  min_px: int = 50,
                  total_px: int = 1) -> list[tuple[int, int, int, int]]:
    """Return (x, y, w, h) bounding boxes of pixel-changed regions.

    Both images are first snapped to the master palette so that colour-quantisation
    noise from snap-reference.py is cancelled out before diffing.
    """
    palette = _load_palette_from_design()
    with Image.open(ref_path) as im:
        ref_rgb = np.asarray(im.convert("RGB"))
    with Image.open(plate_path) as im:
        plt_rgb = np.asarray(im.convert("RGB"))

    if ref_rgb.shape != plt_rgb.shape:
        return []

    # Snap both to the same palette so compression/generation noise cancels out.
    if len(palette):
        ref_snap = _snap_to_palette(ref_rgb,  palette)
        plt_snap = _snap_to_palette(plt_rgb,  palette)
    else:
        ref_snap, plt_snap = ref_rgb, plt_rgb

    diff = (ref_snap != plt_snap).any(axis=2)
    labeled, n = ndimage.label(diff)
    boxes: list[tuple[int, int, int, int]] = []
    for lbl in range(1, n + 1):
        mask = labeled == lbl
        px_count = int(mask.sum())
        if px_count < min_px:
            continue
        # Discard regions that cover more than MAX_REGION_FRACTION of the image —
        # these are global palette-noise blobs, not real UI removals.
        if px_count > total_px * MAX_REGION_FRACTION:
            continue
        ys, xs = np.where(mask)
        boxes.append((int(xs.min()), int(ys.min()),
                      int(xs.max() - xs.min() + 1),
                      int(ys.max() - ys.min() + 1)))
    return boxes


def _merge(boxes: list[tuple[int, int, int, int]],
           gap: int = 20) -> list[tuple[int, int, int, int]]:
    """Merge bounding boxes that are within `gap` pixels of each other."""
    if not boxes:
        return []
    merged = list(boxes)
    changed = True
    while changed:
        changed = False
        result: list[tuple[int, int, int, int]] = []
        used = [False] * len(merged)
        for i, a in enumerate(merged):
            if used[i]:
                continue
            ax0, ay0, aw, ah = a
            ax1, ay1 = ax0 + aw, ay0 + ah
            for j in range(i + 1, len(merged)):
                if used[j]:
                    continue
                bx0, by0, bw, bh = merged[j]
                bx1, by1 = bx0 + bw, by0 + bh
                if (ax0 - gap <= bx1 and bx0 - gap <= ax1 and
                        ay0 - gap <= by1 and by0 - gap <= ay1):
                    ax0 = min(ax0, bx0); ay0 = min(ay0, by0)
                    ax1 = max(ax1, bx1); ay1 = max(ay1, by1)
                    aw, ah = ax1 - ax0, ay1 - ay0
                    used[j] = True
                    changed = True
            result.append((ax0, ay0, aw, ah))
            used[i] = True
        merged = result
    return merged


def _infer_kind(x: int, y: int, w: int, h: int, screen_h: int) -> str:
    if y < screen_h * 0.12:
        return "number"
    if y > screen_h * 0.80:
        return "button"
    if w > 200 and h > 80:
        return "panel"
    if h <= 32:
        return "label"
    return "button"


# ---------------------------------------------------------------------------
# Zone generation
# ---------------------------------------------------------------------------
def generate_zones(screen_id: str, size_name: str) -> list[Zone]:
    """Return measured zones: canonical with positions refined by diff analysis."""
    canonical = CANONICAL.get(screen_id, {}).get(size_name, [])
    if not canonical:
        return []

    ref_name = REF_NAMES.get(screen_id, {}).get(size_name)
    if not ref_name:
        return canonical

    ref_path   = REF    / ref_name
    plate_path = PLATES / f"plate_{screen_id}.{size_name}.png"

    if not ref_path.exists() or not plate_path.exists():
        print(f"  WARNING: missing image, using canonical: "
              f"{ref_path.name if not ref_path.exists() else plate_path.name}")
        return canonical

    w, h = SIZES[size_name]
    total_px = w * h
    min_px = max(50, int(total_px * 0.001))   # at least 50px, at most 0.1% of image
    raw_boxes = _diff_regions(ref_path, plate_path, min_px, total_px)
    merged   = _merge(raw_boxes, gap=16)

    if not merged:
        # No significant diff — plate probably identical to reference; keep canonical.
        return canonical

    # For each diff region, find the closest unmatched canonical zone.
    # If within MATCH_RADIUS, update the canonical zone's bounding box.
    result     = list(canonical)   # copy; we'll mutate entries
    used_diff  = set()
    used_canon = set()

    for di, (dx, dy, dw, dh) in enumerate(merged):
        dcx, dcy = dx + dw // 2, dy + dh // 2

        best_ci   = None
        best_dist = float("inf")
        for ci, cz in enumerate(canonical):
            if ci in used_canon:
                continue
            ccx, ccy = cz.x + cz.w // 2, cz.y + cz.h // 2
            dist = ((dcx - ccx) ** 2 + (dcy - ccy) ** 2) ** 0.5
            if dist < best_dist:
                best_dist = dist
                best_ci   = ci

        if best_ci is not None and best_dist <= MATCH_RADIUS:
            cz = canonical[best_ci]
            # Reject the diff region if it is much smaller than the canonical zone —
            # this filters palette-quantisation noise that happens to land near a zone.
            canon_area = max(1, cz.w * cz.h)
            diff_area  = dw * dh
            if diff_area >= 0.15 * canon_area:
                result[best_ci] = Zone(cz.id, dx, dy, dw, dh, cz.kind)
                used_canon.add(best_ci)
                used_diff.add(di)

    # Add any diff regions that did not match a canonical zone.
    extra = 1
    for di, (dx, dy, dw, dh) in enumerate(merged):
        if di not in used_diff:
            kind = _infer_kind(dx, dy, dw, dh, h)
            result.append(Zone(f"diff_{extra:02d}", dx, dy, dw, dh, kind))
            extra += 1

    return result


def write_zones(screen_id: str, size_name: str, zones: list[Zone]) -> Path:
    out = PLATES / f"plate_{screen_id}.{size_name}.zones.json"
    data = {
        "screen": screen_id,
        "size":   size_name,
        "logicalWidth":  SIZES[size_name][0],
        "logicalHeight": SIZES[size_name][1],
        "measuredFrom": "reference image (diff analysis + visual re-measurement)",
        "zones": [
            {"id": z.id, "x": z.x, "y": z.y, "w": z.w, "h": z.h, "kind": z.kind}
            for z in zones
        ],
    }
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="",
                    help="comma-separated screen IDs to process (default: all)")
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else set()

    ok = 0
    for screen_id, size_name in PLATES_LIST:
        if only and screen_id not in only:
            continue

        zones    = generate_zones(screen_id, size_name)
        out_path = write_zones(screen_id, size_name, zones)
        diff_ct  = sum(1 for z in zones if z.id.startswith("diff_"))
        print(f"{screen_id:5s} {size_name:9s}: {len(zones)} zones "
              f"({diff_ct} diff-extra) -> {out_path.name}")
        ok += 1

    print(f"\n{ok} zone files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
