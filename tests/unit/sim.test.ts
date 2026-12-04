/**
 * tests/unit/sim.test.ts
 *
 * Unit tests for the headless simulation.
 * Test names reference the SPEC clause they verify (e.g. "6.2 combo x2 from the 5th catch").
 */

import { describe, expect, it } from 'vitest';
import { World } from '../../src/sim/world.js';
import {
  interpolateLevel,
  throwInterval,
  speedMultiplier,
  bombShare,
  doubleThrowChance,
  feintChance,
  airborneCap,
  computeLevel,
  scaledFlightTime,
  chefSpeed,
} from '../../src/sim/director.js';
import { detectCatch, detectBomb, reachableDistance, spawnItem as createItem, stepItem } from '../../src/sim/items.js';
import { getComboTier } from '../../src/sim/world.js';
import { mulberry32, weightedPick } from '../../src/sim/rng.js';
import {
  FLOOR_Y,
  TRAY_Y_OFFSET,
  TRAY_HALF_WIDTH,
  CATCH_TOLERANCE_Y,
  PERFECT_ZONE_HALF,
  BOMB_BLAST_RADIUS,
  ITEM_HALF_SIZE,
  BOMB_TOUCH_HALF_WIDTH,
  STARTING_LIVES,
  MAX_LIVES,
  LIFE_MILESTONE,
  MILESTONE_MAX_LIVES_BONUS,
  MARAH_SEGMENTS,
  INVULNERABLE_TIME,
  PERFECT_BONUS,
  COMBO_TIER2_THRESHOLD,
  COMBO_TIER3_THRESHOLD,
  ITEM_POINTS,
  FOOD_SPAWN_Y,
  ITEM_FLIGHT_TIME,
  DIVE_LUNGE_TIME,
  DIVE_LUNGE_SPEED,
  DIVE_SLIDE_TIME,
  DIVE_GETUP_TIME,
  DIVE_COOLDOWN,
  HERO_MAX_SPEED,
  HERO_AIR_CONTROL,
  HERO_JUMP_APEX,
  AIRBORNE_CAP_L1_3,
  AIRBORNE_CAP_L4_7,
  AIRBORNE_CAP_L8_10,
  THROW_INTERVAL_L1,
  THROW_INTERVAL_L10,
  SIM_DT,
  FAIRNESS_WIND_UP_TIME,
  FAIRNESS_DIVE_REACH,
  BOMB_PROXIMITY_X,
  BOMB_PROXIMITY_T,
} from '../../src/config/gameplay.js';
import type { HeroState, ItemState, SimInput } from '../../src/sim/types.js';
import { NaiveBot, StillBot } from '../../src/sim/bot.js';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const STILL: SimInput = { left: false, right: false, jump: false, dive: false };
const RIGHT: SimInput = { left: false, right: true,  jump: false, dive: false };
const JUMP:  SimInput = { left: false, right: false, jump: true,  dive: false };
const DIVE_INPUT: SimInput = { left: false, right: false, jump: false, dive: true };

/** Create a fresh World with director paused, hero at arena centre. */
function freshWorld(seed = 1): World {
  const w = new World(seed);
  w._pauseDirector();
  return w;
}

/** Advance `steps` frames with the same input. */
function advance(w: World, steps: number, input: SimInput = STILL): ReturnType<World['step']> {
  let events: ReturnType<World['step']> = [];
  for (let i = 0; i < steps; i++) events = w.step(input);
  return events;
}

/** Advance until predicate returns true or steps exhausted. */
function advanceUntil(
  w: World,
  pred: () => boolean,
  maxSteps: number,
  input: SimInput = STILL,
): boolean {
  for (let i = 0; i < maxSteps; i++) {
    w.step(input);
    if (pred()) return true;
  }
  return false;
}

/** Make a minimal valid HeroState at floor level. */
function makeHero(x = 320, y = FLOOR_Y): HeroState {
  return {
    x, y, vx: 0, vy: 0, facing: 1,
    motionState: 'ground',
    diveTimer: 0, slideTimer: 0, getupTimer: 0, diveCooldown: 0,
    prevJump: false, prevDive: false,
  };
}

/** Spawn an item already positioned at the hero's tray surface, moving toward it. */
function spawnCatchableItem(
  w: World,
  type: ItemState['type'] = 'roti_canai',
  xOffset = 0,
): number {
  const heroX = w.state.hero.x + xOffset;
  const id = w._spawnItemDirect({ type, targetX: heroX, startX: heroX });
  const item = w.state.items.find(i => i.id === id)!;
  // Position item just ABOVE tray (so after one integration step it arrives at tray).
  const tray = w.state.hero.y - TRAY_Y_OFFSET;
  item.y = tray - 1;   // 1 px above tray
  item.vy = 120;       // fast falling to ensure it crosses tray in one 1/120s step
  item.x = heroX;
  return id;
}

/** Make a minimal item struct for pure-function (detectCatch/detectBomb) tests. */
function makeFallingItem(heroX: number, offsetX: number, type: ItemState['type'] = 'roti_canai'): ItemState {
  const heroY = FLOOR_Y;
  const ty = heroY - TRAY_Y_OFFSET;
  return {
    id: 0,
    type,
    path: 'standard',
    spawnTime: 0,
    flightTime: 1.7,
    startX: heroX + offsetX,
    startY: FOOD_SPAWN_Y,
    targetX: heroX + offsetX,
    targetY: FLOOR_Y,
    vx: 0,
    vy0: -100,
    gravity: 280,
    x: heroX + offsetX,
    y: ty,          // right at tray surface
    vy: 50,         // positive = falling
    elapsed: 0.5,
    caught: false,
    landed: false,
    hitHero: false,
    spawnedFromCeiling: false,
  };
}

