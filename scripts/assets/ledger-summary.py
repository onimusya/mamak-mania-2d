#!/usr/bin/env python3
"""Summarise assets/ledger.csv per task (rows, billed rows, zero-cost rows, exact total, by model).
Usage: python scripts/assets/ledger-summary.py TASK_ID [--cap USD] [--out summary.json]
"""
from __future__ import annotations
import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("task")
ap.add_argument("--cap", default="20", help="the task cap in USD from DESIGN section 16 (default 20, task 04)")
ap.add_argument("--out", type=Path)
a = ap.parse_args()
rows = [r for r in csv.DictReader((ROOT / "assets" / "ledger.csv").open(encoding="utf-8")) if r["task"] == a.task]
by_model: dict[str, Decimal] = defaultdict(Decimal)
total = Decimal(0)
for r in rows:
    c = Decimal(r["est_cost_usd"])
    total += c
    by_model[f'{r["provider"]}/{r["model"]}'] += c
out = {
    "task": a.task,
    "source": "assets/ledger.csv",
    "rows": len(rows),
    "billedRows": sum(1 for r in rows if Decimal(r["est_cost_usd"]) > 0),
    "zeroCostRows": sum(1 for r in rows if Decimal(r["est_cost_usd"]) == 0),
    "totalUsd": str(total),
    "capUsd": a.cap,
    "byModelUsd": {k: str(v) for k, v in sorted(by_model.items())},
}
text = json.dumps(out, indent=2)
if a.out:
    a.out.write_text(text + "\n", encoding="utf-8")
print(text)
