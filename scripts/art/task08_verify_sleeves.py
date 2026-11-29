"""
Verify the sleeve caps on the 6 reviewer-sampled frames:
  ateh_throw F0/F2, ateh_cheer F0/F3, ateh_idle_pull F0/F4

For each frame:
  1. Find the shoulder row (30% of bbox height)
  2. Count cream-1 pixels in the sleeve zone (shoulder_row to shoulder_row+11)
     split by left side vs right side
  3. Count wood-1-like (warm brown skin) pixels in the lower zone (shoulder_row+12 to bbox_bot)
     so we can confirm skin IS still present below the sleeve cap
  4. Print a mini pixel map of the sleeve zone (dots=ink, C=cream, s=skin, .=other)

Pass criterion (reviewer spec): visible cream-1 sleeve cap on LEFT and/or RIGHT outer
arm columns with original warm-brown skin below.
"""
from PIL import Image
from pathlib import Path

WT = Path("c:/Projects/Web/mamak-mania-2d/.worktrees/task-20261129-08")
CHARS = WT / "assets/sprites/characters"

CREAM1 = (255, 241, 214)
CREAM3 = (217, 180, 127)
INK    = (43, 27, 23)

def is_ink(px):
    r, g, b = px[:3]
    return r < 70 and g < 65 and b < 80

def is_warm_skin(px):
    """Wood-1 and similar warm-brown skin tones the AI used."""
    r, g, b = px[:3]
    # wood-1 #D9914A and relatives: warm orange-brown
    return 150 < r < 240 and 90 < g < 175 and 40 < b < 120

def analyze_frame(png_path, frame_index, frame_w, frame_h):
    img = Image.open(png_path).convert("RGBA")
    px = img.load()
    col_start = frame_index * frame_w

    # Bbox
    opaque = [(cx, ry) for ry in range(frame_h)
              for cx in range(frame_w) if px[col_start + cx, ry][3] > 0]
    if not opaque:
        return "EMPTY"

    bbox_top  = min(ry for _, ry in opaque)
    bbox_bot  = max(ry for _, ry in opaque)
    h         = bbox_bot - bbox_top + 1
    shoulder_row = bbox_top + max(8, int(h * 0.30))

    # Count cream in sleeve zone (rows shoulder_row to shoulder_row+11)
    sleeve_cream_left  = 0
    sleeve_cream_right = 0
    sleeve_total_cream = 0

    # Mini pixel map (up to 12 rows)
    pixel_map_rows = []
    for ry in range(shoulder_row, shoulder_row + 12):
        if ry >= frame_h:
            break
        row_xs = [cx for cx in range(frame_w) if px[col_start + cx, ry][3] > 0]
        if not row_xs:
            pixel_map_rows.append(f"  row {ry:2d}: (empty)")
            continue
        center  = (min(row_xs) + max(row_xs)) / 2
        row_map = []
        for cx in range(min(row_xs), max(row_xs) + 1):
            p = px[col_start + cx, ry]
            if p[3] == 0:
                row_map.append(" ")
            elif is_ink(p):
                row_map.append("#")
            elif p[:3] in (CREAM1, CREAM3):
                row_map.append("C")
                sleeve_total_cream += 1
                if cx < center:
                    sleeve_cream_left  += 1
                else:
                    sleeve_cream_right += 1
            elif is_warm_skin(p):
                row_map.append("s")
            else:
                row_map.append(".")
        pixel_map_rows.append(f"  row {ry:2d} (x{min(row_xs):2d}): {''.join(row_map)}")

    # Count skin in lower zone (rows shoulder_row+12 to bbox_bot)
    lower_skin = 0
    lower_total = 0
    for ry in range(shoulder_row + 12, bbox_bot + 1):
        for cx in range(frame_w):
            p = px[col_start + cx, ry]
            if p[3] > 0:
                lower_total += 1
                if is_warm_skin(p):
                    lower_skin += 1

    result = {
        "shoulder_row": shoulder_row,
        "sleeve_cream_left":  sleeve_cream_left,
        "sleeve_cream_right": sleeve_cream_right,
        "sleeve_total_cream": sleeve_total_cream,
        "lower_skin":  lower_skin,
        "lower_total": lower_total,
        "pixel_map":   pixel_map_rows,
    }
    return result


samples = [
    ("ateh_throw.png",     0, 48, 64, "throw F0 (extended arm)"),
    ("ateh_throw.png",     2, 48, 64, "throw F2 (wind-up)"),
    ("ateh_cheer.png",     0, 48, 64, "cheer F0"),
    ("ateh_cheer.png",     3, 48, 64, "cheer F3 (arms raised)"),
    ("ateh_idle_pull.png", 0, 48, 64, "idle_pull F0"),
    ("ateh_idle_pull.png", 4, 48, 64, "idle_pull F4"),
]

print("=== Sleeve verification: 6 reviewer-sampled frames ===\n")
all_pass = True
for name, fi, fw, fh, label in samples:
    r = analyze_frame(CHARS / name, fi, fw, fh)
    has_left  = r["sleeve_cream_left"]  >= 5
    has_right = r["sleeve_cream_right"] >= 5
    has_skin  = r["lower_skin"] >= 10
    ok = (has_left or has_right) and has_skin
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False

    print(f"[{status}] {label}")
    print(f"  shoulder_row={r['shoulder_row']}")
    print(f"  Sleeve cream: total={r['sleeve_total_cream']}  LEFT={r['sleeve_cream_left']}  RIGHT={r['sleeve_cream_right']}")
    print(f"  Lower skin:  {r['lower_skin']}/{r['lower_total']} px ({100*r['lower_skin']/(r['lower_total'] or 1):.0f}%)")
    print("  Pixel map (# ink, C cream-1, s skin, . other):")
    for line in r["pixel_map"]:
        print(line)
    print()

print("=== Summary ===")
print(f"All 6 frames pass: {all_pass}")
