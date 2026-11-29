"""Prepare the generated logo sheets and run them through the pixel pipeline (task 11).

Raw generations are gpt-image-2 on flat magenta (assets/_raw/task-20261129-11, git-ignored; prompts in assets/prompts/task-20261129-11).
Prep steps, all on the raw image:
  1. delete small detached blobs (generated steam curls sit on the key colour and break up when keyed; logo_steam.py draws them back in code),
  2. recolour the "24 JAM" badge fill (nearly the key colour) to neon-pink so keying does not eat it,
  3. for the compact mark, paint the badge out.
Then scripts/assets/process.py keys, snaps, locks to the master palette and writes the sheet + JSON.

Usage: python scripts/assets/uikit/build_logos.py --raw <dir with logo_large_take1.png and logo_small_take1.png> [--out-dir assets/ui]
"""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts" / "assets"))
from pixelart.palette import srgb_to_oklab  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from logo_steam import add_steam  # noqa: E402

KEY = (255, 0, 255)
NEON_PINK = (255, 95, 162)


def key_close(rgb: np.ndarray, tol: float = 0.12) -> np.ndarray:
    k = srgb_to_oklab(np.array(KEY, dtype=np.uint8))
    return np.linalg.norm(srgb_to_oklab(rgb) - k, axis=2) < tol


def drop_small_blobs(rgb: np.ndarray, max_area: int = 3000) -> np.ndarray:
    """Paint over detached blobs smaller than max_area (steam curls)."""
    out = rgb.copy()
    solid = ~key_close(rgb, 0.3)
    labels, n = ndimage.label(solid, structure=np.ones((3, 3)))
    sizes = np.bincount(labels.ravel(), minlength=n + 1)
    for lab in np.nonzero((sizes > 0) & (sizes < max_area))[0]:
        if lab == 0:
            continue
        mask = ndimage.binary_dilation(labels == lab, iterations=5)
        out[mask] = KEY
    return out


def recolour_badge(rgb: np.ndarray) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Find the big enclosed key-like pocket (the badge fill) and recolour it plus the pockets inside its box."""
    out = rgb.copy()
    close = key_close(rgb)
    labels, n = ndimage.label(close)
    sizes = np.bincount(labels.ravel(), minlength=n + 1)
    border = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    sizes[border] = 0
    sizes[0] = 0
    badge = int(sizes.argmax())
    ys, xs = np.nonzero(labels == badge)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    box = np.zeros(close.shape, dtype=bool)
    box[y0 : y1 + 1, x0 : x1 + 1] = True
    inside = box & close & ~np.isin(labels, border[border > 0])
    out[inside] = NEON_PINK
    return out, (x0, y0, x1, y1)


def run_process(src: Path, name: str, size: str, out_dir: Path, report_dir: Path | None, extra: list[str]) -> None:
    cmd = [sys.executable, str(REPO / "scripts" / "assets" / "process.py"), str(src), "--name", name, "--frame-size", size,
           "--key", "magenta", "--key-enclosed", "5000", "--margin", "0", "--out-dir", str(out_dir), "--overwrite", *extra]
    if report_dir is not None:
        cmd += ["--report", str(report_dir / f"{name}.process.json")]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)


def drop_specks(png: Path, min_area: int = 30) -> None:
    """Remove small detached opaque islands left by glow and steam fringes."""
    img = np.array(Image.open(png).convert("RGBA"))
    labels, n = ndimage.label(img[..., 3] > 0, structure=np.ones((3, 3)))
    sizes = np.bincount(labels.ravel(), minlength=n + 1)
    for lab in np.nonzero((sizes > 0) & (sizes < min_area))[0]:
        if lab:
            img[labels == lab] = 0
    Image.fromarray(img, "RGBA").save(png, optimize=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--out-dir", type=Path, default=REPO / "assets" / "ui")
    ap.add_argument("--report-dir", type=Path, default=None)
    ap.add_argument("--work", type=Path, default=REPO / "assets" / "_raw" / "task-20261129-11-prep")
    args = ap.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.report_dir:
        args.report_dir.mkdir(parents=True, exist_ok=True)

    big = np.array(Image.open(args.raw / "logo_large_take1.png").convert("RGB"))
    big = drop_small_blobs(big)
    big, (bx0, by0, bx1, by1) = recolour_badge(big)
    Image.fromarray(big).save(args.work / "logo_large_prep.png")
    run_process(args.work / "logo_large_prep.png", "logo_large", "320x120", args.out_dir, args.report_dir, [])

    # Compact stacked mark: same art with the badge painted out.
    compact = big.copy()
    compact[by0 - 6 : by1 + 8, :] = KEY
    Image.fromarray(compact).save(args.work / "logo_small_prep.png")
    run_process(args.work / "logo_small_prep.png", "logo_small", "120x40", args.out_dir, args.report_dir, [])

    # One-line wordmark for the loading and HUD corners.
    word = drop_small_blobs(np.array(Image.open(args.raw / "logo_small_take1.png").convert("RGB")))
    Image.fromarray(word).save(args.work / "logo_wordmark_prep.png")
    run_process(args.work / "logo_wordmark_prep.png", "logo_wordmark", "160x24", args.out_dir, args.report_dir, [])
    for name in ("logo_large", "logo_small", "logo_wordmark"):
        drop_specks(args.out_dir / f"{name}.png")
    add_steam(args.out_dir)  # generated steam does not survive keying, so the large and small logos get code-drawn curls
    print("logos written to", args.out_dir)


if __name__ == "__main__":
    main()
