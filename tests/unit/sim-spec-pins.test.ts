/**
 * tests/unit/sim-spec-pins.test.ts
 *
 * Spec pins: every number here is a LITERAL copied from docs/SPEC.md. Nothing in
 * this file imports a tunable from src/config/gameplay.ts, so changing a value
 * in the config or a rule in the sim makes a test fail. The tests drive the real
 * sim (World, detectCatch, detectBomb, director functions) and compare with the
 * hardcoded SPEC numbers. A few direct constant pins at the end make a config
 * edit fail with a readable message.
 *
 * Mutation evidence: progress/evidence/task-20261129-12/mutation-pins.md
 */
import { describe, expect, it } from 'vitest';
import { World, getComboTier } from '../../src/sim/world.js';
import {
  airborneCap,
  bombShare,
  chefReversalChance,
  chefSpeed,
  computeLevel,
  doubleThrowChance,
  feintChance,
  interpolateLevel,
  scaledFlightTime,
  speedMultiplier,
  throwInterval,
  restBeforeWindup,
} from '../../src/sim/director.js';
import { detectBomb, detectCatch, itemXAt, reachableDistance, spawnItem, trayY } from '../../src/sim/items.js';
import * as G from '../../src/config/gameplay.js';
import type { GameEvent, HeroState, ItemState, ItemType, SimInput } from '../../src/sim/types.js';

// ---------------------------------------------------------------------------
// Helpers (all numbers literal)
// ---------------------------------------------------------------------------
const STILL: SimInput = { left: false, right: false, jump: false, dive: false };
const RIGHT: SimInput = { left: false, right: true, jump: false, dive: false };
const LEFT: SimInput = { left: true, right: false, jump: false, dive: false };
const JUMP: SimInput = { left: false, right: false, jump: true, dive: false };
const DIVE: SimInput = { left: false, right: false, jump: false, dive: true };

const HERO_X = 320;
const TRAY_TOP_Y = 280; // floor 304 minus 24
const FRAME = 1 / 120;

/** Fresh world, director paused, hero at x = 320 on the floor (y = 304). */
function freshWorld(): World {
  const w = new World(1);
  w._pauseDirector();
  return w;
}

function stepN(w: World, n: number, input: SimInput = STILL): GameEvent[] {
  const all: GameEvent[] = [];
  for (let i = 0; i < n; i++) all.push(...w.step(input));
  return all;
}

/** Place a food item `dx` px right of the hero, 1 px above the tray, falling. One step crosses the tray. */
function dropFoodAtTray(w: World, type: ItemType, dx: number): ItemState {
  const x = w.state.hero.x + dx;
  const id = w._spawnItemDirect({ type, targetX: x, startX: x });
  const item = w.state.items.find((i) => i.id === id)!;
  item.y = TRAY_TOP_Y - 1;
  item.vy = 120;
  item.x = x;
  return item;
}

/** Catch one item and return the catch event (or undefined when missed). */
function catchOnce(w: World, type: ItemType, dx: number): Extract<GameEvent, { kind: 'catch' }> | undefined {
  dropFoodAtTray(w, type, dx);
  const ev = w.step(STILL);
  return ev.find((e): e is Extract<GameEvent, { kind: 'catch' }> => e.kind === 'catch');
}

/** Put a bomb that lands on the next step at `dx` px from the hero (floor blast). */
function landBombAt(w: World, dx: number): GameEvent[] {
  const x = w.state.hero.x + dx;
  const id = w._spawnItemDirect({ type: 'bomb', targetX: x, startX: x, flightTime: 1.7 });
  const item = w.state.items.find((i) => i.id === id)!;
  item.y = 303.9;
  item.vy = 100;
  item.elapsed = item.flightTime - 0.001;
  return w.step(STILL);
}

/** Put a bomb straight onto the hero's tray. */
function touchBomb(w: World): GameEvent[] {
  const x = w.state.hero.x;
  const id = w._spawnItemDirect({ type: 'bomb', targetX: x, startX: x, flightTime: 1.7 });
  const item = w.state.items.find((i) => i.id === id)!;
  item.y = 275;
  item.vy = 100;
  return w.step(STILL);
}

function makeHero(x = HERO_X): HeroState {
  return {
    x, y: 304, vx: 0, vy: 0, facing: 1, motionState: 'ground',
    diveTimer: 0, slideTimer: 0, getupTimer: 0, diveCooldown: 0, prevJump: false, prevDive: false,
  };
}

/** A falling food item at an exact position, for the pure detectCatch checks. */
function foodAt(x: number, y: number, vy = 100): ItemState {
  return {
    ...spawnItem({ id: 0, type: 'roti_canai', path: 'standard', spawnTime: 0, flightTime: 1.7, startX: x, targetX: x }),
    x, y, vy,
  };
}

