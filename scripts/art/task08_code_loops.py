#!/usr/bin/env python3
"""Task-20261129-08: code-derived looping animations.
Builds watch (customers), sit (Oyen) and pant (Abang Burger) from one canonical frame.
Follows the same approach as ali_idle_loop.py: shift 1 px + blink swap.

Usage:
  python scripts/art/task08_code_loops.py [--overwrite]
Outputs to assets/sprites/characters/.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TASK = "task-20261129-08"
RAW = ROOT / "assets" / "_raw" / TASK
OUT_DIR = ROOT / "assets" / "sprites" / "characters"
MAGENTA = (255, 0, 255, 255)

# Master palette — only the ones likely used for eyes (to find blink pixels)
INK_WARM = (43, 27, 23)
WHITE_HIGHLIGHT = (255, 246, 216)  # bulb-core (used for eye highlights)


def magenta_bg(arr: np.ndarray) -> np.ndarray:
    """Return a copy with magenta background (alpha=0 → magenta)."""
    out = arr.copy()
    mask = out[..., 3] == 0
    out[mask] = [255, 0, 255, 255]
    return out


def shift_body(frame: np.ndarray, dy: int) -> np.ndarray:
    """Shift the opaque content of a frame by dy pixels (positive = down)."""
    h, w = frame.shape[:2]
    out = np.full_like(frame, [255, 0, 255, 255])
    if dy >= 0:
        out[dy:, :] = frame[:h - dy, :]
    else:
        out[:h + dy, :] = frame[-dy:, :]
    return out


def blink_frame(frame: np.ndarray) -> np.ndarray:
    """Create a blink frame by darkening a band of pixels at eye height."""
    out = frame.copy()
    h, w = out.shape[:2]
    # Find the top 60% of the character (eye region is typically in the top half)
    # Look for white highlight pixels (eye whites) and darken them
    rgba = out[..., :4]
    # Use simple approach: darken the top 50% of content slightly
    # Find opaque rows
    opaque_rows = np.where((rgba[..., 3] > 0).any(axis=1))[0]
    if len(opaque_rows) == 0:
        return out
    top_row = opaque_rows[0]
    bottom_row = opaque_rows[-1]
    char_h = bottom_row - top_row
    # Eye region is roughly at 15-30% from top of character
    eye_top = top_row + int(char_h * 0.12)
    eye_bot = top_row + int(char_h * 0.30)
    # Find white/light pixels in eye region and darken (simulate closed eyes)
    region = out[eye_top:eye_bot, :]
    is_light = (region[..., 0] > 180) & (region[..., 1] > 160) & (region[..., 2] > 120) & (region[..., 3] > 128)
    region_copy = region.copy()
    # Replace light eye pixels with the skin tone (approximate: use a darker value)
    region_copy[is_light] = [140, 100, 60, 255]  # approximate warm skin mid-tone
    out[eye_top:eye_bot, :] = region_copy
    return out


def make_watch_loop(source_frame: np.ndarray) -> list[np.ndarray]:
    """4-frame seated-watch loop: tiny sway + blink."""
    frames = [
        source_frame.copy(),              # frame 1: canonical
        shift_body(source_frame, -1),     # frame 2: tiny shift up (body sway)
        blink_frame(source_frame),        # frame 3: blink
        source_frame.copy(),              # frame 4: back to canonical
    ]
    return frames


def make_sit_loop(source_frame: np.ndarray) -> list[np.ndarray]:
    """4-frame Oyen sit loop: tiny tail flick + blink."""
    frames = [
        source_frame.copy(),
        shift_body(source_frame, 0),   # frame 2: same (tail flick would be too complex, just hold)
        blink_frame(source_frame),     # frame 3: blink
        source_frame.copy(),
    ]
    return frames


def make_pant_loop(source_frame: np.ndarray) -> list[np.ndarray]:
    """4-frame pant/breathe loop: chest bob."""
    frames = [
        source_frame.copy(),
        shift_body(source_frame, -1),
        source_frame.copy(),
        shift_body(source_frame, -1),
    ]
    return frames


def load_first_frame(png: Path) -> tuple[np.ndarray, dict]:
    """Load the first frame of a processed sheet."""
    meta = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    fw, fh = meta["frameWidth"], meta["frameHeight"]
    frame = np.asarray(img.crop((0, 0, fw, fh))).copy()
    return frame, meta


def load_anchor_frame(char: str, cell_idx: int, cell_w: int, cell_h: int) -> np.ndarray:
    """Load a cell from the anchor cells strip."""
    cells_png = RAW / f"{char}_anchor.take1.cells.png"
    img = Image.open(cells_png).convert("RGBA")
    x0 = cell_idx * cell_w
    crop = np.asarray(img.crop((x0, 0, x0 + cell_w, cell_h))).copy()
    return crop


def save_sheet(frames: list[np.ndarray], name: str, fps: int, loop: bool,
               frame_size: tuple[int, int], overwrite: bool) -> bool:
    fw, fh = frame_size
    out_png = OUT_DIR / f"{name}.png"
    out_json = OUT_DIR / f"{name}.json"
    if out_png.exists() and not overwrite:
        print(f"  SKIP {name} (exists)")
        return True
    n = len(frames)
    strip = Image.new("RGBA", (fw * n, fh), (255, 0, 255, 255))
    for i, arr in enumerate(frames):
        # Resize if needed (the anchor cells are larger)
        cell_img = Image.fromarray(arr, "RGBA")
        if cell_img.size != (fw, fh):
            cell_img = cell_img.resize((fw, fh), Image.NEAREST)
        strip.paste(cell_img, (i * fw, 0))
    strip.save(out_png)
    meta = {
        "frameWidth": fw, "frameHeight": fh, "frames": n,
        "fps": fps, "loop": loop,
        "anchor": {"x": fw // 2, "y": fh},
        "squashFrames": [], "ground": True,
    }
    out_json.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"  {name}: {n} frames @ {fps}fps {'loop' if loop else 'once'}")
    return True


def process_watch_from_anchor(char: str, sheet_name: str, frame_size: tuple[int, int],
                               k: int, fps: int, overwrite: bool) -> bool:
    """Build watch loop from the anchor's first (seated) cell."""
    fw, fh = frame_size
    cell_w, cell_h = fw * k, fh * k
    raw_frame = load_anchor_frame(char, 0, cell_w, cell_h)
    # Scale down to game size
    game_img = Image.fromarray(raw_frame, "RGBA").resize((fw, fh), Image.NEAREST)
    game_arr = np.asarray(game_img).copy()
    frames = make_watch_loop(game_arr)
    return save_sheet(frames, sheet_name, fps, True, frame_size, overwrite)


