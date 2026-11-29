"""Master palette (DESIGN.md section 4) and OKLab colour maths shared by process, check and preview."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DESIGN = REPO_ROOT / "docs" / "DESIGN.md"

# Inks used for 1 px outlines (DESIGN section 3). `shadow` is allowed because it is the darkest
# palette colour used for contact shadows and some inner lines.
OUTLINE_NAMES = ("ink-warm", "ink-cool", "shadow")
# Cool materials get the cool ink, everything else the warm ink.
WARM_INK = "ink-warm"
COOL_INK = "ink-cool"

_M1 = np.array(
    [[0.4122214708, 0.5363325363, 0.0514459929],
     [0.2119034982, 0.6806995451, 0.1073969566],
     [0.0883024619, 0.2817188376, 0.6299787005]],
    dtype=np.float64,
)
_M2 = np.array(
    [[0.2104542553, 0.7936177850, -0.0040720468],
     [1.9779984951, -2.4285922050, 0.4505937099],
     [0.0259040371, 0.7827717662, -0.8086757660]],
    dtype=np.float64,
)


def srgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    """Convert (..., 3) uint8 sRGB to float OKLab."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.cbrt(linear @ _M1.T) @ _M2.T


def parse_palette(design_md: Path | None = None) -> list[tuple[str, tuple[int, int, int]]]:
    """Return [(name, (r, g, b))] from DESIGN.md section 4, in document order, without duplicates."""
    path = design_md or DEFAULT_DESIGN
    text = path.read_text(encoding="utf-8")
    section = re.search(r"^## 4\. Master palette\s*$(.*?)^## ", text, re.S | re.M)
    if section is None:
        raise SystemExit(f"error: '## 4. Master palette' section not found in {path}")
    entries: list[tuple[str, tuple[int, int, int]]] = []
    seen: set[str] = set()
    last_name = "colour"
    for match in re.finditer(r"(?:([a-z][a-z0-9-]*)\s+)?`#([0-9A-Fa-f]{6})`", section.group(1)):
        name, hex_code = match.group(1), match.group(2).upper()
        if name is None:  # "skin-a `#F6D2B0`/`#E3AE86`": the second colour is the shade
            name = f"{last_name}-shade"
        else:
            last_name = name
        if hex_code in seen:
            continue
        seen.add(hex_code)
        entries.append((name, tuple(int(hex_code[i : i + 2], 16) for i in (0, 2, 4))))
    if not entries:
        raise SystemExit(f"error: no colours found in the palette section of {path}")
    return entries


def load_palette(design_md: Path | None = None) -> np.ndarray:
    """The master palette as an (N, 3) uint8 array."""
    return np.array([rgb for _, rgb in parse_palette(design_md)], dtype=np.uint8)


class Palette:
    """The master palette with OKLab lookup helpers."""

    def __init__(self, design_md: Path | None = None) -> None:
        entries = parse_palette(design_md)
        self.names = [n for n, _ in entries]
        self.rgb = np.array([c for _, c in entries], dtype=np.uint8)
        self.lab = srgb_to_oklab(self.rgb)
        self.packed = (
            (self.rgb[:, 0].astype(np.uint32) << 16) | (self.rgb[:, 1].astype(np.uint32) << 8) | self.rgb[:, 2]
        )
        self._packed_set = {int(p) for p in self.packed}
        self.outline_ids = [self.names.index(n) for n in OUTLINE_NAMES if n in self.names]

    def __len__(self) -> int:
        return len(self.names)

    def contains(self, packed: np.ndarray) -> np.ndarray:
        """Boolean mask: which packed 0xRRGGBB values are master palette colours."""
        return np.isin(packed, self.packed)

    def nearest(self, rgb: np.ndarray, chunk: int = 1 << 16) -> np.ndarray:
        """Index of the nearest palette colour (OKLab) for each (..., 3) pixel."""
        flat = rgb.reshape(-1, 3)
        out = np.empty(flat.shape[0], dtype=np.intp)
        # Distinct colours only: sprites have few, so this is far faster than per-pixel.
        packed = pack(flat)
        uniq, inverse = np.unique(packed, return_inverse=True)
        uniq_rgb = unpack(uniq)
        lab = srgb_to_oklab(uniq_rgb)
        idx = np.empty(len(uniq), dtype=np.intp)
        pal_sq = (self.lab**2).sum(axis=1)
        for start in range(0, len(uniq), chunk):
            block = lab[start : start + chunk]
            idx[start : start + chunk] = (pal_sq[None, :] - 2.0 * (block @ self.lab.T)).argmin(axis=1)
        out[:] = idx[inverse.reshape(-1)]
        return out.reshape(rgb.shape[:-1])

    def lock(self, rgb: np.ndarray) -> np.ndarray:
        """Snap every pixel to its nearest master colour."""
        return self.rgb[self.nearest(rgb)]


def pack(rgb: np.ndarray) -> np.ndarray:
    """(..., 3) uint8 -> (...,) uint32 0xRRGGBB."""
    rgb = rgb.astype(np.uint32)
    return (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]


def unpack(packed: np.ndarray) -> np.ndarray:
    """(...,) uint32 -> (..., 3) uint8."""
    return np.stack([(packed >> 16) & 255, (packed >> 8) & 255, packed & 255], axis=-1).astype(np.uint8)
