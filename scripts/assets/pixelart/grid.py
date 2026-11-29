"""Pixel-grid detection and snapping for AI-generated "pixel art".

Image models paint blocks that are roughly, not exactly, square and aligned. This module finds the
block size and phase per axis from where colour edges fall, then collapses every block to one pixel
(the most common colour of its centre), which removes the soft edges and noise inside blocks.

Method (the edge-phase idea also used by pixelwright and perfectPixel, written fresh here):
  1. Sum the colour step (OKLab distance) between neighbouring columns, and rows, into an edge profile.
  2. For each candidate block size p, take the complex sum of edge strengths at phase 2*pi*x/p.
     Its normalised length is the coherence: close to 1 when the edges sit on a lattice of period p.
     The true size and its divisors score high; its multiples do not.
  3. Take the largest coherence peak within 7% of the best one, refine it to 0.05%, and read the offset
     from the phase of the sum.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .palette import pack, srgb_to_oklab

EDGE_THRESHOLD = 0.05  # OKLab distance that counts as a colour step
MIN_SCALE = 2.0
MAX_SCALE = 64.0
PEAK_KEEP = 0.93  # accept peaks within this share of the best coherence
CENTRE_FRACTION = 0.6  # inner share of a block that votes for its colour


@dataclass(frozen=True)
class Axis:
    scale: float  # source pixels per native pixel
    offset: float  # position of a block boundary in source pixels (0 <= offset < scale)
    coherence: float  # 0..1, how well the edges sit on the lattice
    edges: int  # number of edge positions that carried evidence

    def as_dict(self) -> dict:
        return {"scale": round(self.scale, 3), "offset": round(self.offset, 3),
                "coherence": round(self.coherence, 3), "edges": self.edges}


@dataclass(frozen=True)
class Grid:
    x: Axis | None
    y: Axis | None

    @property
    def found(self) -> bool:
        return self.x is not None or self.y is not None

    def axes(self) -> tuple[Axis, Axis]:
        """(x, y) axes; an axis without evidence borrows the other's scale (offset 0)."""
        if self.x is None and self.y is None:
            unit = Axis(1.0, 0.0, 0.0, 0)
            return unit, unit
        x = self.x or Axis(self.y.scale, 0.0, 0.0, 0)  # type: ignore[union-attr]
        y = self.y or Axis(self.x.scale, 0.0, 0.0, 0)  # type: ignore[union-attr]
        return x, y

    def as_dict(self) -> dict:
        return {"x": self.x.as_dict() if self.x else None, "y": self.y.as_dict() if self.y else None}


