"""The nine automated asset checks of DESIGN.md section 15.3."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from . import analysis, grid as gridmod, meta as metamod
from .palette import Palette, pack, unpack

PASS, FAIL, NA = "pass", "fail", "n/a"

NAMES = {
    1: "alpha is binary (0 or 255)",
    2: "every opaque colour is in the master palette",
    3: "image size equals frame size x frame count",
    4: "ground animations keep the feet baseline on one row",
    5: "silhouette height varies at most 2 px between frames (squash frames excepted)",
    6: "no stray single pixels (sparkle VFX excepted)",
    7: "colour count per frame within the limit",
    8: "at least 90% of silhouette edge pixels use an outline or darkest-shade colour",
    9: "reference screens are true pixel art at their logical size (grid check at scale 1)",
}

HEIGHT_TOLERANCE = 2
OUTLINE_SHARE = 0.90
MAX_LISTED = 5
BACKGROUND_CANVAS = (864, 360)

OUTLINE_KINDS = ("character", "item", "hazard", "icon", "ui")
STRAY_KINDS = ("character", "item", "hazard", "vfx", "icon", "ui", "logo")
HEIGHT_KINDS = ("character", "item", "hazard")


@dataclass
class CheckResult:
    id: int
    status: str
    problems: list[str] = field(default_factory=list)
    detail: dict = field(default_factory=dict)

    @property
    def name(self) -> str:
        return NAMES[self.id]

    def as_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "status": self.status, "problems": self.problems, "detail": self.detail}


@dataclass
class SheetReport:
    path: str
    kind: str | None
    results: list[CheckResult]
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and all(r.status != FAIL for r in self.results)

    def as_dict(self) -> dict:
        return {"file": self.path, "kind": self.kind, "ok": self.ok, "error": self.error,
                "checks": [r.as_dict() for r in self.results]}


@dataclass
class Sheet:
    path: Path
    rgba: np.ndarray
    meta: dict | None
    kind: str
    logical: tuple[int, int] | None
    palette: Palette

    @property
    def stem(self) -> str:
        return self.path.stem

    @property
    def frame_count(self) -> int:
        return int(self.meta["frames"]) if self.meta and isinstance(self.meta.get("frames"), int) and self.meta["frames"] > 0 else 1

    def frames(self) -> list[np.ndarray]:
        """RGBA frames cut from the strip by the JSON; a sheet without JSON is one frame."""
        h, w = self.rgba.shape[:2]
        n = self.frame_count
        fw = int(self.meta["frameWidth"]) if self.meta and isinstance(self.meta.get("frameWidth"), int) and self.meta["frameWidth"] > 0 else w // n
        fw = max(1, fw)
        return [self.rgba[:, i * fw : (i + 1) * fw] for i in range(n)]

    @property
    def squash(self) -> set[int]:
        if self.meta and isinstance(self.meta.get("squashFrames"), list):
            return {i for i in self.meta["squashFrames"] if isinstance(i, int)}
        return set()


def _hex(rgb: np.ndarray) -> str:
    return "#%02X%02X%02X" % tuple(int(v) for v in rgb)


def check_alpha(s: Sheet) -> CheckResult:
    alpha = s.rgba[..., 3]
    soft = (alpha != 0) & (alpha != 255)
    if soft.any():
        values = sorted({int(v) for v in np.unique(alpha[soft])})[:MAX_LISTED]
        return CheckResult(1, FAIL, [f"{int(soft.sum())} pixels have alpha other than 0 or 255 (e.g. {values})"], {"softPixels": int(soft.sum())})
    return CheckResult(1, PASS, detail={"softPixels": 0})


def check_palette(s: Sheet) -> CheckResult:
    opaque = s.rgba[..., 3] > 0
    packed = pack(s.rgba[..., :3][opaque])
    uniq, counts = np.unique(packed, return_counts=True)
    outside = ~s.palette.contains(uniq)
    if outside.any():
        order = np.argsort(-counts[outside])[:MAX_LISTED]
        listed = [f"{_hex(unpack(uniq[outside][i]))} x{int(counts[outside][i])}" for i in order]
        return CheckResult(2, FAIL, [f"{int(outside.sum())} colours outside the master palette, e.g. {', '.join(listed)}"],
                           {"coloursUsed": int(len(uniq)), "outside": int(outside.sum())})
    return CheckResult(2, PASS, detail={"coloursUsed": int(len(uniq)), "outside": 0})


def check_size(s: Sheet) -> CheckResult:
    h, w = s.rgba.shape[:2]
    if s.kind == "reference":
        return CheckResult(3, NA)
    if s.meta is None:
        if s.kind == "background":
            ok = (w, h) == BACKGROUND_CANVAS or (h == BACKGROUND_CANVAS[1] and w >= 16)
            if ok:
                return CheckResult(3, PASS, detail={"size": [w, h], "note": "no JSON; canvas or tileable strip height"})
            return CheckResult(3, FAIL, [f"background is {w}x{h}; expected {BACKGROUND_CANVAS[0]}x{BACKGROUND_CANVAS[1]} or a strip {BACKGROUND_CANVAS[1]} px high"])
        return CheckResult(3, FAIL, [f"no sheet JSON next to {s.path.name} (DESIGN section 15.2)"])
    problems = metamod.validate_meta(s.meta)
    if problems:
        return CheckResult(3, FAIL, [f"JSON: {p}" for p in problems])
    fw, fh, n = s.meta["frameWidth"], s.meta["frameHeight"], s.meta["frames"]
    if (w, h) != (fw * n, fh):
        return CheckResult(3, FAIL, [f"image is {w}x{h}; JSON says {fw}x{fh} x {n} frames = {fw * n}x{fh}"],
                           {"size": [w, h], "expected": [fw * n, fh]})
    return CheckResult(3, PASS, detail={"size": [w, h], "frames": n})


def _frame_rows(s: Sheet):
    return [analysis.silhouette_rows(f[..., 3] > 0) for f in s.frames()]


def check_baseline(s: Sheet) -> CheckResult:
    if s.frame_count < 2 or not metamod.is_ground(s.kind, s.stem, s.meta):
        return CheckResult(4, NA)
    rows = _frame_rows(s)
    empty = [i for i, r in enumerate(rows) if r is None]
    if empty:
        return CheckResult(4, FAIL, [f"frames {empty} are empty"])
    bottoms = [r[1] for r in rows]  # type: ignore[index]
    if len(set(bottoms)) > 1:
        return CheckResult(4, FAIL, [f"feet baseline differs: bottom rows per frame {bottoms}"], {"bottomRows": bottoms})
    return CheckResult(4, PASS, detail={"bottomRows": bottoms})


def check_height(s: Sheet) -> CheckResult:
    if s.frame_count < 2 or s.kind not in HEIGHT_KINDS:
        return CheckResult(5, NA)
    rows = _frame_rows(s)
    empty = [i for i, r in enumerate(rows) if r is None]
    if empty:
        return CheckResult(5, FAIL, [f"frames {empty} are empty"])
    heights = [r[1] - r[0] + 1 for r in rows]  # type: ignore[index]
    steady = [h for i, h in enumerate(heights) if i not in s.squash]
    spread = (max(steady) - min(steady)) if steady else 0
    detail = {"heights": heights, "squashFrames": sorted(s.squash), "spread": spread}
    if spread > HEIGHT_TOLERANCE:
        return CheckResult(5, FAIL, [f"silhouette heights {heights} differ by {spread} px (limit {HEIGHT_TOLERANCE}, squash frames {sorted(s.squash)} excepted)"], detail)
    return CheckResult(5, PASS, detail=detail)


def check_strays(s: Sheet) -> CheckResult:
    if s.kind not in STRAY_KINDS or (s.kind == "vfx" and "spark" in s.stem):
        return CheckResult(6, NA)
    found = []
    for i, f in enumerate(s.frames()):
        ys, xs = np.nonzero(analysis.stray_pixels(f[..., 3] > 0))
        found += [f"frame {i} at ({int(x)},{int(y)})" for x, y in zip(xs, ys)]
    if found:
        return CheckResult(6, FAIL, [f"{len(found)} single-pixel islands: {', '.join(found[:MAX_LISTED])}"], {"strays": len(found)})
    return CheckResult(6, PASS, detail={"strays": 0})


def check_colour_count(s: Sheet) -> CheckResult:
    limit = metamod.COLOUR_LIMITS.get(s.kind)
    if limit is None:
        return CheckResult(7, NA)
    counts = []
    for f in s.frames():
        opaque = f[..., 3] > 0
        counts.append(int(len(np.unique(pack(f[..., :3][opaque])))) if opaque.any() else 0)
    detail = {"limit": limit, "perFrame": counts}
    over = [f"frame {i}: {c}" for i, c in enumerate(counts) if c > limit]
    if over:
        return CheckResult(7, FAIL, [f"over the {limit}-colour limit for {s.kind}: {', '.join(over)}"], detail)
    return CheckResult(7, PASS, detail=detail)


def check_outline(s: Sheet) -> CheckResult:
    if s.kind not in OUTLINE_KINDS:
        return CheckResult(8, NA)
    if s.meta is not None and s.meta.get("tile") is True:
        return CheckResult(8, NA)  # seamless tile or trim: its edges are seams, not a silhouette
    shares, problems = [], []
    for i, f in enumerate(s.frames()):
        opaque = f[..., 3] > 0
        if not opaque.any():
            continue
        edge, ok = analysis.outline_ok(f[..., :3], opaque, s.palette)
        share = float(ok.sum() / max(1, edge.sum()))
        shares.append(round(share, 4))
        if share < OUTLINE_SHARE:
            problems.append(f"frame {i}: {share:.1%} of {int(edge.sum())} edge pixels use an outline or darkest shade")
    detail = {"sharePerFrame": shares, "required": OUTLINE_SHARE}
    if problems:
        return CheckResult(8, FAIL, problems, detail)
    return CheckResult(8, PASS, detail=detail)


def check_reference(s: Sheet) -> CheckResult:
    if s.kind != "reference":
        return CheckResult(9, NA)
    h, w = s.rgba.shape[:2]
    problems = []
    if s.logical is None:
        problems.append("logical size unknown: name the file *.desktop.png, *.phone.png or *.portrait.png, or pass --logical WxH")
    elif (w, h) != s.logical:
        problems.append(f"size {w}x{h} is not the logical size {s.logical[0]}x{s.logical[1]}")
    block = gridmod.is_upscaled(s.rgba[..., :3])
    if block is not None:
        problems.append(f"image is a {block[0]}x nearest-neighbour enlargement (blocks align at offset {block[1]},{block[2]}); the grid check fails at scale 1")
    return CheckResult(9, FAIL if problems else PASS, problems, {"size": [w, h], "logical": list(s.logical) if s.logical else None})


CHECKS: list[tuple[int, Callable[[Sheet], CheckResult]]] = [
    (1, check_alpha), (2, check_palette), (3, check_size), (4, check_baseline), (5, check_height),
    (6, check_strays), (7, check_colour_count), (8, check_outline), (9, check_reference),
]


def load_sheet(path: Path, kind: str | None, logical: tuple[int, int] | None, palette: Palette) -> Sheet:
    kind = kind or metamod.infer_kind(path)
    if kind is None:
        raise ValueError("cannot tell the asset kind from the name; pass --kind")
    if kind == "reference" and logical is None:
        import re  # noqa: PLC0415
        m = re.search(r"\.(desktop|phone|portrait)\.png$", path.name)
        logical = metamod.REFERENCE_SIZES[m.group(1)] if m else None
    with Image.open(path) as image:
        rgba = np.asarray(image.convert("RGBA"))
    meta = None
    json_file = metamod.json_path(path)
    if json_file.exists():
        try:
            meta = json.loads(json_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            meta = {"_invalid": str(exc)}
    return Sheet(path, rgba, meta, kind, logical, palette)


def check_sheet(path: Path, kind: str | None = None, logical: tuple[int, int] | None = None,
                palette: Palette | None = None) -> SheetReport:
    palette = palette or Palette()
    try:
        sheet = load_sheet(path, kind, logical, palette)
    except (ValueError, OSError) as exc:
        return SheetReport(str(path), kind, [], error=str(exc))
    if sheet.meta is not None and "_invalid" in sheet.meta:
        results = [CheckResult(i, NA) for i, _ in CHECKS]
        results[2] = CheckResult(3, FAIL, [f"JSON is not valid: {sheet.meta['_invalid']}"])
        return SheetReport(str(path), sheet.kind, results)
    return SheetReport(str(path), sheet.kind, [fn(sheet) for _, fn in CHECKS])


def format_report(report: SheetReport) -> str:
    lines = [f"{'PASS' if report.ok else 'FAIL'}  {report.path}  ({report.kind or 'unknown kind'})"]
    if report.error:
        lines.append(f"      error: {report.error}")
    for r in report.results:
        tag = {PASS: "ok  ", FAIL: "FAIL", NA: "n/a "}[r.status]
        lines.append(f"  [{tag}] {r.id}. {r.name}")
        for p in r.problems:
            lines.append(f"         - {p}")
    return "\n".join(lines)
