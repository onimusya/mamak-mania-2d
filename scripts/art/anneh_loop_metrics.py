#!/usr/bin/env python3
"""Loop-stability numbers for the five Anneh loops (task 07), the measure the critic used in round 1.
For every pair of consecutive frames (including the wrap from the last frame to the first) it counts the pixels that differ
in colour or alpha after the best alignment of the whole frame (offsets -2..+2 in x and y, the pair is compared on the
union of the two silhouettes). It also reports the same count for the head box only (the face, moustache and hair), and the
alpha-only changes. A loop that only moves rigid parts has a small head-box number.
Usage: python scripts/art/anneh_loop_metrics.py --sheets DIR [--old DIR] [--out metrics.json]
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

FW, FH = 64, 80
LOOPS = ["anneh_idle_flip", "anneh_walk", "anneh_amuk_idle", "anneh_rapid_throw", "anneh_pant"]
# head box per sheet (x0, y0, x1, y1): hair, face and moustache, where nothing but the head ever is
HEAD = {"anneh_idle_flip": (20, 14, 44, 37), "anneh_walk": (18, 12, 44, 32), "anneh_amuk_idle": (22, 12, 42, 34),
        "anneh_rapid_throw": (20, 12, 42, 34), "anneh_pant": (30, 14, 62, 46)}


def frames(path: Path) -> list[np.ndarray]:
    a = np.array(Image.open(path).convert("RGBA"))
    return [a[:, i * FW:(i + 1) * FW] for i in range(a.shape[1] // FW)]


def diff(a: np.ndarray, b: np.ndarray, dx: int, dy: int, box=None) -> tuple[int, int]:
    """(changed pixels, alpha changes) between a and b shifted by (dx, dy)."""
    bs = np.roll(np.roll(b, dy, axis=0), dx, axis=1)
    if box:
        x0, y0, x1, y1 = box
        a, bs = a[y0:y1, x0:x1], bs[y0:y1, x0:x1]
    aa, ba = a[..., 3] > 0, bs[..., 3] > 0
    union = aa | ba
    changed = union & ((aa != ba) | (a[..., :3] != bs[..., :3]).any(axis=2))
    return int(changed.sum()), int((aa != ba).sum())


def best(a: np.ndarray, b: np.ndarray, box=None) -> tuple[int, int, tuple[int, int]]:
    res = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            c, al = diff(a, b, dx, dy, box)
            res.append((c, al, (dx, dy)))
    return min(res)


def measure(path: Path, name: str) -> dict:
    fr = frames(path)
    pairs = []
    for i in range(len(fr)):
        j = (i + 1) % len(fr)
        c, al, off = best(fr[i], fr[j])
        hc, hal, hoff = best(fr[i], fr[j], HEAD[name])
        pairs.append({"from": i, "to": j, "changedAligned": c, "alphaChanges": al, "offset": off,
                      "headBoxChanged": hc, "headBoxAlpha": hal, "headBoxOffset": hoff})
    return {"pairs": pairs, "maxHeadBoxChanged": max(p["headBoxChanged"] for p in pairs),
            "meanHeadBoxChanged": round(sum(p["headBoxChanged"] for p in pairs) / len(pairs), 1)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheets", type=Path, required=True)
    ap.add_argument("--old", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    out = {"new": {n: measure(a.sheets / f"{n}.png", n) for n in LOOPS}}
    if a.old:
        out["old"] = {n: measure(a.old / f"{n}.png", n) for n in LOOPS}
    for n in LOOPS:
        line = f"{n}: head box changed pixels per frame pair (max/mean) new {out['new'][n]['maxHeadBoxChanged']}/{out['new'][n]['meanHeadBoxChanged']}"
        if a.old:
            line += f", old {out['old'][n]['maxHeadBoxChanged']}/{out['old'][n]['meanHeadBoxChanged']}"
        print(line)
    if a.out:
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
