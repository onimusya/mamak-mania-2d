"""Contrast of every text colour listed in the panel JSON against the panel's fill (palette maths, no rendering)."""
from __future__ import annotations
import json
from common import REPO, rgb
from contrast import ratio

UI = REPO / "assets" / "ui"
bad = 0
for p in sorted(UI.glob("ui_panel_*.json")):
    m = json.loads(p.read_text(encoding="utf-8"))
    for t in m["textColours"]:
        r = ratio(rgb(t), rgb(m["face"]))
        bad += r < 4.5
        print(f"{p.stem:<22} {t:<11} on {m['face']:<9} {r:5.2f}:1 {'ok' if r >= 4.5 else 'FAIL'}")
raise SystemExit(1 if bad else 0)
