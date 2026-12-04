/**
 * sim/director.ts — Anneh Rajan (the chef) movement, throw scheduling,
 * item type selection, fairness enforcement, and golden roti timer.
 * Pure TypeScript, no Phaser or DOM imports (AGENTS.md §8).
 */

import type { DirectorState, GameEvent, HeroState, ItemState, ItemType, PendingThrow, SimState } from './types.js';
import { spawnItem } from './items.js';
import { randBool, randFloat, weightedPick } from './rng.js';
import {
  ARENA_WIDTH,
  AIRBORNE_CAP_L1_3,
  AIRBORNE_CAP_L4_7,
  AIRBORNE_CAP_L8_10,
  BOMB_PROXIMITY_T,
  BOMB_PROXIMITY_X,
  CHEF_MAX_X,
  CHEF_MIN_X,
  CHEF_REVERSAL_L1,
  CHEF_REVERSAL_L10,
  CHEF_REVERSAL_L5,
  CHEF_SPEED_L1,
  CHEF_SPEED_L10,
  CHEF_SPEED_L5,
  CHEF_THROW_OFFSET_X,
  CHEF_WALK_TIMER_MAX,
  CHEF_WALK_TIMER_MIN,
  DOUBLE_THROW_L10,
  DOUBLE_THROW_L4,
  DOUBLE_THROW_L5,
  FAIRNESS_RETRIES,
  FAIRNESS_WIND_UP_TIME,
  FEINT_L10,
  FEINT_L6,
  FOOD_SPAWN_Y,
  GOLDEN_ROTI_INTERVAL_MAX,
  GOLDEN_ROTI_INTERVAL_MIN,
  GOLDEN_ROTI_MIN_DELAY,
  ITEM_FLIGHT_TIME,
  ITEM_LAND_MARGIN,
  ITEM_WEIGHTS_L1,
  ITEM_WEIGHTS_L10,
  ITEM_WEIGHTS_L5,
  SIM_DT,
  STRETCH_THROW_PROB,
  TARGET_NEAR_HERO_PROB,
  TARGET_NEAR_RADIUS,
  THROW_INTERVAL_L1,
  THROW_INTERVAL_L10,
  THROW_INTERVAL_L5,
  SPEED_MULT_L1,
  SPEED_MULT_L5,
  SPEED_MULT_L10,
  BOMB_SHARE_L1,
  BOMB_SHARE_L5,
  BOMB_SHARE_L10,
  POST_L10_BOMB_INCREMENT,
  POST_L10_BOMB_CAP,
  LEVEL_DURATION,
  MAX_LEVEL,
} from '../config/gameplay.js';
import { reachableDistance } from './items.js';

// ---------------------------------------------------------------------------
// Interpolation helpers
// ---------------------------------------------------------------------------

/**
 * Linear interpolation between keyframe values at L1, L5, L10.
 * Level is clamped to [1, 10].
 */
export function interpolateLevel(level: number, l1: number, l5: number, l10: number): number {
  const lv = Math.max(1, Math.min(10, level));
  if (lv <= 5) return l1 + (l5 - l1) * (lv - 1) / (5 - 1);
  return l5 + (l10 - l5) * (lv - 5) / (10 - 5);
}

/** Current throw interval (s) at the given integer level. */
export function throwInterval(level: number): number {
  return interpolateLevel(level, THROW_INTERVAL_L1, THROW_INTERVAL_L5, THROW_INTERVAL_L10);
}

/**
 * Rest (s) between a release and the start of the next wind-up. The throw
 * interval is release-to-release (SPEC 7.1), so the 0.25 s wind-up runs inside
 * it. Clamped at 0 so a wind-up never starts before the previous release.
 */
export function restBeforeWindup(level: number): number {
  return Math.max(0, throwInterval(level) - FAIRNESS_WIND_UP_TIME);
}
/** Current flight speed multiplier at the given integer level. */
export function speedMultiplier(level: number): number {
  return interpolateLevel(level, SPEED_MULT_L1, SPEED_MULT_L5, SPEED_MULT_L10);
}

