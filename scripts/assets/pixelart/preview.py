"""Animated GIF previews and contact sheets for critics (DESIGN.md section 15.3 closing note)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

from . import meta as metamod

GIF_UNIT_MS = 10  # GIF delays are whole hundredths of a second
COMMENT_TAG = "mamak-preview"  # starts the GIF comment written by write_gif
FPS_TOLERANCE = 0.005  # verify: the GIF may differ from the JSON fps by this share
MIN_FRAME_MS = 20  # browsers treat shorter delays as 100 ms
DEFAULT_BG = (58, 63, 115)  # night-3, so light and dark sprites both read
CHECKER = ((70, 74, 128), (62, 66, 118))


def frame_durations_ms(frames: int, fps: float) -> list[int]:
    """Per-frame GIF delays whose total is as close as possible to frames * 1000 / fps.

    GIF delays are multiples of 10 ms, so each boundary is rounded from the exact running time instead of
    rounding every frame, which keeps the whole loop on the JSON's fps (e.g. 8 frames at 16 fps = 500 ms)."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    if 1000.0 / fps < MIN_FRAME_MS:
        raise ValueError(f"{fps} fps is too fast for a GIF (frames must last at least {MIN_FRAME_MS} ms)")
    bounds = [int(round(i * 1000.0 / fps / GIF_UNIT_MS)) * GIF_UNIT_MS for i in range(frames + 1)]
    return [bounds[i + 1] - bounds[i] for i in range(frames)]


def unroll_count(frames: int, fps: float, max_repeats: int = 12, tolerance: float = 0.002) -> int:
    """How many times to repeat the cycle inside the GIF so that rounding to 10 ms leaves under 0.2% speed error
    (4 frames at 14 fps: one loop is 290 ms instead of 285.7 ms, seven loops are exactly 2000 ms)."""
    best, best_err = 1, float("inf")
    for r in range(1, max_repeats + 1):
        exact = r * frames * 1000.0 / fps
        err = abs(sum(frame_durations_ms(r * frames, fps)) - exact) / exact
        if err < best_err - 1e-12:
            best, best_err = r, err
        if err <= tolerance:
            return r
    return best


def split_frames(rgba: np.ndarray, meta: dict) -> list[np.ndarray]:
    fw, n = int(meta["frameWidth"]), int(meta["frames"])
    return [rgba[:, i * fw : (i + 1) * fw] for i in range(n)]