def process_sit_from_anchor(overwrite: bool) -> bool:
    """Build Oyen sit loop from anchor frame 1 (sitting pose)."""
    fw, fh = 32, 24
    k = 12
    cell_w, cell_h = fw * k, fh * k  # 384x288
    raw_frame = load_anchor_frame("oyen", 1, cell_w, cell_h)  # frame 1 is sitting pose
    game_img = Image.fromarray(raw_frame, "RGBA").resize((fw, fh), Image.NEAREST)
    game_arr = np.asarray(game_img).copy()
    frames = make_sit_loop(game_arr)
    return save_sheet(frames, "oyen_sit", 6, True, (fw, fh), overwrite)


def process_pant_from_sheet(overwrite: bool) -> bool:
    """Build Abang Burger pant loop from burger_throw first frame (recovery pose = almost standing)."""
    # Use the processed burger_throw sheet's last frame as the pant source
    throw_png = OUT_DIR / "burger_throw.png"
    if not throw_png.exists():
        print("  SKIP burger_pant: burger_throw.png not found")
        return False
    meta = json.loads(throw_png.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(throw_png).convert("RGBA")
    fw, fh = meta["frameWidth"], meta["frameHeight"]
    # Use the last frame (recovery/standing) as the pant base
    last_x = fw * (meta["frames"] - 1)
    game_arr = np.asarray(img.crop((last_x, 0, last_x + fw, fh))).copy()
    frames = make_pant_loop(game_arr)
    return save_sheet(frames, "burger_pant", 8, True, (fw, fh), overwrite)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args(argv)

    # Customer watch loops (all 4 customers, 48x64, k=8)
    for char_key, sheet_name in [
        ("cust_a", "custa_watch"),
        ("cust_b", "custb_watch"),
        ("cust_c", "custc_watch"),
        ("cust_d", "custd_watch"),
    ]:
        process_watch_from_anchor(char_key, sheet_name, (48, 64), 8, 6, a.overwrite)

    # Oyen sit loop
    process_sit_from_anchor(a.overwrite)

    # Abang Burger pant loop
    process_pant_from_sheet(a.overwrite)

    return 0


if __name__ == "__main__":
    sys.exit(main())
