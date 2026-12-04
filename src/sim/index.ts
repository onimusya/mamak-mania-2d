/**
 * sim/index.ts — public API for the headless deterministic simulation.
 *
 * Usage:
 *   import { createSim } from './sim/index.js';
 *   const sim = createSim(seed);
 *   // In game loop (Phaser scene or test):
 *   let acc = 0;
 *   function update(deltaMs: number): void {
 *     acc += deltaMs / 1000;
 *     while (acc >= SIM_DT) { events.push(...sim.step(input)); acc -= SIM_DT; }
 *   }
 */

import type { GameMode, Sim } from './types.js';
import { World, replaySim } from './world.js';

// Type-only re-exports.
export type {
  Bot,
  BotStateView,
  GameEvent,
  GameMode,
  HeroState,
  HeroMotionState,
  InputLogEntry,
  ItemState,
  PathType,
  Sim,
  SimDebug,
  SimInput,
  SimState,
  ScoreState,
  DirectorState,
} from './types.js';

// ItemType is both a string-literal union type AND a const object;
// export it once as a value (which also makes the type available via typeof).
export { ItemType } from './types.js';

export { getComboTier, replaySim } from './world.js';
export { interpolateLevel, throwInterval, speedMultiplier, bombShare,
         doubleThrowChance, feintChance, chefSpeed, airborneCap, scaledFlightTime,
         computeLevel } from './director.js';
export { reachableDistance, isFood, itemYAt, itemXAt, spawnItem } from './items.js';
export { mulberry32, weightedPick, randBool, randFloat, randInt } from './rng.js';
export { SIM_DT } from '../config/gameplay.js';

/** Create a new simulation for the given seed and game mode. */
export function createSim(seed: number, mode: GameMode = 'mamak'): Sim {
  return new World(seed, mode);
}

/** Create a sim with internal test helpers exposed. */
export function createTestSim(seed: number, mode: GameMode = 'mamak'): World {
  return new World(seed, mode);
}

export { replaySim as replay };
