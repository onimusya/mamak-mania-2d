/**
 * sim/items.ts — item path mathematics and catch/bomb detection.
 * Pure TypeScript, no Phaser or DOM imports (AGENTS.md §8).
 *
 * All items use a single ITEM_GRAVITY constant; the arc shape (high lob,
 * standard arc, line drive) is a natural consequence of the base flight time.
 * The 'wavy' path adds a sinusoidal x offset on top of the standard parabola.
 * Positions are computed analytically from elapsed time to avoid fp drift.
 * See docs/research/sim-architecture.md for the design rationale.
 */

import type { HeroState, ItemState, ItemType } from './types.js';
import {
  FLOOR_Y,
  ITEM_GRAVITY,
  FOOD_SPAWN_Y,
  CATCH_TOLERANCE_Y,
  TRAY_HALF_WIDTH,
  PERFECT_ZONE_HALF,
  ITEM_HALF_SIZE,
  BOMB_BLAST_RADIUS,
  BOMB_TOUCH_HALF_WIDTH,
  WAVY_AMPLITUDE,
  WAVY_CYCLES,
} from '../config/gameplay.js';
import { trayY } from './hero.js';

// ---------------------------------------------------------------------------
// Spawn
// ---------------------------------------------------------------------------

/** Params for creating a new airborne item. */
export interface SpawnParams {
  id: number;
  type: ItemType;
  path: 'standard' | 'wavy';
  spawnTime: number;    // current sim elapsed (s)
  flightTime: number;   // planned flight duration (s)
  startX: number;
  targetX: number;
}

/** Compute initial velocity components and create an ItemState. */
export function spawnItem(p: SpawnParams): ItemState {
  const startY = FOOD_SPAWN_Y;
  const targetY = FLOOR_Y;
  const T = p.flightTime;
  const dy = targetY - startY;              // positive (downward)

  // Solve: dy = vy0*T + 0.5*g*T^2 → vy0 = (dy − 0.5*g*T²) / T
  const vy0 = (dy - 0.5 * ITEM_GRAVITY * T * T) / T;
  const vx  = (p.targetX - p.startX) / T;

  return {
    id: p.id,
    type: p.type,
    path: p.path,
    spawnTime: p.spawnTime,
    flightTime: T,
    startX: p.startX,
    startY,
    targetX: p.targetX,
    targetY,
    vx,
    vy0,
    gravity: ITEM_GRAVITY,
    x: p.startX,
    y: startY,
    vy: vy0,
    elapsed: 0,
    caught: false,
    landed: false,
    hitHero: false,
    spawnedFromCeiling: false,
  };
}

// ---------------------------------------------------------------------------
// Position update (analytical)
// ---------------------------------------------------------------------------

/**
 * Advance item by `dt` seconds using semi-implicit Euler integration.
 * Integration is preferred over analytical computation for testability:
 * callers can set item.y/vy directly and the next step respects that state.
 * See docs/research/sim-architecture.md.
 * Mutates the item in place.
 */
export function stepItem(item: ItemState, dt: number): void {
  if (item.caught || item.landed) return;

  // 1. Integrate vertical velocity and position (semi-implicit Euler).
  item.vy += item.gravity * dt;
  item.y  += item.vy * dt;

  // 2. Integrate horizontal position.
  if (item.path === 'wavy') {
    // Instantaneous wavy vx at current elapsed (before increment).
    const T = item.flightTime;
    const omega = (2 * Math.PI * WAVY_CYCLES) / T;
    const wavyVx = WAVY_AMPLITUDE * omega * Math.cos(omega * item.elapsed);
    item.x += (item.vx + wavyVx) * dt;
  } else {
    item.x += item.vx * dt;
  }

  // 3. Advance elapsed time.
  item.elapsed += dt;

  // 4. Landing check: snap to floor when planned flight time is exhausted.
  if (item.elapsed >= item.flightTime) {
    item.y = item.targetY;
    // Wavy sin(2π×1.5) = 0, so it lands on the straight-line x.
    item.x = item.startX + item.vx * item.flightTime;
    item.landed = true;
  }
}

// ---------------------------------------------------------------------------
// Catch detection (SPEC §6.1)
// ---------------------------------------------------------------------------

export interface CatchResult {
  caught: boolean;
  perfect: boolean;
}

