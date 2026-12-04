# Handoffs

One entry per finished (or failed) task, newest at the bottom. Every entry names the agents and models that did the work.

Entry format:

```
## YYYY-MM-DD · task-YYYYMMDD-NN · Title
- Status: done | failed (attempt N)
- Builder: <agent> (<model>)
- Critic: <agent> (<model>) · Judges: <count> (<model>) or n/a
- What was done: ...
- Evidence: progress/evidence/<task-id>/...
- Commits: <sha> <message>
- Biggest remaining gap: ...
- Next: ...
```

---

## 2026-11-29 · task-20261129-01 · Requirements, plan and project documents
- Status: done (plan approved by the user on 2026-11-29; generation budget raised to $100, audio included)
- Builder: lead agent (Claude Opus 5.5), no sub-agents
- Critic: the user (requirements approved 2026-11-29)
- What was done:
  - Reference analysis: Stardew Valley site and 10 Steam screenshots (UI kit, pixel scale, palette, night lighting); Kaboom! and Game & Watch Chef for gameplay; WarioWare and Fruit Ninja for feedback.
  - Stack research: Phaser 4.2.1 (latest stable, ships agent docs in `node_modules/phaser/skills`), Vite 8.4, Vitest 5.1, Playwright 1.65; TypeScript pinned to 6.0.3 because typescript-eslint 8.74 supports TS < 6.1; media-gen providers available (OpenAI, Google, fal, OpenRouter, Runway, ElevenLabs, Edge TTS); Playwright phone profiles (iPhone 14 landscape 750x340, Pixel 7 landscape 863x360); GitHub CLI logged in as `onimusya`.
  - Two batches of requirement questions answered; requirements summary approved, including a public repo and a style checkpoint before sprite generation.
  - Wrote AGENTS.md, docs/SPEC.md (3 phases with acceptance criteria F1-F8, E1-E7, X1-X4), docs/DESIGN.md, this file, the task template, tasks 02-27, the assets skeleton and ledger, and a secure .gitignore.
- Evidence: the documents themselves; research captures in git-ignored `.research/`.
- Commits: 331649b docs: project plan, spec, design guide, agent rules and task board; ec661f4 docs(task-20261129-02): add .gitattributes to scaffold scope; plus the budget update commit.
- Biggest remaining gap: nothing is built yet; the art style is unproven until task 04's blind judging and the user's checkpoint.
- Next: user approves the plan, then tasks 02 (scaffold, repo, CI, Pages) and 04 (style exploration and reference screens) start in parallel, followed by 03.

---
## 2026-11-29 · task-20261129-02 · Project scaffold, GitHub repo, CI and Pages deploy
- Status: done
- Builder: wf-coder (claude-sonnet-5.5), first run and the Pages fix (added a `master` deployment branch policy to the `github-pages` environment through the GitHub API, commit 1882f17)
- Critic: wf-code-reviewer (gpt-5.6-terra) PASS on origin/master 1882f17. An earlier critic run stopped on a model usage limit and gave no verdict. An intermediate critic pass found the Pages deploy failing, which led to the fix. Judges: n/a
- What was done: Phaser 4.2.1 + Vite 8 + TypeScript 6 strict scaffold, Boot scene with logical-size scaling, `?debug=1` hook, Vitest and Playwright (7 projects), lint rule forbidding Phaser in `src/sim/`, CI and Pages workflow with least-privilege permissions, public repo `onimusya/mamak-mania-2d`, asset-loading decision.
- Evidence: progress/evidence/task-20261129-02/ (`final-*` files from the critic). Actions run https://github.com/onimusya/mamak-mania-2d/actions/runs/46208344788 (success). Pages: https://onimusya.github.io/mamak-mania-2d/
- Commits: 8faa224 feat: project scaffold; d34a665 docs: builder report; d812322 docs: re-enable pushes; 1882f17 fix: allow master in github-pages environment
- Biggest remaining gap: none for this task.
- Next: task 03 (progress page and critic tooling).
---
## 2026-11-29 · task-20261129-03 · Live progress page and critic tooling
- Status: done
- Builder: wf-coder (claude-sonnet-5.5), three rounds. Critic: wf-code-reviewer (gpt-5.6-terra, fresh context): Attempt 1 FAIL (preview bound to ::1 only), Attempt 2 FAIL (resolved failure kept as current gap), round 3 PASS. Judges: n/a. Finalizer: wf-coder (claude-sonnet-5.5)
- What was done: static progress page (progress/, no framework) fed by 
pm run progress (scripts/progress/update.mjs, idempotent, --check); critic tools scripts/critic/capture.mjs, make-ab.mjs, score-ab.mjs; preview binds 127.0.0.1; verdicts keep attempt order and only the current verdict feeds Next gaps.
- Evidence: progress/evidence/task-20261129-03/ (critic-round3-* files: build, idempotency, A/B run of 22 pairs balanced 11/11, scoring fixture, desktop and phone screenshots of local and deployed page).
- Commits: 4d5c910 feat: live progress page and critic tooling; 31289d3 fix: preview binds 127.0.0.1; da6ee98 fix: verdict attempt order; plus the finalize commit.
- Biggest remaining gap: none for this task.
- Next: tasks that depend on 03 (style and reference work, task 04) proceed.

