"""
task08_fix10_sleeve_final.py
Iteration 9: Definitive sleeve fix for Abang Teh.

ROOT CAUSE OF ALL PREVIOUS FAILURES:
- Iterations 4-6: searched for master-palette ARM_SKIN colours; actual skin is wood-1
  (#D9914A) which passes check.py but is not in the skin-a/b/c/d detection set
- Iteration 7: positional sleeve caps at two FIXED column offsets; failed on wide-span
  frames (cheer F3 col span=35px) where the fixed offsets fell in the torso
- Iteration 8: colour-agnostic full-zone scan with NO column limit at or below the collar;
  painted cream over face/neck/torso/arms because cream-2 ≈ skin-a in RGB, erasing
  nearly all visible skin tone

STRATEGY (reviewer-specified):
1. Original PNGs are already restored from git commit 18dac8e (pre-sleeve-fix state,
   with proper wood-1 skin tone throughout).
2. For each frame, detect shoulder_row = bbox_top + int(bbox_height * 0.30) which
   positions the sleeve zone in the upper-arm area, below the head/towel.
3. SLEEVE ZONE = shoulder_row to shoulder_row + 11 (12 rows)
4. Per row in sleeve zone: find opaque span, compute center.
   - LEFT CAP:  left_x  to min(left_x  + SLEEVE_WIDTH, center - CENTER_GUARD)
   - RIGHT CAP: max(right_x - SLEEVE_WIDTH, center + CENTER_GUARD) to right_x
   - Only paint opaque pixels that are NOT already ink-dark.
   - Paint colour: cream-1 (#FFF1D6) — ALREADY in every frame's palette.
5. Fold line: at shoulder_row + 10, paint cream-3 (#D9B47F) on the left and right cap
   columns to mark the rolled-cuff edge.
6. Ink outline: paint ink-warm (#2B1B17) at the bottom edge of each cap (shoulder_row+11)
   as a visible cuff boundary.

This creates: cream-1 sleeve caps on the outer left and right arm columns, with the
centre torso/chest column untouched (keeps original warm wood-1 skin), and the forearm
below the sleeve zone keeping original warm skin — exactly the rolled-sleeve visual.

CREAM-1 vs WOOD-1 contrast:
  cream-1 #FFF1D6: R=255, G=241, B=214  (very light off-white)
  wood-1  #D9914A: R=217, G=145, B=74   (warm orange-brown)
  Delta: R=38, G=96, B=140 — very clearly visible contrast!
"""
from pathlib import Path
from PIL import Image

WT = Path("c:/Projects/Web/mamak-mania-2d/.worktrees/task-20261129-08")
CHARS = WT / "assets/sprites/characters"

# Sleeve paint colours (all already in every ateh frame's palette)
CREAM1 = (255, 241, 214)   # cream-1 #FFF1D6 — sleeve fabric
CREAM3 = (217, 180, 127)   # cream-3 #D9B47F — fold-line detail
INK    = (43,  27,  23)    # ink-warm #2B1B17 — cuff outline

SLEEVE_WIDTH  = 11   # px: width of each sleeve cap (left and right)
CENTER_GUARD  = 3    # px: minimum gap from centre on each side (protects torso centre)
SLEEVE_DEPTH  = 11   # rows: how many rows the sleeve cap spans
FOLD_OFFSET   = 10   # row offset from shoulder_row for the fold line
CUFF_OFFSET   = 11   # row offset from shoulder_row for the ink cuff line


def is_ink_dark(px):
    r, g, b = px[:3]
    return r < 70 and g < 65 and b < 80


