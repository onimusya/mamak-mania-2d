"""Render the UI kit sheet (every panel, button state, control, icon, callout, logo, cursor, touch button and both fonts at
all sizes) from the real files in assets/ui and assets/fonts/bitmap, and measure text contrast on every panel.

Usage: python scripts/assets/uikit/kit_sheet.py [--out-dir progress/evidence/task-20261129-11]
Writes ui-kit-sheet.png (2x nearest-neighbour), ui-kit-sheet@1x.png, contrast.json and contrast.md.
"""
from __future__ import annotations
import argparse
import json
from collections import Counter
from pathlib import Path
from PIL import Image
from common import Img, REPO, C, rgb
from bmfont import BitmapFont
from contrast import ratio

UI = REPO / "assets" / "ui"
W_SHEET = 720
FONTS = {}
RECORDS: list[dict] = []


def font(fid: str, size: int) -> BitmapFont:
    key = f"{fid}-{size}"
    if key not in FONTS:
        FONTS[key] = BitmapFont.load(key)
    return FONTS[key]


def load(name: str) -> tuple[Image.Image, dict]:
    return Image.open(UI / f"{name}.png").convert("RGBA"), json.loads((UI / f"{name}.json").read_text(encoding="utf-8"))


def frame_of(img: Image.Image, meta: dict, i: int) -> Image.Image:
    fw, fh = meta["frameWidth"], meta["frameHeight"]
    return img.crop((i * fw, 0, (i + 1) * fw, fh))


def blit(dst: Img, src: Image.Image, x: int, y: int) -> None:
    px = src.load()
    for yy in range(src.height):
        for xx in range(src.width):
            p = px[xx, yy]
            if p[3]:
                dst.set(x + xx, y + yy, p)


