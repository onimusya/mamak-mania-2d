"""Code-drawn panels, buttons, toggles, sliders, touch buttons and trims (DESIGN section 9, task 11).

Everything is drawn pixel by pixel from master palette names, so the sheets pass `scripts/assets/check.py`
without a clean-up pass. 9-slice sources keep their edges free of along-the-edge detail, because Phaser stretches
the edge slices; the patterned parts (songket lattice, marble veins, receipt teeth, dashes) are separate trims.
"""
from __future__ import annotations
import math
import random
import numpy as np
from common import Img, PAL, C

# ---------------------------------------------------------------- generic helpers

def disc(img: Img, cx: float, cy: float, r: float, c) -> None:
    for y in range(img.h):
        for x in range(img.w):
            if math.hypot(x - cx, y - cy) <= r:
                img.set(x, y, c)


def poly(img: Img, pts: list[tuple[float, float]], c, ox: float = 0, oy: float = 0) -> None:
    """Fill a polygon, testing pixel centres. Points are in pixel units, origin at (ox, oy)."""
    n = len(pts)
    for y in range(img.h):
        for x in range(img.w):
            px, py = x + 0.5 - ox, y + 0.5 - oy
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                img.set(x, y, c)


def desaturate(img: Img, amount: float = 0.5) -> Img:
    """Halve the chroma of every pixel and snap back to the nearest master colour (DESIGN 9.2 disabled state)."""
    from pixelart.palette import srgb_to_oklab
    out = Img(img.w, img.h)
    cache: dict[tuple, tuple] = {}
    for y in range(img.h):
        for x in range(img.w):
            p = img.px[x, y]
            if not p[3]:
                continue
            if p not in cache:
                lab = srgb_to_oklab(np.array([[p[:3]]], dtype=np.uint8))[0, 0]
                target = np.array([lab[0], lab[1] * (1 - amount), lab[2] * (1 - amount)])
                d = ((PAL.lab - target) ** 2).sum(axis=1)
                i = int(d.argmin())
                cache[p] = tuple(int(v) for v in PAL.rgb[i]) + (255,)
            out.px[x, y] = cache[p]
    return out


def layer_of(x: int, y: int, x0: int, y0: int, x1: int, y1: int) -> tuple[int, str]:
    """Distance (in px) from the nearest edge of the rect and which side that is ('tl' top/left, 'br' bottom/right)."""
    dl, dr, dt, db = x - x0, x1 - x, y - y0, y1 - y
    d = min(dl, dr, dt, db)
    if d == dl or d == dt:
        # corners: split on the diagonal so the bevel flips cleanly
        if d == dr or d == db:
            return d, "tl" if (x - x0) + (y - y0) < (x1 - x) + (y1 - y) else "br"
        return d, "tl"
    return d, "br"


