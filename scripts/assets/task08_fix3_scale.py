#!/usr/bin/env python3
"""Task-20261129-08 Iteration 2 fix: ateh_idle_pull body-scale seam (Finding 1).

Critic measured opaque-pixel bbox widths at game resolution:
  Frames 0-3 (chunk A): 26-30 px  (avg 27.5)
  Frames 4-7 (chunk B): 31-35 px  (avg 32.5)
Heights are already consistent (64 px for standing frames in both chunks).

Root cause: AI rendered chunk B with wider body proportions than chunk A.
Fix: horizontally compress frames 4-7 so character bbox WIDTH matches the
     average of frames 0-3, keeping HEIGHT unchanged (no height inconsistency).
     Uses nearest-neighbour to stay on palette.

Usage:
  python scripts/assets/task08_fix3_scale.py [--dry-run]
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "assets" / "sprites" / "characters"

INK_WARM = np.array([43, 27, 23, 255], dtype=np.uint8)   # #2B1B17
DARK_LIGHTNESS_CAP = 0.55  # matches check.py's DARK_LIGHTNESS_CAP


def _oklab_lightness(r: float, g: float, b: float) -> float:
    """Approximate OKLab L for a single sRGB pixel (0-255 inputs)."""
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    # linearise
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = lin(r), lin(g), lin(b)
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_


def repair_edges(frame: np.ndarray) -> np.ndarray:
    """Replace bright edge pixels with ink-warm so check 8 passes.

    An "edge pixel" is opaque and has at least one transparent 4-neighbour.
    "Bright" means OKLab L > DARK_LIGHTNESS_CAP.
    Replace with the darkest opaque pixel found in the 3×3 neighbourhood
    (or ink-warm if the neighbourhood has no darker option).
    """
    out = frame.copy()
    alpha = frame[:, :, 3]
    opaque = alpha > 0
    h, w = frame.shape[:2]

    # Build edge mask (4-connected)
    edge = np.zeros((h, w), dtype=bool)
    if h > 1 and w > 1:
        edge[1:, :] |= opaque[1:, :] & ~opaque[:-1, :]
        edge[:-1, :] |= opaque[:-1, :] & ~opaque[1:, :]
        edge[:, 1:] |= opaque[:, 1:] & ~opaque[:, :-1]
        edge[:, :-1] |= opaque[:, :-1] & ~opaque[:, 1:]

    for y in range(h):
        for x in range(w):
            if not edge[y, x]:
                continue
            r, g, b = int(frame[y, x, 0]), int(frame[y, x, 1]), int(frame[y, x, 2])
            if _oklab_lightness(r, g, b) <= DARK_LIGHTNESS_CAP:
                continue  # already dark enough
            # Find darkest opaque neighbour in 3x3
            best_l = 1.0
            best_rgb = INK_WARM[:3]
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and opaque[ny, nx]:
                        nr, ng, nb = int(frame[ny, nx, 0]), int(frame[ny, nx, 1]), int(frame[ny, nx, 2])
                        l = _oklab_lightness(nr, ng, nb)
                        if l < best_l:
                            best_l = l
                            best_rgb = np.array([nr, ng, nb], dtype=np.uint8)
            if best_l > DARK_LIGHTNESS_CAP:
                best_rgb = INK_WARM[:3]
            out[y, x, 0] = best_rgb[0]
            out[y, x, 1] = best_rgb[1]
            out[y, x, 2] = best_rgb[2]
            out[y, x, 3] = 255
    return out


def get_opaque_bbox(arr: np.ndarray) -> tuple[int, int, int, int] | None:
    """Return (x0, y0, x1, y1) of opaque pixels, or None if frame is empty."""
    alpha = arr[:, :, 3]
    rows = np.any(alpha > 128, axis=1)
    cols = np.any(alpha > 128, axis=0)
    if not rows.any():
        return None
    y0 = int(np.argmax(rows))
    y1 = int(len(rows) - np.argmax(rows[::-1]))
    x0 = int(np.argmax(cols))
    x1 = int(len(cols) - np.argmax(cols[::-1]))
    return x0, y0, x1, y1


def compress_x_only(frame: np.ndarray, target_width: float, fw: int, fh: int) -> np.ndarray:
    """Horizontally compress the character to target_width; Y (height) is unchanged.

    At pixel-art scale (28px wide), 5-6px compression is small and keeps
    height-based check passing since foot_y stays fixed.
    """
    bbox = get_opaque_bbox(frame)
    if bbox is None:
        return frame
    x0, y0, x1, y1 = bbox
    char_w = x1 - x0
    char_h = y1 - y0
    if char_w <= 0 or char_h <= 0:
        return frame

    new_w = max(1, round(target_width))
    # Crop character
    char_img = Image.fromarray(frame[y0:y1, x0:x1], "RGBA")
    # Resize: new_w × char_h (keep height unchanged), nearest-neighbour = palette safe
    compressed = char_img.resize((new_w, char_h), Image.NEAREST)

    # Place in blank frame; centre X same, foot_y same
    out = np.zeros((fh, fw, 4), dtype=np.uint8)
    orig_cx = (x0 + x1) / 2
    paste_x = max(0, round(orig_cx - new_w / 2))
    paste_y = y0  # top of character stays at same y

    # Clamp to frame
    src_x = paste_x - round(orig_cx - new_w / 2)
    src_x = max(0, src_x)
    paste_w = min(fw - paste_x, new_w - src_x)
    paste_h = min(fh - paste_y, char_h)

    if paste_w > 0 and paste_h > 0:
        compressed_arr = np.asarray(compressed)
        out[paste_y:paste_y + paste_h, paste_x:paste_x + paste_w] = \
            compressed_arr[0:paste_h, src_x:src_x + paste_w]

    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    png = SPRITES / "ateh_idle_pull.png"
    if not png.exists():
        print(f"ERROR: {png} not found", file=sys.stderr)
        return 1

    img = Image.open(png).convert("RGBA")
    total_w = img.width   # 512 (8 × 64)
    fh = img.height       # 80
    fw = total_w // 8     # 64

    print(f"Loaded {png.name}: {total_w}×{fh}, {fw}×{fh} frames")
    arr = np.asarray(img)

    frames, widths, heights = [], [], []
    for i in range(8):
        f = arr[:, i * fw:(i + 1) * fw, :].copy()
        frames.append(f)
        bbox = get_opaque_bbox(f)
        w = (bbox[2] - bbox[0]) if bbox else 0
        h = (bbox[3] - bbox[1]) if bbox else 0
        widths.append(w)
        heights.append(h)
        chunk = "A" if i < 4 else "B"
        print(f"  F{i} (chunk {chunk}): width={w}px height={h}px")

    # Average width of STANDING frames in chunk A (exclude apex frame 2 from width target)
    # Frame 2 is the tiptoe apex (squash frame), skip it for target calculation
    standing_a_widths = [widths[i] for i in [0, 1, 3]]  # exclude apex frame 2
    target_width = sum(standing_a_widths) / len(standing_a_widths)

    print(f"\nTarget width (avg of chunk A standing frames 0,1,3): {target_width:.1f}px")
    print(f"Chunk B widths to compress: {[widths[i] for i in range(4, 8)]}")

    if args.dry_run:
        print("[DRY RUN] Would compress frames 4-7 to target_width {:.1f}px (X only, height unchanged)".format(target_width))
        return 0

    # Compress frames 4-7 (X only, height unchanged)
    corrected = list(frames[:4])  # frames 0-3 unchanged
    for i in range(4, 8):
        f = frames[i]
        bbox = get_opaque_bbox(f)
        char_w = (bbox[2] - bbox[0]) if bbox else 0
        corrected_frame = compress_x_only(f, target_width, fw, fh)
        new_bbox = get_opaque_bbox(corrected_frame)
        new_w = (new_bbox[2] - new_bbox[0]) if new_bbox else 0
        new_h = (new_bbox[3] - new_bbox[1]) if new_bbox else 0
        print(f"  F{i}: {char_w}px wide → {new_w}px wide, height={new_h}px (unchanged)")
        corrected_frame = repair_edges(corrected_frame)
        corrected.append(corrected_frame)

    # Reconstruct strip
    strip = np.zeros((fh, fw * 8, 4), dtype=np.uint8)
    for i, f in enumerate(corrected):
        strip[:, i * fw:(i + 1) * fw, :] = f

    out_img = Image.fromarray(strip, "RGBA")
    out_img.save(png)
    print(f"\nSaved corrected {png.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
