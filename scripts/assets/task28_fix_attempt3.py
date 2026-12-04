#!/usr/bin/env python3
"""Fix task-20261129-28 round-2 critic findings (Attempt 3).

Findings fixed here:
 1. R09 desktop: score/best/level HUD text still baked in top-left corner.
 2. R09 phone: Attempt-2 masked edit regenerated the whole canvas (wrong character,
    invented wall content, LV1 readable, movement buttons clipped).
 3. 22 diff_* zone entries across 9 zone files are diff-algorithm artifacts, not
    real measured UI elements.  (Pure code fix — no generation call.)
 4. R04b desktop+phone: entire tutorial content panel wiped to blank, discarding
    static icons and explanatory text that must stay as painted decoration.
 5. R03 desktop: title panel blanked with its top border and rivets cropped off the
    canvas.

Strategy: hand-composite method.
  - Create an RGBA mask at the logical image size (alpha=0 = edit, alpha=255 = keep).
  - Call gpt-image-2 high-quality masked edit.  The model fills only the transparent
    regions of the mask.
  - After the AI returns the full canvas, composite at logical size:
      plate[mask_region] = snapped_ai[mask_region]
      plate[rest]        = snapped_base[rest]
    where snapped_base = the reference snapped to the master palette (or the existing
    plate for R09d which already has the panel correctly removed).
  - This guarantees that every pixel OUTSIDE the mask is pixel-identical to the
    snapped reference — the character, walls and scene cannot change.

Usage:
  python scripts/assets/task28_fix_attempt3.py [--dry-run]

Needs: Python ≥ 3.10, Pillow, numpy.  Node 20+ on PATH for the edit caller.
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
RAW    = REPO / "assets" / "_raw" / "task-20261129-28"
PLATES = REPO / "assets" / "backgrounds" / "plates"
REF    = REPO / "assets" / "reference"
PROMPTS_DIR = REPO / "assets" / "prompts" / "task-20261129-28"
LEDGER = REPO / "assets" / "ledger.csv"
EDIT_JS = REPO / "scripts" / "assets" / "task28_plate_edit.mjs"
SNAP_PY = REPO / "scripts" / "assets" / "snap-reference.py"

SIZE_MAP = {"desktop": (640, 360), "phone": (794, 360), "portrait": (195, 332)}

LEDGER_PRICE_NOTE = (
    "https://platform.openai.com/docs/models/gpt-image-2 "
    "(1536x1024 high quality ~$0.25; masked edit, hand-composite)"
)
COST_PER_CALL = 0.25

# ---------------------------------------------------------------------------
# Zone JSON fix: remove all diff_* entries
# ---------------------------------------------------------------------------

ZONE_FILES_WITH_DIFFS = [
    "plate_R02.desktop.zones.json",
    "plate_R03.desktop.zones.json",
    "plate_R03.phone.zones.json",
    "plate_R04.desktop.zones.json",
    "plate_R04b.desktop.zones.json",
    "plate_R04b.phone.zones.json",
    "plate_R09.desktop.zones.json",
    "plate_R09.phone.zones.json",
    "plate_R10.desktop.zones.json",
]


def fix_zone_files(dry_run: bool) -> int:
    """Remove all diff_* zone entries from the 9 affected zone JSON files.

    Returns the total count of removed entries.
    """
    removed = 0
    for name in ZONE_FILES_WITH_DIFFS:
        path = PLATES / name
        if not path.exists():
            print(f"  WARN: {name} not found, skipping")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        before = len(data["zones"])
        data["zones"] = [z for z in data["zones"] if not z["id"].startswith("diff_")]
        after = len(data["zones"])
        dropped = before - after
        if dropped == 0:
            print(f"  {name}: no diff_* entries found")
            continue
        removed += dropped
        if dry_run:
            print(f"  [dry-run] {name}: would remove {dropped} diff_* zone(s)")
        else:
            path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(f"  {name}: removed {dropped} diff_* zone(s) → {after} zones remain")
    return removed


# ---------------------------------------------------------------------------
# Image utilities
# ---------------------------------------------------------------------------

def make_mask(size: tuple[int, int],
              regions: list[tuple[int, int, int, int]]) -> Image.Image:
    """RGBA PNG: fully opaque (alpha=255 = keep) except alpha=0 in regions."""
    img = Image.new("RGBA", size, (0, 0, 0, 255))
    arr = np.array(img, dtype=np.uint8)
    for x0, y0, x1, y1 in regions:
        arr[y0:y1, x0:x1, 3] = 0   # transparent = "edit here"
    return Image.fromarray(arr)


def snap_to_logical(src: Path, dst: Path, size_name: str, dry_run: bool = False) -> bool:
    """Run snap-reference.py to resize + palette-snap src → dst at the logical size."""
    if not src.exists():
        if dry_run:
            print(f"  [dry-run] snap: {src.name} → {dst.name}")
            return True
        print(f"  SNAP FAILED: source not found: {src}")
        return False
    flags = ["--overwrite"] if dst.exists() else []
    cmd = ["python", str(SNAP_PY), str(src), str(dst), "--size", size_name, *flags]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    if r.returncode != 0:
        print(f"  SNAP FAILED ({dst.name}): {r.stderr.strip()[:300]}")
        return False
    try:
        d = json.loads(r.stdout.strip())
        print(f"  snapped: {dst.name}  ({d.get('coloursUsed', 0)} colours)")
    except Exception:
        print(f"  snapped: {dst.name}")
    return True


def call_edit_api(
    input_png: Path,
    prompt_text: str,
    mask_png: Path,
    raw_out: Path,
    dry_run: bool,
) -> bool:
    """Call gpt-image-2 edit and write raw output.  Returns True on success."""
    prompt_file = raw_out.with_suffix(".prompt.txt")
    prompt_file.write_text(prompt_text, encoding="utf-8", newline="\n")

    cmd = [
        "node", str(EDIT_JS),
        str(input_png), str(prompt_file), str(raw_out),
        "--mask", str(mask_png),
        "--size", "1536x1024",
        "--quality", "high",
    ]

    if dry_run:
        print(f"  [dry-run] edit API: {input_png.name} → {raw_out.name}")
        return True

    print("  calling API (1536x1024, high, masked)…", flush=True)
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    elapsed = time.time() - t0

    if r.returncode != 0 or not r.stdout.strip():
        msg = (r.stderr.strip() or r.stdout.strip())[:300]
        print(f"  API FAILED (exit={r.returncode}): {msg}")
        return False

    try:
        data = json.loads(r.stdout.strip())
    except json.JSONDecodeError:
        print(f"  API FAILED (bad JSON): {r.stdout[:200]}")
        return False

    if data.get("ok"):
        size_bytes = raw_out.stat().st_size if raw_out.exists() else 0
        print(f"  done in {elapsed:.0f}s, raw: {size_bytes:,} bytes")
        return True
    else:
        print(f"  API FAILED: {data.get('error', '?')}")
        return False


def composite_and_save(
    base_snapped: Path,         # palette-snapped base at logical size
    ai_snapped: Path,           # palette-snapped AI output at logical size
    mask_regions: list[tuple[int, int, int, int]],  # (x0,y0,x1,y1) in logical px
    plate_out: Path,            # final plate path (overwrite)
) -> bool:
    """Composite ai_snapped in mask regions, base_snapped elsewhere, save plate."""
    base = np.array(Image.open(base_snapped).convert("RGB"), dtype=np.uint8)
    ai   = np.array(Image.open(ai_snapped).convert("RGB"), dtype=np.uint8)

    # Verify sizes match
    if base.shape != ai.shape:
        print(f"  COMPOSITE ERROR: base {base.shape} != ai {ai.shape}")
        return False

    composite = base.copy()
    for (x0, y0, x1, y1) in mask_regions:
        # Clamp to image bounds
        y0c = max(0, y0); y1c = min(composite.shape[0], y1)
        x0c = max(0, x0); x1c = min(composite.shape[1], x1)
        composite[y0c:y1c, x0c:x1c] = ai[y0c:y1c, x0c:x1c]

    final = Image.fromarray(composite, mode="RGB")
    final.save(plate_out)
    print(f"  composite saved: {plate_out.name}")

    # Generate @3x preview (3× nearest-neighbor)
    preview_path = plate_out.parent / (plate_out.stem + "@3x.png")
    w, h = final.size
    preview = final.resize((w * 3, h * 3), Image.NEAREST)
    preview.save(preview_path)
    print(f"  preview saved:   {preview_path.name}")

    return True


def append_ledger(tag: str, raw_path: Path) -> None:
    row = (
        f"{date.today().isoformat()},"
        f"task-20261129-28,"
        f"openai,"
        f"gpt-image-2,"
        f"image,1,{COST_PER_CALL:.2f},"
        f'"{LEDGER_PRICE_NOTE}",'
        f"{raw_path},"
        f'"plate {tag} masked edit Attempt 3 — hand-composite fix"'
    )
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(row + "\n")


def run_check(plate: Path) -> bool:
    """Run check.py on a single plate file.  Returns True if it passes."""
    r = subprocess.run(
        ["python", str(REPO / "scripts" / "assets" / "check.py"), str(plate)],
        capture_output=True, text=True, cwd=str(REPO),
    )
    if r.returncode != 0:
        print(f"  CHECK FAILED: {r.stdout.strip()[:400]}")
        return False
    print(f"  CHECK OK: {plate.name}")
    return True


# ---------------------------------------------------------------------------
# Per-plate fix functions
# ---------------------------------------------------------------------------

def fix_r09_desktop(dry_run: bool) -> bool:
    """Finding 1: score/best/level HUD text still baked in top-left of R09 desktop.

    Uses the CURRENT plate (which correctly removed the panel in Attempt 2) as
    input + base.  Only the small score-HUD region is masked — the rest of the
    plate, including the already-cleared panel area and the character, is kept
    pixel-identical.
    """
    print("\n[Finding 1] R09 desktop — remove score/level HUD")

    # Logical size for desktop
    size_name = "desktop"
    logic_w, logic_h = SIZE_MAP[size_name]

    # Mask: score_hud (4,4,96,54) + level_chip (4,57,56,75) + padding
    mask_regions = [(0, 0, 120, 90)]

    input_png  = PLATES / "plate_R09.desktop.png"
    raw_out    = RAW    / "plate_R09.desktop.v3.raw.png"
    ai_snapped = RAW    / "plate_R09.desktop.v3.snapped.png"
    plate_out  = PLATES / "plate_R09.desktop.png"

    prompt = (
        "Remove the score number, best score number, and level chip from the "
        "top-left corner of this dimmed pixel art pause screen. "
        "Those small HUD chips (showing '001250', 'BEST 004800' and 'LV 1') are "
        "in the transparent mask region at the top-left; replace them with the "
        "continuation of the dimmed restaurant background scene visible immediately "
        "to their right: dark tiled kitchen walls, atmospheric dim lighting, "
        "painted restaurant decor. "
        "Keep every other element exactly as-is: the characters, the wall, the "
        "dim overlay, all decoration. "
        "Match the existing pixel art style, colour palette and atmospheric "
        "lighting exactly."
    )

    mask_png = RAW / "mask_R09_desktop_v3.png"
    make_mask((logic_w, logic_h), mask_regions).save(mask_png)
    print(f"  mask: {mask_png.name}  regions={mask_regions}")

    if not call_edit_api(input_png, prompt, mask_png, raw_out, dry_run):
        return False
    if not dry_run:
        append_ledger("R09 desktop", raw_out)
    if not snap_to_logical(raw_out, ai_snapped, size_name, dry_run):
        return False
    if dry_run:
        print(f"  [dry-run] composite + save: {plate_out.name}")
        return True
    # For R09d the base IS the current plate (already palette-snapped)
    if not composite_and_save(input_png, ai_snapped, mask_regions, plate_out):
        return False
    return run_check(plate_out)


def fix_r09_phone(dry_run: bool) -> bool:
    """Finding 2: R09 phone Attempt-2 edit regenerated almost the whole canvas.

    Uses the ORIGINAL REFERENCE as both API input and compositing base (after
    palette-snapping it).  The mask covers every live UI zone so the AI fills
    those regions with the restaurant scene, while every pixel outside the mask
    comes from the snapped reference — guaranteeing the waiter character (Ali)
    and wall decorations are pixel-identical to the approved reference.
    """
    print("\n[Finding 2] R09 phone — full UI cleanup via hand-composite")

    size_name  = "phone"
    logic_w, logic_h = SIZE_MAP[size_name]  # 794x360

    # Mask regions (all live UI zones that must be removed):
    # pause panel, score/level HUD, lives/boss/pause chips, all touch buttons
    mask_regions = [
        (225, 25, 572, 333),   # pause panel + padding
        (0,   0,  130, 90),    # score_hud + level_chip (top-left)
        (675, 0,  794, 60),    # lives_hud + boss_meter + pause_btn (top-right)
        (0,   280, 110, 360),  # touch_left + touch_right (bottom-left arrows)
        (575, 315, 645, 360),  # btn_jump circle
        (740, 305, 794, 360),  # btn_dive circle
    ]

    ref_png    = REF    / "R09-pause.phone.png"
    base_snap  = RAW    / "plate_R09.phone.v3.base.png"
    raw_out    = RAW    / "plate_R09.phone.v3.raw.png"
    ai_snapped = RAW    / "plate_R09.phone.v3.snapped.png"
    plate_out  = PLATES / "plate_R09.phone.png"

    prompt = (
        "This is a pixel art mobile game pause screen. "
        "Remove every live UI element from the transparent mask regions: "
        "(1) the central ornate pause menu panel with its gold-diamond frame and "
        "five metallic button plaques — fill the entire panel area with the "
        "continuing dimmed restaurant background scene (dark tiled walls, string "
        "lights, atmospheric lighting); "
        "(2) the score/level chip in the top-left corner — fill with restaurant "
        "background; "
        "(3) the lives/boss-meter/pause-icon chips in the top-right corner — fill "
        "with restaurant background; "
        "(4) the circular touch-control buttons at bottom (the two arrow circles "
        "on the left and the JUMP and DIVE circles on the right) — fill with "
        "restaurant background. "
        "Keep absolutely everything outside those regions UNCHANGED: the waiter "
        "character carrying the food tray, every wall panel and decoration, the "
        "string lights, the floor, the dim overlay. "
        "Match the existing pixel art style, colour palette and atmosphere exactly."
    )

    mask_png = RAW / "mask_R09_phone_v3.png"
    make_mask((logic_w, logic_h), mask_regions).save(mask_png)
    print(f"  mask: {mask_png.name}  {len(mask_regions)} regions")

    # Snap reference → base (palette-snapped)
    print(f"  snapping reference to palette → base…")
    if not snap_to_logical(ref_png, base_snap, size_name, dry_run):
        return False

    if not call_edit_api(ref_png, prompt, mask_png, raw_out, dry_run):
        return False
    if not dry_run:
        append_ledger("R09 phone", raw_out)
    if not snap_to_logical(raw_out, ai_snapped, size_name, dry_run):
        return False
    if dry_run:
        print(f"  [dry-run] composite + save: {plate_out.name}")
        return True
    if not composite_and_save(base_snap, ai_snapped, mask_regions, plate_out):
        return False
    return run_check(plate_out)


def fix_r04b_desktop(dry_run: bool) -> bool:
    """Finding 4a: R04b desktop tutorial content was wiped to blank.

    Masks ONLY the page title banner and nav button areas.  The entire content
    area (y≈44–310) is left unmasked so the reference pixels (icons for star,
    flame, boss-meter, hearts, bomb and their explanatory text) are preserved
    pixel-identical through the hand-composite.
    """
    print("\n[Finding 4a] R04b desktop — restore tutorial content via minimal mask")

    size_name  = "desktop"
    logic_w, logic_h = SIZE_MAP[size_name]  # 640x360

    # Mask only: page title banner + bottom nav buttons + page dots
    # Content area (68,44)→(572,310) is intentionally NOT masked.
    mask_regions = [
        (45, 2,   596, 44),    # page_title banner
        (5,  310, 130, 360),   # btn_prev (bottom-left nav)
        (440, 210, 500, 246),  # btn_back (inside content area)
        (248, 258, 294, 294),  # page_dots
    ]

    ref_png    = REF    / "R04b-how-to-play-p2.desktop.png"
    base_snap  = RAW    / "plate_R04b.desktop.v3.base.png"
    raw_out    = RAW    / "plate_R04b.desktop.v3.raw.png"
    ai_snapped = RAW    / "plate_R04b.desktop.v3.snapped.png"
    plate_out  = PLATES / "plate_R04b.desktop.png"

    prompt = (
        "This is a pixel art how-to-play page 2 screen. "
        "Remove only the following elements in the transparent mask regions: "
        "(1) the page title text from the banner strip at the very top — blank "
        "just the text inside the banner frame, keeping the frame borders; "
        "(2) the navigation button caption text from the bottom-left 'PREV' "
        "button — keep the button frame, remove the text; "
        "(3) the 'BACK' button caption text from the button near the bottom of "
        "the content panel; "
        "(4) the page indicator dots or numbers at the bottom of the content "
        "panel. "
        "Keep the ENTIRE content area COMPLETELY UNCHANGED: all instructional "
        "icons (star, flame, boss-meter diagram, hearts, bomb icon), all "
        "explanatory body text, every decorative element in the content panel. "
        "Match the existing pixel art style, colour palette and layout exactly."
    )

    mask_png = RAW / "mask_R04b_desktop_v3.png"
    make_mask((logic_w, logic_h), mask_regions).save(mask_png)
    print(f"  mask: {mask_png.name}  {len(mask_regions)} regions")

    print(f"  snapping reference to palette → base…")
    if not snap_to_logical(ref_png, base_snap, size_name):
        return False

    if not call_edit_api(ref_png, prompt, mask_png, raw_out, dry_run):
        return False
    if not dry_run:
        append_ledger("R04b desktop", raw_out)
    if not snap_to_logical(raw_out, ai_snapped, size_name, dry_run):
        return False
    if dry_run:
        print(f"  [dry-run] composite + save: {plate_out.name}")
        return True
    if not composite_and_save(base_snap, ai_snapped, mask_regions, plate_out):
        return False
    return run_check(plate_out)


def fix_r04b_phone(dry_run: bool) -> bool:
    """Finding 4b: R04b phone tutorial content was also wiped.  Same fix."""
    print("\n[Finding 4b] R04b phone — restore tutorial content via minimal mask")

    size_name  = "phone"
    logic_w, logic_h = SIZE_MAP[size_name]  # 794x360

    mask_regions = [
        (45, 2,   750, 44),    # page_title banner
        (5,  310, 130, 360),   # btn_prev (bottom-left)
        (660, 310, 794, 360),  # btn_back (bottom-right)
        (348, 330, 448, 360),  # page_dots
    ]

    ref_png    = REF    / "R04b-how-to-play-p2.phone.png"
    base_snap  = RAW    / "plate_R04b.phone.v3.base.png"
    raw_out    = RAW    / "plate_R04b.phone.v3.raw.png"
    ai_snapped = RAW    / "plate_R04b.phone.v3.snapped.png"
    plate_out  = PLATES / "plate_R04b.phone.png"

    prompt = (
        "This is a pixel art how-to-play page 2 mobile screen. "
        "Remove only the page title text from the top banner strip, the 'PREV' "
        "button caption text at the bottom-left, the 'BACK' or 'DONE' button "
        "caption text at the bottom-right, and the page indicator at the bottom. "
        "Keep the button frames and banner frame intact. "
        "Keep the ENTIRE content area COMPLETELY UNCHANGED: all instructional "
        "icons (star, flame, boss-meter, hearts, bomb), all explanatory body text, "
        "all decorative elements in the content panel. "
        "Match the existing pixel art style, colour palette and layout exactly."
    )

    mask_png = RAW / "mask_R04b_phone_v3.png"
    make_mask((logic_w, logic_h), mask_regions).save(mask_png)
    print(f"  mask: {mask_png.name}  {len(mask_regions)} regions")

    print(f"  snapping reference to palette → base…")
    if not snap_to_logical(ref_png, base_snap, size_name):
        return False

    if not call_edit_api(ref_png, prompt, mask_png, raw_out, dry_run):
        return False
    if not dry_run:
        append_ledger("R04b phone", raw_out)
    if not snap_to_logical(raw_out, ai_snapped, size_name, dry_run):
        return False
    if dry_run:
        print(f"  [dry-run] composite + save: {plate_out.name}")
        return True
    if not composite_and_save(base_snap, ai_snapped, mask_regions, plate_out):
        return False
    return run_check(plate_out)


def fix_r03_desktop(dry_run: bool) -> bool:
    """Finding 5: R03 desktop title panel top border and rivets cropped off canvas.

    Uses the reference as base.  The mask covers ONLY the text interior of the
    title banner — the frame borders (including the top border and rivets that
    were previously cropped) come directly from the reference_snapped, so they
    end up at the correct y-position.
    """
    print("\n[Finding 5] R03 desktop — restore title panel position via minimal mask")

    size_name  = "desktop"
    logic_w, logic_h = SIZE_MAP[size_name]  # 640x360

    # title_banner zone: (183, 5, 457, 41) = w:274, h:36
    # Mask only the TEXT interior, leaving the border pixels (3–4 px) from ref.
    # Also mask the btn_back caption at the bottom.
    mask_regions = [
        (188, 9,  452, 37),    # text interior of the title banner (not the border)
        (12,  313, 120, 354),  # btn_back caption
    ]

    ref_png    = REF    / "R03-mode-select.desktop.png"
    base_snap  = RAW    / "plate_R03.desktop.v3.base.png"
    raw_out    = RAW    / "plate_R03.desktop.v3.raw.png"
    ai_snapped = RAW    / "plate_R03.desktop.v3.snapped.png"
    plate_out  = PLATES / "plate_R03.desktop.png"

    prompt = (
        "This is a pixel art mode selection screen. "
        "Remove only the text from the two masked areas: "
        "(1) the text inside the title panel banner at the top — fill the text "
        "area with the matching panel interior background colour; keep the entire "
        "panel frame, its borders, and all decorative rivets exactly where they "
        "are, unchanged; "
        "(2) the button caption text in the 'BACK' button at the bottom-left — "
        "keep the button frame, remove only the text. "
        "Keep absolutely everything else exactly as-is: both mode selection cards "
        "(with their illustrations, character art and all text inside the cards), "
        "the background, all other decorative elements. "
        "Match the existing pixel art style and colour palette exactly."
    )

    mask_png = RAW / "mask_R03_desktop_v3.png"
    make_mask((logic_w, logic_h), mask_regions).save(mask_png)
    print(f"  mask: {mask_png.name}  {len(mask_regions)} regions")

    print(f"  snapping reference to palette → base…")
    if not snap_to_logical(ref_png, base_snap, size_name):
        return False

    if not call_edit_api(ref_png, prompt, mask_png, raw_out, dry_run):
        return False
    if not dry_run:
        append_ledger("R03 desktop", raw_out)
    if not snap_to_logical(raw_out, ai_snapped, size_name, dry_run):
        return False
    if dry_run:
        print(f"  [dry-run] composite + save: {plate_out.name}")
        return True
    if not composite_and_save(base_snap, ai_snapped, mask_regions, plate_out):
        return False
    return run_check(plate_out)


# ---------------------------------------------------------------------------
# Save prompts for the record
# ---------------------------------------------------------------------------

def save_prompts() -> None:
    """Write all Attempt-3 prompt files to assets/prompts/task-20261129-28/."""
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    # (Prompts are written inside each fix function via call_edit_api; this
    # function also writes the per-screen copies for the permanent record.)
    screens = {
        "prompt_R09_v3_desktop.txt": (
            "Remove the score number, best score number, and level chip from the "
            "top-left corner of this dimmed pixel art pause screen. "
            "Those small HUD chips (showing '001250', 'BEST 004800' and 'LV 1') are "
            "in the transparent mask region at the top-left; replace them with the "
            "continuation of the dimmed restaurant background scene visible immediately "
            "to their right: dark tiled kitchen walls, atmospheric dim lighting, "
            "painted restaurant decor. "
            "Keep every other element exactly as-is: the characters, the wall, the "
            "dim overlay, all decoration. "
            "Match the existing pixel art style, colour palette and atmospheric "
            "lighting exactly."
        ),
        "prompt_R09_v3_phone.txt": (
            "This is a pixel art mobile game pause screen. "
            "Remove every live UI element from the transparent mask regions: "
            "(1) the central ornate pause menu panel with its gold-diamond frame and "
            "five metallic button plaques — fill the entire panel area with the "
            "continuing dimmed restaurant background scene; "
            "(2) the score/level chip in the top-left corner; "
            "(3) the lives/boss-meter/pause-icon chips in the top-right corner; "
            "(4) the circular touch-control buttons at bottom. "
            "Keep the waiter character, all wall decorations, the floor and the dim "
            "overlay UNCHANGED. "
            "Match the existing pixel art style and atmosphere exactly."
        ),
        "prompt_R04b_v3_desktop.txt": (
            "Remove only the page title text from the top banner, the PREV button "
            "caption, the BACK button caption, and the page indicator. "
            "Keep the entire content area unchanged including all instructional icons "
            "and body text. Match pixel art style and palette exactly."
        ),
        "prompt_R04b_v3_phone.txt": (
            "Remove only the page title text, PREV/BACK button captions, and page "
            "indicator. Keep all instructional content icons and body text unchanged. "
            "Match pixel art style exactly."
        ),
        "prompt_R03_v3_desktop.txt": (
            "Remove only the title text from inside the title panel banner and the "
            "BACK button caption. Keep the panel frame, borders, and rivets exactly "
            "in place. Keep both mode selection cards and all other elements. "
            "Match pixel art style exactly."
        ),
    }
    for fname, text in screens.items():
        (PROMPTS_DIR / fname).write_text(text, encoding="utf-8", newline="\n")
    print(f"\n  Prompts written to {PROMPTS_DIR.relative_to(REPO)}/")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true",
                    help="Print what would be done without calling the API or writing files")
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("task-20261129-28 Attempt 3 — fixing 5 round-2 findings")
    print("=" * 60)

    # Finding 3: pure code fix — no API calls
    print("\n[Finding 3] Remove 22 diff_* zone entries from 9 zone files")
    removed = fix_zone_files(args.dry_run)
    print(f"  total diff_* entries removed: {removed}")

    # Save prompt files for the record
    if not args.dry_run:
        save_prompts()

    # Findings 1, 2, 4, 5: image regeneration with hand-composite
    results: dict[str, bool] = {}

    results["R09d"] = fix_r09_desktop(args.dry_run)
    results["R09p"] = fix_r09_phone(args.dry_run)
    results["R04b_d"] = fix_r04b_desktop(args.dry_run)
    results["R04b_p"] = fix_r04b_phone(args.dry_run)
    results["R03d"] = fix_r03_desktop(args.dry_run)

    # Summary
    print("\n" + "=" * 60)
    print("Summary:")
    if args.dry_run:
        print("  (dry-run — no changes made)")
    else:
        for key, ok in results.items():
            status = "OK" if ok else "FAILED"
            print(f"  {key}: {status}")
        print(f"\n  5 API calls × ${COST_PER_CALL:.2f} = ${5 * COST_PER_CALL:.2f} new spend")
        print(f"  Task-28 total: ~$7.25 (prev $6.00 + $1.25 new)")
        print(f"  Project total: ~$45.96 (prev $44.71 + $1.25 new)")

    if args.dry_run:
        return 0
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
