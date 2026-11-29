# Assets

Source of truth for all art and audio. Specs, folder layout, naming, sheet format and automated checks are in `docs/DESIGN.md` sections 3, 4, 15 and 16. Generation rules are in `AGENTS.md` section 9.

| Folder | Holds |
|---|---|
| `reference/` | Reference screens R01-R16 (true logical size + @3x previews) and the contact sheet |
| `sprites/` | Character, item and VFX sheets with JSON; `_preview/` animated GIFs for critics |
| `backgrounds/` | Layered backgrounds for the Mamak interior, title exterior and Pasar Malam street |
| `ui/` | Panels, buttons, icons, logo, cursor, callouts, touch buttons (README inside: file table, how to assemble, measured text contrast) |
| `fonts/` | Jersey 10 and Tiny5 with their OFL files (`source/`), Phaser bitmap fonts at 8, 12, 16, 24 px (`bitmap/`), `fonts.json` |
| `audio/` | Music, SFX and voices with a README of sources, voices and loudness |
| `prompts/` | One JSON per generated asset: provider, model, prompt, parameters, seed, date, cost |
| `ledger.csv` | Every generation call with its estimated cost. Total must stay at or below $100 (audio included) |
| `_raw/` | Raw generations, git-ignored |

## Cleanup pipeline (task 05)
Turns a generated image into a palette-locked, frame-aligned sheet, checks it against DESIGN section 15.3 and writes preview GIFs for critics. Why it is built in-house and how it works: `docs/research/pixel-pipeline.md`.

Setup once (Python 3.10+): `pip install -r scripts/assets/requirements.txt` (numpy, Pillow, scipy). The npm aliases `assets:process`, `assets:check`, `assets:preview` and `test:assets` call the scripts below.

### 1. Generate on a flat key colour
Ask for a perfectly flat magenta (`#FF00FF`) background with no ground line or shadow, in a horizontal strip of equal cells for animations (see `assets/prompts/task-20261129-05/*.json` for prompts that worked). Backgrounds are full-bleed and need no key. Keep raw files in `assets/_raw/<task-id>/` (git-ignored) and log the call in `ledger.csv`.

### 2. Process
```
python scripts/assets/process.py assets/_raw/<task>/ali_run.png --name ali_run --kind character \
    --frames 4 --frame-size 48x64 --content-size 48x56 --fps 14 --key magenta \
    --out-dir assets/sprites/characters --report progress/evidence/<task>/ali_run.process.json
python scripts/assets/process.py raw_item.png --name item_roti_canai --frame-size 24x24 --key magenta --out-dir assets/sprites/items
python scripts/assets/process.py raw_wall.png --name bg_mamak_wall --kind background --frame-size 864x360 --out-dir assets/backgrounds
python scripts/assets/process.py raw_panel.png --name ui_panel_songket --frame-size 96x64 --fit exact --margin 0 --key magenta --out-dir assets/ui
```
The kind comes from the name (`item_`, `hazard_`, `vfx_`, `icon_`, `ui_`, `logo_`, `bg_`, or a `characters` folder); pass `--kind` otherwise. Useful options:

| Option | Meaning |
|---|---|
| `--frames N --frame-size WxH` | Strip of N frames, each WxH (DESIGN section 3.1 sizes) |
| `--fps`, `--loop`, `--squash 2,3` | Written to the JSON. Squash frames may change height |
| `--content-size WxH` | Box the content must fit in, for example 48x56 so Ali's tray top sits near y = 8 |
| `--margin`, `--margin-x` | Transparent margin above and below, left and right (characters default to 0 left and right) |
| `--scale S` | Fixed native pixels per output pixel instead of fit-to-box |
| `--fit exact` | Fill the frame (9-slice panels) instead of keeping the aspect |
| `--key` | `auto` (border colour), `magenta`, `#RRGGBB`, `R,G,B` |
| `--key-enclosed PX` | Also clear key-coloured pockets of at most PX source pixels that do not touch the border (gaps between letters). Bigger key-like areas stay, so a pink badge survives |
| `--key-holes` | Also clear key-coloured gaps that the border cannot reach (between an arm, the tray and the head). Use it for every generated character |
| `--normalize-height true/false` | Level silhouette heights across frames (on for ground characters; changes of more than 15% are refused and reported) |
| `--ground true/false` | Writes `ground` into the JSON: check 4 applies. Default: characters except `jump_up`, `fall`, `dive`, `faint`, `celebrate` |
| `--no-outline`, `--max-colours N` | Skip the outline pass; override the per-frame colour limit |
| `--overwrite` | Replace existing outputs (otherwise it refuses) |