// ---------------------------------------------------------------------------
// 5.1 Movement
// ---------------------------------------------------------------------------
describe('SPEC 5.1 movement pins', () => {
  it('max run speed is exactly 220 px/s, both directions', () => {
    const r = freshWorld(); r._setHeroPos(100);
    stepN(r, 60, RIGHT);
    expect(r.state.hero.vx).toBe(220);
    const l = freshWorld(); l._setHeroPos(500);
    stepN(l, 60, LEFT);
    expect(l.state.hero.vx).toBe(-220);
  });

  it('ground acceleration is 1600 px/s^2 (160 px/s after 0.1 s)', () => {
    const w = freshWorld(); w._setHeroPos(100);
    stepN(w, 12, RIGHT);
    expect(w.state.hero.vx).toBeCloseTo(160, 3);
  });

  it('ground deceleration is 2200 px/s^2 (220 -> 110 px/s after 0.05 s)', () => {
    const w = freshWorld(); w._setHeroPos(100);
    w._setHero({ vx: 220 });
    stepN(w, 6, STILL);
    expect(w.state.hero.vx).toBeCloseTo(110, 3);
  });

  it('air control is 80% of ground acceleration (128 px/s after 0.1 s)', () => {
    const w = freshWorld(); w._setHeroPos(100);
    w._setHero({ motionState: 'air', y: 250, vy: 0 });
    stepN(w, 12, RIGHT);
    expect(w.state.hero.vx).toBeCloseTo(128, 3);
  });

  it('jump apex is 44 px (within 0.5 px) and airtime 0.52 s (within 0.02 s), measured at the 1/120 s step', () => {
    const w = freshWorld();
    let minY = 999;
    let frames = 1;
    w.step(JUMP);
    while (w.state.hero.motionState === 'air') {
      minY = Math.min(minY, w.state.hero.y);
      w.step(STILL);
      frames++;
    }
    const apex = 304 - minY;
    expect(Math.abs(apex - 44)).toBeLessThanOrEqual(0.5);
    expect(Math.abs(frames / 120 - 0.52)).toBeLessThanOrEqual(0.02);
  });

  it('dive: 0.25 s lunge, 0.35 s slide, 0.15 s get-up (30 + 42 + 18 frames = 0.75 s)', () => {
    const w = freshWorld(); w._setHeroPos(100);
    const frames: Record<string, number> = {};
    for (let i = 0; i < 100; i++) {
      w.step(i === 0 ? DIVE : STILL);
      const m = w.state.hero.motionState;
      frames[m] = (frames[m] ?? 0) + 1;
    }
    expect(frames['dive']).toBe(30);
    expect(frames['slide']).toBe(42);
    expect(frames['getup']).toBe(18);
  });

  it('dive lunges at 400 px/s and slides to a stop: 100 px lunge, about 168 px in total', () => {
    const w = freshWorld(); w._setHeroPos(100);
    stepN(w, 30, DIVE);          // first frame presses dive (rising edge), then held
    // After the lunge frames the hero is in the slide state.
    expect(w.state.hero.x - 100).toBeGreaterThan(96);
    expect(w.state.hero.x - 100).toBeLessThan(101);
    const w2 = freshWorld(); w2._setHeroPos(100);
    stepN(w2, 90, STILL);        // no dive
    expect(w2.state.hero.x).toBe(100);
    const w3 = freshWorld(); w3._setHeroPos(100);
    w3.step(DIVE);
    stepN(w3, 89, STILL);
    expect(w3.state.hero.x - 100).toBeGreaterThan(165);
    expect(w3.state.hero.x - 100).toBeLessThan(171);
  });

  it('dive lunge goes in the facing direction (left)', () => {
    const w = freshWorld(); w._setHeroPos(500);
    w.step(LEFT);
    w.step({ ...LEFT, dive: true });
    stepN(w, 29, STILL);
    expect(500 - w.state.hero.x).toBeGreaterThan(90);
  });

  it('no other action during the dive: jump is ignored for the whole 0.75 s', () => {
    const w = freshWorld();
    w.step(DIVE);
    for (let i = 0; i < 44; i++) {
      w.step({ ...JUMP, dive: false });
      w.step(STILL);
      expect(w.state.hero.y).toBe(304);
    }
  });

  it('dive cooldown is 1.0 s from dive start: refused at 0.95 s, accepted at 1.05 s', () => {
    const early = freshWorld(); early._setHeroPos(100);
    early.step(DIVE);
    stepN(early, 113, STILL);                     // 114 frames since start = 0.95 s
    early.step(DIVE);
    expect(early.state.hero.motionState).toBe('ground');

    const late = freshWorld(); late._setHeroPos(100);
    late.step(DIVE);
    stepN(late, 125, STILL);                      // 126 frames since start = 1.05 s
    late.step(DIVE);
    expect(late.state.hero.motionState).toBe('dive');
  });
});

