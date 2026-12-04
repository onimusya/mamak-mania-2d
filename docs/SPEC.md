# Mamak Mania: Project Specification

Status: approved requirements (user approval 2026-11-29). Version 1.0.
Owner: lead agent. Changes to rules or scope need the user's approval and a note in the change log at the bottom.

All gameplay numbers in this document are **starting values**. They live in one tunable config file (`src/config/gameplay.ts`) and may be tuned in task 22 (difficulty tuning) without a spec change, as long as the phase acceptance criteria still hold.

---

## 1. Product

| | |
|---|---|
| Name | **Mamak Mania** |
| Genre | Casual arcade catch-and-survive, single player |
| Setting | A Malaysian mamak restaurant at night (mode 1) and a pasar malam night market (mode 2) |
| Look | Cute, colourful Stardew Valley-style pixel art with a distinct Malaysian identity |
| Platforms | Desktop and phone web browsers. Landscape 16:9 (wider on phones). Portrait phones get a "rotate" prompt |
| Session | First run for a new player about 1-2 minutes; a good player 4-6 minutes |
| Business | Free. No accounts, no ads, no analytics, no personal data. Scores and settings stay in the browser |

### 1.1 Pillars
1. **Readable chaos.** The screen gets busy, but every object's type and path is readable at a glance.
2. **Funny physicality.** You run, jump and dive with a body, not a cursor. Misses and hits are slapstick, not punishment screens.
3. **Malaysian through and through.** Food, places, words, sounds and small details come from real mamak and pasar malam culture, treated with affection.
4. **One more run.** Short runs, instant retry, visible progress (best score, unlock).

### 1.2 Reference games (analysis in DESIGN.md section 2)
- Stardew Valley: art and UI quality bar.
- Kaboom! (Activision, 1981): erratic thrower, escalating waves.
- Game & Watch Chef (Nintendo, 1981): comic miss animation, misses forgiven at score milestones.
- WarioWare, Fruit Ninja: escalating speed, big feedback, bonus items.

---

## 2. Scope summary

In scope (by phase, see section 17):
- Mamak mode with the full rule set, all screens, keyboard and touch controls, local high scores (phase 1).
- Feel and feedback, Angry Mamak Chef boss event, supporting cast (Abang Teh, Oyen the cat, customers), puddles, knock-over stools, surprise bombs, all audio, tutorial, accessibility settings, bot-verified difficulty (phase 2).
- Pasar Malam mode with its unlock, items, hazards, boss event and music (phase 3).

Out of scope unless the user asks: online leaderboard, Bahasa Malaysia language toggle, gamepad support, installable/offline app (PWA), extra playable characters, monetisation, analytics.

---

## 3. Arena and camera

- Side view, single fixed screen, no scrolling.
- **Logical resolution:** height fixed at **360** logical px. Width is **640** at 16:9 and extends up to **864** on wider screens (phones up to 2.4:1). Narrower screens (for example 4:3 tablets) keep 640x360 and letterbox top and bottom; screens wider than 2.4:1 pillarbox. 1 art pixel = 1 logical pixel.
- **Arena:** the central 640 px. Food, bombs and the hero never leave it. Extra width on wide screens shows more of the scene and holds the phone touch controls.
- **Scaling:** integer scale wherever the screen allows (1280x720 = x2, 1920x1080 = x3, 2560x1440 = x4, 3840x2160 = x6). Other sizes scale to fit with nearest-neighbour sampling (no blur). On high-DPI phones the leftover unevenness is below one CSS pixel.
- **Layout (logical px, arena coordinates, origin top-left):**
  - Ceiling band y 0-40: fans, string lights.
  - Back wall y 40-150: menu board, TV, clock, bunting.
  - **Kitchen counter platform** y 150-200, spanning x 48-592. Anneh Rajan walks along it and throws from where he stands (Kaboom-style).
  - Dining floor y 200-304: tables and stools as backdrop; the hero runs on the **floor line at y = 304**.
  - Foreground band y 304-360: floor front edge. On 16:9 touch devices the touch controls sit here.