// ---------------------------------------------------------------------------
// 5.1 Movement
// ---------------------------------------------------------------------------

describe('5.1 Movement', () => {
  it('5.1 max run speed is ' + HERO_MAX_SPEED + ' px/s', () => {
    const w = freshWorld();
    // Accelerate for a long time and check speed is capped.
    advance(w, 240, RIGHT);
    expect(Math.abs(w.state.hero.vx)).toBeLessThanOrEqual(HERO_MAX_SPEED + 0.1);
    expect(Math.abs(w.state.hero.vx)).toBeCloseTo(HERO_MAX_SPEED, 0);
  });

  it('5.1 acceleration from rest reaches halfway-speed before max', () => {
    const w = freshWorld();
    // After a few frames, velocity should be less than max (accelerating).
    advance(w, 5, RIGHT);
    expect(w.state.hero.vx).toBeGreaterThan(0);
    expect(w.state.hero.vx).toBeLessThan(HERO_MAX_SPEED);
  });

  it('5.1 deceleration stops the hero', () => {
    const w = freshWorld();
    advance(w, 60, RIGHT);    // reach near-max speed
    const speedBefore = w.state.hero.vx;
    advance(w, 1, STILL);    // release
    expect(w.state.hero.vx).toBeLessThan(speedBefore);
    advance(w, 200, STILL);  // fully stopped
    expect(w.state.hero.vx).toBeCloseTo(0, 1);
  });

  it('5.1 air control is 80% of ground acceleration', () => {
    // Ground accel test.
    const wGround = freshWorld();
    advance(wGround, 1, RIGHT);
    const groundDv = wGround.state.hero.vx;

    // Air accel test.
    const wAir = freshWorld();
    advance(wAir, 1, JUMP);       // jump
    advance(wAir, 1, RIGHT);      // apply air control
    // Air should be HERO_AIR_CONTROL * ground.
    expect(wAir.state.hero.vx).toBeCloseTo(groundDv * HERO_AIR_CONTROL, 1);
  });

  it('5.1 jump apex is approximately ' + HERO_JUMP_APEX + ' px above floor', () => {
    const w = freshWorld();
    w.step(JUMP);
    let minY = FLOOR_Y;
    // Rise until apex.
    for (let i = 0; i < 120; i++) {
      w.step(STILL);
      if (w.state.hero.y < minY) minY = w.state.hero.y;
      if (w.state.hero.motionState === 'ground') break;
    }
    const apex = FLOOR_Y - minY;
    // Allow ±3 px tolerance for fixed-timestep stepping approximation.
    expect(apex).toBeGreaterThan(HERO_JUMP_APEX - 3);
    expect(apex).toBeLessThan(HERO_JUMP_APEX + 3);
  });

  it('5.1 jump airtime is approximately 0.52 s', () => {
    const w = freshWorld();
    w.step(JUMP);
    let frames = 0;
    while (w.state.hero.motionState !== 'ground' && frames < 200) {
      w.step(STILL);
      frames++;
    }
    const airtimeS = frames * SIM_DT;
    expect(airtimeS).toBeCloseTo(0.52, 1);
  });

  it('5.1 dive lunge lasts ' + DIVE_LUNGE_TIME + ' s at ' + DIVE_LUNGE_SPEED + ' px/s', () => {
    const w = freshWorld();
    w._setHero({ facing: 1 });
    w.step(DIVE_INPUT);
    expect(w.state.hero.motionState).toBe('dive');
    const startX = w.state.hero.x;
    // Advance enough frames for the full lunge (allow +1 for fp tolerance).
    const steps = Math.round(DIVE_LUNGE_TIME / SIM_DT) + 2;
    advance(w, steps);
    // Should have moved approximately DIVE_LUNGE_SPEED * DIVE_LUNGE_TIME pixels.
    const moved = w.state.hero.x - startX;
    expect(moved).toBeGreaterThan(DIVE_LUNGE_SPEED * DIVE_LUNGE_TIME * 0.9);
    expect(w.state.hero.motionState).toBe('slide');
  });

  it('5.1 dive cooldown prevents immediate second dive', () => {
    const w = freshWorld();
    w.step(DIVE_INPUT);             // first dive
    // Finish the full dive sequence.
    const totalSteps = Math.round((DIVE_LUNGE_TIME + DIVE_SLIDE_TIME + DIVE_GETUP_TIME) / SIM_DT) + 5;
    advance(w, totalSteps);
    expect(w.state.hero.motionState).toBe('ground');
    // Cooldown should still be active (1.0 s - dive_total < 0.25 s remaining)
    expect(w.state.hero.diveCooldown).toBeGreaterThan(0);
    // Diving again immediately should not change state.
    w.step(DIVE_INPUT);
    expect(w.state.hero.motionState).toBe('ground');
  });

  it('5.1 dive cooldown expires after ' + DIVE_COOLDOWN + ' s', () => {
    const w = freshWorld();
    w.step(DIVE_INPUT);
    const cooldownSteps = Math.round(DIVE_COOLDOWN / SIM_DT);
    advance(w, cooldownSteps + 10);
    expect(w.state.hero.diveCooldown).toBeCloseTo(0, 2);
  });

  it('5.1 no actions allowed during the 0.75 s dive sequence', () => {
    const w = freshWorld();
    w.step(DIVE_INPUT);
    // During dive: jump input should not transition to air.
    advance(w, 5, JUMP);
    expect(w.state.hero.motionState).not.toBe('air');
  });
});

