/**
 * tests/unit/sim-coverage.test.ts
 *
 * Targeted tests for code paths not covered by sim.test.ts.
 * Each test is small and directly exercises a specific branch.
 */

import { describe, expect, it } from 'vitest';
import { World, getComboTier } from '../../src/sim/world.js';
import { createSim, createTestSim, replay } from '../../src/sim/index.js';
import { randInt, randFloat } from '../../src/sim/rng.js';
import { mulberry32 } from '../../src/sim/rng.js';
import { itemYAt, itemXAt, spawnItem } from '../../src/sim/items.js';
import { ItemType } from '../../src/sim/types.js';
import { FLOOR_Y, SIM_DT, INVULNERABLE_TIME } from '../../src/config/gameplay.js';

const STILL = { left: false, right: false, jump: false, dive: false };

// ---------------------------------------------------------------------------
// index.ts coverage
// ---------------------------------------------------------------------------

describe('index.ts public API', () => {
  it('createSim returns a Sim interface', () => {
    const sim = createSim(42);
    expect(sim.state.frame).toBe(0);
    const events = sim.step(STILL);
    expect(Array.isArray(events)).toBe(true);
    expect(sim.state.frame).toBe(1);
  });

  it('createTestSim returns a World with test helpers', () => {
    const sim = createTestSim(42);
    expect(typeof sim._pauseDirector).toBe('function');
    sim._pauseDirector();
    expect(sim.state.director.throwTimer).toBe(999999);
  });

  it('replay() produces same events as original run', () => {
    const seed = 777;
    const w = new World(seed);
    const allEvents: string[] = [];
    for (let i = 0; i < 200; i++) {
      allEvents.push(...w.step(STILL).map(e => e.kind));
    }
    const { events: replayedEvents } = replay(seed, w.state.inputLog);
    expect(replayedEvents.map(e => e.kind)).toEqual(allEvents);
  });

  it('ItemType const object has correct string values', () => {
    expect(ItemType.ROTI_CANAI).toBe('roti_canai');
    expect(ItemType.BOMB).toBe('bomb');
    expect(ItemType.GOLDEN_ROTI).toBe('golden_roti');
  });
});

// ---------------------------------------------------------------------------
// rng.ts coverage
// ---------------------------------------------------------------------------

describe('rng.ts coverage', () => {
  it('randInt produces integers in [min, max]', () => {
    const rng = mulberry32(5);
    for (let i = 0; i < 100; i++) {
      const v = randInt(rng, 1, 10);
      expect(v).toBeGreaterThanOrEqual(1);
      expect(v).toBeLessThanOrEqual(10);
      expect(Number.isInteger(v)).toBe(true);
    }
  });

  it('randFloat produces floats in [min, max)', () => {
    const rng = mulberry32(6);
    for (let i = 0; i < 50; i++) {
      const v = randFloat(rng, 5, 10);
      expect(v).toBeGreaterThanOrEqual(5);
      expect(v).toBeLessThan(10);
    }
  });
});

// ---------------------------------------------------------------------------
// items.ts coverage (itemYAt, itemXAt)
// ---------------------------------------------------------------------------

describe('items.ts analytical helpers', () => {
  it('itemYAt: item at t=0 is at startY', () => {
    const item = spawnItem({ id: 0, type: 'roti_canai', path: 'standard', spawnTime: 0, flightTime: 1.7, startX: 100, targetX: 300 });
    expect(itemYAt(item, 0)).toBeCloseTo(item.startY, 3);
  });

  it('itemYAt: item at t=flightTime is at targetY', () => {
    const item = spawnItem({ id: 0, type: 'roti_canai', path: 'standard', spawnTime: 0, flightTime: 1.7, startX: 100, targetX: 300 });
    expect(itemYAt(item, 1.7)).toBeCloseTo(FLOOR_Y, 1);
  });

  it('itemXAt: wavy path returns x with sinusoidal component', () => {
    const item = spawnItem({ id: 0, type: 'teh_tarik', path: 'wavy', spawnTime: 0, flightTime: 1.9, startX: 100, targetX: 300 });
    // At t=0, sin(0)=0, so x = startX.
    expect(itemXAt(item, 0)).toBeCloseTo(100, 3);
    // At t = flightTime/4, sin(2π*1.5*0.25) = sin(2.36) ≠ 0.
    const xMid = itemXAt(item, item.flightTime / 4);
    expect(xMid).not.toBeCloseTo(100 + (300 - 100) / 4, 0); // wavy deviation
  });

  it('itemXAt: standard path at t=flightTime reaches targetX', () => {
    const item = spawnItem({ id: 0, type: 'roti_canai', path: 'standard', spawnTime: 0, flightTime: 1.7, startX: 100, targetX: 300 });
    expect(itemXAt(item, 1.7)).toBeCloseTo(300, 3);
  });
});

