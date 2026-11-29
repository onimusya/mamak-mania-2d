#!/usr/bin/env python3
"""Render a sheet as zoomed, labelled frame rows for a critic (a GIF may show a vision model only one frame).
Every frame is drawn at --zoom (default 6) nearest neighbour on night-3 and on a checkerboard, at most 4 frames
per row, with the frame number and the feet baseline (the lowest opaque row of the sheet) as a red line.
Optionally a reference crop is placed on the left at the same pixel scale (--ref image --ref-box x0,y0,x1,y1
--ref-scale N: how many reference pixels are one game pixel, so Ali 100 px tall in R05 and 56 px here is 1.8).
Usage:
  python scripts/assets/review_strip.py assets/sprites/characters/ali_run.png --out review/ali_run.webp
  python scripts/assets/review_strip.py ali_run.png --out x.webp --ref assets/reference/R05.desktop.png \
      --ref-box 323,217,417,317 --ref-scale 1.8
Output is WebP, at most 1.5 MB (quality is lowered until it fits). Needs Pillow and numpy.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

NIGHT3 = (0x3A, 0x3F, 0x73, 255)
MAX_BYTES = 1_500_000
PER_ROW = 4


def load_sheet(path: Path) -> tuple[Image.Image, dict]:
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    return Image.open(path).convert("RGBA"), meta


def checker(w: int, h: int, cell: int = 12) -> Image.Image:
    yy, xx = np.indices((h, w))
    m = ((yy // cell) + (xx // cell)) % 2 == 0
    arr = np.where(m[..., None], np.array([200, 200, 200, 255]), np.array([150, 150, 150, 255])).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def baseline_row(sheet: Image.Image) -> int:
    alpha = np.asarray(sheet)[..., 3]
    rows = np.where(alpha.any(axis=1))[0]
    return int(rows.max()) if len(rows) else 0


def render(sheet: Image.Image, meta: dict, zoom: int = 6, ref: Image.Image | None = None,
           ref_scale: float = 1.0) -> Image.Image:
    fw, fh, n = meta["frameWidth"], meta["frameHeight"], meta["frames"]
    base = baseline_row(sheet)
    rows = [(i, min(i + PER_ROW, n)) for i in range(0, n, PER_ROW)]
    cw, ch = fw * zoom, fh * zoom
    label_h = 16
    ref_w = 0
    ref_img = None
    if ref is not None:
        scale = zoom / ref_scale
        ref_img = ref.convert("RGBA").resize((max(1, int(ref.width * scale)), max(1, int(ref.height * scale))),
                                              Image.NEAREST)
        ref_w = ref_img.width + 8
    row_w = PER_ROW * (cw * 2 + 4) + 4
    total_h = len(rows) * (ch + label_h + 4) + 4
    out = Image.new("RGBA", (ref_w + row_w, max(total_h, ref_img.height + 8 if ref_img else 0)), (30, 30, 30, 255))
    d = ImageDraw.Draw(out)
    if ref_img is not None:
        out.paste(ref_img, (4, 4))
        d.text((4, out.height - 12), "reference", fill=(255, 255, 255, 255))
    for r, (a, b) in enumerate(rows):
        y = 4 + r * (ch + label_h + 4)
        for i in range(a, b):
            x = ref_w + 4 + (i - a) * (cw * 2 + 4)
            frame = sheet.crop((i * fw, 0, (i + 1) * fw, fh)).resize((cw, ch), Image.NEAREST)
            for k, bg in enumerate((Image.new("RGBA", (cw, ch), NIGHT3), checker(cw, ch))):
                tile = bg.copy()
                tile.alpha_composite(frame)
                ImageDraw.Draw(tile).line([(0, (base + 1) * zoom), (cw, (base + 1) * zoom)], fill=(255, 40, 40, 255))
                out.paste(tile, (x + k * cw, y + label_h))
            squash = " squash" if i in meta.get("squashFrames", []) else ""
            d.text((x, y + 2), f"frame {i}{squash}", fill=(255, 255, 255, 255))
    return out


def save_webp(img: Image.Image, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    for q in (90, 80, 70, 55, 40):
        img.convert("RGB").save(path, "WEBP", quality=q)
        if path.stat().st_size <= MAX_BYTES:
            break
    return path.stat().st_size


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sheet", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--zoom", type=int, default=6)
    ap.add_argument("--ref", type=Path)
    ap.add_argument("--ref-box", help="x0,y0,x1,y1 crop of the reference image")
    ap.add_argument("--ref-scale", type=float, default=1.0)
    a = ap.parse_args(argv)
    try:
        sheet, meta = load_sheet(a.sheet)
        ref = None
        if a.ref:
            ref = Image.open(a.ref).convert("RGBA")
            if a.ref_box:
                ref = ref.crop(tuple(int(v) for v in a.ref_box.split(",")))
        size = save_webp(render(sheet, meta, a.zoom, ref, a.ref_scale), a.out)
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {a.out} ({size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
