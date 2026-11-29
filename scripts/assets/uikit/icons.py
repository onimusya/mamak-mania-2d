"""16x16 UI icons (DESIGN section 9.4), drawn from ASCII art and primitives with an automatic 1 px ink outline.
Food and hazard icons come from task 09."""
from __future__ import annotations
import math
from common import Img, add_outline
from widgets import disc, poly

SIZE = 16


def place(art: Img, outline: str = "ink-warm", dx: int = 0, dy: int = 0, diagonal: bool = False) -> Img:
    """Outline `art` and centre it in a 16x16 frame."""
    boxed = add_outline(art, outline, diagonal)
    if boxed.w > SIZE or boxed.h > SIZE:
        raise SystemExit(f"icon art {boxed.w}x{boxed.h} does not fit {SIZE}x{SIZE}")
    out = Img(SIZE, SIZE)
    out.paste(boxed, (SIZE - boxed.w) // 2 + dx, (SIZE - boxed.h) // 2 + dy)
    return out


def from_rows(rows: list[str], legend: dict, **kw) -> Img:
    w = max(len(r) for r in rows)
    art = Img(w, len(rows))
    art.art([r.ljust(w, ".") for r in rows], legend)
    return art


def slash(frame: Img, colour: str = "red-2") -> Img:
    """Diagonal 'off' bar with its own outline, drawn after the icon so it stays on top."""
    for i in range(14):
        x, y = 1 + i, 14 - i
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1)):
            if frame.px[x + dx, y + dy][3] == 0 or True:
                frame.set(x + dx, y + dy, "ink-warm")
    for i in range(14):
        x, y = 1 + i, 14 - i
        frame.set(x, y, colour)
        frame.set(x + 1, y, colour)
    return frame


HEART = [".RRRR.RRRR.",
         "RWLRRRRRRRD",
         "RLRRRRRRRRD",
         "RRRRRRRRRRD",
         ".RRRRRRRRD.",
         "..RRRRRRD..",
         "...RRRRD...",
         "....RRD....",
         ".....D....."]


def heart(full: bool) -> Img:
    if full:
        legend = {"R": "red-2", "W": "bulb-core", "L": "red-1", "D": "red-3"}
    else:
        legend = {"R": "steel-4", "W": "steel-3", "L": "steel-3", "D": "ink-cool"}
    return place(from_rows(HEART, legend), "ink-warm" if full else "ink-cool")


def chef(kind: str) -> Img:
    skin = {"calm": "skin-b", "annoyed": "glow-amber", "furious": "red-1"}[kind]
    shade = {"calm": "skin-b-shade", "annoyed": "wood-1", "furious": "red-2"}[kind]
    rows = ["..HHHHHHH...",
            ".HHhHHHhHH..",
            ".HHHHHHHHH..",
            ".hhhhhhhhh..",
            ".sssssssss..",
            "sssssssssss.",
            "sssssssssss.",
            "sssssssssss.",
            "sMMMMMMMMMs.",
            ".sMMsssMMs..",
            "..ssssssss..",
            "...dddddd..."]
    legend = {"H": "steel-1", "h": "steel-2", "s": skin, "d": shade, "M": "hair-black"}
    art = from_rows([r.ljust(12, ".") for r in rows], legend)
    # eyes and brows by mood (x, y inside the 12x12 art)
    ink = "ink-warm"
    for x in (3, 7):
        art.set(x, 6, ink)
        art.set(x + 1, 6, ink)
    if kind == "calm":
        art.set(3, 5, shade)
        art.set(7, 5, shade)
    elif kind == "annoyed":
        for x, y in ((2, 4), (3, 5), (4, 5)):
            art.set(x, y, ink)
        for x, y in ((9, 4), (8, 5), (7, 5)):
            art.set(x, y, ink)
    else:
        for x, y in ((2, 4), (3, 4), (4, 5), (5, 5)):
            art.set(x, y, ink)
        for x, y in ((9, 4), (8, 4), (7, 5), (6, 5)):
            art.set(x, y, ink)
        art.set(3, 6, "bulb-core")
        art.set(8, 6, "bulb-core")
        art.hline(4, 7, 10, ink)
        art.hline(4, 7, 11, "bulb-core")
    return place(art)


def meter(full: bool) -> Img:
    art = Img(10, 6, "red-2" if full else "steel-4")
    if full:
        art.hline(0, 9, 0, "red-1")
        art.hline(0, 9, 5, "red-3")
    else:
        art.hline(0, 9, 0, "ink-cool")
    return place(art, "ink-warm" if full else "ink-cool")


FLAME = ["......Y.....",
         ".....YY.....",
         ".....YYY..Y.",
         "....YYYY.YY.",
         "...YYOOYYYY.",
         "...YOOOOOYY.",
         "..YYOOOOOOYY",
         "..YOORRRROOY",
         "..YORRRRRROY",
         "..YORRWWRRRY",
         "...YRRWWRRY.",
         "....YRRRRY.."]


