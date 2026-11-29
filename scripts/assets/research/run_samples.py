#!/usr/bin/env python3
"""Run the 4 pipeline samples through process, check and preview, and write before/after images.

Usage:
  python scripts/assets/research/run_samples.py --raw assets/_raw/task-20261129-05 \
      --out progress/evidence/task-20261129-05/samples

Writes under --out: sprites/characters/ali_run.*, sprites/items/item_roti_canai.*, backgrounds/bg_mamak_strip.png,
ui/ui_panel_songket.*, process reports, check-report.json and check-report.txt, previews in sprites/_preview/,
and before-after-<sample>.png (raw image downscaled | processed enlarged). Exit code 1 if any step fails.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent
PY = sys.executable

# (raw file, process arguments, output sub-folder, name)
SAMPLES = [
    ("sample-character-strip.png", ["--kind", "character", "--frames", "4", "--frame-size", "48x64", "--content-size", "48x56",
                                    "--fps", "14", "--key", "magenta"], "sprites/characters", "ali_run"),
    ("sample-item.png", ["--frame-size", "24x24", "--key", "magenta"], "sprites/items", "item_roti_canai"),
    ("sample-background-strip.png", ["--kind", "background", "--frame-size", "864x360"], "backgrounds", "bg_mamak_strip"),
    ("sample-ui-panel.png", ["--frame-size", "96x64", "--fit", "exact", "--margin", "0", "--key", "magenta"], "ui", "ui_panel_songket"),
]


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([PY, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def before_after(raw: Path, processed: Path, out: Path, height: int = 384) -> None:
    left = Image.open(raw).convert("RGB")
    left = left.resize((max(1, round(left.width * height / left.height)), height), Image.Resampling.LANCZOS)
    right = Image.open(processed).convert("RGBA")
    zoom = max(1, height // right.height)
    right = right.resize((right.width * zoom, right.height * zoom), Image.Resampling.NEAREST)
    backdrop = Image.new("RGBA", right.size, (58, 63, 115, 255))
    backdrop.alpha_composite(right)
    sheet = Image.new("RGB", (left.width + 8 + backdrop.width, max(left.height, backdrop.height)), (255, 255, 255))
    sheet.paste(left, (0, 0))
    sheet.paste(backdrop.convert("RGB"), (left.width + 8, 0))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    status = 0
    for raw_name, extra, folder, name in SAMPLES:
        proc = run([str(ASSETS / "process.py"), str(args.raw / raw_name), "--name", name, "--out-dir", str(args.out / folder),
                    "--report", str(args.out / "reports" / f"{name}.process.json"), "--overwrite", *extra])
        print(f"process {name}: {'ok' if proc.returncode == 0 else 'FAILED ' + proc.stderr.strip()}")
        if proc.returncode != 0:
            status = 1
            continue
        before_after(args.raw / raw_name, args.out / folder / f"{name}.png", args.out / f"before-after-{name}.png")
    check = run([str(ASSETS / "check.py"), str(args.out / "sprites"), str(args.out / "backgrounds"), str(args.out / "ui"),
                 "--json", str(args.out / "check-report.json")])
    (args.out / "check-report.txt").write_text(check.stdout, encoding="utf-8", newline="\n")
    print(check.stdout, end="")
    status |= 0 if check.returncode == 0 else 1
    preview = run([str(ASSETS / "preview.py"), str(args.out / "sprites"), str(args.out / "backgrounds"), str(args.out / "ui"),
                   "--out-dir", str(args.out / "sprites" / "_preview")])
    (args.out / "preview-report.txt").write_text(preview.stdout, encoding="utf-8", newline="\n")
    print(preview.stdout, end="")
    status |= 0 if preview.returncode == 0 else 1
    print(json.dumps({"exit": status}))
    return status


if __name__ == "__main__":
    sys.exit(main())
