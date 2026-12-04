# Mutation proof for tests/unit/sim-spec-pins.test.ts

Task: task-20261129-12 (game rules core), follow-up pins. Date: 2026-12-04.

Method: the repo was copied to a temp directory (never the working tree). For each row one value was changed in `src/config/gameplay.ts` or one rule in `src/sim/*.ts`, then `npx vitest run tests/unit/sim-spec-pins.test.ts` ran once. The file was restored before the next row. Baseline in the copy: 67 tests, 0 failed.

Result: 80 mutations, 80 killed, 0 survived.

| # | Mutation | Tests failed | First failing test |
|---|---|---|---|
| 1 | HERO_MAX_SPEED: 220 -> 230 | 2 | 5.1 movement pins max run speed is exactly 220 px/s, both directions |
| 2 | HERO_ACCEL: 1600 -> 1700 | 3 | 5.1 movement pins ground acceleration is 1600 px/s^2 (160 px/s after 0.1 s) |
| 3 | HERO_DECEL: 2200 -> 2000 | 2 | 5.1 movement pins ground deceleration is 2200 px/s^2 (220 -> 110 px/s after 0.05 s) |
| 4 | HERO_AIR_CONTROL: 0.8 -> 0.7 | 2 | 5.1 movement pins air control is 80% of ground acceleration (128 px/s after 0.1 s) |
| 5 | HERO_GRAVITY: 1302.4 -> 1400 | 1 | 5.1 movement pins jump apex is 44 px at the design value; the 120 Hz integrator measures 42-44.5 px |
| 6 | DIVE_LUNGE_TIME: 0.25 -> 0.3 | 3 | 5.1 movement pins dive: 0.25 s lunge, 0.35 s slide, 0.15 s get-up (30 + 42 + 18 frames = 0.75 s) |
| 7 | DIVE_LUNGE_SPEED: 400 -> 420 | 2 | 5.1 movement pins dive lunges at 400 px/s and slides to a stop: 100 px lunge, about 168 px in total |
| 8 | DIVE_SLIDE_TIME: 0.35 -> 0.4 | 3 | 5.1 movement pins dive: 0.25 s lunge, 0.35 s slide, 0.15 s get-up (30 + 42 + 18 frames = 0.75 s) |
| 9 | DIVE_GETUP_TIME: 0.15 -> 0.2 | 2 | 5.1 movement pins dive: 0.25 s lunge, 0.35 s slide, 0.15 s get-up (30 + 42 + 18 frames = 0.75 s) |
| 10 | DIVE_COOLDOWN: 1.0 -> 1.1 | 2 | 5.1 movement pins dive cooldown is 1.0 s from dive start: refused at 0.95 s, accepted at 1.05 s |
| 11 | DIVE_COOLDOWN: 1.0 -> 0.9 | 2 | 5.1 movement pins dive cooldown is 1.0 s from dive start: refused at 0.95 s, accepted at 1.05 s |
| 12 | TRAY_WIDTH: 30 -> 32 | 2 | 6.1 catching pins tray is 30 px wide: caught at 14.9 px from centre, missed at 15.1 px (both sides) |
| 13 | TRAY_WIDTH: 30 -> 28 | 2 | 6.1 catching pins tray is 30 px wide: caught at 14.9 px from centre, missed at 15.1 px (both sides) |
| 14 | CATCH_TOLERANCE_Y: 4 -> 5 | 2 | 6.1 catching pins vertical tolerance is 4 px around the tray top (280): caught at +-3.9, missed at +-4.1 |
| 15 | CATCH_TOLERANCE_Y: 4 -> 3 | 2 | 6.1 catching pins vertical tolerance is 4 px around the tray top (280): caught at +-3.9, missed at +-4.1 |
| 16 | PERFECT_ZONE_WIDTH: 10 -> 12 | 2 | 6.1 catching pins perfect zone is the centre 10 px: perfect at 4.9 px, plain catch at 5.1 px |
| 17 | PERFECT_ZONE_WIDTH: 10 -> 8 | 2 | 6.1 catching pins perfect zone is the centre 10 px: perfect at 4.9 px, plain catch at 5.1 px |
| 18 | PERFECT_BONUS: 10 -> 15 | 3 | 6.1 catching pins perfect catch is worth +10: roti canai 10 -> 20 points, plain stays 10, and a perfect event carries 10 |
| 19 | COMBO_TIER2_THRESHOLD: 5 -> 6 | 5 | 6.2 / 6.4 scoring pins perfect bonus is added before the multiplier: (food + 10) x combo |
| 20 | COMBO_TIER2_THRESHOLD: 5 -> 4 | 4 | 6.2 / 6.4 scoring pins combo: catches 1-4 are x1, the 5th catch is x2 (same catch gets the new multiplier) |
| 21 | COMBO_TIER3_THRESHOLD: 10 -> 11 | 4 | 6.2 / 6.4 scoring pins combo: the 10th catch is x3 |
| 22 | COMBO_TIER3_THRESHOLD: 10 -> 9 | 5 | 6.2 / 6.4 scoring pins combo: catches 1-4 are x1, the 5th catch is x2 (same catch gets the new multiplier) |
| 23 | STARTING_LIVES: 3 -> 4 | 8 | 6.3 lives and bomb pins start with 3 lives, no invulnerability, empty meter |
| 24 | MAX_LIVES: 5 -> 6 | 3 | 6.3 lives and bomb pins at 5 lives the 7,500 milestone gives +250 points instead of a life |
| 25 | LIFE_MILESTONE: 2500 -> 2000 | 3 | 6.3 lives and bomb pins +1 life at 2,500 (not at 2,499), again at 5,000; capped at 5 lives |
| 26 | MILESTONE_MAX_LIVES_BONUS: 250 -> 200 | 3 | 6.3 lives and bomb pins at 5 lives the 7,500 milestone gives +250 points instead of a life |
| 27 | MARAH_SEGMENTS: 3 -> 4 | 2 | 6.3 lives and bomb pins Boss Marah meter: 3 drops cost one life; 2 drops cost none |
| 28 | INVULNERABLE_TIME: 1.5 -> 1.4 | 2 | 6.3 lives and bomb pins bomb touch costs exactly 1 life and the invulnerability window is 1.5 s |
| 29 | INVULNERABLE_TIME: 1.5 -> 1.6 | 2 | 6.3 lives and bomb pins bomb touch costs exactly 1 life and the invulnerability window is 1.5 s |
| 30 | BOMB_BLAST_RADIUS: 26 -> 27 | 3 | 6.3 lives and bomb pins floor blast radius is 26 px: hit at 25 and 25.9 px, safe at 26.1 and 27 px (both sides) |
| 31 | BOMB_BLAST_RADIUS: 26 -> 25 | 3 | 6.3 lives and bomb pins floor blast radius is 26 px: hit at 25 and 25.9 px, safe at 26.1 and 27 px (both sides) |
| 32 | LEVEL_DURATION: 30 -> 31 | 4 | 7.1 level table pins bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30% |
| 33 | THROW_INTERVAL_L1: 1.2 -> 1.25 | 3 | 7.1 level table pins time between throws: 1.2 / 0.8 / 0.45 s at L1 / L5 / L10, linear between |
| 34 | THROW_INTERVAL_L5: 0.8 -> 0.85 | 3 | 7.1 level table pins time between throws: 1.2 / 0.8 / 0.45 s at L1 / L5 / L10, linear between |
| 35 | THROW_INTERVAL_L10: 0.45 -> 0.5 | 3 | 7.1 level table pins time between throws: 1.2 / 0.8 / 0.45 s at L1 / L5 / L10, linear between |
| 36 | SPEED_MULT_L5: 1.25 -> 1.3 | 4 | 6.4 item pins flight times divide by the speed multiplier (L5 and L10) |
| 37 | SPEED_MULT_L10: 1.6 -> 1.5 | 4 | 6.4 item pins flight times divide by the speed multiplier (L5 and L10) |
| 38 | BOMB_SHARE_L1: 0.05 -> 0.06 | 2 | 7.1 level table pins bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30% |
| 39 | BOMB_SHARE_L5: 0.15 -> 0.2 | 2 | 7.1 level table pins bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30% |
| 40 | BOMB_SHARE_L10: 0.25 -> 0.3 | 2 | 7.1 level table pins bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30% |
| 41 | AIRBORNE_CAP_L1_3: 4 -> 3 | 2 | 7.1 level table pins airborne caps: 4 at L1-3, 6 at L4-7, 8 at L8-10 |
| 42 | AIRBORNE_CAP_L4_7: 6 -> 7 | 2 | 7.1 level table pins airborne caps: 4 at L1-3, 6 at L4-7, 8 at L8-10 |
| 43 | AIRBORNE_CAP_L8_10: 8 -> 9 | 2 | 7.1 level table pins airborne caps: 4 at L1-3, 6 at L4-7, 8 at L8-10 |
| 44 | GOLDEN_ROTI_MIN_DELAY: 20 -> 10 | 1 | config literal pins (docs/SPEC.md) scoring, lives and level numbers |
| 45 | WAVY_AMPLITUDE: 20 -> 25 | 2 | 6.4 item pins Teh Tarik wobble: 20 px amplitude, 1.5 cycles over the flight |
| 46 | WAVY_CYCLES: 1.5 -> 2 | 2 | 6.4 item pins Teh Tarik wobble: 20 px amplitude, 1.5 cycles over the flight |
| 47 | ITEM_POINTS.roti_canai: 10 -> 15 | 5 | 6.1 catching pins perfect catch is worth +10: roti canai 10 -> 20 points, plain stays 10, and a perfect event carries 10 |
| 48 | ITEM_POINTS.roti_telur: 20 -> 25 | 2 | 6.2 / 6.4 scoring pins roti_telur is worth 20 points (plain catch, no combo) |
| 49 | ITEM_POINTS.nasi_lemak: 30 -> 35 | 2 | 6.2 / 6.4 scoring pins nasi_lemak is worth 30 points (plain catch, no combo) |
| 50 | ITEM_POINTS.satay: 40 -> 45 | 4 | 6.2 / 6.4 scoring pins satay is worth 40 points (plain catch, no combo) |
| 51 | ITEM_POINTS.teh_tarik: 50 -> 55 | 2 | 6.2 / 6.4 scoring pins teh_tarik is worth 50 points (plain catch, no combo) |
| 52 | ITEM_POINTS.golden_roti: 100 -> 120 | 2 | 6.2 / 6.4 scoring pins golden_roti is worth 100 points (plain catch, no combo) |
| 53 | ITEM_FLIGHT_TIME.satay: 1.0 -> 1.1 | 3 | 6.4 item pins flight times at level 1 |
| 54 | ITEM_FLIGHT_TIME.nasi_lemak: 2.3 -> 2.4 | 4 | 6.4 item pins flight times at level 1 |
| 55 | ITEM_WEIGHTS_L1.roti_canai: 45 -> 40 | 2 | 7.2 item weight pins weights at L1, L5, L10 (bomb row equals the bomb share 5 / 15 / 25) |
| 56 | ITEM_WEIGHTS_L5.satay: 12 -> 13 | 1 | 7.2 item weight pins weights at L1, L5, L10 (bomb row equals the bomb share 5 / 15 / 25) |
| 57 | ITEM_WEIGHTS_L10.teh_tarik: 10 -> 11 | 1 | 7.2 item weight pins weights at L1, L5, L10 (bomb row equals the bomb share 5 / 15 / 25) |
| 58 | sim: combo multiplier uses previous streak tier | 3 | 6.2 / 6.4 scoring pins perfect bonus is added before the multiplier: (food + 10) x combo |
| 59 | sim: perfect bonus not multiplied | 1 | 6.2 / 6.4 scoring pins perfect bonus is added before the multiplier: (food + 10) x combo |
| 60 | sim: bomb hit no longer resets combo | 1 | 6.2 / 6.4 scoring pins a bomb hit resets the streak to 0 |
| 61 | sim: drop no longer resets combo | 1 | 6.2 / 6.4 scoring pins a drop resets the streak to 0 |
| 62 | sim: extra life at max lives (<= MAX_LIVES) | 2 | 6.3 lives and bomb pins at 5 lives the 7,500 milestone gives +250 points instead of a life |
| 63 | sim: marah meter full at >= 2 instead of 3 | 1 | 6.3 lives and bomb pins Boss Marah meter: 3 drops cost one life; 2 drops cost none |
| 64 | sim: catch needs vy >= 0 | 1 | 6.1 catching pins only a falling item is caught (vy > 0) |
| 65 | sim: perfect zone uses full tray | 11 | 6.1 catching pins perfect zone is the centre 10 px: perfect at 4.9 px, plain catch at 5.1 px |
| 66 | sim: blast radius check < 0 off (always hit within touch half-width) | 2 | 6.3 lives and bomb pins floor blast radius is 26 px: hit at 25 and 25.9 px, safe at 26.1 and 27 px (both sides) |
| 67 | sim: reach run speed 220 -> 200 | 1 | 7.3 / 7.4 fairness pins reach formula: 220 px/s x (flight - 0.25 s) + 100 px dive reach |
| 68 | sim: reach wind-up 0.25 -> 0.3 | 1 | 7.3 / 7.4 fairness pins reach formula: 220 px/s x (flight - 0.25 s) + 100 px dive reach |
| 69 | sim: reach dive reach 100 -> 90 | 1 | 7.3 / 7.4 fairness pins reach formula: 220 px/s x (flight - 0.25 s) + 100 px dive reach |
| 70 | sim: tray top offset 24 -> 25 | 2 | 6.1 catching pins vertical tolerance is 4 px around the tray top (280): caught at +-3.9, missed at +-4.1 |
| 71 | sim: dive cooldown starts at dive end (not start) | 1 | 5.1 movement pins dive cooldown is 1.0 s from dive start: refused at 0.95 s, accepted at 1.05 s |
| 72 | sim: level interpolation midpoint wrong (L5 uses 4 steps -> 5) | 8 | 6.4 item pins flight times divide by the speed multiplier (L5 and L10) |
| 73 | sim: airborne cap L4-7 boundary 7 -> 8 | 1 | 7.1 level table pins airborne caps: 4 at L1-3, 6 at L4-7, 8 at L8-10 |
| 74 | sim: double throws start at L5 not L4 | 1 | 7.1 level table pins double throws: 0% to L3, 15% at L4, 20% at L5, 35% at L10 |
| 75 | sim: feints start at L7 not L6 | 1 | 7.1 level table pins feints: 0% to L5, 10% at L6, 15% at L10 |
| 76 | sim: post-L10 bomb share +2% per period | 1 | 7.1 level table pins bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30% |
| 77 | sim: post-L10 cap 30% -> 35% | 1 | 7.1 level table pins bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30% |
| 78 | sim: flight time not divided by speed multiplier | 2 | 6.4 item pins flight times divide by the speed multiplier (L5 and L10) |
| 79 | sim: throw interval after throw ignores level | 1 | 7.1 level table pins director wires the table into play: after a throw the timer is 1.2 / 0.8 / 0.45 s at L1 / L5 / L10 |
| 80 | TRAY_Y_OFFSET: 24 -> 26 | 1 | config literal pins (docs/SPEC.md) movement, tray and combat numbers |

