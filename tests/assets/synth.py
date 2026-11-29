"""Small synthetic sheets for the asset pipeline tests: one good sheet and helpers to break one rule at a time."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "assets"))

from pixelart.palette import Palette  # noqa: E402

PALETTE = Palette()
FW, FH, FRAMES = 16, 24, 3


def colour(name: str) -> tuple[int, int, int]:
    return tuple(int(v) for v in PALETTE.rgb[PALETTE.names.index(name)])  # type: ignore[return-value]


def frame(top: int = 3, bottom: int = 22, ring: str = "ink-warm", fill: str = "dough-2") -> np.ndarray:
    """One RGBA frame: a filled body with a 1 px ring, x 3..12, rows top..bottom."""
    img = np.zeros((FH, FW, 4), dtype=np.uint8)
    img[top : bottom + 1, 3:13, :3] = colour(ring)
    img[top + 1 : bottom, 4:12, :3] = colour(fill)
    img[top : bottom + 1, 3:13, 3] = 255
    return img


def textured_frame(top: int = 3, bottom: int = 22, seed: int = 0) -> np.ndarray:
    """Like `frame` but with a random 4-colour interior, so a block grid shows in every row and column."""
    img = frame(top, bottom)
    rng = np.random.default_rng(seed)
    names = ["dough-1", "dough-2", "dough-3", "dough-4"]
    for y in range(top + 1, bottom):
        for x in range(4, 12):
            img[y, x, :3] = colour(names[int(rng.integers(0, 4))])
    return img


def good_frames() -> list[np.ndarray]:
    return [frame() for _ in range(FRAMES)]


def good_meta() -> dict:
    return {"frameWidth": FW, "frameHeight": FH, "frames": FRAMES, "fps": 10, "loop": True,
            "anchor": {"x": FW // 2, "y": FH - 2}, "squashFrames": []}


def write_sheet(folder: Path, frames: list[np.ndarray], meta: dict | None, name: str = "hero_run") -> Path:
    """Write `<folder>/characters/<name>.png` (+ .json) and return the PNG path."""
    out = folder / "characters"
    out.mkdir(parents=True, exist_ok=True)
    png = out / f"{name}.png"
    Image.fromarray(np.concatenate(frames, axis=1), "RGBA").save(png)
    if meta is not None:
        png.with_suffix(".json").write_text(json.dumps(meta), encoding="utf-8")
    return png


def reference_image(upscale: int = 1, size: tuple[int, int] = (640, 360), seed: int = 7) -> np.ndarray:
    """Palette-coloured noise at `size` / upscale, then enlarged by `upscale` (nearest neighbour)."""
    rng = np.random.default_rng(seed)
    w, h = size[0] // upscale, size[1] // upscale
    idx = rng.integers(0, len(PALETTE), size=(h, w))
    rgb = PALETTE.rgb[idx]
    rgb = np.repeat(np.repeat(rgb, upscale, axis=0), upscale, axis=1)
    return np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)]).astype(np.uint8)


def write_reference(folder: Path, array: np.ndarray, name: str = "R99-test.desktop.png") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / name
    Image.fromarray(array, "RGBA").save(png)
    return png
