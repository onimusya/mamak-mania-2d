#!/usr/bin/env python3
"""Build the task-20261129-09 item, hazard and icon sheets from the raw generations (reproducible).
Usage: python scripts/assets/item_build.py [--raw DIR] [--only NAME ...] [--debug-dir DIR]
Steps (research and choice in docs/research/item-animation.md):
  1. cut each raw 3x2 sheet into one crop per sprite (connected components on the magenta key)
  2. clean one hero frame per item with the task 05 pipeline (grid snap, palette lock, outline, 16 colours)
  3. bake every animation frame from the hero in code: flip (vertical foreshortening), spin (in-plane rotation under a
     fixed shallow tilt, so a roti stays a flat disc in every frame), in-plane rotation, wobble
     and sway all use RotSprite (Scale2x three times, rotate by nearest sample, take the majority colour of each
     8x8 block), so no frame invents a colour or blurs; sparks and glints are drawn on top with palette colours
  4. a 16x16 icon per item and hazard is cleaned from the same crop
Outputs assets/sprites/items/<name>.png + .json (DESIGN section 15.2). Never reads anything but the raw folder.
"""
from __future__ import annotations
import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixelart import bg, meta as metamod  # noqa: E402
from pixelart.palette import Palette  # noqa: E402
from pixelart.pipeline import Options, apply_outline, limit_colours, process_image, remove_strays  # noqa: E402
REPO = Path(__file__).resolve().parents[2]
RAW = Path(r"c:\Projects\Web\mamak-mania-2d\assets\_raw\task-20261129-09")
OUT = REPO / "assets" / "sprites" / "items"
PAL = Palette()
NAME_ID = {n: i for i, n in enumerate(PAL.names)}
BOMB_BODY = ("bomb-1", "bomb-2", "bomb-3", "night-2", "night-3", "ink-cool", "steel-3")  # the palette lock puts the ball on these
S = 8  # RotSprite working scale (2x three times)
SHEETS = {
    "mamak-items-01": ["item_roti_canai", "item_roti_telur", "item_nasi_lemak", "item_satay", "item_teh_tarik", "item_golden_roti"],
    "pasar-items-01": ["item_apam_balik", "item_keropok_lekor", "item_roti_john", "item_burger_special", "item_cendol",
                       "item_golden_apam_balik"],
    "hazards-01": ["hazard_bomb_lit", "hazard_durian", "hazard_cili_padi", "hazard_bomb"],
}
@dataclass
class Spec:
    anim: str  # flip | rotate | wobble | sway
    frames: int
    fps: float
    box: tuple[int, int]  # hero content box (w, h)
    frame: tuple[int, int] = (24, 24)
    amp: float = 0.0  # wobble / sway amplitude in degrees
    golden: bool = False
    pivot: str = "bbox"  # bbox | body (bomb: centre of the dark ball)
    icon_box: tuple[int, int] = (14, 14)
    kind: str = "item"
    remap: dict = field(default_factory=dict)  # palette name -> palette name, applied to the hero and icon at once
    rim_light: bool = False  # bomb: a steel rim light on the upper-left edge so the dark ball reads on the dark crowd
    pink_to: str = "steel-2"  # key-colour fringe that survives palette lock lands on neon-pink; no item uses neon-pink
    tilt: float = 1.0  # spin: screen-space vertical scale of the whole disc (a frisbee seen from slightly above)
    tilt_amp: float = 0.0  # spin: the tilt breathes by this much over the loop
    shape: str = ""  # name of a silhouette edit in SHAPES, applied to the cleaned hero (attempt 3, blind-test fixes)
