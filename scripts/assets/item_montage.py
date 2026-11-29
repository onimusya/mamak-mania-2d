#!/usr/bin/env python3
"""Debug montage: hero PNGs (8x) in a grid. Usage: item_montage.py OUT.png DIR name1 name2 ..."""
import sys
from pathlib import Path
from PIL import Image

out, folder, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
ims = [Image.open(folder / f"hero_{n}.png").convert("RGBA") for n in names]
w, h = max(i.width for i in ims), max(i.height for i in ims)
cols = min(4, len(ims))
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGBA", (cols * w, rows * h), (58, 63, 115, 255))
for k, im in enumerate(ims):
    sheet.alpha_composite(im, ((k % cols) * w, (k // cols) * h))
sheet.convert("RGB").save(out)
