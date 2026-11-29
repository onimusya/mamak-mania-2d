#!/usr/bin/env python3
"""Task-20261129-08 Iteration 2: regenerate burger_rush.take2 and Customer A sheets.

Uses the Python openai library directly (not the media-gen CLI) to avoid the CLI's
Blob-without-MIME-type bug (application/octet-stream on file uploads).

Findings being fixed:
  2. burger_rush F0 (floating burger) and F3 (broken anatomy / blanket squash exemption)
  3. Customer A ships without newspaper and incorrectly has glasses (Customer B's prop)

Usage:
  python scripts/assets/task08_fix3_gen.py [--dry-run]
  Then: python scripts/assets/task08_fix3_process.py
"""
from __future__ import annotations
import argparse
import csv
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # worktree root
# Raw outputs: main checkout (git-ignored); boards are there too
MAIN_CHECKOUT = ROOT.parent.parent  # c:/Projects/Web/mamak-mania-2d
TASK = "task-20261129-08"
RAW = MAIN_CHECKOUT / "assets" / "_raw" / TASK
BOARDS = RAW / "boards"
# Prompts and ledger stay in the worktree (tracked)
PROMPTS_DIR = ROOT / "assets" / "prompts" / TASK
LEDGER = ROOT / "assets" / "ledger.csv"
COST_PER_CALL = 0.23  # $0.23 per gpt-image-2 high-quality edit call

# Node.js helper for image editing (fixes media-gen CLI's Blob/MIME bug)
NODE_EDIT_SCRIPT = ROOT / "scripts" / "assets" / "task08_openai_edit.mjs"

COST_NOTE = (
    "https://developers.openai.com/api/docs/pricing (gpt-image-2 image output "
    "$30/M tokens, image input $8/M, text $5/M, rechecked 2026-11-29); "
    "upper bound per call: output $0.211 high + input up to $0.02"
)

# ---------------------------------------------------------------------------
# Prompt building
# ---------------------------------------------------------------------------

ART_STYLE_SUFFIX = (
    "Art style: polished, cosy indie-game pixel art with a distinct Malaysian identity, "
    "exactly the style of the reference tiles. A small game graphic enlarged with "
    "nearest-neighbour scaling: every art pixel is a crisp square block of the same "
    "size (about 8 px). No anti-aliasing, no blur, no smooth gradients, no noise "
    "texture, no painterly texture, no 3D rendering. Warm saturated colours; 1-pixel "
    "dark brown or dark navy outlines, never pure black; 3 to 4 shading tones per "
    "material, light from the top-left; chunky rounded shapes; flat areas stay clean. "
    "No text, no letters, no numbers, no watermark."
)

BOARD_HEADER_4 = (
    "This image is a pose board. The top band holds four reference tiles of one game "
    "character (the approved model sheet: full body standing at large size, the same "
    "standing pose at game size, a running pose, and the face). Keep the top band "
    "exactly unchanged.\n"
    "Below it is a dark header row and 4 empty grid cells with a white outline, "
    "labelled FRAME 1, FRAME 2, FRAME 3, FRAME 4. Draw the character in each cell, "
    "replacing the cell content with the character on a perfectly flat solid magenta "
    "(#FF00FF) background. The character is the same person as in the reference tiles "
    "in every cell: same face, same hair, same body proportions, same colours, same "
    "costume, same drawing style and the same pixel size. Draw {facing}. Every cell "
    "is its own picture: the figure stays inside its cell, about 85% of the cell "
    "height when standing upright, with the feet of the standing and ground frames on "
    "the same horizontal line near the bottom of the cell (about 16 px above the "
    "cell's bottom edge). Do not draw a floor, ground line, shadow, cell border, "
    "number or label inside the cells. Leave unused cells flat magenta.\n"
)

BOARD_HEADER_3 = (
    "This image is a pose board. The top band holds four reference tiles of one game "
    "character (the approved model sheet: full body standing at large size, the same "
    "standing pose at game size, a running pose, and the face). Keep the top band "
    "exactly unchanged.\n"
    "Below it is a dark header row and 3 empty grid cells with a white outline, "
    "labelled FRAME 1, FRAME 2, FRAME 3. Draw the character in each cell, "
    "replacing the cell content with the character on a perfectly flat solid magenta "
    "(#FF00FF) background. The character is the same person as in the reference tiles "
    "in every cell: same face, same hair, same body proportions, same colours, same "
    "costume, same drawing style and the same pixel size. Draw {facing}. Every cell "
    "is its own picture: the figure stays inside its cell, about 85% of the cell "
    "height when standing upright, with the feet of the standing and ground frames on "
    "the same horizontal line near the bottom of the cell (about 16 px above the "
    "cell's bottom edge). Do not draw a floor, ground line, shadow, cell border, "
    "number or label inside the cells. Leave unused cells flat magenta.\n"
)

