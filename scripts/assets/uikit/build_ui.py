"""Draw the code-made part of the UI kit into assets/ui (task 11).

Usage: python scripts/assets/uikit/build_ui.py [--out-dir assets/ui]
The logos are built separately by build_logos.py (they start from generated art); fonts by ../fonts/make_bitmap_fonts.py.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import widgets as W
import icons as I
import callouts as K
from common import REPO, write_sheet

NINE = lambda n: {"nineSlice": {"left": n, "right": n, "top": n, "bottom": n}}  # noqa: E731


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO / "assets" / "ui")
    out = ap.parse_args().out_dir
    out.mkdir(parents=True, exist_ok=True)

    # panels: 20x20, 6 px corners, 8 px stretchable middle
    panels = {
        "ui_panel_songket": (W.panel_songket(), "maroon-1", ["gold-1", "gold-2", "text-light"], "ui_trim_songket"),
        "ui_panel_steel": (W.panel_steel(), "steel-2", ["text-dark", "ink-warm", "ink-cool"], None),
        "ui_panel_steel_dark": (W.panel_steel_dark(), "steel-4", ["text-light", "steel-1", "gold-1", "bulb-core"], None),
        "ui_panel_marble": (W.panel_marble(), "cream-1", ["text-dark", "ink-warm", "maroon-1"], "ui_tile_marble"),
        "ui_panel_receipt": (W.panel_receipt(), "cream-1", ["text-dark", "ink-warm"], "ui_trim_receipt_top, ui_trim_receipt_bottom, ui_trim_dashes"),
    }
    for name, (img, face, text, trim) in panels.items():
        extra = {**NINE(6), "face": face, "textColours": text}
        if trim:
            extra["trims"] = trim
        write_sheet(img, name, out, extra)

    write_sheet(W.trim_songket(), "ui_trim_songket", out, {"tile": True, "note": "tile horizontally along the inside of ui_panel_songket (y = 6)"})
    write_sheet(W.trim_receipt(True), "ui_trim_receipt_top", out, {"tile": True, "note": "tile above the receipt body; teeth point up"})
    write_sheet(W.trim_receipt(False), "ui_trim_receipt_bottom", out, {"tile": True, "note": "tile below the receipt body; teeth point down"})
    write_sheet(W.trim_dashes(), "ui_trim_dashes", out, {"tile": True, "note": "dashed separator, tile horizontally"})
    write_sheet(W.tile_marble(), "ui_tile_marble", out, {"tile": True, "note": "seamless marble veins for the marble panel interior"})

    # buttons: 5 frames each (normal, hover, pressed, focused, disabled), body 32x24 inside a 36x28 frame
    text_on = {"primary": ("gold-1", "primary: gold-1 on red-3 and maroon-2 (gold-1 on red-2 is 4.49:1, so red-2 is only used for highlight bands)"),
               "secondary": ("text-dark", "secondary: text-dark on steel"),
               "danger": ("gold-1", "danger: gold-1 on maroon")}
    for style in ("primary", "secondary", "danger"):
        write_sheet(W.button_frames(style), f"ui_button_{style}", out, {
            **NINE(W.BTN_MARGIN + 6), "states": ["normal", "hover", "pressed", "focused", "disabled"],
            "body": {"x": W.BTN_MARGIN, "y": W.BTN_MARGIN, "w": W.BTN_W, "h": W.BTN_H},
            "textColour": text_on[style][0], "textNote": text_on[style][1]})

    write_sheet(W.toggle_frames(), "ui_toggle", out, {"states": ["off", "on"]})
    write_sheet(W.radio_frames(), "ui_radio", out, {"states": ["off", "on"]})
    write_sheet(W.slider_track(), "ui_slider_track", out, {"nineSlice": {"left": 4, "right": 4, "top": 0, "bottom": 0}})
    write_sheet(W.slider_knob(), "ui_slider_knob", out)

    # touch buttons: normal, pressed
    for name, frames in (("ui_touch_left", W.touch_left()), ("ui_touch_right", W.touch_right()), ("ui_touch_jump", W.touch_jump()),
                         ("ui_touch_dive", W.touch_dive()), ("ui_touch_pause", W.touch_pause())):
        write_sheet(frames, name, out, {"states": ["normal", "pressed"], "restOpacity": 0.75, "pressedOpacity": 1.0})

    # cursor: 16x16 frames and the 2x enlargement for CSS cursors
    cur = W.cursor_frames()
    write_sheet(cur, "ui_cursor_hand", out, {"states": ["normal", "pressed"], "hotspot": {"x": 5, "y": 0}}, anchor=(5, 0))
    write_sheet([W.scale2(f) for f in cur], "ui_cursor_hand_2x", out, {"states": ["normal", "pressed"], "hotspot": {"x": 10, "y": 0}, "note": "each art pixel doubled, for CSS cursor: url(...) 10 0"}, anchor=(10, 0))

    for name, frames in I.all_icons().items():
        write_sheet(frames, name, out)

    for name, img in K.all_callouts().items():
        write_sheet(img, name, out, {"callout": True})
    print("wrote", len(list(out.glob("*.png"))), "sheets to", out)


if __name__ == "__main__":
    main()
