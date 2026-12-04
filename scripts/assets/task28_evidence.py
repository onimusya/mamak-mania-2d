#!/usr/bin/env python3
"""Create evidence contact sheet for task-20261129-28.

Outputs:
  progress/evidence/task-20261129-28/before-after.png  - reference vs plate grid
  progress/evidence/task-20261129-28/zones-overlay.png - plates with zone boxes overlaid
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO    = Path(__file__).resolve().parents[2]
PLATES  = REPO / "assets" / "backgrounds" / "plates"
REF     = REPO / "assets" / "reference"
EVID    = REPO / "progress" / "evidence" / "task-20261129-28"

EVID.mkdir(parents=True, exist_ok=True)

SCREENS = [
    ("R01", "desktop"), ("R01", "phone"),
    ("R02", "desktop"), ("R02", "phone"),
    ("R03", "desktop"), ("R03", "phone"),
    ("R04", "desktop"), ("R04", "phone"),
    ("R04b","desktop"), ("R04b","phone"),
    ("R09", "desktop"), ("R09", "phone"),
    ("R10", "desktop"), ("R10", "phone"),
    ("R11", "desktop"), ("R11", "phone"),
    ("R12", "desktop"), ("R12", "phone"),
    ("R13", "portrait"),
]

REF_NAMES = {
    "R01": {"desktop": "R01-preloader.desktop.png",    "phone": "R01-preloader.phone.png"},
    "R02": {"desktop": "R02-title.desktop.png",          "phone": "R02-title.phone.png"},
    "R03": {"desktop": "R03-mode-select.desktop.png",    "phone": "R03-mode-select.phone.png"},
    "R04": {"desktop": "R04-how-to-play.desktop.png",    "phone": "R04-how-to-play.phone.png"},
    "R04b":{"desktop": "R04b-how-to-play-p2.desktop.png","phone": "R04b-how-to-play-p2.phone.png"},
    "R09": {"desktop": "R09-pause.desktop.png",           "phone": "R09-pause.phone.png"},
    "R10": {"desktop": "R10-results.desktop.png",         "phone": "R10-results.phone.png"},
    "R11": {"desktop": "R11-high-scores.desktop.png",     "phone": "R11-high-scores.phone.png"},
    "R12": {"desktop": "R12-settings.desktop.png",        "phone": "R12-settings.phone.png"},
    "R13": {"portrait":"R13-rotate-prompt.portrait.png"},
}

THUMB_W = 320
LABEL_H = 20
BORDER  = 2
PAD     = 4


def thumb(img: Image.Image, w: int) -> Image.Image:
    h = max(1, int(img.height * w / img.width))
    return img.resize((w, h), Image.Resampling.NEAREST)


def make_before_after() -> None:
    rows = []
    for screen_id, size_name in SCREENS:
        ref_name = REF_NAMES.get(screen_id, {}).get(size_name)
        if not ref_name:
            continue
        ref_path   = REF    / ref_name
        plate_path = PLATES / f"plate_{screen_id}.{size_name}.png"
        if not ref_path.exists() or not plate_path.exists():
            continue
        ref_img   = Image.open(ref_path).convert("RGB")
        plate_img = Image.open(plate_path).convert("RGB")
        rows.append((screen_id, size_name, ref_img, plate_img))

    if not rows:
        print("No before/after pairs found")
        return

    tw = THUMB_W
    n  = len(rows)
    total_h = 0
    for _, _, ref, plate in rows:
        h = max(1, int(ref.height * tw / ref.width))
        total_h += LABEL_H + h + BORDER * 2 + PAD

    sheet_w = tw * 2 + BORDER * 2 + PAD
    sheet = Image.new("RGB", (sheet_w, total_h + PAD), (40, 40, 40))
    draw  = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 12)
    except Exception:
        font = ImageFont.load_default()

    y = PAD
    for screen_id, size_name, ref_img, plate_img in rows:
        h = max(1, int(ref_img.height * tw / ref_img.width))
        label = f"{screen_id} {size_name}  |  reference -> plate"
        draw.text((PAD, y), label, fill=(220, 220, 220), font=font)
        y += LABEL_H

        t_ref   = thumb(ref_img, tw)
        t_plate = thumb(plate_img, tw)
        # Pad to same height
        max_h = max(t_ref.height, t_plate.height)
        for t, x0 in [(t_ref, PAD), (t_plate, PAD + tw + BORDER)]:
            padded = Image.new("RGB", (tw, max_h), (60, 60, 60))
            padded.paste(t, (0, 0))
            sheet.paste(padded, (x0, y))

        y += max_h + BORDER + PAD

    out = EVID / "before-after.png"
    sheet.save(out, optimize=True)
    print(f"Saved: {out} ({out.stat().st_size:,} bytes, {sheet.width}x{sheet.height})")


def make_zones_overlay() -> None:
    rows = []
    for screen_id, size_name in SCREENS:
        plate_path = PLATES / f"plate_{screen_id}.{size_name}.png"
        zones_path = PLATES / f"plate_{screen_id}.{size_name}.zones.json"
        if not plate_path.exists() or not zones_path.exists():
            continue
        plate_img = Image.open(plate_path).convert("RGB")
        zones     = json.loads(zones_path.read_text(encoding="utf-8"))["zones"]
        rows.append((screen_id, size_name, plate_img, zones))

    if not rows:
        print("No zone overlays found")
        return

    tw = THUMB_W * 2  # wider for readability
    total_h = sum(LABEL_H + max(1, int(r[2].height * tw / r[2].width)) + PAD for r in rows)
    sheet = Image.new("RGB", (tw + PAD * 2, total_h + PAD), (40, 40, 40))
    draw  = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 11)
    except Exception:
        font = ImageFont.load_default()

    ZONE_COLOURS = {
        "button": (255, 100, 100),
        "label":  (100, 200, 100),
        "number": (255, 220, 80),
        "panel":  (100, 180, 255),
        "logo":   (200, 100, 255),
        "icon-slot": (255, 160, 0),
    }

    y = PAD
    for screen_id, size_name, plate_img, zones in rows:
        h = max(1, int(plate_img.height * tw / plate_img.width))
        scaled = thumb(plate_img, tw).copy().convert("RGB")
        sdraw  = ImageDraw.Draw(scaled)
        sx = tw / plate_img.width
        sy = h  / plate_img.height
        for z in zones:
            x0 = int(z["x"] * sx)
            y0 = int(z["y"] * sy)
            x1 = int((z["x"] + z["w"]) * sx)
            y1 = int((z["y"] + z["h"]) * sy)
            col = ZONE_COLOURS.get(z["kind"], (200, 200, 200))
            sdraw.rectangle([x0, y0, x1, y1], outline=col, width=1)
            if x1 - x0 > 20:
                sdraw.text((x0 + 2, y0 + 1), z["id"][:12], fill=col, font=font)

        draw.text((PAD, y), f"{screen_id} {size_name} zones ({len(zones)})", fill=(220, 220, 220), font=font)
        y += LABEL_H
        sheet.paste(scaled, (PAD, y))
        y += h + PAD

    out = EVID / "zones-overlay.png"
    sheet.save(out, optimize=True)
    print(f"Saved: {out} ({out.stat().st_size:,} bytes, {sheet.width}x{sheet.height})")


if __name__ == "__main__":
    print("Building before/after contact sheet...")
    make_before_after()
    print("Building zones overlay...")
    make_zones_overlay()
    print("Done.")