---

## 4. Characters

Names are placeholders the user may rename.

| Character | Role | Phase |
|---|---|---|
| **Ali** | Player. Young trainee waiter, steel tray held up on one hand, towel over the shoulder, slightly too-big apron. Clumsy but quick | 1 |
| **Anneh Rajan** | Thrower. Roti master and owner of *Restoran Mamak Mania 24 Jam*. Proud showman who gets overwhelmed. Never an ethnic caricature | 1 |
| **Abang Teh** | Second thrower at the drinks counter on the right, throws Teh Tarik | 2 |
| **Oyen** | The shop's orange cat. Dashes in and steals dropped food | 2 |
| Customers (4 variants) | Seated at the back tables: watch football, cheer, duck, groan | 2 |
| **Abang Burger** | Pasar Malam thrower, burger stall vendor | 3 |
| Pasar Malam crowd | Background crowd, simple animation | 3 |

---

## 5. Controls

| Action | Desktop | Phone (landscape) |
|---|---|---|
| Run | Left/Right arrows or A/D | On-screen left/right buttons, left thumb |
| Jump | Up arrow, W or Space | On-screen Jump button, right thumb |
| Dive-catch | Down arrow, S or Shift | On-screen Dive button, right thumb |
| Pause | Esc or P | Pause button (top right) |
| Menus | Arrows/Tab + Enter/Space, or mouse | Tap |

- Touch hit areas are at least **48 CSS px** with at least 8 CSS px between them. Multi-touch: run and jump at the same time must work.
- Keyboard menus show a visible focus state.
- The game pauses automatically when the tab or app loses focus and when a phone rotates to portrait.
- Resume shows a short 3-2-1 countdown (0.5 s per step).

### 5.1 Movement (starting values)

| Parameter | Value |
|---|---|
| Max run speed | 220 px/s |
| Acceleration / deceleration on the ground | 1600 / 2200 px/s^2 |
| Air control | 80% of ground acceleration |
| Jump apex | 44 px above standing height, about 0.52 s airtime |
| Dive | ground only; 0.25 s lunge at 400 px/s in the facing direction, then 0.35 s belly slide decelerating to 0, then 0.15 s get-up. No other actions during the 0.75 s |
| Dive cooldown | 1.0 s from dive start |

The tray keeps catching during jump, dive and slide.

---

## 6. Rules (Mamak mode)

### 6.1 Catching
- Only the tray catches. The tray is 30 px wide, held above Ali's head.
- An item is **caught** when its centre crosses the tray's top surface while falling (vertical velocity > 0) and is within the tray's span (4 px vertical tolerance).
- **Perfect catch:** the item's centre is within the centre third (10 px) of the tray. Bonus **+10** and a "MANTAP!" callout.
- Food that touches Ali anywhere other than the tray passes behind him and keeps falling.

### 6.2 Scoring and combo
- `points = (food points + perfect bonus) x combo multiplier`
- The combo streak counts consecutive catches. Catches 1-4: x1. Catches 5-9: **x2**. Catch 10 onward: **x3** (the catch that reaches a threshold already gets the new multiplier).
- A drop or a bomb hit resets the streak to 0.

### 6.3 Lives and the Boss Marah meter
- Start with **3 lives**, maximum **5**.
- **+1 life at every 2,500 points** (2,500, 5,000, 7,500, ...). At maximum lives the milestone gives +250 points instead.
- **Drop:** food that reaches the floor splats, resets the combo and fills one segment of the **Boss Marah meter** (3 segments). When the meter is full, Ali loses 1 life and the meter empties.
- **Bomb** (drawn as a *mercun bola* ball firecracker):
  - Touching it (body or tray) costs 1 life and resets the combo.
  - A bomb that reaches the floor explodes; Ali loses 1 life if his hurtbox is within **26 px** of the blast centre.
  - Bombs never fill the Boss Marah meter.