SPECS: dict[str, Spec] = {
    "item_roti_canai": Spec("spin", 8, 16, (22, 22)),  # a true circle in every frame: never an egg-shaped ellipse next to Roti Telur
    "item_roti_telur": Spec("flip", 8, 16, (20, 20), amp=8, shape="folded_square"),
    "item_nasi_lemak": Spec("rotate", 6, 12, (20, 19)),
    "item_satay": Spec("rotate", 8, 20, (22, 22), pink_to="skewer"),
    "item_teh_tarik": Spec("wobble", 6, 12, (15, 22), amp=14, shape="mug"),
    "item_golden_roti": Spec("spin", 8, 16, (18, 18), tilt=0.8, tilt_amp=0.05, golden=True),  # smaller: the sparkle stars sit outside the disc
    "item_apam_balik": Spec("flip", 8, 16, (22, 15), amp=8),
    "item_keropok_lekor": Spec("rotate", 8, 18, (22, 22), shape="bundle"),
    "item_roti_john": Spec("tumble", 8, 14, (30, 13), frame=(32, 24), icon_box=(14, 8)),
    "item_burger_special": Spec("rotate", 8, 20, (20, 19), shape="wrapped_burger"),
    "item_cendol": Spec("wobble", 6, 12, (16, 22), amp=12, shape="straw_cup"),
    "item_golden_apam_balik": Spec("flip", 8, 16, (18, 12), amp=8, golden=True),
    "hazard_bomb": Spec("sway", 4, 16, (17, 19), amp=22, shape="round_bomb", pivot="body", kind="hazard", rim_light=True,
                        remap={"bomb-2": "bomb-1", "night-3": "steel-3"}),  # lifted one step: the ball must stay visible on the dark Pasar crowd
    "hazard_durian": Spec("rotate", 4, 10, (21, 21), kind="hazard"),
    "hazard_cili_padi": Spec("rotate", 4, 16, (21, 21), kind="hazard"),
}
ICON_SOURCE = {n: n for n in SPECS}
ICON_SOURCE["hazard_bomb"] = "hazard_bomb_lit"  # the HUD and How to play icon shows the lit fuse
# --- step 1: segmentation ---------------------------------------------------------------------
def segment(path: Path, names: list[str]) -> dict[str, np.ndarray]:
    rgb = np.array(Image.open(path).convert("RGB"))
    opaque, _ = bg.source_opacity(rgb, "magenta", 0.12)
    grown = ndimage.binary_dilation(opaque, iterations=34)
    labels, n = ndimage.label(grown)
    h, w = opaque.shape
    comps = []
    for lab in range(1, n + 1):
        mask = labels == lab
        if (mask & opaque).sum() < 800:
            continue
        ys, xs = np.nonzero(mask & opaque)
        comps.append((lab, float(ys.mean()), float(xs.mean())))
    if len(comps) != len(names):
        raise SystemExit(f"{path.name}: found {len(comps)} sprites, expected {len(names)}")
    top = sorted([c for c in comps if c[1] < h / 2], key=lambda c: c[2])
    bottom = sorted([c for c in comps if c[1] >= h / 2], key=lambda c: c[2])
    out = {}
    for (lab, _, _), name in zip(top + bottom, names):
        mask = labels == lab
        ys, xs = np.nonzero(mask & opaque)
        y0, y1, x0, x1 = max(0, ys.min() - 24), min(h, ys.max() + 25), max(0, xs.min() - 24), min(w, xs.max() + 25)
        crop = rgb[y0:y1, x0:x1].copy()
        crop[~mask[y0:y1, x0:x1]] = (255, 0, 255)
        out[name] = crop
    return out
# --- step 2: hero and icon cleanup ------------------------------------------------------------
def to_idx(rgba: np.ndarray) -> np.ndarray:
    idx = PAL.nearest(rgba[..., :3]).astype(np.int16)
    idx[rgba[..., 3] == 0] = -1
    return idx
def to_rgba(idx: np.ndarray) -> np.ndarray:
    out = np.zeros(idx.shape + (4,), dtype=np.uint8)
    solid = idx >= 0
    out[solid, :3] = PAL.rgb[idx[solid]]
    out[solid, 3] = 255
    return out
def clean_hero(crop: np.ndarray, name: str, spec: Spec) -> np.ndarray:
    opts = Options(name=name, kind=spec.kind, frame_size=spec.frame, frames=1, key="magenta", margin=1,
                   content_size=spec.box, align="centre", outline=True)
    res = process_image(crop, opts, PAL)
    for warn in res.report["warnings"]:
        print(f"  warning {name}: {warn}")
    hero = to_idx(res.rgba)
    hero[hero == NAME_ID["neon-pink"]] = NAME_ID[spec.pink_to]
    if spec.remap:
        old = hero.copy()
        for src, dst in spec.remap.items():
            hero[old == NAME_ID[src]] = NAME_ID[dst]
    if spec.shape:
        SHAPES[spec.shape](hero)
    if spec.rim_light:
        add_rim_light(hero, spec)
    return hero
