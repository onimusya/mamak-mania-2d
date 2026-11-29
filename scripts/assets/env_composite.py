#!/usr/bin/env python3
"""Composite the environment layers the way the game stacks them (task-20261129-10 evidence).

Usage: python scripts/assets/env_composite.py [--scene mamak|title|pasar|pasar_rain|all] [--frame N] [--out DIR] [--scale S]
Writes <scene>-<width>.png for the logical widths 640 (arena only, x 112..752), 794 (x 35..829) and 863 (x 0..863),
each 360 px high. Animated overlays use frame N (modulo their frame count). Nothing here changes the assets.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
BG = REPO / "assets" / "backgrounds"
W, H = 864, 360
CROPS = {640: 112, 794: 35, 863: 0}

# (sheet, [extra placements]) ; placements default to the sheet JSON's own
SCENES: dict[str, dict] = {
    "mamak": {
        "layers": ["bg_mamak_ceiling", "bg_mamak_wall", "bg_mamak_counter", "bg_mamak_dining", "bg_mamak_floor",
                   "bg_mamak_side_left", "bg_mamak_side_right"],
        "overlays": [("bg_mamak_lights", None), ("bg_mamak_tubes", None), ("bg_mamak_fan", None),
                     ("bg_mamak_tv", None), ("bg_steam", [{"x": 308, "y": 111}, {"x": 357, "y": 111}]),
                     ("bg_mamak_clock_hands", None)],
        "front": ["bg_mamak_foreground"],
    },
    "pasar": {
        "layers": ["bg_pasar_sky", "bg_pasar_facades", "bg_pasar_stalls", "bg_pasar_crowd_back", "bg_pasar_crowd_mid",
                   "bg_pasar_crowd_front", "bg_pasar_road"],
        "overlays": [("bg_pasar_bulbs", None), ("bg_steam", [{"x": 346, "y": 90}])],
    },
    "pasar_rain": {
        "layers": ["bg_pasar_sky", "bg_pasar_facades", "bg_pasar_stalls", "bg_pasar_crowd_back", "bg_pasar_crowd_mid",
                   "bg_pasar_crowd_front", "bg_pasar_road"],
        "overlays": [("bg_pasar_bulbs", None), ("bg_steam", [{"x": 346, "y": 90}]), ("bg_pasar_puddles", None),
                     ("bg_pasar_drips", None), ("bg_pasar_rain", None)],
    },
    "title": {
        "layers": ["bg_title_sky", "bg_title_storefront"],
        "overlays": [("bg_title_stars", None), ("bg_title_lights", None)],
    },
}


def load(name: str) -> tuple[np.ndarray, dict | None]:
    png = np.array(Image.open(BG / f"{name}.png").convert("RGBA"))
    js = BG / f"{name}.json"
    return png, (json.loads(js.read_text(encoding="utf-8")) if js.exists() else None)


def paste(canvas: np.ndarray, sprite: np.ndarray, x: int, y: int) -> None:
    h, w = sprite.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    part = sprite[y0 - y:y1 - y, x0 - x:x1 - x]
    solid = part[..., 3] > 0
    canvas[y0:y1, x0:x1][solid] = part[solid]


def render(scene: str, frame: int = 0, t: float | None = None) -> np.ndarray:
    cfg = SCENES[scene]
    canvas = np.zeros((H, W, 4), dtype=np.uint8)
    canvas[..., 3] = 255
    for name in cfg["layers"]:
        png, meta = load(name)
        paste(canvas, png, 0, 0)
    for name, placements in cfg["overlays"]:
        png, meta = load(name)
        n, fw = meta["frames"], meta["frameWidth"]
        f = (frame % n) if t is None else int(t * meta["fps"]) % n
        sprite = png[:, f * fw:(f + 1) * fw]
        for p in placements or meta["placements"]:
            paste(canvas, sprite, p["x"], p["y"])
    for name in cfg.get("front", []):
        png, _ = load(name)
        paste(canvas, png, 0, 0)
    return canvas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="all")
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--out", type=Path, default=REPO / "progress" / "evidence" / "task-20261129-10")
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--gif", action="store_true", help="also write <scene>-863.gif (3 s of animation at 12 fps, every overlay at its own fps)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for scene in (list(SCENES) if args.scene == "all" else [args.scene]):
        full = render(scene, args.frame)
        for width, x0 in CROPS.items():
            im = Image.fromarray(full[:, x0:x0 + width], "RGBA").convert("RGB")
            if args.scale > 1:
                im = im.resize((im.width * args.scale, im.height * args.scale), Image.NEAREST)
            path = args.out / f"{scene}-{width}.png"
            im.save(path, optimize=True)
            print("wrote", path)
        if args.gif:
            frames = []
            for k in range(36):
                im = Image.fromarray(render(scene, t=k / 12)[:, :, :3], "RGB")
                frames.append(im.resize((im.width * args.scale, im.height * args.scale), Image.NEAREST))
            gif = args.out / f"{scene}-863.gif"
            frames[0].save(gif, save_all=True, append_images=frames[1:], duration=[83, 83, 84] * 12, loop=0, optimize=True)
            print("wrote", gif)
    return 0


if __name__ == "__main__":
    sys.exit(main())
