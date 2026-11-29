#!/usr/bin/env python3
"""
task08_fix15_sleeve_outer.py — Iteration 15

ROOT CAUSE (confirmed by round-14 reviewer and pixel-data analysis):
fix14's MIN_SHIRT_ROW=22 let the shirt-detection algorithm fire at the
*face* (row ~24, which has cream pixels from the mouth/chin).  The
resulting sleeve zone (rows 14-24) sat entirely inside the head — not on
the arm cluster.  The actual shirt top is at rows 37-44 for every Abang
Teh pose; the shoulder/arm zone that needs sleeve fabric is rows 28-43.

NEW ALGORITHM:
1. MIN_SHIRT_ROW = 36  — skip the entire head/face/mug area
2. Find first row >= 36 with  opaque_span >= 10  AND  cream_px >= 5
   → that is the true top of the shirt zone
3. sleeve_zone = [shirt_top - SLEEVE_DEPTH, shirt_top]  (10 rows above)
4. Per-row OUTER-SIDE painting:
     span = right_col - left_col + 1
     N    = min(MAX_SIDE, max(0, (span - CENTER_GUARD) // 2))
     paint outer N skin pixels on the LEFT and RIGHT of each row
   CENTER_GUARD = 8 keeps the face/neck centre column band untouched

Only the seven frames the round-14 critic confirmed as still failing:
  ateh_throw   F0, F1, F2
  ateh_cheer   F1, F2
  ateh_idle_pull  F1, F3
"""

from pathlib import Path
from PIL import Image
import json

ROOT   = Path(__file__).resolve().parents[2]
CHARS  = ROOT / "assets/sprites/characters"
EVDIR  = ROOT / "progress/evidence/task-20261129-08/iter15"
EVDIR.mkdir(parents=True, exist_ok=True)

# ── Colour constants ────────────────────────────────────────────────────────
CREAM1 = (255, 241, 214, 255)   # #FFF1D6 — shirt fabric colour

# ── Algorithm parameters ────────────────────────────────────────────────────
MIN_SHIRT_ROW  = 36    # skip head/face/mug rows entirely
SPAN_THRESHOLD = 10    # min opaque span to confirm shirt (handles narrow idle_pull)
CREAM_MIN      = 5     # min cream px to confirm shirt start
SLEEVE_DEPTH   = 10    # rows of sleeve zone above shirt_top
MAX_SIDE       = 10    # max outer pixels to paint per side per row
CENTER_GUARD   = 8     # pixels protected at the centre each side (face zone)
NARROW_SPAN    = 22    # for spans <= this, paint ALL skin (body turned sideways,
                       # no face visible at shoulder level; only neck/arm in view)

# Only process frames the round-14 critic confirmed as still failing
FAILING_FRAMES = {
    "ateh_throw":    [0, 1, 2],
    "ateh_cheer":    [1, 2],
    "ateh_idle_pull": [1, 3],
}

# ── Helpers ──────────────────────────────────────────────────────────────────
def is_cream(r: int, g: int, b: int) -> bool:
    return r > 200 and g > 175 and b > 120

def is_skin(r: int, g: int, b: int, a: int) -> bool:
    """Warm-brown body skin: opaque, not cream, not ink, warm and saturated."""
    if a < 128:
        return False
    if is_cream(r, g, b):
        return False
    if r < 70 and g < 60 and b < 75:   # ink outline
        return False
    return r > 130 and (r - b) > 40    # warm/orange-brown tone


def find_shirt_top(pix, x0: int, fw: int, fh: int) -> int | None:
    """Scan from MIN_SHIRT_ROW downward; return first row that reliably
    looks like a shirt (not face/mug): span >= SPAN_THRESHOLD AND
    cream_px >= CREAM_MIN.  Falls back to lower thresholds if needed."""
    for cream_thresh in (CREAM_MIN, 3, 1):
        for row in range(MIN_SHIRT_ROW, fh):
            opaque  = [col for col in range(fw)
                       if pix[x0 + col, row][3] > 128]
            if not opaque:
                continue
            span    = opaque[-1] - opaque[0] + 1
            n_cream = sum(1 for col in opaque
                          if is_cream(*pix[x0 + col, row][:3]))
            if span >= SPAN_THRESHOLD and n_cream >= cream_thresh:
                return row
    return None


