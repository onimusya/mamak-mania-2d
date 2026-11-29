#!/usr/bin/env python3
"""Debug view: sheets stacked at an integer zoom over a dark or mid background.
Usage: sheet_zoom.py OUT.png ZOOM SHEET.png [SHEET.png ...]"""
import sys
from pathlib import Path
from PIL import Image

out, zoom, files = Path(sys.argv[1]), int(sys.argv[2]), [Path(p) for p in sys.argv[3:]]
ims = []
for p in files:
    im = Image.open(p).convert("RGBA")
    bg = Image.new("RGBA", im.size, (92, 74, 134, 255))
    bg.alpha_composite(im)
    ims.append(bg.resize((im.width * zoom, im.height * zoom), Image.NEAREST))
width = max(i.width for i in ims)
height = sum(i.height + 4 for i in ims)
sheet = Image.new("RGB", (width, height), (20, 26, 51))
y = 0
for im in ims:
    sheet.paste(im, (0, y))
    y += im.height + 4
sheet.save(out)
print(sheet.size)
