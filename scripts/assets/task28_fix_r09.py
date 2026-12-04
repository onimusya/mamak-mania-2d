#!/usr/bin/env python3
"""Regenerate R09 pause-screen plates removing the entire pause panel (Attempt 2).

Findings to fix:
 2. R09 desktop+phone bake in the full ornate pause panel — scope says "scene behind
    the dim, no panel". Use a mask covering the entire panel area so the AI fills it
    with the continuing restaurant scene.
 3. R09 phone retains JUMP/DIVE button captions — extend the phone mask to also cover
    the two circular touch buttons at bottom-right.

Usage:
  python scripts/assets/task28_fix_r09.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image

REPO   = Path(__file__).resolve().parents[2]
RAW    = REPO / "assets" / "_raw"  / "task-20261129-28"
PLATES = REPO / "assets" / "backgrounds" / "plates"
REF    = REPO / "assets" / "reference"
PROMPTS_DIR = REPO / "assets" / "prompts" / "task-20261129-28"
LEDGER = REPO / "assets" / "ledger.csv"
EDIT_JS = REPO / "scripts" / "assets" / "task28_plate_edit.mjs"
SNAP_PY = REPO / "scripts" / "assets" / "snap-reference.py"

# ---------------------------------------------------------------------------
# Masks
# ---------------------------------------------------------------------------
# Desktop (640x360): mask covers the full panel frame + interior.
# Panel measured from reference R09-pause.desktop.png (640x360):
#   border starts ~x=197, y=42; ends ~x=441, y=316 → w=244, h=274.
#   We use slightly generous bounds (8px padding) to catch the full frame.
MASK_DESKTOP_REGION = (189, 34, 449, 322)   # (x0, y0, x1, y1) inclusive

# Phone (794x360): panel + JUMP+DIVE button areas.
# Panel measured from R09-pause.phone.png (794x360):
#   border starts ~x=240, y=40; ends ~x=556, y=318 → w=316, h=278.
#   Generous bounds (8px padding).
MASK_PHONE_PANEL   = (232, 32, 564, 326)
# JUMP circle button area at bottom-right: ~x=672-754, y=287-345
MASK_PHONE_JUMP    = (662, 281, 760, 352)
# DIVE circle at the right edge: ~x=750-794, y=315-360
MASK_PHONE_DIVE    = (742, 309, 794, 360)


def _make_mask(size: tuple[int, int], regions: list[tuple[int, int, int, int]]) -> Image.Image:
    """RGBA PNG: fully opaque (alpha=255 = keep) except transparent (alpha=0) in regions."""
    img = Image.new("RGBA", size, (0, 0, 0, 255))
    arr = np.array(img)
    for x0, y0, x1, y1 in regions:
        arr[y0:y1, x0:x1, 3] = 0   # transparent = "edit here"
    return Image.fromarray(arr)


def make_mask_desktop(out: Path) -> Path:
    img = _make_mask((640, 360), [MASK_DESKTOP_REGION])
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def make_mask_phone(out: Path) -> Path:
    img = _make_mask((794, 360), [MASK_PHONE_PANEL, MASK_PHONE_JUMP, MASK_PHONE_DIVE])
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
PROMPT_DESKTOP = """\
Remove the entire central pause menu panel from this pixel art game screenshot. \
The panel is an ornate rectangular frame with gold diamond-pattern borders in the \
centre of the screen, containing a dark wood interior with a red header stripe and \
five metallic button plaques stacked vertically. \
Remove the ENTIRE panel: all borders, the frame, the dark interior, the header stripe, \
and all five button plaques. \
Replace the entire removed area seamlessly with the continuation of the dimmed \
restaurant background scene that is visible to the left and right of the panel: \
dark tiled kitchen walls, decorative shelf with bottles and equipment, \
string lights at the ceiling, dim atmospheric lighting. \
Keep the dim overlay on the whole scene. \
Keep the HUD elements in the corners (score/best chip top-left, hearts and boss meter \
top-right, pause icon top-right). \
Keep both characters (the mamak chef on the left, the player character on the right). \
Match the existing pixel art style, colour palette and atmospheric feel exactly. \
No panel or panel frame should remain anywhere in the image.\
"""

PROMPT_PHONE = """\
Remove the entire central pause menu panel from this pixel art mobile game screenshot. \
The panel is an ornate rectangular frame with gold diamond-pattern borders in the \
centre of the screen, containing a dark wood interior with a red header stripe and \
five metallic button plaques. \
Remove the ENTIRE panel: all borders, the frame, the dark interior, the header stripe, \
and all five button plaques. \
Replace the removed panel area seamlessly with the continuation of the dimmed \
restaurant background scene visible around it. \
For the two circular touch-control buttons at the bottom-right: remove the 'JUMP' \
and 'DIVE' text labels from inside the circles; redraw each circle as a clean \
circular button with only its directional arrow icon inside (no text). \
The two arrow (← →) touch buttons on the bottom-left are unchanged. \
Keep the dim overlay on the whole scene. \
Keep the HUD elements in the corners (score/best chip top-left, hearts and boss meter \
top-right, pause icon top-right). \
Keep both characters visible. \
Match the existing pixel art style, colour palette and atmosphere exactly. \
No panel or panel frame should remain anywhere in the image.\
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def run_edit(ref: Path, prompt_file: Path, mask: Path, raw_out: Path,
             dry_run: bool) -> dict:
    cmd = [
        "node", str(EDIT_JS),
        str(ref), str(prompt_file), str(raw_out),
        "--mask", str(mask),
        "--size", "1536x1024",
        "--quality", "high",
    ]
    if dry_run:
        print(f"  [dry-run] {' '.join(str(c) for c in cmd)}")
        return {"ok": True}

    print("  calling API (1536x1024, high, masked)…", flush=True)
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    elapsed = time.time() - t0

    if r.returncode != 0 or not r.stdout.strip():
        msg = r.stderr.strip()[:300] or r.stdout.strip()[:300]
        print(f"  FAILED (exit={r.returncode}): {msg}")
        return {"ok": False, "error": msg}

    try:
        data = json.loads(r.stdout.strip())
    except json.JSONDecodeError:
        print(f"  FAILED (bad JSON): {r.stdout[:200]}")
        return {"ok": False, "error": "bad JSON"}

    if data.get("ok"):
        print(f"  done in {elapsed:.0f}s, raw: {raw_out.stat().st_size:,} bytes")
    else:
        print(f"  FAILED: {data.get('error','?')}")
    return data