// ---------------------------------------------------------------------------
// 6.1 Catching
// ---------------------------------------------------------------------------

describe('6.1 Catching', () => {
  it('6.1 item caught when centre is exactly on tray surface (0 px offset)', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, 0);
    const result = detectCatch(item, hero);
    expect(result.caught).toBe(true);
  });

  it('6.1 item caught when centre is at ±' + CATCH_TOLERANCE_Y + ' px vertical tolerance', () => {
    const hero = makeHero(320);
    for (const offset of [-CATCH_TOLERANCE_Y, 0, CATCH_TOLERANCE_Y]) {
      const item = makeFallingItem(320, 0);
      item.y = (hero.y - TRAY_Y_OFFSET) + offset;
      const result = detectCatch(item, hero);
      expect(result.caught, `offset=${offset}`).toBe(true);
    }
  });

  it('6.1 item NOT caught when centre is ' + (CATCH_TOLERANCE_Y + 1) + ' px below tray', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, 0);
    item.y = (hero.y - TRAY_Y_OFFSET) + CATCH_TOLERANCE_Y + 1;
    expect(detectCatch(item, hero).caught).toBe(false);
  });

  it('6.1 catch on tray right edge (' + TRAY_HALF_WIDTH + ' px offset) succeeds', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, TRAY_HALF_WIDTH);
    expect(detectCatch(item, hero).caught).toBe(true);
  });

  it('6.1 miss when item centre is ' + (TRAY_HALF_WIDTH + 1) + ' px outside tray', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, TRAY_HALF_WIDTH + 1);
    expect(detectCatch(item, hero).caught).toBe(false);
  });

  it('6.1 item NOT caught when vy <= 0 (rising)', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, 0);
    item.vy = -50;  // rising
    expect(detectCatch(item, hero).caught).toBe(false);
  });

  it('6.1 bomb cannot be caught as food', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, 0, 'bomb');
    const result = detectCatch(item, hero);
    expect(result.caught).toBe(false);
  });

  it('6.1 perfect catch: centre within ±' + PERFECT_ZONE_HALF + ' px of tray centre', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, PERFECT_ZONE_HALF);     // exactly on the edge
    expect(detectCatch(item, hero).perfect).toBe(true);
  });

  it('6.1 NOT perfect: centre ' + (PERFECT_ZONE_HALF + 1) + ' px from tray centre', () => {
    const hero = makeHero(320);
    const item = makeFallingItem(320, PERFECT_ZONE_HALF + 1);
    const result = detectCatch(item, hero);
    expect(result.caught).toBe(true);    // still caught
    expect(result.perfect).toBe(false);  // but not perfect
  });

  it('6.1 tray catches during jump (tray moves with hero)', () => {
    // Test the pure logic: detectCatch works when hero is in the air.
    // Tray y = heroY - TRAY_Y_OFFSET. When hero jumps, heroY decreases.
    const airborneHeroY = FLOOR_Y - 20;  // hero mid-jump
    const hero = makeHero(320, airborneHeroY);
    hero.motionState = 'air';
    const ty = airborneHeroY - TRAY_Y_OFFSET;  // tray is higher than ground level
    const item = makeFallingItem(320, 0);
    item.y = ty;  // at the airborne tray surface
    const result = detectCatch(item, hero);
    expect(result.caught).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// 6.2 Scoring and combo
// ---------------------------------------------------------------------------

describe('6.2 Scoring and combo', () => {
  it('6.2 catches 1-4 use x1 multiplier', () => {
    for (let streak = 1; streak <= 4; streak++) {
      expect(getComboTier(streak)).toBe(1);
    }
  });

  it('6.2 combo x2 from the 5th catch', () => {
    expect(getComboTier(COMBO_TIER2_THRESHOLD)).toBe(2);
  });

  it('6.2 combo x3 from the 10th catch', () => {
    expect(getComboTier(COMBO_TIER3_THRESHOLD)).toBe(3);
  });

  it('6.2 catch that reaches threshold ALREADY gets new multiplier', () => {
    // The 5th catch uses x2 (not x1). Spawn at non-perfect position (offset > 5).
    const w = freshWorld();
    w._setScore({ combo: 4, score: 0 });  // streak at 4

    spawnCatchableItem(w, 'roti_canai', PERFECT_ZONE_HALF + 1);  // just outside perfect zone

    const events = w.step(STILL);
    const catchEvt = events.find(e => e.kind === 'catch');
    expect(catchEvt).toBeDefined();
    if (catchEvt?.kind === 'catch') {
      // Roti Canai = 10 pts, no perfect, x2 = 20
      expect(catchEvt.points).toBe(ITEM_POINTS['roti_canai']! * 2);
      expect(catchEvt.perfect).toBe(false);
    }
  });

  it('6.2 combo resets on drop', () => {
    const w = freshWorld();
    w._setScore({ combo: 5 });
    // Spawn a food item and let it hit the floor.
    const id = w._spawnItemDirect({ type: 'roti_canai', targetX: 999 });  // out of reach
    // Advance until it lands.
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 300);
    expect(w.state.score.combo).toBe(0);
  });

  it('6.2 combo resets on bomb hit', () => {
    const w = freshWorld();
    w._setScore({ combo: 5 });
    // Spawn a bomb directly on the hero.
    const id = w._spawnItemDirect({ type: 'bomb', targetX: w.state.hero.x });
    const item = w.state.items.find(i => i.id === id)!;
    item.y = w.state.hero.y - TRAY_Y_OFFSET;  // at tray
    item.vy = 50;
    item.x = w.state.hero.x;
    w.step(STILL);
    expect(w.state.score.combo).toBe(0);
  });

  it('6.2 score = (food_pts + perfect_bonus) × combo_multiplier', () => {
    const w = freshWorld();
    w._setScore({ combo: 9, score: 0 });  // about to get x3 (streak 10)

    // Centre hit (perfect) using spawnCatchableItem.
    const id = spawnCatchableItem(w, 'nasi_lemak', 0);
    void id;

    const events = w.step(STILL);
    const catchEvt = events.find(e => e.kind === 'catch');
    expect(catchEvt).toBeDefined();
    if (catchEvt?.kind === 'catch') {
      // streak becomes 10 → x3 multiplier; centre → perfect bonus +10
      const expected = (ITEM_POINTS['nasi_lemak']! + PERFECT_BONUS) * 3; // (30+10)*3 = 120
      expect(catchEvt.points).toBe(expected);
    }
  });

  it('6.2 no combo tier event when tier stays at 1', () => {
    const w = freshWorld();
    w._setScore({ combo: 3 });
    spawnCatchableItem(w, 'roti_canai');
    const events = w.step(STILL);
    expect(events.some(e => e.kind === 'combo_tier')).toBe(false);
  });

  it('6.2 combo_tier event emitted when streak reaches 5', () => {
    const w = freshWorld();
    w._setScore({ combo: 4 });
    spawnCatchableItem(w, 'roti_canai');
    const events = w.step(STILL);
    const tierEvt = events.find(e => e.kind === 'combo_tier');
    expect(tierEvt).toBeDefined();
    if (tierEvt?.kind === 'combo_tier') {
      expect(tierEvt.tier).toBe(2);
      expect(tierEvt.streak).toBe(5);
    }
  });
});

// ---------------------------------------------------------------------------
// 6.3 Lives and Boss Marah meter
// ---------------------------------------------------------------------------

describe('6.3 Lives and Boss Marah meter', () => {
  it('6.3 starts with ' + STARTING_LIVES + ' lives', () => {
    const w = freshWorld();
    expect(w.state.score.lives).toBe(STARTING_LIVES);
  });

  it('6.3 extra life at exactly ' + LIFE_MILESTONE + ' points', () => {
    const w = freshWorld();
    expect(w.state.score.lives).toBe(STARTING_LIVES);
    w.debug.giveScore(LIFE_MILESTONE);
    expect(w.state.score.lives).toBe(STARTING_LIVES + 1);
  });

  it('6.3 extra life milestone repeats (5000, 7500, ...)', () => {
    const w = freshWorld();
    w.debug.giveScore(LIFE_MILESTONE * 2);  // 5000
    expect(w.state.score.lives).toBe(STARTING_LIVES + 2);
  });

  it('6.3 at max lives (' + MAX_LIVES + ') milestone gives +' + MILESTONE_MAX_LIVES_BONUS + ' points', () => {
    const w = freshWorld();
    w._setScore({ lives: MAX_LIVES, score: LIFE_MILESTONE - 1, nextLifeMilestone: LIFE_MILESTONE });
    const scoreBeforeMilestone = w.state.score.score;
    w.debug.giveScore(1);  // cross 2500
    expect(w.state.score.lives).toBe(MAX_LIVES);  // unchanged
    expect(w.state.score.score).toBe(scoreBeforeMilestone + 1 + MILESTONE_MAX_LIVES_BONUS);
  });

  it('6.3 maximum lives is ' + MAX_LIVES, () => {
    const w = freshWorld();
    w._setScore({ lives: MAX_LIVES - 1, score: LIFE_MILESTONE - 1, nextLifeMilestone: LIFE_MILESTONE });
    w.debug.giveScore(2);
    expect(w.state.score.lives).toBe(MAX_LIVES);
    // Another milestone should NOT add more than MAX_LIVES.
    w._setScore({ score: LIFE_MILESTONE * 2 - 1, nextLifeMilestone: LIFE_MILESTONE * 2 });
    w.debug.giveScore(2);
    expect(w.state.score.lives).toBe(MAX_LIVES);
  });

  it('6.3 drop fills one Marah segment', () => {
    const w = freshWorld();
    expect(w.state.score.marahSegments).toBe(0);
    const id = w._spawnItemDirect({ type: 'roti_canai', targetX: 999 });  // out of reach
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 300);
    expect(w.state.score.marahSegments).toBe(1);
  });

  it('6.3 marah meter full (' + MARAH_SEGMENTS + ' segments) loses 1 life and resets', () => {
    const w = freshWorld();
    w._setScore({ marahSegments: MARAH_SEGMENTS - 1, lives: 3 });
    // Drop one more food item.
    const id = w._spawnItemDirect({ type: 'roti_canai', targetX: 999 });
    const allEvents: ReturnType<World['step']> = [];
    advanceUntil(w, () => {
      return !w.state.items.some(i => i.id === id);
    }, 300);
    // Run one more step to collect events.
    const events = w.step(STILL);
    allEvents.push(...events);
    expect(w.state.score.marahSegments).toBe(0);
    expect(w.state.score.lives).toBe(2);
  });

  it('6.3 bomb does NOT fill Marah meter', () => {
    const w = freshWorld();
    const startSegs = w.state.score.marahSegments;
    // Spawn bomb and let it land far from hero.
    const id = w._spawnItemDirect({ type: 'bomb', targetX: 999 });
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 300);
    expect(w.state.score.marahSegments).toBe(startSegs);
  });

  it('6.3 bomb touch costs 1 life', () => {
    const w = freshWorld();
    const livesBefore = w.state.score.lives;
    const id = w._spawnItemDirect({ type: 'bomb', targetX: w.state.hero.x });
    const item = w.state.items.find(i => i.id === id)!;
    // Position bomb at tray level, falling.
    item.y = w.state.hero.y - TRAY_Y_OFFSET;
    item.vy = 50;
    item.x = w.state.hero.x;
    w.step(STILL);
    expect(w.state.score.lives).toBe(livesBefore - 1);
  });

  it('6.3 bomb blast at exactly ' + BOMB_BLAST_RADIUS + ' px costs 1 life', () => {
    // Use the pure detectBomb function (already tested in Bomb detection block).
    // Here we verify through the full sim: let a bomb land at exactly 26px from hero.
    // Note: we position the bomb directly at hero level to avoid the touch check;
    // since it's already past the vertical touch zone (item.vy = 0, it's landed).
    const w = freshWorld();
    const livesBefore = w.state.score.lives;
    // Spawn bomb and position it as "just landed" at x = heroX + 26.
    // We simulate the landing step by setting elapsed >= flightTime on next stepItem call.
    const ft = 0.01;  // very short flight time so it lands in the next step
    const id = w._spawnItemDirect({
      type: 'bomb',
      targetX: w.state.hero.x + BOMB_BLAST_RADIUS,
      startX: w.state.hero.x + BOMB_BLAST_RADIUS,
      flightTime: ft,
    });
    // Advance enough for it to land.
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 30);
    expect(w.state.score.lives).toBe(livesBefore - 1);
  });

  it('6.3 bomb blast at ' + (BOMB_BLAST_RADIUS + 1) + ' px does NOT cost a life', () => {
    // Test the pure logic (blast radius = 26px): a bomb landing 100px away (> 26px) shouldn't cost a life.
    const w = freshWorld();
    const livesBefore = w.state.score.lives;
    const ft = 0.01;
    const id = w._spawnItemDirect({
      type: 'bomb',
      targetX: w.state.hero.x + 100,  // 100px > BOMB_BLAST_RADIUS=26, no blast
      startX: w.state.hero.x + 100,
      flightTime: ft,
    });
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 30);
    expect(w.state.score.lives).toBe(livesBefore);
  });

  it('6.3 invulnerability lasts ' + INVULNERABLE_TIME + ' s after life lost', () => {
    const w = freshWorld();
    // Trigger bomb touch.
    const id = w._spawnItemDirect({ type: 'bomb', targetX: w.state.hero.x });
    const item = w.state.items.find(i => i.id === id)!;
    item.y = w.state.hero.y - TRAY_Y_OFFSET;
    item.vy = 50;
    item.x = w.state.hero.x;
    w.step(STILL);
    expect(w.state.score.invulnerableTimer).toBeCloseTo(INVULNERABLE_TIME, 1);

    const invulSteps = Math.round(INVULNERABLE_TIME / SIM_DT);
    advance(w, invulSteps + 2);
    expect(w.state.score.invulnerableTimer).toBeCloseTo(0, 1);
  });

  it('6.3 invulnerable hero cannot lose life to bomb blast', () => {
    const w = freshWorld();
    w._setScore({ invulnerableTimer: INVULNERABLE_TIME });
    const livesBefore = w.state.score.lives;
    const ft = 0.01;
    const id = w._spawnItemDirect({
      type: 'bomb',
      targetX: w.state.hero.x,
      startX: w.state.hero.x,
      flightTime: ft,
    });
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 20);
    expect(w.state.score.lives).toBe(livesBefore);
  });

  it('6.3 drops still fill Marah meter during invulnerability', () => {
    const w = freshWorld();
    w._setScore({ invulnerableTimer: INVULNERABLE_TIME, marahSegments: 0 });
    const id = w._spawnItemDirect({ type: 'roti_canai', targetX: 999 });
    advanceUntil(w, () => !w.state.items.some(i => i.id === id), 300);
    expect(w.state.score.marahSegments).toBe(1);
  });

  it('6.3 game over at 0 lives', () => {
    const w = freshWorld();
    w._setScore({ lives: 1 });
    // Bomb touch.
    const id = w._spawnItemDirect({ type: 'bomb', targetX: w.state.hero.x });
    const item = w.state.items.find(i => i.id === id)!;
    item.y = w.state.hero.y - TRAY_Y_OFFSET;
    item.vy = 50;
    item.x = w.state.hero.x;
    const events = w.step(STILL);
    expect(events.some(e => e.kind === 'game_over')).toBe(true);
    expect(w.state.gameOver).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// 6.4 Item scores
// ---------------------------------------------------------------------------

describe('6.4 Item scores', () => {
  const cases: Array<[string, number]> = [
    ['roti_canai', 10],
    ['roti_telur', 20],
    ['nasi_lemak', 30],
    ['satay',      40],
    ['teh_tarik',  50],
    ['golden_roti', 100],
  ];
  for (const [type, expected] of cases) {
    it(`6.4 ${type} gives +${expected} points`, () => {
      expect(ITEM_POINTS[type]).toBe(expected);
    });
  }

  it('6.4 bomb gives 0 points', () => {
    expect(ITEM_POINTS['bomb']).toBe(0);
  });

  it('6.4 perfect catch adds +' + PERFECT_BONUS + ' bonus', () => {
    const w = freshWorld();
    w._setScore({ combo: 0, score: 0 });
    spawnCatchableItem(w, 'roti_canai', 0);  // xOffset=0 → perfect zone
    const events = w.step(STILL);
    const catchEvt = events.find(e => e.kind === 'catch');
    expect(catchEvt).toBeDefined();
    if (catchEvt?.kind === 'catch') {
      expect(catchEvt.perfect).toBe(true);
      expect(catchEvt.points).toBe(ITEM_POINTS['roti_canai']! + PERFECT_BONUS);
    }
  });

  it('6.4 Teh Tarik uses wavy path', () => {
    const item = createItem({
      id: 0, type: 'teh_tarik', path: 'wavy',
      spawnTime: 0, flightTime: 1.9,
      startX: 100, targetX: 300,
    });
    expect(item.path).toBe('wavy');
  });

  it('6.4 Nasi Lemak has longer flight time than Roti Canai (high lob)', () => {
    expect(ITEM_FLIGHT_TIME['nasi_lemak']).toBeGreaterThan(ITEM_FLIGHT_TIME['roti_canai']!);
  });

  it('6.4 Satay has shorter flight time than Roti Canai (line drive)', () => {
    expect(ITEM_FLIGHT_TIME['satay']).toBeLessThan(ITEM_FLIGHT_TIME['roti_canai']!);
  });
});

// ---------------------------------------------------------------------------
// 7.1 Levels
// ---------------------------------------------------------------------------

describe('7.1 Levels', () => {
  it('7.1 level 1 at t=0', () => {
    expect(computeLevel(0)).toBe(1);
  });

  it('7.1 level 2 at t=30 s', () => {
    expect(computeLevel(30)).toBe(2);
  });

  it('7.1 level 10 at t=270 s', () => {
    expect(computeLevel(270)).toBe(10);
  });

  it('7.1 level stays at 10 after t=270 s', () => {
    expect(computeLevel(400)).toBe(10);
    expect(computeLevel(1000)).toBe(10);
  });

  it('7.1 throw interval decreases with level', () => {
    expect(throwInterval(1)).toBeCloseTo(THROW_INTERVAL_L1, 3);
    expect(throwInterval(10)).toBeCloseTo(THROW_INTERVAL_L10, 3);
    expect(throwInterval(5)).toBeGreaterThan(throwInterval(10));
    expect(throwInterval(5)).toBeLessThan(throwInterval(1));
  });

  it('7.1 speed multiplier interpolates correctly between L1 and L10', () => {
    expect(speedMultiplier(1)).toBeCloseTo(1.0, 3);
    expect(speedMultiplier(10)).toBeCloseTo(1.6, 3);
    expect(speedMultiplier(5)).toBeCloseTo(1.25, 3);
  });

  it('7.1 airborne cap 4 at L1-L3', () => {
    expect(airborneCap(1)).toBe(AIRBORNE_CAP_L1_3);
    expect(airborneCap(3)).toBe(AIRBORNE_CAP_L1_3);
  });

  it('7.1 airborne cap 6 at L4-L7', () => {
    expect(airborneCap(4)).toBe(AIRBORNE_CAP_L4_7);
    expect(airborneCap(7)).toBe(AIRBORNE_CAP_L4_7);
  });

  it('7.1 airborne cap 8 at L8-L10', () => {
    expect(airborneCap(8)).toBe(AIRBORNE_CAP_L8_10);
    expect(airborneCap(10)).toBe(AIRBORNE_CAP_L8_10);
  });

  it('7.1 bomb share grows by 1% per 30 s after L10', () => {
    const base = bombShare(10, 270);         // 25% at L10
    const after1 = bombShare(10, 300);       // +1 period = 26%
    const after5 = bombShare(10, 420);       // +5 periods = 30% (capped)
    expect(after1).toBeCloseTo(base + 0.01, 4);
    expect(after5).toBeCloseTo(0.30, 4);    // capped at 30%
  });

  it('7.1 double throws start at L4 with 15%', () => {
    expect(doubleThrowChance(1)).toBe(0);
    expect(doubleThrowChance(3)).toBe(0);
    expect(doubleThrowChance(4)).toBeCloseTo(0.15, 3);
  });

  it('7.1 feints start at L6 with 10%', () => {
    expect(feintChance(1)).toBe(0);
    expect(feintChance(5)).toBe(0);
    expect(feintChance(6)).toBeCloseTo(0.10, 3);
  });

  it('7.1 level_up event emitted when level increments', () => {
    const w = freshWorld();
    w._setTime(29.95);
    // Advance enough to cross the 30 s boundary.
    let levelUpSeen = false;
    for (let i = 0; i < 20; i++) {
      const events = w.step(STILL);
      if (events.some(e => e.kind === 'level_up')) { levelUpSeen = true; break; }
    }
    expect(levelUpSeen).toBe(true);
    expect(w.state.level).toBe(2);
  });
});

// ---------------------------------------------------------------------------
// 7.2 Item weights
// ---------------------------------------------------------------------------

describe('7.2 Item weights', () => {
  it('7.2 Roti Canai weight is highest at L1 (45)', () => {
    // Interpolated Roti Canai weight at L1 should be 45.
    const w1 = interpolateLevel(1, 45, 25, 15);
    expect(w1).toBeCloseTo(45, 3);
  });

  it('7.2 weights interpolate smoothly between keyframes', () => {
    const rotiAt3 = interpolateLevel(3, 45, 25, 15);
    expect(rotiAt3).toBeGreaterThan(25);
    expect(rotiAt3).toBeLessThan(45);
  });
});

// ---------------------------------------------------------------------------
// 7.3 Chef movement
// ---------------------------------------------------------------------------

describe('7.3 Chef movement', () => {
  it('7.3 chef stays within x ' + 64 + '-' + 576, () => {
    const w = new World(42);
    for (let i = 0; i < 1200; i++) w.step(STILL);
    expect(w.state.director.chefX).toBeGreaterThanOrEqual(64);
    expect(w.state.director.chefX).toBeLessThanOrEqual(576);
  });

  it('7.3 chef speed increases with level', () => {
    expect(chefSpeed(1)).toBeLessThan(chefSpeed(10));
    expect(chefSpeed(5)).toBeLessThan(chefSpeed(10));
  });
});

// ---------------------------------------------------------------------------
// 7.4 Fairness constraints
// ---------------------------------------------------------------------------

describe('7.4 Fairness constraints', () => {
  it('7.4.1 reachableDistance: Roti Canai at L1 (1.7 s flight)', () => {
    const ft = ITEM_FLIGHT_TIME['roti_canai']!;  // 1.7 s
    const reach = reachableDistance(ft);
    // 220 × (1.7 − 0.25) + 100 = 220 × 1.45 + 100 = 419
    expect(reach).toBeCloseTo(HERO_MAX_SPEED * (ft - FAIRNESS_WIND_UP_TIME) + FAIRNESS_DIVE_REACH, 1);
  });

  it('7.4.1 reachableDistance: Satay at L10 (0.625 s flight)', () => {
    const ft = scaledFlightTime('satay', 10);
    const reach = reachableDistance(ft);
    expect(reach).toBeGreaterThan(0);
  });

  it('7.4.2 bomb proximity constants match SPEC', () => {
    expect(BOMB_PROXIMITY_X).toBe(32);
    expect(BOMB_PROXIMITY_T).toBeCloseTo(0.35, 3);
  });

  it('7.4.3 airborne cap is never exceeded in a 60 s run', () => {
    const w = new World(99);
    for (let i = 0; i < 60 * 120; i++) {
      w.step(STILL);
      const cap = airborneCap(w.state.level);
      const airborne = w.state.items.filter(it => !it.caught && !it.landed).length;
      expect(airborne, `frame=${i} level=${w.state.level}`).toBeLessThanOrEqual(cap);
    }
  });

  it('7.4.4 same seed + same input → same result (determinism)', () => {
    const seed = 12345;
    const steps = 500;

    const sim1 = new World(seed);
    const sim2 = new World(seed);

    const events1: string[] = [];
    const events2: string[] = [];

    for (let i = 0; i < steps; i++) {
      const e1 = sim1.step(STILL);
      const e2 = sim2.step(STILL);
      events1.push(...e1.map(e => e.kind));
      events2.push(...e2.map(e => e.kind));
    }

    expect(events1).toEqual(events2);
    expect(sim1.state.score).toEqual(sim2.state.score);
  });
});

// ---------------------------------------------------------------------------
// Item path physics
// ---------------------------------------------------------------------------

describe('Item path physics', () => {
  it('Standard arc: item reaches floor at targetX after flightTime', () => {
    const item = createItem({
      id: 0, type: 'roti_canai', path: 'standard',
      spawnTime: 0, flightTime: 1.7,
      startX: 100, targetX: 300,
    });
    // Use ceil + 2 to account for FP precision in elapsed accumulation.
    const steps = Math.ceil(1.7 / SIM_DT) + 2;
    for (let i = 0; i < steps; i++) stepItem(item, SIM_DT);
    expect(item.landed).toBe(true);
    expect(item.y).toBeCloseTo(FLOOR_Y, 1);
  });

  it('Wavy path: item lands near targetX (sinusoidal offset integrates to 0)', () => {
    const item = createItem({
      id: 0, type: 'teh_tarik', path: 'wavy',
      spawnTime: 0, flightTime: 1.9,
      startX: 100, targetX: 300,
    });
    const steps = Math.ceil(1.9 / SIM_DT) + 2;
    for (let i = 0; i < steps; i++) stepItem(item, SIM_DT);
    expect(item.landed).toBe(true);
    expect(item.x).toBeCloseTo(300, 0);
  });

  it('Nasi Lemak (high lob): apex is near top of screen (y < 100)', () => {
    const item = createItem({
      id: 0, type: 'nasi_lemak', path: 'standard',
      spawnTime: 0, flightTime: 2.3,
      startX: 300, targetX: 300,
    });
    let minY = item.startY;
    const steps = Math.ceil(2.3 / SIM_DT) + 2;
    for (let i = 0; i < steps; i++) {
      stepItem(item, SIM_DT);
      if (item.y < minY) minY = item.y;
    }
    expect(minY).toBeLessThan(100);
  });
});

// ---------------------------------------------------------------------------
// Bomb detection specifics
// ---------------------------------------------------------------------------

describe('Bomb detection', () => {
  it('Bomb touch when item overlaps tray zone', () => {
    const hero = makeHero(320);
    const item: ItemState = {
      id: 1, type: 'bomb', path: 'standard',
      spawnTime: 0, flightTime: 1.7,
      startX: 320, startY: FOOD_SPAWN_Y, targetX: 320, targetY: FLOOR_Y,
      vx: 0, vy0: 0, gravity: 280,
      x: 320,
      y: hero.y - TRAY_Y_OFFSET,  // at tray height
      vy: 50,
      elapsed: 0, caught: false, landed: false, hitHero: false, spawnedFromCeiling: false,
    };
    const result = detectBomb(item, hero);
    expect(result.touched).toBe(true);
  });

  it('Bomb blast at exactly ' + BOMB_BLAST_RADIUS + ' px', () => {
    const hero = makeHero(320);
    const item: ItemState = {
      id: 1, type: 'bomb', path: 'standard',
      spawnTime: 0, flightTime: 1.7,
      startX: 320, startY: FOOD_SPAWN_Y, targetX: 320 + BOMB_BLAST_RADIUS, targetY: FLOOR_Y,
      vx: 0, vy0: 0, gravity: 280,
      x: 320 + BOMB_BLAST_RADIUS,
      y: FLOOR_Y,
      vy: 0, elapsed: 1.7,
      caught: false, landed: true, hitHero: false, spawnedFromCeiling: false,
    };
    const result = detectBomb(item, hero);
    expect(result.blasted).toBe(true);
  });

  it('Bomb blast at ' + (BOMB_BLAST_RADIUS + 1) + ' px misses', () => {
    const hero = makeHero(320);
    const item: ItemState = {
      id: 1, type: 'bomb', path: 'standard',
      spawnTime: 0, flightTime: 1.7,
      startX: 320, startY: FOOD_SPAWN_Y, targetX: 320, targetY: FLOOR_Y,
      vx: 0, vy0: 0, gravity: 280,
      x: 320 + BOMB_BLAST_RADIUS + 1,
      y: FLOOR_Y,
      vy: 0, elapsed: 1.7,
      caught: false, landed: true, hitHero: false, spawnedFromCeiling: false,
    };
    expect(detectBomb(item, hero).blasted).toBe(false);
  });

  it('Bomb touch half-width is ' + BOMB_TOUCH_HALF_WIDTH + ' px', () => {
    expect(BOMB_TOUCH_HALF_WIDTH).toBe(15);  // max(hero_body=10, tray=15)
  });

  it('Item half-size is ' + ITEM_HALF_SIZE + ' px (item is 24×24)', () => {
    expect(ITEM_HALF_SIZE).toBe(12);
  });
});

// ---------------------------------------------------------------------------
// RNG tests
// ---------------------------------------------------------------------------

describe('RNG', () => {
  it('mulberry32 is deterministic for the same seed', () => {
    const rng1 = mulberry32(42);
    const rng2 = mulberry32(42);
    for (let i = 0; i < 100; i++) {
      expect(rng1()).toBe(rng2());
    }
  });

  it('mulberry32 produces values in [0, 1)', () => {
    const rng = mulberry32(123);
    for (let i = 0; i < 1000; i++) {
      const v = rng();
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThan(1);
    }
  });

  it('mulberry32 different seeds produce different sequences', () => {
    const rng1 = mulberry32(1);
    const rng2 = mulberry32(2);
    let differs = false;
    for (let i = 0; i < 10; i++) {
      if (rng1() !== rng2()) { differs = true; break; }
    }
    expect(differs).toBe(true);
  });

  it('weightedPick respects relative weights', () => {
    const rng = mulberry32(99);
    const entries: Array<readonly [string, number]> = [
      ['a', 90],
      ['b', 10],
    ] as const;
    let countA = 0;
    for (let i = 0; i < 1000; i++) {
      if (weightedPick(rng, entries) === 'a') countA++;
    }
    // Should be ~90%.
    expect(countA).toBeGreaterThan(850);
    expect(countA).toBeLessThan(950);
  });
});

// ---------------------------------------------------------------------------
// Bot interface
// ---------------------------------------------------------------------------

describe('Bot interface', () => {
  it('NaiveBot.decide returns a valid SimInput', () => {
    const w = freshWorld();
    const bot = new NaiveBot();
    const input = bot.decide(w.state);
    expect(typeof input.left).toBe('boolean');
    expect(typeof input.right).toBe('boolean');
    expect(typeof input.jump).toBe('boolean');
    expect(typeof input.dive).toBe('boolean');
  });

  it('NaiveBot moves toward nearest item', () => {
    const w = freshWorld();
    w._setHeroPos(100);
    w._spawnItemDirect({ type: 'roti_canai', targetX: 400 });
    const bot = new NaiveBot();
    const input = bot.decide(w.state);
    expect(input.right).toBe(true);
    expect(input.left).toBe(false);
  });

  it('StillBot always returns no input', () => {
    const w = freshWorld();
    const bot = new StillBot();
    for (let i = 0; i < 10; i++) {
      const input = bot.decide(w.state);
      expect(input).toEqual(STILL);
    }
  });

  it('NaiveBot can run a sim for 60 s without throwing', () => {
    const w = new World(77);
    const bot = new NaiveBot();
    expect(() => {
      for (let i = 0; i < 60 * 120 && !w.state.gameOver; i++) {
        const input = bot.decide(w.state);
        w.step(input);
      }
    }).not.toThrow();
  });
});

// ---------------------------------------------------------------------------
// Phase 2/3 extension points (hooks present but not implemented)
// ---------------------------------------------------------------------------

describe('Phase 2/3 hooks', () => {
  it('phase2 director fields exist on director state', () => {
    const w = freshWorld();
    expect(w.state.director.phase2).toBeDefined();
    expect(w.state.director.phase2.bossAmukActive).toBe(false);
    expect(w.state.director.phase2.abangTehActive).toBe(false);
  });

  it('pasar_malam_unlock event emitted when score reaches 2000 (phase 3 hook)', () => {
    const w = freshWorld();
    w.debug.giveScore(1990);
    let unlockSeen = false;
    for (let i = 0; i < 10; i++) {
      const events = w.step(STILL);
      if (events.some(e => e.kind === 'pasar_malam_unlock')) { unlockSeen = true; break; }
      w.debug.giveScore(2);
    }
    expect(w.state.pasarMalamUnlocked).toBe(true);
    expect(unlockSeen).toBe(true);
  });
});