/** Bomb share (fraction 0–1) at a given level and elapsedS. */
export function bombShare(level: number, elapsedS: number): number {
  const base = interpolateLevel(level, BOMB_SHARE_L1, BOMB_SHARE_L5, BOMB_SHARE_L10);
  if (level < MAX_LEVEL) return base;
  // After L10 (which starts at t = (MAX_LEVEL-1) × LEVEL_DURATION = 270 s),
  // bomb share increases by 1% per 30 s, capped at POST_L10_BOMB_CAP.
  const L10_START = (MAX_LEVEL - 1) * LEVEL_DURATION;  // 270 s
  const extraPeriods = Math.max(0, Math.floor((elapsedS - L10_START) / LEVEL_DURATION));
  const extra = extraPeriods * POST_L10_BOMB_INCREMENT;
  return Math.min(POST_L10_BOMB_CAP, base + extra);
}

/** Double-throw chance (fraction) at the given integer level. */
export function doubleThrowChance(level: number): number {
  if (level < 4) return 0;
  if (level === 4) return DOUBLE_THROW_L4;
  // Interpolate L5→L10.
  return interpolateLevel(level, DOUBLE_THROW_L5, DOUBLE_THROW_L5, DOUBLE_THROW_L10);
}

/** Feint chance (fraction) at the given integer level. */
export function feintChance(level: number): number {
  if (level < 6) return 0;
  if (level === 6) return FEINT_L6;
  // Interpolate L6→L10.
  const t = (level - 6) / (10 - 6);
  return FEINT_L6 + (FEINT_L10 - FEINT_L6) * t;
}

/** Chef walk speed (px/s) at the given integer level. */
export function chefSpeed(level: number): number {
  return interpolateLevel(level, CHEF_SPEED_L1, CHEF_SPEED_L5, CHEF_SPEED_L10);
}

/** Chef sudden-reversal probability at the given integer level. */
export function chefReversalChance(level: number): number {
  return interpolateLevel(level, CHEF_REVERSAL_L1, CHEF_REVERSAL_L5, CHEF_REVERSAL_L10);
}

/** Airborne item cap at the given integer level. */
export function airborneCap(level: number): number {
  if (level <= 3) return AIRBORNE_CAP_L1_3;
  if (level <= 7) return AIRBORNE_CAP_L4_7;
  return AIRBORNE_CAP_L8_10;
}

// ---------------------------------------------------------------------------
// Item weight interpolation
// ---------------------------------------------------------------------------

const FOOD_TYPES: ReadonlyArray<ItemType> = [
  'roti_canai', 'roti_telur', 'nasi_lemak', 'satay', 'teh_tarik',
];

/** Interpolated weight for a food type at the given integer level. */
function weightAt(type: ItemType, level: number): number {
  const w1 = ITEM_WEIGHTS_L1[type] ?? 0;
  const w5 = ITEM_WEIGHTS_L5[type] ?? 0;
  const w10 = ITEM_WEIGHTS_L10[type] ?? 0;
  return interpolateLevel(level, w1, w5, w10);
}

/** Build the weighted entries array for pickFoodType. */
function buildWeights(level: number): ReadonlyArray<readonly [ItemType, number]> {
  return FOOD_TYPES.map((t) => [t, weightAt(t, level)] as const);
}

// ---------------------------------------------------------------------------
// Director creation
// ---------------------------------------------------------------------------

