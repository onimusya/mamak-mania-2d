#!/usr/bin/env python3
"""Print this task's ledger rows and total (task-20261129-09)."""
import csv
from pathlib import Path

ledger = Path(__file__).resolve().parents[2] / "assets" / "ledger.csv"
total = 0.0
for row in csv.DictReader(ledger.open(encoding="utf-8")):
    if row["task"] == "task-20261129-09":
        total += float(row["est_cost_usd"])
        print(row["est_cost_usd"], row["output"] or "(no output)", row["notes"][:80])
print(f"total ${total:.3f} of $8.00")