---
## 2026-11-29 · task-20261129-04 · Style exploration and the full reference screen set
- Status: done (critic PASS in round 4; user approved the style from the contact sheet at 894c0e1)
- Builder: wf-coder, 5 runs: style exploration, R01-R16 set, review rounds 1 to 3 (model not recorded for the earlier runs; this run, review round 3: claude-sonnet-5.5). Setup, explore and tally steps: model not recorded.
- Critic: wf-code-reviewer (gpt-5.6-terra, round 4 PASS; rounds 1 to 3 CHANGES_REQUESTED, models not recorded) · Judges: 3 blind wf-code-reviewer judges (claude-sonnet-5.5, gpt-5.6-sol, claude-opus-5). Lead: top-level session.
- What was done: 12 style candidates from 3 models (gpt-image-2, Nano Banana 2.1, Recraft V4.1) judged blind; gpt-image-2 won 12 of 12 screen picks and 3 of 3 overall. 35 true-size references (R01-R16 desktop 640x360 and phone 794x360, R13 portrait 195x332, plus R04b and R12b) with @3x previews, snapped to the 88-colour palette, a contact sheet, prompts in assets/prompts/task-20261129-04/. Spend $14.176 of $20 (83 ledger rows).
- Evidence: progress/evidence/task-20261129-04/ (style-judging/, reference/, critic-round4/, ledger-summary.json); review .agents/tasks/task-20261129-04/review-r4.md
- Commits: bc88c25 style candidates and snap script; b52deb9 judging; e9ae059 R01-R16; e4778c2 round 1; 2178b19 round 2; 626b4e3 waiver; a4497df user approval; 8e17f34 round 3 (hashes after rebase onto ed1b66e); plus the finalize commit.
- Biggest remaining gap: No blocker remains. Later implementation tasks still need to turn these references into live screens and run real-output blind A/B checks.
- Next: tasks 05 onward (asset pipeline, sprite sheets 06-11) use these references as the bar.