BURGER_CHAR = (
    "The character is Abang Burger, a stocky energetic burger vendor in his 30s, drawn "
    "exactly like the reference tiles: medium-dark warm brown skin (skin-c/d tone), "
    "short dark hair, wide excited grin with bright teeth, big dark eyes, wearing a "
    "dark navy snapback cap worn backwards, a white apron over a dark t-shirt, the "
    "apron has three to four red-brown tomato-sauce stain blobs. Strong thick arms. "
    "His head is large and chunky, about one third of his body height. Wide poses are "
    "drawn so the whole figure, arms included, stays inside its cell with at least "
    "40 px of margin. No religious symbols, no logos, no text, no brands, no football crests."
)

BURGER_RUSH_POSES = (
    "Pose of each frame:\n"
    "FRAME 1: BURGER RUSH 1 of 4, left throw: Abang Burger in a frenzy, throwing "
    "rapidly to the left with the left arm in a throwing follow-through. The RIGHT "
    "HAND firmly grips a burger bun — thumb and all fingers wrapped around it, bun "
    "touching his palm (NOT floating away from the hand). Body twisted left, wild "
    "excited face, sweat drops, apron flying. Both forearms the same consistent "
    "thickness.\n"
    "FRAME 2: BURGER RUSH 2 of 4, right throw: throwing to the right with the right "
    "arm follow-through (hand open, just released). The LEFT HAND firmly grips a "
    "burger bun (touching his palm, not floating). Body twisted right, mouth open in "
    "a battle cry. Both forearms consistent thickness.\n"
    "FRAME 3: BURGER RUSH 3 of 4, centre burst: both arms spreading wide from a "
    "just-released double throw, body leaning forward, biggest wild-eyed excited face, "
    "apron blown back. ANATOMY RULES — ALL MUST BE MET: (a) both forearms are the "
    "SAME thickness as frames 1 and 2; (b) the FULL BODY from head to below the knees "
    "fits inside the cell — do NOT crop; (c) the apron is visible from neck to at "
    "least waist level; (d) if the spread-arms pose is too wide, scale the figure "
    "slightly smaller so everything fits.\n"
    "FRAME 4: BURGER RUSH 4 of 4, reload: grabbing two burgers from the counter, both "
    "hands reaching down and each firmly gripping a burger bun (touching the palm, not "
    "floating). Body bent slightly, manic grin, eyes locked on target."
)

CUST_A_CHAR = (
    "The character is Customer A, a friendly older pakcik (uncle) in his 50s, drawn "
    "exactly like the reference tiles: slightly heavyset, medium-dark warm brown skin "
    "(skin-c tone), short salt-and-pepper grey-black hair, small neat black moustache, "
    "big expressive dark eyes. IMPORTANT: Customer A does NOT wear glasses of any kind "
    "— the reference images in the top band may show glasses but that detail is "
    "INCORRECT and must be ignored; draw his face with bare eyes, no spectacles. "
    "Wearing a loose short-sleeve batik shirt in warm brown/orange/cream with a "
    "traditional batik pattern (rounded organic shapes in ochre, brown, cream). "
    "He is SEATED throughout all animations: sitting on a red or blue plastic stool "
    "at a marble-top table. MANDATORY PROP: A folded Malay-language newspaper (thick "
    "broadsheet, cream paper with dark ink columns, clearly folded) MUST be visibly "
    "present on the table in EVERY frame — it is Customer A's defining prop. "
    "No religious symbols, no logos, no football crests."
)

CUST_A_ANCHOR_POSES = (
    "Pose of each frame:\n"
    "FRAME 1: SEATED WATCHING POSE: Customer A seated on a red plastic stool, turned "
    "slightly right, hands folded on a marble-top table. The folded newspaper sits "
    "PROMINENTLY flat on the table beside his hands (clearly visible, big enough to "
    "read as a newspaper prop). Slight raised-eyebrow expression. No glasses. Feet "
    "on floor baseline.\n"
    "FRAME 2: SEATED CHEERING POSE: Customer A seated, both arms raised in "
    "celebration, big grin. The newspaper is on the table (possibly slightly "
    "displaced by his enthusiasm but still visible on the tabletop). No glasses.\n"
    "FRAME 3: FACE CLOSE-UP: Customer A's head and face. Salt-and-pepper hair, small "
    "moustache, interested expression. NO GLASSES of any kind. Big expressive bare "
    "eyes with no spectacle frames."
)

