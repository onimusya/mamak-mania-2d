#!/usr/bin/env python3
"""Snap an AI-generated reference screen to true pixel art.

Turns a generated mock-up into an honest reference screen: the game's logical
size (DESIGN.md section 15.1) with every pixel taken from the master palette
(DESIGN.md section 4, read from the doc so the palette has one source of truth).
Writes the true-size PNG and a nearest-neighbour preview next to it
(`name.desktop.png` -> `name.desktop@3x.png`).

This is the simple snapper for task 04. The full sprite pipeline with grid
detection, cleanup and sheet checks comes in task 05.

Usage:
  python scripts/assets/snap-reference.py INPUT OUTPUT.png --size desktop
  python scripts/assets/snap-reference.py INPUT OUTPUT.png --size phone --fit crop

Sizes: desktop 640x360, phone 794x360, portrait 195x332 (R13: 390x664 CSS px
at 2 CSS px per art px), or WxH.

Method:
  1. Fit the source to the target aspect ratio. `auto` (default) stretches by
     at most --max-stretch (6%) and centre-crops whatever mismatch is left;
     `crop` only crops; `stretch` only stretches.
  2. Take 4x4 sub-samples per target pixel and map each one to the nearest
     palette colour in OKLab.
  3. Each target pixel takes the palette colour with the highest
     centre-weighted vote, so edges never invent in-between colours.

Needs Python 3.10+, Pillow and numpy. Prints a JSON summary on success.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

PRESETS = {"desktop": (640, 360), "phone": (794, 360), "portrait": (195, 332)}
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DESIGN = REPO_ROOT / "docs" / "DESIGN.md"
SUBSAMPLES = 4
# Centre-weighted votes: the inner 2x2 sub-samples count 4, edge ones 2, corners 1.
WEIGHTS_1D = np.array([1.0, 2.0, 2.0, 1.0], dtype=np.float32)

_M1 = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ],
    dtype=np.float32,
)
_M2 = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ],
    dtype=np.float32,
)


def load_palette(design_md: Path) -> np.ndarray:
    """Return the master palette (N x 3 uint8) from DESIGN.md section 4."""
    text = design_md.read_text(encoding="utf-8")
    section = re.search(r"^## 4\. Master palette\s*$(.*?)^## ", text, re.S | re.M)
    if section is None:
        raise SystemExit(f"error: '## 4. Master palette' section not found in {design_md}")
    colours: list[str] = []
    for hex_code in re.findall(r"#([0-9A-Fa-f]{6})\b", section.group(1)):
        hex_code = hex_code.upper()
        if hex_code not in colours:
            colours.append(hex_code)
    if not colours:
        raise SystemExit(f"error: no colours found in the palette section of {design_md}")
    return np.array([[int(c[i : i + 2], 16) for i in (0, 2, 4)] for c in colours], dtype=np.uint8)


def srgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float32) / 255.0
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.cbrt(linear @ _M1.T) @ _M2.T


def nearest_palette(lab: np.ndarray, palette_lab: np.ndarray, chunk: int = 1 << 17) -> np.ndarray:
    """Index of the nearest palette colour for every OKLab value."""
    flat = lab.reshape(-1, 3)
    out = np.empty(flat.shape[0], dtype=np.intp)
    palette_sq = (palette_lab**2).sum(axis=1)
    for start in range(0, flat.shape[0], chunk):
        block = flat[start : start + chunk]
        # |a - p|^2 = |a|^2 - 2 a.p + |p|^2; |a|^2 is the same for every p.
        out[start : start + chunk] = (palette_sq[None, :] - 2.0 * (block @ palette_lab.T)).argmin(axis=1)
    return out.reshape(lab.shape[:-1])


def fit_region(
    src_w: int, src_h: int, dst_w: int, dst_h: int, mode: str, max_stretch: float
) -> tuple[float, float, float, float, float]:
    """Source region (x0, y0, w, h) mapped onto the target, plus the stretch used."""
    ratio = (src_w / src_h) / (dst_w / dst_h)  # > 1: source is wider than the target
    mismatch = max(ratio, 1.0 / ratio)
    if mode == "stretch":
        stretch = mismatch
    elif mode == "crop":
        stretch = 1.0
    else:
        stretch = min(mismatch, 1.0 + max_stretch)
    remaining = mismatch / stretch
    if ratio >= 1.0:
        width, height = src_w / remaining, float(src_h)
    else:
        width, height = float(src_w), src_h / remaining
    return (src_w - width) / 2.0, (src_h - height) / 2.0, width, height, stretch


def snap(src: np.ndarray, dst_w: int, dst_h: int, palette: np.ndarray, mode: str, max_stretch: float):
    src_h, src_w = src.shape[:2]
    x0, y0, width, height, stretch = fit_region(src_w, src_h, dst_w, dst_h, mode, max_stretch)
    step_x, step_y = width / dst_w, height / dst_h
    palette_lab = srgb_to_oklab(palette)
    votes = np.zeros((dst_h, dst_w, len(palette)), dtype=np.float32)
    rows = np.arange(dst_h)[:, None]
    cols = np.arange(dst_w)[None, :]
    for j in range(SUBSAMPLES):
        ys = np.floor(y0 + (np.arange(dst_h) + (j + 0.5) / SUBSAMPLES) * step_y).astype(np.intp)
        ys = np.clip(ys, 0, src_h - 1)
        for i in range(SUBSAMPLES):
            xs = np.floor(x0 + (np.arange(dst_w) + (i + 0.5) / SUBSAMPLES) * step_x).astype(np.intp)
            xs = np.clip(xs, 0, src_w - 1)
            index = nearest_palette(srgb_to_oklab(src[ys[:, None], xs[None, :]]), palette_lab)
            votes[rows, cols, index] += WEIGHTS_1D[j] * WEIGHTS_1D[i]
    region = {"x": round(x0, 2), "y": round(y0, 2), "w": round(width, 2), "h": round(height, 2)}
    return palette[votes.argmax(axis=2)], region, stretch


def parse_size(value: str) -> tuple[int, int]:
    if value in PRESETS:
        return PRESETS[value]
    match = re.fullmatch(r"(\d+)x(\d+)", value)
    if match is None:
        raise argparse.ArgumentTypeError(f"size must be one of {', '.join(PRESETS)} or WxH, got '{value}'")
    return int(match.group(1)), int(match.group(2))


def preview_path(output: Path, scale: int) -> Path:
    return output.with_name(f"{output.stem}@{scale}x{output.suffix}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Snap a generated reference screen to true-size, palette-locked pixel art.")
    parser.add_argument("input", type=Path, help="generated image (PNG, JPEG or WebP)")
    parser.add_argument("output", type=Path, help="true-size PNG to write, e.g. R05-gameplay-early.desktop.png")
    parser.add_argument("--size", type=parse_size, default=PRESETS["desktop"], help="desktop, phone, portrait or WxH (default desktop)")
    parser.add_argument("--fit", choices=("auto", "crop", "stretch"), default="auto", help="aspect-ratio fit (default auto)")
    parser.add_argument("--max-stretch", type=float, default=0.06, help="largest stretch 'auto' may use (default 0.06)")
    parser.add_argument("--preview-scale", type=int, default=3, help="nearest-neighbour preview scale, 0 to skip (default 3)")
    parser.add_argument("--design", type=Path, default=DEFAULT_DESIGN, help="DESIGN.md holding the master palette")
    parser.add_argument("--overwrite", action="store_true", help="replace existing outputs")
    args = parser.parse_args(argv)

    dst_w, dst_h = args.size
    outputs = [args.output] + ([preview_path(args.output, args.preview_scale)] if args.preview_scale > 1 else [])
    if args.output.suffix.lower() != ".png":
        parser.error("output must be a .png file")
    existing = [str(p) for p in outputs if p.exists()]
    if existing and not args.overwrite:
        parser.error(f"output exists (use --overwrite to replace): {', '.join(existing)}")

    palette = load_palette(args.design)
    with Image.open(args.input) as image:
        source_format = image.format
        src = np.asarray(image.convert("RGB"))
    pixels, region, stretch = snap(src, dst_w, dst_h, palette, args.fit, args.max_stretch)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    snapped = Image.fromarray(pixels, "RGB")
    snapped.save(args.output, optimize=True)
    if args.preview_scale > 1:
        scale = args.preview_scale
        snapped.resize((dst_w * scale, dst_h * scale), Image.Resampling.NEAREST).save(outputs[1], optimize=True)

    used = np.unique(pixels.reshape(-1, 3), axis=0)
    summary = {
        "ok": True,
        "input": str(args.input),
        "inputFormat": source_format,
        "inputSize": [int(src.shape[1]), int(src.shape[0])],
        "region": region,
        "stretch": round(stretch, 4),
        "outputSize": [dst_w, dst_h],
        "paletteSize": int(len(palette)),
        "coloursUsed": int(len(used)),
        "outputs": [str(p) for p in outputs],
    }
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
