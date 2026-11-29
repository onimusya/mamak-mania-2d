"""Asset kinds, naming and the sheet JSON (DESIGN.md sections 3, 15.1 and 15.2)."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

KINDS = ("character", "item", "hazard", "vfx", "icon", "ui", "logo", "background", "reference")

# DESIGN section 3: characters <= 24 colours per frame, items <= 16. The other kinds are not
# specified there; these limits are this pipeline's choice (see assets/README.md).
COLOUR_LIMITS: dict[str, int | None] = {
    "character": 24, "item": 16, "hazard": 16, "vfx": 16, "icon": 16, "ui": 32, "logo": 32,
    "background": None, "reference": None,
}

PREFIX_KINDS = {"item": "item", "hazard": "hazard", "vfx": "vfx", "icon": "icon", "ui": "ui", "logo": "logo", "bg": "background"}

REFERENCE_SIZES = {"desktop": (640, 360), "phone": (794, 360), "portrait": (195, 332)}

# Character animations whose feet leave the ground; check 4 does not apply to them unless the JSON says `ground`.
AIRBORNE = {"jump_up", "fall", "dive", "faint", "celebrate"}

REQUIRED_KEYS = ("frameWidth", "frameHeight", "frames", "fps", "loop", "anchor", "squashFrames")


def infer_kind(path: Path) -> str | None:
    """Kind from DESIGN section 15.1 names: folder `characters/`, prefixes item_, hazard_, vfx_, icon_, ui_, bg_, logo_."""
    name = path.name
    if re.search(r"\.(desktop|phone|portrait)\.png$", name):
        return "reference"
    prefix = path.stem.split("_", 1)[0]
    if prefix in PREFIX_KINDS:
        return PREFIX_KINDS[prefix]
    if "characters" in {p.lower() for p in path.parts}:
        return "character"
    return None


def animation_of(stem: str) -> str:
    """`ali_run` -> `run`, `ali_jump_up` -> `jump_up`."""
    return stem.split("_", 1)[1] if "_" in stem else stem


def is_ground(kind: str, stem: str, meta: dict | None) -> bool:
    """Does check 4 (feet baseline) apply? JSON `ground` wins; otherwise ground characters only."""
    if meta is not None and isinstance(meta.get("ground"), bool):
        return bool(meta["ground"])
    return kind == "character" and animation_of(stem) not in AIRBORNE


def json_path(png: Path) -> Path:
    return png.with_suffix(".json")


def read_meta(png: Path) -> dict | None:
    path = json_path(png)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def validate_meta(meta: object) -> list[str]:
    """Problems with a sheet JSON against DESIGN section 15.2 (empty list = valid)."""
    if not isinstance(meta, dict):
        return ["JSON is not an object"]
    problems = [f"missing key '{k}'" for k in REQUIRED_KEYS if k not in meta]
    if problems:
        return problems
    for key in ("frameWidth", "frameHeight", "frames"):
        if not isinstance(meta[key], int) or isinstance(meta[key], bool) or meta[key] < 1:
            problems.append(f"'{key}' must be a positive integer")
    if not isinstance(meta["fps"], (int, float)) or isinstance(meta["fps"], bool) or not math.isfinite(meta["fps"]) or meta["fps"] <= 0:
        problems.append("'fps' must be a finite positive number")
    if not isinstance(meta["loop"], bool):
        problems.append("'loop' must be true or false")
    anchor = meta["anchor"]
    if not (isinstance(anchor, dict)
            and all(isinstance(anchor.get(k), (int, float)) and math.isfinite(anchor[k]) for k in ("x", "y"))):
        problems.append("'anchor' must be {x, y} finite numbers")
    squash = meta["squashFrames"]
    if not (isinstance(squash, list) and all(isinstance(i, int) for i in squash)):
        problems.append("'squashFrames' must be a list of frame indices")
    elif isinstance(meta["frames"], int) and any(i < 0 or i >= meta["frames"] for i in squash):
        problems.append("'squashFrames' has an index outside 0..frames-1")
    return problems


def build_meta(frame_w: int, frame_h: int, frames: int, fps: float, loop: bool, anchor: tuple[float, float],
               squash: list[int], ground: bool | None = None) -> dict:
    meta: dict = {
        "frameWidth": frame_w, "frameHeight": frame_h, "frames": frames,
        "fps": int(fps) if float(fps).is_integer() else fps, "loop": loop,
        "anchor": {"x": anchor[0], "y": anchor[1]}, "squashFrames": squash,
    }
    if ground is not None:
        meta["ground"] = ground
    return meta
