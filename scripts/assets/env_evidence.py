#!/usr/bin/env python3
"""Evidence for task-20261129-10: composites at 640/794/863, animated GIFs, the layer contact sheet,
the calm-play-volume numbers and the item probe sheet. Everything is written to progress/evidence/task-20261129-10/.

Usage: python scripts/assets/env_evidence.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_composite as comp  # noqa: E402
from pixelart.palette import Palette, srgb_to_oklab  # noqa: E402

REPO = comp.REPO
EV = REPO / "progress" / "evidence" / "task-20261129-10"
PAL = Palette()
ARENA = (112, 752)  # logical x range of the 640 arena
FLOOR_Y = 304


def composites() -> None:
    for scene in comp.SCENES:
        full = comp.render(scene, 0)
        for width, x0 in comp.CROPS.items():
            Image.fromarray(full[:, x0:x0 + width, :3], "RGB").save(EV / f"{scene}-{width}.png", optimize=True)
        frames = []
        for k in range(36):
            frames.append(Image.fromarray(comp.render(scene, t=k / 12)[:, :, :3], "RGB").resize((1728, 720), Image.NEAREST))
        frames[0].save(EV / f"{scene}-863.gif", save_all=True, append_images=frames[1:], duration=[83, 83, 84] * 12,
                       loop=0, optimize=True)
        print("composites", scene)


def contact_sheet() -> None:
    names = sorted(p.stem for p in comp.BG.glob("*.png"))
    tile_w, tile_h = 432, 180
    cols = 4
    layers = [n for n in names if json.loads((comp.BG / f"{n}.json").read_text())["frameWidth"] == 864
              and json.loads((comp.BG / f"{n}.json").read_text())["frames"] == 1]
    overlays = [n for n in names if n not in layers]
    rows = (len(layers) + cols - 1) // cols
    sheet_h = rows * (tile_h + 16) + 16 + 8 + sum(0 for _ in overlays)
    # overlays: one row each, frames at 1x, wrapped to the sheet width
    ov_h = 0
    ov_tiles = []
    for n in overlays:
        meta = json.loads((comp.BG / f"{n}.json").read_text())
        img = Image.open(comp.BG / f"{n}.png").convert("RGBA")
        fw, fh, nf = meta["frameWidth"], meta["frameHeight"], meta["frames"]
        scale = max(1, min(4, 1700 // (fw * min(nf, 4)), 120 // fh))
        shown = min(nf, 4 if fw > 300 else nf)
        ov_tiles.append((n, img, fw, fh, nf, shown, scale))
        ov_h += (fh * scale) * ((shown + 3) // 4 if fw <= 300 else shown) + 20
    sheet_w = cols * tile_w + (cols + 1) * 8
    sheet = Image.new("RGBA", (sheet_w, sheet_h + ov_h + 24), (28, 34, 51, 255))
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(layers):
        im = Image.open(comp.BG / f"{n}.png").convert("RGBA")
        checker = Image.new("RGBA", im.size, (90, 90, 100, 255))
        cd = ImageDraw.Draw(checker)
        for yy in range(0, im.height, 16):
            for xx in range(0, im.width, 16):
                if (xx // 16 + yy // 16) % 2:
                    cd.rectangle([xx, yy, xx + 15, yy + 15], fill=(120, 120, 130, 255))
        checker.alpha_composite(im)
        box = im.getbbox() or (0, 0, 864, 360)
        crop = checker.crop((box[0], box[1], box[2], box[3]))
        k = min(tile_w / crop.width, tile_h / crop.height)
        thumb = Image.new("RGBA", (tile_w, tile_h), (28, 34, 51, 255))
        crop = crop.resize((max(1, int(crop.width * k)), max(1, int(crop.height * k))), Image.NEAREST)
        thumb.alpha_composite(crop, (0, 0))
        x, y = 8 + (i % cols) * (tile_w + 8), 8 + (i // cols) * (tile_h + 16)
        sheet.alpha_composite(thumb, (x, y + 12))
        d.text((x, y), f"{n}  (crop x{box[0]}-{box[2]} y{box[1]}-{box[3]})", fill=(255, 246, 216, 255))
    y = sheet_h
    for n, img, fw, fh, nf, shown, scale in ov_tiles:
        d.text((8, y), f"{n}  ({nf} frames of {fw}x{fh})", fill=(255, 246, 216, 255))
        y += 14
        for f in range(shown):
            fr = img.crop((f * fw, 0, (f + 1) * fw, fh)).resize((fw * scale, fh * scale), Image.NEAREST)
            bg = Image.new("RGBA", fr.size, (58, 63, 115, 255))
            bg.alpha_composite(fr)
            if fw > 300:
                sheet.alpha_composite(bg, (8, y))
                y += fh * scale + 2
            else:
                sheet.alpha_composite(bg, (8 + (f % 4) * (fw * scale + 8), y + (f // 4) * (fh * scale + 4)))
        if fw <= 300:
            y += ((shown + 3) // 4) * (fh * scale + 4)
        y += 6
    sheet = sheet.crop((0, 0, sheet_w, min(sheet.height, y + 8))).convert("RGB")
    sheet.save(EV / "layer-contact-sheet.webp", lossless=True, quality=100, method=6)
    print("contact sheet", sheet.size)


def busyness(rgb: np.ndarray, x0: int, x1: int, y1: int) -> dict:
    """Detail in the play volume: share of pixels whose right or lower neighbour has another colour, and the
    mean number of distinct colours in 16x16 blocks."""
    reg = rgb[:y1, x0:x1].astype(np.int32)
    packed = (reg[..., 0] << 16) | (reg[..., 1] << 8) | reg[..., 2]
    edge = (packed[:, :-1] != packed[:, 1:])[:-1] | (packed[:-1] != packed[1:])[:, :-1]
    blocks = []
    for by in range(0, packed.shape[0] - 15, 16):
        for bx in range(0, packed.shape[1] - 15, 16):
            blocks.append(len(np.unique(packed[by:by + 16, bx:bx + 16])))
    return {"edgeShare": round(float(edge.mean()), 4), "meanColoursPer16x16": round(float(np.mean(blocks)), 2)}


def calm_numbers() -> dict:
    out = {}
    refs = {"mamak": "R05-gameplay-early.desktop.png", "pasar_rain": "R15-gameplay-pasar.desktop.png"}
    for scene in ("mamak", "pasar", "pasar_rain"):
        full = comp.render(scene, 0)[:, :, :3]
        ours = busyness(full, ARENA[0], ARENA[1], FLOOR_Y)
        entry = {"ours": ours}
        if scene in refs:
            ref = np.array(Image.open(REPO / "assets" / "reference" / refs[scene]).convert("RGB"))
            entry["reference"] = {"file": refs[scene], **busyness(ref, 0, 640, FLOOR_Y)}
        out[scene] = entry
    return out


def item_probe() -> dict:
    """Draw plain stand-ins for the six item colours (24x24 discs with an ink outline) on a grid over the
    play volume of each scene, and measure how far each disc's fill is from the background it covers."""
    items = {"roti": "dough-2", "nasi": "leaf-2", "satay": "satay-1", "teh": "teh-2", "bomb": "bomb-2", "golden": "gold-2"}
    result = {}
    for scene in ("mamak", "pasar_rain"):
        full = comp.render(scene, 0)[:, :, :3]
        img = Image.fromarray(full, "RGB")
        d = ImageDraw.Draw(img)
        lab_cache = srgb_to_oklab(full)
        ink = tuple(int(v) for v in PAL.rgb[PAL.names.index("ink-warm")])
        stats = {k: [] for k in items}
        xs = range(ARENA[0] + 28, ARENA[1] - 24, 56)
        ys = range(36, FLOOR_Y - 20, 44)
        for yi, y in enumerate(ys):
            for xi, x in enumerate(xs):
                name = list(items)[(xi + yi) % len(items)]
                col = tuple(int(v) for v in PAL.rgb[PAL.names.index(items[name])])
                patch = lab_cache[y - 12:y + 12, x - 12:x + 12].reshape(-1, 3)
                bg = patch.mean(axis=0)
                fill = srgb_to_oklab(np.array(col, dtype=np.uint8))
                stats[name].append(float(np.linalg.norm(fill - bg)))
                d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=col, outline=ink)
        img.save(EV / f"item-probe-{scene}.png", optimize=True)
        result[scene] = {k: {"minDeltaE": round(min(v), 3), "meanDeltaE": round(float(np.mean(v)), 3),
                             "positionsUnder0.08": int(sum(1 for t in v if t < 0.08)), "positions": len(v)}
                         for k, v in stats.items()}
    return result


def main() -> int:
    EV.mkdir(parents=True, exist_ok=True)
    composites()
    contact_sheet()
    report = {"calmPlayVolume": calm_numbers(), "itemProbe": item_probe()}
    (EV / "env-metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report["calmPlayVolume"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