- After losing a life Ali blinks and cannot lose another life for **1.5 s**. Drops still fill the meter during that time.
- **Game over** at 0 lives: 1.2 s slow-motion faint, then the results screen. One tap or keypress starts a new run.

### 6.4 Items (Mamak)

| Item | Points | Path | Notes |
|---|---|---|---|
| Roti Canai | +10 | Standard arc, 1.7 s flight at level 1 | Spins flat like a frisbee |
| Roti Telur | +20 | Standard arc, 1.5 s | Slightly faster |
| Nasi Lemak | +30 | High lob, 2.3 s, apex near the top of the screen | Banana-leaf bungkus, tumbles |
| Satay | +40 | Fast flat line drive, 1.0 s | Often easiest to intercept with a jump |
| Teh Tarik | +50 | Standard arc, 1.9 s, plus sideways wobble (20 px amplitude, 1.5 cycles) | Phase 2: thrown by Abang Teh; a dropped glass leaves a slippery puddle for 5 s |
| Golden Roti | +100 | Standard arc at 1.3x speed | One every 50-70 s, never before 20 s. Sparkle trail |
| Bomb | -1 life | Standard arc | Fuse sparks. Phase 2: from level 3, 30% fall from the ceiling with only a 0.4 s spark warning |

Every falling object casts a floor shadow at its current x position that grows and darkens as it descends.

---

## 7. Difficulty and director

### 7.1 Levels
The level rises every **30 s** from 1 to 10 (level 10 at 4:30). A "LEVEL UP!" banner shows each time. Values between the listed levels are interpolated.

| | L1 | L5 | L10 |
|---|---|---|---|
| Time between throws | 1.2 s | 0.8 s | 0.45 s |
| Flight speed multiplier (flight times divide by it) | 1.0 | 1.25 | 1.6 |
| Bomb share of throws | 5% | 15% | 25% |
| Double-throw chance | 0% | 20% | 35% |
| Chef walk speed | 90 px/s | 150 px/s | 220 px/s |
| Chef sudden reversal chance | 20% | 30% | 45% |
| Chef feint (wind-up without throw) | 0% | 0% | 15% |

Step changes that are not interpolated:
- Double throws start at L4 with 15% (0% at L1-L3).
- Feints start at L6 with 10% (0% at L1-L5).
- Max airborne objects: 4 at L1-L3, 6 at L4-L7, 8 at L8-L10.

After level 10 the bomb share grows by 1% every 30 s up to 30%, so every run ends.

### 7.2 Item weights (relative, golden roti excluded)

| Item | L1 | L5 | L10 |
|---|---|---|---|
| Roti Canai | 45 | 25 | 15 |
| Roti Telur | 25 | 22 | 18 |
| Nasi Lemak | 15 | 18 | 18 |
| Satay | 5 | 12 | 14 |
| Teh Tarik | 5 | 8 | 10 |
| Bomb | 5 | 15 | 25 |

### 7.3 Chef movement and targets
- Anneh Rajan walks along the counter (x 64-576), picks a new destination every 0.4-1.2 s, with sudden reversals and speed bursts per the level table. Each throw has a 0.25 s wind-up tell.
- Landing targets: 60% within 120 px of Ali's current position, 40% anywhere in the arena.

### 7.4 Fairness constraints (enforced by the director, verified by tests)
1. Every food item is reachable: `|target - heroX| <= runSpeed x (flightTime - 0.25 s) + diveReach`. Exception: up to 10% "stretch" throws from level 5 that need a dive.
2. No bomb lands within 32 px of a food item's landing point within +/-0.35 s of it.
3. The airborne-object cap in 7.1 is never exceeded (boss bursts excepted).
4. The random source is seeded. Same seed + same input log = identical event log.

---

## 8. Events and supporting cast (phase 2)

