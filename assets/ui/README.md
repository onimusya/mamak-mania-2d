# UI kit (task 11)

Panels, buttons, controls, icons, touch buttons, cursor, callout word art and logos in the approved style (DESIGN section 9). Every PNG is a horizontal strip with a JSON next to it (DESIGN section 15.2 keys plus the extra keys below) and passes `python scripts/assets/check.py assets/ui`.

How it is made:
- Panels, buttons, controls, icons, touch buttons, cursor and callouts are drawn in code, pixel by pixel from master palette names: `python scripts/assets/uikit/build_ui.py`. The sources are `scripts/assets/uikit/widgets.py`, `icons.py` and `callouts.py`. Nothing is generated, so these cost $0 and can be regenerated exactly.
- The three logos start from gpt-image-2 art on magenta (`assets/prompts/task-20261129-11/`), go through the task 05 pipeline and are finished by `python scripts/assets/uikit/build_logos.py --raw assets/_raw/task-20261129-11`. The steam curls on `logo_large` and `logo_small` are code-drawn by `scripts/assets/uikit/logo_steam.py` (cream-1 body, dough-3 edge, only on transparent pixels, safe to run twice). The raw files are git-ignored.
- Fonts are in `assets/fonts/` (see its README). The UI kit sheet that shows everything together is `progress/evidence/task-20261129-11/ui-kit-sheet.png`, made by `python scripts/assets/uikit/kit_sheet.py` from these real files.

## Files

<!-- inventory:start -->
| File | Frame (px) | Frames | Notes |
|---|---|---|---|
| `icon_arrows.png` | 16x16 | 4 |  |
| `icon_check.png` | 16x16 | 1 |  |
| `icon_chef.png` | 16x16 | 3 |  |
| `icon_close.png` | 16x16 | 1 |  |
| `icon_combo_flame.png` | 16x16 | 1 |  |
| `icon_crown.png` | 16x16 | 1 |  |
| `icon_dive.png` | 16x16 | 1 |  |
| `icon_heart.png` | 16x16 | 2 |  |
| `icon_home.png` | 16x16 | 1 |  |
| `icon_jump.png` | 16x16 | 1 |  |
| `icon_lock.png` | 16x16 | 2 |  |
| `icon_meter.png` | 16x16 | 2 |  |
| `icon_music.png` | 16x16 | 2 |  |
| `icon_page_dot.png` | 16x16 | 2 |  |
| `icon_pause.png` | 16x16 | 1 |  |
| `icon_play.png` | 16x16 | 1 |  |
| `icon_retry.png` | 16x16 | 1 |  |
| `icon_settings.png` | 16x16 | 1 |  |
| `icon_sfx.png` | 16x16 | 2 |  |
| `icon_star.png` | 16x16 | 1 |  |
| `icon_trophy.png` | 16x16 | 1 |  |
| `icon_voice.png` | 16x16 | 2 |  |
| `logo_large.png` | 320x120 | 1 |  |
| `logo_small.png` | 120x40 | 1 |  |
| `logo_wordmark.png` | 160x24 | 1 |  |
| `ui_button_danger.png` | 38x30 | 5 | 9-slice 9/9/9/9 (l/r/t/b); normal / hover / pressed / focused / disabled |
| `ui_button_primary.png` | 38x30 | 5 | 9-slice 9/9/9/9 (l/r/t/b); normal / hover / pressed / focused / disabled |
| `ui_button_secondary.png` | 38x30 | 5 | 9-slice 9/9/9/9 (l/r/t/b); normal / hover / pressed / focused / disabled |
| `ui_callout_aiyo.png` | 72x28 | 1 | callout word |
| `ui_callout_alamak.png` | 110x36 | 1 | callout word |
| `ui_callout_chef_amuk.png` | 150x28 | 1 | callout word |
| `ui_callout_fuyoh.png` | 96x36 | 1 | callout word |
| `ui_callout_level_up.png` | 124x28 | 1 | callout word |
| `ui_callout_mantap.png` | 116x28 | 1 | callout word |
| `ui_callout_new_best.png` | 138x28 | 1 | callout word |
| `ui_callout_pedas.png` | 94x28 | 1 | callout word |
| `ui_callout_puas_hati.png` | 140x28 | 1 | callout word |
| `ui_callout_shiok.png` | 84x28 | 1 | callout word |
| `ui_callout_terbaik.png` | 112x28 | 1 | callout word |
| `ui_cursor_hand.png` | 16x16 | 2 | normal / pressed |
| `ui_cursor_hand_2x.png` | 32x32 | 2 | normal / pressed |
| `ui_panel_marble.png` | 20x20 | 1 | 9-slice 6/6/6/6 (l/r/t/b) |
| `ui_panel_receipt.png` | 20x20 | 1 | 9-slice 6/6/6/6 (l/r/t/b) |
| `ui_panel_songket.png` | 20x20 | 1 | 9-slice 6/6/6/6 (l/r/t/b) |
| `ui_panel_steel.png` | 20x20 | 1 | 9-slice 6/6/6/6 (l/r/t/b) |
| `ui_panel_steel_dark.png` | 20x20 | 1 | 9-slice 6/6/6/6 (l/r/t/b) |
| `ui_radio.png` | 16x16 | 2 | off / on |
| `ui_slider_knob.png` | 12x12 | 1 |  |
| `ui_slider_track.png` | 24x8 | 1 | 9-slice 4/4/0/0 (l/r/t/b) |
| `ui_tile_marble.png` | 32x32 | 1 | tile |
| `ui_toggle.png` | 28x16 | 2 | off / on |
| `ui_touch_dive.png` | 56x56 | 2 | normal / pressed |
| `ui_touch_jump.png` | 64x64 | 2 | normal / pressed |
| `ui_touch_left.png` | 56x56 | 2 | normal / pressed |
| `ui_touch_pause.png` | 24x24 | 2 | normal / pressed |
| `ui_touch_right.png` | 56x56 | 2 | normal / pressed |
| `ui_trim_dashes.png` | 4x1 | 1 | tile |
| `ui_trim_receipt_bottom.png` | 8x4 | 1 | tile |
| `ui_trim_receipt_top.png` | 8x4 | 1 | tile |
| `ui_trim_songket.png` | 8x5 | 1 | tile |
<!-- inventory:end -->

