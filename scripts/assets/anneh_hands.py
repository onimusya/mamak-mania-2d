#!/usr/bin/env python3
"""Find the throwing hand in every frame of anneh_windup, anneh_throw and anneh_rapid_throw and write it to the sheet JSON,
so the game can spawn a food item at his hand (task 07).
Usage: python scripts/assets/anneh_hands.py [--sheets-dir DIR] [--debug-dir DIR]
JSON keys added (frame coordinates, x right, y down, origin top-left of the 64x80 frame):
  hand: [{x, y}, ...]  one entry per frame, the open throwing hand (the hand where an item sits or leaves from)
  releaseFrame: index of the frame in which the item leaves the hand (null in windup: the item is still held,
                the release is frame 0 of anneh_throw)
  releaseFrames (rapid_throw): every frame whose hand is at full extension, the game picks the cadence
Rules (Anneh faces right): windup = the hand of the cocked arm, the left-most skin pixels of the frame;
throw and rapid_throw = the hand of the extended arm, the right-most skin pixels of the frame. Skin is any pixel of
the four skin tones of the palette, or the red of the chef amuk skin (rapid_throw).
`--debug-dir` writes a 8x preview with a marker on every hand.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SKIN = ["F6D2B0", "E3AE86", "E0AE84", "C08660", "B97E57", "94603D", "8A5A3C", "6B412A"]
RED = ["E8332A", "F0605A", "C73C3F", "E0503A", "A8302A", "8A2433", "FF5FA2"]
EDGE = 3  # columns of the extreme skin pixels averaged to find the hand centre


def hexrgb(h: str) -> tuple[int, int, int]:
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def skin_mask(frame: np.ndarray, colours: list[str]) -> np.ndarray:
    rgb = frame[..., :3].astype(int)
    m = np.zeros(frame.shape[:2], dtype=bool)
    for h in colours:
        m |= (rgb == np.array(hexrgb(h))).all(axis=2)
    return m & (frame[..., 3] > 0)


def find_hand(frame: np.ndarray, colours: list[str], side: str) -> tuple[int, int]:
    m = skin_mask(frame, colours)
    ys, xs = np.nonzero(m)
    if not len(xs):
        raise ValueError("no skin pixel in the frame")
    edge = xs.max() if side == "right" else xs.min()
    sel = (xs >= edge - EDGE + 1) if side == "right" else (xs <= edge + EDGE - 1)
    return int(round(float(xs[sel].mean()))), int(round(float(ys[sel].mean())))


# Hand-placed from the 8x review (`--debug-dir`) where the skin-colour rule lands on the arm, the sarong or the face: the
# palette lock turns skin shades into wood and dough colours, so skin is not reliable in every frame.
# {sheet: {frame: (x, y)}}
MANUAL = {
    "anneh_windup": {0: (8, 43), 1: (10, 27)},
    "anneh_throw": {1: (54, 57), 2: (47, 54)},
    "anneh_rapid_throw": {3: (52, 33)},
}

SHEETS = {
    "anneh_windup": ("left", SKIN, None),
    "anneh_throw": ("right", SKIN, 0),
    "anneh_rapid_throw": ("right", RED, 0),
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheets-dir", type=Path, default=ROOT / "assets" / "sprites" / "characters")
    ap.add_argument("--debug-dir", type=Path)
    a = ap.parse_args(argv)
    for name, (side, colours, release) in SHEETS.items():
        png, js = a.sheets_dir / f"{name}.png", a.sheets_dir / f"{name}.json"
        meta = json.loads(js.read_text(encoding="utf-8"))
        img = np.asarray(Image.open(png).convert("RGBA"))
        fw, n = meta["frameWidth"], meta["frames"]
        hands = []
        for i in range(n):
            x, y = MANUAL.get(name, {}).get(i) or find_hand(img[:, i * fw:(i + 1) * fw], colours, side)
            hands.append({"x": x, "y": y})
        meta["hand"] = hands
        meta["releaseFrame"] = release
        if name == "anneh_rapid_throw":
            meta["releaseFrames"] = list(range(n))
        js.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print(name, hands)
        if a.debug_dir:
            a.debug_dir.mkdir(parents=True, exist_ok=True)
            z = 8
            bg = Image.new("RGBA", (fw * n, meta["frameHeight"]), (0x3A, 0x3F, 0x73, 255))
            bg.alpha_composite(Image.open(png).convert("RGBA"))
            big = bg.resize((bg.width * z, bg.height * z), Image.NEAREST)
            d = ImageDraw.Draw(big)
            for i, h in enumerate(hands):
                cx, cy = (i * fw + h["x"]) * z + z // 2, h["y"] * z + z // 2
                d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], outline=(0, 255, 255, 255), width=3)
                d.line([cx - 20, cy, cx + 20, cy], fill=(0, 255, 255, 255), width=2)
                d.line([cx, cy - 20, cx, cy + 20], fill=(0, 255, 255, 255), width=2)
            big.convert("RGB").save(a.debug_dir / f"{name}.hands.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
