# task-20261129-06 critic review

Critic verdict: FAIL

Reviewed `task/task-20261129-06` at `51b635d` against `0f1237e4376c80d19cc215eeb0c67400f003f101`.

## Evidence

- **Required sheets, metadata, and automated checks: pass.** The independent run `python scripts/assets/check.py assets/sprites/characters` passed all nine applicable checks for **15/15** `ali_*` sheets. Its complete output is `progress/evidence/task-20261129-06/critic/check-report.txt`; the machine-readable summary is `progress/evidence/task-20261129-06/critic/check-summary.json`. The independently rendered nearest-neighbour, baseline-labelled strips are `progress/evidence/task-20261129-06/critic/ali_*-frames.webp`.
- **Animation counts and timing: pass.** The 14 animation JSON files have the DESIGN 6.1 frame/FPS/loop values: 4@6 idle, 8@14 run, 2@12 jump_up, 2@10 fall, 2@16 land, 3@16 dive, 4@12 slide, 3@14 getup, 5@12 hurt, 6@12 slip, 4@14 stumble, 4@10 stun, 6@10 faint, and 6@10 celebrate. `ali_portrait.json` is 32x32. The direct metadata capture is `progress/evidence/task-20261129-06/critic/metadata.txt` and the source JSONs are in `assets/sprites/characters/`.
- **Reference/style inspection: fail because of the idle loop blocker below.** I inspected all 15 independently built frame strips at 6x on both night-3 and checkerboard, plus the logical-size approved references R02, R05, R06, R08, and R10. `progress/evidence/task-20261129-06/critic/reference-comparison.webp` records the reviewed R02/idle, R05/run, R06/dive, R08/hurt, and R10/celebrate comparisons. Ali otherwise remains recognisable as the approved character: tan skin except intended hurt soot, spiky black hair, white shirt, red apron, checkered shoulder towel, black trousers, sandals, and steel tray. The action strips communicate the requested squat/stretch, dive, slide, fall, durian stun, and celebration poses at 1x/phone scale. No cultural-guideline defect was observed.
- **Ledger cap: pass.** Independent CSV summation found 24 `task-20261129-06` rows at $0.23 each, for **$5.52**, below the task's $14 cap. Source: `assets/ledger.csv`; recorded calculation: `progress/evidence/task-20261129-06/ledger-total.json`.
- **Consistency research: pass.** `docs/research/sprite-consistency.md` compares reusable anchor/pose-board edits, gated two-stage edits, ControlNet, video extraction, single-frame edits, hosted tools, and code redraw, then records the selected method and reuse instructions for tasks 07 and 08.

## Blocker

1. **Idle has visible AI frame-to-frame redraws instead of the specified stable 1 px tray bob and blink.** `docs/DESIGN.md:137` defines idle as “1 px tray bob, blink”; `assets/sprites/characters/ali_idle.json:2-6` makes it a 4-frame, 6 FPS loop. In the real `ali_idle.png` frames, hair, face, shirt/apron contours, legs, and the held arm redraw between each adjacent frame. After independently aligning each following frame by every offset in [-2, 2] px, 508/770 (65.97%), 598/815 (73.37%), and 646/886 (72.91%) opaque union pixels differ for transitions 0→1, 1→2, and 2→3. The visual proof and measurements are `progress/evidence/task-20261129-06/critic/idle-consecutive-diff.png` and `progress/evidence/task-20261129-06/critic/idle-diff-metrics.json`; the normal frame strip is `progress/evidence/task-20261129-06/critic/ali_idle-frames.webp`. At 6 FPS this produces a visible boiling/flickering idle rather than the intended restrained loop, breaking the same-character and readable-animation criterion in `docs/tasks/testing/task-20261129-06.md:33`.

   **Correction:** Redraw or regenerate only `ali_idle` from one canonical standing frame. Keep the head, hair, face (except the one blink), shirt, apron, towel, legs, sandals, and tray shape fixed. Make the only positional motion the documented 1 px tray bob, with one intentional eyelid change for the blink. Re-run `check.py` on all sheets and provide a new independently inspectable idle frame strip/difference report.

## Biggest remaining gap

Replace the unstable four-frame idle loop with a stable tray-bob-and-blink cycle. All other checked asset-format, metadata, frame-count, palette, and task-ledger evidence is currently satisfactory.
