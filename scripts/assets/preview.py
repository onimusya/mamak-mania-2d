#!/usr/bin/env python3
"""Animated GIF previews and a contact sheet for critics (task 05).

Usage:
  python scripts/assets/preview.py                          # every sheet under assets/sprites, backgrounds, ui
  python scripts/assets/preview.py assets/sprites/characters --out-dir assets/sprites/_preview
  python scripts/assets/preview.py ali_run.png --scale 6 --bg checker
  python scripts/assets/preview.py --verify                 # only check existing GIFs against the JSON fps

Writes one `<name>.gif` per sheet with 2 or more frames (4x nearest-neighbour, delays derived from the
JSON `fps`, looping when `loop` is true) and `_contact-sheet.png` listing every sheet's frames. After
writing, each GIF is re-read and its loop length compared with frames * 1000 / fps; exit code 1 on a
mismatch or an unreadable sheet. GIF delays are whole hundredths of a second, so per-frame delays alternate
(for example 60/70 ms at 16 fps) to keep the loop exactly on the JSON speed.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check import collect  # noqa: E402
from pixelart import meta as metamod  # noqa: E402
from pixelart.palette import REPO_ROOT  # noqa: E402
from pixelart.preview import DEFAULT_BG, contact_sheet, verify_gif, write_gif  # noqa: E402

DEFAULT_DIRS = ("sprites", "backgrounds", "ui")


def parse_bg(value: str):
    if value == "checker":
        return None
    m = re.fullmatch(r"#?([0-9A-Fa-f]{6})", value)
    if m is None:
        raise argparse.ArgumentTypeError("bg must be 'checker' or #RRGGBB")
    h = m.group(1)
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", type=Path, help="PNG sheets or folders (default: the asset folders)")
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "assets" / "sprites" / "_preview", help="where GIFs and the contact sheet go")
    ap.add_argument("--scale", type=int, default=4, help="GIF zoom, whole number (default 4)")
    ap.add_argument("--bg", type=parse_bg, default=DEFAULT_BG, help="GIF background: #RRGGBB or checker (default night-3)")
    ap.add_argument("--no-contact-sheet", action="store_true", help="skip _contact-sheet.png")
    ap.add_argument("--verify", action="store_true", help="only verify existing GIFs against the JSON, write nothing")
    args = ap.parse_args(argv)

    paths = args.paths or [REPO_ROOT / "assets" / d for d in DEFAULT_DIRS if (REPO_ROOT / "assets" / d).is_dir()]
    try:
        sheets = [p for p in collect(paths) if metamod.infer_kind(p) not in (None, "reference")]
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    failed = 0
    animated = []
    for png in sheets:
        meta = metamod.read_meta(png)
        if meta is None or metamod.validate_meta(meta) or meta["frames"] < 2:
            continue
        animated.append(png)
        try:
            if not args.verify:
                gif = write_gif(png, args.out_dir, args.scale, args.bg)
            else:
                gif = args.out_dir / f"{png.stem}.gif"
            ok, text = verify_gif(png, gif)
        except (ValueError, OSError) as exc:
            ok, text = False, f"{png.name}: {exc}"
        failed += 0 if ok else 1
        print(("ok    " if ok else "FAIL  ") + text)
    if not args.verify and sheets and not args.no_contact_sheet:
        out = contact_sheet(sheets, args.out_dir / "_contact-sheet.png")
        print(f"contact sheet: {out}")
    print(f"{len(animated) - failed}/{len(animated)} previews play at the JSON fps; {len(sheets)} sheets listed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