// ---------------------------------------------------------------------------
// 6.1 Catching
// ---------------------------------------------------------------------------
describe('SPEC 6.1 catching pins', () => {
  it('tray is 30 px wide: caught at 14.9 px from centre, missed at 15.1 px (both sides)', () => {
    for (const sign of [1, -1]) {
      const w1 = freshWorld();
      expect(catchOnce(w1, 'roti_canai', sign * 14.9)).toBeDefined();
      const w2 = freshWorld();
      expect(catchOnce(w2, 'roti_canai', sign * 15.1)).toBeUndefined();
      expect(w2.state.score.score).toBe(0);
    }
  });

  it('vertical tolerance is 4 px around the tray top (280): caught at +-3.9, missed at +-4.1', () => {
    const hero = makeHero();
    expect(detectCatch(foodAt(HERO_X, 280 - 3.9), hero).caught).toBe(true);
    expect(detectCatch(foodAt(HERO_X, 280 + 3.9), hero).caught).toBe(true);
    expect(detectCatch(foodAt(HERO_X, 280 - 4.1), hero).caught).toBe(false);
    expect(detectCatch(foodAt(HERO_X, 280 + 4.1), hero).caught).toBe(false);
  });

  it('tray top sits 24 px above the feet', () => {
    expect(trayY(304)).toBe(280);
    expect(trayY(250)).toBe(226);
  });

  it('only a falling item is caught (vy > 0)', () => {
    const hero = makeHero();
    expect(detectCatch(foodAt(HERO_X, 280, 50), hero).caught).toBe(true);
    expect(detectCatch(foodAt(HERO_X, 280, 0), hero).caught).toBe(false);
    expect(detectCatch(foodAt(HERO_X, 280, -50), hero).caught).toBe(false);
  });

  it('perfect zone is the centre 10 px: perfect at 4.9 px, plain catch at 5.1 px', () => {
    for (const sign of [1, -1]) {
      const p = catchOnce(freshWorld(), 'roti_canai', sign * 4.9)!;
      expect(p.perfect).toBe(true);
      const n = catchOnce(freshWorld(), 'roti_canai', sign * 5.1)!;
      expect(n.perfect).toBe(false);
    }
    expect(detectCatch(foodAt(HERO_X + 4.9, 280), makeHero()).perfect).toBe(true);
    expect(detectCatch(foodAt(HERO_X + 5.1, 280), makeHero()).perfect).toBe(false);
  });

  it('perfect catch is worth +10: roti canai 10 -> 20 points, plain stays 10, and a perfect event carries 10', () => {
    const w = freshWorld();
    dropFoodAtTray(w, 'roti_canai', 0);
    const ev = w.step(STILL);
    const c = ev.find((e) => e.kind === 'catch') as Extract<GameEvent, { kind: 'catch' }>;
    expect(c.points).toBe(20);
    const p = ev.find((e) => e.kind === 'perfect') as Extract<GameEvent, { kind: 'perfect' }>;
    expect(p.bonus).toBe(10);
    expect(w.state.score.score).toBe(20);
    const plain = catchOnce(freshWorld(), 'roti_canai', 10)!;
    expect(plain.points).toBe(10);
  });

  it('the tray keeps catching during a jump', () => {
    const w = freshWorld();
    w.step(JUMP);
    stepN(w, 20, STILL);
    const hero = w.state.hero;
    expect(hero.motionState).toBe('air');
    const ty = hero.y - 24;
    const x = hero.x;
    const id = w._spawnItemDirect({ type: 'roti_canai', targetX: x, startX: x });
    const item = w.state.items.find((i) => i.id === id)!;
    item.y = ty - 2; item.vy = 100; item.x = x;
    // Hero is still moving up or down; the item needs only to overlap the tray band on one step.
    const caught = stepUntilCaught(w, item);
    expect(caught).toBe(true);
  });
});

function stepUntilCaught(w: World, item: ItemState): boolean {
  for (let i = 0; i < 6 && !item.caught; i++) w.step(STILL);
  return item.caught;
}

// ---------------------------------------------------------------------------
// 6.2 Scoring and combo
// ---------------------------------------------------------------------------
describe('SPEC 6.2 / 6.4 scoring pins', () => {
  const POINTS: Array<[ItemType, number]> = [
    ['roti_canai', 10],
    ['roti_telur', 20],
    ['nasi_lemak', 30],
    ['satay', 40],
    ['teh_tarik', 50],
    ['golden_roti', 100],
  ];
  for (const [type, pts] of POINTS) {
    it(`${type} is worth ${pts} points (plain catch, no combo)`, () => {
      const c = catchOnce(freshWorld(), type, 10)!;
      expect(c.points).toBe(pts);
      expect(c.comboStreak).toBe(1);
    });
  }

  it('perfect bonus is added before the multiplier: (food + 10) x combo', () => {
    const w = freshWorld();
    w._setScore({ combo: 4 });                       // next catch is the 5th: x2
    const c = catchOnce(w, 'satay', 0)!;             // (40 + 10) x 2
    expect(c.points).toBe(100);
  });

  it('combo: catches 1-4 are x1, the 5th catch is x2 (same catch gets the new multiplier)', () => {
    const w = freshWorld();
    const pts: number[] = [];
    for (let i = 0; i < 9; i++) pts.push(catchOnce(w, 'roti_canai', 10)!.points);
    expect(pts).toEqual([10, 10, 10, 10, 20, 20, 20, 20, 20]);
  });

  it('combo: the 10th catch is x3', () => {
    const w = freshWorld();
    const pts: number[] = [];
    for (let i = 0; i < 11; i++) pts.push(catchOnce(w, 'roti_canai', 10)!.points);
    expect(pts[8]).toBe(20);
    expect(pts[9]).toBe(30);
    expect(pts[10]).toBe(30);
  });

  it('combo tier events fire on the 5th (tier 2) and 10th (tier 3) catch only', () => {
    const w = freshWorld();
    const tiers: Array<[number, number]> = [];
    for (let i = 0; i < 12; i++) {
      dropFoodAtTray(w, 'roti_canai', 10);
      for (const e of w.step(STILL)) if (e.kind === 'combo_tier') tiers.push([e.tier, e.streak]);
    }
    expect(tiers).toEqual([[2, 5], [3, 10]]);
  });

  it('getComboTier thresholds: 4 -> 1, 5 -> 2, 9 -> 2, 10 -> 3', () => {
    expect([0, 1, 4, 5, 9, 10, 25].map(getComboTier)).toEqual([1, 1, 1, 2, 2, 3, 3]);
  });

  it('a drop resets the streak to 0', () => {
    const w = freshWorld();
    w._setScore({ combo: 7 });
    const id = w._spawnItemDirect({ type: 'roti_canai', targetX: 50, startX: 50, flightTime: 0.5 });
    expect(id).toBeGreaterThanOrEqual(0);
    stepN(w, 61, STILL);
    expect(w.state.score.combo).toBe(0);
  });

  it('a bomb hit resets the streak to 0', () => {
    const w = freshWorld();
    w._setScore({ combo: 7 });
    touchBomb(w);
    expect(w.state.score.combo).toBe(0);
  });
});