- **Angry Mamak Chef ("CHEF AMUK!")**
  - First eligible at 60 s; each next one is scheduled at a random 45-75 s after the previous.
  - 1.0 s warning: Anneh Rajan turns red, steam from his ears, siren and wok clang, "CHEF AMUK!" banner. Normal throws pause.
  - Then **5 objects 0.35 s apart**, each landing target reachable in sequence. Bombs among them: none up to L3, up to 1 at L4-7, up to 2 at L8+.
  - All food in the burst caught: **"PUAS HATI!" +200** (flat, no multiplier). Then he pants for 2 s (no throws) and normal play resumes.
- **Abang Teh** joins at 30 s at the drinks counter on the right end of the platform. From then on only he throws Teh Tarik, with a 0.6 s pouring tell.
- **Teh Tarik puddle:** a dropped glass leaves a 40 px puddle for 5 s. Ali on a puddle has 25% friction and plays a slip animation on sharp direction changes.
- **Oyen the cat:** when food drops, a 50% chance Oyen dashes in from the nearer side, grabs it and runs off. Visual only, never blocks Ali.
- **Customers:** 4 seated customers cheer on perfects and combo tiers, duck on explosions, groan on drops. Visual only.
- **Knock-over stools:** 3 stools on the floor at random positions per run. Running into a standing stool knocks it over with a clatter and slows Ali to 40% speed for 0.25 s; jumping clears it. Knocked stools lie flat (no collision) and stand back up after 8 s. Config flag to disable it if testing shows it is unfair.
- **Surprise bombs:** see 6.4.

---

## 9. Modes and progression

- **Mamak** (Restoran Mamak Mania): available from the start.
- **Pasar Malam** (phase 3): unlocks the first time a single Mamak run reaches **2,000 points**. An in-game toast shows at that moment and an unlock popup on the results screen. Mode select shows the lock condition until then.

### 9.1 Pasar Malam (phase 3)
- Night-market street. Stall counters form the raised back platform; **Abang Burger** walks and throws with the same director rules.
- Items:

| Item | Points | Path |
|---|---|---|
| Apam Balik | +10 | Standard arc |
| Keropok Lekor | +20 | Standard arc, slightly faster, spins |
| Roti John | +30 | High lob, tumbles end over end |
| Burger Special | +40 | Fast flat line drive |
| Cendol | +50 | Wavy path; a dropped cup leaves a slippery puddle for 5 s |
| Golden Apam Balik | +100 | Rare fast arc, sparkle trail |

- Hazards:

| Hazard | Effect |
|---|---|
| Bomb | As in Mamak mode |
| Durian | Touching it stuns Ali for 1.0 s and resets the combo. No life loss. Rolls 20 px on landing and disappears |
| Cili padi | Touching it reverses left/right for 3 s ("PEDAS!"). No life loss, combo unaffected |
| Sudden rain | Event every 60-90 s lasting 8 s: whole floor at 30% friction, rain and tarp drips |

- Boss event: **"Burger Rush"**, same structure as CHEF AMUK with 5 burgers and up to 2 bombs or durians.
- Weights at L1 / L10: Apam Balik 40/14, Keropok Lekor 25/16, Roti John 15/16, Burger Special 8/14, Cendol 5/10, Bomb 4/18, Durian 2/7, Cili padi 1/5.
- Separate high-score table.

---

## 10. Screens and flow

```
Preloader (progress, "Tap to start" = audio unlock)
  -> Title -> Mode select -> [Mamak | Pasar Malam (locked until 2,000)]
                                 -> (first run only) Tutorial -> Gameplay
  Gameplay <-> Pause (Resume / Restart / Settings / Quit)
  Gameplay -> Game over -> Results (receipt) -> [Retry | Menu | Initials entry if top 10]
  Title -> How to play | High scores | Settings
  Any screen on a portrait phone -> Rotate prompt (game paused)
```