def run_snap(raw: Path, plate: Path, size: str, dry_run: bool) -> bool:
    cmd = ["python", str(SNAP_PY), str(raw), str(plate),
           "--size", size, "--overwrite"]
    if dry_run:
        print(f"  [dry-run] snap -> {plate.name}")
        return True

    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    if r.returncode != 0:
        print(f"  SNAP FAILED: {r.stderr.strip()[:200]}")
        return False
    try:
        d = json.loads(r.stdout.strip())
        print(f"  snapped: {plate.name}  ({d.get('coloursUsed',0)} colours)")
    except Exception:
        print(f"  snapped: {plate.name}")
    return True


def append_ledger(size_name: str, cost: float, raw_path: str) -> None:
    row = (
        f"{date.today().isoformat()},"
        f"task-20261129-28,"
        f"openai,"
        f"gpt-image-2,"
        f"image,1,{cost:.2f},"
        '"https://platform.openai.com/docs/models/gpt-image-2 '
        '(1536x1024 high quality ~$0.25; masked edit)",'
        f"{raw_path},"
        f'"plate R09 {size_name}, clean-plate masked edit Attempt 2 — remove full panel"'
    )
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(row + "\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)

    # Write prompt files
    pf_desktop = PROMPTS_DIR / "prompt_R09_v2_desktop.txt"
    pf_phone   = PROMPTS_DIR / "prompt_R09_v2_phone.txt"
    pf_desktop.write_text(PROMPT_DESKTOP, encoding="utf-8", newline="\n")
    pf_phone.write_text(PROMPT_PHONE,   encoding="utf-8", newline="\n")
    print(f"Wrote prompts: {pf_desktop.name}, {pf_phone.name}")

    # Create masks
    mask_desktop = RAW / "mask_R09_v2_desktop.png"
    mask_phone   = RAW / "mask_R09_v2_phone.png"
    make_mask_desktop(mask_desktop)
    make_mask_phone(mask_phone)
    print(f"Created masks: {mask_desktop.name}, {mask_phone.name}")

    ok = True

    # ----- Desktop -----
    print("\n[R09 desktop]")
    ref_d  = REF    / "R09-pause.desktop.png"
    raw_d  = RAW    / "plate_R09.desktop.v2.raw.png"
    plate_d = PLATES / "plate_R09.desktop.png"

    res = run_edit(ref_d, pf_desktop, mask_desktop, raw_d, args.dry_run)
    if res.get("ok"):
        if not args.dry_run:
            append_ledger("desktop", 0.25, str(raw_d))
        if not run_snap(raw_d, plate_d, "desktop", args.dry_run):
            ok = False
    else:
        ok = False

    # ----- Phone -----
    print("\n[R09 phone]")
    ref_p   = REF    / "R09-pause.phone.png"
    raw_p   = RAW    / "plate_R09.phone.v2.raw.png"
    plate_p = PLATES / "plate_R09.phone.png"

    res = run_edit(ref_p, pf_phone, mask_phone, raw_p, args.dry_run)
    if res.get("ok"):
        if not args.dry_run:
            append_ledger("phone", 0.25, str(raw_p))
        if not run_snap(raw_p, plate_p, "phone", args.dry_run):
            ok = False
    else:
        ok = False

    print(f"\n{'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