// ---------------------------------------------------------------------------
// 6.3 Lives, meter, bombs
// ---------------------------------------------------------------------------
describe('SPEC 6.3 lives and bomb pins', () => {
  it('start with 3 lives, no invulnerability, empty meter', () => {
    const w = freshWorld();
    expect(w.state.score.lives).toBe(3);
    expect(w.state.score.invulnerableTimer).toBe(0);
    expect(w.state.score.marahSegments).toBe(0);
  });

  it('+1 life at 2,500 (not at 2,499), again at 5,000; capped at 5 lives', () => {
    const w = freshWorld();
    w.debug.giveScore(2499);
    expect(w.state.score.lives).toBe(3);
    w.debug.giveScore(1);
    expect(w.state.score.score).toBe(2500);
    expect(w.state.score.lives).toBe(4);
    w.debug.giveScore(2499);
    expect(w.state.score.lives).toBe(4);
    w.debug.giveScore(1);
    expect(w.state.score.score).toBe(5000);
    expect(w.state.score.lives).toBe(5);
  });

  it('at 5 lives the 7,500 milestone gives +250 points instead of a life', () => {
    const w = freshWorld();
    w.debug.giveScore(5000);
    expect(w.state.score.lives).toBe(5);
    w.debug.giveScore(2500);
    expect(w.state.score.lives).toBe(5);
    expect(w.state.score.score).toBe(7750);
    w.debug.giveScore(2250);                          // 10,000 reached: next milestone, +250 again
    expect(w.state.score.score).toBe(10250);
    expect(w.state.score.lives).toBe(5);
  });

  it('milestone events: extra_life below max, milestone_bonus of 250 at max', () => {
    const w = freshWorld();
    w._setScore({ score: 2490, lives: 3 });
    // award through a real catch: satay 40 x1 -> 2530 crosses 2500
    const ev: GameEvent[] = [];
    dropFoodAtTray(w, 'satay', 10);
    ev.push(...w.step(STILL));
    expect(ev.some((e) => e.kind === 'extra_life' && e.lives === 4)).toBe(true);
    expect(w.state.score.lives).toBe(4);
    const m = freshWorld();
    m._setScore({ score: 2490, lives: 5 });
    dropFoodAtTray(m, 'satay', 10);
    const mev = m.step(STILL);
    const bonus = mev.find((e) => e.kind === 'milestone_bonus') as Extract<GameEvent, { kind: 'milestone_bonus' }>;
    expect(bonus.points).toBe(250);
    expect(m.state.score.score).toBe(2490 + 40 + 250);
  });

  it('Boss Marah meter: 3 drops cost one life; 2 drops cost none', () => {
    const w = freshWorld();
    const x = [40, 60, 80];
    for (const px of x.slice(0, 2)) w._spawnItemDirect({ type: 'roti_canai', targetX: px, startX: px, flightTime: 0.5 });
    stepN(w, 61, STILL);
    expect(w.state.score.marahSegments).toBe(2);
    expect(w.state.score.lives).toBe(3);
    w._spawnItemDirect({ type: 'roti_canai', targetX: x[2]!, startX: x[2]!, flightTime: 0.5 });
    const ev = stepN(w, 61, STILL);
    expect(w.state.score.lives).toBe(2);
    expect(w.state.score.marahSegments).toBe(0);
    expect(ev.some((e) => e.kind === 'life_lost' && e.cause === 'marah_full')).toBe(true);
  });

  it('bomb touch costs exactly 1 life and the invulnerability window is 1.5 s', () => {
    const w = freshWorld();
    const ev = touchBomb(w);
    expect(ev.some((e) => e.kind === 'bomb_touch')).toBe(true);
    expect(w.state.score.lives).toBe(2);
    expect(w.state.score.invulnerableTimer).toBeCloseTo(1.5 - FRAME, 6);
    // a second bomb inside the window does nothing
    touchBomb(w);
    expect(w.state.score.lives).toBe(2);
    // still invulnerable at 1.4 s, free again at 1.6 s
    stepN(w, 160, STILL);                              // about 1.34 s after the hit
    expect(w.state.score.invulnerableTimer).toBeGreaterThan(0);
    stepN(w, 40, STILL);                               // about 1.67 s after the hit
    expect(w.state.score.invulnerableTimer).toBe(0);
    touchBomb(w);
    expect(w.state.score.lives).toBe(1);
  });

  it('a drop during invulnerability still fills the meter', () => {
    const w = freshWorld();
    touchBomb(w);
    w._spawnItemDirect({ type: 'roti_canai', targetX: 40, startX: 40, flightTime: 0.5 });
    stepN(w, 61, STILL);
    expect(w.state.score.marahSegments).toBe(1);
  });

  it('game over at 0 lives', () => {
    const w = freshWorld();
    w._setScore({ lives: 1 });
    const ev = touchBomb(w);
    expect(w.state.gameOver).toBe(true);
    expect(ev.some((e) => e.kind === 'game_over')).toBe(true);
  });

  it('floor blast radius is 26 px: hit at 25 and 25.9 px, safe at 26.1 and 27 px (both sides)', () => {
    for (const sign of [1, -1]) {
      for (const d of [0, 25, 25.9]) {
        const w = freshWorld();
        const ev = landBombAt(w, sign * d);
        expect(w.state.score.lives, `dist ${d}`).toBe(2);
        expect(ev.some((e) => e.kind === 'bomb_blast' && e.hitHero)).toBe(true);
      }
      for (const d of [26.1, 27, 60]) {
        const w = freshWorld();
        const ev = landBombAt(w, sign * d);
        expect(w.state.score.lives, `dist ${d}`).toBe(3);
        expect(ev.some((e) => e.kind === 'bomb_blast' && e.hitHero)).toBe(false);
      }
    }
  });

  it('detectBomb blast radius is 26 px on a landed bomb', () => {
    const bomb = (x: number): ItemState => ({
      ...spawnItem({ id: 0, type: 'bomb', path: 'standard', spawnTime: 0, flightTime: 1.7, startX: x, targetX: x }),
      x, y: 304, landed: true,
    });
    expect(detectBomb(bomb(HERO_X + 25.9), makeHero()).blasted).toBe(true);
    expect(detectBomb(bomb(HERO_X - 25.9), makeHero()).blasted).toBe(true);
    expect(detectBomb(bomb(HERO_X + 26.1), makeHero()).blasted).toBe(false);
    expect(detectBomb(bomb(HERO_X - 26.1), makeHero()).blasted).toBe(false);
  });

  it('bombs never fill the Boss Marah meter', () => {
    const w = freshWorld();
    landBombAt(w, 100);
    landBombAt(w, 120);
    landBombAt(w, 140);
    landBombAt(w, 160);
    expect(w.state.score.marahSegments).toBe(0);
    expect(w.state.score.lives).toBe(3);
  });
});

