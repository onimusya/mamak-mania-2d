"""Independent critic fixtures for all task-05 automated checks."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parent
CHECK = ROOT / "scripts" / "assets" / "check.py"
W, H, N = 24, 24, 2
INK = (43, 27, 23)
FILL = (242, 182, 94)
OTHER = (217, 145, 74)
PALETTE = [
    (28, 34, 51), (58, 63, 115), (255, 246, 216), (255, 211, 110),
    (255, 170, 76), (168, 224, 204), (124, 196, 175), (255, 241, 214),
    (242, 217, 174), (217, 180, 127), (242, 245, 247), (197, 206, 214),
    (140, 153, 166), (217, 145, 74), (169, 98, 47), (110, 59, 30),
    (240, 96, 90), (199, 60, 63), (138, 36, 51), (95, 162, 240),
    (58, 111, 199), (38, 72, 138), (216, 199, 176), (179, 158, 134),
    (133, 113, 96), (255, 227, 161), (242, 182, 94), (201, 129, 58),
]


def frame(top: int = 3, bottom: int = 20) -> np.ndarray:
    a = np.zeros((H, W, 4), dtype=np.uint8)
    a[top : bottom + 1, 4:20, :3] = FILL
    a[top : bottom + 1, 4:20, 3] = 255
    a[top, 4:20, :3] = INK
    a[bottom, 4:20, :3] = INK
    a[top : bottom + 1, 4, :3] = INK
    a[top : bottom + 1, 19, :3] = INK
    return a


def meta() -> dict:
    return {"frameWidth": W, "frameHeight": H, "frames": N, "fps": 12,
            "loop": True, "anchor": {"x": 12, "y": 20}, "squashFrames": []}


def write(name: str, frames: list[np.ndarray], data: dict | None = None, folder: str = "characters") -> Path:
    d = OUT / folder
    d.mkdir(parents=True, exist_ok=True)
    png = d / f"{name}.png"
    Image.fromarray(np.concatenate(frames, axis=1), "RGBA").save(png)
    if data is not None:
        png.with_suffix(".json").write_text(json.dumps(data), encoding="utf-8", newline="\n")
    return png


def run(path: Path) -> dict:
    command = [sys.executable, str(CHECK), str(path), "--json", str(path.with_suffix(".report.json"))]
    p = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    report = json.loads(path.with_suffix(".report.json").read_text(encoding="utf-8"))
    failed = [r["id"] for r in report["sheets"][0]["checks"] if r["status"] == "fail"]
    return {"exit": p.returncode, "failed": failed, "stdout": p.stdout}


def main() -> None:
    good = [frame(), frame()]
    cases: dict[str, Path] = {}
    cases["good"] = write("critic_good_run", good, meta())

    a = [x.copy() for x in good]; a[0][12, 12, 3] = 128
    cases["1"] = write("critic_alpha_run", a, meta())
    a = [x.copy() for x in good]; a[0][12, 12, :3] = (1, 2, 3)
    cases["2"] = write("critic_palette_run", a, meta())
    bad_meta = meta(); bad_meta["frameHeight"] = H - 1
    cases["3"] = write("critic_size_run", good, bad_meta)
    cases["4"] = write("critic_baseline_run", [frame(), frame(2, 19)], meta())
    cases["5"] = write("critic_height_run", [frame(), frame(0, 20)], meta())
    a = [x.copy() for x in good]; a[0][12, 0] = (*OTHER, 255)
    cases["6"] = write("critic_stray_run", a, meta())
    a = [x.copy() for x in good]
    for index, colour in enumerate(PALETTE[:25]):
        a[0][5 + index // 5, 6 + index % 5, :3] = colour
    cases["7"] = write("critic_colours_run", a, meta())
    a = [x.copy() for x in good]
    for f in a:
        f[f[..., 3] > 0, :3] = FILL
    cases["8"] = write("critic_outline_run", a, meta())

    small = np.zeros((180, 320, 4), dtype=np.uint8)
    for y in range(180):
        for x in range(320):
            small[y, x] = (*(FILL if (x // 8 + y // 8) % 2 else INK), 255)
    reference = Image.fromarray(small, "RGBA").resize((640, 360), Image.Resampling.NEAREST)
    reference_path = OUT / "reference" / "R99-critic.desktop.png"
    reference_path.parent.mkdir(exist_ok=True)
    reference.save(reference_path)
    cases["9"] = reference_path

    results = {key: run(path) for key, path in cases.items()}
    expected = {str(i): [i] for i in range(1, 10)}
    expected["good"] = []
    failures = {key: value["failed"] for key, value in results.items() if value["failed"] != expected[key] or value["exit"] != (0 if key == "good" else 1)}
    (OUT / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"expected": expected, "actual": {key: value["failed"] for key, value in results.items()}, "mismatches": failures}, indent=2))
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