| ID | Screen | Phase |
|---|---|---|
| R01 | Preloader with real progress and "Tap to start" | 1 |
| R02 | Title | 1 |
| R03 | Mode select (Pasar Malam locked state) | 1 (unlocked state in 3) |
| R04 | How to play | 1 |
| R05 | Gameplay, Mamak, early level | 1 |
| R06 | Gameplay, Mamak, high level chaos with combo x3 and a callout | 1 (juice in 2) |
| R07 | CHEF AMUK! boss event | 2 |
| R08 | Bomb hit, "ALAMAK!" | 1 (juice in 2) |
| R09 | Pause | 1 |
| R10 | Results as a mamak receipt, NEW BEST | 1 |
| R11 | High scores with 3-letter initials entry | 1 |
| R12 | Settings | 1 (audio and accessibility options wired in 2) |
| R13 | Rotate prompt (phone portrait) | 1 |
| R14 | Pasar Malam unlock popup | 3 |
| R15 | Gameplay, Pasar Malam (rain, durian, cendol) | 3 |
| R16 | Burger Rush boss event | 3 |

Layouts and visual specs: DESIGN.md section 11.

---

## 11. Audio (phase 2, Pasar Malam audio in phase 3)

- Music loops: Title, Mamak gameplay, boss layer/sting, Pasar Malam gameplay. Short jingles: game over, new best, unlock.
- Full SFX set (DESIGN.md section 13).
- Short voice callouts in Malay/Manglish (ElevenLabs): Mantap!, Shiok!, Terbaik!, Fuyoh!, Alamak!, Aiyo!, Cepat sikit!, Chef amuk!, Puas hati!, Rekod baru!, Game over lah!
- Audio starts only after the "Tap to start" gesture. Separate music, SFX and voice volumes, saved.
- Loudness targets: music about -18 LUFS integrated, voices about -16 LUFS, no SFX peak above -1 dBTP.

---

## 12. Text and language

- English UI. Food names in Malay. Callouts in Malay/Manglish.
- All player-facing text lives in `src/i18n/en.ts` so a Bahasa Malaysia file can be added later without code changes.

---

## 13. Saves

- `localStorage` key `mamak-mania:v1`:

```ts
{
  version: 1,
  highScores: { mamak: Entry[], pasarMalam: Entry[] },   // top 10 each
  unlocks: { pasarMalam: boolean },
  settings: { music: number, sfx: number, voice: number,  // 0..1
              screenShake: boolean, reduceMotion: 'system' | 'on' | 'off',
              haptics: boolean, buttonSize: 'normal' | 'large' },
  flags: { tutorialDone: boolean, unlockSeen: boolean }
}
// Entry = { initials: string (3 chars A-Z0-9), score: number, maxCombo: number, date: ISO string }
```

- Unknown version or corrupt data: keep the raw string under `mamak-mania:corrupt-<timestamp>`, then reset to defaults. Storage failures (private mode, quota) fall back to in-memory state without errors.
- Initials are the only player-entered data. Validate to `[A-Z0-9]{3}` at input.

---

## 14. Accessibility

- Reduced-motion setting, defaulting to the OS `prefers-reduced-motion`. When on: no screen shake, no hit-stop zoom, fewer particles, no full-screen flashes.
- Nothing flashes more than 3 times per second.
- Bombs and hazards are recognisable by shape, animation and sound, not colour alone.
- Minimum text height 8 logical px (at least 12 CSS px on phones).
- Pause on focus loss. Optional Android vibration (haptics setting, off when unsupported).
- Large touch-button option.

---

## 15. Technical architecture

### 15.1 Stack (versions checked 2026-11-29)

| Package | Version | Why |
|---|---|---|
| phaser | 4.2.1 ("Giedi", 9 July 2026, MIT) | Mature 2D engine: sprite-sheet animation, arcade physics, pixel-art mode, scale manager, input, audio |
| vite | 8.4.x | Dev server and build |
| typescript | **6.0.3** (not 7.x) | typescript-eslint 8.74 supports TypeScript < 6.1 only |
| typescript-eslint + eslint | 8.74.x + 10.x | Linting |
| vitest | 5.1.x | Unit tests for the headless rules |
| @playwright/test | 1.65.x | End-to-end tests, screenshots, performance and load measurement |

