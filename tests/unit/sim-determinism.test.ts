/**
 * tests/unit/sim-determinism.test.ts
 *
 * Determinism test: replaying a 3-minute seeded input log reproduces
 * an identical event log and final state (SPEC §7.4.4, §15.3).
 */

import { describe, expect, it } from 'vitest';
import { World } from '../../src/sim/world.js';
import { replaySim } from '../../src/sim/world.js';
import type { InputLogEntry, SimInput } from '../../src/sim/types.js';
import { mulberry32 } from '../../src/sim/rng.js';
import { SIM_DT } from '../../src/config/gameplay.js';

const STILL: SimInput = { left: false, right: false, jump: false, dive: false };

/**
 * Run a sim for `durationS` seconds with a scripted input pattern derived
 * from a secondary RNG (to simulate realistic play). Record the input log and
 * all events. Return them along with the final state.
 */
function runAndRecord(seed: number, durationS: number): {
  inputLog: InputLogEntry[];
  events: string[];
  finalScore: number;
  finalLives: number;
  finalFrame: number;
} {
  const sim = new World(seed);
  const inputRng = mulberry32(seed * 7 + 13);  // separate RNG for input simulation
  const totalSteps = Math.round(durationS / SIM_DT);
  const eventKinds: string[] = [];

  for (let i = 0; i < totalSteps && !sim.state.gameOver; i++) {
    // Simulate varied input using the input RNG.
    const r = inputRng();
    let input: SimInput;
    if (r < 0.4) {
      input = { left: false, right: true, jump: false, dive: false };
    } else if (r < 0.7) {
      input = { left: true, right: false, jump: false, dive: false };
    } else if (r < 0.85) {
      input = { left: false, right: false, jump: true, dive: false };
    } else {
      input = STILL;
    }

    const events = sim.step(input);
    for (const e of events) eventKinds.push(e.kind);
  }

  return {
    inputLog: sim.state.inputLog,
    events: eventKinds,
    finalScore: sim.state.score.score,
    finalLives: sim.state.score.lives,
    finalFrame: sim.state.frame,
  };
}

describe('Determinism (SPEC §7.4.4, §15.3)', () => {
  it('3-minute seeded input log replays to identical event log and final state', () => {
    const seed = 2024;
    const durationS = 180;  // 3 minutes

    // First run: record.
    const run1 = runAndRecord(seed, durationS);

    // Replay using the recorded input log.
    const { events: replayEvents, finalState } = replaySim(seed, run1.inputLog);

    // Event sequences must match.
    expect(replayEvents.map(e => e.kind)).toEqual(run1.events);
    expect(finalState.score.score).toBe(run1.finalScore);
    expect(finalState.score.lives).toBe(run1.finalLives);
    expect(finalState.frame).toBe(run1.finalFrame);
  });

  it('two independent World instances with same seed produce identical outputs', () => {
    const seed = 9999;
    const steps = 1000;

    const w1 = new World(seed);
    const w2 = new World(seed);
    const events1: string[] = [];
    const events2: string[] = [];

    for (let i = 0; i < steps; i++) {
      events1.push(...w1.step(STILL).map(e => e.kind));
      events2.push(...w2.step(STILL).map(e => e.kind));
    }

    expect(events1).toEqual(events2);
    expect(w1.state.score.score).toBe(w2.state.score.score);
    expect(w1.state.hero.x).toBeCloseTo(w2.state.hero.x, 5);
    expect(w1.state.frame).toBe(w2.state.frame);
  });

  it('different seeds produce different item sequences', () => {
    // Use 2000 steps (~16.7s) to cover multiple throw cycles.
    const steps = 2000;
    const w1 = new World(1);
    const w2 = new World(999);  // clearly different seed
    const events1: string[] = [];
    const events2: string[] = [];

    for (let i = 0; i < steps; i++) {
      events1.push(...w1.step(STILL).map(e => e.kind));
      events2.push(...w2.step(STILL).map(e => e.kind));
    }

    // Different seeds must produce different total scores (or at least different event counts).
    const allSame = w1.state.score.score === w2.state.score.score &&
                    events1.length === events2.length &&
                    events1.join(',') === events2.join(',');
    expect(allSame).toBe(false);
  });
});
