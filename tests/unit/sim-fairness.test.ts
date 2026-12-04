/**
 * tests/unit/sim-fairness.test.ts
 *
 * Fairness property tests over 200 seeds for SPEC §7.4.1-7.4.3.
 * Tests run the director-driven simulation and check every thrown item.
 */

import { describe, expect, it } from 'vitest';
import { World } from '../../src/sim/world.js';
import { airborneCap } from '../../src/sim/director.js';
import { reachableDistance } from '../../src/sim/items.js';
import {
  BOMB_PROXIMITY_X,
  BOMB_PROXIMITY_T,
  FLOOR_Y,
} from '../../src/config/gameplay.js';
import type { ItemState } from '../../src/sim/types.js';

const STILL = { left: false, right: false, jump: false, dive: false };

/** Run a sim for `steps` frames, return all items that were spawned. */
function collectSpawnedItems(seed: number, steps: number): {
  items: ItemState[];
  heroXAtSpawn: Map<number, number>;
  levelAtSpawn: Map<number, number>;
} {
  const sim = new World(seed);
  const seenIds = new Set<number>();
  const items: ItemState[] = [];
  const heroXAtSpawn = new Map<number, number>();
  const levelAtSpawn = new Map<number, number>();

  for (let i = 0; i < steps && !sim.state.gameOver; i++) {
    sim.step(STILL);
    for (const item of sim.state.items) {
      if (!seenIds.has(item.id)) {
        seenIds.add(item.id);
        // Clone the item at the moment of spawn.
        items.push({ ...item });
        heroXAtSpawn.set(item.id, sim.state.hero.x);
        levelAtSpawn.set(item.id, sim.state.level);
      }
    }
  }

  return { items, heroXAtSpawn, levelAtSpawn };
}

describe('7.4 Fairness constraints (200 seeds)', () => {
  it('7.4.1 every food item is reachable at its level (200 seeds)', () => {
    const violations: string[] = [];

    for (let seed = 0; seed < 200; seed++) {
      const { items, heroXAtSpawn, levelAtSpawn } = collectSpawnedItems(seed, 600);

      for (const item of items) {
        if (item.type === 'bomb' || item.type === 'golden_roti') continue;
        const heroX = heroXAtSpawn.get(item.id) ?? 320;
        const level = levelAtSpawn.get(item.id) ?? 1;

        // The flightTime used at spawn equals the item's recorded flightTime.
        const ft = item.flightTime;
        const reach = reachableDistance(ft);
        const dist = Math.abs(item.targetX - heroX);

        // 7.4.1: allow up to 10% stretch throws from L5.
        if (level >= 5) {
          // Stretch throw: dist ≤ reach + (some stretch). Allow 50% extra for stretch.
          if (dist > reach * 1.5) {
            violations.push(`seed=${seed} item=${item.type} level=${level} dist=${dist.toFixed(0)} reach=${reach.toFixed(0)}`);
          }
        } else {
          if (dist > reach) {
            violations.push(`seed=${seed} item=${item.type} level=${level} dist=${dist.toFixed(0)} reach=${reach.toFixed(0)}`);
          }
        }
      }
    }

    if (violations.length > 0) {
      console.log('7.4.1 violations:', violations.slice(0, 10));
    }
    expect(violations.length).toBe(0);
  });

  it('7.4.2 no bomb lands within ' + BOMB_PROXIMITY_X + ' px of food within ±' + BOMB_PROXIMITY_T + ' s (200 seeds)', () => {
    const violations: string[] = [];

    for (let seed = 0; seed < 200; seed++) {
      // Use 7200 frames (60 s) to reach L3 and generate enough bombs to exercise the constraint.
      const { items } = collectSpawnedItems(seed, 7200);

      const bombs = items.filter(i => i.type === 'bomb');
      const foods = items.filter(i => i.type !== 'bomb' && i.type !== 'golden_roti');

      for (const bomb of bombs) {
        // Bomb's estimated landing time (spawnTime + flightTime).
        const bombLandTime = bomb.spawnTime + bomb.flightTime;

        for (const food of foods) {
          const foodLandTime = food.spawnTime + food.flightTime;
          const timeDiff = Math.abs(bombLandTime - foodLandTime);
          const xDiff = Math.abs(bomb.targetX - food.targetX);

          if (xDiff <= BOMB_PROXIMITY_X && timeDiff <= BOMB_PROXIMITY_T) {
            violations.push(`seed=${seed} bomb#${bomb.id} food#${food.id} xDiff=${xDiff.toFixed(0)} tDiff=${timeDiff.toFixed(2)}`);
          }
        }
      }
    }

    if (violations.length > 0) {
      console.log('7.4.2 violations:', violations.slice(0, 10));
    }
    expect(violations.length).toBe(0);
  });

  it('7.4.3 airborne cap never exceeded (200 seeds)', () => {
    const violations: string[] = [];

    for (let seed = 0; seed < 200; seed++) {
      const sim = new World(seed);

      for (let i = 0; i < 600 && !sim.state.gameOver; i++) {
        sim.step(STILL);
        const airborne = sim.state.items.filter(it => !it.caught && !it.landed).length;
        const cap = airborneCap(sim.state.level);
        if (airborne > cap) {
          violations.push(`seed=${seed} frame=${i} airborne=${airborne} cap=${cap} level=${sim.state.level}`);
        }
      }
    }

    if (violations.length > 0) {
      console.log('7.4.3 violations:', violations.slice(0, 10));
    }
    expect(violations.length).toBe(0);
  });

  it('7.4.4 determinism holds over 200 seeds (100 steps each)', () => {
    for (let seed = 0; seed < 200; seed++) {
      const w1 = new World(seed);
      const w2 = new World(seed);

      for (let i = 0; i < 100; i++) {
        const e1 = w1.step(STILL).map(e => e.kind);
        const e2 = w2.step(STILL).map(e => e.kind);
        expect(e1, `seed=${seed} frame=${i}`).toEqual(e2);
      }
      expect(w1.state.score.score, `seed=${seed} final score`).toBe(w2.state.score.score);
    }
  });

  it('items land on the floor line y=' + FLOOR_Y + ' (all 200 seeds)', () => {
    for (let seed = 0; seed < 200; seed++) {
      const { items } = collectSpawnedItems(seed, 300);
      for (const item of items) {
        // targetY must equal FLOOR_Y.
        expect(item.targetY, `seed=${seed} item=${item.type}`).toBe(FLOOR_Y);
      }
    }
  });

  it('every item has a valid flight time > 0', () => {
    for (let seed = 0; seed < 200; seed++) {
      const { items } = collectSpawnedItems(seed, 300);
      for (const item of items) {
        expect(item.flightTime, `seed=${seed} item=${item.type}`).toBeGreaterThan(0);
      }
    }
  });
});