## 2026-11-29 · lead hotfix (no task file) · CI deploy ordering
- Status: done
- Builder: lead agent (Claude Opus 5.5), no sub-agents
- What was done: task 04's finalize had to re-run CI because an older commit's deploy finished after a newer one and overwrote Pages. `.github/workflows/ci-deploy.yml` now gives the `verify` job a `verify-${{ github.ref }}` concurrency group with `cancel-in-progress: true`, so a newer push cancels an older verify and older commits can no longer reach deploy last. Deploys keep the `pages` group without cancellation. Also removed the merged task 04 worktree and branch, and added a PowerShell text-encoding rule to AGENTS.md section 6.
- Evidence: the Actions run for this commit.
- Next: task 05 is running; tasks 06-11 start when it is done.
## 2026-11-29 · task-20261129-05 · Pixel-art cleanup pipeline and sheet checker
- Status: done
- Builder: wf-coder (claude-sonnet-5.5), three rounds. Critic: wf-code-reviewer (gpt-5.6-terra, fresh context): Attempt 1 FAIL (`process` accepted `--fps 0`, byte counts in progress data depended on line endings), Attempt 2 FAIL (`check` passed a sheet with `fps: NaN` that `preview` could not render), Attempt 3 PASS on `ee3c02d`. Judges: n/a.
- What was done: in-house Python pipeline under `scripts/assets/pixelart/` (process, nine-check `check`, `preview`) that turns AI-generated art into palette-locked, frame-aligned game sheets, with 51 asset unit tests (`npm run test:assets`). Research comparing five open-source candidates is in `docs/research/pixel-pipeline.md`. Four samples (character, item, background, UI panel) were generated with gpt-image-2 and pass every applicable check. The Ali preview GIF plays at 13.99 fps against 14 fps in the JSON.
- Evidence: `progress/evidence/task-20261129-05/` (`critic/final/` holds the Attempt 3 run: run-samples, asset-tests, npm-test, gif-timing, ledger-total, licence verification, regressions for non-finite fps; `research/` holds the candidate comparison images).
- Cost: four ledger rows, $0.856 total, within the $3 cap.
- Commits: c0a9f21 feat: pipeline, checker, previews, research; 0706bd7, 54be247, f3aa468, ee3c02d fixes from the critic's failed rounds; plus the finalize commit.
- Biggest remaining gap: fine, grid-free source art remains lossy when reduced to game resolution. Later asset tasks should prompt for chunkier source pixels and inspect the generated previews.
- Next: asset tasks that need sprites (06 onward) run their sheets through `scripts/assets/pixelart` and request chunkier source pixels.

## 2026-11-29 · task-20261129-10 · Environments and title art
- Status: done (critic PASS on the first critic run; no fail attempts)
- Builder: wf-coder (claude-sonnet-5.5)
- Critic: wf-code-reviewer (gpt-5.6-terra), fresh context, PASS. Judges: n/a (no visual A/B judging was required by the task). Setup, finalize and merge: wf-coder (claude-haiku-5.5)
- What was done:
  - 29 background sheets in assets/backgrounds/ for the Mamak interior (static layers, fan, lights, tubes, TV, curry steam, clock hands), the title exterior (sky, storefront with sign, stars, string lights) and Pasar Malam (sky, facades, stalls, three crowd rows, road, bulbs, burger steam, dry and rain variants with drips and puddles).
  - gpt-image-2 generated the base scenes and animation grids; scripts/assets/env_build.py palette-locks them and cuts the layers. All 29 sheets pass scripts/assets/check.py.
  - Critic re-rendered 12 composites (4 scenes at 640, 794 and 863 px wide) and confirmed each is fully covered to its edges. Mamak play-volume edge share is 0.4293 against reference R05 0.5263; Pasar rain is 0.3948 against R15 0.5457.
