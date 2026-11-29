#!/usr/bin/env python3
"""Generate one raw image for task-20261129-09 (items, hazards, VFX), log the cost and save the prompt.

Usage: python scripts/assets/item_gen.py <id> [--size 1536x1024] [--note "..."]
Prompts live in scripts/assets/item_prompts.py (PROMPTS[id]). Never overwrites: a second take needs a new id.
Raw output goes to the main checkout's git-ignored assets/_raw/task-20261129-09/<id>.png.
Every call is appended to assets/ledger.csv at the highest published per-image estimate (same convention as
tasks 04 and 05) and its prompt and parameters are saved to assets/prompts/task-20261129-09/<id>.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from item_prompts import PROMPTS  # noqa: E402

TASK = "task-20261129-09"
REPO = Path(__file__).resolve().parents[2]
RAW = Path(r"c:\Projects\Web\mamak-mania-2d\assets\_raw") / TASK
CLI = r"C:\Users\franc\.kiro\skills\media-generation\scripts\media-gen.mjs"
COST = 0.214
PRICE_SOURCE = ("https://developers.openai.com/api/docs/guides/image-generation (gpt-image-2 high: $0.211 1024x1024, "
                "$0.165 1536x1024; text input $5/M); pricing page rechecked 2026-11-29: image output $30/M tokens, unchanged")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--size", default="1536x1024")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    prompt = PROMPTS[args.id]
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{args.id}.png"
    if out.exists():
        print(f"refusing to overwrite {out}", file=sys.stderr)
        return 1
    started = time.time()
    proc = subprocess.run(
        ["node", CLI, "image", "generate", "--provider", "openai", "--model", "gpt-image-2", "--size", args.size,
         "--quality", "high", "--prompt", prompt, "--output", str(out), "--allow-external-output", "--json"],
        capture_output=True, text=True, encoding="utf-8")
    try:
        result = json.loads(proc.stdout[proc.stdout.index("{"):])
    except Exception:  # noqa: BLE001
        result = {"ok": False, "stdout": proc.stdout[-500:], "stderr": proc.stderr[-500:]}
    ok = out.exists() and bool(result.get("ok", True))
    date = datetime.now().astimezone().isoformat(timespec="seconds")
    prompt_dir = REPO / "assets" / "prompts" / TASK
    prompt_dir.mkdir(parents=True, exist_ok=True)
    (prompt_dir / f"{args.id}.json").write_text(json.dumps({
        "id": args.id, "task": TASK, "provider": "openai", "model": "gpt-image-2",
        "parameters": {"size": args.size, "n": 1, "quality": "high"}, "seed": None,
        "cli": f"media-gen image generate --provider openai --model gpt-image-2 --size {args.size} --quality high "
               f"--prompt <prompt> --output assets/_raw/{TASK}/{args.id}.png --json",
        "prompt": prompt, "date": date, "est_cost_usd": COST if ok else 0.0, "price_source": PRICE_SOURCE,
        "raw_output": f"assets/_raw/{TASK}/{args.id}.png", "notes": args.note or None,
        "result": {"ok": ok, "seconds": round(time.time() - started, 1)},
    }, indent=2) + "\n", encoding="utf-8", newline="\n")
    ledger = REPO / "assets" / "ledger.csv"
    with ledger.open("a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow([date[:10], TASK, "openai", "gpt-image-2", "image", 1, COST if ok else 0.0, PRICE_SOURCE,
                    f"assets/_raw/{TASK}/{args.id}.png" if ok else "",
                    f"{args.id} {args.size}; gpt-image-2 high at the highest published per-image estimate; "
                    f"prompt in assets/prompts/{TASK}/{args.id}.json" + ("" if ok else "; FAILED, not billed")
                    + (f"; {args.note}" if args.note else "")])
    print(json.dumps({"id": args.id, "ok": ok, "out": str(out) if ok else None}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
