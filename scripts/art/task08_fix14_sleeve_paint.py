#!/usr/bin/env python3
"""
task08_fix14_sleeve_paint.py — Iteration 14
Paint cream sleeve fabric onto Abang Teh's shoulder/upper-arm zone.

Finding (round 13): The AI-regenerated sheets have correct art style but on every
raised/extended-arm frame the arm is bare skin from shoulder to hand.
The torso IS cream; the sleeve is simply not painted onto the arm silhouette when
the arm leaves the torso shape.

Algorithm
---------
For each frame:
  1. Find shirt_top_row: scan from MIN_SHIRT_ROW downward, looking for the first row
     where the LONGEST CONTIGUOUS RUN of opaque pixels is >= SPAN_THRESHOLD *and*
     the total cream pixel count in that row is >= CREAM_MIN.
     "Contiguous" allows up to MAX_GAP missing columns (ink outline tolerance).
     — Why contiguous and not range? For cheer/idle_pull with both arms spread wide,
       max(opaque)-min(opaque) gives a spuriously large range (cols 9-53) even though
       the actual arm clusters are only 7-8 px wide each. The longest contiguous run
       correctly returns ~8 px for two separate arm clusters and ~25 px for the shirt.
     — Why MIN_SHIRT_ROW? The tea stream between the two mugs in idle_pull creates a
       continuous cream band at rows 8-15 that passes the contiguous check; skipping
       rows below 22 avoids this.
  2. SLEEVE_ZONE = rows [shirt_top_row - SLEEVE_DEPTH, shirt_top_row] inclusive.
     All skin-coloured pixels above and AT the shirt top → sleeve cap.
  3. Column guard: for shirt_top_row > SAFE_SHIRT_TOP the face/head may be above the
     shirt in a leaning/throwing pose. Restrict painting to OUTER_GUARD columns on
     each side (arm exits there; face is in the centre).
  4. Paint every qualifying pixel cream-1 (#FFF1D6) — already in every ateh frame,
     no new palette entry added.
"""

from pathlib import Path
from PIL import Image
import json

ROOT   = Path(__file__).resolve().parents[2]   # worktree root
CHARS  = ROOT / "assets/sprites/characters"
EVDIR  = ROOT / "progress/evidence/task-20261129-08/iter14"
EVDIR.mkdir(parents=True, exist_ok=True)

# ── Colour constants ────────────────────────────────────────────────────────
CREAM1 = (255, 241, 214, 255)   # #FFF1D6 — shirt fabric colour

# ── Algorithm parameters ────────────────────────────────────────────────────
MIN_SHIRT_ROW   = 22   # skip rows < this (mug / tea-stream false positives)
SPAN_THRESHOLD  = 14   # min contiguous-run px to confirm shirt (not lone arm)
CREAM_MIN       = 3    # min cream pixels in row to confirm shirt
SLEEVE_DEPTH    = 10   # rows above shirt_top to paint as sleeve cap
MAX_GAP         = 3    # tolerance for ink gaps inside the shirt silhouette
                       #  (AI-generated outline may have 2-3 px gaps; set to 3)
                       #  spread-arm gap is 20-30 px → still filtered out
SAFE_SHIRT_TOP  = 32   # if shirt_top <= this, face is below the sleeve zone
OUTER_GUARD_W   = 24   # for shirt_top > SAFE_SHIRT_TOP: only outer 24 cols each side
                       #  (cols 0-23 and cols 40-63 for 64-px frame)


# ── Helpers ──────────────────────────────────────────────────────────────────
def max_contiguous_span(cols: list, max_gap: int = 1) -> int:
    """Width of the longest contiguous column group (allowing up to max_gap gaps)."""
    if not cols:
        return 0
    best = 1
    start = cols[0]
    prev  = cols[0]
    for col in cols[1:]:
        if col - prev - 1 <= max_gap:   # 0- or 1-pixel gap: same group
            prev = col
        else:                            # real gap: start new group
            best  = max(best, prev - start + 1)
            start = col
            prev  = col
    return max(best, prev - start + 1)


def is_cream(r: int, g: int, b: int) -> bool:
    return r > 200 and g > 175 and b > 120


def is_skin(r: int, g: int, b: int, a: int) -> bool:
    """Warm-brown skin tone: opaque, not cream, not ink."""
    if a < 128:
        return False
    if is_cream(r, g, b):
        return False
    if r < 80 and g < 80 and b < 80:    # ink outline
        return False
    return r > 130 and (r - b) > 40