// ---------------------------------------------------------------------------
// 6.4 Items
// ---------------------------------------------------------------------------
describe('SPEC 6.4 item pins', () => {
  it('flight times at level 1', () => {
    const t = (type: ItemType) => scaledFlightTime(type, 1);
    expect(t('roti_canai')).toBeCloseTo(1.7, 9);
    expect(t('roti_telur')).toBeCloseTo(1.5, 9);
    expect(t('nasi_lemak')).toBeCloseTo(2.3, 9);
    expect(t('satay')).toBeCloseTo(1.0, 9);
    expect(t('teh_tarik')).toBeCloseTo(1.9, 9);
    expect(t('golden_roti')).toBeCloseTo(1.7 / 1.3, 9);
    expect(t('bomb')).toBeCloseTo(1.7, 9);
  });

  it('flight times divide by the speed multiplier (L5 and L10)', () => {
    expect(scaledFlightTime('roti_canai', 5)).toBeCloseTo(1.7 / 1.25, 9);
    expect(scaledFlightTime('satay', 10)).toBeCloseTo(1.0 / 1.6, 9);
    expect(scaledFlightTime('nasi_lemak', 10)).toBeCloseTo(2.3 / 1.6, 9);
  });

  it('Teh Tarik wobble: 20 px amplitude, 1.5 cycles over the flight', () => {
    const item = spawnItem({ id: 0, type: 'teh_tarik', path: 'wavy', spawnTime: 0, flightTime: 1.8, startX: 100, targetX: 100 });
    expect(itemXAt(item, 1.8 / 6)).toBeCloseTo(120, 6);       // first crest: sin(pi/2) = 1
    expect(itemXAt(item, 1.8 / 2)).toBeCloseTo(80, 6);        // sin(3 pi / 2) = -1
    expect(itemXAt(item, 1.8 / 3)).toBeCloseTo(100, 6);       // one full half-cycle: sin(pi) = 0
    expect(itemXAt(item, 1.8)).toBeCloseTo(100, 6);           // sin(3 pi) = 0
  });

  it('the thrown item lands on its target after exactly its flight time (reach pin for a stationary hero)', () => {
    const w = freshWorld();
    const id = w._spawnItemDirect({ type: 'satay', targetX: 100, startX: 500, flightTime: 1.0 });
    const item = w.state.items.find((i) => i.id === id)!;
    stepN(w, 119, STILL);
    expect(item.landed).toBe(false);
    stepN(w, 3, STILL);
    expect(w.state.score.marahSegments).toBe(1);
  });
});