Read the printed report: `grid` (detected block size per axis, or null when the art is not on a grid), `warnings` (height normalisation, content wider than the frame) and per-frame colour counts. An unexpected warning means the source needs a redraw or a different option, not a bigger tolerance.

Outputs `<name>.png` (one RGBA strip, 0 px padding) and `<name>.json` with the DESIGN section 15.2 keys `frameWidth, frameHeight, frames, fps, loop, anchor {x, y}, squashFrames`. Multi-frame characters also get `ground` (true or false); Phaser ignores it, the checker reads it.

### 3. Check
```
python scripts/assets/check.py                                 # every sheet in assets/sprites, backgrounds, ui, reference
python scripts/assets/check.py assets/sprites/characters/ali_run.png --json report.json
python scripts/assets/check.py assets/reference --quiet        # reference screens: checks 2 and 9
```
Prints one line per check with problems indented under it, exits 1 if any sheet fails or cannot be read. Checks that do not apply to a kind show `n/a` (for example baseline on an item). Kind limits, assumptions and what each check measures:

| # | Check | Applies to | Pass rule |
|---|---|---|---|
| 1 | Alpha binary | all | every alpha is 0 or 255 |
| 2 | Palette | all | every opaque colour is one of DESIGN section 4 |
| 3 | Size | all but reference | image = frameWidth x frames by frameHeight, JSON has the 7 keys with valid values; a background without JSON must be 864x360 or a strip 360 px high |
| 4 | Feet baseline | `ground` multi-frame sheets | lowest opaque row is the same in every frame |
| 5 | Height | multi-frame character, item, hazard | silhouette heights differ by at most 2 px, `squashFrames` excepted |
| 6 | Strays | sprites, vfx, icon, ui, logo | no 1 px opaque island (8-connected); sparkle VFX (`spark` in the name) exempt |
| 7 | Colour count | not background | per frame: character 24, item and hazard 16 (DESIGN section 3); vfx 16, icon 16, ui 32, logo 32 are this pipeline's own limits |
| 8 | Outline | character, item, hazard, icon, ui | at least 90% of silhouette edge pixels are `ink-warm`, `ink-cool`, `shadow`, or not lighter than the darkest opaque pixel within 5x5 plus 0.04 OKLab lightness and below L 0.55 |
| 9 | Reference | `*.desktop/.phone/.portrait.png` | size equals the logical size (640x360, 794x360, 195x332, or `--logical WxH`) and the image is not a whole-number block enlargement (grid check at scale 1) |

Sheet JSON with `"tile": true` (seamless tiles and trims) makes check 8 n/a, because the edges of a tile are seams, not a silhouette.
A sheet that passes still needs a critic verdict from its animated preview.

### 4. Preview
```
python scripts/assets/preview.py assets/sprites --out-dir assets/sprites/_preview   # GIFs + _contact-sheet.png
python scripts/assets/preview.py assets/sprites --out-dir assets/sprites/_preview --verify
```
Writes `<name>.gif` for every sheet with 2 or more frames (4x nearest-neighbour on night-3, `--bg checker` for a checkerboard) and `_contact-sheet.png` with every sheet's frames. GIF delays are whole hundredths of a second, so the delays alternate and the cycle is repeated inside the GIF until the speed is within 0.2% of the JSON `fps` (forever when `loop` is true, played through once when it is false); the repeat count, frames and fps are stored in the GIF comment. `--verify` re-reads each GIF and fails if it is missing, stale (made for other frames or fps), has the wrong loop flag or plays more than 0.5% off the JSON `fps`. Commit the previews with the sheet so critics can open them.

### Tests
`npm run test:assets` (or `npm test`, which includes it) runs `tests/assets/`: each of the 9 checks has a synthetic bad sheet that breaks exactly one rule and a good one, plus grid detection, background removal, an end-to-end run of a blurred and noisy fake generation, and GIF timing. CI installs the Python packages before `npm test`.

### Sample run
`python scripts/assets/research/run_samples.py --raw assets/_raw/task-20261129-05 --out progress/evidence/task-20261129-05/samples` runs the four task 05 samples (character strip, item, background strip, UI panel) through process, check and preview and writes before and after images. `research/compare_tools.py` reproduces the open-source tool comparison.

