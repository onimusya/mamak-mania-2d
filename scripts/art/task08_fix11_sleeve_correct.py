"""
task08_fix11_sleeve_correct.py
Iteration 10: Correct sleeve fix for Abang Teh.

ROOT CAUSE OF ALL PREVIOUS FAILURES (iterations 4-9):
  Every previous fix script hardcoded (frameWidth=48, frameHeight=64) — Ali's dimensions.
  Abang Teh's sheets use (frameWidth=64, frameHeight=80) per their JSON files and PNG sizes:
    ateh_idle_pull.png: 512x80  → 8 frames of 64x80
    ateh_throw.png:     256x80  → 4 frames of 64x80
    ateh_cheer.png:     256x80  → 4 frames of 64x80

  Consequence of wrong dimensions:
  - For ateh_idle_pull (8 real frames at 64px each): the script's 7th "frame" window
    (x=48*6=288 to x=48*7=335) landed in the middle of real frames 4-5, while real frames
    6 (x=384-447) and 7 (x=448-511) were completely outside the script's range → 0 px changed.
  - For ateh_throw (4 real frames at 64px each): the script's "frame 3" window
    (x=48*3=144 to x=48*4=191) landed inside real frame 2, while real frame 3 (x=192-255)
    was never touched → 0 px changed.
  - For ateh_cheer: same issue, real frame 3 (x=192-255) was never touched → 0 px changed.
  - For the frames that WERE processed, the misaligned 48px window straddled two real 64px
    frames, so the bounding-box calculations were computed on scrambled pixels, placing cream
    paint on the face, hair and mug-gripping hands rather than the shoulder/upper-arm.

  SECONDARY issue: the shoulder offset formula `bbox_top + max(8, int(bbox_height * 0.30))`
  places the sleeve zone at 30% of bbox_height below the top. For Abang Teh with a tall towel,
  bbox_height ≈ 56 rows, so 30% → shoulder at char_top+16 or +17 (lower torso). The actual
  shoulder is at char_top+8 for throw/cheer and at char_top+1 for idle_pull (arms raised).

  ANATOMY:
  - ateh_throw / ateh_cheer: towel+face is at the TOP of the frame (~8 rows). The shoulder
    junction (shirt-sleeve to bare-forearm) is at char_top+8 downward.
  - ateh_idle_pull: in the idle/pull-tea pose the character's arms are RAISED above the head.
    The arm/mug tip is at the very top (char_top+1) and the shirt sleeve is visible at the
    top of the raised arm silhouette. The face/torso is lower in the frame.

FIX:
  1. Read frameWidth/frameHeight from JSON (correct: 64x80 for all three sheets).
  2. Per-sheet shoulder offset:
       idle_pull → 1  (sleeve cap at the very top of the raised arm silhouette)
       throw/cheer → 8  (sleeve cap below the face/towel head region)
  3. SLEEVE ZONE = rows [shoulder_row, shoulder_row+SLEEVE_ROWS).
  4. Per row in sleeve zone:
     - Find opaque span: left_col, right_col, row_width = right_col - left_col + 1
     - centre = (left_col + right_col) / 2
     - DYNAMIC CENTRE_GUARD: 1 if row_width < 15 else 4
       (narrow rows are definitely arm cross-sections, no face present)
     - LEFT ARM ZONE:  left_col  to min(left_col + ARM_WIDTH, centre - guard)
     - RIGHT ARM ZONE: max(right_col - ARM_WIDTH, centre + guard) to right_col
     - For each pixel in these zones: if warm-skin → paint cream-1 (#FFF1D6).
  5. Fold row (shoulder_row+SLEEVE_ROWS-1): paint warm-skin arm-zone pixels cream-3 (#D9B47F).

  Warm-skin test: R > 130 AND R > B+50 AND G > 50  (all wood-1/satay/dough variants pass)
  Skip-cream test: R > 220 AND G > 190 AND B > 160  (don't re-paint already-cream pixels)
  Ink test: R < 70  (skip all dark outlines and navy)
"""
from pathlib import Path
import json
from PIL import Image

WT    = Path("c:/Projects/Web/mamak-mania-2d/.worktrees/task-20261129-08")
CHARS = WT / "assets/sprites/characters"

CREAM1 = (255, 241, 214)  # cream-1 #FFF1D6 — sleeve fabric
CREAM3 = (217, 180, 127)  # cream-3 #D9B47F — fold-line detail

SLEEVE_ROWS = 8   # number of rows in the sleeve cap
ARM_WIDTH   = 10  # outer pixel width of each arm cap

