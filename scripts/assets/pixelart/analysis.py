"""Image measurements shared by `process` (which fixes things) and `check` (which judges them)."""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from .palette import Palette, pack, srgb_to_oklab

# An edge pixel is "darkest shade" when it is not lighter than the darkest opaque pixel in its 5x5
# neighbourhood by more than this OKLab lightness, and is itself a dark colour.
DARKEST_SLACK = 0.04
DARK_LIGHTNESS_CAP = 0.55

EIGHT = np.ones((3, 3), dtype=bool)


def edge_mask(opaque: np.ndarray) -> np.ndarray:
    """Silhouette edge: opaque pixels with a transparent 4-neighbour (outside the frame counts as transparent)."""
    p = np.pad(opaque, 1, constant_values=False)
    inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return opaque & ~inner


def island_sizes(opaque: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """8-connected components of the opaque mask: (label image, size per label incl. label 0)."""
    labels, n = ndimage.label(opaque, structure=EIGHT)
    sizes = np.bincount(labels.ravel(), minlength=n + 1)
    return labels, sizes


def stray_pixels(opaque: np.ndarray) -> np.ndarray:
    """Mask of opaque pixels that form a 1 px island (no opaque 8-neighbour)."""
    labels, sizes = island_sizes(opaque)
    return opaque & (sizes[labels] == 1)


def silhouette_rows(opaque: np.ndarray) -> tuple[int, int] | None:
    """(top row, bottom row) of the opaque pixels, or None for an empty frame."""
    rows = np.nonzero(opaque.any(axis=1))[0]
    if len(rows) == 0:
        return None
    return int(rows[0]), int(rows[-1])


def outline_ok(rgb: np.ndarray, opaque: np.ndarray, palette: Palette) -> tuple[np.ndarray, np.ndarray]:
    """For each silhouette edge pixel, does it use an outline ink or the darkest shade around it?

    Returns (edge mask, ok mask); ok is only meaningful where edge is True."""
    edge = edge_mask(opaque)
    lab = srgb_to_oklab(rgb)
    lightness = lab[..., 0]
    packed = pack(rgb)
    ink = np.isin(packed, palette.packed[palette.outline_ids]) & opaque
    masked = np.where(opaque, lightness, np.inf)
    local_min = ndimage.minimum_filter(masked, size=5, mode="constant", cval=np.inf)
    darkest = opaque & (lightness <= local_min + DARKEST_SLACK) & (lightness <= DARK_LIGHTNESS_CAP)
    return edge, (ink | darkest) & edge


def ink_for(rgb: np.ndarray, palette: Palette) -> np.ndarray:
    """Outline ink (palette index) per pixel: cool ink for blue/steel colours, warm ink for the rest."""
    lab = srgb_to_oklab(rgb)
    cool = lab[..., 2] < 0.0  # OKLab b < 0: bluish
    warm_id = palette.names.index("ink-warm")
    cool_id = palette.names.index("ink-cool")
    return np.where(cool, cool_id, warm_id)
