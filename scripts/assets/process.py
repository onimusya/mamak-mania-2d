#!/usr/bin/env python3
"""Turn an AI-generated image into a game-ready, palette-locked sheet (DESIGN.md section 15, task 05).

Usage:
  python scripts/assets/process.py INPUT --name ali_run --frames 4 --frame-size 48x64 --fps 14 \
      --out-dir assets/sprites/characters
  python scripts/assets/process.py raw_item.png --name item_roti_canai --frame-size 24x24 --out-dir assets/sprites/items
  python scripts/assets/process.py raw_wall.png --name bg_mamak_wall --kind background --frame-size 864x360 \
      --out-dir assets/backgrounds
  python scripts/assets/process.py raw_panel.png --name ui_panel_songket --frame-size 96x64 --fit exact --margin 0 \
      --out-dir assets/ui

The kind comes from the name (item_, hazard_, vfx_, icon_, ui_, logo_, bg_, or a `characters` folder) unless
--kind is given. Sprites are generated on a flat key colour (default: the most common border colour; the
prompts in assets/prompts use magenta). Outputs `<out-dir>/<name>.png` and `<name>.json`; the JSON follows
DESIGN.md section 15.2. Never overwrites unless --overwrite. Exit code 1 on a usage or input problem.
Needs Python 3.10+, Pillow, numpy and scipy (scripts/assets/requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pixelart import meta as metamod  # noqa: E402
from pixelart.palette import Palette  # noqa: E402
from pixelart.pipeline import Options, PipelineError, process_image, write_result  # noqa: E402


def parse_size(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)x(\d+)", value)
    if match is None:
        raise argparse.ArgumentTypeError(f"size must be WxH, got '{value}'")
    return int(match.group(1)), int(match.group(2))


def parse_ints(value: str) -> list[int]:
    return [int(v) for v in value.split(",") if v.strip() != ""]


def parse_bool(value: str) -> bool:
    if value.lower() in ("true", "yes", "1", "on"):
        return True
    if value.lower() in ("false", "no", "0", "off"):
        return False
    raise argparse.ArgumentTypeError(f"expected true or false, got '{value}'")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="generated image (PNG, JPEG or WebP)")
    ap.add_argument("--name", required=True, help="output name, snake_case (DESIGN 15.1), e.g. ali_run")
    ap.add_argument("--frame-size", type=parse_size, required=True, help="frame size WxH, e.g. 48x64 (canvas size for backgrounds)")
    ap.add_argument("--out-dir", type=Path, required=True, help="folder for the PNG and JSON")
    ap.add_argument("--kind", choices=[k for k in metamod.KINDS if k != "reference"], help="asset kind (default: from the name)")
    ap.add_argument("--frames", type=int, default=1, help="frames in the horizontal strip (default 1)")
    ap.add_argument("--fps", type=float, default=12, help="playback speed written to the JSON (default 12)")
    ap.add_argument("--loop", type=parse_bool, default=True, help="loop flag for the JSON (default true)")
    ap.add_argument("--squash", type=parse_ints, default=[], help="comma list of frame indices allowed to change height (squashFrames)")
    ap.add_argument("--key", default="auto", help="background key: auto (border colour), magenta, #RRGGBB, R,G,B (default auto)")
    ap.add_argument("--key-holes", action="store_true", help="also clear enclosed key-coloured gaps (between an arm, the tray and the head)")
    ap.add_argument("--key-tol", type=float, default=0.12, help="OKLab distance counted as background (default 0.12)")
    ap.add_argument("--key-enclosed", type=int, default=0, metavar="PX", help="also clear key-coloured pockets of at most PX source pixels that do not touch the border, for gaps between letters (default 0 = off)")
    ap.add_argument("--margin", type=int, default=1, help="transparent margin above and below the content in px (default 1)")
    ap.add_argument("--margin-x", type=int, help="left and right margin in px (default 0 for characters, else --margin)")
    ap.add_argument("--content-size", type=parse_size, help="box the content must fit in, WxH (e.g. 48x56 so Ali's tray top sits near y = 8)")
    ap.add_argument("--fit", choices=("contain", "exact"), default="contain", help="contain keeps the aspect; exact fills the frame (panels)")
    ap.add_argument("--align", choices=("bottom", "centre"), help="bottom (feet on one row) or centre; default bottom for characters")
    ap.add_argument("--scale", type=float, help="native pixels per output pixel; default fits the biggest frame")
    ap.add_argument("--no-outline", action="store_true", help="skip the 1 px outline pass")
    ap.add_argument("--ground", type=parse_bool, help="write `ground` into the JSON (feet baseline applies); default from the name")
    ap.add_argument("--normalize-height", type=parse_bool, help="equalise silhouette heights across frames (default on for ground characters)")
    ap.add_argument("--max-colours", type=int, help="per-frame colour limit (default from the kind, DESIGN section 3)")
    ap.add_argument("--report", type=Path, help="also write the process report JSON here")
    ap.add_argument("--design", type=Path, help="DESIGN.md holding the master palette (default docs/DESIGN.md)")
    ap.add_argument("--overwrite", action="store_true", help="replace existing outputs")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    kind = args.kind or metamod.infer_kind(Path(args.name + ".png"))
    if kind is None or kind == "reference":
        ap.error("cannot tell the asset kind from the name; pass --kind")
    if args.frames < 1:
        ap.error("--frames must be at least 1")
    if not math.isfinite(args.fps) or args.fps <= 0:
        ap.error("--fps must be a positive number")
    if min(args.frame_size) < 1:
        ap.error("--frame-size must be positive in both directions")
    if args.content_size is not None and min(args.content_size) < 1:
        ap.error("--content-size must be positive in both directions")
    if args.margin < 0 or (args.margin_x is not None and args.margin_x < 0):
        ap.error("--margin and --margin-x must not be negative")
    if args.scale is not None and (not math.isfinite(args.scale) or args.scale <= 0):
        ap.error("--scale must be a positive number")
    if not math.isfinite(args.key_tol) or args.key_tol < 0:
        ap.error("--key-tol must not be negative")
    if args.max_colours is not None and args.max_colours < 1:
        ap.error("--max-colours must be at least 1")
    if any(i < 0 or i >= args.frames for i in args.squash):
        ap.error("--squash has an index outside 0..frames-1")
    outputs = [args.out_dir / f"{args.name}.png", args.out_dir / f"{args.name}.json"]
    existing = [str(p) for p in outputs if p.exists()]
    if existing and not args.overwrite:
        ap.error(f"output exists (use --overwrite to replace): {', '.join(existing)}")
    opts = Options(
        name=args.name, kind=kind, frame_size=args.frame_size, frames=args.frames, fps=args.fps, loop=args.loop,
        key=args.key, key_tol=args.key_tol, key_enclosed=args.key_enclosed, key_holes=args.key_holes, margin=args.margin, margin_x=args.margin_x, content_size=args.content_size, fit=args.fit, align=args.align, scale=args.scale,
        outline=not args.no_outline, ground=args.ground, normalize_height=args.normalize_height,
        squash=args.squash, max_colours=args.max_colours,
    )
    try:
        palette = Palette(args.design)
        with Image.open(args.input) as image:
            rgb = np.asarray(image.convert("RGB"))
        result = process_image(rgb, opts, palette)
    except (PipelineError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    png, js = write_result(result, args.out_dir, args.name)
    report = {"ok": True, "input": str(args.input), "png": str(png), "json": str(js), **result.report}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
