#!/usr/bin/env python3
"""Fix the task-28 ledger entries: remove duplicates, add missing calls."""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ledger = REPO / "assets" / "ledger.csv"
raw = REPO / "assets" / "_raw" / "task-20261129-28"

lines = ledger.read_text(encoding="utf-8").splitlines()

# Remove all existing task-28 entries (they have duplicates and gaps)
non28 = [l for l in lines if "task-20261129-28" not in l]
print(f"Kept {len(non28)} non-task-28 lines from {len(lines)} total")

total_pre = sum(
    float(l.split(",")[6])
    for l in non28
    if len(l.split(",")) >= 7
    and l.split(",")[6].replace(".", "").replace("-", "").isdigit()
)
print(f"Pre-task-28 total: ${total_pre:.2f}")

today = "2026-11-29"
price_note = (
    "https://platform.openai.com/docs/models/gpt-image-2 "
    "(1536x1024 or 1024x1536 high quality approx $0.25 per call, verified 2026-11-29)"
)

entries = []

# Research entries
research = [
    ("R02-title.desktop.A.png",  "R02 desktop research Approach A prompt-only"),
    ("R02-title.desktop.B.png",  "R02 desktop research Approach B mask edit"),
    ("R10-results.desktop.A.png","R10 desktop research Approach A prompt-only"),
]
for fname, note in research:
    p = raw / fname
    if p.exists():
        entries.append(",".join([
            today, "task-20261129-28", "openai", "gpt-image-2", "image", "1", "0.25",
            f'"{price_note}"', str(p), f'"{note}"'
        ]))

# Production entries
production = [
    ("plate_R01.desktop.raw.png",  "R01 desktop"),
    ("plate_R01.phone.raw.png",    "R01 phone"),
    ("plate_R02.desktop.raw.png",  "R02 desktop"),
    ("plate_R02.phone.raw.png",    "R02 phone"),
    ("plate_R03.desktop.raw.png",  "R03 desktop"),
    ("plate_R03.phone.raw.png",    "R03 phone"),
    ("plate_R04.desktop.raw.png",  "R04 desktop"),
    ("plate_R04.phone.raw.png",    "R04 phone"),
    ("plate_R04b.desktop.raw.png", "R04b desktop"),
    ("plate_R04b.phone.raw.png",   "R04b phone"),
    ("plate_R09.desktop.raw.png",  "R09 desktop"),
    ("plate_R09.phone.raw.png",    "R09 phone"),
    ("plate_R10.desktop.raw.png",  "R10 desktop"),
    ("plate_R10.phone.raw.png",    "R10 phone"),
    ("plate_R11.desktop.raw.png",  "R11 desktop"),
    ("plate_R11.phone.raw.png",    "R11 phone"),
    ("plate_R12.desktop.raw.png",  "R12 desktop"),
    ("plate_R12.phone.raw.png",    "R12 phone"),
    ("plate_R13.portrait.raw.png", "R13 portrait"),
]
for fname, note in production:
    p = raw / fname
    if p.exists():
        entries.append(",".join([
            today, "task-20261129-28", "openai", "gpt-image-2", "image", "1", "0.25",
            f'"{price_note}"', str(p), f'"{note} clean-plate edit Approach A"'
        ]))

task28_total = len(entries) * 0.25
grand_total = total_pre + task28_total
print(f"Task-28 entries added: {len(entries)}, cost: ${task28_total:.2f}")
print(f"Grand total: ${grand_total:.2f}")

all_lines = non28 + entries
ledger.write_text("\n".join(all_lines) + "\n", encoding="utf-8", newline="\n")
print("Ledger updated.")