def edge_profiles(rgb: np.ndarray, valid: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Edge strength per column boundary (length W-1) and row boundary (length H-1).

    `valid` (H, W bool) restricts the evidence to boundaries that touch at least one valid pixel,
    so a flat or vignetted background does not vote."""
    lab = srgb_to_oklab(rgb)
    dx = np.sqrt(((lab[:, 1:] - lab[:, :-1]) ** 2).sum(axis=2))
    dy = np.sqrt(((lab[1:, :] - lab[:-1, :]) ** 2).sum(axis=2))
    if valid is not None:
        dx = np.where(valid[:, 1:] | valid[:, :-1], dx, 0.0)
        dy = np.where(valid[1:, :] | valid[:-1, :], dy, 0.0)
    dx = np.where(dx > EDGE_THRESHOLD, np.minimum(dx, 0.5), 0.0)
    dy = np.where(dy > EDGE_THRESHOLD, np.minimum(dy, 0.5), 0.0)
    return dx.sum(axis=0), dy.sum(axis=1)


def _coherence(profile: np.ndarray, scales: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    positions = np.arange(1, len(profile) + 1, dtype=np.float64)  # boundary after pixel i sits at x = i + 1
    total = profile.sum()
    sums = np.empty(len(scales), dtype=np.complex128)
    for i, p in enumerate(scales):
        sums[i] = (profile * np.exp(2j * np.pi * positions / p)).sum()
    return np.abs(sums) / total, sums


def detect_axis(profile: np.ndarray, min_scale: float = MIN_SCALE, max_scale: float = MAX_SCALE) -> Axis | None:
    """Block size and phase for one axis, or None when the edges show no lattice."""
    n = len(profile)
    edges = int((profile > 0).sum())
    if edges < 8 or profile.sum() <= 0:
        return None
    max_scale = min(max_scale, n / 6.0)
    if max_scale <= min_scale:
        return None
    count = int(np.log(max_scale / min_scale) / np.log(1.01)) + 1
    scales = min_scale * 1.01 ** np.arange(count)
    coh, _ = _coherence(profile, scales)
    best = float(coh.max())
    # Local maxima within PEAK_KEEP of the best; the largest wins (divisors of the true size also peak).
    peaks = [
        i for i in range(len(scales))
        if coh[i] >= PEAK_KEEP * best
        and coh[i] >= coh[max(0, i - 3) : i + 4].max() - 1e-12
    ]
    pick = max(peaks, key=lambda i: scales[i])
    # Refine to 0.05% around the pick.
    fine = scales[pick] * (1.0 + np.arange(-150, 151) * 0.0001)
    fine = fine[(fine >= min_scale) & (fine <= max_scale)]
    fine_coh, fine_sum = _coherence(profile, fine)
    j = int(fine_coh.argmax())
    scale, coherence = float(fine[j]), float(fine_coh[j])
    # A whole-number block that fits as well as the fractional one wins.
    rounded = round(scale)
    if rounded >= min_scale and abs(rounded - scale) > 1e-6:
        r_coh, r_sum = _coherence(profile, np.array([float(rounded)]))
        if r_coh[0] >= coherence - 0.01:
            scale, coherence, fine_sum = float(rounded), float(r_coh[0]), r_sum
            j = 0
    if coherence < max(0.5, 2.8 / np.sqrt(edges)):
        return None
    offset = float((np.angle(fine_sum[j]) / (2 * np.pi) * scale) % scale)
    return Axis(scale=scale, offset=offset, coherence=coherence, edges=edges)


def _refit(profile: np.ndarray, scale: float) -> Axis:
    """Best lattice phase for an axis whose block size is taken from the other axis (within 3%)."""
    fine = scale * (1.0 + np.arange(-300, 301) * 0.0001)
    coh, sums = _coherence(profile, fine)
    j = int(coh.argmax())
    p = float(fine[j])
    return Axis(p, float((np.angle(sums[j]) / (2 * np.pi) * p) % p), float(coh[j]), int((profile > 0).sum()))


def detect_grid(rgb: np.ndarray, valid: np.ndarray | None = None) -> Grid:
    """Detect the block lattice. Blocks are square, so the two axes are reconciled: when one axis
    locked onto a divisor of the other's size (a common half-size false peak), or the two sizes differ
    by under 4%, both axes use the larger consistent size and re-fit only their phase."""
    px, py = edge_profiles(rgb, valid)
    ax, ay = detect_axis(px), detect_axis(py)
    if ax is not None and ay is not None:
        big, small = (ax, ay) if ax.scale >= ay.scale else (ay, ax)
        ratio = big.scale / small.scale
        whole = round(ratio)
        if whole >= 2 and abs(ratio - whole) / whole < 0.06:
            small_profile = py if small is ay else px
            refit = _refit(small_profile, big.scale)
            if refit.coherence >= 0.5 * big.coherence:
                ax, ay = (big, refit) if big is ax else (refit, big)
        elif abs(ratio - 1.0) < 0.04:
            mean = (ax.scale * ax.coherence + ay.scale * ay.coherence) / (ax.coherence + ay.coherence)
            ax, ay = _refit(px, mean), _refit(py, mean)
    return Grid(ax, ay)


def _cell_index(length: int, axis: Axis) -> tuple[np.ndarray, np.ndarray, int]:
    """For each source column/row: its cell index, whether it is in the cell centre, and the cell count."""
    start = (axis.offset % axis.scale) - axis.scale if axis.offset % axis.scale > 1e-9 else 0.0
    pos = (np.arange(length) + 0.5 - start) / axis.scale
    cell = np.floor(pos).astype(np.intp)
    frac = pos - cell
    width = max(CENTRE_FRACTION, min(1.0, 1.5 / axis.scale))
    inner = (frac >= 0.5 - width / 2) & (frac < 0.5 + width / 2)
    return cell, inner, int(cell.max()) + 1


def snap(rgb: np.ndarray, opaque: np.ndarray, grid: Grid) -> tuple[np.ndarray, np.ndarray]:
    """Collapse every grid block to one pixel.

    Returns (native_rgb uint8 (ny, nx, 3), native_opaque bool (ny, nx)). A block is opaque when at
    least half of its centre is; its colour is the most common colour (5 bits per channel) among the
    opaque centre pixels, averaged inside that bin."""
    gx, gy = grid.axes()
    h, w = rgb.shape[:2]
    cx, in_x, nx = _cell_index(w, gx)
    cy, in_y, ny = _cell_index(h, gy)
    sel = in_y[:, None] & in_x[None, :]
    ys, xs = np.nonzero(sel)
    cell = cy[ys] * nx + cx[xs]
    op = opaque[ys, xs]
    total = np.bincount(cell, minlength=nx * ny)
    opaque_count = np.bincount(cell, weights=op, minlength=nx * ny)
    # Cells with no centre pixel at all (tiny blocks) fall back to the cell's own first pixel.
    native_opaque = (opaque_count * 2 >= np.maximum(total, 1)) & (total > 0)

    pix = rgb[ys, xs][op]
    cell_op = cell[op]
    q = ((pix[:, 0].astype(np.int64) >> 3) << 10) | ((pix[:, 1].astype(np.int64) >> 3) << 5) | (pix[:, 2].astype(np.int64) >> 3)
    combined = cell_op.astype(np.int64) * 32768 + q
    uniq, counts = np.unique(combined, return_counts=True)
    ucell = uniq // 32768
    order = np.lexsort((counts, ucell))  # ascending by cell, then count
    last = np.r_[np.nonzero(np.diff(ucell[order]))[0], len(order) - 1]
    best_cell = ucell[order][last]
    best_key = (uniq % 32768)[order][last]
    chosen = np.full(nx * ny, -1, dtype=np.int64)
    chosen[best_cell] = best_key
    inside = q == chosen[cell_op]
    out = np.zeros((nx * ny, 3), dtype=np.float64)
    n_in = np.bincount(cell_op[inside], minlength=nx * ny)
    for c in range(3):
        out[:, c] = np.bincount(cell_op[inside], weights=pix[inside][:, c], minlength=nx * ny)
    out = out / np.maximum(n_in, 1)[:, None]
    native = np.clip(np.rint(out), 0, 255).astype(np.uint8).reshape(ny, nx, 3)
    return native, native_opaque.reshape(ny, nx) & (n_in.reshape(ny, nx) > 0)


def is_upscaled(rgb: np.ndarray, max_block: int = 8, tolerance: float = 0.005) -> tuple[int, int, int] | None:
    """Return (block, offset_x, offset_y) when the image is a whole-number nearest-neighbour enlargement
    (nearly every block x block cell is a single colour at some offset), else None. Used by check 9."""
    packed = pack(rgb)
    h, w = packed.shape
    for k in range(2, max_block + 1):
        for oy in range(k):
            for ox in range(k):
                hh, ww = (h - oy) // k * k, (w - ox) // k * k
                if hh < 2 * k or ww < 2 * k:
                    continue
                blocks = packed[oy : oy + hh, ox : ox + ww].reshape(hh // k, k, ww // k, k)
                flat = blocks.transpose(0, 2, 1, 3).reshape(hh // k, ww // k, k * k)
                non_uniform = (flat != flat[..., :1]).any(axis=2).mean()
                if non_uniform <= tolerance:
                    return k, ox, oy
    return None


__all__ = ["Axis", "Grid", "detect_axis", "detect_grid", "edge_profiles", "is_upscaled", "snap"]