def flame() -> Img:
    return place(from_rows(FLAME, {"Y": "spark-1", "O": "spark-2", "R": "sambal-1", "W": "bulb-core"}))


def pause() -> Img:
    art = Img(10, 12)
    art.rect(0, 0, 3, 11, "steel-1")
    art.rect(6, 0, 9, 11, "steel-1")
    art.rect(3, 0, 3, 11, "steel-2")
    art.rect(9, 0, 9, 11, "steel-2")
    return place(art, "ink-cool")


def play() -> Img:
    art = Img(10, 12)
    poly(art, [(0, 0), (10, 6), (0, 12)], "steel-1")
    for y in range(12):
        for x in range(10):
            if art.px[x, y][3] and (x + y) % 11 == 10:
                art.set(x, y, "steel-2")
    return place(art, "ink-cool")


def settings() -> Img:
    art = Img(14, 14)
    c = 6.5
    disc(art, c, c, 4.9, "steel-2")
    for k in range(8):
        a = k * math.pi / 4
        tx, ty = c + 5.6 * math.cos(a), c + 5.6 * math.sin(a)
        disc(art, tx, ty, 1.6, "steel-2")
    disc(art, c, c, 2.0, None)
    for y in range(14):
        for x in range(14):
            if art.px[x, y][3] and ((x - c) + (y - c)) > 4.5:
                art.set(x, y, "steel-3")
            elif art.px[x, y][3] and ((x - c) + (y - c)) < -4.5:
                art.set(x, y, "steel-1")
    return place(art, "ink-cool")


def music(on: bool) -> Img:
    rows = ["...GGGGGGGG.",
            "...GWWWWWWG.",
            "...GG....GG.",
            "...G.....GG.",
            "...G.....G..",
            "...G.....G..",
            ".GGG...GGG..",
            "GGGGG.GGGGG.",
            "GGGGG.GGGGG.",
            ".GGG...GGG.."]
    art = from_rows(rows, {"G": "steel-1", "W": "steel-2"})
    f = place(art, "ink-cool")
    return f if on else slash(f)


def sfx(on: bool) -> Img:
    rows = ["......G.....",
            ".....GG...G.",
            "..GGGGG....G",
            "GGGGGGG.G..G",
            "GGGGGGG.G..G",
            "GGGGGGG.G..G",
            "..GGGGG....G",
            ".....GG...G.",
            "......G....."]
    f = place(from_rows(rows, {"G": "steel-1"}), "ink-cool")
    return f if on else slash(f)


def voice(on: bool) -> Img:
    rows = ["...GGGG...",
            "..GGGGGG..",
            "..GGWGGG..",
            "..GGGGGG..",
            "..GGGGGG..",
            "G.GGGGGG.G",
            "GG......GG",
            ".GGGGGGGG.",
            "....GG....",
            "....GG....",
            "..GGGGGG.."]
    f = place(from_rows(rows, {"G": "steel-1", "W": "steel-2"}), "ink-cool")
    return f if on else slash(f)


def home() -> Img:
    rows = ["......RR......",
            ".....RRRR.....",
            "....RRRRRR....",
            "...RRRRRRRR...",
            "..RRRRRRRRRR..",
            ".RRRRRRRRRRRR.",
            "..cccccccccc..",
            "..ccccKKcccc..",
            "..ccccKKcccc..",
            "..ccccKKcccc.."]
    return place(from_rows(rows, {"R": "red-2", "c": "cream-1", "K": "wood-3"}))


def retry() -> Img:
    art = Img(14, 14)
    c = 6.5
    for y in range(14):
        for x in range(14):
            d = math.hypot(x - c, y - c)
            ang = math.degrees(math.atan2(y - c, x - c)) % 360
            if 4.0 <= d <= 6.4 and not (300 <= ang or ang <= 35):
                art.set(x, y, "steel-1")
    poly(art, [(7.5, 0.5), (13.5, 3.5), (8.0, 7.0)], "steel-1")
    return place(art, "ink-cool")


def trophy() -> Img:
    rows = ["YYYYYYYYYYYY",
            "YZYYYYYYYYyY",
            "Y.YZYYYYYY.Y",
            "Y.YZYYYYYY.Y",
            ".YYZYYYYYYY.",
            "..YYYYYYYyy.",
            "...yYYYYyy..",
            "....yYYyy...",
            ".....yyy....",
            ".....yy.....",
            "...BBBBBB...",
            "..BBBBBBBB.."]
    return place(from_rows(rows, {"Y": "gold-2", "Z": "gold-1", "y": "gold-3", "B": "gold-4"}))


