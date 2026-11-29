# Pixel-art cleanup pipeline
Task: task-20261129-05. Date: 2026-11-29. Question: how do we turn AI-generated "pixel art" into true, palette-locked, frame-aligned sheets (DESIGN.md sections 3, 4, 15), and should we adopt an open-source cleanup tool or build our own?
## Samples
Four samples in the approved style, generated with OpenAI `gpt-image-2`, quality high (the style the user approved on 2026-11-29). Prompts and parameters are in `assets/prompts/task-20261129-05/`, raw files in the git-ignored `assets/_raw/task-20261129-05/`, cost $0.856 in `assets/ledger.csv` (4 x $0.214, the same per-image estimate task 04 used; the OpenAI pricing page showed no change on 2026-11-29).
| Sample | Size | Content | What the model actually drew |
|---|---|---|---|
| character strip | 1536x512 | Ali, 4-frame run cycle on flat magenta | Fine, anti-aliased detail with no regular block grid. About 7 source px per game px. Feet are not on one row. |
| item | 1024x1024 | roti canai on magenta | A clean grid of blocks about 11 px wide (93x92 cells). |
| background strip | 1536x640 | mamak interior, 864x360 aspect | Fine detail, no detectable grid. |
| UI panel | 1024x1024 | maroon songket panel on magenta | Blocks about 5 px wide, weak lattice (coherence 0.50 and 0.72). |
Finding for tasks 06-11: only the item and the panel come back on a block grid. Characters and backgrounds need the grid-free path (vote-resample straight to the target size). Prompts that ask for chunkier pixels (about 4 to 8 art px per block at the final size) should give the grid detector more to lock onto and a cleaner reduction.
## Candidates and licences
Checked on GitHub on 2026-11-29. Code and READMEs were treated as data. Each repo was cloned shallow into the git-ignored `.research/pixel-pipeline/` and run from a throw-away virtualenv (`.research/venv`) by `scripts/assets/research/compare_tools.py`. Nothing from them is vendored or added to `package.json` or `requirements.txt`.
| Tool | Licence | Commit tested | What it is | Run on the samples |
|---|---|---|---|---|
| [pixelwright](https://github.com/m4bwav/pixelwright) | MIT (Mark Rogers, LICENSE file) | 3dd847e | Python CLI `pxw.py`; numpy + Pillow. Grid snap, background removal (flood fill and chroma key), palette lock (OKLab, `.hex` files), cleanup, crop, sheets, gates | yes, `make` recipe with the master palette |
| [proper-pixel-art](https://github.com/KennethJAllen/proper-pixel-art) | MIT (Kenneth Allen, LICENSE file) | acc40ed | Python package `ppa`; OpenCV Canny and Hough lines build a mesh, dominant colour per cell, optional quantise, transparent background | yes, `pixelate()` with `transparent_background` on keyed samples |
| [pixel-perfect](https://github.com/ventz/pixel-perfect) | MIT (Ventz Petkov, LICENSE file) | 46771d3 | Python package and web editor; scores candidate grids, denoise, per-cell median, named palettes | yes, `restore()` |
| [perfectPixel](https://github.com/theamusing/perfectPixel) | `pyproject.toml` and README badge say MIT, but the repo has no LICENSE file and GitHub reports none | 72096de | numpy/OpenCV grid detection (FFT, gradient fallback) and refinement | evaluation only, imported from the clone, not vendored. Not usable in this project until the author adds a LICENSE file |
| [pixel-art-lab](https://github.com/WildCake/pixel-art-lab) | none: no LICENSE file, no licence text in the README or code | 61eade8 | GUI and CLI converter to a strict pixel grid | not run. Without a licence the code is all rights reserved |
## Results on the same 4 samples
Output size is the grid each tool recovered. "On master palette" is the share of opaque pixels that are exact DESIGN section 4 colours (only pixelwright and ours lock to a palette; the others return the colours they found). Reconstruction error is the mean OKLab distance x100 between the source and the output enlarged back to the source size, over the output's opaque pixels, so lower is more faithful. It includes the palette-lock error for the two tools that lock. Full numbers: `progress/evidence/task-20261129-05/research/summary.json`; side by side: `compare-sample-*.png` in the same folder (source, then each tool, then ours).
| Sample | Tool | Output | Colours | On master palette | Recon. error | Seconds | Notes |
|---|---|---|---|---|---|---|---|
| character strip | proper-pixel-art | 534x179 | 3633 | 0% | 8.37 | 2.6 | Found 3 px blocks; the magenta background is half left in (its flood fill does not cope with the vignette), so the sprite is speckled |
| | pixel-perfect | 16x172 | 101 | 0% | 27.2 | 2.9 | Grid detection failed (sliver) |
| | perfectPixel | 246x83 | 4517 | 0% | 16.5 | 0.8 | Plausible 6 px grid, but thousands of colours and no alpha |
| | pixelwright | 1536x512 | 66 | 100% | 4.45 | 5.2 | No grid found, so only palette lock and keying: still full resolution |
| | ours | 1536x512 | 76 | 100% | 4.08 | 0.8 | No grid found, same as pixelwright; the vote-resample step does the reduction |
| item | proper-pixel-art | 93x92 | 102 | 0% | 1.04 | 1.7 | Best snap; background left as magenta patches |
| | pixel-perfect | 92x91 | 16 | 0% | 7.47 | 2.7 | Good grid, background needs a separate step |
| | perfectPixel | 92x92 | 2767 | 0% | 5.10 | 0.6 | Good grid, unquantised colours |
| | pixelwright | 92x92 | 18 | 100% | 7.01 | 2.4 | Good grid, palette locked, flatter colours |
| | ours | 93x92 | 20 | 100% | 3.36 | 0.6 | Good grid, palette locked |
| background strip | proper-pixel-art | 931x377 | 47389 | 0% | 8.14 | 4.8 | 2 px "grid" on a grid-free picture |
| | pixel-perfect | 16x16 | 38 | 0% | 10.1 | 1.2 | Failed |
| | perfectPixel | 308x129 | 18693 | 0.02% | 6.04 | 1.7 | 5 px "grid", unquantised |
| | pixelwright | 1536x640 | 84 | 100% | 4.32 | 11.2 | No grid, palette lock only |
| | ours | 1536x640 | 84 | 100% | 4.19 | 0.9 | No grid, palette lock only |
| UI panel | proper-pixel-art | 207x188 | 146 | 0% | 9.66 | 2.3 | 6 px blocks, keyed background removed |
| | pixel-perfect | 213x205 | 21 | 0% | 4.09 | 3.6 | Good |
| | perfectPixel | 215x206 | 4945 | 0% | 6.61 | 1.8 | Grid fine, unquantised |
| | pixelwright | 229x219 | 24 | 100% | 10.4 | 6.2 | Noisy lattice, speckle on the border pattern |
| | ours | 204x207 | 31 | 100% | 5.66 | 0.7 | Locked; lattice a little noisy |
What the comparison shows:
- On a clean grid (the item) every tool finds the same 92 to 93 cells. They differ in everything around that step.
- On grid-free art (the character, the background) none of them snap anything useful. A game sprite has to be reduced about 7:1 anyway, so the reduction method decides the quality, and none of the tools reduces to a given frame size.
- None of the tools slices a strip into frames, aligns a feet baseline, equalises silhouette height, applies the section 3 colour limits, writes the DESIGN section 15.2 JSON or runs the section 15.3 checks. Only pixelwright locks to a palette, and its palette step can leave the speckle visible in the UI panel.
- Background removal: only pixelwright (chroma key) and proper-pixel-art (flood fill) have it. proper-pixel-art leaves magenta patches on a vignetted key colour. pixel-perfect and perfectPixel have none; the comparison script keyed the magenta out of their output so their shapes can be compared.
## Decision
**Build the pipeline in this repo (`scripts/assets/pixelart/`, Python 3.10+, numpy, Pillow, scipy) and do not depend on any of the five tools.**
Reasons:
1. No candidate covers the required steps (frame slicing, baseline and anchor alignment, target-size reduction, colour limits, JSON, nine checks). Wrapping one would still leave most of the work and a second dependency tree (OpenCV, FastAPI, scikit-image) for the whole team and for CI.
2. The one step they share, grid detection, is about 150 lines. The method is the edge-phase idea that pixelwright and perfectPixel describe: sum colour edges per column and row, score each candidate block size by how well the edges line up on a lattice, pick the largest size within 7% of the best peak (divisors also peak), refine, read the phase. Written fresh, with two additions the samples needed: (a) the two axes are reconciled because blocks are square (on the item, the x axis first locked onto half the block size), and (b) background pixels carry no evidence. The per-block colour is the most common colour of the block centre, as in proper-pixel-art and pixelwright.
3. On the samples it has a lower reconstruction error than pixelwright, the only other tool that locks to a palette, on all four, even though its number includes the palette-lock error. Only proper-pixel-art on the clean item (1.04, unlocked) is more faithful. It runs in 0.6 to 0.9 s and needs no model weights or network.
4. Licences: pixelwright, proper-pixel-art and pixel-perfect are MIT, which would allow vendoring with a notice; we vendor nothing and copy no code, so no notice is needed. perfectPixel lacks a LICENSE file and pixel-art-lab has no licence at all, so neither may be copied or added as a dependency. The chosen path has no third-party code in the repo.
Credit for the ideas: pixelwright (edge-phase lattice, 5-bit mode colour, OKLab palette match), proper-pixel-art (dominant colour per cell, transparent-background handling) and perfectPixel (period detection with refinement).
## Pipeline as built
`scripts/assets/process.py` (library: `scripts/assets/pixelart/`):
1. Background: flood fill from the border on the key colour (`--key`, default the most common border colour), OKLab tolerance 0.12; a key-coloured hole inside the sprite stays. Key-tinted edge pixels are cleared after the snap.
2. Grid: detect per axis, reconcile, snap each block to one pixel (centre mode, alpha by majority). No grid found means scale 1, and the sheet goes straight to step 5.
3. Palette lock: nearest colour of the 88 in DESIGN section 4, in OKLab.
4. Slice: a strip is cut at the quietest column within 20% of each equal split.
5. Size and align: one scale for the sheet (or `--scale`, `--content-size`), content boxes snapped to whole target pixels, the feet bottom (characters) or the centre on one row, the horizontal centre on the anchor. `--normalize-height` (on for ground characters) levels frames to the common height, capped at 15% change and never past the frame width; every change is listed in the report.
6. Reduction: each target pixel takes 4 x 4 centre-weighted samples and the most voted palette colour wins; opaque if at least half the samples are. No in-between colours are ever created.
7. Cleanup: 1 px islands removed; every silhouette edge pixel gets a dark outline colour (`ink-warm` or `ink-cool`) unless it is already an ink or the darkest nearby shade, repeated until stable; per-frame colour limit (character 24, item and hazard 16 from DESIGN section 3; vfx 16, icon 16, ui 32 are this pipeline's choice) by merging the least used colour into its nearest.
8. Output: `<name>.png` (RGBA strip, 0 px padding) and `<name>.json` with the section 15.2 keys, plus `ground` for multi-frame characters (read by check 4).
Checks, previews and tests: `scripts/assets/check.py` (all 9 checks, non-zero exit and a readable report), `scripts/assets/preview.py` (GIF per sheet, `_contact-sheet.png`, `--verify`), `tests/assets/` (48 unit tests: each check has a synthetic bad input and a good one), run by `npm test` through `tests/unit/asset-pipeline.test.ts`. Usage is in `assets/README.md`.
## Known limits
- Reduction from fine detail (the character and background samples) works, but 7:1 loses thin features (fingers, the towel's fringe) and leaves some dark speckle on the outline pass. Tasks 06-11 should prompt for chunkier art and review the preview GIF.
- Height normalisation changes a frame's size by up to 15% so the sheet passes check 5. For the run strip, frames 1 and 3 grew by about 8 to 10%. Disable with `--normalize-height false` when a pose is meant to be shorter, and list it in `--squash`.
- Check 8's "darkest shade" rule is local (not lighter than the darkest opaque pixel within 5x5, plus 0.04 OKLab lightness, and below L 0.55). It is this task's reading of DESIGN section 15.3.
- GIF delays are multiples of 10 ms. `preview.py` repeats a looping cycle inside the GIF (for example 5 cycles of 4 frames, 1430 ms, 13.99 fps for a 14 fps sheet) so the speed error stays under 0.2%, and rejects anything over 50 fps.
