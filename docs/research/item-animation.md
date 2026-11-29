# Item, hazard and VFX animation
Task: task-20261129-09. Date: 2026-11-29. Question: how do we get every item, hazard and VFX sheet (DESIGN section 8) as real multi-frame pixel art that stays consistent from frame to frame, passes the nine checks and costs at most $8?
## Why this is hard
Image models draw one good sprite but not eight matching ones. Spin, tumble and wobble frames drift in size, outline weight, light direction and detail, and the pipeline from task 05 cannot repair that (it aligns frames, it does not redraw them). Task 05's samples also showed that a model returns a clean block grid for single items on a flat key colour, which is the case that works.
## Approaches compared
| # | Approach | Consistency | Look | Cost | Verdict |
|---|---|---|---|---|---|
| A | Generate every frame (a strip of 4 to 8 poses per item) | Poor: size, outline, palette and shading change per frame; texture "swims" | Good per frame | 15 items x up to 3 takes x $0.214 and still redraws | Rejected |
| B | Generate one clean hero sprite per item, bake the frames in code with a pixel-art rotation and squash algorithm | Exact: every frame comes from the same pixels | Same art as the approved style; rotation keeps pixels square | 3 sheets of 6 heroes = $0.64, plus retakes | **Chosen for items, hazards and icons** |
| C | Draw items and VFX as pixel art in code | Exact | Flat and generic for food; fine for particles | $0 | **Chosen for VFX** |
Approach B needs a rotation that does not blur or invent colours. Open-source options checked on GitHub on 2026-11-29 (code and READMEs treated as data):
| Tool | Licence | What it is | Used? |
|---|---|---|---|
| [aseprite rotsprite.cpp](https://github.com/aseprite/aseprite/blob/main/src/doc/algorithm/rotsprite.cpp) | MIT file header | Reference RotSprite in C++ | Read for the algorithm, not copied |
| [rotsprite-webgl](https://github.com/adnanlah/rotsprite-webgl) | not checked | Browser version with the algorithm described | Description only |
| [samdze/spriterot](https://github.com/samdze/spriterot) | not checked | CLI that makes spritesheets of rotated sprites | Not used: single angles only, no squash, no palette lock |
| [pixelpunch](https://github.com/lithander/pixelpunch) | not checked | Rotate, shear and scale pixel graphics with many upscalers | Not used (C#, GUI) |
| [pixelfx](https://github.com/bayshier/pixelfx-zh) | MIT | Pixel VFX as code, one file per effect, exports sprite sheets | Idea confirmed (code-drawn VFX are an accepted approach); not vendored, we need palette-locked sheets in our own format |
RotSprite is short: scale the sprite 8x with Scale2x three times (Scale2x only copies neighbouring colours, so it adds no new colours), rotate by nearest-neighbour sampling, then take the most common colour of each 8x8 block. `scripts/assets/item_build.py` implements it in numpy (about 40 lines, no dependency) and adds a vertical squash for the folded-pancake flip and a fixed-tilt spin for the roti discs. Nothing is vendored and no package was added.
## Choice
- **Items, hazards, icons (approach B).** `gpt-image-2` at quality high draws three flat-magenta sheets of 6 sprites in the approved style (`mamak-items-01`, `pasar-items-01`, `hazards-01`). Each sprite is cut out, cleaned to a 24x24 (Roti John 32x24) hero with the task 05 pipeline, and every animation frame is baked from that hero:
  - spin (roti canai, golden roti): the disc turns in its own plane, 45 degrees per frame, seen under a fixed shallow tilt (vertical scale 0.8, breathing by 0.05), so it stays a flat disc in all 8 frames like a thrown frisbee. The first version flipped it like a coin and it was edge-on for 5 of 8 frames, which the critic rejected;
  - flip (roti telur, apam balik, golden apam balik): one flip per loop, vertical scale |cos| down to 0.3 (edge-on) with a small sway;
  - rotate in the plane (nasi lemak, satay, keropok lekor, roti john, burger, durian, cili padi): 360 degrees divided by the frame count, scaled down per frame only when the rotated shape would leave the frame;
  - wobble (teh tarik, cendol): sine sway of 14 and 12 degrees;
  - sway (bomb): 4 frames at 16 fps, the sway goes 0, +22, 0, -22 degrees and the fuse spark has one of its four phases on each frame (palette colours, 1 px ink ring so the light spark respects the outline rule).
  Silhouette edits (attempt 3, after the critic's blind silhouette test confused Teh Tarik, Bomb and Cendol, and Burger and Roti Canai): `item_build.py` changes only the outline of four cleaned heroes, in code and in palette colours, and keeps the generated art inside. The bomb is a plain ball with a long bent wick and a spark at its tip; Teh Tarik gets a ring handle with a see-through hole; Cendol gets a flat lid line, a tapered foot and a bent red-and-cream straw; the Burger is a narrow bun dome on a wider wrapper base (a hat shape, never an ellipse like the roti). Frame counts, fps and animation kinds are unchanged. Cost: the bomb ball is a little smaller and the wick adds dark pixels, so its contrast probe moved from 16.3% to 19.7% of cases under 0.08 on Pasar Malam and from 29.5% to 31.4% on Mamak. Golden items add a glint inside the body and two four-point stars outside it (upper right and lower left, drawn behind the body with an ink halo). The two stars always add up to the same size, so the silhouette height stays constant, but the outline of a golden item is visibly different from its normal version (the golden items are drawn slightly smaller to make room). The 16x16 icons come from the same crops through the pipeline, so they match the sprites.
- **VFX (approach C).** All 19 VFX sheets are drawn in code (`scripts/assets/vfx_build.py`) from palette colours: seeded noise for the explosion, ballistic droplets for the splats, rising puffs for steam and so on. They are small particles, which generation does badly (soft edges, no consistent frames) and code does exactly. This costs $0.
- Floor shadows are in-engine (DESIGN 8.2) and have no sheet.
## Result and limits
Cost: see the Builder report in the task file. Both build scripts are deterministic, so the sheets are reproducible from the raw generations (kept in the git-ignored `assets/_raw/task-20261129-09/`). Limits found:
- Thin or detailed parts (the three satay skewers, durian spikes) shrink to a few pixels at 24x24. They read by colour and motion more than by outline.
- Flip frames near edge-on (roti telur, apam balik) are 6 to 7 px tall, so `squashFrames` lists them (check 5 allows the height change). The roti spin has no squash frames.
- Rotated and flipped frames reuse one painted face, so there is no back side (the underside of a roti looks like its top).
