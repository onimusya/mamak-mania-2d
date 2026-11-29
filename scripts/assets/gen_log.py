#!/usr/bin/env python3
"""Log one image generation call: append a row to assets/ledger.csv and write assets/prompts/<task>/<id>.json.
Refuses (exit 1, nothing written) when the task total plus this call would pass --cap.
Usage:
  python scripts/assets/gen_log.py log --task task-20261129-06 --id ali-anchor.take1 --kind edit --cost 0.23 \
      --cap 14 --output assets/_raw/task-20261129-06/ali_anchor.take1.png --prompt-file p.txt \
      --input-image board.png --size 1536x1024 --notes "anchor model sheet"
  python scripts/assets/gen_log.py run --task ... --id ... --kind edit --image board.png --prompt-file p.txt \
      --output assets/_raw/<task>/x.png --size 1536x1024 --cap 14 --cost 0.23
`run` checks the cap, calls the media-generation CLI (provider openai, model gpt-image-2, --allow-external-output,
--metadata, never --overwrite), and logs the call only if the CLI reports ok.
Needs Python 3.10+.
"""
from __future__ import annotations
import argparse
import csv
import datetime
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEADER = ["date", "task", "provider", "model", "kind", "count", "est_cost_usd", "price_source", "output", "notes"]
PRICE_SOURCE = ("https://developers.openai.com/api/docs/pricing (gpt-image-2 image output $30/M tokens, image input $8/M, "
                "text $5/M, rechecked 2026-11-29); upper bound per call: output $0.211 high + input up to $0.02")
# MEDIA_GEN_CLI overrides the CLI path. The skill CLI (checked 2026-11-29) sends the `image edit` upload as
# application/octet-stream, which the OpenAI API rejects; task 06 runs a copy with `new Blob([o],{type:"image/png"})`.
MEDIA_GEN = Path(os.environ.get("MEDIA_GEN_CLI") or Path.home() / ".kiro" / "skills" / "media-generation" / "scripts" / "media-gen.mjs")


class CapError(Exception):
    pass


def main_checkout(root: Path) -> Path:
    """Raw generations live in the main checkout (git-ignored) even when running in a worktree."""
    return root.parents[1] if root.parent.name == ".worktrees" else root


def task_total(ledger: Path, task: str) -> Decimal:
    if not ledger.exists():
        return Decimal(0)
    with ledger.open(encoding="utf-8", newline="") as f:
        return sum((Decimal(r["est_cost_usd"]) for r in csv.DictReader(f) if r["task"] == task), Decimal(0))


def check_cap(ledger: Path, task: str, cost: Decimal, cap: Decimal) -> Decimal:
    total = task_total(ledger, task)
    if total + cost > cap:
        raise CapError(f"{task} total {total} + {cost} would pass the cap {cap}")
    return total


def log_call(root: Path, task: str, call_id: str, kind: str, cost: Decimal, cap: Decimal, output: str,
             prompt: str, params: dict, input_image: str | None, notes: str, model: str = "gpt-image-2",
             provider: str = "openai", today: str | None = None) -> Decimal:
    ledger = root / "assets" / "ledger.csv"
    total = check_cap(ledger, task, cost, cap)
    today = today or datetime.date.today().isoformat()
    new_file = not ledger.exists() or ledger.stat().st_size == 0
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new_file:
            w.writerow(HEADER)
        w.writerow([today, task, provider, model, "image", 1, f"{cost}", PRICE_SOURCE, output, notes])
    prompt_file = root / "assets" / "prompts" / task / f"{call_id}.json"
    prompt_file.parent.mkdir(parents=True, exist_ok=True)
    doc = {"id": call_id, "task": task, "kind": f"image {kind}", "provider": provider, "model": model,
           "parameters": params, "seed": None, "output": output, "prompt": prompt, "notes": notes, "date": today}
    if input_image:
        doc["input_image"] = input_image
    prompt_file.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return total + cost


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["log", "run"])
    ap.add_argument("--task", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--kind", choices=["edit", "generate"], default="edit")
    ap.add_argument("--cost", type=Decimal, default=Decimal("0.23"))
    ap.add_argument("--cap", type=Decimal, required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--prompt-file", type=Path, required=True)
    ap.add_argument("--image", "--input-image", dest="image", help="input image of an edit call")
    ap.add_argument("--size", default="1536x1024")
    ap.add_argument("--notes", default="")
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    prompt = a.prompt_file.read_text(encoding="utf-8").strip()
    params = {"size": a.size, "n": 1}
    if a.kind == "generate":
        params["quality"] = "high"
    try:
        if a.cmd == "run":
            check_cap(a.root / "assets" / "ledger.csv", a.task, a.cost, a.cap)
            out = Path(a.output)
            out = out if out.is_absolute() else main_checkout(a.root) / out
            cmd = ["node", str(MEDIA_GEN), "image", a.kind, "--provider", "openai", "--model", "gpt-image-2",
                   "--size", a.size, "--prompt", prompt, "--output", str(out), "--allow-external-output",
                   "--metadata", "--json"]
            if a.kind == "edit":
                cmd += ["--image", a.image]
            else:
                cmd += ["--quality", "high"]
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                text = proc.stdout.strip()
                result = json.loads(text[text.index("{"):])  # the CLI prints pretty JSON, possibly after log lines
            except ValueError:
                result = {"ok": False, "error": {"message": (proc.stdout + proc.stderr)[-400:]}}
            if not result.get("ok"):
                print(f"generation failed, nothing logged: {result.get('error')}", file=sys.stderr)
                return 1
            print(f"generated {out}")
        total = log_call(a.root, a.task, a.id, a.kind, a.cost, a.cap, a.output, prompt, params, a.image, a.notes)
    except CapError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    print(f"logged {a.id}; {a.task} total ${total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
