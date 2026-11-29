#!/usr/bin/env python3
"""Shuffled silhouette-only test sheet for the 15 items and hazards (task-20261129-09 acceptance criterion).
Usage: python scripts/assets/item_blind.py [--seed N] [--out DIR]
Writes DIR/silhouette-blind-<seed>.png (numbered cells, two frames of each sprite as black shapes, no labels) and
DIR/silhouette-blind-<seed>-key.json (cell number -> sheet name). Give the picture to a fresh reader and keep the key sealed
until the guesses are written down."""
from __future__ import annotations
import argparse
import json
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
REPO = Path(__file__).resolve().parents[2]
ITEMS = REPO / "assets" / "sprites" / "items"
SCALE, CELL_W, CELL_H = 6, 420, 200
def frames_of(name: str) -> list[np.ndarray]:
    meta = json.loads((ITEMS / f"{name}.json").read_text(encoding="utf-8"))
    rgba = np.asarray(Image.open(ITEMS / f"{name}.png").convert("RGBA"))
    fw, n = meta["frameWidth"], meta["frames"]
    return [rgba[:, i * fw : (i + 1) * fw] for i in range(n)]
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=REPO / "progress" / "evidence" / "task-20261129-09")
    args = ap.parse_args()
    names = sorted(p.stem for p in ITEMS.glob("*.png") if p.stem.startswith(("item_", "hazard_")))
    random.Random(args.seed).shuffle(names)
    sheet = Image.new("RGB", (CELL_W * 5, CELL_H * 3), (245, 245, 240))
    draw = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        cx, cy = (i % 5) * CELL_W, (i // 5) * CELL_H
        draw.text((cx + 6, cy + 4), str(i + 1), fill=(0, 0, 0))
        frames = frames_of(name)
        for slot, k in enumerate((0, len(frames) // 3 + 1 if len(frames) > 3 else 1)):
            f = frames[k % len(frames)]
            mask = (f[..., 3] > 0).astype(np.uint8) * 255
            img = Image.fromarray(255 - mask, "L").resize((f.shape[1] * SCALE, f.shape[0] * SCALE), Image.NEAREST)
            sheet.paste(img.convert("RGB"), (cx + 10 + slot * (CELL_W // 2), cy + 20))
    args.out.mkdir(parents=True, exist_ok=True)
    png = args.out / f"silhouette-blind-{args.seed}.png"
    sheet.save(png, optimize=True)
    (args.out / f"silhouette-blind-{args.seed}-key.json").write_text(
        json.dumps({str(i + 1): n for i, n in enumerate(names)}, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {png.name}")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