def crown() -> Img:
    rows = ["Y....Y....Y.",
            "YY..YYY..YY.",
            "YYY.YYY.YYY.",
            "YYYYYYYYYYY.",
            "YZYYRYYBYYy.",
            "YYYYYYYYYYy.",
            "yyyyyyyyyyy.",
            "BBBBBBBBBBB."]
    return place(from_rows(rows, {"Y": "gold-2", "Z": "gold-1", "y": "gold-3", "B": "gold-4", "R": "red-2"}))


def lock(open_: bool) -> Img:
    if open_:
        rows = ["....GGGG....",
                "...GG..GG...",
                "........G...",
                "........G...",
                "........G...",
                "..YYYYYYYY..",
                "..YZYYYYYy..",
                "..YYYKKYYy..",
                "..YYYKKYYy..",
                "..YYYYYYYy..",
                "..yyyyyyyy.."]
    else:
        rows = ["....GGGG....",
                "...GG..GG...",
                "...G....G...",
                "...G....G...",
                "..YYYYYYYY..",
                "..YZYYYYYy..",
                "..YYYKKYYy..",
                "..YYYKKYYy..",
                "..YYYYYYYy..",
                "..yyyyyyyy.."]
    return place(from_rows(rows, {"G": "steel-2", "Y": "gold-2", "Z": "gold-1", "y": "gold-3", "K": "ink-warm"}))


def star() -> Img:
    rows = ["......Y......",
            ".....YZY.....",
            ".....YYY.....",
            "YYYYYYYYYYYYY",
            ".YYYYYYYYYYy.",
            "..YYYYYYYYy..",
            "...YYYYYYy...",
            "...YYYYYYy...",
            "..YYYY.yyyy..",
            "..YYy....yyy.",
            ".Yy........y."]
    return place(from_rows(rows, {"Y": "gold-2", "Z": "gold-1", "y": "gold-3"}))


def arrow(direction: str) -> Img:
    base = [(0, 6), (7, 0), (7, 4), (13, 4), (13, 8), (7, 8), (7, 12)]  # points left
    art = Img(14, 13)
    if direction == "left":
        pts = base
    elif direction == "right":
        pts = [(13 - x, y) for x, y in base]
    elif direction == "up":
        pts = [(y, x) for x, y in base]
    else:
        pts = [(y, 13 - x) for x, y in base]
    poly(art, pts, "steel-1")
    for y in range(art.h):
        for x in range(art.w):
            if art.px[x, y][3] and (x + y) % 5 == 4 and False:
                art.set(x, y, "steel-2")
    return place(art, "ink-cool")


def jump() -> Img:
    art = Img(12, 14)
    poly(art, [(6, 0), (12, 6), (8, 6), (8, 11), (4, 11), (4, 6), (0, 6)], "info")
    art.rect(1, 12, 10, 13, "ink-cool")
    return place(art, "ink-cool")


def dive() -> Img:
    art = Img(12, 14)
    poly(art, [(6, 13), (12, 7), (8, 7), (8, 2), (4, 2), (4, 7), (0, 7)], "warn")
    art.vline(0, 0, 4, "steel-2")
    art.vline(11, 0, 4, "steel-2")
    return place(art, "ink-cool")


def close() -> Img:
    art = Img(11, 11)
    for i in range(11):
        for w in (0, 1):
            art.set(min(10, i + w), i, "red-1")
            art.set(max(0, 10 - i - w), i, "red-1")
    return place(art, "ink-warm")


def check() -> Img:
    art = Img(13, 10)
    pts = [(0, 5), (2, 3), (5, 6), (11, 0), (13, 2), (5, 10)]
    poly(art, pts, "good")
    return place(art, "ink-warm")


def page_dot(on: bool) -> Img:
    art = Img(6, 6)
    disc(art, 2.5, 2.5, 2.9, "gold-2" if on else "steel-3")
    art.set(1, 1, "gold-1" if on else "steel-2")
    return place(art, "ink-warm" if on else "ink-cool")


def all_icons() -> dict[str, list[Img]]:
    return {
        "icon_heart": [heart(True), heart(False)],
        "icon_chef": [chef("calm"), chef("annoyed"), chef("furious")],
        "icon_meter": [meter(False), meter(True)],
        "icon_combo_flame": [flame()],
        "icon_pause": [pause()],
        "icon_play": [play()],
        "icon_settings": [settings()],
        "icon_music": [music(True), music(False)],
        "icon_sfx": [sfx(True), sfx(False)],
        "icon_voice": [voice(True), voice(False)],
        "icon_home": [home()],
        "icon_retry": [retry()],
        "icon_trophy": [trophy()],
        "icon_crown": [crown()],
        "icon_lock": [lock(False), lock(True)],
        "icon_star": [star()],
        "icon_arrows": [arrow("left"), arrow("right"), arrow("up"), arrow("down")],
        "icon_jump": [jump()],
        "icon_dive": [dive()],
        "icon_close": [close()],
        "icon_check": [check()],
        "icon_page_dot": [page_dot(False), page_dot(True)],
    }