export function createDirector(rng: () => number, elapsedS: number): DirectorState {
  const goldenRotiTimer = randFloat(rng, GOLDEN_ROTI_INTERVAL_MIN, GOLDEN_ROTI_INTERVAL_MAX);
  return {
    chefX: (CHEF_MIN_X + CHEF_MAX_X) / 2,
    chefFacing: 1,
    walkTargetX: randFloat(rng, CHEF_MIN_X, CHEF_MAX_X),
    walkTimer: randFloat(rng, CHEF_WALK_TIMER_MIN, CHEF_WALK_TIMER_MAX),

    throwTimer: randFloat(rng, 0.5, 1.2),
    windupTimer: 0,
    pendingThrow: null,

    goldenRotiTimer: elapsedS >= GOLDEN_ROTI_MIN_DELAY ? goldenRotiTimer : GOLDEN_ROTI_MIN_DELAY + goldenRotiTimer,
    goldenRotiEligible: elapsedS >= GOLDEN_ROTI_MIN_DELAY,
    goldenRotiAirborne: false,

    phase2: {
      bossAmukScheduled: false,
      bossAmukTimer: 0,
      bossAmukActive: false,
      bossThrowCount: 0,
      abangTehActive: false,
      surpriseBombTimer: 0,
    },
  };
}

// ---------------------------------------------------------------------------
// Step
// ---------------------------------------------------------------------------
/** Tolerance for float drift in the throw and wind-up timers (s). */
const TIMER_EPS = 1e-9;

/**
 * Advance the director by one timestep.
 * Mutates `state.director` in place and may append new items to `state.items`.
 * Returns any new events (windup, golden_roti_spawn).
 */
export function stepDirector(
  state: SimState,
  rng: () => number,
  nextId: { value: number },
  events: GameEvent[],
): void {
  if (state.gameOver) return;

  const dir = state.director;
  const level = state.level;
  const dt = SIM_DT;

  // --- Chef movement ---
  stepChefWalk(dir, level, rng, dt);

  // --- Golden roti timer ---
  stepGoldenRoti(dir, state, rng, nextId, events, dt);

  // --- Throw timer ---
  // The rest timer and the wind-up together make up the release-to-release
  // interval (SPEC 7.1). TIMER_EPS absorbs float drift so the spacing is exact
  // in whole sim steps. The step that starts the wind-up is its first step.
  if (dir.windupTimer === 0) {
    if (dir.throwTimer > TIMER_EPS) {
      dir.throwTimer -= dt;
      return;
    }
    // Timer expired: start wind-up.
    startWindup(dir, state, rng, level, events);
  }
  dir.windupTimer -= dt;
  if (dir.windupTimer <= TIMER_EPS) {
    dir.windupTimer = 0;
    // Execute the throw (or feint).
    executeThrow(dir, state, nextId);
  }
}

// ---------------------------------------------------------------------------
// Private helpers
// ---------------------------------------------------------------------------

function stepChefWalk(
  dir: DirectorState,
  level: number,
  rng: () => number,
  dt: number,
): void {
  dir.walkTimer -= dt;
  const speed = chefSpeed(level);

  // Check for sudden reversal on a new direction decision.
  if (dir.walkTimer <= 0) {
    if (randBool(rng, chefReversalChance(level))) {
      dir.walkTargetX = dir.chefX < (CHEF_MIN_X + CHEF_MAX_X) / 2
        ? randFloat(rng, dir.chefX, CHEF_MAX_X)
        : randFloat(rng, CHEF_MIN_X, dir.chefX);
    } else {
      dir.walkTargetX = randFloat(rng, CHEF_MIN_X, CHEF_MAX_X);
    }
    dir.walkTimer = randFloat(rng, CHEF_WALK_TIMER_MIN, CHEF_WALK_TIMER_MAX);
  }

  // Move toward walkTargetX.
  const dx = dir.walkTargetX - dir.chefX;
  if (Math.abs(dx) < 1) return;
  const move = Math.min(Math.abs(dx), speed * dt) * Math.sign(dx);
  dir.chefX += move;
  dir.chefFacing = move > 0 ? 1 : -1;
  dir.chefX = Math.max(CHEF_MIN_X, Math.min(CHEF_MAX_X, dir.chefX));
}