# ── Per-sheet processing ─────────────────────────────────────────────────────
def process_sheet(sheet_name: str) -> int:
    png  = CHARS / f"{sheet_name}.png"
    jsn  = CHARS / f"{sheet_name}.json"

    with open(jsn) as f:
        j = json.load(f)
    fw, fh = j["frameWidth"], j["frameHeight"]

    img = Image.open(png).convert("RGBA")
    n   = img.width // fw
    pix = img.load()

    print(f"\n=== {sheet_name} ({fw}x{fh}, {n} frames) ===")
    total = 0

    for fi in range(n):
        x0 = fi * fw

        # Step 1: find shirt_top_row
        shirt_top = None
        for row in range(MIN_SHIRT_ROW, fh):
            opaque  = [col for col in range(fw) if pix[x0 + col, row][3] > 128]
            if not opaque:
                continue
            cspan   = max_contiguous_span(opaque, MAX_GAP)
            n_cream = sum(1 for col in opaque if is_cream(*pix[x0 + col, row][:3]))
            if cspan >= SPAN_THRESHOLD and n_cream >= CREAM_MIN:
                shirt_top = row
                break

        # Fallback: only for clearly wrong detections (shirt_top > 50 or not found).
        # shirt_top 33-50 is a valid deep shirt for leaning poses (throw F1/F2 ~39) —
        # do NOT override those with the fallback.
        if shirt_top is None or shirt_top > 50:
            fallback = None
            for row in range(MIN_SHIRT_ROW, min(36, fh)):
                opaque = [col for col in range(fw) if pix[x0 + col, row][3] > 128]
                n_cream = sum(1 for col in opaque
                              if is_cream(*pix[x0 + col, row][:3]))
                if n_cream >= 4:
                    fallback = row
                    break
            if fallback is not None:
                shirt_top = fallback

        if shirt_top is None:
            print(f"  F{fi}: no shirt_top found — skip")
            continue

        sleeve_top = max(0, shirt_top - SLEEVE_DEPTH)

        # Step 3: column guard
        if shirt_top > SAFE_SHIRT_TOP:
            allowed_cols = set(range(0, OUTER_GUARD_W)) | set(range(fw - OUTER_GUARD_W, fw))
        else:
            allowed_cols = set(range(fw))

        # Step 2 + 4: paint sleeve zone
        frame_px = 0
        for row in range(sleeve_top, shirt_top + 1):
            for col in range(fw):
                if col not in allowed_cols:
                    continue
                r, g, b, a = pix[x0 + col, row]
                if is_skin(r, g, b, a):
                    pix[x0 + col, row] = CREAM1
                    frame_px += 1

        guard_note = " [outer-col guard]" if shirt_top > SAFE_SHIRT_TOP else ""
        print(f"  F{fi}: shirt_top={shirt_top}, sleeve=[{sleeve_top}-{shirt_top}],"
              f" painted={frame_px}px{guard_note}")
        total += frame_px

    img.save(png)
    print(f"  Saved {png.name} (total {total}px)")
    return total


# ── Evidence images ──────────────────────────────────────────────────────────
def zoom_strip(sheet_name: str, zoom: int = 10) -> None:
    png = CHARS / f"{sheet_name}.png"
    with open(CHARS / f"{sheet_name}.json") as f:
        j = json.load(f)
    fw, fh = j["frameWidth"], j["frameHeight"]
    img = Image.open(png).convert("RGBA")
    n   = img.width // fw
    out = Image.new("RGBA", (fw * zoom * n, fh * zoom), (40, 40, 40, 255))
    for fi in range(n):
        frame = img.crop((fi * fw, 0, (fi + 1) * fw, fh))
        out.paste(frame.resize((fw * zoom, fh * zoom), Image.NEAREST),
                  (fi * fw * zoom, 0), frame.resize((fw * zoom, fh * zoom), Image.NEAREST))
    dest = EVDIR / f"{sheet_name}_ALLFRAMES_z{zoom}.png"
    out.save(dest)
    print(f"  strip → {dest.name}")


def arm_crop(sheet_name: str, fi: int, zoom: int = 12,
             row0: int = 5, row1: int = 40) -> None:
    png = CHARS / f"{sheet_name}.png"
    with open(CHARS / f"{sheet_name}.json") as f:
        j = json.load(f)
    fw, fh = j["frameWidth"], j["frameHeight"]
    img = Image.open(png).convert("RGBA")
    crop = img.crop((fi * fw, row0, (fi + 1) * fw, min(row1, fh)))
    dest = EVDIR / f"{sheet_name}_f{fi}_arms_z{zoom}.png"
    crop.resize((fw * zoom, (min(row1, fh) - row0) * zoom), Image.NEAREST).save(dest)
    print(f"  arm crop → {dest.name}")


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    grand = 0
    for sheet in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        grand += process_sheet(sheet)
    print(f"\nGrand total: {grand}px")

    print("\nGenerating evidence…")
    for sheet in ["ateh_idle_pull", "ateh_throw", "ateh_cheer"]:
        zoom_strip(sheet, zoom=10)
        pairs = {"ateh_idle_pull": [0, 4], "ateh_throw": [0, 2], "ateh_cheer": [1, 2]}
        for fi in pairs.get(sheet, []):
            arm_crop(sheet, fi, zoom=12, row0=5, row1=40)
    print("Done.")
