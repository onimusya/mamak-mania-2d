#!/usr/bin/env python3
"""Run the nine automated asset checks of DESIGN.md section 15.3.

Usage:
  python scripts/assets/check.py                     # every sheet under assets/sprites, backgrounds, ui, reference
  python scripts/assets/check.py assets/sprites/characters/ali_run.png
  python scripts/assets/check.py some/folder --json report.json
  python scripts/assets/check.py my_sheet.png --kind character --logical 640x360

Checks (per sheet, skipped as n/a when they do not apply to its kind):
  1 alpha is 0 or 255          4 feet baseline on one row   7 colours per frame within the limit
  2 colours in master palette  5 height varies <= 2 px      8 >= 90% of edge pixels are outline/darkest shade
  3 size = frame size x count  6 no 1 px islands            9 reference screens are true pixel art at scale 1
Kind comes from the name (item_, hazard_, vfx_, icon_, ui_, logo_, bg_, a `characters` folder, or
*.desktop/.phone/.portrait.png for reference screens); pass --kind for anything else.
Files starting with `_`, `@3x` previews and the `_preview` and `_raw` folders are skipped.
Exit code 1 if any sheet fails a check or cannot be read, else 0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pixelart import meta as metamod  # noqa: E402
from pixelart.checks import check_sheet, format_report  # noqa: E402
from pixelart.palette import REPO_ROOT, Palette  # noqa: E402

DEFAULT_DIRS = ("sprites", "backgrounds", "ui", "reference")
SKIP_DIRS = {"_preview", "_raw", "node_modules"}


def collect(paths: list[Path]) -> list[Path]:
    found: list[Path] = []
    for p in paths:
        if p.is_dir():
            for f in sorted(p.rglob("*.png")):
                if SKIP_DIRS & set(f.relative_to(p).parts[:-1]):
                    continue
                if f.name.startswith("_") or "@" in f.name:
                    continue
                found.append(f)
        elif p.exists():
            found.append(p)
        else:
            raise FileNotFoundError(f"no such file or folder: {p}")
    return found


def parse_size(value: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)x(\d+)", value)
    if m is None:
        raise argparse.ArgumentTypeError(f"size must be WxH, got '{value}'")
    return int(m.group(1)), int(m.group(2))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", type=Path, help="PNG files or folders (default: the asset folders)")
    ap.add_argument("--kind", choices=metamod.KINDS, help="asset kind when the name does not say")
    ap.add_argument("--logical", type=parse_size, help="logical size WxH for reference screens (default from the name)")
    ap.add_argument("--json", type=Path, help="also write the full report as JSON")
    ap.add_argument("--design", type=Path, help="DESIGN.md holding the master palette (default docs/DESIGN.md)")
    ap.add_argument("--quiet", action="store_true", help="print only failing sheets and the summary")
    args = ap.parse_args(argv)

    paths = args.paths or [REPO_ROOT / "assets" / d for d in DEFAULT_DIRS if (REPO_ROOT / "assets" / d).is_dir()]
    try:
        files = collect(paths)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    palette = Palette(args.design)
    reports = [check_sheet(f, args.kind, args.logical, palette) for f in files]
    for r in reports:
        if not (args.quiet and r.ok):
            print(format_report(r))
    failed = [r for r in reports if not r.ok]
    summary = {"sheets": len(reports), "passed": len(reports) - len(failed), "failed": len(failed)}
    print(f"{summary['passed']}/{summary['sheets']} sheets passed" + ("" if reports else " (nothing to check)"))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({**summary, "sheets": [r.as_dict() for r in reports]}, indent=2) + "\n",
                             encoding="utf-8", newline="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
