"""Build the Phaser bitmap fonts (BMFont XML + PNG) from the two OFL pixel fonts in assets/fonts/source.

Usage: python scripts/assets/fonts/make_bitmap_fonts.py [--out assets/fonts/bitmap]

Display font: Jersey 10 (OFL). Body font: Tiny5 (OFL). Nominal sizes 8, 12, 16 and 24 logical px.
A pixel font is only crisp when one font pixel lands on a whole number of screen pixels, so each nominal
size is rendered at the pixel size (ppem) that stays crisp; the table below records the choice and the
measured cap height. Glyphs are white on transparent with binary alpha so Phaser can tint them.
Digits are made fixed width (DESIGN section 9.3: score digits use fixed-width figures).
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "assets" / "fonts" / "source"

FONTS = {
    "jersey10": {
        "role": "display",
        "face": "Jersey 10",
        "file": SRC / "jersey10" / "Jersey10-Regular.ttf",
        "licence": "assets/fonts/source/jersey10/OFL.txt",
        "source_url": "https://github.com/google/fonts/tree/main/ofl/jersey10 (upstream https://github.com/scfried/soft-type-jersey)",
        "copyright": "Copyright 2023 The Soft Type Project Authors",
        # nominal size -> ppem. Jersey 10 is drawn on a 75/1400 em grid (18.667 px per em for 1:1 pixels). At 14 each font pixel\n        # is 0.75 px and still renders clean; 9 to 13 break the C and the thin strokes, so 14 is the smallest display size.
        "ppem": {8: 14, 12: 1400 / 75, 16: 28, 24: 2800 / 75},
    },
    "tiny5": {
        "role": "body",
        "face": "Tiny5",
        "file": SRC / "tiny5" / "Tiny5-Variable.ttf",
        "licence": "assets/fonts/source/tiny5/OFL.txt",
        "source_url": "https://github.com/google/fonts/tree/main/ofl/tiny5 (upstream https://github.com/Gissio/font_tiny5)",
        "copyright": "Copyright 2022-2024 The Tiny5 Project Authors",
        # Tiny5 is drawn on an 8 px em: 8, 16 and 24 are exact multiples; 10 to 13 and 20 render with holes, 14 is clean.
        "ppem": {8: 8, 12: 14, 16: 16, 24: 24},
    },
}
EXTRA_CHARS = "\u00d7\u00b7\u2022\u2013\u2026\u2019"
CHARSET = [chr(c) for c in range(32, 127)] + list(EXTRA_CHARS)


def build(font_id: str, nominal: int, ppem: float, out: Path) -> dict:
    spec = FONTS[font_id]
    font = ImageFont.truetype(str(spec["file"]), ppem)
    from fontTools.ttLib import TTFont  # only for the cmap
    cmap = TTFont(str(spec["file"])).getBestCmap()
    chars = [c for c in CHARSET if ord(c) in cmap]
    asc, desc = font.getmetrics()
    line_height = asc + desc
    glyphs = {}
    for ch in chars:
        advance = int(round(font.getlength(ch)))
        if ch == " ":
            glyphs[ch] = (None, 0, 0, advance)
            continue
        box = font.getbbox(ch, anchor="ls")  # relative to baseline origin
        x0, y0, x1, y1 = (int(math.floor(box[0])), int(math.floor(box[1])), int(math.ceil(box[2])), int(math.ceil(box[3])))
        w, h = max(1, x1 - x0), max(1, y1 - y0)
        img = Image.new("L", (w + 2, h + 2), 0)
        d = ImageDraw.Draw(img)
        d.fontmode = "1"
        d.text((-x0 + 1, -y0 + 1), ch, font=font, fill=255, anchor="ls")
        img = img.point(lambda v: 255 if v >= 128 else 0)
        bb = img.getbbox()
        if bb is None:
            glyphs[ch] = (None, 0, 0, advance)
            continue
        crop = img.crop(bb)
        xoff = x0 - 1 + bb[0]
        yoff = asc + (y0 - 1 + bb[1])
        glyphs[ch] = (crop, xoff, yoff, advance)
    # Fixed-width digits: widest digit advance, glyphs centred in that cell.
    digit_adv = max(glyphs[c][3] for c in "0123456789")
    for c in "0123456789":
        crop, xoff, yoff, adv = glyphs[c]
        shift = (digit_adv - adv) // 2
        glyphs[c] = (crop, xoff + shift, yoff, digit_adv)
    # Shelf-pack with 1 px padding into a power-of-two-wide atlas.
    atlas_w = 128 if nominal <= 12 else 256
    placed = {}
    x = y = row_h = 1
    for ch, (crop, xoff, yoff, adv) in glyphs.items():
        if crop is None:
            continue
        w, h = crop.size
        if x + w + 1 > atlas_w:
            x, y, row_h = 1, y + row_h + 1, 0
        placed[ch] = (x, y)
        x += w + 1
        row_h = max(row_h, h)
    atlas_h = 1
    while atlas_h < y + row_h + 1:
        atlas_h *= 2
    atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    for ch, (px, py) in placed.items():
        crop = glyphs[ch][0]
        mask = crop.point(lambda v: 255 if v else 0)
        atlas.paste(Image.new("RGBA", crop.size, (255, 255, 255, 255)), (px, py), mask)
    name = f"{font_id}-{nominal}"
    png = out / f"{name}.png"
    atlas.save(png, optimize=True)
    lines = ['<?xml version="1.0"?>', "<font>",
             f'  <info face="{spec["face"]}" size="{nominal}" bold="0" italic="0" charset="" unicode="1" stretchH="100" smooth="0" aa="0" padding="0,0,0,0" spacing="1,1" outline="0"/>',
             f'  <common lineHeight="{line_height}" base="{asc}" scaleW="{atlas_w}" scaleH="{atlas_h}" pages="1" packed="0"/>',
             "  <pages>", f'    <page id="0" file="{name}.png"/>', "  </pages>", f'  <chars count="{len(glyphs)}">']
    for ch, (crop, xoff, yoff, adv) in glyphs.items():
        if crop is None:
            lines.append(f'    <char id="{ord(ch)}" x="0" y="0" width="0" height="0" xoffset="0" yoffset="0" xadvance="{adv}" page="0" chnl="15"/>')
        else:
            px, py = placed[ch]
            lines.append(f'    <char id="{ord(ch)}" x="{px}" y="{py}" width="{crop.width}" height="{crop.height}" xoffset="{xoff}" yoffset="{yoff}" xadvance="{adv}" page="0" chnl="15"/>')
    lines += ["  </chars>", "</font>", ""]
    (out / f"{name}.xml").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    cap = glyphs["H"][0].height
    return {"id": name, "nominalSize": nominal, "ppem": round(ppem, 3), "lineHeight": line_height, "base": asc,
            "capHeight": cap, "digitAdvance": digit_adv, "glyphs": len(glyphs), "atlas": [atlas_w, atlas_h],
            "png": f"bitmap/{name}.png", "xml": f"bitmap/{name}.xml"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "assets" / "fonts" / "bitmap"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"format": "BMFont XML (Phaser: this.load.bitmapFont(key, png, xml)); white glyphs, binary alpha, tint at runtime",
                "fonts": {}}
    for font_id, spec in FONTS.items():
        sizes = {}
        for nominal, ppem in spec["ppem"].items():
            sizes[str(nominal)] = build(font_id, nominal, ppem, out)
        manifest["fonts"][font_id] = {"role": spec["role"], "face": spec["face"], "licence": "SIL OFL 1.1",
                                      "licenceFile": spec["licence"], "copyright": spec["copyright"],
                                      "source": spec["source_url"], "sizes": sizes}
    (out.parent / "fonts.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    for fid, f in manifest["fonts"].items():
        for n, s in f["sizes"].items():
            print(f"{s['id']:<12} ppem {s['ppem']:<7} lineHeight {s['lineHeight']:<3} cap {s['capHeight']:<3} atlas {s['atlas']} glyphs {s['glyphs']}")


if __name__ == "__main__":
    main()
