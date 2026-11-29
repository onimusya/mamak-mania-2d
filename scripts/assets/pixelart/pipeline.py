"""The cleanup pipeline: generated image -> palette-locked, frame-aligned sheet plus JSON.

Steps (DESIGN.md section 15 and task 05):
  1. background removal (flood fill from the border on the key colour) and fringe clearing
  2. grid detection and snap: one pixel per detected block (`grid.py`)
  3. palette lock to DESIGN section 4 (nearest in OKLab)
  4. slice a horizontal strip into frames (quietest column near each equal split)
  5. size and align: one scale for the sheet, content boxes snapped to whole target pixels,
     feet baseline (or centre) and anchor shared by every frame, optional height normalisation
  6. resample to the frame size by weighted vote among palette colours (no in-between colours)
  7. cleanup: stray pixels, 1 px ink outline on the silhouette, per-frame colour limit
  8. write `<name>.png` (RGBA strip, 0 px padding) and `<name>.json` (DESIGN section 15.2)
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from . import analysis, bg, grid as gridmod, meta as metamod
from .palette import Palette

DARK_LIGHTNESS = 0.35  # a palette colour can serve as an outline when it is this dark (OKLab L) ...
DARK_CHROMA = 0.075  # ... and this neutral (ink-warm, ink-cool, shadow, night, bomb, hair-black, text-dark)
EDGE_DARK_SHARE = 0.15  # an edge pixel takes a dark colour when this share of its samples is dark
SUBSAMPLES = 4
WEIGHTS_1D = np.array([1.0, 2.0, 2.0, 1.0], dtype=np.float32)
MAX_HEIGHT_FIX = 0.15  # largest per-frame size change height normalisation may make


class PipelineError(Exception):
    """A problem the user can fix (bad input, empty frame, ...)."""


@dataclass
class Options:
    name: str
    kind: str
    frame_size: tuple[int, int]
    frames: int = 1
    fps: float = 12
    loop: bool = True
    key: str = "auto"  # background key colour: auto, none, magenta, #RRGGBB
    key_tol: float = 0.12
    key_enclosed: int = 0  # also clear key-coloured pockets of at most this many px that do not touch the border (gaps between letters)
    key_holes: bool = False  # also clear enclosed key-coloured gaps (arm, tray and head of a generated character)
    margin: int = 1  # transparent margin kept above and below the content (px)
    margin_x: int | None = None  # left and right margin; default 0 for characters (wide strides), else `margin`
    content_size: tuple[int, int] | None = None  # box the content must fit in, e.g. 48x56 for Ali (tray top near y = 8)
    fit: str = "contain"  # contain (keep aspect) | exact (fill the frame, for 9-slice panels)
    align: str | None = None  # bottom | centre; default by kind
    scale: float | None = None  # fixed native pixels per target pixel (default: fit the biggest frame)
    outline: bool = True
    ground: bool | None = None  # write `ground` into the JSON; default by kind and name
    normalize_height: bool | None = None  # default on for ground characters
    squash: list[int] = field(default_factory=list)
    max_colours: int | None = None  # default by kind
    anchor: tuple[float, float] | None = None
    stretch_limit: float = 0.06  # background fit: largest aspect stretch before cropping


@dataclass
class Result:
    rgba: np.ndarray  # (fh, fw * frames, 4) uint8
    meta: dict
    report: dict


# --- resampling -------------------------------------------------------------------------------

def resample(nidx: np.ndarray, region: tuple[float, float, float, float], size: tuple[int, int],
             n_colours: int, dark_ids: np.ndarray, bounds: tuple[int, int] | None = None, rows_per_chunk: int = 32):
    """Weighted-vote downsample of a palette-index image (-1 = transparent).

    `region` is (x0, y0, w, h) in native pixels mapped onto the (tw, th) target. Each target pixel takes
    4 x 4 samples (centre weighted); the most voted palette colour wins and the pixel is opaque when at
    least half of its sample weight is opaque. `bounds` limits sampling to native columns [c0, c1).
    Returns dict(idx, opaque, dark_share, dark_best)."""
    ny, nx = nidx.shape
    tw, th = size
    x0, y0, rw, rh = region
    step_x, step_y = rw / tw, rh / th
    lookup = np.where(nidx < 0, n_colours, nidx).astype(np.int32)
    c0, c1 = bounds if bounds is not None else (0, nx)
    idx = np.full((th, tw), -1, dtype=np.int16)
    opaque = np.zeros((th, tw), dtype=bool)
    dark_share = np.zeros((th, tw), dtype=np.float32)
    dark_best = np.full((th, tw), -1, dtype=np.int16)
    total_weight = float(WEIGHTS_1D.sum() ** 2)
    xs_all = []
    for i in range(SUBSAMPLES):
        xs = np.floor(x0 + (np.arange(tw) + (i + 0.5) / SUBSAMPLES) * step_x).astype(np.intp)
        outside = (xs < c0) | (xs >= c1)
        xs_all.append((np.clip(xs, 0, nx - 1), outside))
    for r0 in range(0, th, rows_per_chunk):
        r1 = min(th, r0 + rows_per_chunk)
        rows = np.arange(r1 - r0)[:, None]
        cols = np.arange(tw)[None, :]
        votes = np.zeros((r1 - r0, tw, n_colours + 1), dtype=np.float32)
        for j in range(SUBSAMPLES):
            ys = np.floor(y0 + (np.arange(r0, r1) + (j + 0.5) / SUBSAMPLES) * step_y).astype(np.intp)
            y_out = (ys < 0) | (ys >= ny)
            ys = np.clip(ys, 0, ny - 1)
            for i in range(SUBSAMPLES):
                xs, x_out = xs_all[i]
                picked = lookup[ys[:, None], xs[None, :]]
                picked = np.where(y_out[:, None] | x_out[None, :], n_colours, picked)
                votes[rows, cols, picked] += WEIGHTS_1D[j] * WEIGHTS_1D[i]
        clear = votes[..., n_colours]
        solid = clear < total_weight / 2
        colour_votes = votes[..., :n_colours]
        idx[r0:r1] = np.where(solid, colour_votes.argmax(axis=2), -1)
        opaque[r0:r1] = solid
        if len(dark_ids):
            dv = colour_votes[..., dark_ids]
            dark_best[r0:r1] = dark_ids[dv.argmax(axis=2)]
            dark_share[r0:r1] = dv.sum(axis=2) / np.maximum(total_weight - clear, 1e-6)
    return {"idx": idx, "opaque": opaque, "dark_share": dark_share, "dark_best": dark_best}


# --- cleanup steps ----------------------------------------------------------------------------

def remove_strays(idx: np.ndarray) -> tuple[np.ndarray, int]:
    stray = analysis.stray_pixels(idx >= 0)
    out = idx.copy()
    out[stray] = -1
    return out, int(stray.sum())


def apply_outline(idx: np.ndarray, palette: Palette, dark_share: np.ndarray | None = None,
                  dark_best: np.ndarray | None = None) -> tuple[np.ndarray, int]:
    """Give every silhouette edge pixel an outline colour.

    First preference: an edge pixel whose samples held enough dark palette colour takes the most voted
    one (keeps drawn outlines). Everything still failing the `outline_ok` rule becomes ink-warm or ink-cool."""
    out = idx.copy()
    opaque = out >= 0
    changed = 0
    if dark_share is not None and dark_best is not None:
        edge = analysis.edge_mask(opaque)
        take = edge & (dark_share >= EDGE_DARK_SHARE) & (dark_best >= 0)
        changed += int((out[take] != dark_best[take]).sum())
        out[take] = dark_best[take]
    # Turning one pixel into ink can make a neighbour "no longer the darkest", so repeat until stable
    # (inks always pass, so this ends within a few rounds).
    for _ in range(6):
        rgb = palette.rgb[np.where(out >= 0, out, 0)]
        edge, ok = analysis.outline_ok(rgb, out >= 0, palette)
        bad = edge & ~ok
        if not bad.any():
            break
        ink = analysis.ink_for(rgb, palette)
        out[bad] = ink[bad]
        changed += int(bad.sum())
    return out, changed


def limit_colours(idx: np.ndarray, palette: Palette, limit: int) -> tuple[np.ndarray, int]:
    """Merge the least used colour into its nearest used colour until at most `limit` remain."""
    out = idx.copy()
    merged = 0
    while True:
        used = np.unique(out[out >= 0])
        if len(used) <= limit:
            return out, merged
        counts = np.array([(out == u).sum() for u in used])
        victim = used[counts.argmin()]
        others = used[used != victim]
        d = ((palette.lab[others] - palette.lab[victim]) ** 2).sum(axis=1)
        out[out == victim] = others[d.argmin()]
        merged += 1


# --- slicing and sizing -----------------------------------------------------------------------

def find_cuts(opaque: np.ndarray, frames: int) -> list[int]:
    """Column boundaries [0, c1, ..., nx]: for each equal split, the quietest column within +-20% of a frame."""
    nx = opaque.shape[1]
    if frames == 1:
        return [0, nx]
    cell = nx / frames
    columns = opaque.sum(axis=0)
    cuts = [0]
    for k in range(1, frames):
        expected = k * cell
        lo, hi = int(expected - 0.2 * cell), int(expected + 0.2 * cell) + 1
        window = np.arange(max(lo, cuts[-1] + 1), min(hi, nx - 1))
        if len(window) == 0:
            cuts.append(int(round(expected)))
            continue
        best = min(window, key=lambda c: (columns[c], abs(c - expected)))
        cuts.append(int(best))
    cuts.append(nx)
    return cuts


def content_box(opaque: np.ndarray, min_share: float = 0.02) -> tuple[int, int, int, int] | None:
    """(left, top, right, bottom) inclusive of the opaque content, ignoring specks under 2% of the largest part."""
    labels, sizes = analysis.island_sizes(opaque)
    if len(sizes) < 2:
        return None
    keep = sizes >= max(4, min_share * sizes[1:].max())
    keep[0] = False
    mask = keep[labels]
    if not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


# --- the pipeline -----------------------------------------------------------------------------

def process_image(rgb: np.ndarray, opts: Options, palette: Palette | None = None) -> Result:
    started = time.perf_counter()
    palette = palette or Palette()
    if opts.kind not in metamod.KINDS or opts.kind == "reference":
        raise PipelineError(f"unknown kind '{opts.kind}' (use one of {', '.join(k for k in metamod.KINDS if k != 'reference')})")
    if opts.kind == "background":
        return _process_background(rgb, opts, palette, started)
    return _process_sprites(rgb, opts, palette, started)


def _native(rgb: np.ndarray, key: str, key_tol: float, report: dict, enclosed: int = 0, key_holes: bool = False):
    opaque, key_colour = bg.source_opacity(rgb, key, key_tol, enclosed, key_holes)
    report["key"] = list(key_colour) if key_colour else None
    report["sourceOpaqueShare"] = round(float(opaque.mean()), 4)
    if not opaque.any():
        raise PipelineError("nothing left after background removal; check --key")
    grid = gridmod.detect_grid(rgb, opaque if key_colour else None)
    report["grid"] = grid.as_dict()
    native, native_opaque = gridmod.snap(rgb, opaque, grid)
    if key_colour is not None:
        native_opaque = bg.defringe(native, native_opaque, key_colour, tol=0.15)
    report["nativeSize"] = [int(native.shape[1]), int(native.shape[0])]
    return native, native_opaque


def _process_sprites(rgb: np.ndarray, opts: Options, palette: Palette, started: float) -> Result:
    fw, fh = opts.frame_size
    report: dict = {"name": opts.name, "kind": opts.kind, "warnings": []}
    if opts.key == "none":
        raise PipelineError("sprites need a background key (auto, magenta, #RRGGBB); use kind background for opaque art")
    native, nopaque = _native(rgb, opts.key, opts.key_tol, report, opts.key_enclosed, opts.key_holes)
    nidx = palette.nearest(native).astype(np.int16)
    nidx[~nopaque] = -1
    chroma = np.hypot(palette.lab[:, 1], palette.lab[:, 2])
    dark_ids = np.nonzero((palette.lab[:, 0] <= DARK_LIGHTNESS) & (chroma <= DARK_CHROMA))[0].astype(np.int64)

    cuts = find_cuts(nopaque, opts.frames)
    boxes = []
    for i in range(opts.frames):
        box = content_box(nopaque[:, cuts[i] : cuts[i + 1]])
        if box is None:
            raise PipelineError(f"frame {i} is empty after slicing (cuts at {cuts})")
        boxes.append((box[0] + cuts[i], box[1], box[2] + cuts[i], box[3]))
    widths = np.array([b[2] - b[0] + 1 for b in boxes], dtype=np.float64)
    heights = np.array([b[3] - b[1] + 1 for b in boxes], dtype=np.float64)
    report["cuts"] = cuts
    report["contentNative"] = [[int(w), int(h)] for w, h in zip(widths, heights)]

    margin = opts.margin
    margin_x = opts.margin_x if opts.margin_x is not None else (0 if opts.kind == "character" else margin)
    aw, ah = fw - 2 * margin_x, fh - 2 * margin
    if opts.content_size is not None:
        aw, ah = min(aw, opts.content_size[0]), min(ah, opts.content_size[1])
    if aw < 1 or ah < 1:
        raise PipelineError("margin leaves no room inside the frame")
    align = opts.align or ("bottom" if opts.kind == "character" else "centre")
    ground = opts.ground if opts.ground is not None else (
        metamod.is_ground(opts.kind, opts.name, None) if opts.frames > 1 else None)
    normalise = opts.normalize_height if opts.normalize_height is not None else bool(ground and opts.frames > 1)

    # Target content size per frame, in whole pixels.
    if opts.fit == "exact":
        tw_list = [aw] * opts.frames
        th_list = [ah] * opts.frames
    else:
        scale = opts.scale or max(float((widths / aw).max()), float((heights / ah).max()))
        report["nativePerTargetPixel"] = round(float(scale), 4)
        th_list = [max(1, min(ah, int(round(h / scale)))) for h in heights]
        if normalise:
            # One common height for the non-squash frames: the median, lowered until every frame still
            # fits the content width at its own aspect ratio.
            steady = [i for i in range(opts.frames) if i not in opts.squash] or list(range(opts.frames))
            median = int(round(float(np.median([th_list[i] for i in steady]))))
            width_limit = min(int(np.floor(aw * heights[i] / widths[i])) for i in steady)
            target = max(1, min(median, width_limit, ah))
            for i in steady:
                h = th_list[i]
                if abs(h - target) <= 1:
                    continue
                if abs(h - target) / target > MAX_HEIGHT_FIX:
                    report["warnings"].append(f"frame {i}: height {h}px vs common {target}px is more than {MAX_HEIGHT_FIX:.0%} apart, not normalised")
                    continue
                th_list[i] = target
                report["warnings"].append(f"frame {i}: height {h}px normalised to {target}px")
        tw_list = []
        for i in range(opts.frames):
            per_pixel = heights[i] / th_list[i]
            w = max(1, int(round(widths[i] / per_pixel)))
            if w > aw:  # keep inside the frame: shrink the whole frame instead
                th_list[i] = max(1, int(np.floor(th_list[i] * aw / w)))
                w = aw
                report["warnings"].append(f"frame {i}: content wider than the frame, scaled down to {th_list[i]}px high")
            tw_list.append(w)

    sheet_idx = np.full((fh, fw * opts.frames), -1, dtype=np.int16)
    frame_reports = []
    outline_changes = stray_total = merged_total = 0
    limit = opts.max_colours if opts.max_colours is not None else metamod.COLOUR_LIMITS.get(opts.kind)
    for i, (l, t, r, b) in enumerate(boxes):
        tw, th = tw_list[i], th_list[i]
        sx, sy = widths[i] / tw, heights[i] / th
        left = (fw - tw) // 2
        top = (fh - margin - th) if align == "bottom" else (fh - th) // 2
        region = (l - left * sx, t - top * sy, fw * sx, fh * sy)
        res = resample(nidx, region, (fw, fh), len(palette), dark_ids, bounds=(cuts[i], cuts[i + 1]))
        idx, strays = remove_strays(res["idx"])
        stray_total += strays
        if opts.outline:
            idx, changed = apply_outline(idx, palette, res["dark_share"], res["dark_best"])
            outline_changes += changed
        if limit is not None:
            idx, merged = limit_colours(idx, palette, limit)
            merged_total += merged
        sheet_idx[:, i * fw : (i + 1) * fw] = idx
        frame_reports.append({"contentTarget": [tw, th], "nativePerPixel": [round(float(sx), 3), round(float(sy), 3)],
                              "colours": int(len(np.unique(idx[idx >= 0])))})
    report["frames"] = frame_reports
    report["strayPixelsRemoved"] = stray_total
    report["outlinePixelsSet"] = outline_changes
    report["coloursMerged"] = merged_total
    report["align"] = align

    rgba = _compose(sheet_idx, palette)
    anchor = opts.anchor or ((fw / 2, fh - margin) if align == "bottom" else (fw / 2, fh / 2))
    meta = metamod.build_meta(fw, fh, opts.frames, opts.fps, opts.loop, anchor, sorted(opts.squash),
                              ground=ground if opts.frames > 1 and opts.kind == "character" else None)
    report["seconds"] = round(time.perf_counter() - started, 2)
    return Result(rgba, meta, report)


def _process_background(rgb: np.ndarray, opts: Options, palette: Palette, started: float) -> Result:
    cw, ch = opts.frame_size
    report: dict = {"name": opts.name, "kind": "background", "warnings": []}
    native, _ = _native(rgb, "none", opts.key_tol, report)
    if report["grid"]["x"] is None and report["grid"]["y"] is None:
        report["warnings"].append("no pixel grid detected; sampled directly from the source")
    h, w = native.shape[:2]
    ratio = (w / h) / (cw / ch)
    mismatch = max(ratio, 1 / ratio)
    stretch = min(mismatch, 1 + opts.stretch_limit)
    remaining = mismatch / stretch
    rw, rh = (w / remaining, float(h)) if ratio >= 1 else (float(w), h / remaining)
    region = ((w - rw) / 2, (h - rh) / 2, rw, rh)
    report["region"] = [round(v, 2) for v in region]
    report["stretch"] = round(stretch, 4)
    nidx = palette.nearest(native).astype(np.int16)
    res = resample(nidx, region, (cw, ch), len(palette), np.zeros(0, dtype=np.int64))
    idx = res["idx"].astype(np.int16)
    idx[idx < 0] = 0  # opaque art: a fully transparent sample cannot occur, guard anyway
    rgba = _compose(idx, palette)
    meta = metamod.build_meta(cw, ch, 1, opts.fps, False, (0, 0), [])
    report["colours"] = int(len(np.unique(idx)))
    report["seconds"] = round(time.perf_counter() - started, 2)
    return Result(rgba, meta, report)


def _compose(idx: np.ndarray, palette: Palette) -> np.ndarray:
    rgba = np.zeros(idx.shape + (4,), dtype=np.uint8)
    solid = idx >= 0
    rgba[..., :3] = palette.rgb[np.where(solid, idx, 0)]
    rgba[..., 3] = np.where(solid, 255, 0)
    rgba[~solid, :3] = 0
    return rgba


def write_result(result: Result, out_dir: Path, name: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    png, js = out_dir / f"{name}.png", out_dir / f"{name}.json"
    Image.fromarray(result.rgba, "RGBA").save(png, optimize=True)
    js.write_text(json.dumps(result.meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    return png, js


__all__ = ["Options", "Result", "PipelineError", "process_image", "write_result", "resample"]