Extra JSON keys: `nineSlice {left,right,top,bottom}` (Phaser `add.nineslice` slice sizes), `states` (frame order), `tile` (seamless, repeat it; `check` skips the outline check for tiles because their edges are seams), `face` and `textColours` (panel fill and the text colours measured to pass 4.5:1), `textColour` (buttons), `hotspot` (cursor), `restOpacity` and `pressedOpacity` (touch buttons: DESIGN section 10, 75% at rest and 100% pressed).

## How to assemble

- **Panels** are 20x20 with 6 px corners, so use slices 6/6/6/6. Edge slices carry only stripes that run along the edge, so stretching them is safe. The patterned parts are separate trims:
  - Songket: tile `ui_trim_songket` (8x5) along the inside, 6 px from the top edge, and flipped vertically 6 px above the bottom edge.
  - Marble: tile `ui_tile_marble` (32x32) over the interior, inside the 6 px frame.
  - Receipt: the body has a flat 1 px ink edge. Tile `ui_trim_receipt_top` (8x4) so its last row overlaps the first body row, and `ui_trim_receipt_bottom` so its first row overlaps the last body row. Tile `ui_trim_dashes` (4x1) for the dotted separators.
  - Steel and steel dark need nothing extra. Steel dark (`steel-4`) is the HUD chip for light text.
- **Buttons** are strips of five frames (normal, hover, pressed, focused, disabled), 38x30 each. The body is 32x24 at (3, 3); the extra 3 px hold the 1 px hover lift, the 1 px press travel and the 2 px gold focus ring with its outline. Use slices 9/9/9/9 and make the button `w + 6` by `h + 6`, so the body is `w` by `h`. The focus ring pulse is a slow alpha tween in the engine. Disabled is the normal frame desaturated by 50% and snapped back to the palette.
- **Touch buttons** are 56x56 (left, right, dive) and 64x64 (jump), two frames each (normal, pressed), with pictograms and no text. `ui_touch_pause` is the 24x24 visual of the HUD pause button; give it a hit area of at least 48 CSS px.
- **Cursor**: `ui_cursor_hand` is 16x16 (normal, pressed). `ui_cursor_hand_2x` doubles every art pixel for CSS `cursor: url(...) 10 0`.
- **Callouts** are baked words. Pop, tilt, float and fade them in the engine as DESIGN section 9.5 says. CHEF AMUK! shakes at runtime.
- **Text** on all of these uses the bitmap fonts with a 1 px `ink-warm` drop shadow where the background is busy.

## Text colours measured on each panel

All pairs pass 4.5:1. The full table (every text sample on the kit sheet, from the rendered pixels) is `progress/evidence/task-20261129-11/contrast.md`.

| Surface | Fill | Text colours that pass | Lowest measured |
|---|---|---|---|
| Songket panel | `maroon-1` `#8C2A3C` | `gold-1` 7.41, `gold-2` 5.88, `text-light` | 5.88:1 |
| Steel panel | `steel-2` `#C5CED6` | `text-dark`, `ink-warm`, `ink-cool` | 9.09:1 |
| Steel dark panel | `steel-4` `#56616E` | `text-light` 5.86, `gold-1` 5.59, `bulb-core` | 5.59:1 |
| Marble and receipt | `cream-1` `#FFF1D6` | `text-dark`, `ink-warm` | 12.97:1 |
| Primary button | `red-3` `#8A2433` (hover), `maroon-2` (pressed) | `gold-1` | 7.82:1 |
| Secondary button | `steel-2`, `steel-1` (hover), `steel-3` (pressed) | `text-dark` | 4.98:1 (pressed) |
| Danger button | `maroon-2`, `maroon-1` (hover), `ink-warm` (pressed) | `gold-1` | 7.41:1 |

`gold-1` on `red-2` is 4.49:1 and `gold-2` on `red-2` is 3.56:1, so the primary button uses `red-3` for the face and keeps `red-2` for the highlight band. Disabled labels are exempt from the 4.5:1 rule (WCAG 1.4.3) and are measured only for reference.

## Regenerate

```
python scripts/assets/uikit/build_ui.py          # panels, buttons, controls, touch, cursor, icons, callouts
python scripts/assets/uikit/build_logos.py --raw assets/_raw/task-20261129-11
python scripts/assets/uikit/inventory.py          # refreshes the table above
python scripts/assets/check.py assets/ui
python scripts/assets/uikit/kit_sheet.py          # kit sheet and contrast measurements
```
