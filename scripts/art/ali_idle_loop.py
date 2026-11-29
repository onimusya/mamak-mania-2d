#!/usr/bin/env python3
"""Rebuild the four ali_idle frames from one canonical standing frame (palette-indexed edit, no new colours).
The generated idle frames (idle.take1) redrew hair, face and costume between frames, so the loop boiled at 6 fps.
Frame 0 of the processed sheet is kept as the canonical Ali. The other frames are derived from it:
  0 neutral stand (unchanged)
  1 tray, arm, head and torso 1 px higher (rows above BREATH_ROW move up, the row at the seam is repeated in the plain apron)
  2 as 0 with the eyes closed (blink): eye whites and pupil become skin, with a dark lid line
  3 tray, arm, head and torso 1 px lower (rows above BREATH_ROW move down, one apron row is dropped at the seam)
Legs, sandals and the hem never move. Run after process.py, in place: it only reads frame 0, so it can be run twice.
Usage: python scripts/art/ali_idle_loop.py [sheet.png]
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image
FW, FH = 48, 64
BREATH_ROW = 46  # plain red apron on every column the body covers, so the repeated or dropped row is invisible
SKIN, OUTLINE = (0xD9, 0x91, 0x4A), (0x2B, 0x1B, 0x17)
EYE_TO_SKIN = [(29, 20), (28, 21), (29, 21)]  # eye white and pupil pixels of frame 0 (x, y)
EYE_LID = [(28, 22), (29, 22)]  # closed lid line
def bob(base: np.ndarray, dy: int) -> np.ndarray:
    out = base.copy()
    y = BREATH_ROW
    if dy < 0:  # up
        out[:y - 1] = base[1:y]
        out[y - 1] = base[y - 1]
    else:  # down
        out[1:y] = base[:y - 1]
        out[0] = 0
    return out
def blink(base: np.ndarray) -> np.ndarray:
    out = base.copy()
    for x, y in EYE_TO_SKIN:
        out[y, x] = (*SKIN, 255)
    for x, y in EYE_LID:
        out[y, x] = (*OUTLINE, 255)
    return out
def main(argv: list[str]) -> int:
    path = Path(argv[0] if argv else "assets/sprites/characters/ali_idle.png")
    sheet = np.array(Image.open(path).convert("RGBA"))
    base = sheet[:, :FW].copy()
    frames = [base, bob(base, -1), blink(base), bob(base, +1)]
    out = np.zeros((FH, FW * 4, 4), np.uint8)
    for i, fr in enumerate(frames):
        out[:, i * FW:(i + 1) * FW] = fr
    Image.fromarray(out, "RGBA").save(path)
    print(f"idle loop rebuilt from frame 0 in {path}")
    return 0
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
