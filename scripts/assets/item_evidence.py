#!/usr/bin/env python3
"""Evidence for task-20261129-09: readability contact sheets, motion strips and sheet overviews.
Usage: python scripts/assets/item_evidence.py [--out progress/evidence/task-20261129-09]
Writes, for the Mamak and Pasar Malam gameplay backgrounds (task 10 composites):
  readability-<scene>-1x{,-grey,-silhouette}.png          640x360, 1 art px = 1 px (desktop-720 logical size)
  readability-<scene>-iphone14{,-grey,-silhouette}.png    794x360 scaled 2.834x (750x340 CSS viewport, DPR 3, fit)
  silhouette-key.txt                                       which item sits where in the silhouette sheets
  motion-grey.png                                          every frame of every item and hazard in greyscale
  items-contact-sheet.png, vfx-contact-sheet.png, icons-contact-sheet.png
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_composite as comp  # noqa: E402
from pixelart.palette import srgb_to_oklab  # noqa: E402
REPO = Path(__file__).resolve().parents[2]
ITEMS = REPO / "assets" / "sprites" / "items"
VFX = REPO / "assets" / "sprites" / "vfx"
BG = REPO / "progress" / "evidence" / "task-20261129-10"
SCENES = {
    "mamak": dict(bg="mamak", items=["item_roti_canai", "item_roti_telur", "item_nasi_lemak", "item_satay", "item_teh_tarik",
                                     "item_golden_roti", "hazard_bomb"]),
    "pasar": dict(bg="pasar", items=["item_apam_balik", "item_keropok_lekor", "item_roti_john", "item_burger_special", "item_cendol",
                                     "item_golden_apam_balik", "hazard_bomb", "hazard_durian", "hazard_cili_padi"]),
}
PHONE_SCALE = min(750 / 794, 340 / 360) * 3  # CSS fit scale times device pixel ratio 3
def load(path: Path) -> tuple[list[np.ndarray], dict]:
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    im = np.array(Image.open(path).convert("RGBA"))
    fw = meta["frameWidth"]
    return [im[:, i * fw : (i + 1) * fw] for i in range(meta["frames"])], meta
def paste(canvas: Image.Image, frame: np.ndarray, centre: tuple[int, int], silhouette: bool = False) -> None:
    img = Image.fromarray(frame, "RGBA")
    if silhouette:
        a = np.array(img)
        a[..., :3] = 0
        img = Image.fromarray(a, "RGBA")
    canvas.alpha_composite(img, (centre[0] - img.width // 2, centre[1] - img.height // 2))
def grey(img: Image.Image) -> Image.Image:
    return img.convert("L").convert("RGBA")
def scene_sheet(scene: str, width: int, mode: str) -> Image.Image:
    spec = SCENES[scene]
    bg = Image.open(BG / f"{spec['bg']}-{width}.png").convert("RGBA")
    if mode == "silhouette":
        canvas = Image.new("RGBA", bg.size, (150, 150, 150, 255))
    elif mode == "grey":
        canvas = grey(bg)
    else:
        canvas = bg.copy()
    n = len(spec["items"])
    margin = 44
    for row, y in enumerate((118, 214)):
        for i, name in enumerate(spec["items"]):
            frames, meta = load(ITEMS / f"{name}.png")
            k = (0 if row == 0 else max(1, meta["frames"] // 3)) % meta["frames"]
            x = margin + int(i * (width - 2 * margin) / (n - 1))
            paste(canvas, frames[k], (x, y), silhouette=(mode == "silhouette"))
    return canvas
def save(img: Image.Image, path: Path) -> None:
    img.convert("RGB").save(path, optimize=True)
    print(f"wrote {path.name} {img.size} {path.stat().st_size // 1024} KB")
def labelled_strip(rows: list[tuple[str, list[np.ndarray]]], zoom: int, grey_mode: bool, bgc=(150, 150, 150)) -> Image.Image:
    label_w = 190
    height = sum(max(f.shape[0] for f in fr) * zoom + 6 for _, fr in rows) + 6
    width = label_w + max(sum(f.shape[1] * zoom + 4 for f in fr) for _, fr in rows) + 6
    sheet = Image.new("RGB", (width, height), (20, 26, 51))
    draw = ImageDraw.Draw(sheet)
    y = 6
    for name, frames in rows:
        h = max(f.shape[0] for f in frames) * zoom
        draw.text((6, y + h // 2 - 5), name, fill=(240, 240, 240))
        x = label_w
        for f in frames:
            cell = Image.new("RGBA", (f.shape[1] * zoom, f.shape[0] * zoom), bgc + (255,))
            im = Image.fromarray(f, "RGBA")
            cell.alpha_composite(im.resize((f.shape[1] * zoom, f.shape[0] * zoom), Image.NEAREST))
            if grey_mode:
                cell = grey(cell)
            sheet.paste(cell.convert("RGB"), (x, y + (h - cell.height) // 2))
            x += cell.width + 4
        y += h + 6
    return sheet
ARENA = (112, 752)
FLOOR_Y = 304
def sprite_probe(out: Path) -> dict:
    """Real sprites (every frame) on a grid over the play volume of each scene, measured against what they cover.
    meanDeltaE: OKLab distance between the sprite mean colour and the mean colour of the 24x24 patch under it.
    pixelShareUnder006: share of sprite pixels within 0.06 OKLab of the background pixel directly under them (worst case)."""
    names = sorted(p.stem for p in ITEMS.glob("item_*.png")) + sorted(p.stem for p in ITEMS.glob("hazard_*.png"))
    result = {}
    for scene in ("mamak", "pasar", "pasar_rain"):
        full = comp.render(scene, 0)[:, :, :3]
        lab = srgb_to_oklab(full)
        xs = list(range(ARENA[0] + 28, ARENA[1] - 24, 56))
        ys = list(range(36, FLOOR_Y - 20, 44))
        stats = {}
        for name in names:
            frames, _ = load(ITEMS / f"{name}.png")
            means, shares = [], []
            for f in frames:
                solid = f[..., 3] > 0
                fl = srgb_to_oklab(f[..., :3])
                h, w = solid.shape
                mean_col = fl[solid].mean(axis=0)
                for y in ys:
                    for x in xs:
                        y0, x0 = y - h // 2, x - w // 2
                        patch = lab[y0 : y0 + h, x0 : x0 + w]
                        means.append(float(np.linalg.norm(mean_col - patch.reshape(-1, 3).mean(axis=0))))
                        d = np.linalg.norm(fl - patch, axis=2)[solid]
                        shares.append(float((d < 0.06).mean()))
            stats[name] = {"minMeanDeltaE": round(min(means), 3), "meanDeltaE": round(float(np.mean(means)), 3),
                           "shareOfCasesUnder0.08": round(float(np.mean([m < 0.08 for m in means])), 3),
                           "worstPixelShareUnder0.06": round(max(shares), 3), "cases": len(means)}
        result[scene] = stats
        # picture: every item at one grid column per item, frame 0, over the scene
        img = Image.fromarray(full, "RGB").convert("RGBA")
        for i, name in enumerate(names):
            frames, _ = load(ITEMS / f"{name}.png")
            for j, y in enumerate(ys):
                paste(img, frames[(j * 2) % len(frames)], (xs[i % len(xs)] + (i // len(xs)) * 28, y))
        img.convert("RGB").save(out / f"sprite-probe-{scene}.png", optimize=True)
    (out / "sprite-probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    worst = min(((s, n, v["minMeanDeltaE"]) for s, d in result.items() for n, v in d.items()), key=lambda r: r[2])
    print("sprite probe: lowest mean colour distance", worst)
    return result
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "progress" / "evidence" / "task-20261129-09")
    args = ap.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    key_lines = []
    for scene in SCENES:
        for mode in ("colour", "grey", "silhouette"):
            suffix = "" if mode == "colour" else f"-{mode}"
            save(scene_sheet(scene, 640, mode), out / f"readability-{scene}-1x{suffix}.png")
            phone = scene_sheet(scene, 794, mode)
            big = phone.resize((round(794 * PHONE_SCALE), round(360 * PHONE_SCALE)), Image.NEAREST)
            save(big, out / f"readability-{scene}-iphone14{suffix}.png")
        key_lines.append(f"{scene}: left to right, top row (frame 0) and bottom row (a third of the way through the loop):")
        key_lines += [f"  {i + 1}. {n}" for i, n in enumerate(SCENES[scene]["items"])]
    (out / "silhouette-key.txt").write_text("\n".join(key_lines) + "\n", encoding="utf-8", newline="\n")
    sprite_probe(out)
    names = sorted(p.stem for p in ITEMS.glob("item_*.png")) + sorted(p.stem for p in ITEMS.glob("hazard_*.png"))
    rows = [(n, load(ITEMS / f"{n}.png")[0]) for n in names]
    save(labelled_strip(rows, 4, True), out / "motion-grey.png")
    save(labelled_strip(rows, 4, False, (92, 74, 134)), out / "items-contact-sheet.png")
    icons = sorted(p.stem for p in ITEMS.glob("icon_*.png"))
    irows = [(n, load(ITEMS / f"{n}.png")[0]) for n in icons]
    flat = [f for _, fr in irows for f in fr]
    sheet = Image.new("RGB", (len(flat) * 16 * 4 + 8, 16 * 4 + 40), (92, 74, 134))
    draw = ImageDraw.Draw(sheet)
    for i, (n, fr) in enumerate(irows):
        cell = Image.fromarray(fr[0], "RGBA").resize((64, 64), Image.NEAREST)
        sheet.paste(cell, (4 + i * 64, 4), cell)
        draw.text((4 + i * 64, 72 + (i % 2) * 12), n.replace("icon_", "")[:10], fill=(255, 255, 255))
    save(sheet, out / "icons-contact-sheet.png")
    vnames = sorted(p.stem for p in VFX.glob("vfx_*.png"))
    vrows = [(n, load(VFX / f"{n}.png")[0]) for n in vnames]
    save(labelled_strip(vrows, 4, False, (92, 74, 134)), out / "vfx-contact-sheet.png")
    return 0
if __name__ == "__main__":
    sys.exit(main())