## Notes for the lead (no value or rule was changed)

- Jump apex: SPEC 5.1 says 44 px. The sim measures 42.6 px at 120 Hz (semi-implicit Euler undershoots the analytic apex by about 1.4 px). Airtime measures 63 frames (0.525 s), matching "about 0.52 s". The pin accepts 42 to 44.5 px. If an exact 44 px is wanted, that is a product decision.
- Time between throws: the SPEC table says 1.2 s at L1. The sim sets `throwTimer = 1.2` after a throw executes, and the 0.25 s wind-up runs after that timer, so consecutive throws are about 1.45 s apart at L1 (0.7 s at L10). The pin asserts the timer value (1.2 / 0.8 / 0.45), which is the current behaviour. Whether SPEC means timer or throw-to-throw is for the lead to decide.
- Level 2 starts on frame 3601, not 3600, because 3600 additions of 1/120 give 29.99999... s. The pin allows a 20-frame window.
- Duplicated numbers outside the config: `trayY()` in `src/sim/hero.ts` hardcodes 24 (the config `TRAY_Y_OFFSET` is not read by it), and `reachableDistance()` in `src/sim/items.ts` hardcodes 220, 0.25 and 100. Both are pinned by behaviour here and by mutations 67-70 and 80.
- Not covered: strict versus non-strict comparison at the exact boundary value (for example `<= 15` versus `< 15` at exactly 15.0 px). The pins test 0.1 px either side of each boundary.