def nine(dst: Img, frame: Image.Image, sl: tuple[int, int, int, int], x: int, y: int, w: int, h: int) -> None:
    """Phaser-style 9-slice: corners fixed, edges and middle stretched with nearest-neighbour."""
    l, r, t, b = sl
    fw, fh = frame.size
    xs_src = [0, l, fw - r, fw]
    ys_src = [0, t, fh - b, fh]
    xs_dst = [0, l, w - r, w]
    ys_dst = [0, t, h - b, h]
    sp = frame.load()
    for j in range(3):
        for i in range(3):
            sw, sh = xs_src[i + 1] - xs_src[i], ys_src[j + 1] - ys_src[j]
            dw, dh = xs_dst[i + 1] - xs_dst[i], ys_dst[j + 1] - ys_dst[j]
            if sw <= 0 or sh <= 0 or dw <= 0 or dh <= 0:
                continue
            for yy in range(dh):
                for xx in range(dw):
                    p = sp[xs_src[i] + xx * sw // dw, ys_src[j] + yy * sh // dh]
                    if p[3]:
                        dst.set(x + xs_dst[i] + xx, y + ys_dst[j] + yy, p)


def mode_colour(img: Img, box: tuple[int, int, int, int]) -> tuple[int, int, int]:
    x0, y0, x1, y1 = box
    c = Counter()
    for y in range(max(0, y0), min(img.h, y1)):
        for x in range(max(0, x0), min(img.w, x1)):
            p = img.px[x, y]
            if p[3]:
                c[p[:3]] += 1
    return c.most_common(1)[0][0]


def text(img: Img, ctx: str, fid: str, size: int, s: str, x: int, y: int, colour: str, shadow=None, centre: bool = False,
         exempt: bool = False, cy: int | None = None) -> None:
    """Draw text (top-left or centred at x), recording its contrast against the pixels under it."""
    f = font(fid, size)
    w = f.width(s)
    if centre:
        x = x - w // 2
    if cy is not None:  # centre the capital letters vertically on cy
        h = f.chars[ord("H")]
        y = cy - (h["yoffset"] + h["height"] // 2)
    h = f.chars[ord("H")]
    box = (x, y + h["yoffset"], x + w, y + h["yoffset"] + h["height"])
    bg = mode_colour(img, box)
    f.draw(img, s, x, y, colour, shadow=shadow)
    RECORDS.append({"context": ctx, "font": fid, "size": size, "text": s, "textColour": colour, "textRgb": list(rgb(colour)),
                    "backgroundRgb": list(bg), "ratio": round(ratio(rgb(colour), bg), 2), "exempt": exempt})


def label(img: Img, s: str, x: int, y: int) -> None:
    text(img, "sheet background (night-2)", "tiny5", 8, s, x, y, "steel-1")


def draw_panels(img: Img, y: int) -> int:
    label(img, "PANELS: 9-slice 20x20, 6 px corners (songket, steel, steel dark, marble, receipt)", 8, y)
    y += 14
    specs = [("ui_panel_songket", "songket"), ("ui_panel_steel", "steel"), ("ui_panel_steel_dark", "steel dark"), ("ui_panel_marble", "marble")]
    x = 8
    pw, ph = 132, 100
    for name, tag in specs:
        pimg, meta = load(name)
        nine(img, pimg, (6, 6, 6, 6), x, y, pw, ph)
        face = meta["face"]
        cols = meta["textColours"]
        if name == "ui_panel_songket":
            trim, _ = load("ui_trim_songket")
            for tx in range(6, pw - 6, 8):
                blit(img, trim.crop((0, 0, min(8, pw - 6 - tx), 5)), x + tx, y + 6)
            flip = trim.transpose(Image.FLIP_TOP_BOTTOM)
            for tx in range(6, pw - 6, 8):
                blit(img, flip.crop((0, 0, min(8, pw - 6 - tx), 5)), x + tx, y + ph - 11)
        if name == "ui_panel_marble":
            tile, _ = load("ui_tile_marble")
            for yy in range(6, ph - 6):
                for xx in range(6, pw - 6):
                    p = tile.getpixel((xx % 32, yy % 32))
                    img.set(x + xx, y + yy, p)
        head = {"ui_panel_songket": "gold-2", "ui_panel_steel_dark": "gold-1"}.get(name, cols[0])
        body = cols[0] if name != "ui_panel_songket" else "gold-1"
        text(img, f"panel {tag} ({face})", "jersey10", 16, "SETTINGS", x + 12, y + 16, head, shadow="ink-warm" if name in ("ui_panel_songket", "ui_panel_steel_dark") else None)
        text(img, f"panel {tag} ({face})", "jersey10", 24, "001250", x + 12, y + 32, body, shadow="ink-warm" if name in ("ui_panel_songket", "ui_panel_steel_dark") else None)
        text(img, f"panel {tag} ({face})", "tiny5", 12, "Roti Canai x12", x + 12, y + 66, body)
        text(img, f"panel {tag} ({face})", "tiny5", 8, "BEST 004800  LV 6", x + 12, y + 83, body)
        x += pw + 8
    # receipt: body with teeth and dashed separators
    rimg, meta = load("ui_panel_receipt")
    top, _ = load("ui_trim_receipt_top")
    bottom, _ = load("ui_trim_receipt_bottom")
    dash, _ = load("ui_trim_dashes")
    rx, ry, rw, rh = x, y + 3, 120, ph - 6
    nine(img, rimg, (6, 6, 6, 6), rx, ry, rw, rh)
    for tx in range(0, rw, 8):
        blit(img, top.crop((0, 0, min(8, rw - tx), 4)), rx + tx, ry - 3)
        blit(img, bottom.crop((0, 0, min(8, rw - tx), 4)), rx + tx, ry + rh - 1)
    ctx = "panel receipt (cream-1)"
    text(img, ctx, "tiny5", 8, "RESTORAN MAMAK 24 JAM", rx + 8, ry + 8, "text-dark")
    text(img, ctx, "jersey10", 12, "RESIT", rx + 8, ry + 17, "text-dark")
    for dx in range(0, rw - 16, 4):
        blit(img, dash, rx + 8 + dx, ry + 40)
    text(img, ctx, "tiny5", 8, "ROTI CANAI      X12", rx + 8, ry + 45, "text-dark")
    for dx in range(0, rw - 16, 4):
        blit(img, dash, rx + 8 + dx, ry + 58)
    text(img, ctx, "jersey10", 8, "JUMLAH", rx + 8, ry + 66, "text-dark")
    text(img, ctx, "jersey10", 12, "004800", rx + 56, ry + 62, "text-dark")
    return y + ph + 14


def draw_buttons(img: Img, y: int) -> int:
    label(img, "BUTTONS: normal, hover, pressed, focused, disabled (9-slice, body 32x24 inside a 38x30 frame)", 8, y)
    y += 14
    for style, colour, name in (("primary", "gold-1", "PLAY"), ("secondary", "text-dark", "SETTINGS"), ("danger", "gold-1", "RESET DATA")):
        simg, meta = load(f"ui_button_{style}")
        n = meta["nineSlice"]["left"]
        x = 6
        for i, state in enumerate(meta["states"]):
            fr = frame_of(simg, meta, i)
            bw = 100
            nine(img, fr, (n, n, n, n), x, y, bw + 6, 24 + 6)
            m = meta["body"]["x"]
            oy = {"hover": -1, "pressed": 1}.get(state, 0)
            c = colour
            if state == "disabled":
                c = "steel-2" if style != "secondary" else "steel-4"
            text(img, f"button {style} {state}", "jersey10", 12, name, x + m + bw // 2, 0, c, shadow=None, centre=True,
                 exempt=(state == "disabled"), cy=y + m + 12 + oy)
            x += bw + 12
        y += 38
    return y + 4


def draw_controls(img: Img, y: int) -> int:
    label(img, "CONTROLS: toggle off/on, radio off/on, slider track + knob (settings screen)", 8, y)
    y += 14
    pimg, _ = load("ui_panel_marble")
    nine(img, pimg, (6, 6, 6, 6), 8, y, 420, 72)
    tile, _ = load("ui_tile_marble")
    for yy in range(6, 66):
        for xx in range(6, 414):
            img.set(8 + xx, y + yy, tile.getpixel((xx % 32, yy % 32)))
    ctx = "marble panel (cream-1)"
    text(img, ctx, "jersey10", 12, "MUSIC", 24, 0, "text-dark", cy=y + 17)
    tr, _ = load("ui_slider_track")
    nine(img, tr, (4, 4, 0, 0), 96, y + 13, 150, 8)
    kn, _ = load("ui_slider_knob")
    blit(img, kn, 96 + 90, y + 11)
    text(img, ctx, "tiny5", 12, "70%", 256, 0, "text-dark", cy=y + 17)
    text(img, ctx, "jersey10", 12, "SCREEN SHAKE", 24, 0, "text-dark", cy=y + 37)
    tg, tm = load("ui_toggle")
    blit(img, frame_of(tg, tm, 1), 150, y + 29)
    blit(img, frame_of(tg, tm, 0), 190, y + 29)
    text(img, ctx, "jersey10", 12, "BUTTON SIZE", 24, 0, "text-dark", cy=y + 57)
    rd, rm = load("ui_radio")
    blit(img, frame_of(rd, rm, 1), 150, y + 49)
    text(img, ctx, "tiny5", 12, "NORMAL", 170, 0, "text-dark", cy=y + 57)
    blit(img, frame_of(rd, rm, 0), 240, y + 49)
    text(img, ctx, "tiny5", 12, "LARGE", 260, 0, "text-dark", cy=y + 57)
    # page dots and touch pause beside it
    pd, pm = load("icon_page_dot")
    blit(img, frame_of(pd, pm, 1), 330, y + 20)
    blit(img, frame_of(pd, pm, 0), 350, y + 20)
    return y + 72 + 12


def draw_icons(img: Img, y: int) -> int:
    label(img, "ICONS 16x16 (every frame; on steel and on night): heart, chef, meter, flame, pause, play, settings, music, sfx, voice, home, retry, trophy, crown, lock, star, arrows, jump, dive, close, check, dots", 8, y)
    y += 14
    names = sorted(p.stem for p in UI.glob("icon_*.png"))
    frames = []
    for n in names:
        im, meta = load(n)
        for i in range(meta["frames"]):
            frames.append(frame_of(im, meta, i))
    per_row = (W_SHEET - 16) // 20
    rows = (len(frames) + per_row - 1) // per_row
    for bgcol, off in (("steel-2", 0), ("night-3", 1)):
        top = y + off * (rows * 20 + 4)
        img.rect(8, top, W_SHEET - 8, top + rows * 20 + 1, bgcol)
        for i, fr in enumerate(frames):
            blit(img, fr, 12 + (i % per_row) * 20, top + 2 + (i // per_row) * 20)
    return y + 2 * (rows * 20 + 4) + 8


def draw_touch(img: Img, y: int) -> int:
    label(img, "TOUCH BUTTONS (normal / pressed): left, right, jump 64, dive, pause 24; cursor 16 + 2x", 8, y)
    y += 14
    x = 8
    for name in ("ui_touch_left", "ui_touch_right", "ui_touch_jump", "ui_touch_dive", "ui_touch_pause"):
        im, meta = load(name)
        for i in range(2):
            fr = frame_of(im, meta, i)
            blit(img, fr, x, y + (64 - fr.height) // 2)
            x += fr.width + 6
        x += 10
    y += 70
    cur, cm = load("ui_cursor_hand")
    cur2, cm2 = load("ui_cursor_hand_2x")
    x = 8
    for i in range(2):
        blit(img, frame_of(cur, cm, i), x, y)
        blit(img, frame_of(cur2, cm2, i), x + 20, y)
        x += 64
    return y + 36


def draw_callouts(img: Img, y: int) -> int:
    label(img, "CALLOUTS (display font, 2 px outline, one scheme per word)", 8, y)
    y += 14
    x, row_h = 8, 0
    for p in sorted(UI.glob("ui_callout_*.png")):
        im, meta = load(p.stem)
        if x + im.width > W_SHEET - 8:
            x, y = 8, y + row_h + 4
            row_h = 0
        blit(img, im, x, y)
        x += im.width + 8
        row_h = max(row_h, im.height)
    return y + row_h + 10


def draw_logos(img: Img, y: int) -> int:
    label(img, "LOGOS: large 320x120, small 120x40, wordmark 160x24", 8, y)
    y += 14
    x = 8
    for n in ("logo_large", "logo_small", "logo_wordmark"):
        im, meta = load(n)
        blit(img, im, x, y)
        x += im.width + 12
    return y + 124


def draw_fonts(img: Img, y: int) -> int:
    label(img, "FONTS: Jersey 10 (display) and Tiny5 (body) at 8, 12, 16, 24 px, on night and on cream", 8, y)
    y += 14
    sample = "MANTAP! Roti Canai RM1.50 001250"
    for bgcol, fg, ctx in (("night-1", "text-light", "night-1"), ("cream-1", "text-dark", "cream-1")):
        height = 0
        for fid in ("jersey10", "tiny5"):
            for size in (8, 12, 16, 24):
                height += font(fid, size).line_height + 3
        img.rect(8, y, W_SHEET - 8, y + height + 8, bgcol)
        yy = y + 4
        for fid in ("jersey10", "tiny5"):
            for size in (8, 12, 16, 24):
                f = font(fid, size)
                text(img, f"font sample on {ctx}", fid, size, f"{size} {sample}", 14, yy, fg)
                yy += f.line_height + 3
        y += height + 12
    return y


def build(out_dir: Path) -> None:
    img = Img(W_SHEET, 1600, "night-2")
    y = 8
    for step in (draw_panels, draw_buttons, draw_controls, draw_icons, draw_touch, draw_callouts, draw_logos, draw_fonts):
        y = step(img, y)
    sheet = img.im.crop((0, 0, W_SHEET, y + 4))
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet.save(out_dir / "ui-kit-sheet@1x.png", optimize=True)
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(out_dir / "ui-kit-sheet.png", optimize=True)
    (out_dir / "contrast.json").write_text(json.dumps({"requirement": "text vs panel at least 4.5:1 (DESIGN section 14)", "records": RECORDS}, indent=2) + "\n", encoding="utf-8", newline="\n")
    rows = ["| Context | Font and size | Text | Text colour | Background | Ratio | Result |", "|---|---|---|---|---|---|---|"]
    fails = 0
    for r in RECORDS:
        ok = r["ratio"] >= 4.5
        if not ok and not r["exempt"] and not r["context"].startswith("sheet background"):
            fails += 1
        res = "pass" if ok else ("exempt (disabled)" if r["exempt"] else ("n/a (sheet label)" if r["context"].startswith("sheet background") else "FAIL"))
        rows.append(f"| {r['context']} | {r['font']} {r['size']} | {r['text']} | {r['textColour']} `{'#%02X%02X%02X' % tuple(r['textRgb'])}` | `{'#%02X%02X%02X' % tuple(r['backgroundRgb'])}` | {r['ratio']}:1 | {res} |")
    (out_dir / "contrast.md").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"sheet {sheet.width}x{sheet.height}; {len(RECORDS)} text samples; {fails} contrast failures")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO / "progress" / "evidence" / "task-20261129-11")
    build(ap.parse_args().out_dir)