CUST_A_CHEER_POSES = (
    "Pose of each frame:\n"
    "FRAME 1: CUSTOMER A CHEER 1 of 4, anticipation: seated on a stool, leaning "
    "forward excitedly. The folded newspaper is PROMINENTLY visible on the table "
    "beside him (thick cream broadsheet lying flat). One arm starting to raise, "
    "mouth open in growing excitement. No glasses.\n"
    "FRAME 2: CUSTOMER A CHEER 2 of 4, raised: seated, right arm raised high with "
    "a fist pump, big grin. Newspaper still visible on the table. No glasses.\n"
    "FRAME 3: CUSTOMER A CHEER 3 of 4, both arms: seated, both arms raised in "
    "celebration. The newspaper flies off the table (shown mid-air or tumbled beside "
    "the stool). Biggest open-mouth cheer. No glasses.\n"
    "FRAME 4: CUSTOMER A CHEER 4 of 4, settle: seated, one arm raised and one on "
    "the table, satisfied big smile. Newspaper back on the table. No glasses."
)

CUST_A_DUCK_POSES = (
    "Pose of each frame:\n"
    "FRAME 1: CUSTOMER A DUCK 1 of 3, flinch: seated, eyes going wide with shock, "
    "starting to raise arms to shield the head. The folded newspaper is on the table "
    "(prominently visible cream broadsheet). No glasses.\n"
    "FRAME 2: CUSTOMER A DUCK 2 of 3, full duck: seated low, bent way down, both arms "
    "raised over head, eyes squeezed shut. The newspaper scatters off the table. "
    "No glasses.\n"
    "FRAME 3: CUSTOMER A DUCK 3 of 3, hold: same crouched duck position, peeking one "
    "eye open cautiously, still arms over head. Newspaper beside the stool on the "
    "floor. No glasses."
)

CUST_A_GROAN_POSES = (
    "Pose of each frame:\n"
    "FRAME 1: CUSTOMER A GROAN 1 of 3: seated, slumping in disappointment, one hand "
    "going to the forehead, mouth turned down in a groan. Newspaper visible on the "
    "table. No glasses.\n"
    "FRAME 2: CUSTOMER A GROAN 2 of 3: seated, both hands on the table in frustration, "
    "head down, big frown, shoulders dropped. Newspaper is on the table beside his "
    "hands (prominently visible). No glasses.\n"
    "FRAME 3: CUSTOMER A GROAN 3 of 3: seated, arms crossed, head turned away with "
    "a 'haiya' expression, eyes closed. Newspaper still on the table. No glasses."
)

# (board_path, header_template, facing, char, poses, notes)
GENERATIONS: dict[str, tuple] = {
    "burger_rush.take2": (
        BOARDS / "burger_rush.take1.png",
        BOARD_HEADER_4,
        "him facing right",
        BURGER_CHAR,
        BURGER_RUSH_POSES,
        "burger_rush chunk, take 2 (fix floating burger F0 and broken anatomy F3), 4 frames",
    ),
    "cust_a_anchor.take2": (
        BOARDS / "cust_a_anchor.take1.png",
        BOARD_HEADER_3,
        "him facing right",
        CUST_A_CHAR,
        CUST_A_ANCHOR_POSES,
        "cust_a_anchor chunk, take 2 (fix: no glasses, newspaper prominent), 3 frames",
    ),
    "custa_cheer.take2": (
        BOARDS / "custa_cheer.take1.png",
        BOARD_HEADER_4,
        "him facing right",
        CUST_A_CHAR,
        CUST_A_CHEER_POSES,
        "custa_cheer chunk, take 2 (fix: no glasses, newspaper in all frames), 4 frames",
    ),
    "custa_duck.take2": (
        BOARDS / "custa_duck.take1.png",
        BOARD_HEADER_3,
        "him facing right",
        CUST_A_CHAR,
        CUST_A_DUCK_POSES,
        "custa_duck chunk, take 2 (fix: no glasses, newspaper visible), 3 frames",
    ),
    "custa_groan.take2": (
        BOARDS / "custa_groan.take1.png",
        BOARD_HEADER_3,
        "him facing right",
        CUST_A_CHAR,
        CUST_A_GROAN_POSES,
        "custa_groan chunk, take 2 (fix: no glasses, newspaper visible), 3 frames",
    ),
}


