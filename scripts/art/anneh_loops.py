#!/usr/bin/env python3
"""Rebuild the looping Anneh sheets from locked pixels (task 07, critic round 1).
The model redraws face, moustache, hair, shirt shading and sarong chequers in every frame, so the generated loops boil at
8-20 fps. Every loop is rebuilt here so the character detail comes from ONE canonical frame and only the intended motion
changes. No new generation, no new colours beyond the palette the frame already uses (at most 24 colours per frame).
  anneh_pant       canonical frame 1: breathing (back and head rise 0, 1, 2, 1 px), breath puff, sweat drops
  anneh_amuk_idle  canonical frame 0: shake of the upper body and trembling hands by 1 px, rising steam puffs, sweat drops
  anneh_rapid_throw canonical frame 2: both arms are cut off the body, the near arm is stretched or pulled in at the shoulder
                   seam and the far arm swings; head, shirt and sarong are the canonical pixels in all four frames
  anneh_walk, anneh_idle_flip: head, shirt and sarong are stamped from a canonical frame (see `lock_frames`)
Usage: python scripts/art/anneh_loops.py --src DIR --out DIR
  --src: processed sheets straight from scripts/assets/process.py (written by anneh_build.py --out-dir), --out: the game sheets.
It reads only --src, so it can be run again and again. The sheet JSON is copied from --src unchanged.
"""
from __future__ import annotations
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

FW, FH = 64, 80
INK = (0x2B, 0x1B, 0x17)
CREAM = (0xFF, 0xF1, 0xD6)
CREAM2 = (0xF2, 0xD9, 0xAE)
GLASS_HI = (0xE6, 0xF7, 0xFF)
GLASS = (0xB8, 0xDC, 0xE8)