// ---------------------------------------------------------------------------
// 7.1 / 7.2 Level table and director
// ---------------------------------------------------------------------------
describe('SPEC 7.1 level table pins', () => {
  it('time between throws: 1.2 / 0.8 / 0.45 s at L1 / L5 / L10, linear between', () => {
    expect(throwInterval(1)).toBeCloseTo(1.2, 9);
    expect(throwInterval(5)).toBeCloseTo(0.8, 9);
    expect(throwInterval(10)).toBeCloseTo(0.45, 9);
    expect(throwInterval(3)).toBeCloseTo(1.0, 9);
    expect(throwInterval(8)).toBeCloseTo(0.59, 9);
  });

  it('speed multiplier: 1.0 / 1.25 / 1.6', () => {
    expect(speedMultiplier(1)).toBeCloseTo(1.0, 9);
    expect(speedMultiplier(5)).toBeCloseTo(1.25, 9);
    expect(speedMultiplier(10)).toBeCloseTo(1.6, 9);
    expect(speedMultiplier(3)).toBeCloseTo(1.125, 9);
    expect(speedMultiplier(8)).toBeCloseTo(1.46, 9);
  });

  it('bomb share: 5% / 15% / 25%, then +1% per 30 s after level 10, capped at 30%', () => {
    expect(bombShare(1, 0)).toBeCloseTo(0.05, 9);
    expect(bombShare(5, 120)).toBeCloseTo(0.15, 9);
    expect(bombShare(10, 270)).toBeCloseTo(0.25, 9);
    expect(bombShare(3, 60)).toBeCloseTo(0.10, 9);
    expect(bombShare(10, 299)).toBeCloseTo(0.25, 9);
    expect(bombShare(10, 300)).toBeCloseTo(0.26, 9);
    expect(bombShare(10, 330)).toBeCloseTo(0.27, 9);
    expect(bombShare(10, 9000)).toBeCloseTo(0.30, 9);
  });

  it('double throws: 0% to L3, 15% at L4, 20% at L5, 35% at L10', () => {
    expect([1, 2, 3].map(doubleThrowChance)).toEqual([0, 0, 0]);
    expect(doubleThrowChance(4)).toBeCloseTo(0.15, 9);
    expect(doubleThrowChance(5)).toBeCloseTo(0.20, 9);
    expect(doubleThrowChance(10)).toBeCloseTo(0.35, 9);
  });

  it('feints: 0% to L5, 10% at L6, 15% at L10', () => {
    expect([1, 5].map(feintChance)).toEqual([0, 0]);
    expect(feintChance(6)).toBeCloseTo(0.10, 9);
    expect(feintChance(10)).toBeCloseTo(0.15, 9);
  });

  it('chef speed 90 / 150 / 220 px/s and reversal 20% / 30% / 45%', () => {
    expect(chefSpeed(1)).toBeCloseTo(90, 9);
    expect(chefSpeed(5)).toBeCloseTo(150, 9);
    expect(chefSpeed(10)).toBeCloseTo(220, 9);
    expect(chefReversalChance(1)).toBeCloseTo(0.20, 9);
    expect(chefReversalChance(5)).toBeCloseTo(0.30, 9);
    expect(chefReversalChance(10)).toBeCloseTo(0.45, 9);
  });

  it('airborne caps: 4 at L1-3, 6 at L4-7, 8 at L8-10', () => {
    expect([1, 2, 3].map(airborneCap)).toEqual([4, 4, 4]);
    expect([4, 5, 6, 7].map(airborneCap)).toEqual([6, 6, 6, 6]);
    expect([8, 9, 10].map(airborneCap)).toEqual([8, 8, 8]);
  });

  it('level rises every 30 s up to 10 (level 10 at 270 s = 4:30)', () => {
    expect(computeLevel(0)).toBe(1);
    expect(computeLevel(29.9)).toBe(1);
    expect(computeLevel(30)).toBe(2);
    expect(computeLevel(59.9)).toBe(2);
    expect(computeLevel(60)).toBe(3);
    expect(computeLevel(269.9)).toBe(9);
    expect(computeLevel(270)).toBe(10);
    expect(computeLevel(10000)).toBe(10);
  });

  it('the running sim moves to level 2 after 30 s (3600 frames at 120 Hz), not before 29.9 s', () => {
    const w = freshWorld();
    stepN(w, 3590, STILL);
    expect(w.state.level).toBe(1);
    stepN(w, 20, STILL);
    expect(w.state.level).toBe(2);
  });

  it('interpolation is linear between the key levels', () => {
    expect(interpolateLevel(1, 10, 20, 60)).toBe(10);
    expect(interpolateLevel(3, 10, 20, 60)).toBe(15);
    expect(interpolateLevel(5, 10, 20, 60)).toBe(20);
    expect(interpolateLevel(7, 10, 20, 60)).toBe(36);
    expect(interpolateLevel(10, 10, 20, 60)).toBe(60);
  });

  it('director wires the table into play: release-to-release interval is 1.2 / 0.8 / 0.45 s at L1 / L5 / L10', () => {
    for (const [level, interval] of [[1, 1.2], [5, 0.8], [10, 0.45]] as const) {
      const w = new World(7);
      w._setScore({ lives: 99 });
      if (level > 1) w.debug.setLevel(level);
      // A release (or feint) is the frame the wind-up timer runs out.
      const releases: number[] = [];
      let prevWindup = w.state.director.windupTimer;
      for (let f = 0; f < 6000 && releases.length < 8; f++) {
        w.step(STILL);
        if (prevWindup > 0 && w.state.director.windupTimer === 0) releases.push(f);
        prevWindup = w.state.director.windupTimer;
      }
      expect(releases.length).toBeGreaterThanOrEqual(6);
      for (let i = 1; i < releases.length; i++) {
        const gap = (releases[i]! - releases[i - 1]!) / 120;
        expect(Math.abs(gap - interval), 'L' + level + ' gap ' + gap).toBeLessThanOrEqual(1 / 120 + 1e-9);
      }
    }
  });
  it('the wind-up never starts before the previous release, even if the interval is shorter than the wind-up', () => {
    expect(restBeforeWindup(1)).toBeCloseTo(0.95, 9);
    expect(restBeforeWindup(10)).toBeCloseTo(0.2, 9);
    expect(restBeforeWindup(10)).toBeGreaterThanOrEqual(0);
  });
  it('director wires flight speed: item flight time x multiplier is a SPEC base time (L5 x1.25, L10 x1.6)', () => {
    const bases = [1.7, 1.5, 2.3, 1.0, 1.9, 1.7 / 1.3];
    for (const [level, mult] of [[1, 1.0], [5, 1.25], [10, 1.6]] as const) {
      const w = new World(11);
      w._setScore({ lives: 99 });
      if (level > 1) w.debug.setLevel(level);
      let guard = 0;
      while (w.state.items.length === 0 && guard++ < 1000) w.step(STILL);
      const ft = w.state.items[0]!.flightTime * mult;
      expect(bases.some((b) => Math.abs(b - ft) < 1e-6), `L${level} flight ${ft}`).toBe(true);
    }
  });

  it('director never exceeds the airborne cap of 4 / 6 / 8', () => {
    for (const [level, cap] of [[1, 4], [5, 6], [10, 8]] as const) {
      const w = new World(3);
      w._setScore({ lives: 9999 });
      w.debug.setLevel(level);
      let peak = 0;
      for (let i = 0; i < 3000; i++) {
        w.step(STILL);
        peak = Math.max(peak, w.state.items.filter((it) => !it.caught && !it.landed).length);
      }
      expect(peak).toBeLessThanOrEqual(cap);
    }
  });
});