# Per-sheet shoulder offsets (rows from bbox_top where the sleeve zone starts)
SHOULDER_OFFSETS = {
    "ateh_idle_pull.png": 1,  # arms raised: sleeve at top of arm silhouette
    "ateh_throw.png":     8,  # head/towel at top: sleeve below the face (~8 rows down)
    "ateh_cheer.png":     8,  # same as throw
}


def is_warm_skin(r, g, b):
    """True for arm-skin colours: warm/orange/tan, not ink, not already cream."""
    if r < 70:                               # ink / dark → skip
        return False
    if r > 220 and g > 190 and b > 160:     # cream-1/2/3 or near-white → skip
        return False
    return r > 130 and r > b + 50 and g > 50


def fix_frame(pixels, frame_x, frame_w, frame_h, shoulder_offset):
    """Paint cream sleeve caps on one animation frame. Returns pixel count."""
    opaque_rows = {}
    for ry in range(frame_h):
        xs = [cx for cx in range(frame_w) if pixels[frame_x + cx, ry][3] > 0]
        if xs:
            opaque_rows[ry] = (min(xs), max(xs))

    if not opaque_rows:
        return 0

    bbox_top     = min(opaque_rows)
    shoulder_row = bbox_top + shoulder_offset
    fold_row     = shoulder_row + SLEEVE_ROWS - 1

    painted = 0
    for ry in range(shoulder_row, shoulder_row + SLEEVE_ROWS):
        if ry >= frame_h or ry not in opaque_rows:
            continue

        left_col, right_col = opaque_rows[ry]
        row_width = right_col - left_col + 1
        centre    = (left_col + right_col) / 2.0

        # Narrow rows (< 15px) are arm cross-sections: no face present, use small guard.
        guard = 1 if row_width < 15 else 4

        left_cap_end    = min(left_col  + ARM_WIDTH, int(centre) - guard)
        right_cap_start = max(right_col - ARM_WIDTH, int(centre) + guard + 1)

        fill = CREAM3 if ry == fold_row else CREAM1

        for cx in range(left_col, left_cap_end + 1):
            if 0 <= cx < frame_w:
                px = pixels[frame_x + cx, ry]
                if px[3] > 0 and is_warm_skin(px[0], px[1], px[2]):
                    pixels[frame_x + cx, ry] = (*fill, 255)
                    painted += 1

        for cx in range(right_cap_start, right_col + 1):
            if 0 <= cx < frame_w:
                px = pixels[frame_x + cx, ry]
                if px[3] > 0 and is_warm_skin(px[0], px[1], px[2]):
                    pixels[frame_x + cx, ry] = (*fill, 255)
                    painted += 1

    return painted


def process_sheet(png_path, frame_w, frame_h, n_frames, shoulder_offset):
    img = Image.open(png_path).convert("RGBA")
    pixels = img.load()

    per_frame = []
    for fi in range(n_frames):
        n = fix_frame(pixels, fi * frame_w, frame_w, frame_h, shoulder_offset)
        per_frame.append(n)

    max_colors = 0
    for fi in range(n_frames):
        col_start = fi * frame_w
        colors = set()
        for ry in range(frame_h):
            for cx in range(frame_w):
                px = pixels[col_start + cx, ry]
                if px[3] > 0:
                    colors.add(px[:3])
        n_c = len(colors)
        max_colors = max(max_colors, n_c)
        status = "OK" if n_c <= 24 else "OVER!"
        print(f"  F{fi}: {per_frame[fi]} px painted, palette={n_c} {status}")

    img.save(png_path)
    total = sum(per_frame)
    print(f"  → Saved {png_path.name}: {total} px total, max palette {max_colors}")
    return total


def main():
    sheets = ["ateh_idle_pull.png", "ateh_throw.png", "ateh_cheer.png"]

    grand_total = 0
    for name in sheets:
        png = CHARS / name
        jsn = png.with_suffix(".json")
        with open(jsn) as f:
            meta = json.load(f)
        fw  = meta["frameWidth"]
        fh  = meta["frameHeight"]
        img_w, _ = Image.open(png).size
        nf  = img_w // fw
        off = SHOULDER_OFFSETS[name]
        print(f"\n{name}: {nf} frames of {fw}x{fh}, shoulder_offset={off}")
        grand_total += process_sheet(png, fw, fh, nf, off)

    print(f"\nTotal pixels painted across all 3 sheets: {grand_total}")
    print("Run: python scripts/assets/check.py assets/sprites/characters")


if __name__ == "__main__":
    main()
