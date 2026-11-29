"""gen_log: ledger row, prompt file, cap guard."""
from __future__ import annotations
import csv
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
import synth  # noqa: F401
import gen_log


def log(root: Path, cost: str = "0.23", cap: str = "14", call_id: str = "a.take1"):
    return gen_log.log_call(root, "task-x", call_id, "edit", Decimal(cost), Decimal(cap), "assets/_raw/x.png",
                            "prompt text", {"size": "1536x1024", "n": 1}, "board.png", "note", today="2026-11-29")


class Log(unittest.TestCase):
    def test_row_and_prompt_file_are_written(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(log(root), Decimal("0.23"))
            rows = list(csv.DictReader((root / "assets" / "ledger.csv").open(encoding="utf-8")))
            self.assertEqual(list(rows[0].keys()), gen_log.HEADER)
            self.assertEqual(rows[0]["est_cost_usd"], "0.23")
            doc = json.loads((root / "assets" / "prompts" / "task-x" / "a.take1.json").read_text(encoding="utf-8"))
            self.assertEqual(doc["input_image"], "board.png")
            self.assertEqual(doc["prompt"], "prompt text")

    def test_second_call_adds_to_the_total_and_keeps_one_header(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            log(root)
            self.assertEqual(log(root, call_id="a.take2"), Decimal("0.46"))
            text = (root / "assets" / "ledger.csv").read_text(encoding="utf-8")
            self.assertEqual(text.count("date,task,"), 1)

    def test_cap_exceeded_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            log(root)
            before = (root / "assets" / "ledger.csv").read_text(encoding="utf-8")
            with self.assertRaises(gen_log.CapError):
                log(root, cap="0.40", call_id="a.take2")
            self.assertEqual((root / "assets" / "ledger.csv").read_text(encoding="utf-8"), before)
            self.assertFalse((root / "assets" / "prompts" / "task-x" / "a.take2.json").exists())

    def test_main_checkout_of_a_worktree(self):
        self.assertEqual(gen_log.main_checkout(Path("/p/.worktrees/t")), Path("/p"))


if __name__ == "__main__":
    unittest.main()