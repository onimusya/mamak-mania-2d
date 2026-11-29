#!/usr/bin/env python3
"""Run open-source AI-pixel-art cleanup tools on the same samples (task 05 research).

Reproduces docs/research/pixel-pipeline.md. The third-party tools are cloned into
the git-ignored `.research/pixel-pipeline/` and run from a throw-away virtualenv;
nothing from them is vendored into the game repo.

Usage (from the repo root):
  python -m venv .research/venv
  .research/venv/Scripts/python -m pip install numpy scipy opencv-python-headless pillow \
      pyyaml tqdm av scikit-image scikit-learn typer pydantic fastapi
  git clone --depth 1 <repo> .research/pixel-pipeline/<name>      (see the research doc)
  .research/venv/Scripts/python scripts/assets/research/compare_tools.py \
      --samples assets/_raw/task-20261129-05 --out progress/evidence/task-20261129-05/research

Outputs per tool and sample: the native-grid PNG, plus `summary.json` and one
side-by-side `compare-<sample>.png` (source | tools, nearest-neighbour).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO / ".research" / "pixel-pipeline"
SAMPLES = ("sample-character-strip", "sample-item", "sample-background-strip", "sample-ui-panel")
KEYED = {"sample-character-strip", "sample-item", "sample-ui-panel"}  # magenta background


def master_palette() -> np.ndarray:
    sys.path.insert(0, str(REPO / "scripts" / "assets"))
    from pixelart.palette import load_palette  # noqa: PLC0415

    return load_palette()


def oklab(rgb: np.ndarray) -> np.ndarray:
    from pixelart.palette import srgb_to_oklab  # noqa: PLC0415

    return srgb_to_oklab(rgb)


def count_colours(rgba: np.ndarray) -> int:
    opaque = rgba[..., 3] > 127
    return int(len(np.unique(rgba[..., :3][opaque].reshape(-1, 3), axis=0)))


def recon_error(source_rgb: np.ndarray, native_rgba: np.ndarray) -> float:
    """Mean OKLab distance (x100) between the source and the nearest-neighbour upscaled output,
    over the pixels the output keeps opaque. Lower is a more faithful grid snap."""
    h, w = source_rgb.shape[:2]
    up = np.asarray(Image.fromarray(native_rgba, "RGBA").resize((w, h), Image.Resampling.NEAREST))
    mask = up[..., 3] > 127
    if not mask.any():
        return float("nan")
    a = oklab(source_rgb[mask])
    b = oklab(up[..., :3][mask])
    return float(np.sqrt(((a - b) ** 2).sum(axis=1)).mean() * 100.0)


def key_magenta(native_rgba: np.ndarray) -> np.ndarray:
    """Shared fallback for tools with no background removal: clear magenta-ish pixels."""
    out = native_rgba.copy()
    r, g, b = (out[..., i].astype(int) for i in range(3))
    magenta = (r > 170) & (b > 170) & (g < 110)
    out[magenta, 3] = 0
    return out


# --- tool adapters: each returns (native RGBA ndarray, info dict) -------------------------------

def run_ppa(src: Path, sample: str):
    sys.path.insert(0, str(TOOLS_DIR / "proper-pixel-art"))
    from proper_pixel_art import pixelate  # noqa: PLC0415
    from proper_pixel_art.config import PixelateConfig  # noqa: PLC0415

    cfg = PixelateConfig(transparent_background=sample in KEYED)
    res = pixelate(Image.open(src), cfg)
    arr = np.asarray(res.image.convert("RGBA"))
    return arr, {"pixel_width_src": round(res.pixel_width / res.upscale_factor, 2), "own_bg": sample in KEYED}


def run_pixel_perfect(src: Path, sample: str):
    sys.path.insert(0, str(TOOLS_DIR / "pixel-perfect" / "src"))
    from pixelperfect.pipeline import PipelineParams, restore  # noqa: PLC0415

    rgb = np.asarray(Image.open(src).convert("RGB"))
    res = restore(rgb, PipelineParams())
    arr = res.native
    if arr.shape[2] == 3:
        arr = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
    arr = key_magenta(arr) if sample in KEYED else arr
    return arr, {"grid": [int(res.nx), int(res.ny)], "own_bg": False}


def run_perfectpixel(src: Path, sample: str):
    sys.path.insert(0, str(TOOLS_DIR / "perfectPixel" / "src"))
    from perfect_pixel import get_perfect_pixel  # noqa: PLC0415

    rgb = np.asarray(Image.open(src).convert("RGB"))
    w, h, out = get_perfect_pixel(rgb, sample_method="majority")
    arr = np.dstack([out[..., :3], np.full(out.shape[:2], 255, np.uint8)])
    arr = key_magenta(arr) if sample in KEYED else arr
    return arr, {"grid": [int(w), int(h)], "own_bg": False}


def run_pixelwright(src: Path, sample: str, workdir: Path, palette_hex: Path):
    pxw = TOOLS_DIR / "pixelwright" / "skills" / "pixelwright" / "scripts" / "pxw.py"
    recipe = {
        "id": sample,
        "input": str(src),
        "background": {"key": "magenta", "ramp": [35, 90]} if sample in KEYED else "none",
        "palette": str(palette_hex),
        "clean": {"alpha": 128, "orphans": True},
    }
    workdir.mkdir(parents=True, exist_ok=True)
    recipe_path = workdir / f"{sample}.recipe.json"
    recipe_path.write_text(json.dumps(recipe), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(pxw), "make", "--no-aw", "--root", str(REPO), str(recipe_path), str(workdir)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out = workdir / f"{sample}.png"
    if not out.exists():
        raise RuntimeError(f"pxw make failed: {proc.stdout[-400:]} {proc.stderr[-400:]}")
    info = {"own_bg": sample in KEYED, "own_palette": True}
    meta = workdir / f"{sample}.make.json"
    if meta.exists():
        data = json.loads(meta.read_text(encoding="utf-8"))
        info["make"] = {k: data[k] for k in list(data)[:6] if not isinstance(data[k], (dict, list)) or k in ("snap",)}
    return np.asarray(Image.open(out).convert("RGBA")), info


def run_ours(src: Path, sample: str):
    """This repo's grid snap (scripts/assets/pixelart) with the same keyed background and master palette lock."""
    sys.path.insert(0, str(REPO / "scripts" / "assets"))
    from pixelart import bg as bgmod, grid as gridmod  # noqa: PLC0415
    from pixelart.palette import Palette  # noqa: PLC0415

    rgb = np.asarray(Image.open(src).convert("RGB"))
    opaque, key = bgmod.source_opacity(rgb, "magenta" if sample in KEYED else "none")
    found = gridmod.detect_grid(rgb, opaque if key else None)
    native, native_opaque = gridmod.snap(rgb, opaque, found)
    if key:
        native_opaque = bgmod.defringe(native, native_opaque, key, tol=0.15)
    locked = Palette().lock(native)
    arr = np.dstack([locked, np.where(native_opaque, 255, 0).astype(np.uint8)])
    return arr, {"grid": found.as_dict(), "own_bg": True, "own_palette": True}


