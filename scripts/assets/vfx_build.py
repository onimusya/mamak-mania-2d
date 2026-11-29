#!/usr/bin/env python3
"""Draw the task-20261129-09 VFX sheets as pixel art in code (DESIGN section 8.2). Deterministic: no random input.
Usage: python scripts/assets/vfx_build.py [--only NAME ...] [--out DIR]
Every sheet is a horizontal strip of real hand-parameterised frames in master palette colours with binary alpha,
plus the DESIGN section 15.2 JSON. Why code and not generation: docs/research/item-animation.md.
"""
from __future__ import annotations
import argparse
import json
import math
import random
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixelart import meta as metamod  # noqa: E402
from pixelart.palette import Palette  # noqa: E402
from pixelart.pipeline import limit_colours, remove_strays  # noqa: E402
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "assets" / "sprites" / "vfx"
PAL = Palette()
ID = {n: i for i, n in enumerate(PAL.names)}
CROSS = ndimage.generate_binary_structure(2, 1)
def col(name: str) -> int:
    return ID[name]
class Cv:
    """One frame: a palette-index image, -1 transparent."""
    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = w, h
        self.a = np.full((h, w), -1, dtype=np.int16)
        self.yy, self.xx = np.mgrid[0:h, 0:w]
    def ell(self, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
        return ((self.xx + 0.5 - cx) / max(rx, 1e-6)) ** 2 + ((self.yy + 0.5 - cy) / max(ry, 1e-6)) ** 2 <= 1.0
    def poly(self, pts: list[tuple[float, float]]) -> np.ndarray:
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([(x, y) for x, y in pts], fill=255)
        return np.array(im) > 0
    def line(self, p0: tuple[float, float], p1: tuple[float, float], width: int = 1) -> np.ndarray:
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).line([p0, p1], fill=255, width=width)
        return np.array(im) > 0
    def fill(self, mask: np.ndarray, name: str) -> None:
        self.a[mask & (self.a >= -1)] = col(name)
    def rim(self, mask: np.ndarray, name: str) -> None:
        edge = mask & ~ndimage.binary_erosion(mask, CROSS, border_value=0)
        self.a[edge] = col(name)
    def outline_outside(self, name: str) -> None:
        solid = self.a >= 0
        ring = ndimage.binary_dilation(solid, CROSS) & ~solid
        self.a[ring] = col(name)
    def puff(self, cx: float, cy: float, rx: float, ry: float, light: str, mid: str, dark: str, rim: str | None = None) -> None:
        m = self.ell(cx, cy, rx, ry)
        self.a[m] = col(mid)
        self.a[m & ~self.ell(cx - 0.2 * rx, cy - 0.25 * ry, rx * 0.93, ry * 0.93)] = col(dark)
        self.a[m & self.ell(cx - 0.3 * rx, cy - 0.3 * ry, rx * 0.5, ry * 0.5)] = col(light)
        if rim:
            self.rim(m, rim)
def sheet(frames: list[Cv]) -> np.ndarray:
    return np.concatenate([f.a for f in frames], axis=1)
def to_rgba(idx: np.ndarray) -> np.ndarray:
    out = np.zeros(idx.shape + (4,), dtype=np.uint8)
    solid = idx >= 0
    out[solid, :3] = PAL.rgb[idx[solid]]
    out[solid, 3] = 255
    return out
def clean(frames: list[Cv], strays: bool = True, limit: int = 16) -> None:
    for f in frames:
        if strays:
            f.a, _ = remove_strays(f.a)
        f.a, _ = limit_colours(f.a, PAL, limit)
