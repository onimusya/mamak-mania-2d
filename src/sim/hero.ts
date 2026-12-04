/**
 * sim/hero.ts — hero (Ali) movement physics.
 * Pure TypeScript, no Phaser or DOM imports (AGENTS.md §8).
 * All numbers come from src/config/gameplay.ts.
 */

import type { HeroState, SimInput } from './types.js';
import {
  ARENA_WIDTH,
  FLOOR_Y,
  HERO_MAX_SPEED,
  HERO_ACCEL,
  HERO_DECEL,
  HERO_AIR_CONTROL,
  HERO_GRAVITY,
  HERO_JUMP_VY0,
  DIVE_LUNGE_TIME,
  DIVE_LUNGE_SPEED,
  DIVE_SLIDE_TIME,
  DIVE_GETUP_TIME,
  DIVE_COOLDOWN,
  SIM_DT,
} from '../config/gameplay.js';

/** Minimum and maximum x for hero centre (arena bounds with half-body margin). */
const HERO_MIN_X = 10;
const HERO_MAX_X = ARENA_WIDTH - 10;

/** Create the initial hero state at the arena centre. */
export function createHero(): HeroState {
  return {
    x: ARENA_WIDTH / 2,
    y: FLOOR_Y,
    vx: 0,
    vy: 0,
    facing: 1,
    motionState: 'ground',
    diveTimer: 0,
    slideTimer: 0,
    getupTimer: 0,
    diveCooldown: 0,
    prevJump: false,
    prevDive: false,
  };
}

/** Advance hero physics by one fixed timestep `dt`. Mutates `hero` in place. */
export function stepHero(hero: HeroState, input: SimInput, dt: number): void {
  // Tick cooldown regardless of state.
  if (hero.diveCooldown > 0) {
    hero.diveCooldown = Math.max(0, hero.diveCooldown - dt);
  }

  switch (hero.motionState) {
    case 'ground':
      stepGround(hero, input, dt);
      break;
    case 'air':
      stepAir(hero, input, dt);
      break;
    case 'dive':
      stepDive(hero, dt);
      break;
    case 'slide':
      stepSlide(hero, dt);
      break;
    case 'getup':
      stepGetup(hero, dt);
      break;
  }

  // Clamp to arena.
  hero.x = Math.max(HERO_MIN_X, Math.min(HERO_MAX_X, hero.x));

  // Store previous input for edge detection.
  hero.prevJump = input.jump;
  hero.prevDive = input.dive;
}

// ---------------------------------------------------------------------------
// Private per-state helpers
// ---------------------------------------------------------------------------

function stepGround(hero: HeroState, input: SimInput, dt: number): void {
  applyGroundHorizontal(hero, input, dt, 1.0);

  // Jump: rising edge of jump button.
  if (input.jump && !hero.prevJump) {
    hero.vy = HERO_JUMP_VY0;
    hero.motionState = 'air';
    return;
  }

  // Dive: rising edge of dive button, cooldown expired.
  if (input.dive && !hero.prevDive && hero.diveCooldown === 0) {
    hero.vx = DIVE_LUNGE_SPEED * hero.facing;
    hero.vy = 0;
    hero.diveTimer = DIVE_LUNGE_TIME;
    hero.diveCooldown = DIVE_COOLDOWN;
    hero.motionState = 'dive';
    return;
  }

  hero.y = FLOOR_Y;
}

function stepAir(hero: HeroState, input: SimInput, dt: number): void {
  // 80% air control.
  applyGroundHorizontal(hero, input, dt, HERO_AIR_CONTROL);

  // Apply gravity.
  hero.vy += HERO_GRAVITY * dt;
  hero.y += hero.vy * dt;

  // Land.
  if (hero.y >= FLOOR_Y) {
    hero.y = FLOOR_Y;
    hero.vy = 0;
    hero.motionState = 'ground';
  }
}

function stepDive(hero: HeroState, dt: number): void {
  hero.diveTimer -= dt;
  hero.x += hero.vx * dt;
  hero.y = FLOOR_Y;

  if (hero.diveTimer <= SIM_DT * 0.5) {
    hero.diveTimer = 0;
    // Transition to slide: set up deceleration.
    hero.slideTimer = DIVE_SLIDE_TIME;
    // vx carries over and decelerates to 0.
    hero.motionState = 'slide';
  }
}

function stepSlide(hero: HeroState, dt: number): void {
  hero.slideTimer -= dt;
  const frac = Math.max(0, hero.slideTimer / DIVE_SLIDE_TIME);
  // Decelerate linearly to 0 over slide duration.
  const startSpeed = DIVE_LUNGE_SPEED;
  hero.vx = startSpeed * hero.facing * frac;
  hero.x += hero.vx * dt;
  hero.y = FLOOR_Y;

  if (hero.slideTimer <= SIM_DT * 0.5) {
    hero.slideTimer = 0;
    hero.vx = 0;
    hero.getupTimer = DIVE_GETUP_TIME;
    hero.motionState = 'getup';
  }
}

function stepGetup(hero: HeroState, dt: number): void {
  hero.getupTimer -= dt;
  hero.y = FLOOR_Y;
  if (hero.getupTimer <= SIM_DT * 0.5) {
    hero.getupTimer = 0;
    hero.motionState = 'ground';
  }
}

/** Apply horizontal acceleration/deceleration based on input. */
function applyGroundHorizontal(
  hero: HeroState,
  input: SimInput,
  dt: number,
  controlFactor: number,
): void {
  const accel = HERO_ACCEL * controlFactor;
  const decel = HERO_DECEL * controlFactor;

  const moveRight = input.right && !input.left;
  const moveLeft  = input.left  && !input.right;

  if (moveRight) {
    hero.facing = 1;
    hero.vx = Math.min(hero.vx + accel * dt, HERO_MAX_SPEED);
  } else if (moveLeft) {
    hero.facing = -1;
    hero.vx = Math.max(hero.vx - accel * dt, -HERO_MAX_SPEED);
  } else {
    // Decelerate toward 0.
    if (hero.vx > 0) {
      hero.vx = Math.max(0, hero.vx - decel * dt);
    } else if (hero.vx < 0) {
      hero.vx = Math.min(0, hero.vx + decel * dt);
    }
  }

  hero.x += hero.vx * dt;
}

/** Compute the y coordinate of the tray's top surface given hero position. */
export function trayY(heroY: number): number {
  // Import inline to avoid circular deps (TRAY_Y_OFFSET is a pure constant).
  const TRAY_Y_OFFSET = 24;
  return heroY - TRAY_Y_OFFSET;
}
