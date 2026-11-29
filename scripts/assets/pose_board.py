#!/usr/bin/env python3
"""Pose-board tooling for character sheets (task 06, method in docs/research/sprite-consistency.md).
Subcommands:
  ref-board  paste cropped regions of reference images onto a flat magenta canvas (nearest neighbour)
  board      compose the input image for one `image edit` call: 4 reference tiles on top, a numbered grid of
             empty cells below (one cell per frame, at most 4, each frame size times --k), plus a .layout.json
  cells      cut the cells out of the edit output into one strip PNG (fails if the output size differs)
  strip      join strips, or select a frame range of one strip
Usage:
  python scripts/assets/pose_board.py ref-board --spec ref.json --out board.png
  python scripts/assets/pose_board.py board --out b.png --tiles a.png b.png c.png d.png --frames 4 --label idle
  python scripts/assets/pose_board.py cells --image edit.png --layout b.layout.json --out cells.png
  python scripts/assets/pose_board.py strip a.png b.png --out run.png
  python scripts/assets/pose_board.py strip run.png --range 0:2 --out part.png
ref spec: {"canvas": [1536, 1024], "tiles": [{"file": "r05.png", "box": [x0, y0, x1, y1], "dest": [x, y, w, h]}]}
Joint guides (optional): --joints guides.json = {"0": [[[x, y], [x, y], ...], ...], ...} per frame index, polylines in
frame pixels (48x64), drawn cyan (#00FFFF) in the cell.
Needs Pillow and numpy.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

MAGENTA = (255, 0, 255, 255)
CYAN = (0, 255, 255, 255)
CANVAS_W, CANVAS_H = 1536, 1024
TILE = 384
HEADER_H = 64
MAX_CELLS = 4
HEADER_RGB = (40, 40, 60)
INSET = 3


class BoardError(Exception):
    pass


def fit_nearest(img: Image.Image, w: int, h: int) -> Image.Image:
    """Scale to fit in w x h keeping the aspect, nearest neighbour, centred on a magenta tile."""
    s = min(w / img.width, h / img.height)
    nw, nh = max(1, int(img.width * s)), max(1, int(img.height * s))
    out = Image.new("RGBA", (w, h), MAGENTA)
    scaled = img.convert("RGBA").resize((nw, nh), Image.NEAREST)
    out.paste(scaled, ((w - nw) // 2, (h - nh) // 2))
    return out


def ref_board(spec: dict, base: Path) -> Image.Image:
    cw, ch = spec.get("canvas", [CANVAS_W, CANVAS_H])
    canvas = Image.new("RGBA", (cw, ch), MAGENTA)
    for t in spec["tiles"]:
        src = Image.open(base / t["file"]).convert("RGBA").crop(tuple(t["box"]))
        x, y, w, h = t["dest"]
        canvas.paste(fit_nearest(src, w, h), (x, y))
    return canvas


def cell_boxes(n: int, frame: tuple[int, int], k: int) -> list[list[int]]:
    cw, ch = frame[0] * k, frame[1] * k
    return [[i * cw, TILE + HEADER_H, (i + 1) * cw, TILE + HEADER_H + ch] for i in range(n)]


def make_board(tiles: list[Path], n: int, frame: tuple[int, int], k: int, label: str,
               joints: dict | None = None) -> tuple[Image.Image, dict]:
    if not 1 <= n <= MAX_CELLS:
        raise BoardError(f"a board holds 1 to {MAX_CELLS} frames, got {n}")
    if len(tiles) > 4:
        raise BoardError("the top band holds at most 4 reference tiles")
    cw, ch = frame[0] * k, frame[1] * k
    if cw * MAX_CELLS > CANVAS_W or TILE + HEADER_H + ch > CANVAS_H:
        raise BoardError(f"cells of {cw}x{ch} do not fit a {CANVAS_W}x{CANVAS_H} board")
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), MAGENTA)
    for i, p in enumerate(tiles):
        canvas.paste(fit_nearest(Image.open(p), TILE, TILE), (i * TILE, 0))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, TILE, CANVAS_W, TILE + HEADER_H - 1], fill=(40, 40, 60, 255))
    boxes = cell_boxes(n, frame, k)
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        d.text((x0 + 8, TILE + 8), f"FRAME {i + 1}", fill=(255, 255, 255, 255))
        d.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(255, 255, 255, 255))
        if joints and str(i) in joints:
            for line in joints[str(i)]:
                pts = [(x0 + int(px * k), y0 + int(py * k)) for px, py in line]
                d.line(pts, fill=CYAN, width=max(2, k // 2))
    layout = {"label": label, "canvas": [CANVAS_W, CANVAS_H], "frame": list(frame), "k": k, "frames": n,
              "cells": boxes, "inset": INSET}
    return canvas, layout


def cut_cells(image: Image.Image, layout: dict) -> Image.Image:
    if list(image.size) != layout["canvas"]:
        raise BoardError(f"edit output is {image.size[0]}x{image.size[1]}, the board was "
                         f"{layout['canvas'][0]}x{layout['canvas'][1]}")
    boxes = layout["cells"]
    cw, ch = boxes[0][2] - boxes[0][0], boxes[0][3] - boxes[0][1]
    inset = layout.get("inset", INSET)
    strip = Image.new("RGBA", (cw * len(boxes), ch), MAGENTA)
    rgba = image.convert("RGBA")
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        part = rgba.crop((x0 + inset, y0 + inset, x1 - inset, y1 - inset))
        strip.paste(part, (i * cw + inset, inset))
    return clear_header(strip)


def cut_cells_recentred(image: Image.Image, layout: dict, join: int = 12) -> Image.Image:
    """Like cut_cells, but follows the figures: the model does not keep to the cell grid (it re-lays the outlines and
    lets a wide pose cross a cell edge). Each figure (connected drawing, 12 px gaps bridged) goes to the cell that holds
    its centre and is centred horizontally in that cell. Grid lines and the header row are ignored."""
    from scipy import ndimage

    if list(image.size) != layout["canvas"]:
        raise BoardError(f"edit output is {image.size[0]}x{image.size[1]}, the board was "
                         f"{layout['canvas'][0]}x{layout['canvas'][1]}")
    boxes = layout["cells"]
    cw, ch = boxes[0][2] - boxes[0][0], boxes[0][3] - boxes[0][1]
    top, bottom = boxes[0][1], boxes[0][3]
    area = np.asarray(image.convert("RGBA").crop((0, top, image.width, bottom))).copy()
    rgb = area[..., :3].astype(int)
    not_key = np.abs(rgb - np.array(MAGENTA[:3])).sum(axis=2) > 120
    not_key &= np.abs(rgb - np.array(HEADER_RGB)).sum(axis=2) > 40
    # thin grid lines: components that are 3 px or less across and long
    lab, n = ndimage.label(not_key)
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if (w <= 3 and h > 150) or (h <= 3 and w > 150):
            not_key[lab == i] = False
    joined = ndimage.binary_dilation(not_key, iterations=join)
    lab, n = ndimage.label(joined)
    out = Image.new("RGBA", (cw * len(boxes), ch), MAGENTA)
    groups: dict[int, list[int]] = {}
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if (lab[sl] == i).sum() < 400:  # specks
            continue
        cx = (sl[1].start + sl[1].stop) / 2
        groups.setdefault(min(int(cx // cw), len(boxes) - 1), []).append(i)
    for cell, ids in groups.items():
        mask = np.isin(lab, ids) & ndimage.binary_dilation(not_key, iterations=3)
        ys, xs = np.where(mask)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        if x1 - x0 > cw * 1.3:
            raise BoardError(f"cell {cell + 1}: the drawing is {x1 - x0} px wide, much wider than a {cw} px cell")
        piece = area.copy()
        piece[~mask] = MAGENTA
        crop = Image.fromarray(piece[y0:y1, x0:x1], "RGBA")
        if x1 - x0 > cw - 8:  # a little too wide: shrink to fit (nearest neighbour), keep the bottom edge
            s = (cw - 8) / (x1 - x0)
            crop = crop.resize((cw - 8, max(1, int(crop.height * s))), Image.NEAREST)
            y0 = y1 - crop.height
            x1 = x0 + crop.width
        out.paste(crop, (cell * cw + (cw - (x1 - x0)) // 2, y0), crop)
    return clear_header(out)

def clear_header(strip: Image.Image) -> Image.Image:
    """The model sometimes shifts the dark header row into the top of the cells: paint it magenta again."""
    a = np.asarray(strip.convert("RGBA")).copy()
    d = np.abs(a[..., :3].astype(int) - np.array(HEADER_RGB)).sum(axis=2)
    a[d < 40] = MAGENTA
    # remnants of the white cell outlines (thin and long, 3 px across or less)
    from scipy import ndimage

    white = (a[..., :3] >= 235).all(axis=2)
    lab, _ = ndimage.label(ndimage.binary_dilation(white, iterations=1))
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if (w <= 5 and h >= 40) or (h <= 5 and w >= 40):
            a[(lab == i) & white] = MAGENTA
    return Image.fromarray(a, "RGBA")


def join_strips(images: list[Image.Image]) -> Image.Image:
    if not images:
        raise BoardError("nothing to join")
    h = images[0].height
    if any(i.height != h for i in images):
        raise BoardError("strips have different heights")
    out = Image.new("RGBA", (sum(i.width for i in images), h), MAGENTA)
    x = 0
    for i in images:
        out.paste(i.convert("RGBA"), (x, 0))
        x += i.width
    return out


def select_range(strip: Image.Image, frames: int, a: int, b: int) -> Image.Image:
    if strip.width % frames:
        raise BoardError("strip width is not a multiple of the frame count")
    fw = strip.width // frames
    if not 0 <= a < b <= frames:
        raise BoardError(f"range {a}:{b} outside 0..{frames}")
    return strip.crop((a * fw, 0, b * fw, strip.height))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ref-board")
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("board")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tiles", type=Path, nargs="*", default=[])
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--frame-size", default="48x64")
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--label", default="")
    p.add_argument("--joints", type=Path)
    p = sub.add_parser("cells")
    p.add_argument("--image", type=Path, required=True)
    p.add_argument("--layout", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--recentre", action="store_true", help="follow the figures instead of the fixed cell boxes")
    p.add_argument("--shift", action="append", default=[], help="I:DX moves the box of cell I (0-based) DX px sideways")
    p.add_argument("--join", type=int, default=12, help="px gap bridged when grouping a figure (with --recentre)")
    p = sub.add_parser("strip")
    p.add_argument("inputs", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--range", help="A:B frame range of the single input strip")
    p.add_argument("--frames", type=int, help="frames in the input strip (default: from a .layout.json or width/384)")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "ref-board":
            ref_board(json.loads(a.spec.read_text(encoding="utf-8")), a.spec.parent).save(a.out)
        elif a.cmd == "board":
            w, h = (int(v) for v in a.frame_size.split("x"))
            joints = json.loads(a.joints.read_text(encoding="utf-8")) if a.joints else None
            img, layout = make_board(a.tiles, a.frames, (w, h), a.k, a.label, joints)
            a.out.parent.mkdir(parents=True, exist_ok=True)
            img.save(a.out)
            a.out.with_suffix(".layout.json").write_text(json.dumps(layout, indent=1), encoding="utf-8")
        elif a.cmd == "cells":
            layout = json.loads(a.layout.read_text(encoding="utf-8"))
            for s in a.shift:
                i, dx = (int(v) for v in s.split(":"))
                layout["cells"][i][0] += dx
                layout["cells"][i][2] += dx
            a.out.parent.mkdir(parents=True, exist_ok=True)
            (cut_cells_recentred(Image.open(a.image), layout, a.join) if a.recentre else cut_cells(Image.open(a.image), layout)).save(a.out)
        else:
            imgs = [Image.open(p) for p in a.inputs]
            if a.range:
                lo, hi = (int(v) for v in a.range.split(":"))
                if len(imgs) != 1:
                    raise BoardError("--range takes exactly one strip")
                frames = a.frames or imgs[0].width // 384
                out = select_range(imgs[0], frames, lo, hi)
            else:
                out = join_strips(imgs)
            a.out.parent.mkdir(parents=True, exist_ok=True)
            out.save(a.out)
    except (BoardError, OSError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