def fix_frame(pixels, frame_x_offset, frame_w, frame_h):
    """Paint rolled-sleeve caps on one animation frame."""
    # 1. Find bounding box
    opaque = [(cx, ry) for cy in range(frame_h)
              for cx in range(frame_w)
              if (ry := cy) >= 0 and pixels[frame_x_offset + cx, ry][3] > 0]
    if not opaque:
        return 0

    xs = [cx for cx, _ in opaque]
    ys = [ry for _, ry in opaque]
    bbox_top  = min(ys)
    bbox_bot  = max(ys)
    bbox_left = min(xs)
    bbox_right = max(xs)
    bbox_height = bbox_bot - bbox_top + 1

    # 2. Shoulder row: 30% of bbox height from top
    shoulder_row = bbox_top + max(8, int(bbox_height * 0.30))
    shoulder_row = min(shoulder_row, bbox_bot - SLEEVE_DEPTH - 2)  # safety margin

    painted = 0

    # 3. Paint sleeve zone
    for ry in range(shoulder_row, shoulder_row + SLEEVE_DEPTH):
        if ry >= frame_h:
            break

        # Find opaque span on this row
        row_xs = [cx for cx in range(frame_w)
                  if pixels[frame_x_offset + cx, ry][3] > 0]
        if not row_xs:
            continue

        row_left  = min(row_xs)
        row_right = max(row_xs)
        centre    = (row_left + row_right) / 2

        # LEFT cap boundary
        left_cap_start = row_left
        left_cap_end   = min(row_left + SLEEVE_WIDTH, int(centre) - CENTER_GUARD)

        # RIGHT cap boundary
        right_cap_start = max(row_right - SLEEVE_WIDTH, int(centre) + CENTER_GUARD + 1)
        right_cap_end   = row_right

        # Fold line row: use cream-3 instead of cream-1
        fill_color = CREAM3 if ry == shoulder_row + FOLD_OFFSET else CREAM1

        # Cuff outline row: use ink
        if ry == shoulder_row + CUFF_OFFSET:
            for cx in range(left_cap_start, left_cap_end + 1):
                if 0 <= cx < frame_w:
                    cur = pixels[frame_x_offset + cx, ry]
                    if cur[3] > 0 and not is_ink_dark(cur):
                        pixels[frame_x_offset + cx, ry] = (*INK, 255)
                        painted += 1
            for cx in range(right_cap_start, right_cap_end + 1):
                if 0 <= cx < frame_w:
                    cur = pixels[frame_x_offset + cx, ry]
                    if cur[3] > 0 and not is_ink_dark(cur):
                        pixels[frame_x_offset + cx, ry] = (*INK, 255)
                        painted += 1
            continue

        # Normal sleeve zone row
        for cx in range(left_cap_start, left_cap_end + 1):
            if 0 <= cx < frame_w:
                cur = pixels[frame_x_offset + cx, ry]
                if cur[3] > 0 and not is_ink_dark(cur):
                    pixels[frame_x_offset + cx, ry] = (*fill_color, 255)
                    painted += 1

        for cx in range(right_cap_start, right_cap_end + 1):
            if 0 <= cx < frame_w:
                cur = pixels[frame_x_offset + cx, ry]
                if cur[3] > 0 and not is_ink_dark(cur):
                    pixels[frame_x_offset + cx, ry] = (*fill_color, 255)
                    painted += 1

    return painted


def process_sheet(png_path, frame_w, frame_h, n_frames):
    img = Image.open(png_path).convert("RGBA")
    pixels = img.load()

    total_painted = 0
    per_frame = []

    for fi in range(n_frames):
        col_start = fi * frame_w
        n = fix_frame(pixels, col_start, frame_w, frame_h)
        total_painted += n
        per_frame.append(n)
        print(f"  Frame {fi}: {n} px painted")

    # Verify palette size per frame
    max_palette = 0
    for fi in range(n_frames):
        col_start = fi * frame_w
        colors = set()
        for ry in range(frame_h):
            for cx in range(frame_w):
                p = pixels[col_start + cx, ry]
                if p[3] > 0:
                    colors.add(p[:3])
        max_palette = max(max_palette, len(colors))
        if len(colors) > 24:
            print(f"  WARNING: Frame {fi} palette = {len(colors)} colours (exceeds 24!)")
        else:
            print(f"  Frame {fi} palette: {len(colors)} colours")

    img.save(png_path)
    print(f"  → Saved {png_path.name}: {total_painted} px total, max palette {max_palette}")
    return total_painted, max_palette


def main():
    sheets = [
        ("ateh_idle_pull.png", 48, 64, 8),
        ("ateh_throw.png",     48, 64, 4),
        ("ateh_cheer.png",     48, 64, 4),
    ]

    total = 0
    for name, fw, fh, nf in sheets:
        path = CHARS / name
        print(f"\nProcessing {name}:")
        t, _ = process_sheet(path, fw, fh, nf)
        total += t

    print(f"\nTotal pixels painted: {total}")
    print("Done. Run: python scripts/assets/check.py assets/sprites/characters")


if __name__ == "__main__":
    main()