function stepGoldenRoti(
  dir: DirectorState,
  state: SimState,
  rng: () => number,
  nextId: { value: number },
  events: GameEvent[],
  dt: number,
): void {
  if (!dir.goldenRotiEligible && state.elapsedS >= GOLDEN_ROTI_MIN_DELAY) {
    dir.goldenRotiEligible = true;
  }
  if (!dir.goldenRotiEligible || dir.goldenRotiAirborne) return;

  dir.goldenRotiTimer -= dt;
  if (dir.goldenRotiTimer > 0) return;

  // Check airborne cap.
  const cap = airborneCap(state.level);
  if (state.items.filter(i => !i.caught && !i.landed).length >= cap) return;

  // Spawn golden roti.
  const ft = scaledFlightTime('golden_roti', state.level);
  const targetX = pickTarget(rng, state.hero, ft, false, state.items, state.level, state.elapsedS);
  const id = nextId.value++;
  const item = spawnItem({
    id,
    type: 'golden_roti',
    path: 'standard',
    spawnTime: state.elapsedS,
    flightTime: ft,
    startX: dir.chefX + CHEF_THROW_OFFSET_X,
    targetX,
  });
  state.items.push(item);
  dir.goldenRotiAirborne = true;
  dir.goldenRotiTimer = randFloat(rng, GOLDEN_ROTI_INTERVAL_MIN, GOLDEN_ROTI_INTERVAL_MAX);
  events.push({ kind: 'golden_roti_spawn', itemId: id });
}

function startWindup(
  dir: DirectorState,
  state: SimState,
  rng: () => number,
  level: number,
  events: GameEvent[],
): void {
  const isFeint = randBool(rng, feintChance(level));
  const isBomb  = !isFeint && randBool(rng, bombShare(level, state.elapsedS));

  if (!isFeint) {
    // Decide throws NOW (at wind-up start) so they can be shown to the player.
    const isDouble = !isBomb && randBool(rng, doubleThrowChance(level));
    const type1: ItemType = isBomb ? 'bomb' : pickFoodType(rng, level);
    const ft1 = scaledFlightTime(type1, level);
    const target1 = pickTarget(rng, state.hero, ft1, isBomb, state.items, level, state.elapsedS);

    const throwItems: PendingThrow['items'] = [
      { type: type1, targetX: target1, flightTime: ft1 },
    ];

    if (isDouble) {
      const type2 = pickFoodType(rng, level);
      const ft2   = scaledFlightTime(type2, level);
      const target2 = pickTarget(rng, state.hero, ft2, false, state.items, level, state.elapsedS);
      throwItems.push({ type: type2, targetX: target2, flightTime: ft2 });
    }

    dir.pendingThrow = { items: throwItems, isFeint: false };
  } else {
    dir.pendingThrow = { items: [], isFeint: true };
  }

  dir.windupTimer = FAIRNESS_WIND_UP_TIME;
  events.push({ kind: 'windup', chefX: dir.chefX, isFeint });
}

function executeThrow(
  dir: DirectorState,
  state: SimState,
  nextId: { value: number },
): void {
  const pending = dir.pendingThrow;
  if (!pending || pending.isFeint) {
    // Feint: no throw. Reset timer.
    dir.pendingThrow = null;
    dir.throwTimer = restBeforeWindup(state.level);
    return;
  }

  const cap = airborneCap(state.level);
  const airborne = state.items.filter(i => !i.caught && !i.landed);

  for (const spec of pending.items) {
    if (airborne.length >= cap) break;      // 7.4.3: cap enforcement
    const id = nextId.value++;
    const pathType: 'standard' | 'wavy' = spec.type === 'teh_tarik' ? 'wavy' : 'standard';
    const item = spawnItem({
      id,
      type: spec.type,
      path: pathType,
      spawnTime: state.elapsedS,
      flightTime: spec.flightTime,
      startX: dir.chefX + CHEF_THROW_OFFSET_X,
      targetX: spec.targetX,
    });
    state.items.push(item);
    airborne.push(item);
  }

  dir.pendingThrow = null;
  dir.throwTimer = restBeforeWindup(state.level);
}