def write(name: str, frames: list[Cv], fps: float, anchor: tuple[float, float], loop: bool = True, out: Path = OUT,
          one_shot: bool = False) -> None:
    out.mkdir(parents=True, exist_ok=True)
    idx = sheet(frames)
    rgba = to_rgba(idx)
    Image.fromarray(rgba, "RGBA").save(out / f"{name}.png", optimize=True)
    meta = metamod.build_meta(frames[0].w, frames[0].h, len(frames), fps, loop, anchor, [])
    if one_shot:
        meta["oneShot"] = True  # play once (repeat 0); `loop` stays true where the preview GIF needs the cycle repeated to hit the fps
    (out / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {name}: {frames[0].w}x{frames[0].h} x {len(frames)} @ {fps}")
# --- catch puff 24x16, 4 frames @ 20 ------------------------------------------------------------
def catch_puff() -> list[Cv]:
    frames = []
    radii = [3.4, 4.4, 4.0, 3.0]
    dist = [2.5, 5.0, 7.5, 9.5]
    for t in range(4):
        f = Cv(24, 16)
        for k, ang in enumerate((-172, -140, -108, -76, -44, -12)):
            a = math.radians(ang + (0 if t % 2 == 0 else 4))
            d = dist[t] * (0.8 + 0.12 * (k % 3))
            cx, cy = 12 + d * math.cos(a), 12.5 + d * 0.72 * math.sin(a)
            r = radii[t] * (0.8 + 0.15 * (k % 2))
            f.puff(cx, cy, r, r * 0.9, "cream-1", "cream-1" if t < 2 else "cream-2", "cream-2", rim="cream-3")
        if t < 3:
            f.puff(12, 12.5 - t * 0.5, 3.6 - t * 0.7, 2.6 - t * 0.5, "cream-1", "cream-1", "cream-2", rim="cream-3")
        frames.append(f)
    clean(frames)
    return frames
# --- perfect burst 32x32, 6 frames @ 20 ---------------------------------------------------------
def perfect_burst() -> list[Cv]:
    frames = []
    for t in range(6):
        f = Cv(32, 32)
        r_out = 5.5 + 2.5 * t
        length = max(1.0, 8.5 - 1.5 * t)
        if t < 5:
            for k in range(8):
                big = k % 2 == 0
                a = math.radians(k * 45 + (0 if t % 2 == 0 else 8))
                lo = r_out - length * (1.0 if big else 0.7)
                hw = max(0.8, (3.4 if big else 2.2) - 0.45 * t)
                tip = (16 + r_out * math.cos(a) * (1 if big else 0.82), 16 + r_out * math.sin(a) * (1 if big else 0.82))
                bx, by = 16 + lo * math.cos(a), 16 + lo * math.sin(a)
                nx, ny = -math.sin(a) * hw, math.cos(a) * hw
                m = f.poly([tip, (bx + nx, by + ny), (bx - nx, by - ny)])
                f.a[m] = col("gold-2")
                f.rim(m, "gold-3")
                f.a[f.line((bx, by), tip) & m] = col("gold-1")
            ring = f.ell(16, 16, r_out * 0.5 + 1, r_out * 0.5 + 1) & ~f.ell(16, 16, r_out * 0.5 - 0.6, r_out * 0.5 - 0.6)
            if t >= 1:
                f.a[ring] = col("gold-3")
            core = max(0.0, 5.2 - 1.1 * t)
            if core > 0.8:
                m = f.ell(16, 16, core, core)
                f.a[m] = col("bulb-core")
                f.rim(m, "gold-1")
        else:  # last frame: gold flecks flying out
            for k in range(8):
                a = math.radians(k * 45 + 8)
                x, y = int(round(16 + 14 * math.cos(a))), int(round(16 + 14 * math.sin(a)))
                f.a[max(0, y - 1) : y + 1, max(0, x - 1) : x + 1] = col("gold-2")
        frames.append(f)
    clean(frames)
    return frames
# --- splats 32x16, 6 frames @ 16 ----------------------------------------------------------------
SPLATS = {
    "dough": dict(body=("dough-1", "dough-2", "dough-3"), rim="dough-4", fleck="egg", drop="dough-2"),
    "rice": dict(body=("rice", "coconut", "cream-2"), rim="cream-3", fleck="cream-3", drop="rice"),
    "generic": dict(body=("wood-1", "wood-2", "wood-3"), rim="ink-warm", fleck="egg", drop="wood-1"),
}
def splat(kind: str) -> list[Cv]:
    spec = SPLATS[kind]
    rx = [5, 9, 12, 14, 15, 15]
    ry = [1.8, 3.0, 3.6, 3.8, 3.4, 3.0]
    rng = random.Random(f"splat-{kind}")
    drops = [(rng.uniform(-1, 1), rng.uniform(0.6, 1.0), rng.choice((2, 2, 3))) for _ in range(6)]
    frames = []
    for t in range(6):
        f = Cv(32, 16)
        base_y = 11.5
        m = f.ell(16, base_y, rx[t], ry[t])
        f.a[m] = col(spec["body"][1])
        f.a[m & ~f.ell(16 - 0.6, base_y - 0.8, rx[t] * 0.92, ry[t] * 0.9)] = col(spec["body"][2])
        f.a[m & f.ell(16 - rx[t] * 0.3, base_y - ry[t] * 0.35, rx[t] * 0.45, ry[t] * 0.4)] = col(spec["body"][0])
        f.rim(m, spec["rim"])
        # droplets on ballistic arcs: up fast, then down
        for dx, v, size in drops:
            if t >= 5:
                break
            tt = t + 0.4
            h = (v * 11.0) * tt - 2.2 * tt * tt
            if h < 0.6:
                continue
            x = 16 + dx * (3 + 4 * tt)
            y = base_y - 1 - h
            if y < 0:
                continue
            x0, y0 = int(round(x - size / 2)), int(round(y - size / 2))
            blob = np.zeros((16, 32), bool)
            blob[max(0, y0) : max(0, y0 + size), max(0, x0) : max(0, x0 + size)] = True
            f.a[blob] = col(spec["drop"])
            f.rim(blob, spec["rim"])
        if t in (2, 3, 4):  # flecks inside the splat
            for k in range(3):
                px = int(16 + (k - 1) * rx[t] * 0.45)
                py = int(base_y - 1 + (k % 2))
                f.a[py : py + 1, px : px + 2] = col(spec["fleck"])
        frames.append(f)
    clean(frames)
    return frames
def splat_glass() -> list[Cv]:
    """Glass shatter: pale shards burst up and fall, leaving a few shards flat on the floor."""
    rng = random.Random("splat-glass")
    shards = [(rng.uniform(-1, 1), rng.uniform(0.5, 1.0), rng.uniform(0, math.pi)) for _ in range(9)]
    frames = []
    for t in range(6):
        f = Cv(32, 16)
        base_y = 12.0
        # flat puddle of shards that grows
        r = [3, 6, 9, 11, 12, 12][t]
        m = f.ell(16, base_y, r, 1.8 + 0.3 * min(t, 3))
        f.a[m] = col("glass")
        f.a[m & f.ell(15, base_y - 0.8, r * 0.7, 0.9)] = col("glass-hi")
        f.rim(m, "steel-3")
        for dx, v, rot in shards:
            tt = t + 0.4
            h = (v * 10.5) * tt - 2.1 * tt * tt
            x = 16 + dx * (2 + 5.5 * tt)
            y = base_y - 1 - h
            if h < 0.5 or y < 0 or t >= 5:
                continue
            a = rot + t * 1.1
            ln = 3.0
            p0 = (x - ln * math.cos(a) * 0.5, y - ln * math.sin(a) * 0.5)
            p1 = (x + ln * math.cos(a) * 0.5, y + ln * math.sin(a) * 0.5)
            tri = f.poly([p0, p1, (x + math.sin(a) * 1.4, y - math.cos(a) * 1.4)])
            f.a[tri] = col("glass-hi")
            f.rim(tri, "steel-3")
        frames.append(f)
    clean(frames)
    return frames
# --- explosion 64x64, 8 frames @ 20 -------------------------------------------------------------
def explosion() -> list[Cv]:
    rng = random.Random("explosion")
    harm = [(3, 0.10, rng.uniform(0, 6.28)), (5, 0.08, rng.uniform(0, 6.28)), (8, 0.07, rng.uniform(0, 6.28)),
            (13, 0.05, rng.uniform(0, 6.28))]
    spec = [  # smoke radius, fire radius, heat (1 = white hot)
        (0, 10, 1.0), (0, 18, 1.0), (27, 25, 0.9), (30, 27, 0.7), (31, 24, 0.45), (31, 17, 0.25), (30, 8, 0.1), (27, 0, 0.0)]
    deb_ang = [rng.uniform(0, 6.28) for _ in range(9)]
    deb_speed = [rng.uniform(0.7, 1.0) for _ in range(9)]
    holes = np.array([[rng.random() for _ in range(64)] for _ in range(64)])
    holes = ndimage.gaussian_filter(holes, 1.6)
    holes = (holes - holes.min()) / (holes.max() - holes.min())
    frames = []
    for t, (rs, rf, heat) in enumerate(spec):
        f = Cv(64, 64)
        dx, dy = f.xx + 0.5 - 32, f.yy + 0.5 - 32
        dist = np.hypot(dx, dy)
        theta = np.arctan2(dy, dx)
        noise = sum(a * np.sin(n * theta + p) for n, a, p in harm)
        jag = 1.0 + noise * (1.35 if t < 3 else 1.0)
        if rs > 0:
            R = rs * jag
            smoke = dist <= R
            if t >= 5:  # the smoke thins from the top
                smoke &= holes < 1.0 - 0.14 * (t - 4) - 0.25 * (dy < 0) * (t - 4) * 0.5
            v = dist / np.maximum(R, 1) + 0.18 * (dx + dy) / np.maximum(R, 1)
            f.a[smoke & (v < 0.45)] = col("bomb-1")
            f.a[smoke & (v >= 0.45) & (v < 0.78)] = col("bomb-2")
            f.a[smoke & (v >= 0.78)] = col("bomb-3")
        if rf > 0:
            R = rf * jag
            fire = dist <= R
            r = dist / np.maximum(R, 1)
            val = r / max(heat, 0.2)
            f.a[fire & (val >= 0.9)] = col("sambal-2")
            f.a[fire & (val < 0.9)] = col("sambal-1")
            f.a[fire & (val < 0.7)] = col("spark-2")
            f.a[fire & (val < 0.45)] = col("spark-1")
            if heat >= 0.7:
                f.a[fire & (val < 0.22)] = col("bulb-core")
            if t >= 5:
                f.a[fire & (val < 0.9)] = col("spark-2")
                f.a[fire & (val >= 0.9)] = col("sambal-1")
        if t >= 1:  # debris chunks
            for k in range(9):
                d = (6 + 21 * deb_speed[k] * (t / 7.0) ** 0.7)
                x, y = 32 + d * math.cos(deb_ang[k]), 32 + d * math.sin(deb_ang[k]) + 0.9 * t * t * 0.5
                x0, y0 = int(round(x - 1)), int(round(y - 1))
                if 1 <= x0 < 62 and 1 <= y0 < 62 and t <= 6:
                    f.a[y0 : y0 + 2, x0 : x0 + 2] = col("ink-cool" if k % 2 else "bomb-3")
        f.outline_outside("ink-warm")
        frames.append(f)
    clean(frames, limit=16)
    return frames
# --- soot cloud 32x32, 6 frames @ 12 ------------------------------------------------------------
def soot_cloud() -> list[Cv]:
    base = [(-8, 4, 6.0), (7, 5, 6.2), (0, 0, 7.5), (-4, -6, 5.0), (6, -5, 4.6)]
    frames = []
    scale = [0.55, 0.85, 1.0, 1.0, 0.85, 0.6]
    for t in range(6):
        f = Cv(32, 32)
        rise = 1.4 * t
        for (ox, oy, r) in base:
            rr = r * scale[t]
            if rr < 1.8:
                continue
            f.puff(16 + ox * (0.6 + 0.12 * t), 20 + oy * (0.6 + 0.1 * t) - rise, rr, rr * 0.9, "bomb-1", "bomb-2", "bomb-3")
        f.outline_outside("ink-cool")
        if t >= 4:  # embers of ash rising
            for (ax, ay) in ((10, 8), (21, 6), (15, 4)):
                f.a[ay - t + 3 : ay - t + 5, ax : ax + 2] = col("bomb-1")
        frames.append(f)
    clean(frames)
    return frames
# --- steam 16x24, 6 frames @ 12 -----------------------------------------------------------------
def steam() -> list[Cv]:
    """Three puffs rise one after the other, widen, drift sideways and shrink away; the loop is seamless."""
    frames = []
    n = 6
    for t in range(n):
        f = Cv(16, 24)
        puffs = []
        for i in range(3):
            p = (t / n + i / 3.0) % 1.0
            y = 21.0 - 18.0 * p
            x = 8 + 2.6 * math.sin(2 * math.pi * (p + i * 0.37))
            r = (1.6 + 2.6 * min(p, 0.75) / 0.75) * (1.0 - 1.8 * max(0.0, p - 0.7))
            puffs.append((p, x, y, r))
        for p, x, y, r in sorted(puffs, key=lambda q: -q[0]):  # oldest (top) first, youngest in front
            if r >= 1.2:
                f.puff(x, y, r, r * 0.9, "rice", "steel-1", "steel-2")
        frames.append(f)
    clean(frames)
    return frames
# --- sparkle trail 8x8, 4 frames @ 16 -----------------------------------------------------------
def sparkle_trail() -> list[Cv]:
    pats = [
        ["........", "...1....", "...1....", ".11211..", "...1....", "...1....", "........", "........"],
        ["........", "........", "..1..1..", "...22...", "...22...", "..1..1..", "........", "........"],
        ["........", "........", "...1....", "..121...", "...1....", "........", "........", "........"],
        ["........", "........", "........", "...1....", "..1.1...", "...1....", "........", "........"],
    ]
    frames = []
    for p in pats:
        f = Cv(8, 8)
        for y, row in enumerate(p):
            for x, ch in enumerate(row):
                if ch == "1":
                    f.a[y, x] = col("gold-1")
                elif ch == "2":
                    f.a[y, x] = col("bulb-core")
        frames.append(f)
    return frames
# --- puddles 40x8 ---------------------------------------------------------------------------------
def puddle(kind: str, idle: bool) -> list[Cv]:
    teh = kind == "teh"
    body, shade, rim, hi = ("teh-2", "teh-3", "gula-melaka", "teh-1") if teh else ("coconut", "cream-2", "cream-3", "rice")
    rx = [7, 12, 16, 19]
    ry = [1.5, 2.3, 3.0, 3.4]
    count = 2 if idle else 4
    frames = []
    for t in range(count):
        f = Cv(40, 8)
        r_x, r_y = (19, 3.4) if idle else (rx[t], ry[t])
        m = f.ell(20, 4.2, r_x, r_y)
        f.a[m] = col(body)
        f.a[m & ~f.ell(19.2, 3.6, r_x * 0.94, r_y * 0.86)] = col(shade)
        f.rim(m, rim)
        if not teh:  # gula melaka swirls and cendol worms
            for (cx, cy, rr) in ((13, 4.4, 2.8), (25, 3.8, 2.4), (20, 5.0, 2.0)):
                if rr * 1.6 < r_x:
                    f.a[f.ell(cx, cy, rr, rr * 0.45) & m] = col("gula-melaka")
            for (x, y) in ((17, 3), (23, 5), (30, 4), (10, 3)):
                if abs(x - 20) < r_x - 2:
                    f.a[y : y + 1, x : x + 3] = col("cendol")
        glints = [(14, 2), (24, 4)] if (not idle or t == 0) else [(15, 3), (22, 2)]
        for (gx, gy) in glints:
            if abs(gx - 20) < r_x - 3:
                f.a[gy : gy + 1, gx : gx + 3] = col(hi)
        frames.append(f)
    clean(frames)
    return frames
# --- rain 4x8 and 8x4 -------------------------------------------------------------------------------
def rain_drop() -> list[Cv]:
    frames = []
    for t, ln in enumerate((5, 7, 6)):
        f = Cv(4, 8)
        f.a[8 - ln - 1 : 7, 1:3] = col("glass")
        f.a[8 - ln - 1 : 8 - ln + 1, 1:3] = col("glass-hi")
        f.a[6:8, 1:3] = col("glass-hi")
        frames.append(f)
    clean(frames, strays=False)
    return frames
def rain_splash() -> list[Cv]:
    pats = [
        ["........", "........", "..1111..", ".222222."],
        ["........", ".1....1.", "..1..1..", ".222222."],
        ["..1..1..", ".1....1.", "........", "22....22"],
        ["........", "........", "........", "22....22"],
    ]
    frames = []
    for p in pats:
        f = Cv(8, 4)
        for y, row in enumerate(p):
            for x, ch in enumerate(row[:8]):
                if ch == "1":
                    f.a[y, x] = col("glass-hi")
                elif ch == "2":
                    f.a[y, x] = col("glass")
        frames.append(f)
    return frames
# --- confetti 8x8, 6 frames @ 16 -----------------------------------------------------------------------
def confetti() -> list[Cv]:
    widths = [4, 3, 2, 1, 2, 3]
    shear = [0, 1, 1, 0, -1, -1]
    frames = []
    for t in range(6):
        f = Cv(8, 8)
        w = widths[t]
        for y in range(6):
            off = int(round(shear[t] * (y - 2.5) / 2.5))
            x0 = 4 - w // 2 + off
            for x in range(x0, x0 + w):
                if 0 <= x < 8:
                    f.a[1 + y, x] = col("steel-1" if t < 3 else "steel-2")
            if w >= 2 and 0 <= x0 + w - 1 < 8:
                f.a[1 + y, x0 + w - 1] = col("steel-3")
        frames.append(f)
    clean(frames, strays=False)
    return frames
# --- run dust 12x8, 4 frames @ 16 -----------------------------------------------------------------------
def run_dust() -> list[Cv]:
    frames = []
    for t in range(4):
        f = Cv(12, 8)
        for k, (ox, oy, r) in enumerate(((9.5, 5.0, 2.2), (6.0, 4.6, 1.9), (3.0, 4.2, 1.5))):
            rr = r * (1.0 + 0.18 * t) * (1.0 - 0.1 * k * (t / 3))
            if t == 3 and k == 2:
                continue
            f.puff(ox - 1.0 * t * (1 + 0.3 * k) + 1.5, oy - 0.5 * t, rr, rr * 0.85, "cream-1", "cream-2", "cream-3", rim=None)
        frames.append(f)
    clean(frames)
    return frames
# --- stun stars 24x12, 4 frames @ 10 --------------------------------------------------------------------
STAR = ["..4..", ".424.", "42124", ".424.", "..4.."]
def stun_stars() -> list[Cv]:
    frames = []
    for t in range(4):
        f = Cv(24, 12)
        stars = []
        for k in range(3):
            a = math.radians(t * 30 + k * 120)
            stars.append((6.5 * math.sin(a), math.cos(a), 12 + 8.5 * math.cos(a + math.pi / 2) * 0 + 8.5 * math.sin(a), 6 + 2.6 * math.cos(a)))
        for _, depth, x, y in sorted(stars, key=lambda s: s[1]):
            for j, row in enumerate(STAR):
                for i, ch in enumerate(row):
                    if ch == ".":
                        continue
                    px, py = int(round(x)) - 2 + i, int(round(y)) - 2 + j
                    if 0 <= px < 24 and 0 <= py < 12:
                        f.a[py, px] = col({"1": "bulb-core", "2": "gold-2", "4": "gold-4"}[ch])
        frames.append(f)
    clean(frames)
    return frames
# Each entry: builder, fps, anchor (the point that sits on the world position: ground contact or centre).
SHEETS = {
    "vfx_catch_puff": (catch_puff, 20, (12, 12)),
    "vfx_perfect_burst": (perfect_burst, 20, (16, 16)),
    "vfx_splat_dough": (lambda: splat("dough"), 16, (16, 11.5)),
    "vfx_splat_rice": (lambda: splat("rice"), 16, (16, 11.5)),
    "vfx_splat_glass": (splat_glass, 16, (16, 12)),
    "vfx_splat_generic": (lambda: splat("generic"), 16, (16, 11.5)),
    "vfx_explosion": (explosion, 20, (32, 32)),
    "vfx_soot_cloud": (soot_cloud, 12, (16, 16)),
    "vfx_steam": (steam, 12, (8, 23)),
    "vfx_sparkle_trail": (sparkle_trail, 16, (4, 4)),
    "vfx_puddle_teh_spread": (lambda: puddle("teh", False), 12, (20, 4)),
    "vfx_puddle_teh_idle": (lambda: puddle("teh", True), 4, (20, 4)),
    "vfx_puddle_cendol_spread": (lambda: puddle("cendol", False), 12, (20, 4)),
    "vfx_puddle_cendol_idle": (lambda: puddle("cendol", True), 4, (20, 4)),
    "vfx_rain_drop": (rain_drop, 12, (2, 4)),
    "vfx_rain_splash": (rain_splash, 12, (4, 3)),
    "vfx_confetti": (confetti, 16, (4, 4)),
    "vfx_run_dust": (run_dust, 16, (6, 7)),
    "vfx_stun_stars": (stun_stars, 10, (12, 6)),
}
ONE_SHOT = {"vfx_catch_puff", "vfx_perfect_burst", "vfx_splat_dough", "vfx_splat_rice", "vfx_splat_glass", "vfx_splat_generic",
            "vfx_explosion", "vfx_rain_splash", "vfx_puddle_teh_spread", "vfx_puddle_cendol_spread"}
# 20 fps clips have whole-hundredth frame delays, so their GIF is exact with loop false; the others keep loop true.
NO_LOOP = {"vfx_catch_puff", "vfx_perfect_burst", "vfx_explosion"}
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    for name, (builder, fps, anchor) in SHEETS.items():
        if args.only and name not in args.only:
            continue
        write(name, builder(), fps, anchor, loop=name not in NO_LOOP, out=args.out, one_shot=name in ONE_SHOT)
    return 0
if __name__ == "__main__":
    sys.exit(main())
