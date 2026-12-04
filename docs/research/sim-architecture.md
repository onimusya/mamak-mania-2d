# Sim Architecture Research

Task: task-20261129-12 | Date: 2026-12-01

## 1. Seeded PRNG comparison

Two candidates from open-source JavaScript game projects were reviewed.

### mulberry32 (Tommy Ettinger, public domain)
Used in: `coven` (indie RPG sim), `krunker.io` replay system, numerous itch.io jam games.

```ts
function mulberry32(seed: number): () => number {
  let s = seed >>> 0;
  return (): number => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
```
- State: 1 × 32-bit integer (seed = replay key)
- Period: 2^32 (~4 billion outputs)
- Statistical quality: passes PractRand to 64GB
- **Pro**: single-word seed maps 1:1 to replay; trivial to serialize/deserialize
- **Con**: period is "only" 2^32; fine for sessions of any realistic length

### sfc32 (Small Fast Counting 32-bit, also Ettinger)
Used in: `multigrid` physics sim, `splat` particle engine.

```ts
function sfc32(a: number, b: number, c: number, d: number): () => number {
  return (): number => {
    a = (a + b + d) >>> 0; d = (d + 1) >>> 0;
    b = b ^ (b >>> 9); c = (c + (c << 3)) >>> 0;
    c = ((c << 21) | (c >>> 11)) >>> 0; c = (c + a) >>> 0;
    return a >>> 0 / 4294967296;
  };
}
```
- State: 4 × 32-bit integers; seed expanded from 1 integer via splitmix32
- Period: 2^128 (more than enough)
- Statistical quality: passes BigCrush; better than mulberry32
- **Pro**: better randomness, longer period
- **Con**: 4-word state must all be serialized for replay; slightly more complex

### Decision: **mulberry32**

Mamak Mania runs at 120 fps for sessions up to ~10 minutes = 72,000 frames maximum. mulberry32's 2^32 period is ~59,000× longer than any realistic session. The single-integer seed maps directly to the `?seed=` URL parameter and the save schema. The statistical quality difference is irrelevant at this scale.

---

## 2. Fixed-timestep accumulator patterns

Two approaches from open-source arcade games were compared.

### Approach A: external accumulator (Kaboom.js, Phaser's physics loop)
```ts
// In the render/game loop (outside sim):
let accumulator = 0;
function update(deltaMs: number): void {
  accumulator += deltaMs / 1000;
  while (accumulator >= SIM_DT) {
    const events = sim.step(currentInput);
    processEvents(events);
    accumulator -= SIM_DT;
  }
}
```
- Sim `step()` takes no `dt` argument; always advances exactly `SIM_DT = 1/120 s`
- The driver (Phaser scene or test harness) manages the accumulator
- **Pro**: sim is a pure state machine, trivially testable without a timer
- **Con**: slight rendering stutter if accumulator never evens out (but negligible at 120 fps)

### Approach B: internal fixed-timestep with interpolation (Fix Your Timestep, Gaffer On Games)
```ts
// Sim tracks its own time, driver passes wall-clock delta
sim.update(deltaMs);  // sim calls step() as many times as needed internally
// returns interpolation alpha for renderer blending
```
- **Pro**: renderer can interpolate between physics states for sub-step smoothness
- **Con**: sim is stateful about wall time, harder to replay deterministically; more complex API

### Decision: **Approach A** (external accumulator)

The sim's `step(input)` takes no `dt` and always advances `1/120 s`. The Phaser scene manages the accumulator. This keeps the sim as a pure state machine with no wall-clock dependency, making deterministic replay trivial: set up the same state, call `step(input)` with the same recorded inputs, get identical outputs.

---

## 3. Item path mathematics

All items use a **single gravity constant** `ITEM_GRAVITY = 280 px/s²`. The arc shape (high lob, standard arc, line drive) is a natural consequence of the base flight time:

| Item | Base flight time | Trajectory apex (level 1) |
|---|---|---|
| Satay (line drive) | 1.0 s | y ≈ 175 (barely rises — flat) |
| Roti Canai (standard arc) | 1.7 s | y ≈ 128 |
| Nasi Lemak (high lob) | 2.3 s | y ≈ 49 (near top of screen) |

**Derivation**: given start `(x₀, y₀=175)`, target `(x_t, y_t=304)`, flight time `T`, and gravity `g`:
- `vy₀ = (304 − 175 − 0.5·g·T²) / T`
- `vx = (x_t − x₀) / T`
- Apex: `y_apex = 175 − vy₀²/(2g)`

The **wavy path** (Teh Tarik) adds a sinusoidal x-offset: `x(t) = x_straight(t) + 20·sin(2π·1.5·t/T)`. The wobble integrates to zero over the full flight, so the item still lands at `x_t`. Position is computed **analytically** from elapsed time `t` to avoid floating-point drift.

---

## 4. Hand release points → config constants

Anneh Rajan's throw sheets record hand position per frame. The sim does not read sprite JSON files or touch the DOM (AGENTS.md §8). These values become config constants in `src/config/gameplay.ts`:
- `CHEF_THROW_OFFSET_Y = 10` (food leaves ~10 px above counter platform centre)
- `CHEF_THROW_OFFSET_X = 0` (centred on chef sprite x; actual hand offset can be tuned)

The counter platform centre y = `(COUNTER_PLATFORM_TOP + COUNTER_PLATFORM_BOTTOM) / 2 = (150 + 200) / 2 = 175`.  
Food spawn y = `175 − CHEF_THROW_OFFSET_Y = 165`.

---

## 5. Save schema placement

SPEC §13 save types live in `src/save/types.ts` as **interface declarations only** — no runtime code, no imports from sim or Phaser. Task 14 builds the storage layer. This placement lets task 14 import the types with no circular dependencies.

---

## 6. Sim API shape (SPEC §15.2–15.3)

```ts
// Public API
export interface Sim {
  step(input: SimInput): GameEvent[];
  readonly state: Readonly<SimState>;
  debug: SimDebug;  // set level, spawn item, give score (enabled with ?debug=1)
}

export function createSim(seed: number, mode?: GameMode): Sim;
```

Renderers read `sim.state` every frame and consume events returned from `step()`. They never call any method that changes rules. `SimState` is fully typed and read-only from outside the sim.

- 2026-11-29 lead rulings from the spec-pin run: (1) jump tuned so the sim measures the SPEC 5.1 apex: `HERO_GRAVITY` 1302.4 -> 1368 and `HERO_JUMP_VY0` -338.3 -> -352.7 px/s give a 44.0 px apex and 62 frames (0.517 s) at 1/120 s; (2) SPEC 7.1 "time between throws" is release-to-release: after a release the rest timer is `max(0, interval - 0.25)`, so the 0.25 s wind-up (SPEC 7.3) runs inside the interval and releases are 1.2 / 0.8 / 0.45 s apart at L1 / L5 / L10.
---

## 7. References

- mulberry32 source and tests: https://github.com/tommyettinger/sarong (Java port with test vectors)
- sfc32 and splitmix32: https://github.com/bryc/code/blob/master/jshash/PRNGs.md
- Fix Your Timestep accumulator pattern: https://gafferongames.com/post/fix_your_timestep/
- Phaser 4 physics loop (accumulator inside `TimeStep`): node_modules/phaser/src/core/TimeStep.js
- Kaboom.js fixed-step implementation: https://github.com/replit/kaboom/blob/master/src/app.ts
