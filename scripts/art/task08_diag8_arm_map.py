#!/usr/bin/env python3
"""task08_diag8_arm_map.py – deep diagnostic of current Abang Teh arm/shoulder pixels.

Runs on the CURRENT state of the sheets (after all iterations 1-7).
Outputs:
  - Per-frame collar_row and char_top
  - All ARM_SKIN pixels by row/col in each frame
  - Full color breakdown of the collar zone (collar_row ± 20 rows)
  - Zoomed 20x per-pixel color map of the shoulder zone of each frame
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"
EV_DIR = ROOT / "progress" / "evidence" / "task-20261129-08" / "diag8"
EV_DIR.mkdir(parents=True, exist_ok=True)

INK_SET = frozenset({(43,27,23),(28,34,51),(58,42,42),(20,26,51)})

ARM_SKIN: frozenset[tuple[int,int,int]] = frozenset({
    (217,145,74),  # wood-1
    (201,129,58),  # dough-3
    (201,119,58),  # satay-1
    (169, 98,47),  # wood-2
    (143, 74,37),  # satay-2
    # slightly darker/lighter variants
    (230,160,80),
    (185,110,50),
    (200,135,65),
    (215,140,70),
    (160, 90,42),
})

CREAM_1 = (255,241,214)
CREAM_2 = (242,217,174)
CREAM_3 = (217,180,127)

COLLAR_MIN_SPAN = 15
COLLAR_CONSEC   = 3
COLLAR_SKIP     = 3


def _opaque_cols(arr, row, x0, fw):
    return [c for c in range(fw) if arr[row, x0+c, 3] > 0]


def _find_collar_row(arr, x0, fw, fh, char_top):
    streak = 0
    streak_start = None
    for row in range(char_top + COLLAR_SKIP, min(char_top + 45, fh)):
        cols = _opaque_cols(arr, row, x0, fw)
        if not cols:
            streak = 0; streak_start = None; continue
        span = cols[-1] - cols[0] + 1
        if span >= COLLAR_MIN_SPAN:
            if streak == 0:
                streak_start = row
            streak += 1
            if streak >= COLLAR_CONSEC:
                return streak_start
        else:
            streak = 0; streak_start = None
    return char_top + 10


def _is_arm_skin(r, g, b):
    return (r, g, b) in ARM_SKIN


def analyze_sheet(stem):
    png = CHARS_DIR / f"{stem}.png"
    meta = json.loads(png.with_suffix(".json").read_text())
    img = Image.open(png).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    print(f"\n{'='*70}")
    print(f"=== {stem} (fw={fw}, fh={fh}, nf={nf}) ===")

    for fi in range(nf):
        x0 = fi * fw
        opq_rows = np.where((arr[:fh, x0:x0+fw, 3] > 0).any(axis=1))[0]
        if len(opq_rows) == 0:
            print(f"  F{fi}: empty"); continue
        char_top = int(opq_rows[0])
        collar_row = _find_collar_row(arr, x0, fw, fh, char_top)

        print(f"\n  F{fi}: char_top={char_top}, collar_row={collar_row}"
              f" (+{collar_row-char_top} from top)")

        # scan zone: char_top to collar_row+30
        zone_start = char_top
        zone_end = min(collar_row + 30, fh)

        arm_pixels = []
        color_counts: dict[str, int] = {}
        
        for row in range(zone_start, zone_end):
            for col in range(fw):
                px = arr[row, x0+col]
                if px[3] == 0: continue
                r,g,b = int(px[0]), int(px[1]), int(px[2])
                rgb = (r,g,b)
                key = f"#{r:02X}{g:02X}{b:02X}"
                color_counts[key] = color_counts.get(key, 0) + 1
                if _is_arm_skin(r,g,b):
                    arm_pixels.append((row, col, r,g,b))

        print(f"    ARM_SKIN pixels in zone [{zone_start}-{zone_end}]: {len(arm_pixels)}")
        if arm_pixels:
            # Group by row
            by_row: dict[int,list] = {}
            for row,col,r,g,b in arm_pixels:
                by_row.setdefault(row,[]).append((col,r,g,b))
            # print rows that have arm skin pixels
            for row in sorted(by_row.keys()):
                cols_there = [c for c,_,_,_ in by_row[row]]
                rel = row - char_top
                collar_rel = row - collar_row
                mark = " *** COLLAR ZONE ***" if abs(collar_rel) <= 20 else ""
                print(f"      row={row} (+{rel} from top, {collar_rel:+d} from collar)"
                      f" cols={cols_there}{mark}")

        # Also show non-skin, non-ink colors in the collar zone  
        collar_zone_colors: dict[str,int] = {}
        for row in range(max(char_top, collar_row-5), min(collar_row+30, fh)):
            for col in range(fw):
                px = arr[row, x0+col]
                if px[3] == 0: continue
                r,g,b = int(px[0]),int(px[1]),int(px[2])
                if (r,g,b) in INK_SET: continue
                key = f"#{r:02X}{g:02X}{b:02X}"
                collar_zone_colors[key] = collar_zone_colors.get(key,0) + 1
        
        top_colors = sorted(collar_zone_colors.items(), key=lambda x:-x[1])[:8]
        print(f"    Top colors in collar zone (collar-5 to collar+30):")
        for col_hex, cnt in top_colors:
            is_arm = ""
            # check if this hex is an arm skin
            r,g,b = int(col_hex[1:3],16),int(col_hex[3:5],16),int(col_hex[5:7],16)
            if _is_arm_skin(r,g,b):
                is_arm = " [ARM_SKIN]"
            cream_note = ""
            if (r,g,b) == CREAM_1: cream_note = " [CREAM-1]"
            elif (r,g,b) == CREAM_2: cream_note = " [CREAM-2]"
            elif (r,g,b) == CREAM_3: cream_note = " [CREAM-3]"
            print(f"      {col_hex}: {cnt} px{is_arm}{cream_note}")

    # Write a zoomed evidence image showing arm pixels highlighted
    print(f"\n  Writing arm-highlight evidence...")
    ZONE_H = 50  # rows around collar to show
    ZOOM = 10

    # For ateh_throw frame 0 and frame 2, ateh_cheer frame 0 and 3, ateh_idle_pull frame 0 and 4
    if stem == "ateh_throw":
        frames_to_show = [0, 1, 2, 3]
    elif stem == "ateh_cheer":
        frames_to_show = [0, 1, 2, 3]
    else:
        frames_to_show = [0, 1, 2, 3, 4, 5, 6, 7]

    strip_w = len(frames_to_show) * fw * ZOOM
    strip_h = ZONE_H * ZOOM
    strip = Image.new("RGB", (strip_w, strip_h), (30, 30, 30))

    for strip_idx, fi in enumerate(frames_to_show):
        x0 = fi * fw
        opq_rows = np.where((arr[:fh, x0:x0+fw, 3] > 0).any(axis=1))[0]
        if len(opq_rows) == 0: continue
        char_top = int(opq_rows[0])
        collar_row = _find_collar_row(arr, x0, fw, fh, char_top)

        zone_start = max(0, collar_row - 10)
        zone_end = min(fh, collar_row + 40)
        
        # Create a copy of the frame zone, highlight ARM_SKIN pixels in bright red
        region = arr[zone_start:zone_end, x0:x0+fw].copy()
        for r_off in range(zone_end - zone_start):
            for c_off in range(fw):
                px = region[r_off, c_off]
                if px[3] == 0: continue
                r,g,b = int(px[0]),int(px[1]),int(px[2])
                if _is_arm_skin(r,g,b):
                    region[r_off, c_off] = (255, 0, 0, 255)  # RED = arm skin pixel

        region_img = Image.fromarray(region[:ZONE_H, :fw])
        region_z = region_img.resize((fw * ZOOM, ZONE_H * ZOOM), Image.NEAREST)
        strip.paste(region_z, (strip_idx * fw * ZOOM, 0))

        # Draw a cyan line at collar_row position within the zone
        draw = ImageDraw.Draw(strip)
        collar_y_in_zone = (collar_row - zone_start)
        collar_y_px = collar_y_in_zone * ZOOM
        x_start = strip_idx * fw * ZOOM
        x_end = x_start + fw * ZOOM
        if 0 <= collar_y_px < strip_h:
            draw.line([(x_start, collar_y_px), (x_end-1, collar_y_px)], fill=(0,255,255), width=1)

    out_path = EV_DIR / f"{stem}_arm_highlight.png"
    strip.save(out_path)
    print(f"    Saved: {out_path.name}  (ARM_SKIN=RED, collar=CYAN line)")


def main():
    for stem in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        analyze_sheet(stem)
    print("\nDone.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
