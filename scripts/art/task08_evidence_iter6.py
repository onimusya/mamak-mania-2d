#!/usr/bin/env python3
"""Generate shoulder-region zoom crops for iteration 6 evidence.

For each of the 3 Abang Teh sheets, produce:
  - A full 10x nearest-neighbour zoom strip of all frames (arm zone only)
  - A 15x shoulder crop of key frames (the ones the critic checked in rounds 4/5)

Output: progress/evidence/task-20261129-08/iter6/
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "assets" / "sprites" / "characters"
OUT_DIR = ROOT / "progress" / "evidence" / "task-20261129-08" / "iter6"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Which frames to highlight per sheet (the ones the critic checked)
KEY_FRAMES = {
    "ateh_idle_pull": [0, 4],
    "ateh_throw":     [0, 2],
    "ateh_cheer":     [0, 3],
}

ZOOM = 12   # for shoulder crops
STRIP_ZOOM = 8   # for full frame strips


def make_shoulder_crop(arr: np.ndarray, fw: int, fh: int, fi: int,
                       stem: str, zoom: int, out_dir: Path) -> None:
    x0 = fi * fw
    frame = arr[:fh, x0:x0 + fw]

    # Find char_top
    opaque_rows = np.where((frame[:, :, 3] > 0).any(axis=1))[0]
    if len(opaque_rows) == 0:
        return
    char_top = int(opaque_rows[0])

    # Shoulder zone: char_top+15 to char_top+65 (covers the arm area)
    zone_top = max(0, char_top + 15)
    zone_bot = min(fh, char_top + 70)
    zone_h   = zone_bot - zone_top

    if zone_h <= 0:
        return

    region = arr[zone_top:zone_bot, x0:x0 + fw]
    img = Image.fromarray(region)
    zoomed = img.resize((fw * zoom, zone_h * zoom), Image.NEAREST)

    # Add a white border and label
    bordered = Image.new("RGB", (fw * zoom + 4, zone_h * zoom + 20), (255, 255, 255))
    bordered.paste(zoomed.convert("RGB"), (2, 2))
    draw = ImageDraw.Draw(bordered)
    draw.text((4, zone_h * zoom + 4),
              f"{stem} F{fi} (zone row {zone_top}-{zone_bot})",
              fill=(0, 0, 0))

    out_path = out_dir / f"{stem}_f{fi}_shoulder_z{zoom}.png"
    bordered.save(out_path)
    print(f"  -> {out_path.name}")


def make_full_strip(arr: np.ndarray, fw: int, fh: int, nf: int,
                    stem: str, zoom: int, out_dir: Path) -> None:
    # Show rows around the arm zone only (char_top+20 to +70)
    x0 = 0
    opaque = np.where((arr[:fh, 0:fw, 3] > 0).any(axis=1))[0]
    char_top = int(opaque[0]) if len(opaque) else 0
    zone_start = max(0, char_top + 20)
    zone_end   = min(fh, char_top + 72)
    zone_h     = zone_end - zone_start

    strip_w = nf * fw * zoom
    strip_h = zone_h * zoom
    strip = Image.new("RGB", (strip_w, strip_h + 20), (255, 255, 255))

    for fi in range(nf):
        cx = fi * fw
        region = arr[zone_start:zone_end, cx:cx + fw]
        region_img = Image.fromarray(region)
        region_z = region_img.resize((fw * zoom, zone_h * zoom), Image.NEAREST).convert("RGB")
        strip.paste(region_z, (fi * fw * zoom, 0))

    draw = ImageDraw.Draw(strip)
    for fi in range(nf):
        draw.text((fi * fw * zoom + 2, zone_h * zoom + 2),
                  f"F{fi}", fill=(0, 0, 0))

    out_path = out_dir / f"{stem}_arm_strip_z{zoom}.png"
    strip.save(out_path)
    print(f"  -> {out_path.name}")


def process(stem: str) -> None:
    png = CHARS_DIR / f"{stem}.png"
    jpath = png.with_suffix(".json")
    meta = json.loads(jpath.read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]

    print(f"\n{stem} ({nf} frames {fw}x{fh}):")
    make_full_strip(arr, fw, fh, nf, stem, STRIP_ZOOM, OUT_DIR)
    for fi in KEY_FRAMES.get(stem, []):
        if fi < nf:
            make_shoulder_crop(arr, fw, fh, fi, stem, ZOOM, OUT_DIR)


def main() -> None:
    for stem in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        process(stem)
    print(f"\nAll evidence written to {OUT_DIR}")


if __name__ == "__main__":
    main()