# ── Per-sheet, per-frame processing ─────────────────────────────────────────
def process_frame(pix, x0: int, fw: int, fh: int, fi: int) -> int:
    shirt_top = find_shirt_top(pix, x0, fw, fh)
    if shirt_top is None:
        print(f"  F{fi}: no shirt_top found — skip")
        return 0

    sleeve_top = max(0, shirt_top - SLEEVE_DEPTH)
    total_px   = 0

    print(f"  F{fi}: shirt_top={shirt_top}, sleeve=[{sleeve_top}-{shirt_top}]", end="")

    for row in range(sleeve_top, shirt_top + 1):
        opaque = [col for col in range(fw)
                  if pix[x0 + col, row][3] > 128]
        if len(opaque) < 2:
            continue

        left_col  = opaque[0]
        right_col = opaque[-1]
        span      = right_col - left_col + 1

        n_side = min(MAX_SIDE, max(0, (span - CENTER_GUARD) // 2))
        if span <= NARROW_SPAN:
            # Body turned sideways: no face at shoulder level.
            # Paint ALL skin pixels (this is the shirt collar / sleeve zone).
            for col in opaque:
                r, g, b, a = pix[x0 + col, row]
                if is_skin(r, g, b, a):
                    pix[x0 + col, row] = CREAM1
                    total_px += 1
            continue

        if n_side <= 0:
            continue

        # Outer-left band: left_col … left_col+n_side-1
        for col in range(left_col, left_col + n_side):
            r, g, b, a = pix[x0 + col, row]
            if is_skin(r, g, b, a):
                pix[x0 + col, row] = CREAM1
                total_px += 1

        # Outer-right band: right_col-n_side+1 … right_col
        for col in range(right_col - n_side + 1, right_col + 1):
            r, g, b, a = pix[x0 + col, row]
            if is_skin(r, g, b, a):
                pix[x0 + col, row] = CREAM1
                total_px += 1

    print(f", painted={total_px}px")
    return total_px


def process_sheet(sheet_name: str, failing: list[int]) -> int:
    png  = CHARS / f"{sheet_name}.png"
    jsn  = CHARS / f"{sheet_name}.json"
    with open(jsn) as f:
        j = json.load(f)
    fw, fh = j["frameWidth"], j["frameHeight"]
    img = Image.open(png).convert("RGBA")
    n   = img.width // fw
    pix = img.load()

    print(f"\n=== {sheet_name} ({fw}x{fh}, {n} frames) — fixing {failing} ===")
    grand = 0
    for fi in failing:
        if fi >= n:
            print(f"  F{fi}: out of range ({n} frames) — skip")
            continue
        grand += process_frame(pix, fi * fw, fw, fh, fi)

    img.save(png)
    print(f"  Saved {png.name} (total {grand}px)")
    return grand


# ── Evidence images ──────────────────────────────────────────────────────────
def save_zoom_strip(sheet_name: str, zoom: int = 10) -> None:
    png = CHARS / f"{sheet_name}.png"
    with open(CHARS / f"{sheet_name}.json") as f:
        j = json.load(f)
    fw, fh = j["frameWidth"], j["frameHeight"]
    img    = Image.open(png).convert("RGBA")
    n      = img.width // fw
    out    = Image.new("RGBA", (fw * zoom * n, fh * zoom), (40, 40, 40, 255))
    for fi in range(n):
        frame = img.crop((fi * fw, 0, (fi + 1) * fw, fh))
        thumb = frame.resize((fw * zoom, fh * zoom), Image.NEAREST)
        out.paste(thumb, (fi * fw * zoom, 0), thumb)
    dest = EVDIR / f"{sheet_name}_ALLFRAMES_z{zoom}.png"
    out.save(dest)
    print(f"  strip → {dest.name}")


def save_arm_crop(sheet_name: str, fi: int, zoom: int = 14,
                  row0: int = 10, row1: int = 50) -> None:
    png = CHARS / f"{sheet_name}.png"
    with open(CHARS / f"{sheet_name}.json") as f:
        j = json.load(f)
    fw, fh = j["frameWidth"], j["frameHeight"]
    img  = Image.open(png).convert("RGBA")
    crop = img.crop((fi * fw, row0, (fi + 1) * fw, min(row1, fh)))
    dest = EVDIR / f"{sheet_name}_f{fi}_upper_z{zoom}.png"
    crop.resize((fw * zoom, (min(row1, fh) - row0) * zoom),
                Image.NEAREST).save(dest)
    print(f"  arm crop → {dest.name}")


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    grand = 0
    for sheet, frames in FAILING_FRAMES.items():
        grand += process_sheet(sheet, frames)
    print(f"\nGrand total: {grand}px")

    print("\nGenerating evidence strips and arm crops…")
    crop_frames = {
        "ateh_throw":    [0, 1, 2],
        "ateh_cheer":    [1, 2],
        "ateh_idle_pull": [1, 3],
    }
    for sheet in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        save_zoom_strip(sheet, zoom=10)
        for fi in crop_frames[sheet]:
            save_arm_crop(sheet, fi, zoom=14, row0=10, row1=50)
    print("Done.")
