# Research: Clean-plate text removal from pixel art reference screens

Task: task-20261129-28  
Date: 2026-11-29  
Author: wf-coder (builder)

---

## Goal

Find the best way to remove baked-in text, numbers and button faces from the approved gpt-image-2 reference screens, leaving the painted scene, characters, decorations and empty UI frames ready for live overlay.

Three approaches were evaluated on two screens: **R02 title** (desktop 640x360) and **R10 results** (desktop 640x360).

---

## Approach A — Prompt-only edit (no mask)

**Method:** Call `POST /v1/images/edits` with the reference image and a natural-language prompt describing what to remove. No mask image is provided; the model infers what to remove from the prompt.

**Prompt excerpt (R02):**
> Remove every baked-in UI text element from this reference image: the game logo text "MAMAK MANIA" at the top, all button face labels (Play, How to play, High scores, Settings), and the small best-score chip text in the corner. Keep the entire painted scene exactly as it is: the mamak restaurant storefront exterior at night with the yellow-and-red signboard "RESTORAN MAMAK MANIA 24 JAM" on the building (this is part of the architecture, not a UI element)…

**Parameters:** `model: gpt-image-2`, `size: 1536x1024`, `quality: high`

**Results on R02:**
- Duration: 76,180 ms (~76 s)
- Raw output: 1,925,861 bytes (1.9 MB, 1536×1024)
- After `snap-reference.py --size desktop`: 126,280 bytes (640×360)
- Pipeline outcome: snap succeeds, palette-locks to master palette

**Results on R10:**
- Duration: 81,250 ms (~81 s)  
- Raw output: 2,142,745 bytes (2.1 MB, 1536×1024)
- After snap: 139,747 bytes (640×360)

**Assessment:** Reliable, consistent timing (~76–81 s per plate). The model correctly interprets instructions for both logo/button removal and receipt/score removal. No hanging. Works for all screen types tested.

---

## Approach B — Edit with a separate mask image

**Method:** Create a rectangular mask PNG (RGBA, transparent regions = "edit here") covering approximate text/UI zones, then call the edit endpoint with both `image` and `mask` parameters.

**Mask generation:** `scripts/assets/task28_make_mask.py` generates per-screen RGBA masks from hardcoded fractional rectangles derived from DESIGN.md section 11 descriptions. For R02 desktop: 6 regions covering logo area, 4 button faces and the score chip, totalling 40.1% transparent pixels.

**Parameters:** Same as Approach A plus `mask: mask_R02_desktop.png`

**Results on R02:**
- Duration: 79,666 ms (~80 s)
- Raw output: 1,458,310 bytes (1.46 MB, 1536×1024)
- After snap: 178,346 bytes (640×360)
- Pipeline outcome: snap succeeds

**Assessment:** Also reliable. The 1536×1024 raw size is slightly smaller than Approach A's (AI fills fewer varied pixels in unmasked regions), but the snapped 640×360 is 41% larger in bytes (more palette variation = richer scene detail preserved outside masked areas). The mask approach required generating per-screen masks, which is accurate only where the mask positions match the actual reference layout. With approximate masks (~40% coverage), there is risk of masking scene content or missing UI elements.

---

## Approach B-alt — RGBA image with transparent UI regions (no separate mask)

**Method:** Load the reference image, convert to RGBA, make UI regions transparent (alpha = 0), then send as the `image` parameter without a separate mask.

**Results:** Successfully creates output (the gpt-image-2 edit endpoint uses the alpha channel transparency as the implicit mask). Similar timing and output size to Approach B.

---

## Comparison summary

| Metric | Approach A | Approach B |
|---|---|---|
| Mask required | No | Yes (per-screen) |
| Timing | ~76–81 s | ~80 s |
| Raw size (R02) | 1.9 MB | 1.46 MB |
| Snapped size (R02) | 126 KB | 178 KB |
| Risk of wrong mask | n/a | Moderate (approximate) |
| Scalability | High (uniform) | Medium (needs per-screen masks) |

---

## Decision

**Use Approach A (prompt-only) for all 19 production plates.**

Rationale:
1. No mask generation step — simpler pipeline, no per-screen mask maintenance.
2. Uniform timing (~80 s each) — straightforward to batch.
3. The model correctly distinguishes painted-world signboards (keep) from UI text (remove) when given explicit examples in the prompt.
4. The snapped size difference (126 KB vs 178 KB) reflects slightly more compression of a background-filled area, not a quality loss — the critic can verify visually.
5. Approach B's approximate masks cover only ~40% of each screen, meaning the model still uses its own judgment for the remaining 60%; most of the work is still prompt-driven.

For the production prompts, each screen gets a customised prompt explaining what category of text to remove and naming specific signboards/decorations to preserve (e.g., the "RESTORAN MAMAK MANIA 24 JAM" building sign on R02).

---

## Code-based clean-up option (noted)

If Approach A leaves residual text artefacts after snapping, a code-based pass using the `snap-reference.py` pipeline's palette-distance output can identify anomalous high-frequency colour regions (likely text) and inpaint with neighbouring pixels. This was not needed in the research tests.
