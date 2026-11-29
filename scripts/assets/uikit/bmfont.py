"""Minimal reader and renderer for the BMFont XML fonts in assets/fonts/bitmap (the same files Phaser loads)."""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path
from PIL import Image
from common import Img, REPO, C

BITMAP_DIR = REPO / "assets" / "fonts" / "bitmap"


@dataclass
class BitmapFont:
    name: str
    line_height: int
    base: int
    atlas: Image.Image
    chars: dict[int, dict]

    @classmethod
    def load(cls, name: str, directory: Path = BITMAP_DIR) -> "BitmapFont":
        xml = (directory / f"{name}.xml").read_text(encoding="utf-8")
        common = re.search(r'<common lineHeight="(\d+)" base="(\d+)"', xml)
        chars = {}
        for m in re.finditer(r"<char ([^/]*)/>", xml):
            attrs = {k: int(v) for k, v in re.findall(r'(\w+)="(-?\d+)"', m.group(1))}
            chars[attrs["id"]] = attrs
        return cls(name, int(common.group(1)), int(common.group(2)), Image.open(directory / f"{name}.png").convert("RGBA"), chars)

    def width(self, text: str) -> int:
        return sum(self.chars.get(ord(c), self.chars[ord("?")])["xadvance"] for c in text)

    def draw(self, img: Img, text: str, x: int, y: int, colour, shadow=None, outline=None) -> tuple[int, int, int, int]:
        """Draw `text` with its top-left at (x, y); returns the ink bbox (x0, y0, x1, y1). `shadow`: 1 px drop shadow colour.
        `outline`: 1 px outline colour (8 directions)."""
        col = C(colour)
        pen = x
        boxes = []
        for ch in text:
            g = self.chars.get(ord(ch), self.chars[ord("?")])
            if g["width"]:
                boxes.append((pen + g["xoffset"], y + g["yoffset"], g))
            pen += g["xadvance"]

        def stamp(dx: int, dy: int, c) -> None:
            for gx, gy, g in boxes:
                for yy in range(g["height"]):
                    for xx in range(g["width"]):
                        if self.atlas.getpixel((g["x"] + xx, g["y"] + yy))[3]:
                            img.set(gx + xx + dx, gy + yy + dy, c)
        if outline:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy:
                        stamp(dx, dy, outline)
        if shadow:
            stamp(0, 1, shadow)
        stamp(0, 0, col)
        xs = [gx for gx, _, _ in boxes]
        return (min(xs), y, pen, y + self.line_height) if boxes else (x, y, x, y)
