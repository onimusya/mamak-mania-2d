#!/usr/bin/env python3
"""Batch-generate clean plates for task-20261129-28.

Runs task28_plate_edit.mjs for each of the 19 plates, then
runs snap-reference.py to produce the final palette-locked PNG.

Usage:
  python scripts/assets/task28_batch_plates.py
      [--only R01,R02,...]    # comma list of screen IDs to process
      [--quality high]        # default: high
      [--dry-run]             # print commands without calling API

Outputs:
  assets/_raw/task-20261129-28/   raw AI outputs (git-ignored)
  assets/backgrounds/plates/      final palette-locked plates

Logs costs to assets/ledger.csv after each call.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "assets" / "_raw" / "task-20261129-28"
PLATES = REPO / "assets" / "backgrounds" / "plates"
REF = REPO / "assets" / "reference"
PROMPTS = REPO / "assets" / "prompts" / "task-20261129-28"
LEDGER = REPO / "assets" / "ledger.csv"

# (screen_id, size_name, ref_name, output_size, api_size)
PLATES_LIST = [
    ("R01", "desktop", "R01-preloader.desktop.png", "desktop", "1536x1024"),
    ("R01", "phone",   "R01-preloader.phone.png",   "phone",   "1536x1024"),
    ("R02", "desktop", "R02-title.desktop.png",      "desktop", "1536x1024"),
    ("R02", "phone",   "R02-title.phone.png",         "phone",  "1536x1024"),
    ("R03", "desktop", "R03-mode-select.desktop.png", "desktop","1536x1024"),
    ("R03", "phone",   "R03-mode-select.phone.png",   "phone",  "1536x1024"),
    ("R04", "desktop", "R04-how-to-play.desktop.png", "desktop","1536x1024"),
    ("R04", "phone",   "R04-how-to-play.phone.png",   "phone",  "1536x1024"),
    ("R04b","desktop", "R04b-how-to-play-p2.desktop.png","desktop","1536x1024"),
    ("R04b","phone",   "R04b-how-to-play-p2.phone.png","phone", "1536x1024"),
    ("R09", "desktop", "R09-pause.desktop.png",       "desktop","1536x1024"),
    ("R09", "phone",   "R09-pause.phone.png",          "phone", "1536x1024"),
    ("R10", "desktop", "R10-results.desktop.png",      "desktop","1536x1024"),
    ("R10", "phone",   "R10-results.phone.png",         "phone", "1536x1024"),
    ("R11", "desktop", "R11-high-scores.desktop.png",  "desktop","1536x1024"),
    ("R11", "phone",   "R11-high-scores.phone.png",    "phone",  "1536x1024"),
    ("R12", "desktop", "R12-settings.desktop.png",     "desktop","1536x1024"),
    ("R12", "phone",   "R12-settings.phone.png",        "phone", "1536x1024"),
    ("R13", "portrait","R13-rotate-prompt.portrait.png","portrait","1024x1536"),
]

# Cost per call: gpt-image-2 high quality 1536x1024 ~$0.25, 1024x1536 ~$0.25 (same token count)
COST_PER_CALL = 0.25

PROMPTS_TEXT: dict[str, str] = {
    "R01": (
        "Remove all baked-in UI text from this pixel art game screen: the progress bar label, "
        "the 'Tap to start' or 'Click to start' text, and any percentage numbers. "
        "Keep the roti flipping animation, the night sky, atmospheric elements, and the progress bar frame empty. "
        "Fill removed text with surrounding painted content matching the pixel art style and warm palette. "
        "Do not add any new text or UI elements."
    ),
    "R02": (
        "Remove every baked-in UI text element from this pixel art game screen: the 'MAMAK MANIA' game logo text at the top, "
        "all button face labels (Play, How to play, High scores, Settings), and the small best-score chip text in the corner. "
        "Keep the entire painted scene: the mamak restaurant storefront exterior at night, the building signboard "
        "'RESTORAN MAMAK MANIA 24 JAM' (this is a physical building sign, keep it), string lights, outdoor tables, "
        "the kapchai motorbike, night sky with stars and crescent moon, the waiter Ali and the mamak chef characters, "
        "all decorative panel frames and button frames. Leave button frames empty. "
        "Fill removed areas with surrounding painted content. Do not add any new text or UI."
    ),
    "R03": (
        "Remove all baked-in text from this pixel art mode selection screen: the card titles ('Restoran Mamak', 'Pasar Malam'), "
        "best-score numbers, the lock icon label, the unlock condition description text, and all button labels. "
        "Keep the two painted mode artwork cards, characters, decorative frames, and atmospheric elements. "
        "Leave card frames and button frames empty. Fill with surrounding painted content. "
        "Do not add any new text or UI elements."
    ),
    "R04": (
        "Remove all baked-in text, labels and instruction content from this pixel art how-to-play screen (page 1): "
        "the page title, all table rows with food names and point values, control diagrams labels, "
        "the Back and Next button labels, and the page indicator text '1/2'. "
        "Keep the decorative panel frames, painted restaurant scene in the background, any character illustrations, "
        "and table structure frames. Leave all text areas blank. "
        "Fill removed areas with the panel background texture. Do not add any new text."
    ),
    "R04b": (
        "Remove all baked-in text from this pixel art how-to-play screen (page 2): "
        "the page title, all rule descriptions for combo, perfect, meter and lives, "
        "the Prev and Back button labels, and the page indicator '2/2'. "
        "Keep the decorative panel frames, painted scene, character illustrations, and frame structures. "
        "Leave all text areas blank, fill with panel background texture. Do not add any new text."
    ),
    "R09": (
        "Remove all baked-in text from this pixel art pause screen: "
        "the panel title ('PAUSED' or similar), the Resume button label, Restart button label, "
        "Settings button label, and Quit to title button label. "
        "Keep the dimmed restaurant gameplay scene in the background, the ornate songket panel frame, "
        "and all decorative elements. Leave the button faces blank within their frames. "
        "Do not add any new text or UI elements."
    ),
    "R10": (
        "Remove all baked-in text from this pixel art results screen: "
        "the receipt header text, all receipt line items (food names, quantities, point values), "
        "the total score number, any 'NEW BEST' stamp or badge text, and the Retry and Menu button labels. "
        "Keep the entire painted scene: the restaurant atmosphere, the receipt panel decorative torn-paper frame "
        "(leave the interior blank and cream-coloured), the waiter Ali character, all atmospheric elements. "
        "Leave button frames empty. Fill removed areas with blank panel or scene content. "
        "Do not add any new text or UI elements."
    ),
    "R11": (
        "Remove all baked-in text from this pixel art high scores screen: "
        "the screen title, the Mamak/Pasar Malam tab labels, all score table rows "
        "(rank numbers, initials, scores, combo counts, dates), and the Back button label. "
        "Keep the decorative panel frames, background scene, and table structure frames. "
        "Leave all text areas blank. Do not add any new text or numbers."
    ),
    "R12": (
        "Remove all baked-in text from this pixel art settings screen: "
        "the screen title, all setting row labels (Music, SFX, Voice, Screen Shake, Reduce Motion, Haptics, Button Size), "
        "the Reset Data button text, the Back button label, and any toggle/slider value text. "
        "Keep the decorative panel frames, painted scene, slider track frames, and toggle frames. "
        "Leave all text areas and control value areas blank. Do not add any new text."
    ),
    "R13": (
        "Remove all baked-in text from this pixel art rotate-prompt screen: "
        "the 'Rotate your phone to play' instruction text and the 'Pusing sikit!' Malaysian caption. "
        "Keep the rotating phone animation illustration, the Ali character illustration, "
        "and all decorative elements. Leave the text areas blank. Do not add any new text."
    ),
}


def prompt_file(screen_id: str) -> Path:
    p = PROMPTS / f"prompt_A_{screen_id}.txt"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(PROMPTS_TEXT[screen_id], encoding="utf-8", newline="\n")
    return p


def run_edit(screen_id: str, size_name: str, ref_name: str, api_size: str, quality: str, dry_run: bool) -> dict | None:
    ref_path = REF / ref_name
    if not ref_path.exists():
        print(f"  SKIP: reference not found: {ref_path}")
        return None

    raw_out = RAW / f"plate_{screen_id}.{size_name}.raw.png"
    prompt_path = prompt_file(screen_id)

    cmd = [
        "node",
        str(REPO / "scripts" / "assets" / "task28_plate_edit.mjs"),
        str(ref_path),
        str(prompt_path),
        str(raw_out),
        "--size", api_size,
        "--quality", quality,
    ]

    if dry_run:
        print(f"  [dry-run] {' '.join(cmd)}")
        return {"ok": True, "dryRun": True}

    if raw_out.exists():
        print(f"  already exists: {raw_out.name}, skipping API call")
        return {"ok": True, "skipped": True}

    print(f"  calling API (size={api_size}, quality={quality})...", flush=True)
    t0 = time.time()
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    elapsed = time.time() - t0

    stdout = result.stdout.strip()
    stderr = result.stderr.strip()

    if result.returncode != 0 or not stdout:
        print(f"  FAILED (exit={result.returncode}): {stderr[:200]}")
        return {"ok": False, "error": stderr[:200]}

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        print(f"  FAILED (bad JSON): {stdout[:200]}")
        return {"ok": False, "error": "bad JSON response"}

    if not data.get("ok"):
        print(f"  FAILED: {data.get('error', 'unknown')}")
        return data

    print(f"  done in {elapsed:.0f}s, raw: {raw_out.stat().st_size:,} bytes")
    return data


def run_snap(screen_id: str, size_name: str) -> bool:
    raw_out = RAW / f"plate_{screen_id}.{size_name}.raw.png"
    plate_out = PLATES / f"plate_{screen_id}.{size_name}.png"

    if not raw_out.exists():
        print(f"  SNAP SKIP: raw not found: {raw_out.name}")
        return False

    if plate_out.exists():
        print(f"  already snapped: {plate_out.name}")
        return True

    cmd = [
        "python",
        str(REPO / "scripts" / "assets" / "snap-reference.py"),
        str(raw_out),
        str(plate_out),
        "--size", size_name,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    if result.returncode != 0:
        print(f"  SNAP FAILED: {result.stderr[:200]}")
        return False

    try:
        data = json.loads(result.stdout)
        print(f"  snapped: {plate_out.name} ({plate_out.stat().st_size:,} bytes, {data.get('coloursUsed',0)} colours)")
    except Exception:
        print(f"  snapped: {plate_out.name} ({plate_out.stat().st_size:,} bytes)")
    return True


def append_ledger(screen_id: str, size_name: str, quality: str, cost: float, raw_path: str, note: str) -> None:
    from datetime import date
    row = (
        f"{date.today().isoformat()},"
        f"task-20261129-28,"
        f"openai,"
        f"gpt-image-2,"
        f"image,1,{cost:.2f},"
        f'"https://platform.openai.com/docs/models/gpt-image-2 (1536x1024 or 1024x1536 high quality ~$0.25 per call, rechecked 2026-11-29)",'
        f"{raw_path},"
        f'"plate {screen_id} {size_name}, clean-plate edit, {note}"'
    )
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(row + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="", help="comma-separated screen IDs to process (default: all)")
    ap.add_argument("--quality", default="high", help="edit quality (default: high)")
    ap.add_argument("--dry-run", action="store_true", help="print commands without calling API")
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else set()

    RAW.mkdir(parents=True, exist_ok=True)
    PLATES.mkdir(parents=True, exist_ok=True)

    total_cost = 0.0
    success = 0
    fail = 0

    for screen_id, size_name, ref_name, output_size, api_size in PLATES_LIST:
        if only and screen_id not in only:
            continue

        plate_name = f"plate_{screen_id}.{size_name}.png"
        print(f"\n[{screen_id} {size_name}] -> {plate_name}")

        result = run_edit(screen_id, size_name, ref_name, api_size, args.quality, args.dry_run)
        if result is None:
            fail += 1
            continue

        if not args.dry_run and not result.get("skipped"):
            if result.get("ok"):
                cost = COST_PER_CALL
                total_cost += cost
                raw_path = str(RAW / f"plate_{screen_id}.{size_name}.raw.png")
                append_ledger(screen_id, size_name, args.quality, cost, raw_path, f"Approach A prompt-only")

        if not args.dry_run:
            if not run_snap(screen_id, size_name):
                fail += 1
                continue
            success += 1
        else:
            success += 1

    print(f"\nDone: {success} plates processed, {fail} failed, estimated cost: ${total_cost:.2f}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
