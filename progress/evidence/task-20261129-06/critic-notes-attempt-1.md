# task-20261129-06 review

Critic verdict: FAIL

## Evidence

- **Sheets, metadata, and automated checks:** I independently ran `python scripts/assets/check.py assets/sprites/characters --json progress/evidence/task-20261129-06/critic/check-report.json`. It passed 15/15 sheets and all applicable nine checks. `progress/evidence/task-20261129-06/critic/metadata.txt` verifies the 14 animation JSON files against DESIGN section 6.1: frame dimensions, counts, FPS, and loop values match (59 animation frames total), and `ali_portrait` is 32x32. The generated zoomed, per-frame strips are `progress/evidence/task-20261129-06/critic/ali_*.webp`; they were built directly from every committed PNG rather than from GIFs.
- **Visual and motion review:** I inspected all 15 strips at 6x over night-3 and checkerboard, then compared the standing/run/dive/hurt frames with the approved-reference side-by-sides in `progress/evidence/task-20261129-06/compare/{idle-vs-R02,run-vs-R05,dive-vs-R06,hurt-vs-R08}.webp`. Ali's required red apron, chequered towel, tray, black trousers, sandals, and the expected poses are present. The aggregated visual acceptance criterion fails because the phase-3 stun animation omits its required durian. `docs/DESIGN.md:148` requires “durian, stars circling”; the actual frames are visible in `progress/evidence/task-20261129-06/critic/ali_stun.webp`, and the source pose specification at `scripts/assets/ali_chunk_specs.py:50-53` requests only stars, a lump, and sway.
- **Consistency-method research:** `docs/research/sprite-consistency.md` exists, compares multiple methods, records the selected anchor-and-pose-board process, and gives reuse steps for tasks 07 and 08.
- **Ledger:** `assets/ledger.csv:89-111` contains 23 task-06 calls at $0.23 each, totaling $5.29. This is within the $14 task cap; the builder's recorded total is also in `progress/evidence/task-20261129-06/ledger-total.json`.
- **Recorded verification:** The handoff records `check` 15/15, preview verification 14/14, lint, typecheck, unit tests, and build as passed in `docs/tasks/testing/task-20261129-06.md:51-53`. Per review instructions, I did not rerun those suites.

## Finding

1. **Required phase-3 durian is absent from the stun animation.** `docs/DESIGN.md:148` requires the four-frame stun animation to show a durian and circling stars. The committed `assets/sprites/characters/ali_stun.png` has only Ali and gold stars in frames 0-3, as independently rendered in `progress/evidence/task-20261129-06/critic/ali_stun.webp`. This omission is also present in the generation specification (`scripts/assets/ali_chunk_specs.py:50-53`), which never asks for a durian. In game, the phase-3 stun reads as a generic dizzy state rather than the specified durian hazard reaction. Add a clear palette-locked, spiky durian silhouette to the stun sequence and retain the three animated circling stars, then reprocess, check, preview, and re-render the strip.

## Biggest remaining gap

The stun sheet needs the specified durian hazard cue before this asset set can pass.
