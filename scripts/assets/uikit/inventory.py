"""Rewrite the file table in assets/ui/README.md (between the inventory markers) from the sheet JSON files."""
from __future__ import annotations
import json
from common import REPO

UI = REPO / "assets" / "ui"
START, END = "<!-- inventory:start -->", "<!-- inventory:end -->"


def main() -> None:
    rows = ["| File | Frame (px) | Frames | Notes |", "|---|---|---|---|"]
    for p in sorted(UI.glob("*.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        notes = []
        if "nineSlice" in m:
            s = m["nineSlice"]
            notes.append(f"9-slice {s['left']}/{s['right']}/{s['top']}/{s['bottom']} (l/r/t/b)")
        if m.get("states"):
            notes.append(" / ".join(m["states"]))
        if m.get("tile"):
            notes.append("tile")
        if m.get("callout"):
            notes.append("callout word")
        rows.append(f"| `{p.stem}.png` | {m['frameWidth']}x{m['frameHeight']} | {m['frames']} | {'; '.join(notes)} |")
    readme = UI / "README.md"
    text = readme.read_text(encoding="utf-8")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    readme.write_text(head + START + "\n" + "\n".join(rows) + "\n" + END + tail, encoding="utf-8", newline="\n")
    print(f"{len(rows) - 2} sheets listed")


if __name__ == "__main__":
    main()