/**
 * Check whether the item was caught by the hero's tray.
 *
 * Conditions (SPEC §6.1):
 *  1. Item is falling (vy > 0).
 *  2. Item centre is within ±CATCH_TOLERANCE_Y of the tray top surface.
 *  3. Item centre is within the tray horizontal span (±TRAY_HALF_WIDTH).
 *
 * Perfect (SPEC §6.1): centre within ±PERFECT_ZONE_HALF of tray centre.
 */
export function detectCatch(item: ItemState, hero: HeroState): CatchResult {
  if (item.caught || item.landed || item.hitHero) return { caught: false, perfect: false };
  if (item.type === 'bomb') return { caught: false, perfect: false };

  const ty = trayY(hero.y);
  const withinVertical   = Math.abs(item.y - ty) <= CATCH_TOLERANCE_Y;
  const withinHorizontal = Math.abs(item.x - hero.x) <= TRAY_HALF_WIDTH;
  const falling = item.vy > 0;

  if (!falling || !withinVertical || !withinHorizontal) {
    return { caught: false, perfect: false };
  }

  const perfect = Math.abs(item.x - hero.x) <= PERFECT_ZONE_HALF;
  return { caught: true, perfect };
}

// ---------------------------------------------------------------------------
// Bomb detection (SPEC §6.3)
// ---------------------------------------------------------------------------

export interface BombTouchResult {
  touched: boolean;
  blasted: boolean;    // bomb reached the floor and hero is in blast radius
}

/**
 * Check whether a bomb hit the hero (touch or floor blast).
 *
 * Touch (SPEC §6.3): bomb body or tray contact — horizontal within
 *   ±BOMB_TOUCH_HALF_WIDTH + ITEM_HALF_SIZE, vertical from tray top to feet.
 *
 * Blast (SPEC §6.3): when bomb lands, hero within BOMB_BLAST_RADIUS.
 */
export function detectBomb(item: ItemState, hero: HeroState): BombTouchResult {
  if (item.type !== 'bomb' || item.caught || item.hitHero) {
    return { touched: false, blasted: false };
  }

  // Floor blast: item just landed.
  if (item.landed) {
    const dist = Math.abs(item.x - hero.x);
    return { touched: false, blasted: dist <= BOMB_BLAST_RADIUS };
  }

  // Touch detection.
  const withinH = Math.abs(item.x - hero.x) <= BOMB_TOUCH_HALF_WIDTH + ITEM_HALF_SIZE;
  const trayTop = trayY(hero.y);
  const withinV = item.y >= trayTop - ITEM_HALF_SIZE &&
                  item.y <= hero.y + ITEM_HALF_SIZE;

  if (withinH && withinV) {
    return { touched: true, blasted: false };
  }

  return { touched: false, blasted: false };
}

// Re-export for callers that want it without importing hero.ts.
export { trayY } from './hero.js';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** True if the item type is food (not a bomb). */
export function isFood(type: ItemType): boolean {
  return type !== 'bomb';
}

/**
 * Compute the maximum reachable horizontal distance for a given flight time.
 * SPEC §7.4.1: |target − heroX| ≤ runSpeed × (flightTime − windUp) + diveReach
 */
export function reachableDistance(flightTime: number): number {
  const RUN_SPEED  = 220;   // px/s (SPEC §5.1)
  const WIND_UP    = 0.25;  // s
  const DIVE_REACH = 100;   // px (400 × 0.25 s)
  return RUN_SPEED * Math.max(0, flightTime - WIND_UP) + DIVE_REACH;
}

/** Compute item y analytically at elapsed time t. */
export function itemYAt(item: Readonly<ItemState>, t: number): number {
  const tc = Math.min(t, item.flightTime);
  return item.startY + item.vy0 * tc + 0.5 * ITEM_GRAVITY * tc * tc;
}

/** Compute item x analytically at elapsed time t. */
export function itemXAt(item: Readonly<ItemState>, t: number): number {
  const tc = Math.min(t, item.flightTime);
  if (item.path === 'wavy') {
    const phase = (2 * Math.PI * WAVY_CYCLES * tc) / item.flightTime;
    return item.startX + item.vx * tc + WAVY_AMPLITUDE * Math.sin(phase);
  }
  return item.startX + item.vx * tc;
}