## Environment layers (task 10)
`assets/backgrounds/` holds the three environments as palette-locked PNGs on the 864x360 canvas (the arena is the central 640, x 112..752). Static layers are full-canvas PNGs with transparency; animated overlays are horizontal strips with a sheet JSON (DESIGN section 15.2) plus `placements`, the top-left (x, y) on the canvas for each instance. Draw order and animation clocks are in `scripts/assets/env_composite.py` (`SCENES`).
| Environment | Static layers, back to front | Animated overlays (frames, fps) |
|---|---|---|
| Mamak interior | `bg_mamak_ceiling`, `_wall`, `_counter`, `_dining`, `_floor`, `_side_left`, `_side_right`, then characters, then `_foreground` (kerb, y 340+) | `_fan` (4, 12; two placements), `_lights` string-light twinkle (4, 3), `_tubes` rare flicker (4, 12, play on demand), `_tv` (4, 3), `bg_steam` (6, 8; curry pots at 308,111 and 357,111), `_clock_hands` (12, 1) |
| Title exterior | `bg_title_sky` (sky, skyline, moon), `bg_title_storefront` | `_stars` (4, 3), `_lights` (4, 3) |
| Pasar Malam | `bg_pasar_sky`, `_facades`, `_stalls`, `_crowd_back`, `_crowd_mid`, `_crowd_front`, `_road` | `_bulbs` (4, 3), `bg_steam` (burger griddle, 346,90) |
| Pasar Malam, rain variant | the same layers | adds `bg_pasar_puddles` (4, 4; two placements), `_drips` (4, 8), `_rain` (4, 12; each streak falls 90 px per frame, loop is seamless) |
Rebuild: raw generations stay in `assets/_raw/task-20261129-10/` (git-ignored). `python scripts/assets/env_build.py all` palette-locks them and cuts the layers and overlays; `python scripts/assets/env_composite.py --scene mamak|title|pasar|pasar_rain --out DIR --frame N [--gif]` stacks them at 640, 794 and 863 px wide; `python scripts/assets/env_evidence.py` writes the evidence in `progress/evidence/task-20261129-10/` (composites, GIFs, layer contact sheet, calm-play-volume numbers, item probe). Prompts are in `scripts/assets/env_prompts.py` and `assets/prompts/task-20261129-10/`. Animated previews of the small overlays are in `assets/backgrounds/_preview/`.
## Character sheets from pose boards (task 06)
Ali's 14 animations and portrait were made with this method; tasks 07 and 08 reuse it. Why and what worked: `docs/research/sprite-consistency.md`. Calls, settings and takes per sheet: `assets/prompts/task-20261129-06/README.md`.
```
# 1. one spec per chunk of at most 4 frames (character text, 4 reference tiles, one pose line per frame)
python scripts/assets/ali_chunk_specs.py <raw-dir>              # example: writes specs/ali_<chunk>.json
# 2. board + prompt + `image edit` call + ledger row + prompt file + cell cut (stops at the cap)
python scripts/assets/char_chunk.py --spec <raw-dir>/specs/ali_run_a.json --take 1 [--dry-run]
# 3. cut again if the model crossed a cell edge, join chunks, process, check, preview, review
python scripts/assets/pose_board.py cells --image edit.png --layout boards/x.layout.json --out cells.png [--recentre] [--shift 2:56]
python scripts/assets/pose_board.py strip run_a.cells.png run_b.cells.png --out run.src.png
python scripts/assets/process.py run.src.png --name ali_run --kind character --frames 8 --frame-size 48x64 --scale 7 --fps 14 --key magenta --key-holes --out-dir assets/sprites/characters
python scripts/assets/check.py assets/sprites/characters
python scripts/assets/preview.py assets/sprites --out-dir assets/sprites/_preview --verify
python scripts/assets/review_strip.py assets/sprites/characters/ali_run.png --out progress/evidence/<task>/review/ali_run.webp [--ref assets/reference/R05....png --ref-box x0,y0,x1,y1 --ref-scale N]
```
`gen_log.py log|run` writes the `ledger.csv` row and the prompt JSON and refuses a call that would pass `--cap`. `review_strip.py` draws every frame at 6x on night-3 and a checkerboard with the feet baseline, at most 4 frames per row, so a vision critic sees every frame. Set `MEDIA_GEN_CLI` to a copy of the CLI when `image edit` fails with "unsupported mimetype" (see the prompts README).
## Items, hazards, icons and VFX (task 09)
All in `assets/sprites/items/` (`item_*`, `hazard_*`, `icon_*`) and `assets/sprites/vfx/` (`vfx_*`), each PNG strip with its JSON, GIF previews in `assets/sprites/_preview/`. Why the animation is baked from one hero sprite and the VFX are drawn in code: `docs/research/item-animation.md`.
| Sheet | Frame | Frames @ fps | Motion |
|---|---|---|---|
| `item_roti_canai`, `item_golden_roti` | 24x24 | 8 @ 16 | flat frisbee spin: 45 degrees per frame in the plane of the disc, never edge-on. Roti Canai is a true circle; Golden Roti is seen under a fixed tilt (vertical scale 0.8). Golden Roti is drawn smaller and adds a glint plus two four-point stars outside the disc |
| `item_roti_telur`, `item_apam_balik`, `item_golden_apam_balik` | 24x24 | 8 @ 16 | one flip per loop (edge-on at frame 4) with a small sway; Golden Apam Balik is drawn smaller and adds a glint plus two stars outside the body |
| `item_nasi_lemak` | 24x24 | 6 @ 12 | tumble, 60 degrees per frame |
| `item_satay`, `item_keropok_lekor`, `item_burger_special` | 24x24 | 8 @ 20, 18, 20 | spin in the plane, 45 degrees per frame. Keropok Lekor is a tied bundle with forked ends; Roti Telur is a square with a folded corner cut off; The burger is a bun dome on a wider wrapper base (hat shape) |
| `item_roti_john` | 32x24 | 8 @ 14 | end-over-end tumble: the long axis turns through a plane tilted towards the camera, so the length shrinks to about a third at frames 2 and 6 (end-on) and tilts through about 27 degrees on the odd frames |
| `item_teh_tarik`, `item_cendol` | 24x24 | 6 @ 12 | wobble, +-14 and +-12 degrees. Silhouette: Teh Tarik has a ring handle with a hole, Cendol has a straw and a tapered foot |
| `hazard_bomb` | 24x24 | 4 @ 16 | sway 0, +22, 0, -22 degrees with one of four fuse spark phases per frame. Plain ball with a long bent wick and a spark; never flips, never turns upside down |
| `hazard_durian` | 24x24 | 4 @ 10 | roll, 90 degrees per frame |
| `hazard_cili_padi` | 24x24 | 4 @ 16 | spin, 90 degrees per frame |
| `icon_<name>` for all 15 | 16x16 | 1 | HUD and How to play; `icon_bomb` shows the lit fuse |
Anchor is the frame centre. `squashFrames` lists the frames whose silhouette height differs (flip frames near edge-on, rotated long shapes). Draw order for a falling item: shadow, sprite.
VFX (anchor = the point that sits on the world position): `vfx_catch_puff` 24x16 4@20, `vfx_perfect_burst` 32x32 6@20, `vfx_splat_dough|rice|glass|generic` 32x16 6@16 (anchor on the ground line), `vfx_explosion` 64x64 8@20, `vfx_soot_cloud` 32x32 6@12, `vfx_steam` 16x24 6@12 (anchor at the pot), `vfx_sparkle_trail` 8x8 4@16, `vfx_puddle_teh|cendol_spread` 40x8 4@12 then `_idle` 2@4, `vfx_rain_drop` 4x8 3@12, `vfx_rain_splash` 8x4 4@12, `vfx_confetti` 8x8 6@16 (neutral grey-white, tint it in the engine), `vfx_run_dust` 12x8 4@16, `vfx_stun_stars` 24x12 4@10. Floor shadows are in-engine. One-shot sheets (the catch puff, perfect burst, four splats, explosion, both puddle spreads and the rain splash) have `loop: false`; the engine plays them once and holds or removes the last frame. Their GIF previews hold exactly one cycle, play it once and stop; `preview.py --verify` allows the 10 ms GIF timing step on their total length.
Rebuild: raw generations are in `assets/_raw/task-20261129-09/` (git-ignored). `python scripts/assets/item_build.py` (items, hazards, icons), `python scripts/assets/vfx_build.py` (VFX), `python scripts/assets/item_evidence.py` (readability, greyscale and silhouette sheets in `progress/evidence/task-20261129-09/`). Prompts are in `scripts/assets/item_prompts.py` and `assets/prompts/task-20261129-09/`; `item_gen.py` makes one call and logs it, `item_ledger.py` prints this task's total.
