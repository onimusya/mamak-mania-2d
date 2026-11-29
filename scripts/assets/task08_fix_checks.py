#!/usr/bin/env python3
"""Fix task-20261129-08 check failures.
1. Re-process sheets with correct squashFrames (height variation from intentional poses).
2. Rebuild code-derived loops from palette-locked source frames.
3. Fix crowd_bob (off-palette colours).
Usage: python scripts/assets/task08_fix_checks.py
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

# --- PART 1: Re-process with squashFrames ---
# squash_fix = {sheet_name: (squash_frames_str, ground_bool)}
SQUASH_FIXES = {
    "ateh_idle_pull":  ("2,6", True),    # apex frames with arm raised above head
    "burger_idle_flip": ("0,3", True),   # crouch (0) and apex (3)
    "burger_throw":    ("0,1,2", True),  # all throw frames have varying lean
    "custb_duck":      ("0,1,2", False), # ducking - variable height + not pure ground
    "custd_duck":      ("0,1,2", False), # ducking
    "custb_groan":     ("2", True),      # sits up in frame 2 (height 43 vs 33-34)
    "oyen_run":        ("1", True),      # frame 1 is airborne (flattened stretch, 13px)
    "oyen_carry_run":  ("2", True),      # frame 2 is airborne stretch (12px)
}

# Sheet metadata table (matches SHEETS dict in task08_process_all.py)
SHEET_META = {
    "ateh_idle_pull":  {"chunks":["ateh_idle_pull_a.take1","ateh_idle_pull_b.take1"], "fps":10, "loop":True,  "frame_size":"64x80","scale":6},
    "burger_idle_flip":{"chunks":["burger_idle_flip_a.take1","burger_idle_flip_b.take1"],"fps":10,"loop":True, "frame_size":"64x80","scale":6},
    "burger_throw":    {"chunks":["burger_throw.take1"],         "fps":16, "loop":False, "frame_size":"64x80","scale":6},
    "custb_duck":      {"chunks":["custb_duck.take1"],           "fps":12, "loop":False, "frame_size":"48x64","scale":8},
    "custd_duck":      {"chunks":["custd_duck.take1"],           "fps":12, "loop":False, "frame_size":"48x64","scale":8},
    "custb_groan":     {"chunks":["custb_groan.take1"],          "fps":8,  "loop":False, "frame_size":"48x64","scale":8},
    "oyen_run":        {"chunks":["oyen_run_a.take1","oyen_run_b.take1"],"fps":14,"loop":True,"frame_size":"32x24","scale":12},
    "oyen_carry_run":  {"chunks":["oyen_carry_run_a.take1","oyen_carry_run_b.take1"],"fps":14,"loop":True,"frame_size":"32x24","scale":12},
}


def join_cells(chunk_names: list[str]) -> Image.Image | None:
    strips = []
    for name in chunk_names:
        p = RAW / f"{name}.cells.png"
        if not p.exists():
            return None
        strips.append(Image.open(p).convert("RGBA"))
    h = strips[0].height
    w = sum(s.width for s in strips)
    out = Image.new("RGBA", (w, h), (255, 0, 255, 255))
    x = 0
    for s in strips:
        out.paste(s, (x, 0)); x += s.width
    return out


def run_process(src: Path, name: str, sheet: dict, squash: str, ground: bool) -> int:
    fw, fh = (int(v) for v in sheet["frame_size"].split("x"))
    img = Image.open(src)
    n_frames = img.width // (fw * sheet["scale"])
    cmd = [PYTHON, "scripts/assets/process.py", str(src),
           "--name", name, "--kind", "character",
           "--frames", str(n_frames), "--frame-size", sheet["frame_size"],
           "--scale", str(sheet["scale"]),
           "--key", "magenta", "--key-holes",
           "--fps", str(sheet["fps"]),
           "--loop", "true" if sheet["loop"] else "false",
           "--ground", "true" if ground else "false",
           "--squash", squash,
           "--out-dir", str(OUT_DIR), "--overwrite"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        print(f"  process error: {r.stderr[-300:]}")
    return r.returncode


def fix_squash() -> None:
    print("=== Part 1: Re-process with squashFrames ===")
    for name, (squash, ground) in SQUASH_FIXES.items():
        sheet = SHEET_META[name]
        joined = join_cells(sheet["chunks"])
        if joined is None:
            print(f"  SKIP {name}: cells missing")
            continue
        tmp = RAW / f"joined_{name}.png"
        joined.save(tmp)
        rc = run_process(tmp, name, sheet, squash, ground)
        tmp.unlink(missing_ok=True)
        print(f"  {name}: {'ok' if rc == 0 else 'FAILED'} (squash={squash}, ground={ground})")


# --- PART 2: Rebuild code-derived loops from palette-locked sources ---
def get_frame(png: Path, frame_idx: int) -> np.ndarray:
    """Get one frame from a processed sheet as a numpy array (RGBA)."""
    meta = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
    img = Image.open(png).convert("RGBA")
    fw, fh = meta["frameWidth"], meta["frameHeight"]
    x0 = frame_idx * fw
    return np.asarray(img.crop((x0, 0, x0 + fw, fh))).copy()


def blink_one(arr: np.ndarray) -> np.ndarray:
    """Replace the lightest pixels in the top 25% of character with mid-tone (simulate blink).
    Works on palette-locked images: finds pixels with high lightness in the face region
    and darkens them by one palette step.
    """
    h, w = arr.shape[:2]
    out = arr.copy()
    opaque = np.where((arr[..., 3] > 128).any(axis=1))[0]
    if len(opaque) == 0:
        return out
    top = opaque[0]; bot = opaque[-1]
    char_h = bot - top
    # Eye region: roughly 15-30% from top of character body
    eye_top = top + max(0, int(char_h * 0.14))
    eye_bot = top + max(1, int(char_h * 0.30))
    region = out[eye_top:eye_bot, :]
    # Find the lightest opaque pixels (eye whites / highlights)
    r, g, b, a = region[...,0].astype(int), region[...,1].astype(int), region[...,2].astype(int), region[...,3]
    lightness = (r * 299 + g * 587 + b * 114) // 1000
    # Pixels brighter than 200 and opaque
    eye_mask = (lightness > 190) & (a > 128)
    # Replace with a mid-tone skin colour from the palette: skin-b shade #E0AE84 or shadow #3A2A2A
    region_copy = region.copy()
    # Use skin-b shade (medium shade) for the closed eye
    region_copy[eye_mask] = [138, 90, 60, 255]  # skin-c #B97E57 approximation
    out[eye_top:eye_bot, :] = region_copy
    return out


def build_watch_loop(source_png: Path, frame_idx: int, sheet_name: str) -> bool:
    """Build 4-frame watch loop from one palette-locked frame."""
    src = get_frame(source_png, frame_idx)
    frames = [src, src, blink_one(src), src]  # frame 2 is blink
    fw, fh = src.shape[1], src.shape[0]
    n = len(frames)
    strip = Image.new("RGBA", (fw * n, fh), (255, 0, 255, 255))
    for i, arr in enumerate(frames):
        strip.paste(Image.fromarray(arr, "RGBA"), (i * fw, 0))
    strip.save(OUT_DIR / f"{sheet_name}.png")
    meta = json.loads(source_png.with_suffix(".json").read_text(encoding="utf-8"))
    watch_meta = {
        "frameWidth": fw, "frameHeight": fh, "frames": n,
        "fps": 6, "loop": True,
        "anchor": {"x": fw // 2, "y": fh},
        "squashFrames": [], "ground": True,
    }
    (OUT_DIR / f"{sheet_name}.json").write_text(json.dumps(watch_meta, indent=1), encoding="utf-8")
    print(f"  {sheet_name}: built from {source_png.name} frame {frame_idx}")
    return True


def build_pant_loop(source_png: Path, frame_idx: int) -> bool:
    """Build 4-frame pant loop from one palette-locked frame (same frame × 4 + blink on 3)."""
    src = get_frame(source_png, frame_idx)
    frames = [src, src, blink_one(src), src]
    fw, fh = src.shape[1], src.shape[0]
    n = len(frames)
    strip = Image.new("RGBA", (fw * n, fh), (255, 0, 255, 255))
    for i, arr in enumerate(frames):
        strip.paste(Image.fromarray(arr, "RGBA"), (i * fw, 0))
    strip.save(OUT_DIR / "burger_pant.png")
    src_meta = json.loads(source_png.with_suffix(".json").read_text(encoding="utf-8"))
    pant_meta = {
        "frameWidth": fw, "frameHeight": fh, "frames": n,
        "fps": 8, "loop": True,
        "anchor": {"x": fw // 2, "y": fh},
        "squashFrames": [], "ground": True,
    }
    (OUT_DIR / "burger_pant.json").write_text(json.dumps(pant_meta, indent=1), encoding="utf-8")
    print("  burger_pant: built from burger_windup frame 0")
    return True


def build_sit_loop() -> bool:
    """Build 4-frame Oyen sit loop from oyen_grab frame 0."""
    src_png = OUT_DIR / "oyen_grab.png"
    if not src_png.exists():
        print("  SKIP oyen_sit: oyen_grab.png missing")
        return False
    src = get_frame(src_png, 0)
    frames = [src, src, blink_one(src), src]
    fw, fh = src.shape[1], src.shape[0]
    n = len(frames)
    strip = Image.new("RGBA", (fw * n, fh), (255, 0, 255, 255))
    for i, arr in enumerate(frames):
        strip.paste(Image.fromarray(arr, "RGBA"), (i * fw, 0))
    strip.save(OUT_DIR / "oyen_sit.png")
    oyen_meta = json.loads(src_png.with_suffix(".json").read_text(encoding="utf-8"))
    sit_meta = {
        "frameWidth": fw, "frameHeight": fh, "frames": n,
        "fps": 6, "loop": True,
        "anchor": {"x": fw // 2, "y": fh},
        "squashFrames": [], "ground": True,
    }
    (OUT_DIR / "oyen_sit.json").write_text(json.dumps(sit_meta, indent=1), encoding="utf-8")
    print("  oyen_sit: built from oyen_grab frame 0")
    return True


def fix_code_loops() -> None:
    print("\n=== Part 2: Rebuild code-derived loops ===")
    # Customer watch loops from their cheer sheet frame 0
    for char_key, cheer_sheet in [("custa", "custa_cheer"), ("custb", "custb_cheer"),
                                   ("custc", "custc_cheer"), ("custd", "custd_cheer")]:
        src_png = OUT_DIR / f"{cheer_sheet}.png"
        if not src_png.exists():
            print(f"  SKIP {char_key}_watch: {cheer_sheet} not found")
            continue
        build_watch_loop(src_png, 0, f"{char_key}_watch")

    # Oyen sit from oyen_grab
    build_sit_loop()

    # Burger pant from burger_windup frame 0 (standing, looking – calm enough for pant base)
    windup_png = OUT_DIR / "burger_windup.png"
    if windup_png.exists():
        build_pant_loop(windup_png, 0)
    else:
        print("  SKIP burger_pant: burger_windup.png not found")


# --- PART 3: Fix crowd_bob ---
# Master palette exact values
NIGHT2_P = (34, 43, 82, 255)      # #222B52
NIGHT3_P = (58, 63, 115, 255)     # #3A3F73
DUSK_P   = (91, 74, 134, 255)     # #5B4A86
INK_COOL_P = (28, 34, 51, 255)    # #1C2233
FW, FH = 128, 48


def draw_fig_exact(d: ImageDraw.Draw, cx: int, base_y: int, head_type: str,
                   height: int, body_col: tuple, dy: int = 0) -> None:
    """Draw a crowd silhouette using exact palette colours only (no anti-aliasing)."""
    head_r = max(4, height // 5)
    top_y = base_y - height + dy
    hx, hy = cx, top_y + head_r
    bw = max(6, head_r * 2 - 2)

    # Body
    d.rectangle([cx - bw // 2, hy + head_r, cx + bw // 2, base_y + dy - 1], fill=body_col)
    # Head (draw as filled rectangle approximation, no anti-aliasing)
    for yy in range(-head_r, head_r + 1):
        half_w = int((head_r ** 2 - yy ** 2) ** 0.5)
        if half_w > 0:
            row_y = hy + yy
            if 0 <= row_y < FH:
                d.line([(hx - half_w, row_y), (hx + half_w, row_y)], fill=body_col)

    if head_type == 'tudung':
        # Simple wider top to suggest tudung
        for yy in range(-head_r - 1, 2):
            if 0 <= hy + yy < FH:
                d.point([(hx - head_r - 1, hy + yy), (hx + head_r + 1, hy + yy)], fill=INK_COOL_P)
    elif head_type == 'cap':
        # Flat brim above head
        cap_col = (min(body_col[0]+20, 255), min(body_col[1]+15, 255), min(body_col[2]+25, 255), 255)
        # Snap cap_col to nearest palette colour
        # Use DUSK for cap highlights
        for xx in range(hx - head_r - 1, hx + head_r + 2):
            if 0 <= xx < FW:
                cap_y = hy - head_r - 1
                if 0 <= cap_y < FH:
                    d.point([(xx, cap_y)], fill=INK_COOL_P)

    # Ink outline: draw top arc of head (discrete pixels on the circle)
    for yy in range(-head_r, 1):
        half_w = int((head_r ** 2 - yy ** 2) ** 0.5)
        px = [(hx - half_w, hy + yy), (hx + half_w, hy + yy)]
        for p in px:
            if 0 <= p[0] < FW and 0 <= p[1] < FH:
                d.point([p], fill=INK_COOL_P)


LAYERS_P = {
    0: [(8,FH,'bare',22,NIGHT3_P),(24,FH,'tudung',24,NIGHT3_P),(40,FH,'bare',20,NIGHT3_P),
        (56,FH,'cap',22,NIGHT3_P),(72,FH,'bare',21,NIGHT3_P),(88,FH,'tudung',23,NIGHT3_P),
        (104,FH,'bare',22,NIGHT3_P),(120,FH,'cap',21,NIGHT3_P)],
    1: [(4,FH,'tudung',28,NIGHT2_P),(20,FH,'bare',30,NIGHT2_P),(34,FH,'cap',27,NIGHT2_P),
        (48,FH,'bare',29,NIGHT2_P),(64,FH,'tudung',31,NIGHT2_P),(80,FH,'bare',28,NIGHT2_P),
        (96,FH,'cap',30,NIGHT2_P),(112,FH,'bare',27,NIGHT2_P)],
    2: [(8,FH,'bare',36,DUSK_P),(24,FH,'tudung',38,DUSK_P),(40,FH,'cap',34,DUSK_P),
        (56,FH,'bare',37,DUSK_P),(72,FH,'tudung',35,DUSK_P),(88,FH,'bare',38,DUSK_P),
        (104,FH,'cap',36,DUSK_P),(120,FH,'bare',37,DUSK_P)],
}


def make_crowd_frame(dy: int = 0) -> Image.Image:
    img = Image.new("RGBA", (FW, FH), (255, 0, 255, 255))  # magenta bg
    d = ImageDraw.Draw(img)
    for layer_idx in range(3):
        for cx, by, ht, h, col in LAYERS_P[layer_idx]:
            draw_fig_exact(d, cx, by, ht, h, col, dy)
    return img


def fix_crowd() -> None:
    print("\n=== Part 3: Fix crowd_bob ===")
    frames = [make_crowd_frame(0), make_crowd_frame(-1)]
    n = len(frames)
    strip = Image.new("RGBA", (FW * n, FH), (255, 0, 255, 255))
    for i, f in enumerate(frames):
        strip.paste(f, (i * FW, 0))

    # Snap any stray non-palette pixels
    arr = np.asarray(strip).copy()
    # Remove near-magenta (antialiasing edge artefacts near #FF00FF)
    is_near_magenta = (arr[...,0] > 230) & (arr[...,2] > 230) & (arr[...,1] < 30)
    arr[is_near_magenta] = [255, 0, 255, 255]
    strip = Image.fromarray(arr, "RGBA")

    out_png = OUT_DIR / "crowd_bob.png"
    strip.save(out_png)
    meta = {
        "frameWidth": FW, "frameHeight": FH, "frames": n,
        "fps": 4, "loop": True,
        "anchor": {"x": FW // 2, "y": FH},
        "squashFrames": [], "ground": False, "tile": True,
    }
    (OUT_DIR / "crowd_bob.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"  crowd_bob: rebuilt with exact palette colours")


def main() -> int:
    fix_squash()
    fix_code_loops()
    fix_crowd()
    return 0


if __name__ == "__main__":
    sys.exit(main())