describe('SPEC 7.2 item weight pins', () => {
  it('weights at L1, L5, L10 (bomb row equals the bomb share 5 / 15 / 25)', () => {
    expect(G.ITEM_WEIGHTS_L1).toEqual({ roti_canai: 45, roti_telur: 25, nasi_lemak: 15, satay: 5, teh_tarik: 5 });
    expect(G.ITEM_WEIGHTS_L5).toEqual({ roti_canai: 25, roti_telur: 22, nasi_lemak: 18, satay: 12, teh_tarik: 8 });
    expect(G.ITEM_WEIGHTS_L10).toEqual({ roti_canai: 15, roti_telur: 18, nasi_lemak: 18, satay: 14, teh_tarik: 10 });
  });

  it('the director draws foods at the L1 weights (large sample, 45/25/15/5/5 of 95)', () => {
    // Collect thrown foods over many throws at L1 with a fixed seed. Golden roti and bombs are excluded.
    const counts: Record<string, number> = {};
    let total = 0;
    for (let seed = 1; seed <= 12; seed++) {
      const w = new World(seed);
      w._setScore({ lives: 99999 });
      const seen = new Set<number>();
      for (let i = 0; i < 3500; i++) {
        w.step(STILL);
        for (const it of w.state.items) {
          if (seen.has(it.id)) continue;
          seen.add(it.id);
          if (it.type === 'bomb' || it.type === 'golden_roti') continue;
          counts[it.type] = (counts[it.type] ?? 0) + 1;
          total++;
        }
      }
    }
    // L1 lasts 30 s, so only the first part of each run counts; at L1 canai is by far the most common.
    expect(total).toBeGreaterThan(200);
    const share = (t: string) => (counts[t] ?? 0) / total;
    expect(share('roti_canai')).toBeGreaterThan(0.37);
    expect(share('roti_canai')).toBeLessThan(0.57);
    expect(share('roti_telur')).toBeGreaterThan(0.17);
    expect(share('roti_telur')).toBeLessThan(0.35);
    expect(share('nasi_lemak')).toBeGreaterThan(0.08);
    expect(share('nasi_lemak')).toBeLessThan(0.24);
    expect(share('satay')).toBeLessThan(0.13);
    expect(share('teh_tarik')).toBeLessThan(0.13);
  });
});

describe('SPEC 7.3 / 7.4 fairness pins', () => {
  it('reach formula: 220 px/s x (flight - 0.25 s) + 100 px dive reach', () => {
    expect(reachableDistance(1.0)).toBeCloseTo(220 * 0.75 + 100, 9);
    expect(reachableDistance(2.25)).toBeCloseTo(220 * 2 + 100, 9);
    expect(reachableDistance(0.1)).toBe(100);
  });

  it('chef stays on the counter, x 64-576', () => {
    const w = new World(5);
    w._setScore({ lives: 99999 });
    w.debug.setLevel(10);
    let lo = 1e9; let hi = -1e9;
    for (let i = 0; i < 4000; i++) {
      w.step(STILL);
      lo = Math.min(lo, w.state.director.chefX);
      hi = Math.max(hi, w.state.director.chefX);
    }
    expect(lo).toBeGreaterThanOrEqual(64);
    expect(hi).toBeLessThanOrEqual(576);
  });

  it('golden roti is never thrown before 20 s', () => {
    for (let seed = 1; seed <= 6; seed++) {
      const w = new World(seed);
      w._setScore({ lives: 99999 });
      for (let i = 0; i < 20 * 120 - 5; i++) {
        const ev = w.step(STILL);
        expect(ev.some((e) => e.kind === 'golden_roti_spawn')).toBe(false);
      }
    }
  });
});