def add_rim_light(hero: np.ndarray, spec: Spec) -> None:
    """Steel-3 arc 1 px inside the upper-left outline of the ball and a steel-1 glint, light from the top-left."""
    body = np.isin(hero, [NAME_ID[n] for n in BOMB_BODY])
    px, py = hero_pivot(hero, spec)
    ys, xs = np.nonzero(body)
    r = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1) / 2
    h, w = hero.shape
    for y in range(h):
        for x in range(w):
            if not body[y, x]:
                continue
            dx, dy = x + 0.5 - px, y + 0.5 - py
            d = math.hypot(dx, dy)
            if r - 3.0 <= d <= r - 1.0 and dx < -0.45 * d and dy < 0.1 * d and dy > -0.75 * d:
                hero[y, x] = NAME_ID["steel-3"]
    gx, gy = int(px - r * 0.42), int(py - r * 0.42)
    hero[gy : gy + 2, gx : gx + 2] = NAME_ID["steel-1"]
# --- silhouette edits (attempt 3) -------------------------------------------------------------
# The blind silhouette test (critic attempt 2) mixed up Teh Tarik, Bomb and Cendol, and Burger and Roti Canai. Each edit
# changes only the outline of a cleaned hero (cells are removed or added in palette colours); the generated art inside
# is kept. Edge pixels turn into ink in `finish`, so a removed cell never leaves a bare edge.
def _ink_halo(idx: np.ndarray, cells: dict) -> None:
    h, w = idx.shape
    halo = {(x + dx, y + dy) for (x, y) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(cells)
    for (x, y) in halo:
        if 0 <= x < w and 0 <= y < h and idx[y, x] < 0:
            idx[y, x] = NAME_ID["ink-warm"]
    for (x, y), col in cells.items():
        if 0 <= x < w and 0 <= y < h:
            idx[y, x] = col
def _bbox(idx: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.nonzero(idx >= 0)
    return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
def shape_round_bomb(hero: np.ndarray) -> None:
    """Bomb: a plain ball with a long, bent wick. Everything above the ball is replaced; the spark is drawn at bake time."""
    x0, x1, y0, y1 = _bbox(hero)
    counts = (hero >= 0).sum(axis=1)
    top = next(y for y in range(y0, y1 + 1) if counts[y] >= 6)  # first row that belongs to the ball
    hero[:top, :] = -1
    cx = (x0 + x1) // 2 + 1
    path = [(0, -1), (0, -2), (1, -3), (2, -4), (3, -4), (4, -5)]
    _ink_halo(hero, {(cx + dx, top + dy): NAME_ID["fuse"] for dx, dy in path})
def shape_mug(hero: np.ndarray) -> None:
    """Teh Tarik: the grey handle blob becomes an open ring (a hole you can see through), so the glass reads as a mug."""
    hero[:, 15:] = -1  # the glass body ends at x 14
    steel = NAME_ID["steel-2"]
    hero[9:18, 15:21] = steel  # ring: x 15..20, y 9..17, 3 px thick bars, a 3x3 hole
    hero[12:15, 15:18] = -1
def shape_straw_cup(hero: np.ndarray) -> None:
    """Cendol: taper the cup towards the base and add a bent straw, so it never reads as a lidded round thing."""
    x0, x1, y0, y1 = _bbox(hero)
    hero[: y0 + 2, :] = -1  # flatten the red topping peak
    for k, y in enumerate(range(y1 - 5, y1 + 1)):
        cut = k // 2 + (1 if k >= 3 else 0)
        hero[y, x0 : x0 + cut] = -1
        hero[y, x1 + 1 - cut : x1 + 1] = -1
    top = _bbox(hero)[2]
    cx = x0 + 11
    cells = {}
    for k, (dx, dy) in enumerate([(0, -1), (1, -2), (2, -3), (3, -4), (4, -5), (5, -6), (6, -6)]):
        col = NAME_ID["red-2"] if k % 2 == 0 else NAME_ID["cream-2"]
        cells[(cx + dx, top + dy)] = col
        cells[(cx + dx + 1, top + dy)] = col
    _ink_halo(hero, cells)
def shape_wrapped_burger(hero: np.ndarray) -> None:
    """Burger: a narrow bun dome on a wide paper-wrapped base (hat shape), so it is never an ellipse like the roti."""
    x0, x1, y0, y1 = _bbox(hero)
    cx = (x0 + x1 + 1) // 2  # first column of the right half
    half = [3, 5, 6, 7, 7, 7, 7, 7, 7, 10, 10, 10, 10, 10, 9, 8, 6]
    for k, y in enumerate(range(y0, y1 + 1)):
        w = half[min(k, len(half) - 1)]
        hero[y, : cx - w] = -1
        hero[y, cx + w :] = -1
def shape_folded_square(hero: np.ndarray) -> None:
    """Roti Telur: a square with one folded-over corner cut off (upper right), so it is never a round roti."""
    x0, x1, y0, y1 = _bbox(hero)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x1 - x) + (y - y0) < 5:
                hero[y, x] = -1
def shape_bundle(hero: np.ndarray) -> None:
    """Keropok Lekor: sticks tied together. A 2 px slit along the long axis (lower left to upper right) splits both ends into
    a fork and the two forks are cut to different lengths, so the outline is not a smooth bar like Roti John."""
    ys, xs = np.nonzero(hero >= 0)
    c, d = xs + ys, xs - ys
    cmin, cmax = int(c.min()), int(c.max())
    mid = (cmin + cmax) / 2.0
    dmid, dmin, dmax = (d.min() + d.max()) / 2.0, int(d.min()), int(d.max())
    out = hero.copy()
    h, w = hero.shape
    for y in range(h):
        for x in range(w):
            if hero[y, x] < 0:
                continue
            dd = x - y
            if mid - 1 <= x + y <= mid and abs(dd - dmid) > 4.5:
                out[y, x] = -1
            if x + y < mid - 1 and dd >= dmax - 2:  # the lower-right stick stops short at the upper-right end
                out[y, x] = -1
            if x + y > mid and dd <= dmin + 2:  # the upper-left stick stops short at the lower-left end
                out[y, x] = -1
    hero[:] = out
SHAPES = {"folded_square": shape_folded_square, "bundle": shape_bundle, "round_bomb": shape_round_bomb, "mug": shape_mug, "straw_cup": shape_straw_cup, "wrapped_burger": shape_wrapped_burger}
def clean_icon(crop: np.ndarray, name: str, spec: Spec) -> tuple[np.ndarray, dict]:
    opts = Options(name=name, kind="icon", frame_size=(16, 16), frames=1, key="magenta", margin=1,
                   content_size=spec.icon_box, align="centre", outline=True)
    res = process_image(crop, opts, PAL)
    rgba = res.rgba.copy()
    pink = (rgba[..., :3] == PAL.rgb[NAME_ID["neon-pink"]]).all(axis=2) & (rgba[..., 3] > 0)
    rgba[pink, :3] = PAL.rgb[NAME_ID[spec.pink_to]]
    if spec.remap:
        old = rgba.copy()
        for src, dst in spec.remap.items():
            hit = (old[..., :3] == PAL.rgb[NAME_ID[src]]).all(axis=2) & (old[..., 3] > 0)
            rgba[hit, :3] = PAL.rgb[NAME_ID[dst]]
    return rgba, res.meta
# --- step 3: RotSprite ------------------------------------------------------------------------
def scale2x(a: np.ndarray) -> np.ndarray:
    p = np.pad(a, 1, mode="edge")
    up, right, left, down = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]
    e0 = np.where((left == up) & (left != down) & (up != right), up, a)
    e1 = np.where((up == right) & (up != left) & (right != down), right, a)
    e2 = np.where((down == left) & (down != right) & (left != up), left, a)
    e3 = np.where((right == down) & (right != up) & (down != left), down, a)
    out = np.empty((a.shape[0] * 2, a.shape[1] * 2), dtype=a.dtype)
    out[0::2, 0::2], out[0::2, 1::2], out[1::2, 0::2], out[1::2, 1::2] = e0, e1, e2, e3
    return out