## Follow-up 2026-11-29: jump numbers and wind-up offset (branch task/sim-readings)
The lead ruled on the first two notes above. Jump: `HERO_GRAVITY` 1368, `HERO_JUMP_VY0` -352.7 (measured apex 44.0 px, 62 frames = 0.517 s). Throw interval: release-to-release, the wind-up runs inside it (`restBeforeWindup = max(0, interval - 0.25)`). The pins now assert both. Mutation run on the touched lines only (full suite, one run per row, file restored after each):
| # | Mutation | Tests failed | First failing test |
|---|---|---|---|
| 1 | HERO_GRAVITY: 1368 -> 1400 | 1 | 5.1 movement pins jump apex is 44 px (within 0.5 px) and airtime 0.52 s (within 0.02 s) |
| 2 | HERO_GRAVITY: 1368 -> 1302.4 (old value) | 1 | same jump pin |
| 3 | HERO_JUMP_VY0: -352.7 -> -345 | 1 | same jump pin |
| 4 | HERO_JUMP_VY0: -352.7 -> -360 | 1 | same jump pin |
| 5 | wind-up offset removed (`throwInterval(level)` only) | 2 | 7.1 level table pins director wires the table into play: release-to-release interval is 1.2 / 0.8 / 0.45 s |
| 6 | wind-up offset 0.25 -> 0.2 | 2 | same release-to-release pin |
| 7 | wind-up offset 0.25 -> 0.3 | 2 | same release-to-release pin |
| 8 | first wind-up step not counted (`windupTimer -= dt` removed from the start step) | 5 | Determinism 3-minute seeded input log (the pin also fails) |
8 of 8 killed. Double throws share one release, feints use the same rest timer, so spacing is the same for both. The 200-seed fairness and determinism tests passed unchanged.