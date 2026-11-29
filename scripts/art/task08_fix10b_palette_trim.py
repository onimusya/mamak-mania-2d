"""
Fix ateh_cheer frame 2: 25 colours -> 24.
Check which new colour was added beyond 24, then remap the least-used new colour
to its closest existing colour in the frame.

Also produce diagnostic zoomed strips for all 16 frames so they can be verified.
"""
from pathlib import Path
from PIL import Image
from collections import Counter
import struct, zlib, math

WT = Path("c:/Projects/Web/mamak-mania-2d/.worktrees/task-20261129-08")
CHARS = WT / "assets/sprites/characters"
OUT   = WT / "progress/evidence/task-20261129-08/iter9"
OUT.mkdir(parents=True, exist_ok=True)


# ── 1. Identify and fix the 25-colour frame ──────────────────────────────────

def palette_of_frame(pixels, col_start, fw, fh):
    c = Counter()
    for ry in range(fh):
        for cx in range(fw):
            p = pixels[col_start + cx, ry]
            if p[3] > 0:
                c[p[:3]] += 1
    return c

def rgb_dist(a, b):
    return math.sqrt(sum((a[i]-b[i])**2 for i in range(3)))


def fix_palette_overflow(png_path, frame_index, frame_w, frame_h, target=24):
    img = Image.open(png_path).convert("RGBA")
    px  = img.load()
    col_start = frame_index * frame_w

    pal = palette_of_frame(px, col_start, frame_w, frame_h)
    n   = len(pal)
    if n <= target:
        print(f"  Frame {frame_index}: {n} colours — OK")
        return img

    print(f"  Frame {frame_index}: {n} colours — trimming to {target}")
    # Sort by frequency ascending; drop least-used colours
    sorted_colours = sorted(pal.items(), key=lambda kv: kv[1])
    to_keep = {c for c, _ in sorted(pal.items(), key=lambda kv: -kv[1])[:target]}

    # Remap the dropped colours to nearest kept colour
    remap = {}
    for colour, _ in sorted_colours:
        if colour not in to_keep:
            nearest = min(to_keep, key=lambda k: rgb_dist(colour, k))
            remap[colour] = nearest
            print(f"    Remap #{colour[0]:02x}{colour[1]:02x}{colour[2]:02x} "
                  f"-> #{nearest[0]:02x}{nearest[1]:02x}{nearest[2]:02x} "
                  f"(dist {rgb_dist(colour, nearest):.1f}, "
                  f"{pal[colour]} px affected)")

    for ry in range(frame_h):
        for cx in range(frame_w):
            p = px[col_start + cx, ry]
            if p[3] > 0 and p[:3] in remap:
                px[col_start + cx, ry] = (*remap[p[:3]], 255)

    # Verify
    pal2 = palette_of_frame(px, col_start, frame_w, frame_h)
    print(f"  After trim: {len(pal2)} colours")
    img.save(png_path)
    return img


print("=== Fixing ateh_cheer frame 2 palette overflow ===")
fix_palette_overflow(CHARS / "ateh_cheer.png", 2, 48, 64)


# ── 2. Generate zoomed evidence strips for all 3 sheets ──────────────────────

def zoom_nn(img_region, factor):
    """Nearest-neighbour upscale."""
    w, h = img_region.size
    out  = Image.new("RGBA", (w * factor, h * factor))
    for y in range(h):
        for x in range(w):
            c = img_region.getpixel((x, y))
            for dy in range(factor):
                for dx in range(factor):
                    out.putpixel((x*factor + dx, y*factor + dy), c)
    return out


def make_strip(png_path, frame_w, frame_h, n_frames, zoom=10, label=""):
    img = Image.open(png_path).convert("RGBA")
    # Full-body strip (frames side by side)
    strip_w = frame_w * n_frames * zoom
    strip_h = frame_h * zoom
    strip   = Image.new("RGBA", (strip_w, strip_h), (30, 30, 30, 255))
    for fi in range(n_frames):
        col = fi * frame_w
        region = img.crop((col, 0, col + frame_w, frame_h))
        z = zoom_nn(region, zoom)
        strip.paste(z, (fi * frame_w * zoom, 0), z)
    out_path = OUT / f"{png_path.stem}_full_z{zoom}.png"
    strip.save(out_path)
    print(f"  Saved {out_path.name}")

    # Upper-body strip (top half only, higher zoom)
    zoom2    = 14
    half_h   = frame_h // 2
    strip2_w = frame_w * n_frames * zoom2
    strip2_h = half_h * zoom2
    strip2   = Image.new("RGBA", (strip2_w, strip2_h), (30, 30, 30, 255))
    for fi in range(n_frames):
        col = fi * frame_w
        region = img.crop((col, 0, col + frame_w, half_h))
        z = zoom_nn(region, zoom2)
        strip2.paste(z, (fi * frame_w * zoom2, 0), z)
    out_path2 = OUT / f"{png_path.stem}_upper_z{zoom2}.png"
    strip2.save(out_path2)
    print(f"  Saved {out_path2.name}")


print("\n=== Generating evidence strips ===")
sheets = [
    ("ateh_idle_pull.png", 48, 64, 8),
    ("ateh_throw.png",     48, 64, 4),
    ("ateh_cheer.png",     48, 64, 4),
]
for name, fw, fh, nf in sheets:
    print(f"\n{name}:")
    make_strip(CHARS / name, fw, fh, nf, zoom=10)


# ── 3. Final palette check ────────────────────────────────────────────────────

print("\n=== Final palette check (all 3 sheets) ===")
for name, fw, fh, nf in sheets:
    img = Image.open(CHARS / name).convert("RGBA")
    px  = img.load()
    all_ok = True
    for fi in range(nf):
        col_start = fi * fw
        pal = palette_of_frame(px, col_start, fw, fh)
        ok  = len(pal) <= 24
        if not ok:
            all_ok = False
            print(f"  {name} frame {fi}: {len(pal)} colours — FAIL")
        else:
            print(f"  {name} frame {fi}: {len(pal)} colours — OK")

print("\nDone. Run check.py to verify all 9 checks pass.")