def upscale(a: np.ndarray) -> np.ndarray:
    for _ in range(3):
        a = scale2x(a)
    return a
def majority(hi: np.ndarray, fh: int, fw: int) -> np.ndarray:
    blocks = hi.reshape(fh, S, fw, S).transpose(0, 2, 1, 3).reshape(fh, fw, S * S)
    ids = [i for i in np.unique(blocks) if i >= 0]
    if not ids:
        return np.full((fh, fw), -1, dtype=np.int16)
    counts = np.stack([(blocks == i).sum(axis=2) for i in ids], axis=2)
    best = np.array(ids, dtype=np.int16)[counts.argmax(axis=2)]
    transparent = (blocks < 0).sum(axis=2)
    return np.where(transparent >= S * S / 2, -1, best).astype(np.int16)
def affine(hi: np.ndarray, pivot: tuple[float, float], size: tuple[int, int], theta: float, sx: float, sy: float,
           centre: tuple[float, float] | None = None, post_sy: float = 1.0) -> np.ndarray:
    """Render the 8x hero with the pivot at `centre` (default: frame centre), rotated by theta degrees clockwise
    after scaling by (sx, sy). Nearest sample from the 8x image, then the majority colour per output pixel."""
    fw, fh = size
    cx, cy = centre if centre is not None else (fw / 2, fh / 2)
    ys, xs = np.mgrid[0 : fh * S, 0 : fw * S]
    u = (xs + 0.5) / S - cx
    v = ((ys + 0.5) / S - cy) / post_sy  # post_sy squashes the finished frame vertically (spin tilt)
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    ru, rv = c * u + s * v, -s * u + c * v
    su, sv = ru / sx + pivot[0], rv / sy + pivot[1]
    ix, iy = np.floor(su * S).astype(np.int64), np.floor(sv * S).astype(np.int64)
    inside = (ix >= 0) & (ix < hi.shape[1]) & (iy >= 0) & (iy < hi.shape[0])
    sampled = np.where(inside, hi[np.clip(iy, 0, hi.shape[0] - 1), np.clip(ix, 0, hi.shape[1] - 1)], -1)
    return majority(sampled.astype(np.int16), fh, fw)