def montage(source: Image.Image, results: dict[str, np.ndarray], height: int = 360) -> Image.Image:
    from PIL import ImageDraw  # noqa: PLC0415

    labels = ["source"] + list(results)
    panels = []
    src = source.convert("RGB")
    panels.append(src.resize((max(1, round(src.width * height / src.height)), height), Image.Resampling.LANCZOS))
    for arr in results.values():
        img = Image.fromarray(arr, "RGBA")
        scale = max(1, height // img.height)
        scaled = img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)
        if scaled.height != height:
            scaled = scaled.resize((max(1, round(scaled.width * height / scaled.height)), height), Image.Resampling.NEAREST)
        bg = Image.new("RGBA", scaled.size, (60, 60, 70, 255))
        bg.alpha_composite(scaled)
        panels.append(bg.convert("RGB"))
    bar = 18
    sheet = Image.new("RGB", (sum(p.width for p in panels) + 6 * (len(panels) - 1), height + bar), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    x = 0
    for label, panel in zip(labels, panels):
        sheet.paste(panel, (x, bar))
        draw.text((x + 4, 3), label, fill=(0, 0, 0))
        x += panel.width + 6
    return sheet


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--samples", type=Path, default=REPO / "assets" / "_raw" / "task-20261129-05")
    ap.add_argument("--out", type=Path, default=REPO / "progress" / "evidence" / "task-20261129-05" / "research")
    args = ap.parse_args()

    palette = master_palette()
    args.out.mkdir(parents=True, exist_ok=True)
    palette_hex = args.out / "_master-palette.hex"
    palette_hex.write_text("\n".join(f"{r:02x}{g:02x}{b:02x}" for r, g, b in palette) + "\n", encoding="utf-8")

    tools = {
        "proper-pixel-art": lambda s, n: run_ppa(s, n),
        "pixel-perfect": lambda s, n: run_pixel_perfect(s, n),
        "perfectPixel": lambda s, n: run_perfectpixel(s, n),
        "pixelwright": lambda s, n: run_pixelwright(s, n, Path(tempfile.mkdtemp(prefix="pxw-")), palette_hex),
        "ours": lambda s, n: run_ours(s, n),
    }
    summary: dict = {}
    for sample in SAMPLES:
        src = args.samples / f"{sample}.png"
        source_rgb = np.asarray(Image.open(src).convert("RGB"))
        outputs: dict[str, np.ndarray] = {}
        summary[sample] = {"source": list(Image.open(src).size)}
        for name, fn in tools.items():
            t0 = time.perf_counter()
            try:
                arr, info = fn(src, sample)
            except Exception as exc:  # noqa: BLE001 - record the failure, keep going
                summary[sample][name] = {"error": f"{type(exc).__name__}: {exc}"[:300]}
                continue
            seconds = time.perf_counter() - t0
            folder = args.out / name
            folder.mkdir(parents=True, exist_ok=True)
            Image.fromarray(arr, "RGBA").save(folder / f"{sample}.png", optimize=True)
            outputs[name] = arr
            on_palette = 0.0
            opaque = arr[..., 3] > 127
            if opaque.any():
                px = arr[..., :3][opaque]
                lab, pal = oklab(px), oklab(palette)
                dist = np.sqrt(((lab[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
                on_palette = float((dist < 1e-3).mean())
            summary[sample][name] = {
                "output": [int(arr.shape[1]), int(arr.shape[0])],
                "colours": count_colours(arr),
                "fraction_on_master_palette": round(on_palette, 4),
                "alpha_values": sorted({int(v) for v in np.unique(arr[..., 3])})[:6],
                "recon_error_oklab_x100": round(recon_error(source_rgb, arr), 3),
                "seconds": round(seconds, 2),
                **info,
            }
        montage(Image.open(src), outputs).save(args.out / f"compare-{sample}.png", optimize=True)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