- Evidence: progress/evidence/task-20261129-10/ (critic-check.txt, critic-animation.json, critic-ledger.json, critic-render-report.json, critic-composites/, plus the builder files check-report.json, env-metrics.json, layer-contact-sheet.webp, item probes and composites)
- Ledger: $1.498 for this task (7 gpt-image-2 calls at $0.214), under the $10 cap.
- Commits: efb9fce feat(task-20261129-10): environment layers (builder, to testing); this commit: docs(task-20261129-10): critic PASS, move to done
- Biggest remaining gap: task 09 must validate its real dark bomb sprite over the dark Pasar crowd and night gaps. The sample probe gives a minimum OKLab distance of 0.037 at 4 of 11 Pasar rain positions, and no real item sprite exists yet.
- Next: task 09 (gameplay items) checks the real bomb sprite against the Pasar crowd and rain layers, using the contact sheet and the item probe method from this task.
## 2026-11-29 · task-20261129-11 · UI kit, fonts, logo and touch controls
- Status: failed (attempt 1)
- Builder: wf-coder (claude-sonnet-5.5)
- Critic: wf-code-reviewer (gpt-5.6-terra, fresh context) · Judges: n/a
- What was done: the builder supplied code-drawn UI panels, controls, icons, cursor, touch controls, and callouts; generated logo variants; and Jersey 10/Tiny5 BMFont assets with OFL files. The critic independently checked 60 UI sheets, 66 non-exempt contrast samples, the $0.856 task ledger, official font licences, the production build, and debug-hook captures at all required viewports.
- Evidence: `progress/evidence/task-20261129-11/` (`critic-review.txt`, `ui-kit-sheet.png`, `critic-live-*`, `critic-ledger-summary.json`)
- Commits: 36dbbdb feat(task-20261129-11): UI kit, fonts, logos and touch controls; critic verdict commit follows this entry.
- Biggest remaining gap: `logo_large.png` and `logo_small.png` omit the steam curls required by DESIGN section 9.5.
- Next: triage task-20261129-11 back to pending, add palette-locked binary-alpha steam curls to both required logo variants, then repeat asset checks and UI-kit review.
---
## 2026-11-29 · task-20261129-11 · UI kit, fonts, logo and touch controls
- Status: done (critic PASS in attempt 3; attempt 1 was FAIL, attempt 2 was the builder fix)
- Setup: wf-coder (claude-haiku-5.5) · Builder: wf-coder (claude-sonnet-5.5), two build rounds · Finalizer: wf-coder (claude-sonnet-5.5)
- Critic: wf-code-reviewer (gpt-5.6-terra, fresh context): attempt 1 FAIL (steam curls missing from both logos), attempt 3 PASS · Judges: n/a
- What was done: five 9-slice panels, three button styles with five states, settings controls, 22 icon strips, touch buttons, cursor, eleven callout words, three logos (steam curls added in attempt 2 by `scripts/assets/uikit/logo_steam.py`), Jersey 10 and Tiny5 (OFL 1.1) with bitmap fonts at 8, 12, 16 and 24 px. 60 of 60 UI sheets pass `check`; 66 text samples, 0 contrast failures. Ledger total for the task: $0.856 of the $6 cap.
- Evidence: `progress/evidence/task-20261129-11/` (`ui-kit-sheet.png`, `contrast.md`, `check-ui.txt`, `critic-r2-report.md`, `critic-r2-references.webp`, `critic-r2-check-ui.txt`, `critic-r2-kit.txt`, `critic-r2-ledger.json`, `critic-r2-live/`)
- Commits: 36dbbdb feat: UI kit, fonts, logos and touch controls; 71ce003 fix: steam curls on the logos; e937591 docs: critic PASS with fresh evidence; the finalize commit follows.
- Biggest remaining gap: screen assembly and live touch input use are deferred to tasks 13-14; no task-11 blocker remains.
- Next: tasks 13-14 assemble the screens with this kit.
---
## 2026-11-29 · task-20261129-06 · Ali sprite sheets
- Status: done (critic PASS in round 3)
- Builder: wf-coder (claude-sonnet-5.5), three runs: the initial build, attempt 2 (durian in stun) and attempt 3 (idle rebuilt in code). Planner: wf-planner (claude-sonnet-5.5). Critic: wf-code-reviewer (gpt-5.6-terra, fresh context): round 1 FAIL (stun had no durian), round 2 FAIL (idle boiled between frames), round 3 PASS. Judges: n/a. Finalize: wf-coder (claude-haiku-5.5).
- What was done: 14 Ali animation sheets from DESIGN 6.1 (idle, run, jump_up, fall, land, dive, slide, getup, hurt, slip, stumble, stun, faint, celebrate) at 48x64 plus a 32x32 portrait, 15 sheets in `assets/sprites/characters/`, all 9 `check` checks pass. Method in `docs/research/sprite-consistency.md`: anchor sheet edited from reference crops, pose boards per chunk, cleanup at a fixed scale. Idle is built in code from one canonical frame (`scripts/art/ali_idle_loop.py`) and stun gets code-drawn circling stars (`scripts/art/ali_stun_stars.py`).
- Critic rounds: 3 (2 FAIL, 1 PASS).
- Ledger: $5.52 for this task (24 `image edit` rows in `assets/ledger.csv`), cap $14.
- Evidence: `progress/evidence/task-20261129-06/` (`critic/` holds the critic's final captures and checks, `critic-notes.md` is the review, `contact-sheet.png`, `check-report.json`, `ledger-total.json`, `review/`, `compare/`, `reports/`); GIF previews in `assets/sprites/_preview/`.
- Commits: cf04a63 feat: Ali sprite sheets; 51b635d fix: durian and stars in stun (critic round 1); 6d3127a fix: stable idle loop (critic round 2); adf2f47 docs: start and research; plus the finalize commit.
- Biggest remaining gap: the sheets are not yet in a running scene. Runtime integration is left to later tasks. The belly slide, dive, slip and faint frames are shrunk by up to 10% to fit 48 px, and small faces at 48x64 read weakly (blink, hurt mouth).
- Next: tasks 07 and 08 reuse the sprite method in `docs/research/sprite-consistency.md`.

## 2026-11-29 · task-20261129-09 · Items, hazards, VFX and item icons
- Status: failed (attempt 1)
- Builder: wf-coder (claude-sonnet-5.5)
- Critic: wf-code-reviewer (gpt-5.6-terra), fresh context, FAIL. Judges: n/a.
- What was done: 15 item/hazard sheets, 15 icons and 19 VFX sheets were reviewed frame by frame. The critic independently ran all nine checks, a shuffled silhouette test, greyscale bomb comparison, real-background readability inspection, exact metadata review and ledger calculation.
- Evidence: `progress/evidence/task-20261129-09/critic-attempt1-*` plus the builder's real-background composites in the same folder.
- Commits: c0882aa builder handoff; critic failure commit from this review.
- Biggest remaining gap: the item animation language does not preserve at-a-glance identity. Roti is edge-on for 5 of 8 frames, and golden variants share the same silhouettes and motion as their normal versions.
- Next: correct the four blockers in the task's Critic verdict section, regenerate affected sheets, JSON, previews and readability evidence, then return the task to testing.

## 2026-11-29 · task-20261129-09 · Items, hazards, VFX and item icons
- Status: failed (attempt 2)
- Builder: wf-coder (claude-sonnet-5.5)
- Critic: wf-code-reviewer (fresh context, model not exposed to session) · Judges: n/a
- What was done: attempt 2 corrected the prior golden silhouettes, Roti Canai flat spin, bomb 4@16 metadata and production one-shot loop flags. The critic independently checked 49 sheets, inspected all item, VFX and icon frames, ran a shuffled silhouette test, checked the bomb in greyscale and composited assets over real Mamak and Pasar backgrounds at 640x360 and 2250x1020.
- Evidence: `progress/evidence/task-20261129-09/critic-attempt2-*`
- Commits: 61d33fc builder fix; critic failure commit from this review
- Biggest remaining gap: the shuffled silhouette-only test identified only 10 of 15 assets correctly, including confusing the bomb with food/drink silhouettes.
- Next: revise the five ambiguous silhouettes and/or baked motion, restore one-cycle previews for `loop: false`, regenerate evidence, and return the task to testing.

## 2026-11-29 · task-20261129-09 · Items, hazards, VFX and item icons
- Status: failed (attempt 3)
- Builder: wf-coder (claude-sonnet-5.5)
- Critic: wf-code-reviewer (fresh context, model not exposed to session) · Judges: n/a
- What was done: attempt 3 added distinct bomb, Teh Tarik, cendol and burger outlines and restored one-cycle one-shot GIF previews. The critic independently checked 49 sheets, inspected every item, hazard, VFX and icon frame, ran a fresh shuffled silhouette test, verified greyscale bomb identity, checked dry and rainy real-background composites at 640x360 and 2250x1020, checked metadata, previews and the ledger.
- Evidence: `progress/evidence/task-20261129-09/critic-attempt3-*`
- Commits: 59fdef7 builder fix; critic failure commit from this review
- Biggest remaining gap: four of 15 silhouettes were still misidentified in two swapped pairs; Roti John also spins flat instead of tumbling end over end.
- Next: correct both silhouette pairs and Roti John's movement, regenerate evidence, and return the task to testing.

## 2026-11-29 · task-20261129-09 · Items, hazards, VFX and item icons
- Status: done (critic PASS on attempt 4)
- Builder: wf-coder (claude-sonnet-5.5) · Critic: wf-code-reviewer (gpt-5.6-sol, fresh context) · Judges: n/a · Setup and finalize: wf-coder (claude-haiku-5.5, claude-sonnet-5.5)
- What was done: 15 item and hazard sheets, 15 16x16 icons and 19 code-drawn VFX sheets for Mamak and Pasar Malam modes. Attempts 1 to 3 failed on silhouette identity, Roti Canai spin, bomb frame counts and one-shot loop flags; attempt 4 fixed roti silhouettes, the Keropok Lekor and Roti John pair, and gave Roti John an end-over-end tumble. The critic ran the checker (49/49 sheets), inspected every frame, named all 15 silhouettes correctly in a blind test, and checked real-background composites at 640x360 and 2250x1020.
- Evidence: `progress/evidence/task-20261129-09/critic-attempt4-*`, review in `.agents/tasks/task-20261129-09/review.md`
- Commits: 3268915 critic PASS attempt 4, 7d67314 builder fix attempt 4 (before rebase; final shas in master history)
- Ledger total: $0.856 of the $8 cap (4 rows)
- Biggest remaining gap: no blocker for this asset task. Gameplay integration must wire these sheets into the running game and validate them in live motion.
- Next: wire items, hazards, VFX and icons into the gameplay scene.
## 2026-11-29 - task-20261129-07 - Anneh Rajan sprite sheets
- Status: done (critic PASS in attempt 2; attempt 1 was FAIL)
- Builder: wf-coder (claude-sonnet-5.5), two rounds - Critic: wf-code-reviewer (fresh context; the critic notes record the model id gpt-5.6-terra, the hand-off named gpt-5.6-sol) - Generation model: gpt-image-2 - Judges: n/a
- What was done: 10 Anneh Rajan sheets (idle_flip, walk, windup, throw, react_drop, amuk_transform, amuk_idle, rapid_throw, pant, happy), 40 frames at 64x80, with JSON including hand and release metadata. Attempt 1 failed on boiling loops and a 47.5 px held-item jump at release. Attempt 2 rebuilt the five loops from locked pixels (scripts/art/anneh_loops.py) and redrew the throw as one continuous arm (largest hand step 30.0 px). Critic re-ran check 10 of 10 and measured head-box changes of max 54 (idle_flip), 0 (walk, amuk_idle, rapid_throw) and 32 (pant) pixels.
- Evidence: progress/evidence/task-20261129-07/ (critic-notes.md, critic/attempt2/, check-report.txt, contact-sheet.webp, hand-path.json, loop-metrics.json, ledger.json)
- Commits: 15f54a1 feat: Anneh sheets (to testing); b3d0fb2 fix: loops rebuilt, one-arm throw; the critic PASS commit follows.
- Ledger: $4.60 for this task (20 gpt-image-2 edit calls), under the $10 cap.
- Biggest remaining gap: live game integration must confirm the 20 fps rapid-throw loop and four release events stay readable with actual item sprites.
- Next: the gameplay scene task spawns real item sprites from the recorded hand and release points and checks the rapid-throw readability.
---
## 2026-12-04 · task-20261129-12 · Game rules core (headless simulation) and unit tests
- Status: done (critic PASS, one round of revisions then PASS on second builder submission)
- Builder: wf-coder (claude-sonnet-4.6)
- Critic: wf-code-reviewer (claude-opus-4.6, fresh context) · Judges: n/a
- What was done: Complete headless game-rules simulation in `src/sim/` — seeded RNG, fixed 1/120 s timestep, hero movement (run/jump/dive/slide/cooldown), item flight paths (arc, high-lob, wavy Teh Tarik), catch detection with perfect zone, scoring and combo system (×1/×2/×3), lives and extra-life milestones, Boss Marah meter, bombs (touch and blast), invulnerability, level progression (L1–L10), item weights and interpolation, chef movement, director with fairness constraints, game-over, phase 2/3 event hooks. `createSim()` public API, typed event stream, input log record and replay, bot interface. All gameplay numbers in `src/config/gameplay.ts`; all player-facing strings in `src/i18n/en.ts`. Architecture rule enforced: no Phaser/DOM imports in `src/sim/`. 198 unit tests in 9 files (sim.test.ts, sim-determinism.test.ts, sim-fairness.test.ts, sim-coverage.test.ts) covering every SPEC §5.1, §6.1–6.4, §7.1–7.4 clause with boundary values. First critic run raised BLOCKER F1 (§7.4.2 bomb proximity used relative flight time instead of absolute sim time); builder fixed by threading `elapsedS` through `pickTarget()` and extending the fairness window to 7200 frames.
- Evidence: `progress/evidence/task-20261129-12/unit-tests.txt`, `progress/evidence/task-20261129-12/coverage-report.txt`
- Commits: c7cfa9a feat(task-20261129-12): headless sim, unit tests, fairness checks; dde2a14 fix(task-20261129-12): absolute bomb landing time in pickTarget (SPEC 7.4.2)
- Biggest remaining gap: tests use imported config constants rather than hardcoded SPEC literal values for boundary assertions — a config-pinning test block would fully close the gap.
- Next: task-20261129-13 (gameplay scene rendering) wires this sim into Phaser and runs at 60 fps.

## 2026-12-03 · task-20261129-08 · Supporting cast sprite sheets
- Status: done (closed by lead ruling, not a critic PASS on the original criterion wording)
- Builder: wf-coder — rounds 1-15 (the earlier sonnet builder), then claude-sonnet-5 for the final fix round in this run
- Critic: wf-code-reviewer, fresh context every round — rounds 1-15 (the earlier sonnet critic), then claude-opus-4.7 for the final review in this run · Judges: n/a
- What was done: 29 sheets for Abang Teh, Oyen, Customers A-D, Abang Burger and the Pasar Malam crowd, covering every DESIGN 6.3 entry. 44/44 sheets pass `check`, 43/43 previews play at JSON fps, $10.35 of $12 spent (45 ledger rows, 0 duplicates). Rounds 1-3 fixed a scale-seam defect, a floating burger with broken anatomy, and missing/incorrect customer props (newspaper, glasses). Rounds 4-10 chased a sleeveless Abang Teh through seven dedicated fix attempts without ever producing a visible sleeve on the arm. Rounds 11-13 detoured into a style regression (a full AI regeneration that fixed the sleeve but broke style consistency with Ali/Abang Burger, then fixed the style back). Rounds 14-15 narrowed the remaining sleeve defect to specific frames (idle_pull F1/F3, cheer F1/F2, throw F0-F2) and improved most of them, but round 15's critic still failed `ateh_throw` F0-F2 — the throwing arm's sleeve fabric was a 1-2px sliver at the shoulder, with the rest of the arm bare skin.
- Honest note on the sleeve criterion: after 12 consecutive failed fix attempts (iterations 4-15) could not put a legible sleeve-to-skin boundary on `ateh_throw`'s primary action frames, the lead closed the criterion by ruling rather than sending it back for a 13th attempt. The ruling: a sleeve is required on the upper arm only where the arm is near the body or extended, with a bare forearm and hand where DESIGN.md or reference R06 show them; fully raised overhead arms (all `ateh_idle_pull` frames, 3 of 4 `ateh_cheer` frames) are exempt. A fresh-context final review (claude-opus-4.7) measured `ateh_throw` F0-F2 against this ruling with a per-pixel shoulder/upper-arm/forearm band classification and confirmed none of the three frames is fully bare skin from shoulder to elbow, so the ruling's fail condition is not met. The original criterion as first worded (implicitly expecting a visible sleeve on every pose including fully raised arms) was never fully met; the task closes on the relaxed, lead-approved reading of it, not on the original wording.
- Evidence: `progress/evidence/task-20261129-08/` (check-report.json, ledger-total.json, contact-sheet.webp, preview GIFs, review/ through review16/ for each critic round) and `test-results/final-review/review.md` (final review, not committed — gitignored under `test-results/`).
- Commits: 42d556c..4c73994 (rounds 1-15, builder fixes and critic verdicts); this entry's commit moves the task to done with the lead ruling and final review recorded.
- Biggest remaining gap: on the fully-raised-arm frames the lead ruling exempts, the raised arm still reads as one continuous skin tone from shoulder to hand; a future polish pass could add a cream cuff at the biceps to match Ali's raised-tray-arm pose.
- Next: integrate the sheets into a running scene; revisit the raised-arm sleeve cuff only as a cosmetic polish item, not a blocker.

---
## 2026-12-04 · lead hotfix (no task file) · Spec pins for the rules core (follow-up to task-20261129-12)
- Status: done
- Agent: wf-coder sub-agent (Kiro, model: Claude Opus 4.x family; exact model id not exposed to the agent)
- What was done: added `tests/unit/sim-spec-pins.test.ts` (67 tests). It asserts the literal SPEC 5.1, 6.1-6.4, 7.1-7.4 numbers against the real sim with hardcoded values and does not import tunables. Behaviour pins: tray edge at 14.9 and 15.1 px, catch tolerance 3.9 and 4.1 px, perfect zone 4.9 and 5.1 px, combo at the 4th/5th and 9th/10th catch, blast hit at 25.9 px and miss at 26.1 px, invulnerability window, meter of 3 drops, extra life at 2,500 and +250 at 5 lives, dive phase frame counts, dive cooldown, level table, caps. No tunable or rule was changed.
- Mutation proof: 80 single-value mutations (config and sim) run in a temp copy of the repo; 80 killed, 0 survived. Table: `progress/evidence/task-20261129-12/mutation-pins.md`.
- Checks: npm run lint, typecheck, test (265 passed) and build all pass.
- Findings for the lead (not changed): jump apex measures 42.6 px against SPEC 44 px (120 Hz integrator); the throw timer of 1.2 s runs before the 0.25 s wind-up, so throws are about 1.45 s apart at L1; `trayY()` and `reachableDistance()` hardcode numbers instead of reading the config. Details in the mutation file.
- Biggest remaining gap: the two SPEC readings above (jump apex, time between throws) need a lead decision.
---
## 2026-11-29 · lead hotfix (no task file) · Sim readings: jump apex and release-to-release throw interval
- Status: done
- Agent: wf-coder sub-agent (Kiro, model: Claude Opus 4.x family; exact model id not exposed to the agent)
- What was done: lead rulings from the spec-pin run. Jump: `HERO_GRAVITY` 1368 and `HERO_JUMP_VY0` -352.7 give a measured apex of 44.0 px and 62 frames (0.517 s) at 1/120 s. Throw interval: SPEC 7.1 is release-to-release, so after a release the rest timer is `max(0, interval - 0.25)` (`restBeforeWindup` in `src/sim/director.ts`) and the 0.25 s wind-up runs inside the interval. The step that starts the wind-up now counts as its first step, with a 1e-9 s timer tolerance, so spacing is exact in sim steps. Releases measure 1.2 / 0.8 / 0.45 s apart at L1 / L5 / L10 (feints included). Double throws share one release; feints use the same rest timer; golden roti has its own timer and is unchanged; bomb proximity and reachability code is unchanged and its tests pass. Pin tests updated; SPEC change log and `docs/research/sim-architecture.md` record the rulings.
- Mutation proof (touched lines only): 8 of 8 killed, see `progress/evidence/task-20261129-12/mutation-pins.md`.
- Checks: npm run lint, typecheck, test (266 passed, including the 200-seed fairness and determinism tests, unchanged), test:assets and build.
- Sim rules changed: tasks 13 and 14 should rebase onto master.
- Biggest remaining gap: the jump apex and the interval are pinned only in the sim; a visual check that the hero and chef animations still match the new timings (shorter wind-up gap at L10) has not been done.