def build_prompt(header_tpl: str, facing: str, char: str, poses: str) -> str:
    return header_tpl.format(facing=facing) + char + "\n" + poses + "\n" + ART_STYLE_SUFFIX


def call_openai_edit(board_png: Path, prompt: str, out_png: Path) -> dict:
    """Call OpenAI images.edit via the Node.js helper (fixes CLI's Blob/MIME bug)."""
    import subprocess, tempfile
    # Write prompt to a temp file (avoids shell quoting issues with long prompts)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(prompt)
        prompt_path = Path(f.name)
    try:
        cmd = [
            "node", str(NODE_EDIT_SCRIPT),
            str(board_png),
            str(prompt_path),
            str(out_png),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
        stderr_out = result.stderr.strip()
        stdout_out = result.stdout.strip()
        if result.returncode != 0:
            # stderr has the JSON error
            try:
                return json.loads(stderr_out)
            except Exception:
                return {"ok": False, "error": stderr_out or stdout_out}
        try:
            return json.loads(stdout_out)
        except Exception:
            return {"ok": False, "error": f"Could not parse response: {stdout_out}"}
    finally:
        prompt_path.unlink(missing_ok=True)


def save_prompt(gen_id: str, prompt: str, board_png: Path, out_png: Path) -> None:
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "id": gen_id,
        "task": TASK,
        "kind": "image edit",
        "provider": "openai",
        "model": "gpt-image-2",
        "parameters": {"size": "1536x1024", "n": 1},
        "seed": None,
        "output": str(out_png.relative_to(MAIN_CHECKOUT)).replace("\\", "/"),
        "prompt": prompt,
        "notes": GENERATIONS[gen_id][5],
        "date": datetime.now().strftime("%Y-%m-%d"),
        "input_image": str(board_png),
    }
    (PROMPTS_DIR / f"{gen_id}.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def append_ledger(gen_id: str, out_png: Path, notes: str) -> None:
    rel = str(out_png.relative_to(MAIN_CHECKOUT)).replace("\\", "/")
    row = [
        datetime.now().strftime("%Y-%m-%d"),
        TASK,
        "openai",
        "gpt-image-2",
        "image",
        "1",
        str(COST_PER_CALL),
        COST_NOTE,
        rel,
        notes,
    ]
    with LEDGER.open("a", newline="", encoding="utf-8") as f:
        import csv
        csv.writer(f).writerow(row)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    planned_cost = len(GENERATIONS) * COST_PER_CALL
    print(f"Planned: {len(GENERATIONS)} calls × ${COST_PER_CALL} = ${planned_cost:.2f}")
    print(f"If all succeed: $8.05 + ${planned_cost:.2f} = ${8.05 + planned_cost:.2f} (cap $12)")
    print()

    errors = []
    for gen_id, (board_png, header_tpl, facing, char, poses, notes) in GENERATIONS.items():
        out_png = RAW / f"{gen_id}.png"

        if out_png.exists():
            print(f"  SKIP {gen_id} (already exists)")
            continue

        if not board_png.exists():
            print(f"  ERROR: board not found: {board_png}", file=sys.stderr)
            errors.append(gen_id)
            continue

        prompt = build_prompt(header_tpl, facing, char, poses)
        print(f"  Generating {gen_id}...")

        if args.dry_run:
            print(f"  [DRY RUN] prompt length: {len(prompt)} chars, board: {board_png.name}")
            continue

        save_prompt(gen_id, prompt, board_png, out_png)
        result = call_openai_edit(board_png, prompt, out_png)

        if not result.get("ok"):
            print(f"  FAILED: {result.get('error')}", file=sys.stderr)
            errors.append(gen_id)
            # Remove empty output if it was created
            if out_png.exists() and out_png.stat().st_size == 0:
                out_png.unlink()
            continue

        append_ledger(gen_id, out_png, notes)
        print(f"  OK: {out_png.name} ({result.get('durationMs', '?')}ms)")

    if errors:
        print(f"\nFailed: {errors}")
        return 1
    print("\nAll generations complete." if not args.dry_run else "\nDry run complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