// ---------------------------------------------------------------------------
// Target selection with fairness enforcement
// ---------------------------------------------------------------------------

function pickTarget(
  rng: () => number,
  hero: HeroState,
  flightTime: number,
  isBomb: boolean,
  existingItems: ItemState[],
  level: number,
  elapsedS: number,
): number {
  const reach = reachableDistance(flightTime);
  const isStretch = level >= 5 && randBool(rng, STRETCH_THROW_PROB);

  for (let attempt = 0; attempt < FAIRNESS_RETRIES; attempt++) {
    let targetX: number;

    if (randBool(rng, TARGET_NEAR_HERO_PROB)) {
      // 60% near hero.
      const lo = hero.x - TARGET_NEAR_RADIUS;
      const hi = hero.x + TARGET_NEAR_RADIUS;
      targetX = randFloat(rng, lo, hi);
    } else {
      // 40% anywhere.
      targetX = randFloat(rng, ITEM_LAND_MARGIN, ARENA_WIDTH - ITEM_LAND_MARGIN);
    }

    // Clamp to arena.
    targetX = Math.max(ITEM_LAND_MARGIN, Math.min(ARENA_WIDTH - ITEM_LAND_MARGIN, targetX));

    // 7.4.1: food must be reachable (stretch throws allowed from L5).
    if (!isBomb) {
      const dist = Math.abs(targetX - hero.x);
      if (!isStretch && dist > reach) continue;
    }

    // 7.4.2: bomb cannot land within 32 px / ±0.35 s of food.
    if (isBomb) {
      // Absolute landing time: current sim time + wind-up delay + flight time.
      const landingTime = elapsedS + FAIRNESS_WIND_UP_TIME + flightTime;
      let tooClose = false;
      for (const other of existingItems) {
        if (other.caught || other.landed || other.type === 'bomb') continue;
        const otherLandTime = other.spawnTime + other.flightTime;
        const timeDiff = Math.abs(landingTime - otherLandTime);
        const xDiff = Math.abs(targetX - other.targetX);
        if (xDiff <= BOMB_PROXIMITY_X && timeDiff <= BOMB_PROXIMITY_T) {
          tooClose = true;
          break;
        }
      }
      if (tooClose) continue;
    }

    return targetX;
  }

  // Fallback: return hero x clamped to arena (always reachable).
  return Math.max(ITEM_LAND_MARGIN, Math.min(ARENA_WIDTH - ITEM_LAND_MARGIN, hero.x));
}

// ---------------------------------------------------------------------------
// Flight time scaling
// ---------------------------------------------------------------------------

/** Adjust base flight time by level speed multiplier. */
export function scaledFlightTime(type: ItemType, level: number): number {
  const base = ITEM_FLIGHT_TIME[type] ?? 1.7;
  return base / speedMultiplier(level);
}

// ---------------------------------------------------------------------------
// Food type selection
// ---------------------------------------------------------------------------

function pickFoodType(rng: () => number, level: number): ItemType {
  const entries = buildWeights(level);
  return weightedPick(rng, entries);
}

// ---------------------------------------------------------------------------
// Golden roti cleared (called by world when golden roti is caught/landed)
// ---------------------------------------------------------------------------

export function notifyGoldenRotiGone(dir: DirectorState): void {
  dir.goldenRotiAirborne = false;
}

// ---------------------------------------------------------------------------
// Compute level from elapsed time (also used by world.ts)
// ---------------------------------------------------------------------------

export function computeLevel(elapsedS: number): number {
  return Math.min(MAX_LEVEL, Math.floor(elapsedS / LEVEL_DURATION) + 1);
}

// Re-export for tests.
export { FOOD_SPAWN_Y };