// ---------------------------------------------------------------------------
// Direct constant pins (readable failure when someone edits the config)
// ---------------------------------------------------------------------------
describe('config literal pins (docs/SPEC.md)', () => {
  it('movement, tray and combat numbers', () => {
    expect(G.SIM_DT).toBe(1 / 120);
    expect(G.HERO_MAX_SPEED).toBe(220);
    expect(G.HERO_ACCEL).toBe(1600);
    expect(G.HERO_DECEL).toBe(2200);
    expect(G.HERO_AIR_CONTROL).toBe(0.8);
    expect(G.HERO_JUMP_APEX).toBe(44);
    expect(G.DIVE_LUNGE_TIME).toBe(0.25);
    expect(G.DIVE_LUNGE_SPEED).toBe(400);
    expect(G.DIVE_SLIDE_TIME).toBe(0.35);
    expect(G.DIVE_GETUP_TIME).toBe(0.15);
    expect(G.DIVE_TOTAL_TIME).toBeCloseTo(0.75, 9);
    expect(G.DIVE_COOLDOWN).toBe(1.0);
    expect(G.TRAY_WIDTH).toBe(30);
    expect(G.TRAY_Y_OFFSET).toBe(24);
    expect(G.CATCH_TOLERANCE_Y).toBe(4);
    expect(G.PERFECT_ZONE_WIDTH).toBe(10);
    expect(G.PERFECT_BONUS).toBe(10);
    expect(G.BOMB_BLAST_RADIUS).toBe(26);
  });

  it('scoring, lives and level numbers', () => {
    expect(G.ITEM_POINTS).toEqual({
      roti_canai: 10, roti_telur: 20, nasi_lemak: 30, satay: 40, teh_tarik: 50, golden_roti: 100, bomb: 0,
    });
    expect(G.COMBO_TIER2_THRESHOLD).toBe(5);
    expect(G.COMBO_TIER3_THRESHOLD).toBe(10);
    expect(G.STARTING_LIVES).toBe(3);
    expect(G.MAX_LIVES).toBe(5);
    expect(G.LIFE_MILESTONE).toBe(2500);
    expect(G.MILESTONE_MAX_LIVES_BONUS).toBe(250);
    expect(G.MARAH_SEGMENTS).toBe(3);
    expect(G.INVULNERABLE_TIME).toBe(1.5);
    expect(G.LEVEL_DURATION).toBe(30);
    expect(G.MAX_LEVEL).toBe(10);
    expect([G.THROW_INTERVAL_L1, G.THROW_INTERVAL_L5, G.THROW_INTERVAL_L10]).toEqual([1.2, 0.8, 0.45]);
    expect([G.SPEED_MULT_L1, G.SPEED_MULT_L5, G.SPEED_MULT_L10]).toEqual([1.0, 1.25, 1.6]);
    expect([G.BOMB_SHARE_L1, G.BOMB_SHARE_L5, G.BOMB_SHARE_L10]).toEqual([0.05, 0.15, 0.25]);
    expect([G.AIRBORNE_CAP_L1_3, G.AIRBORNE_CAP_L4_7, G.AIRBORNE_CAP_L8_10]).toEqual([4, 6, 8]);
    expect([G.GOLDEN_ROTI_MIN_DELAY, G.GOLDEN_ROTI_INTERVAL_MIN, G.GOLDEN_ROTI_INTERVAL_MAX]).toEqual([20, 50, 70]);
  });

  it('item flight times and wobble', () => {
    expect(G.ITEM_FLIGHT_TIME['roti_canai']).toBe(1.7);
    expect(G.ITEM_FLIGHT_TIME['roti_telur']).toBe(1.5);
    expect(G.ITEM_FLIGHT_TIME['nasi_lemak']).toBe(2.3);
    expect(G.ITEM_FLIGHT_TIME['satay']).toBe(1.0);
    expect(G.ITEM_FLIGHT_TIME['teh_tarik']).toBe(1.9);
    expect(G.WAVY_AMPLITUDE).toBe(20);
    expect(G.WAVY_CYCLES).toBe(1.5);
  });

  it('fairness numbers', () => {
    expect(G.TARGET_NEAR_HERO_PROB).toBe(0.6);
    expect(G.TARGET_NEAR_RADIUS).toBe(120);
    expect(G.BOMB_PROXIMITY_X).toBe(32);
    expect(G.BOMB_PROXIMITY_T).toBe(0.35);
    expect(G.FAIRNESS_WIND_UP_TIME).toBe(0.25);
    expect(G.STRETCH_THROW_PROB).toBe(0.1);
    expect([G.CHEF_MIN_X, G.CHEF_MAX_X]).toEqual([64, 576]);
    expect([G.CHEF_WALK_TIMER_MIN, G.CHEF_WALK_TIMER_MAX]).toEqual([0.4, 1.2]);
  });
});
