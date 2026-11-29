#!/usr/bin/env python3
"""Task-20261129-08: second round of check fixes.
1. ateh_idle_pull: add frame 7 to squashFrames (height 74, reversed apex).
2. Customer watch and burger_pant: blink uses ink-warm (already in every frame → no new colour).
3. crowd_bob: save with transparent background (alpha=0) not magenta.
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
TASK = "task-20261129-08"
RAW = ROOT / "assets" / "_raw" / TASK
OUT_DIR = ROOT / "assets" / "sprites" / "characters"
PYTHON = sys.executable

INK_WARM = (43, 27, 23, 255)  # #2B1B17 – outline colour, present in every character frame


def run_process(src: Path, name: str, fps: int, loop: bool, frame_size: str, scale: int,
                squash: str, ground: bool) -> int:
    fw, fh = (int(v) for v in frame_size.split("x"))
    img = Image.open(src)
    n_frames = img.width // (fw * scale)
    cmd = [PYTHON, "scripts/assets/process.py", str(src),
           "--name", name, "--kind", "character",
           "--frames", str(n_frames), "--frame-size", frame_size,
           "--scale", str(scale), "--key", "magenta", "--key-holes",
           "--fps", str(fps), "--loop", "true" if loop else "false",
           "--ground", "true" if ground else "false",
           "--squash", squash, "--out-dir", str(OUT_DIR), "--overwrite"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        print(f"  error: {r.stderr[-200:]}")
    return r.returncode


def fix_ateh_idle_pull() -> None:
    print("1. ateh_idle_pull: squashFrames 2,6,7")
    # Rejoin and re-process with correct squash
    strips = []
    for chunk in ["ateh_idle_pull_a.take1", "ateh_idle_pull_b.take1"]:
        p = RAW / f"{chunk}.cells.png"
        strips.append(Image.open(p).convert("RGBA"))
    h = strips[0].height
    w = sum(s.width for s in strips)
    joined = Image.new("RGBA", (w, h), (255, 0, 255, 255))
    x = 0
    for s in strips:
        joined.paste(s, (x, 0)); x += s.width
    tmp = RAW / "joined_ateh_idle_pull.png"
    joined.save(tmp)
    rc = run_process(tmp, "ateh_idle_pull", 10, True, "64x80", 6, "2,6,7", True)
    tmp.unlink(missing_ok=True)
    print(f"  {'ok' if rc == 0 else 'FAILED'}")


def get_frame(png: Path, idx: int) -> np.ndarray:
    meta = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    fw, fh = meta["frameWidth"], meta["frameHeight"]
    return np.asarray(img.crop((idx * fw, 0, (idx + 1) * fw, fh))).copy()


def blink_ink(arr: np.ndarray) -> np.ndarray:
    """Replace eye-highlight pixels (very light, in the face region) with ink-warm.
    ink-warm is already in every character frame (used for outlines), so no new colour is added.
    """
    out = arr.copy()
    h, w = out.shape[:2]
    opaque_rows = np.where((out[..., 3] > 128).any(axis=1))[0]
    if len(opaque_rows) == 0:
        return out
    top = opaque_rows[0]; bot = opaque_rows[-1]
    char_h = bot - top
    eye_top = top + max(0, int(char_h * 0.14))
    eye_bot = top + max(1, int(char_h * 0.30))
    region = out[eye_top:eye_bot, :]
    r, g, b, a = region[...,0].astype(int), region[...,1].astype(int), region[...,2].astype(int), region[...,3]
    lightness = (r * 299 + g * 587 + b * 114) // 1000
    eye_mask = (lightness > 190) & (a > 128)
    region_copy = region.copy()
    region_copy[eye_mask] = list(INK_WARM)
    out[eye_top:eye_bot, :] = region_copy
    return out


def rebuild_watch_pant() -> None:
    print("2. Rebuilding watch and pant loops with ink-warm blink")

    # Customer watch loops
    for char_key, cheer_sheet in [("custa","custa_cheer"),("custb","custb_cheer"),
                                   ("custc","custc_cheer"),("custd","custd_cheer")]:
        src = OUT_DIR / f"{cheer_sheet}.png"
        if not src.exists():
            print(f"  SKIP {char_key}_watch"); continue
        frame = get_frame(src, 0)
        blink = blink_ink(frame)
        fw, fh = frame.shape[1], frame.shape[0]
        frames = [frame, frame, blink, frame]
        strip = Image.new("RGBA", (fw * 4, fh), (255, 0, 255, 255))
        for i, f in enumerate(frames):
            strip.paste(Image.fromarray(f, "RGBA"), (i * fw, 0))
        strip.save(OUT_DIR / f"{char_key}_watch.png")
        meta = {
            "frameWidth": fw, "frameHeight": fh, "frames": 4,
            "fps": 6, "loop": True, "anchor": {"x": fw//2, "y": fh},
            "squashFrames": [], "ground": True,
        }
        (OUT_DIR / f"{char_key}_watch.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print(f"  {char_key}_watch: rebuilt")

    # Burger pant from burger_windup frame 0
    windup = OUT_DIR / "burger_windup.png"
    if windup.exists():
        frame = get_frame(windup, 0)
        blink = blink_ink(frame)
        fw, fh = frame.shape[1], frame.shape[0]
        frames = [frame, frame, blink, frame]
        strip = Image.new("RGBA", (fw * 4, fh), (255, 0, 255, 255))
        for i, f in enumerate(frames):
            strip.paste(Image.fromarray(f, "RGBA"), (i * fw, 0))
        strip.save(OUT_DIR / "burger_pant.png")
        meta = {
            "frameWidth": fw, "frameHeight": fh, "frames": 4,
            "fps": 8, "loop": True, "anchor": {"x": fw//2, "y": fh},
            "squashFrames": [], "ground": True,
        }
        (OUT_DIR / "burger_pant.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print("  burger_pant: rebuilt")


# Exact palette colours for crowd
NIGHT2_P = (34, 43, 82, 255)
NIGHT3_P = (58, 63, 115, 255)
DUSK_P   = (91, 74, 134, 255)
INK_COOL_P = (28, 34, 51, 255)
FW_CROWD, FH_CROWD = 128, 48

LAYERS_P = {
    0: [(8,FH_CROWD,'bare',22,NIGHT3_P),(24,FH_CROWD,'tudung',24,NIGHT3_P),(40,FH_CROWD,'bare',20,NIGHT3_P),
        (56,FH_CROWD,'cap',22,NIGHT3_P),(72,FH_CROWD,'bare',21,NIGHT3_P),(88,FH_CROWD,'tudung',23,NIGHT3_P),
        (104,FH_CROWD,'bare',22,NIGHT3_P),(120,FH_CROWD,'cap',21,NIGHT3_P)],
    1: [(4,FH_CROWD,'tudung',28,NIGHT2_P),(20,FH_CROWD,'bare',30,NIGHT2_P),(34,FH_CROWD,'cap',27,NIGHT2_P),
        (48,FH_CROWD,'bare',29,NIGHT2_P),(64,FH_CROWD,'tudung',31,NIGHT2_P),(80,FH_CROWD,'bare',28,NIGHT2_P),
        (96,FH_CROWD,'cap',30,NIGHT2_P),(112,FH_CROWD,'bare',27,NIGHT2_P)],
    2: [(8,FH_CROWD,'bare',36,DUSK_P),(24,FH_CROWD,'tudung',38,DUSK_P),(40,FH_CROWD,'cap',34,DUSK_P),
        (56,FH_CROWD,'bare',37,DUSK_P),(72,FH_CROWD,'tudung',35,DUSK_P),(88,FH_CROWD,'bare',38,DUSK_P),
        (104,FH_CROWD,'cap',36,DUSK_P),(120,FH_CROWD,'bare',37,DUSK_P)],
}


def draw_fig(d: ImageDraw.Draw, cx: int, base_y: int, head_type: str,
             height: int, body_col: tuple, dy: int = 0) -> None:
    head_r = max(4, height // 5)
    top_y = base_y - height + dy
    hx, hy = cx, top_y + head_r
    bw = max(6, head_r * 2 - 2)
    # Body
    d.rectangle([cx - bw // 2, hy + head_r, cx + bw // 2, base_y + dy - 1], fill=body_col)
    # Head (circle via scan lines, no anti-aliasing)
    for yy in range(-head_r, head_r + 1):
        half_w = int((head_r ** 2 - yy ** 2) ** 0.5)
        if half_w > 0:
            row_y = hy + yy
            if 0 <= row_y < FH_CROWD:
                d.line([(max(0, hx - half_w), row_y), (min(FW_CROWD - 1, hx + half_w), row_y)], fill=body_col)
    if head_type == 'tudung':
        # Simple wider outline strip on sides
        for yy in range(-head_r, head_r // 2):
            row_y = hy + yy
            if 0 <= row_y < FH_CROWD:
                lx, rx = hx - head_r - 1, hx + head_r + 1
                if 0 <= lx < FW_CROWD: d.point([(lx, row_y)], fill=INK_COOL_P)
                if 0 <= rx < FW_CROWD: d.point([(rx, row_y)], fill=INK_COOL_P)
    elif head_type == 'cap':
        # Dark line above head for cap brim
        brim_y = hy - head_r - 1
        if 0 <= brim_y < FH_CROWD:
            d.line([(max(0, hx - head_r - 1), brim_y),
                    (min(FW_CROWD - 1, hx + head_r + 1), brim_y)], fill=INK_COOL_P)
    # Outline: top arc
    for yy in range(-head_r, 1):
        half_w = int((head_r ** 2 - yy ** 2) ** 0.5)
        for px in [(hx - half_w, hy + yy), (hx + half_w, hy + yy)]:
            if 0 <= px[0] < FW_CROWD and 0 <= px[1] < FH_CROWD:
                d.point([px], fill=INK_COOL_P)


def make_crowd_frame(dy: int = 0) -> Image.Image:
    img = Image.new("RGBA", (FW_CROWD, FH_CROWD), (0, 0, 0, 0))  # transparent background!
    d = ImageDraw.Draw(img)
    for layer_idx in range(3):
        for cx, by, ht, h, col in LAYERS_P[layer_idx]:
            draw_fig(d, cx, by, ht, h, col, dy)
    return img


def fix_crowd() -> None:
    print("3. Rebuilding crowd_bob with transparent background")
    frames = [make_crowd_frame(0), make_crowd_frame(-1)]
    n = len(frames)
    strip = Image.new("RGBA", (FW_CROWD * n, FH_CROWD), (0, 0, 0, 0))  # transparent
    for i, f in enumerate(frames):
        strip.paste(f, (i * FW_CROWD, 0), f)

    # Convert alpha=0 to exactly (0,0,0,0) and ensure all opaque pixels are palette colours
    arr = np.asarray(strip).copy()
    # Clear any near-magenta artifacts
    is_near_magenta = (arr[...,0] > 230) & (arr[...,2] > 230) & (arr[...,1] < 30) & (arr[...,3] > 0)
    arr[is_near_magenta] = [0, 0, 0, 0]
    strip = Image.fromarray(arr, "RGBA")

    out_png = OUT_DIR / "crowd_bob.png"
    strip.save(out_png)
    meta = {
        "frameWidth": FW_CROWD, "frameHeight": FH_CROWD, "frames": n,
        "fps": 4, "loop": True,
        "anchor": {"x": FW_CROWD // 2, "y": FH_CROWD},
        "squashFrames": [], "ground": False, "tile": True,
    }
    (OUT_DIR / "crowd_bob.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"  crowd_bob: saved with transparent bg")


def main() -> int:
    fix_ateh_idle_pull()
    rebuild_watch_pant()
    fix_crowd()
    return 0


if __name__ == "__main__":
    sys.exit(main())