Considered and rejected: PixiJS 8 (renderer only, more plumbing), KAPLAY (less mature), Excalibur 1.0 (smaller ecosystem), Phaser AE (Phaser's early-access engine for AI agents, tied to the phaser.io platform and absent from model training data, so harder to verify).

Phaser 4 changed APIs from v3. The npm package ships official agent docs in `node_modules/phaser/skills/*/SKILL.md` (including `v3-to-v4-migration`). Builders read the relevant ones before writing Phaser code.

### 15.2 Structure
```
src/
  main.ts            boot
  config/            gameplay.ts (all tunables), display.ts
  sim/               PURE TypeScript rules, no Phaser imports: rng, world, hero, items,
                     director, scoring, events. Fixed timestep 1/120 s. step(input) -> events
  scenes/            Boot, Preload, Title, ModeSelect, HowTo, Game, Pause, Results,
                     HighScores, Settings, Rotate
  render/            views that read sim state and play animations (never change rules)
  ui/                Panel (9-slice), Button, Toggle, Slider, InitialsEntry, Callout
  input/             keyboard + touch -> one InputState
  audio/             AudioManager (phase 2)
  save/              storage with schema validation
  i18n/en.ts         all player-facing text
  debug/             window.__MAMAK__ test hook
tests/unit/          Vitest
tests/e2e/           Playwright
scripts/             asset pipeline, critic A/B tools, perf/load measurement
assets/              references, sprites, backgrounds, UI, fonts, audio, prompts, ledger
progress/            live progress page (deployed at /progress/)
```

### 15.3 Rules that matter
- **Simulation and rendering are separate.** `src/sim` decides everything; renderers read state and events. Animations are driven by sim state (velocity, phase, timers), not by time alone.
- **Determinism.** Seeded RNG (`?seed=` URL parameter in debug builds), fixed timestep, input log replay. Unit tests assert identical event logs for identical seed and inputs.
- **Debug hook.** `window.__MAMAK__` exposes state snapshot, event log, frame stats, seed, and test commands (set level, spawn item, give score). Enabled only with `?debug=1` or in E2E builds.
- **Progressive loading.** Title-screen assets load first; gameplay and later-mode assets load in the background or on demand.
- **No secrets in the client.** The game has no server and needs no keys.

### 15.4 Build and deploy
- GitHub repo `onimusya/mamak-mania-2d` (public, approved by the user). Default branch `master`.
- GitHub Actions on every push to `master`: `npm ci`, lint, typecheck, unit tests, build, Playwright smoke test, deploy to GitHub Pages. Least-privilege permissions (`contents: read`, `pages: write`, `id-token: write`), a concurrency group for deploys.
- Vite `base` is `/mamak-mania-2d/`. The progress page is published at `/mamak-mania-2d/progress/`.

---

## 16. Quality targets and verification

### 16.1 Targets (approved)
| Target | Value | How it is measured |
|---|---|---|
| Browsers | Latest Chrome, Edge, Firefox, Safari (desktop); Chrome Android; Safari iOS | Playwright projects: Chromium, Firefox, WebKit + device emulation |
| Frame rate | Steady 60 fps | Production build, Chromium 1920x1080, 60 s scripted run at level 8+: average >= 58 fps, 1% low >= 50 fps. With 4x CPU throttle: average >= 55 fps. Report avg, 1% low, p95, p99 frame times |
| First download | < 5 MB transferred | Bytes transferred until the first Mamak run starts (Playwright network log) |
| Time to title | <= 3 s | Title scene ready event, under a 4G profile (9 Mbps down, 9 Mbps up, 170 ms RTT) |
| Console | No errors or warnings from our code | Playwright console capture on every E2E run |

Numbers are only ever reported from real measurements. Never estimate or round up a result into a pass.

### 16.2 Test viewports
| Name | Viewport | Device scale | Engine |
|---|---|---|---|
| desktop-1080 | 1920x1080 | 1 | Chromium |
| desktop-720 | 1280x720 | 1 | Chromium, Firefox, WebKit |
| iphone-14-landscape | 750x340 | 3 | WebKit, touch |
| pixel-7-landscape | 863x360 | 2.625 | Chromium, touch |
| iphone-14-portrait | 390x664 | 3 | WebKit, touch (rotate prompt only) |

### 16.3 Verification layers
1. **Unit tests** (Vitest) for every rule in sections 6-9, the director's fairness constraints and saves.
2. **Bot players** (phase 2) driving the headless sim over many seeds to check the difficulty curve.
3. **End-to-end** (Playwright) flows with real keyboard and touch input at the test viewports.
4. **Visual critics** comparing real screenshots against reference screens in blind A/B (AGENTS.md section 5).
5. **Performance and load** measurement scripts on the production build.

---

## 17. Phases and acceptance criteria

A phase is done only when every criterion has evidence (test output, screenshots, measurements, critic verdicts) recorded in the gate task and on the progress page. Blocked or untested items count as not done.

### Phase 1: Foundation
Goal: a deployed, playable Mamak core loop in its final art style, with every phase 1 screen.

Scope: tasks 02-15. Project setup, CI and Pages deploy, progress page, reference screens for all 16 screens, the complete art set for both modes (characters, items, hazards, VFX, environments, UI kit), the headless rules, the gameplay scene, all phase 1 screens, keyboard and touch controls, local saves.

Acceptance criteria:
- **F1 Deploy.** Public repo exists; CI (lint, typecheck, unit, build, smoke) is green on the latest commit; GitHub Pages serves that commit; the progress page shows it.
- **F2 References.** R01-R16 exist at desktop and phone sizes (R13 phone portrait only) as honest pixel art at the logical resolution, and the user approved the style at the checkpoint.
- **F3 Art set.** Every sprite sheet, background and UI asset for both modes is in `assets/`, passes the automated pipeline checks (DESIGN.md section 15) and has a passing critic verdict, or was redrawn in code after a failed verdict. The cost ledger total is at most $100 (all generation, audio included).
- **F4 Rules.** Unit tests cover every rule in sections 6 and 7 including fairness constraints; a determinism test replays a seeded input log to an identical event log.
- **F5 Flow.** A scripted Playwright run goes Preloader -> Title -> Mode select -> Mamak -> catches, a perfect, a drop, a bomb hit, a meter-full life loss -> game over -> results -> initials -> retry, on every test viewport, with zero console errors. High score and settings survive a reload.
- **F6 Controls.** Keyboard and touch each complete a full run; touch hit areas measure at least 48 CSS px; simultaneous run + jump touch works; pause on blur and on portrait rotation works.
- **F7 Performance and load.** Section 16.1 targets met, with the measured numbers recorded.
- **F8 Visual bar.** For every phase 1 screen (R01-R06, R08-R13) at desktop and phone sizes, at least 2 of 3 independent blind judges prefer our real screenshot over the reference.

### Phase 2: Experience
Goal: the game feels great and sounds Malaysian.

Scope: tasks 16-23. Juice, CHEF AMUK!, Abang Teh and puddles, Oyen, customers, knock-over stools, surprise bombs, all Mamak audio, tutorial, accessibility settings, difficulty tuning.

Acceptance criteria:
- **E1 Events.** CHEF AMUK!, Abang Teh, puddles, Oyen, customers, stools and surprise bombs behave as in section 8, each with unit tests for its rules and a captured frame sequence as evidence.
- **E2 Feedback.** Every event in DESIGN.md section 12 (feedback table) has its visual and audio response; reduced motion removes shake, flashes and hit-stop zoom (verified by screenshots and the debug event log).
- **E3 Audio.** Music, SFX and voice callouts play after the tap gate, volumes persist, loudness targets in section 11 are met (measured), and there are no audio errors in any browser project.
- **E4 Difficulty.** Over 50 seeds each, in the headless sim: a novice bot (300 ms reaction, +/-12 px aim error, no dive) has a median run of 60-120 s; an expert bot (100 ms reaction, +/-3 px, uses jump and dive) has a median run above 300 s; no seed contains an unfair pattern under section 7.4.
- **E5 Tutorial.** Shows once on the first run, can be skipped, teaches move, catch, jump/dive and bomb avoidance in at most 30 s.
- **E6 Feel bar.** For R05, R06, R07 and R08 captured as short frame sequences at desktop and phone sizes, at least 2 of 3 blind judges prefer ours over the reference.
- **E7 No regression.** All phase 1 criteria still pass (first download still under 5 MB; music may stream after the first run starts).

### Phase 3: Enhancement
Goal: a second mode worth unlocking, and a fully verified game.

Scope: tasks 24-27. Pasar Malam scene, thrower, items, hazards, Burger Rush, unlock flow, audio, final full-game pass.

Acceptance criteria:
- **X1 Unlock.** Pasar Malam unlocks exactly when a single Mamak run first reaches 2,000 (unit test + E2E via the debug hook); toast and popup show once; the unlock persists.
- **X2 Rules.** Items, hazards, rain and Burger Rush behave as in section 9.1, with unit tests; the bot difficulty criteria of E4 also hold for Pasar Malam.
- **X3 Visual and feel bar.** For R03 (unlocked), R14, R15 and R16, at least 2 of 3 blind judges prefer ours over the reference at desktop and phone sizes.
- **X4 Final pass.** Every screen at every test viewport re-judged with the same bar; every E2E flow for both modes passes; section 16.1 targets met with both modes; Pages is current; the progress page shows the final evidence.

---

## 18. Risks and mitigations

| Risk | Mitigation |
|---|---|
| AI sprite sheets drift between frames | Grid snap, palette lock, frame alignment and automated checks; critic gate; redraw in code after a failed verdict |
| Image budget runs out | Cost ledger, per-task budget caps (DESIGN.md section 16), cheap models for exploration, premium only for finals |
| AI mockups are prettier than what a 640x360 game can show | References are generated and snapped at the real logical resolution, so the blind comparison is fair |
| Phaser 4 APIs differ from what models learned on v3 | Builders read `node_modules/phaser/skills/` first; critics flag v3-only APIs |
| iOS Safari limits (audio unlock, no orientation lock, browser bars) | Tap-to-start gate, rotate prompt, layout tested at the real iPhone landscape viewport (750x340) |
| Cultural missteps | Cultural guidelines in DESIGN.md section 5; critics check them on every character and text task |
| Unfair difficulty spikes | Director fairness constraints with tests; bot tuning in phase 2 |

---

## 19. Sources

- Phaser 4.2.1 release and download: https://phaser.io/download/stable
- Phaser 4 launch and v3-to-v4 changes: https://phaser.io/news/2026/05/phaser-3-vs-phaser-4
- Phaser AE positioning: https://phaser.io/news/2026/07/no-you-didn-t-miss-a-3d-update
- typescript-eslint supported TypeScript range: https://www.npmjs.com/package/typescript-eslint (peer dependency `typescript >=4.8.4 <6.1.0` in 8.74.0)
- Game & Watch Chef rules (mouse steals dropped food, three misses, misses cleared at 200 and 500): https://www.arcade-history.com/game/100946/chef-model-fp-24 and https://game-watch-appreciation.fandom.com/wiki/Chef
- Pixel-art cleanup tools to compare in task 05: https://github.com/m4bwav/pixelwright, https://github.com/KennethJAllen/proper-pixel-art, https://github.com/ventz/pixel-perfect, https://github.com/theamusing/perfectPixel, https://github.com/WildCake/pixel-art-lab

Content from these sources was summarised and rephrased for compliance with licensing restrictions.

---

## Change log
- 2026-11-29: v1.0 written from the approved requirements summary.
- 2026-11-29: plan approved by the user; generation budget raised from $50 to $100 (all generation, audio included).
- 2026-11-29: jump apex tuned to 44 px; throw interval defined release-to-release.
