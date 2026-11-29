"""Shared helpers for the code-drawn UI kit (task 11): master palette lookup, a tiny RGBA pixel canvas and sheet writer."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts" / "assets"))
from pixelart.palette import Palette  # noqa: E402

PAL = Palette()
_RGB = {n: tuple(int(v) for v in PAL.rgb[i]) for i, n in enumerate(PAL.names)}
# The palette parser names the second tone of "skin-a" style pairs "<name>-shade"; DESIGN names stay as written.
Colour = "str | tuple[int, int, int, int]"


def C(c) -> tuple[int, int, int, int]:
    """Palette name (DESIGN section 4) or RGBA tuple -> RGBA tuple."""
    if isinstance(c, str):
        r, g, b = _RGB[c]
        return (r, g, b, 255)
    return c


def rgb(name: str) -> tuple[int, int, int]:
    return _RGB[name]


class Img:
    """RGBA pixel canvas with inclusive-coordinate drawing helpers. Colours are palette names."""

    def __init__(self, w: int, h: int, fill=None) -> None:
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w, h), C(fill) if fill else (0, 0, 0, 0))
        self.px = self.im.load()

    def set(self, x: int, y: int, c) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = C(c) if c is not None else (0, 0, 0, 0)

    def get(self, x: int, y: int) -> tuple[int, int, int, int]:
        return self.px[x, y]

    def rect(self, x0: int, y0: int, x1: int, y1: int, c) -> None:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def hline(self, x0: int, x1: int, y: int, c) -> None:
        self.rect(x0, y, x1, y, c)

    def vline(self, x: int, y0: int, y1: int, c) -> None:
        self.rect(x, y0, x, y1, c)

    def paste(self, other: "Img", x: int, y: int) -> None:
        """Copy the opaque pixels of `other` with its top-left at (x, y)."""
        for yy in range(other.h):
            for xx in range(other.w):
                p = other.px[xx, yy]
                if p[3]:
                    self.set(x + xx, y + yy, p)

    def art(self, rows: list[str], legend: dict[str, str | None], x: int = 0, y: int = 0) -> None:
        """Draw ASCII art: each char maps to a palette name through `legend` ('.' and ' ' are transparent)."""
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch in ". ":
                    continue
                self.set(x + xx, y + yy, legend[ch])

    def opaque_mask(self) -> list[list[bool]]:
        return [[self.px[x, y][3] > 0 for x in range(self.w)] for y in range(self.h)]


def add_outline(img: Img, colour: str = "ink-warm", diagonal: bool = False) -> Img:
    """Return a canvas 2 px larger in each axis with a 1 px outline around the opaque pixels of `img`."""
    out = Img(img.w + 2, img.h + 2)
    mask = img.opaque_mask()
    for y in range(img.h):
        for x in range(img.w):
            if mask[y][x]:
                out.set(x + 1, y + 1, img.px[x, y])
    for y in range(-1, img.h + 1):
        for x in range(-1, img.w + 1):
            if 0 <= x < img.w and 0 <= y < img.h and mask[y][x]:
                continue
            near = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (-1, -1), (1, -1), (-1, 1)) if diagonal else ()):
                xx, yy = x + dx, y + dy
                if 0 <= xx < img.w and 0 <= yy < img.h and mask[yy][xx]:
                    near = True
                    break
            if near:
                out.set(x + 1, y + 1, colour)
    return out


def hstack(frames: list[Img]) -> Img:
    fw, fh = frames[0].w, frames[0].h
    sheet = Img(fw * len(frames), fh)
    for i, f in enumerate(frames):
        assert (f.w, f.h) == (fw, fh), f"frame {i} is {f.w}x{f.h}, expected {fw}x{fh}"
        sheet.paste(f, i * fw, 0)
    return sheet


def write_sheet(frames: list[Img] | Img, name: str, out_dir: Path, extra: dict | None = None, anchor: tuple[float, float] | None = None) -> Path:
    """Write <name>.png (horizontal strip) and <name>.json (DESIGN section 15.2 keys plus `extra`)."""
    frames = frames if isinstance(frames, list) else [frames]
    sheet = hstack(frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / f"{name}.png"
    sheet.im.save(png, optimize=True)
    fw, fh = frames[0].w, frames[0].h
    ax, ay = anchor if anchor is not None else (fw / 2, fh / 2)
    meta = {"frameWidth": fw, "frameHeight": fh, "frames": len(frames), "fps": 1, "loop": False,
            "anchor": {"x": ax, "y": ay}, "squashFrames": []}
    if extra:
        meta.update(extra)
    (out_dir / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    return png
