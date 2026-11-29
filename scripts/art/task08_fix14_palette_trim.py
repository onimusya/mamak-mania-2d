#!/usr/bin/env python3
"""Fix per-frame palette overflow in ateh_throw after sleeve-paint."""
from PIL import Image
import json, math
from collections import Counter

def color_dist(a, b):
    return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2)

ROOT = 'c:/Projects/Web/mamak-mania-2d/.worktrees/task-20261129-08'
png  = f'{ROOT}/assets/sprites/characters/ateh_throw.png'
jsn  = f'{ROOT}/assets/sprites/characters/ateh_throw.json'

with open(jsn) as f:
    j = json.load(f)
fw, fh = j["frameWidth"], j["frameHeight"]

img = Image.open(png).convert("RGBA")
pix = img.load()

CREAM1 = (255, 241, 214)   # keep this — it's the sleeve colour we just added

for fi in range(fw * 4 // fw):  # 4 frames
    x0 = fi * fw
    counts = Counter()
    for row in range(fh):
        for col in range(fw):
            r, g, b, a = pix[x0 + col, row]
            if a > 128:
                counts[(r, g, b)] += 1

    if len(counts) <= 24:
        print(f"F{fi}: {len(counts)} colors — OK")
        continue

    # Remove the rarest non-cream-1 color; remap it to its nearest neighbor
    ranked = sorted(((c, n) for c, n in counts.items() if c != CREAM1),
                    key=lambda x: x[1])
    to_remove = ranked[0][0]
    remaining = [c for c in counts if c != to_remove]
    nearest   = min(remaining, key=lambda c: color_dist(to_remove, c))
    dist      = color_dist(to_remove, nearest)

    print(f"F{fi}: {len(counts)} colors — removing {to_remove} "
          f"(n={counts[to_remove]}) → {nearest} (n={counts[nearest]}), "
          f"dist={dist:.1f}")

    for row in range(fh):
        for col in range(fw):
            r, g, b, a = pix[x0 + col, row]
            if a > 128 and (r, g, b) == to_remove:
                pix[x0 + col, row] = (nearest[0], nearest[1], nearest[2], a)

img.save(png)
print("Saved.")