def _backdrop(size: tuple[int, int], bg: tuple[int, int, int] | None, scale: int) -> Image.Image:
    """Solid colour, or a soft checker (one square per art pixel block of 8) when bg is None."""
    w, h = size
    if bg is not None:
        return Image.new("RGBA", (w, h), bg + (255,))
    tile = 8 * scale
    ys, xs = np.mgrid[0:h, 0:w]
    pick = ((ys // tile) + (xs // tile)) % 2
    arr = np.where(pick[..., None] == 0, np.array(CHECKER[0], np.uint8), np.array(CHECKER[1], np.uint8))
    return Image.fromarray(np.dstack([arr, np.full((h, w), 255, np.uint8)]).astype(np.uint8), "RGBA")


def compose_frame(frame: np.ndarray, scale: int, bg: tuple[int, int, int] | None = DEFAULT_BG) -> Image.Image:
    img = Image.fromarray(frame, "RGBA").resize((frame.shape[1] * scale, frame.shape[0] * scale), Image.Resampling.NEAREST)
    canvas = _backdrop(img.size, bg, scale)
    canvas.alpha_composite(img)
    return canvas.convert("RGB")


def write_gif(png: Path, out_dir: Path, scale: int = 4, bg: tuple[int, int, int] | None = DEFAULT_BG) -> Path:
    """Write `<out_dir>/<name>.gif` for a multi-frame sheet, playing at the JSON's fps.

    A looping sheet repeats the cycle inside the GIF (see `unroll_count`) so GIF's 10 ms delay steps leave no
    speed error, then loops forever. A one-shot sheet (`loop` false) holds exactly one cycle and plays it once;
    its length may differ from the JSON by the 10 ms timing step (see `verify_gif`). The sheet's frames, fps and the repeat count go in the
    GIF comment so `verify_gif` can tell a stale preview from a current one."""
    meta = metamod.read_meta(png)
    if meta is None:
        raise ValueError(f"{png.name}: no sheet JSON")
    problems = metamod.validate_meta(meta)
    if problems:
        raise ValueError(f"{png.name}: bad JSON ({'; '.join(problems)})")
    if meta["frames"] < 2:
        raise ValueError(f"{png.name}: single frame, nothing to animate")
    with Image.open(png) as image:
        rgba = np.asarray(image.convert("RGBA"))
    cycle = [compose_frame(f, scale, bg) for f in split_frames(rgba, meta)]
    fps = float(meta["fps"])
    repeats = unroll_count(len(cycle), fps) if meta["loop"] else 1  # a one-shot sheet keeps exactly one cycle
    frames = cycle * repeats
    durations = frame_durations_ms(len(frames), fps)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{png.stem}.gif"
    options: dict = {"loop": 0} if meta["loop"] else {}
    comment = f"{COMMENT_TAG} frames={len(cycle)} fps={meta['fps']} cycles={repeats}".encode()
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, disposal=1, optimize=False,
                   comment=comment, **options)
    return out


def read_gif_timing(gif: Path) -> dict:
    """Stored delays, total ms, loop setting and the writer's comment of a GIF file."""
    with Image.open(gif) as image:
        delays = [int(f.info.get("duration", 0)) for f in ImageSequence.Iterator(image)]
        info = dict(image.info)
    comment = info.get("comment", b"")
    if isinstance(comment, bytes):
        comment = comment.decode("utf-8", "replace")
    return {"frames": len(delays), "durations": delays, "totalMs": sum(delays),
            "loopForever": info.get("loop") == 0, "comment": comment}


def _comment_fields(comment: str) -> dict[str, str] | None:
    if not comment.startswith(COMMENT_TAG):
        return None
    return dict(part.split("=", 1) for part in comment.split()[1:] if "=" in part)


def verify_gif(png: Path, gif: Path) -> tuple[bool, str]:
    """Does the GIF play at the sheet JSON's fps?

    Checks that the preview was written for the current frames and fps, that its total length equals
    cycles * frames * 1000 / fps (within 0.5% for a loop; within one 10 ms GIF step for a one-shot sheet, which
    must hold exactly one cycle), and that its loop flag matches the JSON."""
    meta = metamod.read_meta(png)
    if meta is None or metamod.validate_meta(meta):
        return False, f"{png.name}: sheet JSON missing or invalid"
    if not gif.exists():
        return False, f"{png.name}: no preview {gif.name}"
    timing = read_gif_timing(gif)
    fields = _comment_fields(timing["comment"])
    if fields is None:
        return False, f"{png.name}: {gif.name} was not written by preview.py (no comment); regenerate it"
    problems = []
    cycles = int(fields.get("cycles", "1"))
    if fields.get("frames") != str(meta["frames"]) or fields.get("fps") != str(meta["fps"]):
        problems.append(f"stale preview: made for {fields.get('frames')} frames at {fields.get('fps')} fps, JSON says {meta['frames']} at {meta['fps']} fps")
    played_fps = cycles * meta["frames"] * 1000.0 / timing["totalMs"] if timing["totalMs"] else 0.0
    exact_ms = cycles * meta["frames"] * 1000.0 / float(meta["fps"])
    # A one-shot cannot be unrolled, so its length is only as exact as the 10 ms GIF delay step (at most 5 ms off).
    one_shot_rounding = (not meta["loop"]) and abs(timing["totalMs"] - exact_ms) <= GIF_UNIT_MS / 2
    if abs(played_fps - float(meta["fps"])) / float(meta["fps"]) > FPS_TOLERANCE and not one_shot_rounding:
        problems.append(f"plays at {played_fps:.2f} fps, JSON says {meta['fps']} (tolerance {FPS_TOLERANCE:.1%})")
    if meta["loop"]:
        if abs(played_fps - float(meta["fps"])) / float(meta["fps"]) > FPS_TOLERANCE:
            problems.append(f"plays at {played_fps:.2f} fps, JSON says {meta['fps']} (tolerance {FPS_TOLERANCE:.1%})")
    else:  # one cycle only: the 10 ms GIF timing step is a share of the length, so compare milliseconds
        if cycles != 1:
            problems.append(f"one-shot sheet (loop false) holds {cycles} cycles, expected exactly 1")
        if abs(timing["totalMs"] - exact_ms) > GIF_UNIT_MS:
            problems.append(f"one-shot plays {timing['totalMs']} ms, JSON says {exact_ms:.0f} ms (tolerance {GIF_UNIT_MS} ms)")
    if timing["loopForever"] != bool(meta["loop"]):
        problems.append(f"GIF loops forever = {timing['loopForever']}, JSON loop = {meta['loop']}")
    text = (f"{png.name}: JSON {meta['fps']} fps, GIF {cycles} cycle(s) of {meta['frames']} frames in "
            f"{timing['totalMs']} ms = {played_fps:.2f} fps")
    return (not problems), text + ("" if not problems else " -> " + "; ".join(problems))


def contact_sheet(pngs: list[Path], out: Path, max_width: int = 1100, bg: tuple[int, int, int] | None = None) -> Path:
    """One row per sheet: a label, then every frame at a whole-number zoom on a checkerboard."""
    font = ImageFont.load_default(size=13)
    rows: list[Image.Image] = []
    for png in pngs:
        meta = metamod.read_meta(png)
        with Image.open(png) as image:
            rgba = np.asarray(image.convert("RGBA"))
        frames = split_frames(rgba, meta) if meta and not metamod.validate_meta(meta) else [rgba]
        fw = frames[0].shape[1]
        scale = max(1, min(4, max_width // max(1, fw * len(frames))))
        strip = compose_frame(np.concatenate(frames, axis=1), scale, bg)
        label = f"{png.stem}  {fw}x{frames[0].shape[0]}"
        if len(frames) > 1 and meta:
            label += f"  {len(frames)} frames @ {meta['fps']} fps  loop={meta['loop']}"
        row = Image.new("RGB", (max(strip.width, 360), strip.height + 20), (30, 30, 40))
        ImageDraw.Draw(row).text((4, 2), label, fill=(240, 240, 240), font=font)
        row.paste(strip, (0, 20))
        rows.append(row)
    if not rows:
        raise ValueError("no sheets for the contact sheet")
    width = max(r.width for r in rows)
    sheet = Image.new("RGB", (width, sum(r.height + 6 for r in rows)), (20, 20, 28))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 6
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)
    return out