def forward(point: tuple[float, float], pivot: tuple[float, float], size: tuple[int, int], theta: float,
            sx: float, sy: float) -> tuple[float, float]:
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    dx, dy = (point[0] - pivot[0]) * sx, (point[1] - pivot[1]) * sy
    return size[0] / 2 + c * dx - s * dy, size[1] / 2 + s * dx + c * dy
def hero_pivot(hero: np.ndarray, spec: Spec) -> tuple[float, float]:
    solid = hero >= 0
    if spec.pivot == "body":  # the dark ball, without the fuse
        names = BOMB_BODY
        solid = np.isin(hero, [NAME_ID[n] for n in names])
    ys, xs = np.nonzero(solid)
    return (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
def fit_scale(hero: np.ndarray, pivot: tuple[float, float], size: tuple[int, int], theta: float, sy: float, sx: float = 1.0) -> float:
    """Largest scale (at most 1) that keeps the rotated hero inside the frame with a 1 px margin."""
    ys, xs = np.nonzero(hero >= 0)
    pts = np.stack([np.concatenate([xs, xs + 1, xs, xs + 1]), np.concatenate([ys, ys, ys + 1, ys + 1])], axis=1) - np.array(pivot)
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    px = c * pts[:, 0] * sx - s * pts[:, 1] * sy
    py = s * pts[:, 0] * sx + c * pts[:, 1] * sy
    return float(min(1.0, (size[0] / 2 - 1) / max(np.abs(px).max(), 1e-6), (size[1] / 2 - 1) / max(np.abs(py).max(), 1e-6)))
def frame_params(spec: Spec, k: int) -> tuple[float, float]:
    """(theta degrees, vertical scale) of frame k."""
    n = spec.frames
    if spec.anim == "flip":  # one full flip per loop: the face turns edge-on at frame n/2
        phase = math.pi * k / n
        return spec.amp * math.sin(2 * math.pi * k / n), max(abs(math.cos(phase)), 0.3)
    if spec.anim in ("rotate", "spin"):
        return 360.0 * k / n, 1.0
    if spec.anim in ("wobble", "sway"):
        return spec.amp * math.sin(2 * math.pi * k / n), 1.0
    if spec.anim == "tumble":
        return tumble_params(k, n)[0], 1.0
    raise ValueError(spec.anim)
TUMBLE_DEPTH = 0.3  # cos of the tilt of the tumble axis towards the camera: how far the long side shortens end-on
def tumble_params(k: int, n: int) -> tuple[float, float]:
    """(screen angle in degrees, length scale) of an end-over-end tumble: the long axis of the sandwich turns through a plane
    tilted towards the camera, so it sweeps a full turn, is full length when sideways and shortest (TUMBLE_DEPTH) when it
    points up or down the screen, and the turn is quicker through those end-on frames than through the sideways ones."""
    t = 2 * math.pi * k / n
    x, y = math.cos(t), math.sin(t) * TUMBLE_DEPTH
    return math.degrees(math.atan2(y, x)) % 360.0, math.hypot(x, y)
SPARK = [
    ["..2..", ".212.", "21112", ".212.", "..2.."],
    ["2...2", ".212.", "..1..", ".212.", "2...2"],
    [".....", "..2..", ".212.", "..2..", "....."],
    ["..2..", "..1..", "21112", "..1..", "..2.."],
]
def draw_spark(idx: np.ndarray, centre: tuple[float, float], phase: int) -> None:
    """Fuse spark in palette colours with a 1 px ink ring, so its light edge never breaks the outline rule."""
    h, w = idx.shape
    cx, cy = int(round(centre[0])), int(round(centre[1]))
    pat = SPARK[phase % 4]
    cells = {}
    for j, row in enumerate(pat):
        for i, ch in enumerate(row):
            if ch != ".":
                cells[(cx - 2 + i, cy - 2 + j)] = NAME_ID["spark-1" if ch == "1" else "spark-2"]
    ink = NAME_ID["ink-warm"]
    halo = set()
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in cells:
                halo.add((x + dx, y + dy))
    for (x, y) in halo:
        if 0 <= x < w and 0 <= y < h and idx[y, x] < 0:
            idx[y, x] = ink
    for (x, y), col in cells.items():
        if 0 <= x < w and 0 <= y < h:
            idx[y, x] = col
STAR_SIZES = ([2, 2, 2, 1, 1, 1, 1, 2], [1, 1, 1, 2, 2, 2, 2, 1])  # upper-right and lower-left star: the two always add up to 3, so the silhouette height stays constant
STAR_AT = ((20, 4), (4, 20))
def draw_stars(idx: np.ndarray, k: int) -> None:
    """Golden sparkle: two four-point stars outside the item, drawn only on empty pixels (behind the body) with an ink
    halo, so the silhouette itself changes (a plain gold item never has these)."""
    h, w = idx.shape
    cells: dict[tuple[int, int], int] = {}
    for (cx, cy), sizes in zip(STAR_AT, STAR_SIZES):
        size = sizes[k % 8]
        cells[(cx, cy)] = NAME_ID["bulb-core"]
        for d in range(1, size + 1):
            col = NAME_ID["gold-1"] if d == 1 else NAME_ID["gold-2"]
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                cells[(cx + dx, cy + dy)] = col
    cells = {p: c for p, c in cells.items() if 0 <= p[0] < w and 0 <= p[1] < h and idx[p[1], p[0]] < 0}
    ink = NAME_ID["ink-warm"]
    halo = {(x + dx, y + dy) for (x, y) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(cells)
    for (x, y) in halo:
        if 0 <= x < w and 0 <= y < h and idx[y, x] < 0:
            idx[y, x] = ink
    for (x, y), col in cells.items():
        idx[y, x] = col
GLINT = [None, "px", "plus", "px2"]
def draw_glint(idx: np.ndarray, at: tuple[float, float], phase: int) -> None:
    """A twinkle inside the gold body (never on the silhouette edge)."""
    kind = GLINT[phase % 4]
    if kind is None:
        return
    x, y = int(round(at[0])), int(round(at[1]))
    h, w = idx.shape
    solid = idx >= 0
    def inside(px: int, py: int) -> bool:
        return 1 <= px < w - 1 and 1 <= py < h - 1 and bool(solid[py - 1 : py + 2, px - 1 : px + 2].all())
    core, gold = NAME_ID["bulb-core"], NAME_ID["gold-1"]
    if kind in ("px", "px2") and inside(x, y):
        idx[y, x] = core if kind == "px" else gold
    elif kind == "plus" and inside(x, y):
        idx[y, x] = core
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if inside(x + dx, y + dy):
                idx[y + dy, x + dx] = gold
def finish(idx: np.ndarray, limit: int = 16) -> np.ndarray:
    idx, _ = remove_strays(idx)
    idx, _ = apply_outline(idx, PAL)
    idx, _ = limit_colours(idx, PAL, limit)
    return idx
def bake(name: str, hero: np.ndarray, spec: Spec) -> tuple[np.ndarray, dict]:
    fw, fh = spec.frame
    pivot = hero_pivot(hero, spec)
    hi = upscale(hero)
    tip = None
    if spec.anim == "sway":  # the fuse tip: the fuse-coloured pixel farthest from the ball centre
        fuse_ids = [NAME_ID["fuse"], NAME_ID["wood-1"], NAME_ID["cream-3"], NAME_ID["dough-3"], NAME_ID["wood-2"]]
        ys, xs = np.nonzero(np.isin(hero, fuse_ids))
        if len(xs) == 0:
            raise SystemExit(f"{name}: no fuse pixels found")
        d = (xs + 0.5 - pivot[0]) ** 2 + (ys + 0.5 - pivot[1]) ** 2
        tip = (xs[d.argmax()] + 0.5, ys[d.argmax()] + 0.5)
    glint_at = (pivot[0] + 4.0, pivot[1] + 3.0)
    frames, heights = [], []
    for k in range(spec.frames):
        theta, sy = frame_params(spec, k)
        lon = tumble_params(k, spec.frames)[1] if spec.anim == "tumble" else 1.0  # length scale along the long axis
        s = fit_scale(hero, pivot, spec.frame, theta, sy, lon)
        post = spec.tilt + spec.tilt_amp * math.sin(2 * math.pi * k / spec.frames) if spec.anim == "spin" else 1.0
        out = affine(hi, pivot, spec.frame, theta, s * lon, s * sy, post_sy=post)
        out = finish(out)
        if tip is not None:
            sx_, sy_ = forward(tip, pivot, spec.frame, theta, s, s * sy)
            ang = math.atan2(sy_ - fh / 2, sx_ - fw / 2)
            draw_spark(out, (sx_ + 1.5 * math.cos(ang), sy_ + 1.5 * math.sin(ang)), k % 4)
        if spec.golden:
            if spec.anim == "spin":  # a reflection stays put on screen while the disc turns under it
                gx, gy = fw / 2 - 3.0, fh / 2 - 3.0 * post
            else:
                gx, gy = forward(glint_at, pivot, spec.frame, theta, s, s * sy)
            draw_glint(out, (gx, gy), k % 4)
            draw_stars(out, k)
        frames.append(out)
        rows = np.nonzero((out >= 0).any(axis=1))[0]
        heights.append(int(rows[-1] - rows[0] + 1))
    # squash frames: everything outside the 3 px height window that holds the most frames (check 5 allows a 2 px spread)
    window = max(range(min(heights), max(heights) + 1), key=lambda lo: (sum(lo <= h <= lo + 2 for h in heights), lo))
    squash = [i for i, h in enumerate(heights) if not window <= h <= window + 2]
    strip = np.concatenate([to_rgba(f) for f in frames], axis=1)
    meta = metamod.build_meta(fw, fh, spec.frames, spec.fps, True, (fw / 2, fh / 2), squash)
    return strip, meta
def write(name: str, rgba: np.ndarray, meta: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rgba = rgba.copy()
    rgba[rgba[..., 3] == 0] = 0
    Image.fromarray(rgba, "RGBA").save(out / f"{name}.png", optimize=True)
    (out / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=RAW)
    ap.add_argument("--only", nargs="*", help="build only these sheet names (without icon_)")
    ap.add_argument("--debug-dir", type=Path, help="also write crops and hero frames here")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    crops: dict[str, np.ndarray] = {}
    for sheet, names in SHEETS.items():
        crops.update(segment(args.raw / f"{sheet}.png", names))
    if args.debug_dir:
        args.debug_dir.mkdir(parents=True, exist_ok=True)
        for n, c in crops.items():
            Image.fromarray(c).save(args.debug_dir / f"crop_{n}.png")
    for name, spec in SPECS.items():
        if args.only and name not in args.only:
            continue
        hero = clean_hero(crops[name if name != "hazard_bomb" else "hazard_bomb"], name, spec)
        if args.debug_dir:
            Image.fromarray(to_rgba(hero)).resize((hero.shape[1] * 8, hero.shape[0] * 8), Image.NEAREST).save(args.debug_dir / f"hero_{name}.png")
        strip, meta = bake(name, hero, spec)
        write(name, strip, meta, args.out)
        print(f"wrote {name}: {spec.frames} frames @ {spec.fps}, squash {meta['squashFrames']}")
        icon_name = "icon_" + name.split("_", 1)[1]
        icon_src = crops[ICON_SOURCE[name]]
        icon, _ = clean_icon(icon_src, icon_name, spec)
        write(icon_name, icon, metamod.build_meta(16, 16, 1, 1, False, (8, 8), []), args.out)
    return 0
if __name__ == "__main__":
    sys.exit(main())
