#!/usr/bin/env python3
"""Build a contact sheet of all task-20261129-08 character animation sheets.
Shows first frame of each sheet in a grid with labels.
Usage: python scripts/assets/task08_contact_sheet.py --out progress/evidence/task-20261129-08/contact-sheet.webp
"""
from __future__ import annotations
import argparse
from pathlib import Path
import json
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "assets" / "sprites" / "characters"
BG = (20, 26, 51)

# Display groups for the contact sheet
GROUPS = [
    ("Abang Teh", ["ateh_idle_pull","ateh_throw","ateh_cheer"]),
    ("Oyen",      ["oyen_run","oyen_grab","oyen_carry_run","oyen_sit"]),
    ("Customer A",["custa_watch","custa_cheer","custa_duck","custa_groan"]),
    ("Customer B",["custb_watch","custb_cheer","custb_duck","custb_groan"]),
    ("Customer C",["custc_watch","custc_cheer","custc_duck","custc_groan"]),
    ("Customer D",["custd_watch","custd_cheer","custd_duck","custd_groan"]),
    ("Abang Burger",["burger_idle_flip","burger_windup","burger_throw","burger_rush","burger_pant"]),
    ("Crowd",     ["crowd_bob"]),
]

SCALE = 4   # display scale for sprites (nearest-neighbour)
CELL_W = 80  # max cell width at SCALE * max-frame-width
CELL_H = 100
LABEL_H = 14
GAP = 6
COLS = 8
LABEL_COL_H = 20


def get_first_frame(name: str, scale: int) -> Image.Image | None:
    png = SPRITES / f"{name}.png"
    jpath = SPRITES / f"{name}.json"
    if not png.exists():
        return None
    meta = json.loads(jpath.read_text(encoding="utf-8")) if jpath.exists() else {}
    fw = meta.get("frameWidth", 48)
    fh = meta.get("frameHeight", 64)
    img = Image.open(png).convert("RGBA").crop((0, 0, fw, fh))
    # Replace magenta/transparent bg with dark bg
    bg = Image.new("RGBA", img.size, (*BG, 255))
    bg.paste(img, (0, 0), img)
    nw, nh = fw * scale, fh * scale
    return bg.convert("RGB").resize((nw, nh), Image.NEAREST)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT/"progress/evidence/task-20261129-08/contact-sheet.webp")
    a = ap.parse_args(argv)

    all_items = []  # (group_name, sheet_name, img)
    for group_name, sheets in GROUPS:
        for s in sheets:
            img = get_first_frame(s, SCALE)
            all_items.append((group_name, s, img))

    # Lay out in a grid
    n = len(all_items)
    cols = COLS
    rows = (n + cols - 1) // cols
    cell_w = CELL_W + GAP
    cell_h = CELL_H + LABEL_H + GAP
    w = cols * cell_w + GAP
    h = rows * cell_h + GAP + LABEL_COL_H
    sheet = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(sheet)

    for idx, (group, name, img) in enumerate(all_items):
        col = idx % cols
        row = idx // cols
        x = GAP + col * cell_w
        y = GAP + LABEL_COL_H + row * cell_h
        # Draw background cell
        d.rectangle([x, y, x + CELL_W + GAP//2, y + CELL_H + LABEL_H], fill=(30, 36, 65))
        if img is not None:
            iw, ih = img.size
            px = x + (CELL_W - iw) // 2
            py = y + (CELL_H - ih) // 2
            sheet.paste(img, (px, py))
        # Label
        label = name.replace("_", " ")
        d.text((x + 2, y + CELL_H + 1), label, fill=(180, 180, 220))

    # Group header
    d.text((GAP, GAP + 2), "Task-20261129-08: Supporting cast sprites (first frames)", fill=(220, 220, 255))

    a.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out, quality=90)
    print(f"Saved {a.out} ({w}x{h}, {len(all_items)} sheets)")
    return 0


if __name__ == "__main__":
    import sys; sys.exit(main())