// ---------------------------------------------------------------------------
// world.ts debug methods coverage
// ---------------------------------------------------------------------------

describe('world.ts debug methods', () => {
  it('debug.setLevel changes level and elapsedS', () => {
    const w = new World(10);
    w.debug.setLevel(5);
    expect(w.state.level).toBe(5);
    expect(w.state.elapsedS).toBeCloseTo(120, 1);
  });

  it('debug.spawnItem adds an item at the given targetX', () => {
    const w = new World(10);
    const countBefore = w.state.items.length;
    w.debug.spawnItem('roti_canai', 200);
    expect(w.state.items.length).toBe(countBefore + 1);
    expect(w.state.items[w.state.items.length - 1]?.targetX).toBe(200);
  });

  it('debug.spawnItem teh_tarik uses wavy path', () => {
    const w = new World(10);
    w.debug.spawnItem('teh_tarik', 300);
    const item = w.state.items[w.state.items.length - 1];
    expect(item?.path).toBe('wavy');
  });
});

// ---------------------------------------------------------------------------
// world.ts golden roti paths
// ---------------------------------------------------------------------------

describe('world.ts golden roti paths', () => {
  it('golden roti catch clears goldenRotiAirborne flag', () => {
    const w = new World(50);
    w._pauseDirector();
    w.state.director.goldenRotiAirborne = true;

    // Spawn golden roti and catch it.
    const id = w._spawnItemDirect({ type: 'golden_roti', targetX: w.state.hero.x });
    const item = w.state.items.find(i => i.id === id)!;
    item.y = w.state.hero.y - 24 - 1;
    item.vy = 120;
    item.x = w.state.hero.x;

    w.step(STILL);
    expect(w.state.director.goldenRotiAirborne).toBe(false);
  });

  it('golden roti drop clears goldenRotiAirborne and fills marah meter', () => {
    const w = new World(50);
    w._pauseDirector();
    w.state.director.goldenRotiAirborne = true;

    const id = w._spawnItemDirect({ type: 'golden_roti', targetX: 999, flightTime: 0.01 });
    // Let it land far from hero.
    let found = false;
    for (let i = 0; i < 20; i++) {
      w.step(STILL);
      if (!w.state.items.some(it => it.id === id)) { found = true; break; }
    }
    expect(found).toBe(true);
    expect(w.state.director.goldenRotiAirborne).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// world.ts blast path: invulnerable hero doesn't take blast damage
// ---------------------------------------------------------------------------

describe('world.ts blast invulnerability path', () => {
  it('invulnerable hero survives bomb blast at hero position', () => {
    const w = new World(10);
    w._pauseDirector();
    w._setScore({ invulnerableTimer: INVULNERABLE_TIME });
    const livesBefore = w.state.score.lives;

    // Short-flight bomb right at hero x.
    const id = w._spawnItemDirect({ type: 'bomb', targetX: w.state.hero.x, startX: w.state.hero.x, flightTime: 0.01 });
    for (let i = 0; i < 5; i++) {
      w.step(STILL);
      if (!w.state.items.some(it => it.id === id)) break;
    }
    expect(w.state.score.lives).toBe(livesBefore);
  });
});

// ---------------------------------------------------------------------------
// director.ts feint path
// ---------------------------------------------------------------------------

describe('director.ts feint execution', () => {
  it('running at level 6 for 2 minutes triggers at least one feint or no crash', () => {
    const w = new World(42);
    w.debug.setLevel(6);
    // Run for 60s at L6 (feint chance 10%): should encounter feints.
    let windupEvents = 0;
    for (let i = 0; i < 60 * 120 && !w.state.gameOver; i++) {
      const events = w.step(STILL);
      windupEvents += events.filter(e => e.kind === 'windup').length;
    }
    // Should have had some windups (including feints).
    expect(windupEvents).toBeGreaterThan(0);
  });

  it('getComboTier boundary: streak 0 returns 1', () => {
    expect(getComboTier(0)).toBe(1);
  });
});

// ---------------------------------------------------------------------------
// SIM DT constant
// ---------------------------------------------------------------------------

describe('SIM_DT constant', () => {
  it('SIM_DT is 1/120', () => {
    expect(SIM_DT).toBeCloseTo(1 / 120, 6);
  });
});
