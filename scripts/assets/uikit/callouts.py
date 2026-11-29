"""Callout word art (DESIGN section 9.5): display font, 2 px dark outline, one colour scheme per word.
Words are baked as sprites; the game scales, tilts and fades them (pop 0 -> 1.25 -> 1.0, float up 12 px, fade at 0.6 s)."""
from __future__ import annotations
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import Img, REPO

FONT = REPO / "assets" / "fonts" / "source" / "jersey10" / "Jersey10-Regular.ttf"
PPEM = 2800 / 75  # 2x the font's pixel grid: crisp, cap height 20 px
PAD = 6

# name -> (text, face, highlight, shade)
SCHEMES = {
    "mantap": ("MANTAP!", "gold-2", "gold-1", "gold-3"),
    "shiok": ("SHIOK!", "neon-cyan", "glass-hi", "info"),
    "terbaik": ("TERBAIK!", "neon-pink", "cream-1", "maroon-1"),
    "fuyoh": ("FUYOH!", "gold-2", "gold-1", "gold-3"),
    "alamak": ("ALAMAK!", "danger", "red-1", "red-3"),
    "aiyo": ("AIYO!", "glow-amber", "gold-1", "dough-3"),
    "pedas": ("PEDAS!", "sambal-1", "spark-2", "sambal-2"),
    "chef_amuk": ("CHEF AMUK!", "red-2", "red-1", "red-3"),
    "puas_hati": ("PUAS HATI!", "good", "bulb-core", "leaf-2"),
    "level_up": ("LEVEL UP!", "info", "glass-hi", "blue-2"),
    "new_best": ("NEW BEST!", "gold-2", "gold-1", "gold-3"),
}


def text_mask(text: str) -> np.ndarray:
    font = ImageFont.truetype(str(FONT), PPEM)
    box = font.getbbox(text, anchor="ls")
    w, h = int(box[2] - box[0]) + 2 * PAD, int(box[3] - box[1]) + 2 * PAD
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((PAD - box[0], PAD - box[1]), text, font=font, fill=255, anchor="ls")
    return np.array(im) >= 128


def _dilate(m: np.ndarray, diagonal: bool) -> np.ndarray:
    p = np.pad(m, 1)
    out = m.copy()
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) + (((-1, -1), (-1, 1), (1, -1), (1, 1)) if diagonal else ()):
        out |= p[1 + dy : 1 + dy + m.shape[0], 1 + dx : 1 + dx + m.shape[1]]
    return out


def sparkle(img: Img, cx: int, cy: int, r: int = 3) -> None:
    for i in range(-r, r + 1):
        img.set(cx + i, cy, "bulb-core" if abs(i) < r else "bulb-warm")
        img.set(cx, cy + i, "bulb-core" if abs(i) < r else "bulb-warm")
    img.set(cx, cy, "bulb-core")


def callout(name: str) -> Img:
    text, face, hi, sh = SCHEMES[name]
    m = text_mask(text)
    # leave room for the outline and any decoration
    m = np.pad(m, 4)
    o1 = _dilate(m, True)
    o2 = _dilate(o1, False)
    h, w = m.shape
    img = Img(w, h)
    for y in range(h):
        for x in range(w):
            if o2[y, x] and not m[y, x]:
                img.set(x, y, "ink-warm")
    up = np.pad(m, ((1, 0), (0, 0)))[:-1]
    up2 = np.pad(m, ((2, 0), (0, 0)))[:-2]
    down = np.pad(m, ((0, 1), (0, 0)))[1:]
    down2 = np.pad(m, ((0, 2), (0, 0)))[2:]
    for y in range(h):
        for x in range(w):
            if not m[y, x]:
                continue
            if not up[y, x]:
                c = hi
            elif not down[y, x]:
                c = sh
            elif not down2[y, x]:
                c = sh
            else:
                c = face
            img.set(x, y, c)
    # trim empty rows/columns, keep the outline
    ys, xs = np.nonzero(o2)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    extra_t = 8 if name in ("fuyoh", "alamak") else 0
    out = Img(int(x1 - x0 + 1 + 8), int(y1 - y0 + 1 + extra_t + 4))
    out.paste(_crop(img, x0, y0, x1, y1), 4, extra_t + 2)
    if name == "fuyoh":
        sparkle(out, 7, 6, 4)
        sparkle(out, out.w - 9, 9, 3)
        sparkle(out, out.w // 2 + 6, 3, 2)
    if name == "alamak":
        rnd = random.Random(5)
        for _ in range(7):  # soot flecks floating above and a few smudges on the letters
            sx, sy = rnd.randrange(8, out.w - 10), rnd.randrange(0, 8)
            out.rect(sx, sy, sx + 1, sy + 1, "ink-cool")
            if rnd.random() < 0.5:
                out.set(sx + 2, sy + 1, "steel-4")
        for _ in range(9):
            sx, sy = rnd.randrange(8, out.w - 10), rnd.randrange(extra_t + 6, out.h - 8)
            if out.px[sx, sy] == (232, 69, 60, 255) or out.px[sx, sy] == (232, 69, 60, 255):
                out.rect(sx, sy, sx + 1, sy + 1, "steel-4")
    return out


def _crop(img: Img, x0: int, y0: int, x1: int, y1: int) -> Img:
    out = Img(int(x1 - x0 + 1), int(y1 - y0 + 1))
    for y in range(out.h):
        for x in range(out.w):
            out.px[x, y] = img.px[int(x0) + x, int(y0) + y]
    return out


def all_callouts() -> dict[str, Img]:
    return {f"ui_callout_{k}": callout(k) for k in SCHEMES}
