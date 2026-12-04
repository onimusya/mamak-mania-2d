# Critic review: task-20261129-28 (clean-plate screen backgrounds)

Verdict: **FAIL**

## What was checked
- `python scripts/assets/check.py assets/backgrounds/plates` → 19/19 PASS (checks 1, 2, 9; others n/a for reference-kind images). Confirms alpha/palette/logical-size only, not content correctness.
- `assets/ledger.csv`: 22 rows tagged `task-20261129-28` (3 research + 19 production), no duplicate paths within the task's own rows, task total $5.50 ≤ $12 cap.
- `assets/prompts/task-20261129-28/`: 15 prompt files present (per-screen prompts + the two research approaches).
- `docs/research/clean-plates.md`: compares Approach A (prompt-only) and Approach B (separate mask) on R02 and R10 desktop, with a documented decision. Meets the "compare at least two approaches on two screens" requirement.
- Commit `e34f5f8` is conventional and contains no `.env*`, `.research/`, or `assets/_raw/` files.
- Every one of the 19 `*.zones.json` files and the reference PNGs they describe, inspected at 3x/4x zoom side-by-side with the matching `assets/reference/*` file (zone rectangles drawn over both images; see `critic-review/*.png` in this folder).

## Blockers found

### 1. Zone JSON was not measured from the reference (all 19 plates)
Every `plate_*.zones.json` carries the note `"Approximate UI zone positions. Verify against reference images before use."` and the builder report says plainly: *"canonical positions are DESIGN.md estimates"*. The task's acceptance criterion requires zones "measured from the reference" and that "the zone rectangles line up with where the reference has the element." They do not.

Concrete example — `plate_R02.desktop.zones.json`, `best_score_chip` (x=8,y=8,w=180,h=28): this places the live best-score chip over the **moon at the top-left** of the screen. The actual "BEST 004800" plaque in `assets/reference/R02-title.desktop.png` is at the **top-right** corner (around x≈500–630). See `R02-best_score_chip-zone-vs-reference.png` / `-vs-plate.png`: the drawn green zone box sits over empty sky in both images, nowhere near the chip. This is off by roughly 500 px on a 640 px canvas, not a rounding error — it is the DESIGN.md canonical layout, not a measurement of this reference. The builder's own "remaining uncertainty" note anticipated a ≤20 px tolerance; this miss is more than 20x that.

Consequence: task 14's builder, told to "overlay live elements exactly where the reference has them," would place the live score chip in the wrong corner of the title screen using this zone data as delivered.

### 2. R09 plate bakes in the entire pause panel, violating the explicit "no panel" scope
The approved task scope states: *"R09 pause (scene behind the dim, no panel)"*. Both `plate_R09.desktop.png` and `plate_R09.phone.png` instead have the full ornate pause panel — gold diamond border, brown inset, and five button plaques (one still red/highlighted) — baked into the opaque pixels, with only the inner captions blanked. See `R09-desktop-baked-panel-crop.png` and `R09-phone-baked-panel-full.png`.

This isn't a borderline reading: `plate_R09.desktop.zones.json` itself registers `panel_pause` (x=170,y=48,w=300,h=264, kind `panel`) as a *live* zone — i.e. the builder's own zone plan treats this panel as something task 14 will draw live — yet the same region is simultaneously painted into the background. Using this plate as specified (live UI-kit panel drawn over its own zone) will double up with the baked panel underneath: a second border, different corner radius/rivet spacing than the live UI kit's panel asset, visible around the edges of whatever the live panel renders. This is added behavior the approved scope explicitly excluded for this screen, and it is reachable the moment task 14 composites a live panel onto this background as instructed.

### 3. Residual readable button captions on `plate_R09.phone.png`
At 3x zoom, the touch-control buttons at the bottom of `plate_R09.phone.png` still read "JUMP" and "DIVE" in full, legible text (left/right arrow buttons are icon-only and are fine). See `R09-phone-JUMP-DIVE-residual-text.png`. These captions were present in `assets/reference/R09-pause.phone.png` and were not removed by the edit. This directly fails the acceptance criterion "No readable text, digits or button captions remain" (the R02 restaurant signboard exception does not cover gameplay touch-control labels).

## Biggest remaining gap
The zone JSON across all 19 plates is DESIGN.md boilerplate, not positions measured from each reference image (own disclaimer: "Verify against reference images before use"), and at least one zone (R02 `best_score_chip`) is placed over empty sky instead of the actual on-screen chip — so task 14 cannot safely consume this zone data as delivered. Re-measuring every zone against its reference (ideally by having the generation/zone script sample pixel edges or by hand-measuring in an image tool) is the single fix that unblocks the rest of the pipeline; the R09 baked panel and the R09 phone JUMP/DIVE captions are separate, narrower fixes on top of that.