def load(path: Path) -> list[np.ndarray]:
    a = np.array(Image.open(path).convert("RGBA"))
    return [a[:, i * FW:(i + 1) * FW].copy() for i in range(a.shape[1] // FW)]


def save(path: Path, frames: list[np.ndarray]) -> None:
    out = np.zeros((FH, FW * len(frames), 4), np.uint8)
    for i, f in enumerate(frames):
        out[:, i * FW:(i + 1) * FW] = f
    Image.fromarray(out, "RGBA").save(path)


def main_component(fr: np.ndarray) -> np.ndarray:
    """Keep only the largest 8-connected opaque component (drops the model's loose specks)."""
    m = fr[..., 3] > 0
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if n <= 1:
        return fr.copy()
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    out = fr.copy()
    out[lab != (int(np.argmax(sizes)) + 1)] = 0
    return out


def band_shift_y(fr: np.ndarray, y0: int, y1: int, x0: int, x1: int, dy: int) -> np.ndarray:
    """Move the content of rows y0..y1-1 inside columns x0..x1-1 by dy rows (negative = up). The row at the seam
    (y1-1) is repeated when moving up and dropped when moving down, so the band stays attached to what is below it."""
    out = fr.copy()
    if dy == 0:
        return out
    seg = fr[y0:y1, x0:x1]
    new = np.zeros_like(seg)
    h = y1 - y0
    for k in range(h):
        if dy < 0:
            new[k] = seg[min(k - dy, h - 1)]
        elif k - dy >= 0:
            new[k] = seg[k - dy]
    out[y0:y1, x0:x1] = new
    return out


def shift_x(fr: np.ndarray, y0: int, y1: int, dx: int) -> np.ndarray:
    out = fr.copy()
    if dx == 0:
        return out
    seg = fr[y0:y1]
    new = np.zeros_like(seg)
    if dx > 0:
        new[:, dx:] = seg[:, :-dx]
    else:
        new[:, :dx] = seg[:, -dx:]
    out[y0:y1] = new
    return out


def put(fr: np.ndarray, x: int, y: int, rgb: tuple[int, int, int]) -> None:
    if 0 <= x < FW and 0 <= y < FH:
        fr[y, x] = (*rgb, 255)


def limit_colours(fr: np.ndarray, n: int = 24) -> np.ndarray:
    """Merge the rarest colours into their nearest neighbour until at most n colours are left."""
    out = fr.copy()
    while True:
        m = out[..., 3] > 0
        cols, counts = np.unique(out[m][:, :3], axis=0, return_counts=True)
        if len(cols) <= n:
            return out
        i = int(np.argmin(counts))
        rest = np.delete(cols, i, axis=0)
        j = int(np.argmin(((rest.astype(int) - cols[i].astype(int)) ** 2).sum(axis=1)))
        sel = m & (out[..., :3] == cols[i]).all(axis=2)
        out[sel, :3] = rest[j]


def fix_edges(fr: np.ndarray) -> np.ndarray:
    """Make every silhouette edge pixel ink (DESIGN check 8: at least 90% of edge pixels are outline). Pieces that were cut
    and moved can carry a fill colour on their new border."""
    out = fr.copy()
    m = out[..., 3] > 0
    pad = np.pad(m, 1, constant_values=False)
    edge = m & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    dark = (out[..., :3].astype(int).sum(axis=2) < 200)
    out[edge & ~dark] = (*INK, 255)
    return out


def drop(fr: np.ndarray, x: int, y: int) -> None:
    """A blue-white sweat drop, 2 px wide and 3 px tall (DESIGN: blue-white sweat drops)."""
    put(fr, x, y, GLASS_HI)
    put(fr, x, y + 1, GLASS_HI)
    put(fr, x + 1, y + 1, GLASS)
    put(fr, x, y + 2, GLASS)
    put(fr, x + 1, y + 2, GLASS)


def puff(fr: np.ndarray, x: int, y: int, size: int) -> None:
    """A small cartoon steam or breath puff: cream fill with a 1 px ink outline (size 1 = 3x3 fill, 2 = 4x4 fill)."""
    n = 2 + size
    for yy in range(-1, n + 1):
        for xx in range(-1, n + 1):
            corner = xx in (-1, n) and yy in (-1, n)
            if corner:
                continue
            edge = xx in (-1, n) or yy in (-1, n)
            put(fr, x + xx, y + yy, INK if edge else (CREAM if (xx + yy) % 3 else CREAM2))


def silhouette_height(fr: np.ndarray) -> int:
    rows = np.nonzero((fr[..., 3] > 0).any(axis=1))[0]
    return int(rows.max() - rows.min() + 1) if len(rows) else 0


def squash_frames(heights: list[int], tol: int = 2) -> list[int]:
    """Frames outside the 2 px height window that holds most frames (same rule as anneh_build.py)."""
    best = max(range(min(heights), max(heights) + 1), key=lambda lo: (sum(lo <= h <= lo + tol for h in heights), -lo))
    return [i for i, h in enumerate(heights) if not best <= h <= best + tol]


# ---------------------------------------------------------------- pant
def build_pant(src: list[np.ndarray]) -> list[np.ndarray]:
    base = limit_colours(main_component(src[1]), 21)  # room for the drawn glass and cream colours
    seam = 46
    rise = [0, -1, -2, -1]
    frames = []
    for i, dy in enumerate(rise):
        f = band_shift_y(base, 0, seam, 0, FW, dy)
        if i == 0:
            drop(f, 61, 33)
        elif i == 1:
            drop(f, 62, 37)
        elif i == 2:
            puff(f, 60, 40, 2)
            drop(f, 61, 47)
        else:
            puff(f, 60, 41, 1)
            drop(f, 62, 29)
        frames.append(limit_colours(f))  # no-op unless the drawn colours pushed it past 24
    return frames


# ---------------------------------------------------------------- amuk idle
def build_amuk_idle(src: list[np.ndarray]) -> list[np.ndarray]:
    base = limit_colours(main_component(src[0]), 21)
    seam = 48
    dxs = [-1, 1, -1, 1]
    lefthand = [0, -1, 0, -1]
    righthand = [-1, 0, -1, 0]
    frames = []
    for i in range(4):
        f = band_shift_y(base, 0, 31, 0, 20, lefthand[i])
        f = band_shift_y(f, 0, 31, 46, FW, righthand[i])
        f = shift_x(f, 0, seam, dxs[i])
        # rising steam puffs above both ears, and flying sweat drops
        up = [0, 3, 6, 9][i]
        puff(f, 16 - i, 14 - up // 2, 0 if i in (2, 3) else 1)
        puff(f, 48 + i, 14 - up // 2, 1 if i in (2, 3) else 0)
        drop(f, 6 + 3 * i, 8 + 2 * i) if i < 3 else drop(f, 55, 12)
        frames.append(limit_colours(f))  # no-op unless the drawn colours pushed it past 24
    return frames


# ---------------------------------------------------------------- rapid throw
def swing_piece(base: np.ndarray, rect: tuple[int, int, int, int], side: str, dx: int, dy: int) -> np.ndarray:
    """Cut the arm piece inside rect (x0, y0, x1, y1) off the body and put it back swung: dy tilts it about the seam
    (the far end moves dy rows, a column halfway moves dy/2), dx pushes it out (right piece: dx > 0 stretches the arm, a
    gap at the seam is filled with the seam column; left piece: dx < 0 stretches)."""
    x0, y0, x1, y1 = rect
    out = base.copy()
    out[y0:y1, x0:x1] = 0
    w = x1 - x0
    cols = range(x0, x1) if side == "right" else range(x1 - 1, x0 - 1, -1)
    seam_col = None
    for k, x in enumerate(cols):
        d = k + 1
        sy = int(round(dy * d / w))
        col = base[y0:y1, x]
        ys = np.nonzero(col[:, 3] > 0)[0]
        if seam_col is None:
            seam_col = (x, sy)
        for y in ys:
            ty, tx = y0 + y + sy, x + dx
            if 0 <= ty < FH and 0 <= tx < FW:
                out[ty, tx] = col[y]
    # fill the gap the stretch opens at the seam
    gap = range(0, dx) if side == "right" and dx > 0 else (range(dx, 0) if side == "left" and dx < 0 else range(0))
    if len(gap):
        x, sy = seam_col
        col = base[y0:y1, x]
        for g in gap:
            gx = (x + g) if side == "right" else (x + g + 0)
            for y in np.nonzero(col[:, 3] > 0)[0]:
                ty = y0 + y + sy
                if 0 <= ty < FH and 0 <= gx < FW and out[ty, gx, 3] == 0:
                    out[ty, gx] = col[y]
    return out


def build_rapid_throw(src: list[np.ndarray]) -> list[np.ndarray]:
    base = limit_colours(main_component(src[1]), 21)
    near = (47, 28, FW, 46)
    far = (0, 40, 16, 53)
    near_dx, near_dy = [2, -1, -4, -2], [-2, 1, 4, 2]
    far_dx, far_dy = [-1, 0, 1, 0], [2, 0, -3, -1]
    sway = [1, 0, -1, 0]
    frames = []
    for i in range(4):
        f = swing_piece(base, near, "right", near_dx[i], near_dy[i])
        f = swing_piece(f, far, "left", far_dx[i], far_dy[i])
        f = shift_x(f, 0, 48, sway[i])
        up = [0, 2, 4, 6][i]
        puff(f, 14 - i, 18 - up // 2, 1 if i % 2 else 0)
        puff(f, 47 + i, 18 - up // 2, 0 if i % 2 else 1)
        drop(f, 9 + 2 * i, 10 + 3 * i) if i < 3 else drop(f, 55, 15)
        frames.append(limit_colours(f))
    return frames


# ---------------------------------------------------------------- walk
def shear_x(base: np.ndarray, rect: tuple[int, int, int, int], hand_dx: float) -> np.ndarray:
    """Swing a hanging arm about its top row: row y of the piece moves sideways by hand_dx * (y - y0) / (y1 - 1 - y0)."""
    x0, y0, x1, y1 = rect
    out = base.copy()
    out[y0:y1, x0:x1] = 0
    for y in range(y0, y1):
        sx = int(round(hand_dx * (y - y0) / max(1, y1 - 1 - y0)))
        for x in np.nonzero(base[y, x0:x1, 3] > 0)[0]:
            tx = x0 + x + sx
            if 0 <= tx < FW:
                out[y, tx] = base[y, x0 + x]
    return out


def paste_behind(dst: np.ndarray, piece: np.ndarray, rect: tuple[int, int, int, int], dx: int, dy: int) -> None:
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        for x in range(x0, x1):
            if piece[y, x, 3] == 0:
                continue
            ty, tx = y + dy, x + dx
            if 0 <= ty < FH and 0 <= tx < FW and dst[ty, tx, 3] == 0:
                dst[ty, tx] = piece[y, x]


def build_walk(src: list[np.ndarray]) -> list[np.ndarray]:
    base = main_component(src[0])
    f1_rect, f2_rect = (10, 70, 21, 80), (39, 74, 54, 80)  # the back foot and the front foot of the canonical stride
    trail_rect = (8, 58, 24, 80)  # the sarong hem that trails behind the back leg (it contains the back foot)
    near_arm, far_arm = (10, 44, 22, 60), (41, 42, 54, 53)
    bob = [0, 1, 0, 0, 1, 0]
    near_dx = [0, 3, 8, 11, 8, 3]
    far_dx = [0, -2, -5, -7, -5, -2]
    far_dy = [0, 1, 2, 3, 2, 1]
    trail_dx = [0, 9, 17, 0, 9, 17]  # the trailing hem follows the swinging back leg and drops again at the next contact
    feet1 = [(0, 0), (9, -3), (17, -3), (26, 0), (17, 0), (9, 0)]
    feet2 = [(0, 0), (-9, 0), (-17, 0), (-26, 0), (-17, -3), (-9, -3)]
    cut = np.zeros((FH, FW), bool)
    for x0, y0, x1, y1 in (trail_rect, f1_rect, f2_rect):
        cut[y0:y1, x0:x1] = True
    f1_mask = np.zeros((FH, FW), bool)
    f1_mask[f1_rect[1]:f1_rect[3], f1_rect[0]:f1_rect[2]] = True
    f2_mask = np.zeros((FH, FW), bool)
    f2_mask[f2_rect[1]:f2_rect[3], f2_rect[0]:f2_rect[2]] = True
    hem_mask = cut & ~f1_mask & ~f2_mask
    body0 = base.copy()
    body0[cut] = 0

    def piece(mask: np.ndarray) -> np.ndarray:
        p = base.copy()
        p[~mask] = 0
        return p

    def paste(dst: np.ndarray, p: np.ndarray, dx: int, dy: int) -> None:
        ys, xs = np.nonzero(p[..., 3] > 0)
        for y, x in zip(ys, xs):
            ty, tx = y + dy, x + dx
            if 0 <= ty < FH and 0 <= tx < FW and dst[ty, tx, 3] == 0:
                dst[ty, tx] = p[y, x]

    hem, foot1, foot2 = piece(hem_mask), piece(f1_mask), piece(f2_mask)
    frames = []
    for i in range(6):
        f = shear_x(body0, near_arm, near_dx[i])
        f = swing_piece(f, far_arm, "right", far_dx[i], far_dy[i])
        f = band_shift_y(f, 0, 64, 0, FW, bob[i])
        paste(f, hem, trail_dx[i], 0)
        paste(f, foot1, *feet1[i])
        paste(f, foot2, *feet2[i])
        frames.append(fix_edges(limit_colours(f)))
    return frames

# ---------------------------------------------------------------- idle flip
SKIN = (0xD9, 0x91, 0x4A)
SKIN_SH = (0xC9, 0x77, 0x3A)
DOUGH = (0xFF, 0xE3, 0xA1)
DOUGH_SH = (0xF2, 0xB6, 0x5E)


def _mask_line(pts: list[tuple[float, float]], width: int) -> np.ndarray:
    from PIL import ImageDraw
    im = Image.new("L", (FW, FH), 0)
    d = ImageDraw.Draw(im)
    d.line(pts, fill=255, width=width)
    r = width / 2
    for x, y in pts:
        d.ellipse([x - r + 0.5, y - r + 0.5, x + r - 0.5, y + r - 0.5], fill=255)
    return np.array(im) > 0


def _edge_below_right(m: np.ndarray) -> np.ndarray:
    below = np.zeros_like(m)
    below[:-1] = ~m[1:]
    below[-1] = True
    right = np.zeros_like(m)
    right[:, :-1] = ~m[:, 1:]
    right[:, -1] = True
    return m & (below | right)


def paint(fr: np.ndarray, m: np.ndarray, fill: tuple, shade: tuple, outline: bool = True) -> None:
    if outline:
        ring = ndimage.binary_dilation(m, structure=ndimage.generate_binary_structure(2, 1)) & ~m
        fr[ring] = (*INK, 255)
    fr[m] = (*fill, 255)
    fr[_edge_below_right(m)] = (*shade, 255)


def draw_arm(fr: np.ndarray, shoulder: tuple, elbow: tuple, hand: tuple) -> np.ndarray:
    """Rolled-sleeve upper arm (cream) and bare forearm with a fist (skin). Returns the hand disc mask."""
    upper = _mask_line([shoulder, elbow], 4)
    fore = _mask_line([elbow, hand], 3)
    fist = _mask_line([hand, hand], 4)
    paint(fr, fore | fist, SKIN, SKIN_SH)
    paint(fr, upper, CREAM, CREAM2)
    return fist


def draw_dough(fr: np.ndarray, cx: float, cy: float, rx: float, ry: float, tilt: float = 0.0, sag: float = 0.0) -> None:
    yy, xx = np.mgrid[0:FH, 0:FW]
    c, s = np.cos(tilt), np.sin(tilt)
    u = (xx - cx) * c + (yy - cy) * s
    v = -(xx - cx) * s + (yy - cy) * c
    v = v - sag * (1 - (u / rx) ** 2)  # the dough sags between the hands
    m = (u / rx) ** 2 + (v / ry) ** 2 <= 1.0
    paint(fr, m, DOUGH, DOUGH_SH)


def draw_shirt(fr: np.ndarray) -> None:
    m = np.zeros((FH, FW), bool)
    for y in range(37, 53):
        t = (y - 37) / 15
        m[y, int(round(17 + 4 * t)):int(round(47 - 5 * t))] = True
    ring = ndimage.binary_dilation(m, structure=ndimage.generate_binary_structure(2, 1)) & ~m
    ring[:37] = False
    fr[ring & (fr[..., 3] == 0)] = (*INK, 255)
    fr[m] = (*CREAM, 255)
    fr[m & np.roll(~m, 3, axis=1)] = (*CREAM, 255)
    right = m.copy()
    right[:, :39] = False
    fr[right & m] = (*CREAM2, 255)
    for k, (y, x0, x1) in enumerate([(37, 29, 36), (38, 30, 35), (39, 31, 34), (40, 32, 33)]):
        fr[y, x0:x1] = (*SKIN, 255)
    for x, y in [(25, 43), (26, 43), (27, 43), (25, 44), (25, 45), (26, 45), (27, 45), (27, 44)]:
        fr[y, x] = (*CREAM2, 255)


def build_idle_flip(src: list[np.ndarray]) -> list[np.ndarray]:
    ref = src[5]
    head = np.zeros_like(ref)
    head[16:37, 16:47] = ref[16:37, 16:47]
    legs = np.zeros_like(ref)
    legs[53:] = ref[53:]
    body = limit_colours(np.where(((head[..., 3] > 0) | (legs[..., 3] > 0))[..., None], ref, 0).astype(np.uint8), 18)
    # per frame: (left arm shoulder->elbow->hand, right arm, dough (cx, cy, rx, ry, tilt, sag), dough over the arms, body dy)
    L, R = (19, 40), (45, 40)
    poses = [
        ((L, (13, 41), (12, 46)), (R, (51, 41), (52, 46)), (32, 44, 19, 5, 0.0, 2.0), True, 0),   # stretch
        ((L, (14, 33), (15, 25)), (R, (46, 31), (49, 24)), (50, 13, 9, 3, -0.7, 0.0), False, -1),  # toss
        ((L, (12, 31), (10, 22)), (R, (52, 31), (54, 22)), (32, 6, 14, 2, 0.0, 0.0), False, -2),  # apex, up on toes
        ((L, (16, 31), (20, 20)), (R, (48, 31), (45, 20)), (35, 12, 12, 3, 0.25, 0.0), False, -1),  # falling
        ((L, (14, 42), (17, 47)), (R, (50, 42), (47, 47)), (32, 46, 16, 5, 0.0, 2.0), True, 1),   # catch, knees bend
        ((L, (12, 41), (11, 45)), (R, (52, 41), (53, 45)), (32, 44, 21, 5, 0.0, 3.0), True, 0),   # show-off, wide
    ]
    frames = []
    for la, ra, dough, held, dy in poses:
        f = body.copy()
        draw_shirt(f)
        fl = draw_arm(f, *la)
        fr_ = draw_arm(f, *ra)
        draw_dough(f, *dough)
        if held:  # fists on top of the dough ends
            for fist, hand in ((fl, la[2]), (fr_, ra[2])):
                f[fist] = (*SKIN, 255)
        f = band_shift_y(f, 0, 58, 0, FW, dy)
        frames.append(limit_colours(f))
    return frames


SHEETS = {"anneh_pant": build_pant, "anneh_amuk_idle": build_amuk_idle, "anneh_rapid_throw": build_rapid_throw,
          "anneh_walk": build_walk, "anneh_idle_flip": build_idle_flip}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("sheets", nargs="*")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for name, fn in SHEETS.items():
        if a.sheets and name not in a.sheets:
            continue
        frames = fn(load(a.src / f"{name}.png"))
        save(a.out / f"{name}.png", frames)
        meta = json.loads((a.src / f"{name}.json").read_text(encoding="utf-8"))
        meta["squashFrames"] = squash_frames([silhouette_height(f) for f in frames])
        (a.out / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("rebuilt", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