def bevel_box(img: Img, x0: int, y0: int, x1: int, y1: int, rule, cut: bool = True) -> None:
    """Fill a rect where `rule(layer, side)` gives the colour (None = transparent). Corner pixels are cut when `cut`."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if cut and (x, y) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                continue
            layer, side = layer_of(x, y, x0, y0, x1, y1)
            col = rule(layer, side)
            if col is not None:
                img.set(x, y, col)


def rivet(img: Img, cx: int, cy: int, ring, centre) -> None:
    for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
        img.set(cx + dx, cy + dy, ring)
    img.set(cx, cy, centre)


def corner_rivets(img: Img, x0: int, y0: int, x1: int, y1: int, off: int, ring, centre) -> None:
    for cx, cy in ((x0 + off, y0 + off), (x1 - off, y0 + off), (x0 + off, y1 - off), (x1 - off, y1 - off)):
        rivet(img, cx, cy, ring, centre)

# ---------------------------------------------------------------- panels (9-slice, 6 px corners)

PANEL_SIZE = 20  # 6 + 8 + 6


def panel_steel() -> Img:
    """HUD chips and small panels: light brushed steel with rivets."""
    img = Img(PANEL_SIZE, PANEL_SIZE)

    def rule(layer: int, side: str):
        if layer == 0:
            return "ink-cool"
        if layer == 1:
            return "steel-1" if side == "tl" else "steel-3"
        return "steel-2"
    bevel_box(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, rule)
    corner_rivets(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, 3, "steel-4", "steel-1")
    return img


def panel_steel_dark() -> Img:
    """Dark HUD chip: light text (steel-1, text-light, gold-1) on steel-4."""
    img = Img(PANEL_SIZE, PANEL_SIZE)

    def rule(layer: int, side: str):
        if layer == 0:
            return "ink-cool"
        if layer == 1:
            return "steel-2" if side == "tl" else "steel-3"
        return "steel-4"
    bevel_box(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, rule)
    corner_rivets(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, 3, "ink-cool", "steel-2")
    return img


def panel_marble() -> Img:
    """Menus: cream marble inside a riveted steel frame. The veins are the separate `ui_tile_marble`."""
    img = Img(PANEL_SIZE, PANEL_SIZE)

    def rule(layer: int, side: str):
        return ["ink-cool", "steel-1" if side == "tl" else "steel-2", "steel-2", "steel-2", "steel-3", "ink-warm"][layer] if layer < 6 else "cream-1"
    bevel_box(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, rule)
    corner_rivets(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, 3, "steel-4", "steel-1")
    return img


def panel_songket() -> Img:
    """Modal frames, headers, boss banners: gold border on maroon. The lattice is the separate `ui_trim_songket`."""
    img = Img(PANEL_SIZE, PANEL_SIZE)

    def rule(layer: int, side: str):
        if layer == 0:
            return "ink-warm"
        if layer < 6:
            return ["", "gold-1" if side == "tl" else "gold-3", "gold-2", "gold-2", "gold-3", "gold-4"][layer]
        return "maroon-1"
    bevel_box(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, rule)
    corner_rivets(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, 3, "gold-4", "gold-1")
    return img


def panel_receipt() -> Img:
    """Thermal paper: flat body with a cream-3 edge. Zigzag teeth are the separate `ui_trim_receipt_top/bottom`."""
    img = Img(PANEL_SIZE, PANEL_SIZE)

    def rule(layer: int, side: str):
        if layer == 0:
            return "ink-warm"
        if layer == 1 and side == "br":
            return "cream-2"
        return "cream-1"
    bevel_box(img, 0, 0, PANEL_SIZE - 1, PANEL_SIZE - 1, rule, cut=False)
    return img


def trim_songket() -> Img:
    """Pucuk rebung (bamboo shoot) row, 8x5, tiles horizontally along the inside of the songket frame (on maroon)."""
    rows = ["...KK...",
            "..KGHK..",
            ".KGGHgK.",
            "KGGGgggK",
            "KKKKKKKK"]
    legend = {"K": "ink-warm", "G": "gold-2", "H": "gold-1", "g": "gold-3"}
    img = Img(8, 5)
    img.art(rows, legend)
    return img


def trim_receipt(top: bool) -> Img:
    """Torn-paper teeth, 8x4, tile horizontally; `top` teeth point up, the bottom ones down."""
    rows = ["...KK...",
            "..KPPK..",
            ".KPPPPK.",
            "KPPPPPPK"]
    legend = {"K": "ink-warm", "P": "cream-1"}
    if not top:
        rows = rows[::-1]
    img = Img(8, 4)
    img.art(rows, legend)
    return img


def trim_dashes() -> Img:
    """Dotted separator for the receipt: 4x1 tile, 2 px dash, 2 px gap."""
    img = Img(4, 1)
    img.set(0, 0, "ink-warm")
    img.set(1, 0, "ink-warm")
    return img


def tile_marble(size: int = 32, seed: int = 11) -> Img:
    """Seamless cream marble: faint cream-2 veins with sparse cream-3 knots, drawn on a torus so it tiles."""
    rnd = random.Random(seed)
    img = Img(size, size, "cream-1")
    for _ in range(5):
        x, y = rnd.randrange(size), rnd.randrange(size)
        heading = rnd.choice([(1, 0), (1, 1), (0, 1), (1, -1)])
        for step in range(rnd.randint(14, 26)):
            img.set(x % size, y % size, "cream-2")
            if step % 9 == 4:
                img.set((x + 1) % size, y % size, "cream-3")
            if rnd.random() < 0.35:
                heading = rnd.choice([heading, (heading[0], 0), (0, heading[1] or 1), (1, heading[1])])
            x, y = x + heading[0], y + heading[1]
            if rnd.random() < 0.5:
                x += 1
    return img

# ---------------------------------------------------------------- buttons

BTN_W, BTN_H = 32, 24          # body (9-slice source)
BTN_FRAME_W, BTN_FRAME_H = 38, 30  # canvas: 3 px margin for the 2 px focus ring plus its outline; 1 px lift and press travel
BTN_MARGIN = 3

STYLES = {
    # state -> (ring_colour, face, hi, sh, inner_line)
    "primary": {
        "ink": "ink-warm",
        "normal": ("steel-2", "red-3", ["red-2"], "maroon-2"),
        "hover": ("steel-1", "red-3", ["bulb-core", "red-1", "red-2"], "maroon-2"),
        "pressed": ("steel-3", "maroon-2", ["ink-warm"], None),
    },
    "secondary": {
        "ink": "ink-cool",
        "normal": ("steel-2", "steel-2", ["steel-1"], "steel-3"),
        "hover": ("steel-1", "steel-1", ["bulb-core"], "steel-2"),
        "pressed": ("steel-3", "steel-3", ["steel-4"], None),
    },
    "danger": {
        "ink": "ink-warm",
        "normal": ("steel-2", "maroon-2", ["maroon-1"], "ink-warm"),
        "hover": ("steel-1", "maroon-1", ["red-3"], "maroon-2"),
        "pressed": ("steel-3", "ink-warm", ["ink-warm"], None),
    },
}


def button_body(img: Img, ox: int, oy: int, style: str, state: str) -> None:
    spec = STYLES[style]
    ring, face, hi, sh = spec[state]
    ink = spec["ink"]
    x0, y0, x1, y1 = ox, oy, ox + BTN_W - 1, oy + BTN_H - 1

    def rule(layer: int, side: str):
        if layer == 0:
            return "ink-cool"
        if layer == 1:
            return ("steel-1" if side == "tl" else "steel-3") if state != "pressed" else ("steel-3" if side == "tl" else "steel-2")
        if layer in (2, 3):
            return ring
        if layer == 4:
            return ink
        return face
    bevel_box(img, x0, y0, x1, y1, rule)
    # face highlight (top rows), shade (bottom row, right column) and the pressed inner shadow
    fx0, fy0, fx1, fy1 = x0 + 5, y0 + 5, x1 - 5, y1 - 5
    for i, c in enumerate(hi):
        img.hline(fx0, fx1, fy0 + i, c)
    if state == "pressed":
        img.vline(fx0, fy0, fy1, hi[0])
    elif sh:
        img.hline(fx0, fx1, fy1, sh)
    # rivets in the ring corners
    corner_rivets(img, x0, y0, x1, y1, 3, "steel-4" if style != "secondary" or state != "pressed" else "steel-4", "steel-1" if state != "pressed" else "steel-2")


def button_frames(style: str) -> list[Img]:
    """normal, hover, pressed, focused, disabled."""
    frames = []
    for state in ("normal", "hover", "pressed"):
        f = Img(BTN_FRAME_W, BTN_FRAME_H)
        oy = {"normal": BTN_MARGIN, "hover": BTN_MARGIN - 1, "pressed": BTN_MARGIN + 1}[state]
        button_body(f, BTN_MARGIN, oy, style, state)
        frames.append(f)
    focus = Img(BTN_FRAME_W, BTN_FRAME_H)
    bx0, by0, bx1, by1 = BTN_MARGIN, BTN_MARGIN, BTN_MARGIN + BTN_W - 1, BTN_MARGIN + BTN_H - 1
    for grow, col in ((3, "ink-warm"), (2, "gold-2"), (1, "gold-1")):
        x0, y0, x1, y1 = bx0 - grow, by0 - grow, bx1 + grow, by1 + grow
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if min(x - x0, x1 - x, y - y0, y1 - y) == 0:
                    focus.set(x, y, col)
    button_body(focus, BTN_MARGIN, BTN_MARGIN, style, "normal")
    for cx, cy in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        if focus.px[cx, cy][3] == 0:  # the body corner cut would show a hole inside the ring
            focus.set(cx, cy, "gold-1")
    frames.append(focus)
    normal = Img(BTN_FRAME_W, BTN_FRAME_H)
    button_body(normal, BTN_MARGIN, BTN_MARGIN, style, "normal")
    frames.append(desaturate(normal))
    return frames

# ---------------------------------------------------------------- small controls (settings screen)

def toggle_frames() -> list[Img]:
    """off, on: 28x16 switch."""
    out = []
    for on in (False, True):
        img = Img(28, 16)
        bevel_box(img, 0, 0, 27, 15, lambda l, s: "ink-cool" if l == 0 else ("leaf-3" if on and l == 1 else ("steel-4" if l == 1 else ("leaf-2" if on else "steel-3"))))
        if on:
            img.hline(2, 25, 2, "leaf-1")
        else:
            img.hline(2, 25, 2, "steel-2")
        kx = 15 if on else 2
        knob = Img(11, 11)
        disc(knob, 5, 5, 5.2, "ink-warm")
        disc(knob, 5, 5, 4.2, "cream-1")
        for (dx, dy) in ((6, 6), (7, 5), (5, 7), (6, 7), (7, 6), (7, 7)):
            knob.set(dx + 0, dy + 0, "cream-2")
        knob.set(3, 3, "bulb-core")
        img.paste(knob, kx, 2)
        out.append(img)
    return out


def radio_frames() -> list[Img]:
    """off, on: 16x16 radio dot."""
    out = []
    for on in (False, True):
        img = Img(16, 16)
        disc(img, 7.5, 7.5, 6.6, "ink-cool")
        disc(img, 7.5, 7.5, 5.4, "steel-2")
        disc(img, 7.5, 7.5, 4.4, "steel-3")
        if on:
            disc(img, 7.5, 7.5, 4.0, "gold-3")
            disc(img, 7.0, 7.0, 3.0, "gold-2")
            img.set(6, 6, "gold-1")
        out.append(img)
    return out


def slider_track() -> Img:
    """24x8 horizontal 9-slice: 4 px caps, 16 px stretchable middle."""
    img = Img(24, 8)
    bevel_box(img, 0, 0, 23, 7, lambda l, s: "ink-cool" if l == 0 else ("steel-3" if l == 1 else "steel-2"))
    img.hline(2, 21, 2, "steel-1")
    return img


def slider_knob() -> Img:
    """12x12 red knob."""
    img = Img(12, 12)
    disc(img, 5.5, 5.5, 5.8, "ink-warm")
    disc(img, 5.5, 5.5, 4.8, "red-2")
    disc(img, 6.5, 6.5, 3.4, "red-2")
    for (x, y) in ((8, 8), (7, 9), (9, 7), (8, 9), (9, 8), (7, 8), (8, 7)):
        img.set(x, y, "red-3")
    img.rect(3, 3, 4, 4, "red-1")
    img.set(3, 3, "bulb-core")
    return img

# ---------------------------------------------------------------- touch buttons

def _disc_button(size: int, pressed: bool, glyph) -> Img:
    img = Img(size, size)
    r = size / 2
    c = (size - 1) / 2
    oy = 1 if pressed else 0
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c)
            if d > r - 0.2:
                continue
            e = r - d
            t = ((x - c) + (y - c)) / (r * 1.4142)
            if e < 1.2:
                col = "ink-cool"
            elif e < 2.4:
                col = ("steel-1" if t < 0.05 else "steel-3") if not pressed else ("steel-3" if t < 0.05 else "steel-2")
            elif e < 5.4:
                col = "steel-2" if not pressed else "steel-3"
            elif e < 6.4:
                col = "ink-cool"
            else:
                if pressed:
                    col = "steel-3" if t < 0.55 else "steel-4"
                else:
                    col = "steel-1" if t < -0.62 else ("steel-3" if t > 0.52 else "steel-2")
            img.set(x, y, col)
    # four rivets at the diagonals in the outer ring
    k = (r - 3.8) / 1.4142
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        rivet(img, int(round(c + sx * k)), int(round(c + sy * k)), "steel-4", "steel-1" if not pressed else "steel-2")
    glyph(img, oy)
    return img


def _arrow(img: Img, pts: list[tuple[float, float]], ox: float, oy: float) -> None:
    shadow = [(px + 1, py + 1) for px, py in pts]
    poly(img, shadow, "steel-1", ox, oy)  # engraved look: light edge below-right
    poly(img, pts, "ink-warm", ox, oy)


def touch_left(size: int = 56) -> list[Img]:
    def g(img: Img, oy: int) -> None:
        pts = [(0, 11), (13, 0), (13, 7), (26, 7), (26, 15), (13, 15), (13, 22)]
        _arrow(img, pts, (img.w - 26) / 2, (img.h - 22) / 2 + oy)
    return [_disc_button(size, p, g) for p in (False, True)]


def touch_right(size: int = 56) -> list[Img]:
    def g(img: Img, oy: int) -> None:
        pts = [(26, 11), (13, 0), (13, 7), (0, 7), (0, 15), (13, 15), (13, 22)]
        _arrow(img, pts, (img.w - 26) / 2, (img.h - 22) / 2 + oy)
    return [_disc_button(size, p, g) for p in (False, True)]


def touch_jump(size: int = 64) -> list[Img]:
    def g(img: Img, oy: int) -> None:
        pts = [(11, 0), (22, 12), (15, 12), (15, 23), (7, 23), (7, 12), (0, 12)]
        ox, oy2 = (img.w - 22) / 2, (img.h - 30) / 2 + oy - 1
        _arrow(img, pts, ox, oy2)
        poly(img, [(0, 27), (22, 27), (22, 30), (0, 30)], "ink-warm", ox, oy2)  # ground bar: spring off the floor
    return [_disc_button(size, p, g) for p in (False, True)]


def touch_dive(size: int = 56) -> list[Img]:
    def g(img: Img, oy: int) -> None:
        pts = [(11, 24), (22, 12), (15, 12), (15, 3), (7, 3), (7, 12), (0, 12)]
        ox, oy2 = (img.w - 22) / 2, (img.h - 24) / 2 + oy
        _arrow(img, pts, ox, oy2)
        for lx in (1, 20):
            poly(img, [(lx, 0), (lx + 1.5, 0), (lx + 1.5, 6), (lx, 6)], "ink-warm", ox, oy2)
    return [_disc_button(size, p, g) for p in (False, True)]


def touch_pause(size: int = 24) -> list[Img]:
    out = []
    for pressed in (False, True):
        img = Img(size, size)

        def rule(layer: int, side: str, pressed=pressed):
            if layer == 0:
                return "ink-cool"
            if layer == 1:
                return ("steel-1" if side == "tl" else "steel-3") if not pressed else ("steel-3" if side == "tl" else "steel-2")
            return "steel-2" if not pressed else "steel-3"
        bevel_box(img, 0, 0, size - 1, size - 1, rule)
        corner_rivets(img, 0, 0, size - 1, size - 1, 3, "steel-4", "steel-1")
        oy = 1 if pressed else 0
        img.rect(8, 7 + oy, 10, 16 + oy, "ink-cool")
        img.rect(13, 7 + oy, 15, 16 + oy, "ink-cool")
        img.set(8, 7 + oy, "steel-4")
        img.set(13, 7 + oy, "steel-4")
        out.append(img)
    return out

# ---------------------------------------------------------------- cursor

CURSOR_ROWS = {
    "normal": [
        ".....oo.........",
        "....oWWo........",
        "....oWWo........",
        "....oWWo........",
        "....oWWooo......",
        "....oWWoWWooo...",
        ".oo.oWWoWWoWWoo.",
        "oWWooWWWWWWWWWWo",
        "oWWWoWWWWWWWWWWo",
        ".oWWWWWWWWWWWWso",
        "..oWWWWWWWWWWWso",
        "..oWWWWWWWWWWsso",
        "...oWWWWWWWWWso.",
        "...oWWWWWWWWsso.",
        "....oWWWWWWsso..",
        "....ooooooooo...",
    ],
    "pressed": [
        "................",
        "................",
        "................",
        "................",
        ".....ooooooo....",
        "....oWWoWWoWoo..",
        "..oooWWoWWoWWWo.",
        ".oWWoWWWWWWWWWWo",
        ".oWWWWWWWWWWWWWo",
        "..oWWWWWWWWWWWso",
        "..oWWWWWWWWWWWso",
        "..oWWWWWWWWWWsso",
        "...oWWWWWWWWWso.",
        "...oWWWWWWWWsso.",
        "....oWWWWWWsso..",
        "....ooooooooo...",
    ],
}


def cursor_frames() -> list[Img]:
    legend = {"o": "ink-warm", "W": "steel-1", "s": "steel-2"}
    out = []
    for k in ("normal", "pressed"):
        img = Img(16, 16)
        img.art(CURSOR_ROWS[k], legend)
        out.append(img)
    return out


def scale2(img: Img) -> Img:
    out = Img(img.w * 2, img.h * 2)
    for y in range(img.h):
        for x in range(img.w):
            p = img.px[x, y]
            if p[3]:
                out.rect(x * 2, y * 2, x * 2 + 1, y * 2 + 1, p)
    return out
