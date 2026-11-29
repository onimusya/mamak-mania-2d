#!/usr/bin/env python3
"""One animation chunk (at most 4 frames) of a character sheet: build the pose board, call `image edit`, log it,
cut the cells. Method: docs/research/sprite-consistency.md. Reused by tasks 06, 07 and 08.
Usage:
  python scripts/assets/char_chunk.py --spec <raw>/specs/ali_idle.json --take 1 [--dry-run] [--no-generate]
Spec JSON:
  {"task": "task-20261129-06", "cap": 14, "chunk": "idle", "frame_size": "48x64", "k": 8,
   "tiles": ["anchor/stand_crop.png", ...],          # at most 4 reference tiles, relative to --raw
   "character": "text: who he is and the costume lock",
   "poses": ["frame 1 pose line", ...],              # one line per frame, in order
   "extra": "optional extra instruction (for example what failed in the last take)",
   "joints": "optional guides.json for stick-figure guides"}
Outputs under --raw (default: the main checkout's assets/_raw/<task>): boards/<chunk>.take<N>.png (+ .layout.json),
<chunk>.take<N>.png (raw edit), <chunk>.take<N>.cells.png (strip of the cells, 384x512 each for Ali).
With --no-generate the existing raw edit is only cut (use after a call whose log line was lost).
Needs Pillow; the CLI path can be overridden with MEDIA_GEN_CLI (see gen_log.py).
"""
from __future__ import annotations
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_log  # noqa: E402
import pose_board  # noqa: E402
from PIL import Image  # noqa: E402

STYLE = (
    "Art style: polished, cosy indie-game pixel art with a distinct Malaysian identity, exactly the style of the "
    "reference tiles. A small game graphic enlarged with nearest-neighbour scaling: every art pixel is a crisp square "
    "block of the same size (about 8 px). No anti-aliasing, no blur, no smooth gradients, no noise texture, no "
    "painterly texture, no 3D rendering. Warm saturated colours; 1-pixel dark brown or dark navy outlines, never pure "
    "black; 3 to 4 shading tones per material, light from the top-left; chunky rounded shapes; flat areas stay clean. "
    "No text, no letters, no numbers, no watermark."
)


def build_prompt(spec: dict, n: int) -> str:
    cells = ", ".join(f"FRAME {i + 1}" for i in range(n))
    lines = "\n".join(f"FRAME {i + 1}: {p}" for i, p in enumerate(spec["poses"]))
    parts = [
        "This image is a pose board. The top band holds four reference tiles of one game character (the approved "
        "model sheet: full body standing at large size, the same standing pose at game size, a running pose, and the "
        "face). Keep the top band exactly unchanged.",
        f"Below it is a dark header row and {n} empty grid cell(s) with a white outline, labelled {cells}. Draw the "
        "character in each cell, replacing the cell content with the character on a perfectly flat solid magenta "
        "(#FF00FF) background. The character is the same person as in the reference tiles in every cell: same face, "
        "same hair, same body proportions, same colours, same costume, same drawing style and the same pixel size. "
        "Draw him facing right. Every cell is its own picture: the figure stays inside its cell, about 85% of the cell "
        "height when standing upright, with the feet of the standing and ground frames on the same horizontal line near "
        "the bottom of the cell (about 16 px above the cell's bottom edge). Do not draw a floor, ground line, shadow, "
        "cell border, number or label inside the cells. Leave unused cells flat magenta.",
        spec["character"],
        "Pose of each frame:\n" + lines,
    ]
    if spec.get("extra"):
        parts.append(spec["extra"])
    parts.append(STYLE)
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--take", type=int, required=True)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--dry-run", action="store_true", help="build board and prompt only")
    ap.add_argument("--no-generate", action="store_true", help="only cut the cells of an existing raw edit")
    ap.add_argument("--cost", type=Decimal, default=Decimal("0.23"))
    a = ap.parse_args(argv)
    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    task, chunk = spec["task"], spec["chunk"]
    raw = a.raw or gen_log.main_checkout(gen_log.ROOT) / "assets" / "_raw" / task
    n = len(spec["poses"])
    fw, fh = (int(v) for v in spec.get("frame_size", "48x64").split("x"))
    joints = None
    if spec.get("joints"):
        joints = json.loads((raw / spec["joints"]).read_text(encoding="utf-8"))
    cid = f"{chunk}.take{a.take}"
    board_path = raw / "boards" / f"{cid}.png"
    board_path.parent.mkdir(parents=True, exist_ok=True)
    img, layout = pose_board.make_board([raw / t for t in spec["tiles"]], n, (fw, fh), spec.get("k", 8), chunk, joints)
    img.save(board_path)
    board_path.with_suffix(".layout.json").write_text(json.dumps(layout, indent=1), encoding="utf-8")
    prompt = build_prompt(spec, n)
    prompt_path = raw / "boards" / f"{cid}.prompt.txt"
    prompt_path.write_text(prompt, encoding="utf-8")
    out = raw / f"{cid}.png"
    if a.dry_run:
        print(prompt)
        print(f"board {board_path}")
        return 0
    logged = (gen_log.ROOT / "assets" / "prompts" / task / f"{cid}.json").exists()
    if a.no_generate and not logged and out.exists():
        # a call whose log line was lost (the process was interrupted): log it from the saved prompt
        a.no_generate, mode = False, "log"
    else:
        mode = "run"
    if not a.no_generate:
        rc = gen_log.main([mode, "--task", task, "--id", cid, "--kind", "edit", "--cap", str(spec.get("cap", 14)),
                           "--cost", str(a.cost), "--image", str(board_path), "--size", "1536x1024",
                           "--output", f"assets/_raw/{task}/{cid}.png", "--prompt-file", str(prompt_path),
                           "--notes", f"{spec['sheet'] if 'sheet' in spec else chunk} chunk, take {a.take}, {n} frames"])
        if rc != 0:
            return rc
    cells = raw / f"{cid}.cells.png"
    pose_board.cut_cells(Image.open(out), layout).save(cells)
    print(f"cells {cells}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
