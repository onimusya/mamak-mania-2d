#!/usr/bin/env python3
"""Build the task-20261129-10 background layers from the raw generations (reproducible).

Usage: python scripts/assets/env_build.py <stage> [--raw DIR] [--out DIR]
Stages: strips (fan, steam, tv from the AI grids), base (palette-lock the three base scenes),
        mamak, title, pasar (cut the layers and derive the animated overlays), all.
Every output is a palette-locked PNG with binary alpha plus a sheet JSON (DESIGN 15.2). Overlays also carry
`placements`: the top-left pixel (x, y) on the 864x360 canvas for each instance of the sheet.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixelart import meta as metamod  # noqa: E402
from pixelart.palette import Palette  # noqa: E402
from pixelart.pipeline import Options, process_image  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
RAW = Path(r"c:\Projects\Web\mamak-mania-2d\assets\_raw\task-20261129-10")
OUT = REPO / "assets" / "backgrounds"
W, H = 864, 360
PAL = Palette()
C = {n: tuple(int(v) for v in c) for n, c in zip(PAL.names, PAL.rgb)}


def save_sheet(name: str, rgba: np.ndarray, frame_w: int, frames: int, fps: float, loop: bool = True,
               placements: list[dict] | None = None, anchor=(0, 0), extra: dict | None = None, out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    assert rgba.shape[1] == frame_w * frames, (name, rgba.shape, frame_w, frames)
    alpha = rgba[..., 3]
    rgba = rgba.copy()
    rgba[alpha == 0] = 0
    Image.fromarray(rgba, "RGBA").save(out / f"{name}.png", optimize=True)
    meta = metamod.build_meta(frame_w, rgba.shape[0], frames, fps, loop, anchor, [])
    if placements:
        meta["placements"] = placements
    if extra:
        meta.update(extra)
    (out / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {name}.png {rgba.shape[1]}x{rgba.shape[0]} ({frames} frames)")


def grid_cells(path: Path, cols: int, rows: int) -> list[np.ndarray]:
    im = np.array(Image.open(path).convert("RGB"))
    h, w = im.shape[:2]
    ch, cw = h // rows, w // cols
    return [im[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] for r in range(rows) for c in range(cols)]


def sprite_strip(cells: list[np.ndarray], name: str, frame: tuple[int, int], fps: float, align: str, margin: int = 0):
    strip = np.concatenate(cells, axis=1)
    opts = Options(name=name, kind="vfx", frame_size=frame, frames=len(cells), fps=fps, key="magenta", margin=margin,
                   margin_x=0, align=align, outline=True)
    res = process_image(strip, opts, PAL)
    for w in res.report["warnings"]:
        print("  warning:", w)
    return res.rgba


def shift_to_top(rgba: np.ndarray, frames: int, top: int = 0) -> np.ndarray:
    """Move every frame up so its first opaque row is `top` (the fan rod always starts at the ceiling)."""
    fw = rgba.shape[1] // frames
    out = np.zeros_like(rgba)
    for i in range(frames):
        f = rgba[:, i * fw:(i + 1) * fw]
        rows = np.nonzero((f[..., 3] > 0).any(axis=1))[0]
        d = int(rows[0]) - top
        out[:f.shape[0] - d, i * fw:(i + 1) * fw] = f[d:]
    return out


def stage_strips(raw: Path) -> None:
    # Fan: 2x2 grid, 4 frames, 72x48, the rod top on row 0
    fan = sprite_strip(grid_cells(raw / "fan-grid-01.png", 2, 2), "vfx_fan", (72, 48), 12, "centre")
    fan = shift_to_top(fan, 4)
    save_sheet("bg_mamak_fan", fan, 72, 4, 12,
               placements=[{"x": 246, "y": 0}, {"x": 560, "y": 0}], anchor=(36, 0))
    # Steam: 3x2 grid, 6 frames, 28x56, base on the bottom row
    steam = sprite_strip(grid_cells(raw / "steam-grid-01.png", 3, 2), "vfx_steam", (28, 56), 8, "bottom")
    save_sheet("bg_steam", steam, 28, 6, 8, anchor=(14, 56))
    # TV: 2x2 grid of 16:9 pictures, each snapped to 96x54 as an opaque background
    tv_cells = []
    for i, cell in enumerate(grid_cells(raw / "tv-grid-01.png", 2, 2)):
        o = Options(name=f"tv{i}", kind="background", frame_size=(95, 52))
        r = process_image(cell, o, PAL)
        tv_cells.append(r.rgba)
    save_sheet("bg_mamak_tv", np.concatenate(tv_cells, axis=1), 95, 4, 3,
               placements=[{"x": 627, "y": 68}], anchor=(47, 26))


# --- base scenes ------------------------------------------------------------------------------

def despeckle(idx: np.ndarray, passes: int = 1, max_same: int = 0, min_mode: int = 5,
              protect: list[tuple[int, int, int, int]] | None = None) -> np.ndarray:
    """Replace pixels that match at most `max_same` of their 8 neighbours with the neighbours' majority colour
    (when that colour fills at least `min_mode` of them). Removes quantiser speckle, keeps 1 px lines."""
    idx = idx.astype(np.int32)
    original = idx.copy()
    h, w = idx.shape
    for _ in range(passes):
        pad = np.pad(idx, 1, mode="edge")
        nb = np.stack([pad[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3) if (dy, dx) != (1, 1)])
        same = (nb == idx[None]).sum(axis=0)
        cand = same <= max_same
        if not cand.any():
            break
        ys, xs = np.nonzero(cand)
        vals = nb[:, ys, xs]  # (8, n)
        new = idx[ys, xs].copy()
        for k in range(len(ys)):
            u, c = np.unique(vals[:, k], return_counts=True)
            j = c.argmax()
            if c[j] >= min_mode:
                new[k] = u[j]
        idx[ys, xs] = new
    for x0, y0, x1, y1 in protect or []:  # text such as the price board keeps its full-stop dots
        idx[y0:y1, x0:x1] = original[y0:y1, x0:x1]
    return idx


def stage_base(raw: Path) -> None:
    work = raw / "work"
    work.mkdir(exist_ok=True)
    sources = {"mamak": "mamak-base-01", "title": "title-base-01", "pasar": "pasar-base-02"}
    for n, file in sources.items():
        src = np.array(Image.open(raw / f"{file}.png").convert("RGB"))
        r = process_image(src, Options(name=f"base_{n}", kind="background", frame_size=(W, H)), PAL)
        idx = PAL.nearest(r.rgba[..., :3])
        idx = despeckle(idx, protect=[(184, 64, 278, 144)] if n == "mamak" else None)
        Image.fromarray(PAL.rgb[idx], "RGB").save(work / f"base_{n}.png")
        print(f"base_{n}: {len(np.unique(idx))} colours")


# --- helpers for layers and overlays ----------------------------------------------------------

def load_base(raw: Path, name: str) -> np.ndarray:
    return np.array(Image.open(raw / "work" / f"base_{name}.png").convert("RGB"))


def cut_layer(rgb: np.ndarray, rects: list[tuple[int, int, int, int]]) -> np.ndarray:
    """RGBA canvas keeping only the pixels inside the (x0, y0, x1, y1) rectangles (x1, y1 exclusive)."""
    out = np.zeros((H, W, 4), dtype=np.uint8)
    for x0, y0, x1, y1 in rects:
        out[y0:y1, x0:x1, :3] = rgb[y0:y1, x0:x1]
        out[y0:y1, x0:x1, 3] = 255
    return out


def save_layer(name: str, rgba: np.ndarray) -> None:
    save_sheet(name, rgba, W, 1, 1, loop=False)


def nearest_pal(rgb) -> tuple[int, int, int]:
    return tuple(int(v) for v in PAL.rgb[int(PAL.nearest(np.array(rgb, dtype=np.uint8)[None, None])[0, 0])])


def line_points(x0: int, y0: int, x1: int, y1: int):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def components(mask: np.ndarray, min_area: int = 1):
    from scipy import ndimage
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        area = int((lab[sl] == i).sum())
        if area >= min_area:
            yield lab == i, (sl[1].start, sl[0].start, sl[1].stop, sl[0].stop), area


def bulb_overlay(rgb: np.ndarray, box: tuple[int, int, int, int], name: str, fps: float = 3,
                 skip: list[tuple[int, int, int, int]] | None = None) -> None:
    """Twinkle overlay for a band of string-light bulbs: 4 frames, every bulb brightens (phase 0) or dims
    (phase 2) in turn; the other phases are transparent so the base shows through."""
    x0, y0, x1, y1 = box
    sub = rgb[y0:y1, x0:x1].astype(int)
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    warm = (r >= 230) & (g >= 150) & (b <= 215) & (r - b >= 25)
    bulbs = [m for m, bb, a in components(warm, 3)
              if a <= 60 and 2 <= bb[2] - bb[0] <= 10 and 2 <= bb[3] - bb[1] <= 10]
    bulbs.sort(key=lambda m: np.nonzero(m)[1].mean())
    core, warm_c, amber, wood = C["bulb-core"], C["bulb-warm"], C["glow-amber"], C["wood-1"]
    frames = np.zeros((4, y1 - y0, x1 - x0, 4), dtype=np.uint8)
    from scipy import ndimage
    for i, m in enumerate(bulbs):
        halo = ndimage.binary_dilation(m, iterations=1) & ~m
        lum = sub.sum(axis=2)
        for f in range(4):
            phase = (i + f) % 4
            if phase == 0:  # bright: whiter core, amber halo
                frames[f][m, :3] = core
                frames[f][m, 3] = 255
                ys, xs = np.nonzero(halo)
                for yy, xx in zip(ys, xs):
                    if lum[yy, xx] < 560:  # only darken-side pixels get the halo
                        frames[f][yy, xx, :3] = amber
                        frames[f][yy, xx, 3] = 255
            elif phase == 2:  # dim
                frames[f][m, :3] = np.where((lum[m] > 640)[:, None], amber, wood)
                frames[f][m, 3] = 255
    strip = np.concatenate(list(frames), axis=1)
    save_sheet(name, strip, x1 - x0, 4, fps, placements=[{"x": x0, "y": y0}])
    print(f"  {name}: {len(bulbs)} bulbs")


# --- Restoran Mamak Mania interior ------------------------------------------------------------

MAMAK_CUTS = {"ceiling": 64, "wall": 165, "counter": 224, "dining": 304, "floor": 340}
SIDE_L, SIDE_R = 150, 735


def stage_mamak(raw: Path) -> None:
    rgb = load_base(raw, "mamak")
    y = MAMAK_CUTS
    full = (0, W)
    mid = (SIDE_L, SIDE_R)
    layers = {
        "bg_mamak_ceiling": [(0, 0, W, y["ceiling"])],
        "bg_mamak_wall": [(mid[0], y["ceiling"], mid[1], y["wall"])],
        "bg_mamak_counter": [(mid[0], y["wall"], mid[1], y["counter"])],
        "bg_mamak_dining": [(mid[0], y["counter"], mid[1], y["dining"])],
        "bg_mamak_floor": [(mid[0], y["dining"], mid[1], y["floor"])],
        "bg_mamak_side_left": [(0, y["ceiling"], SIDE_L, y["floor"])],
        "bg_mamak_side_right": [(SIDE_R, y["ceiling"], W, y["floor"])],
        "bg_mamak_foreground": [(0, y["floor"], W, H)],
    }
    for name, rects in layers.items():
        save_layer(name, cut_layer(rgb, rects))

    # String-light twinkle (the bulbs hang along the top of the wall) and rare tube flicker.
    bulb_overlay(rgb, (150, 44, 750, 68), "bg_mamak_lights")
    tx0, ty0, tx1, ty1 = 205, 24, 760, 38
    sub = rgb[ty0:ty1, tx0:tx1].astype(int)
    white = (sub[..., 0] >= 235) & (sub[..., 1] >= 225) & (sub[..., 2] >= 200)
    frames = np.zeros((4, ty1 - ty0, tx1 - tx0, 4), dtype=np.uint8)
    for f, col in ((1, C["steel-2"]), (2, C["steel-3"]), (3, C["steel-2"])):
        frames[f][white, :3] = col
        frames[f][white, 3] = 255
    save_sheet("bg_mamak_tubes", np.concatenate(list(frames), axis=1), tx1 - tx0, 4, 12, loop=False,
               placements=[{"x": tx0, "y": ty0}])

    # Wall clock hands: face centre (344, 93); 12 frames, the minute hand moves 30 degrees per frame.
    cx, cy, size = 344, 93, 33
    half = size // 2
    hands = np.zeros((12, size, size, 4), dtype=np.uint8)
    import math
    for f in range(12):
        for length, ang, col in ((12, f * 30, C["ink-warm"]), (8, 300, C["ink-warm"])):
            a = math.radians(ang)
            ex, ey = half + round(length * math.sin(a)), half - round(length * math.cos(a))
            for px, py in line_points(half, half, ex, ey):
                hands[f, py, px] = (*col, 255)
        hands[f, half, half] = (*C["red-2"], 255)
    save_sheet("bg_mamak_clock_hands", np.concatenate(list(hands), axis=1), size, 12, 1,
               placements=[{"x": cx - half, "y": cy - half}], anchor=(half, half))


# --- Title exterior ---------------------------------------------------------------------------

def sky_mask(rgb: np.ndarray, limit_y: int = 290) -> np.ndarray:
    """Pixels of the night sky and skyline: dark blue regions connected to the top edge (opened with a 5x5
    square so lamp poles and cables stay out), with enclosed holes (stars, moon, lit windows) filled in."""
    from scipy import ndimage
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    dark = (b >= r - 4) & (b >= g) & ((r + g + b) < 310)
    dark[limit_y:] = False
    dark = ndimage.binary_opening(dark, structure=np.ones((5, 5)))
    lab, _ = ndimage.label(dark)
    top = np.unique(lab[0][lab[0] > 0])
    sky = np.isin(lab, top)
    return ndimage.binary_fill_holes(sky), sky


def stage_title(raw: Path) -> None:
    from scipy import ndimage
    rgb = load_base(raw, "title")
    filled, sky = sky_mask(rgb)
    # sky layer: the masked pixels, extended straight down behind the shop so the layer has no holes
    back = rgb.copy()
    covered = filled.copy()
    for yy in range(1, H):
        miss = ~covered[yy]
        back[yy][miss] = back[yy - 1][miss]
        covered[yy] = True
    limit = int(np.nonzero(filled.any(axis=1))[0].max()) + 1
    sky_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    sky_rgba[:limit, :, :3] = back[:limit]
    sky_rgba[:limit, :, 3] = 255
    save_layer("bg_title_sky", sky_rgba)
    front = np.zeros((H, W, 4), dtype=np.uint8)
    front[..., :3] = rgb
    front[..., 3] = np.where(filled, 0, 255)
    save_layer("bg_title_storefront", front)

    # Twinkling stars: bright specks inside the sky mask.
    bright = (rgb.astype(int).sum(axis=2) >= 450) & filled & ~sky
    bright[150:] = False
    stars = [(m, box) for m, box, a in components(bright, 1) if a <= 6]
    ys0, ys1 = 0, 150
    frames = np.zeros((4, ys1 - ys0, W, 4), dtype=np.uint8)
    for i, (m, box) in enumerate(stars):
        ys, xs = np.nonzero(m)
        cy, cx = int(ys.mean()), int(xs.mean())
        for f in range(4):
            phase = (i + f) % 4
            if phase == 0:  # flare: a small cross
                for dy, dx in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < ys1 and 0 <= xx < W:
                        frames[f, yy, xx] = (*(C["bulb-core"] if (dy, dx) == (0, 0) else C["steel-3"]), 255)
            elif phase == 2:  # dim: paint the local sky colour over the star
                for y_, x_ in zip(ys, xs):
                    frames[f, y_, x_] = (*back[max(y_ - 2, 0), x_], 255)
    save_sheet("bg_title_stars", np.concatenate(list(frames), axis=1), W, 4, 3, placements=[{"x": 0, "y": 0}])
    print(f"  bg_title_stars: {len(stars)} stars")
    bulb_overlay(rgb, (40, 95, 830, 150), "bg_title_lights")


# --- Pasar Malam street (dry layers and the rain variant) -------------------------------------

PASAR_CUTS = {"sky": 24, "facades": 76, "stalls": 194, "crowd_back": 214, "crowd_mid": 240, "crowd_front": 273}


def rain_streaks(seed: int = 7, count: int = 110) -> list[tuple[int, int, int, tuple[int, int, int]]]:
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(count):
        out.append((int(rng.integers(0, W)), int(rng.integers(0, H)), int(rng.integers(5, 9)),
                    C["steel-2"] if rng.random() < 0.25 else C["steel-3"]))
    return out


def stage_pasar(raw: Path) -> None:
    rgb = load_base(raw, "pasar")
    c = PASAR_CUTS
    bands = [("bg_pasar_sky", 0, c["sky"]), ("bg_pasar_facades", c["sky"], c["facades"]),
             ("bg_pasar_stalls", c["facades"], c["stalls"]), ("bg_pasar_crowd_back", c["stalls"], c["crowd_back"]),
             ("bg_pasar_crowd_mid", c["crowd_back"], c["crowd_mid"]),
             ("bg_pasar_crowd_front", c["crowd_mid"], c["crowd_front"]), ("bg_pasar_road", c["crowd_front"], H)]
    for name, y0, y1 in bands:
        save_layer(name, cut_layer(rgb, [(0, y0, W, y1)]))

    bulb_overlay(rgb, (30, 100, 840, 140), "bg_pasar_bulbs")

    # Rain: 4 frames, every streak falls 90 px per frame so the 4-frame loop is seamless.
    streaks = rain_streaks()
    frames = np.zeros((4, H, W, 4), dtype=np.uint8)
    for f in range(4):
        for x, y, length, col in streaks:
            for i in range(length):
                px, py = (x - i // 3) % W, (y + f * (H // 4) + i) % H
                frames[f, py, px] = (*col, 255)
    save_sheet("bg_pasar_rain", np.concatenate(list(frames), axis=1), W, 4, 12, placements=[{"x": 0, "y": 0}])

    # Tarp drips: a drop leaves each tarp edge, falls 3 steps and splashes on the stall counters' shelf.
    edge_y = 110
    xs = [64, 130, 190, 248, 330, 400, 468, 520, 590, 660, 722, 790]
    bandh = 34
    drips = np.zeros((4, bandh, W, 4), dtype=np.uint8)
    for i, x in enumerate(xs):
        for f in range(4):
            step = (f + i) % 4
            y = 2 + step * 7
            drips[f, y, x] = (*C["glass-hi"], 255)
            drips[f, y + 1, x] = (*C["steel-2"], 255)
            if step == 3:  # drop is about to hit: smear
                drips[f, y + 2, x] = (*C["steel-3"], 255)
    save_sheet("bg_pasar_drips", np.concatenate(list(drips), axis=1), W, 4, 8, placements=[{"x": 0, "y": edge_y}])

    # Puddles on the road, with ripples that grow ring by ring.
    pw, ph = 96, 22
    pud = np.zeros((4, ph, pw, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:ph, 0:pw]
    ell = ((xx - pw / 2 + 0.5) / (pw / 2 - 1)) ** 2 + ((yy - ph / 2 + 0.5) / (ph / 2 - 1)) ** 2
    for f in range(4):
        fill = ell <= 1.0
        rim = fill & (ell > 0.78)
        pud[f][fill] = (*C["night-3"], 255)
        pud[f][rim] = (*C["night-2"], 255)
        for ring in (f, f + 4):  # two rings per frame, the loop closes after 4 frames
            rr = 0.08 + 0.1 * ring
            if rr < 0.7:
                band = fill & (ell >= rr) & (ell < rr + 0.09) & ~rim
                pud[f][band] = (*C["steel-4"], 255)
        pud[f][fill & (np.abs(yy - 6) < 1) & (xx > 20) & (xx < 40) & (pud[f][..., 0] == C["night-3"][0])] = (*C["steel-4"], 255)
    save_sheet("bg_pasar_puddles", np.concatenate(list(pud), axis=1), pw, 4, 4,
               placements=[{"x": 170, "y": 312}, {"x": 560, "y": 337}])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage")
    ap.add_argument("--raw", type=Path, default=RAW)
    args = ap.parse_args()
    stages = {"strips": stage_strips, "base": stage_base, "mamak": stage_mamak, "title": stage_title, "pasar": stage_pasar}
    for s in (list(stages) if args.stage == "all" else [args.stage]):
        stages[s](args.raw)
    return 0


if __name__ == "__main__":
    sys.exit(main())
