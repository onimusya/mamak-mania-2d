"""Background removal for generated sprites on a flat key colour."""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from .palette import pack, srgb_to_oklab

NAMED_KEYS = {"magenta": (255, 0, 255), "green": (0, 255, 0), "cyan": (0, 255, 255), "blue": (0, 0, 255)}


def parse_key(value: str) -> tuple[int, int, int] | str:
    """'auto', 'none', a name from NAMED_KEYS, or '#RRGGBB' / 'R,G,B'."""
    v = value.strip().lower()
    if v in ("auto", "none"):
        return v
    if v in NAMED_KEYS:
        return NAMED_KEYS[v]
    if v.startswith("#") and len(v) == 7:
        return tuple(int(v[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]
    parts = v.split(",")
    if len(parts) == 3:
        return tuple(int(p) for p in parts)  # type: ignore[return-value]
    raise ValueError(f"cannot read key colour '{value}' (use auto, none, magenta, #RRGGBB or R,G,B)")


def border_colour(rgb: np.ndarray) -> tuple[int, int, int]:
    """Most common colour on the image border (4 bits per channel, averaged in its bin)."""
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    q = pack(border >> 4 << 4)
    uniq, counts = np.unique(q, return_counts=True)
    best = uniq[counts.argmax()]
    members = border[q == best]
    return tuple(int(v) for v in members.mean(axis=0).round())  # type: ignore[return-value]


def background_mask(rgb: np.ndarray, key: tuple[int, int, int], tol: float = 0.12, enclosed: int = 0, holes: bool = False) -> np.ndarray:
    """True where the pixel is background: within `tol` (OKLab) of the key and connected to the border.
    `enclosed=N` also clears key-coloured pockets of at most N px that are not connected to the border
    (gaps between letters); bigger key-like areas stay, so a pink badge is not eaten.
    With `holes` also every enclosed pixel near the key (gaps between an arm, a tray and the head)."""
    lab = srgb_to_oklab(rgb)
    key_lab = srgb_to_oklab(np.array(key, dtype=np.uint8))
    close = np.sqrt(((lab - key_lab) ** 2).sum(axis=2)) < tol
    if holes:
        return close
    labels, n = ndimage.label(close)
    if n == 0:
        return np.zeros(close.shape, dtype=bool)
    border_labels = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    border_labels = border_labels[border_labels > 0]
    keep = np.isin(labels, border_labels)
    if enclosed > 0:
        sizes = np.bincount(labels.ravel(), minlength=n + 1)
        small = np.nonzero(sizes <= enclosed)[0]
        keep |= np.isin(labels, small[small > 0])
    return keep


def defringe(rgb: np.ndarray, opaque: np.ndarray, key: tuple[int, int, int], tol: float = 0.22, iterations: int = 2) -> np.ndarray:
    """Clear edge pixels that are still tinted by the key colour (anti-aliasing leftovers)."""
    lab = srgb_to_oklab(rgb)
    key_lab = srgb_to_oklab(np.array(key, dtype=np.uint8))
    near_key = np.sqrt(((lab - key_lab) ** 2).sum(axis=2)) < tol
    out = opaque.copy()
    for _ in range(iterations):
        padded = np.pad(out, 1, constant_values=False)
        touches_clear = ~(padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:])
        out &= ~(touches_clear & near_key)
    return out


def source_opacity(rgb: np.ndarray, key: str = "auto", tol: float = 0.12, enclosed: int = 0, holes: bool = False) -> tuple[np.ndarray, tuple[int, int, int] | None]:
    """(opaque mask, key colour used). key 'none' keeps every pixel."""
    parsed = parse_key(key)
    if parsed == "none":
        return np.ones(rgb.shape[:2], dtype=bool), None
    colour = border_colour(rgb) if parsed == "auto" else parsed
    return ~background_mask(rgb, colour, tol, enclosed, holes), colour  # type: ignore[arg-type]


__all__ = ["source_opacity", "defringe", "parse_key", "background_mask", "border_colour"]
