/**
 * sim/world.ts — the main simulation: state, step loop, event generation.
 * Pure TypeScript, no Phaser or DOM imports (AGENTS.md §8).
 *
 * Architecture (see docs/research/sim-architecture.md):
 *  - step(input) always advances exactly SIM_DT = 1/120 s.
 *  - The external driver (Phaser scene or test harness) manages the accumulator.
 *  - All event production happens inside this module; renderers only read state.
 */

import type {
  DirectorState,
  GameEvent,
  GameMode,
  HeroState,
  InputLogEntry,
  ItemState,
  ItemType,
  ScoreState,
  Sim,
  SimDebug,
  SimInput,
  SimState,
} from './types.js';
import { createHero, stepHero } from './hero.js';
import { detectBomb, detectCatch, spawnItem, stepItem } from './items.js';
import { createDirector, computeLevel, notifyGoldenRotiGone, scaledFlightTime, stepDirector } from './director.js';
import { mulberry32 } from './rng.js';
import {
  SIM_DT,
  STARTING_LIVES,
  MAX_LIVES,
  LIFE_MILESTONE,
  MILESTONE_MAX_LIVES_BONUS,
  MARAH_SEGMENTS,
  INVULNERABLE_TIME,
  PERFECT_BONUS,
  ITEM_POINTS,
  COMBO_TIER2_THRESHOLD,
  COMBO_TIER3_THRESHOLD,
  ITEM_FLIGHT_TIME,
  PASAR_MALAM_UNLOCK_SCORE,
} from '../config/gameplay.js';

// ---------------------------------------------------------------------------
// Initial state
// ---------------------------------------------------------------------------

function createInitialState(seed: number, mode: GameMode): SimState {
  const rng = mulberry32(seed);
  return {
    frame: 0,
    elapsedS: 0,
    level: 1,
    gameOver: false,

    hero: createHero(),
    items: [],
    director: createDirector(rng, 0),
    score: {
      score: 0,
      combo: 0,
      maxCombo: 0,
      lives: STARTING_LIVES,
      invulnerableTimer: 0,
      marahSegments: 0,
      nextLifeMilestone: LIFE_MILESTONE,
    },

    inputLog: [],
    mode,
    pasarMalamUnlocked: false,
    pasarMalamUnlockSeen: false,
  };
}

// ---------------------------------------------------------------------------
// World class
// ---------------------------------------------------------------------------

class World implements Sim {
  private _state: SimState;
  private _rng: () => number;
  private _nextId = 0;
  private _idRef = { value: 0 };

  constructor(seed: number, mode: GameMode = 'mamak') {
    this._state = createInitialState(seed, mode);
    this._rng = mulberry32(seed + 1);  // separate RNG stream for the director
    this._nextId = 0;
    this._idRef = { value: 0 };
  }

  get state(): Readonly<SimState> {
    return this._state;
  }

  get debug(): SimDebug {
    return {
      setLevel: (level: number) => {
        this._state.level = Math.max(1, Math.min(10, level));
        this._state.elapsedS = (this._state.level - 1) * 30;
      },
      spawnItem: (type: ItemType, targetX: number) => {
        const id = this._idRef.value++;
        const ft = scaledFlightTime(type, this._state.level);
        const item = spawnItem({
          id,
          type,
          path: type === 'teh_tarik' ? 'wavy' : 'standard',
          spawnTime: this._state.elapsedS,
          flightTime: ft,
          startX: this._state.director.chefX,
          targetX,
        });
        this._state.items.push(item);
      },
      giveScore: (points: number) => {
        applyPoints(this._state, points, []);
      },
    };
  }

  step(input: SimInput): GameEvent[] {
    if (this._state.gameOver) return [];

    const events: GameEvent[] = [];
    const s = this._state;

    // 1. Advance clock.
    s.frame++;
    s.elapsedS += SIM_DT;

    // 2. Level update.
    const newLevel = computeLevel(s.elapsedS);
    if (newLevel > s.level) {
      s.level = newLevel;
      events.push({ kind: 'level_up', level: s.level });
    }

    // 3. Hero movement.
    stepHero(s.hero, input, SIM_DT);

    // 4. Item physics + catch/bomb detection.
    this._idRef.value = this._nextId;
    stepItems(s, events, this._idRef);
    this._nextId = this._idRef.value;

    // 5. Director (chef movement + throw scheduling).
    stepDirector(s, this._rng, this._idRef, events);
    this._nextId = this._idRef.value;

    // 6. Invulnerability countdown.
    if (s.score.invulnerableTimer > 0) {
      s.score.invulnerableTimer = Math.max(0, s.score.invulnerableTimer - SIM_DT);
    }

    // 7. Phase 3: Pasar Malam unlock hook.
    if (!s.pasarMalamUnlocked && s.score.score >= PASAR_MALAM_UNLOCK_SCORE) {
      s.pasarMalamUnlocked = true;
    }
    if (s.pasarMalamUnlocked && !s.pasarMalamUnlockSeen) {
      s.pasarMalamUnlockSeen = true;
      events.push({ kind: 'pasar_malam_unlock' });
    }

    // 8. Record input.
    s.inputLog.push({ frame: s.frame, input: { ...input } });

    return events;
  }

  // -------------------------------------------------------------------------
  // Test helpers (prefixed with _ to signal internal use)
  // -------------------------------------------------------------------------

  /** Inject an item directly for testing without going through the director. */
  _spawnItemDirect(params: {
    type: ItemType;
    targetX: number;
    flightTime?: number;
    startX?: number;
    path?: 'standard' | 'wavy';
  }): number {
    const id = this._idRef.value++;
    this._nextId = this._idRef.value;
    const ft = params.flightTime ?? (ITEM_FLIGHT_TIME[params.type] ?? 1.7);
    const item = spawnItem({
      id,
      type: params.type,
      path: params.path ?? (params.type === 'teh_tarik' ? 'wavy' : 'standard'),
      spawnTime: this._state.elapsedS,
      flightTime: ft,
      startX: params.startX ?? this._state.director.chefX,
      targetX: params.targetX,
    });
    this._state.items.push(item);
    return id;
  }

  /** Set hero position (for testing). */
  _setHeroPos(x: number, y?: number): void {
    this._state.hero.x = x;
    if (y !== undefined) this._state.hero.y = y;
  }

  /** Set score state fields (for testing). */
  _setScore(partial: Partial<ScoreState>): void {
    Object.assign(this._state.score, partial);
  }

  /** Set hero state fields (for testing). */
  _setHero(partial: Partial<HeroState>): void {
    Object.assign(this._state.hero, partial);
  }

  /** Pause the director (no throws) for testing. */
  _pauseDirector(): void {
    this._state.director.throwTimer = 999999;
    this._state.director.windupTimer = 0;
    this._state.director.pendingThrow = null;
  }

  /** Set elapsed time and level directly (for testing). */
  _setTime(elapsedS: number): void {
    this._state.elapsedS = elapsedS;
    this._state.level = computeLevel(elapsedS);
  }
}

// ---------------------------------------------------------------------------
// Item step (called by step())
// ---------------------------------------------------------------------------

function stepItems(
  s: SimState,
  events: GameEvent[],
  idRef: { value: number },
): void {
  void idRef; // idRef reserved for future use (no new items spawned here)
  const toRemove: number[] = [];

  for (const item of s.items) {
    if (item.caught || item.landed) continue;

    // Update position.
    stepItem(item, SIM_DT);

    // Food catch detection.
    if (item.type !== 'bomb') {
      const result = detectCatch(item, s.hero);
      if (result.caught) {
        item.caught = true;

        // Check golden roti.
        if (item.type === 'golden_roti') {
          notifyGoldenRotiGone(s.director);
        }

        // Increment combo before computing multiplier (SPEC §6.2).
        s.score.combo++;
        if (s.score.combo > s.score.maxCombo) {
          s.score.maxCombo = s.score.combo;
        }

        // Combo tier change.
        const prevTier = getComboTier(s.score.combo - 1);
        const newTier  = getComboTier(s.score.combo);
        if (newTier > prevTier && newTier >= 2) {
          events.push({ kind: 'combo_tier', tier: newTier as 2 | 3, streak: s.score.combo });
        }

        const basePoints = ITEM_POINTS[item.type] ?? 0;
        const perfectBonus = result.perfect ? PERFECT_BONUS : 0;
        const multiplier = newTier;
        const points = (basePoints + perfectBonus) * multiplier;

        applyPoints(s, points, events);

        events.push({
          kind: 'catch',
          itemId: item.id,
          itemType: item.type,
          points,
          newScore: s.score.score,
          perfect: result.perfect,
          comboStreak: s.score.combo,
        });

        if (result.perfect) {
          events.push({ kind: 'perfect', itemId: item.id, bonus: PERFECT_BONUS });
        }

        continue;
      }
    }

    // Bomb detection.
    if (item.type === 'bomb') {
      const result = detectBomb(item, s.hero);
      if (result.touched) {
        item.hitHero = true;
        item.caught = true;  // remove from play
        events.push({ kind: 'bomb_touch', itemId: item.id });
        applyBombHit(s, 'bomb_touch', events);
        continue;
      }
      if (result.blasted && item.landed) {
        // Bomb just landed; check blast.
        const blastHit = !s.score.invulnerableTimer || s.score.invulnerableTimer <= 0
          ? result.blasted
          : false;
        events.push({ kind: 'bomb_blast', itemId: item.id, hitHero: blastHit });
        if (blastHit) {
          applyBombHit(s, 'bomb_blast', events);
        }
        // Mark so we don't process again.
        item.hitHero = blastHit;
        continue;
      }
    }

    // Food/bomb landed without being caught.
    if (item.landed && !item.caught) {
      if (item.type !== 'bomb') {
        // Food drop: reset combo, fill Marah meter.
        s.score.combo = 0;
        s.score.marahSegments++;
        events.push({
          kind: 'drop',
          itemId: item.id,
          itemType: item.type,
          marahSegments: s.score.marahSegments,
        });
        events.push({ kind: 'marah_fill', segments: s.score.marahSegments });

        // Golden roti also counts as a drop for the meter.
        if (item.type === 'golden_roti') {
          notifyGoldenRotiGone(s.director);
        }

        // Marah meter full: lose a life.
        if (s.score.marahSegments >= MARAH_SEGMENTS) {
          s.score.marahSegments = 0;
          events.push({ kind: 'marah_reset' });
          applyLifeLost(s, 'marah_full', events);
        }
      }
      toRemove.push(item.id);
    }

    // Remove caught/landed items next iteration.
    if (item.caught || item.landed) {
      toRemove.push(item.id);
    }
  }

  // Clean up resolved items.
  if (toRemove.length > 0) {
    const removeSet = new Set(toRemove);
    s.items = s.items.filter(i => !removeSet.has(i.id));
  }
}

// ---------------------------------------------------------------------------
// Scoring helpers
// ---------------------------------------------------------------------------

/** Add points to the score and check for life milestones (SPEC §6.3). */
function applyPoints(s: SimState, points: number, events: GameEvent[]): void {
  let remaining = points;
  let safety = 0;
  while (remaining > 0 && safety++ < 20) {
    const toNextMilestone = s.score.nextLifeMilestone - s.score.score;
    if (remaining < toNextMilestone) {
      s.score.score += remaining;
      remaining = 0;
    } else {
      s.score.score += toNextMilestone;
      remaining -= toNextMilestone;

      // Hit a milestone.
      if (s.score.lives < MAX_LIVES) {
        s.score.lives++;
        s.score.nextLifeMilestone += LIFE_MILESTONE;
        events.push({ kind: 'extra_life', lives: s.score.lives });
      } else {
        // At max lives: bonus points (SPEC §6.3).
        const bonus = MILESTONE_MAX_LIVES_BONUS;
        s.score.score += bonus;
        s.score.nextLifeMilestone += LIFE_MILESTONE;
        events.push({ kind: 'milestone_bonus', points: bonus, newScore: s.score.score });
      }
    }
  }
}

/** Apply damage from a bomb touch or blast. */
function applyBombHit(
  s: SimState,
  cause: 'bomb_touch' | 'bomb_blast',
  events: GameEvent[],
): void {
  if (s.score.invulnerableTimer > 0) return;

  s.score.combo = 0;
  applyLifeLost(s, cause, events);
}

/** Lose one life; handle game over. */
function applyLifeLost(
  s: SimState,
  cause: 'bomb_touch' | 'bomb_blast' | 'marah_full',
  events: GameEvent[],
): void {
  if (s.score.invulnerableTimer > 0 && cause !== 'marah_full') return;

  s.score.lives--;
  s.score.invulnerableTimer = INVULNERABLE_TIME;
  events.push({ kind: 'life_lost', livesRemaining: s.score.lives, cause });

  if (s.score.lives <= 0) {
    s.gameOver = true;
    events.push({ kind: 'game_over', finalScore: s.score.score, maxCombo: s.score.maxCombo });
  }
}

// ---------------------------------------------------------------------------
// Combo tier
// ---------------------------------------------------------------------------

/** Returns 1, 2, or 3 for the combo multiplier at the given streak. */
export function getComboTier(streak: number): 1 | 2 | 3 {
  if (streak >= COMBO_TIER3_THRESHOLD) return 3;
  if (streak >= COMBO_TIER2_THRESHOLD) return 2;
  return 1;
}

// ---------------------------------------------------------------------------
// Deterministic replay
// ---------------------------------------------------------------------------

/** Replay a recorded input log from a fresh sim and return the event log + final state. */
export function replaySim(seed: number, inputLog: InputLogEntry[], mode: GameMode = 'mamak'): {
  events: GameEvent[];
  finalState: SimState;
} {
  const sim = new World(seed, mode);
  const allEvents: GameEvent[] = [];
  const noInput: SimInput = { left: false, right: false, jump: false, dive: false };

  for (const entry of inputLog) {
    // Advance up to this entry's frame.
    while (sim.state.frame < entry.frame && !sim.state.gameOver) {
      allEvents.push(...sim.step(noInput));
    }
    if (sim.state.gameOver) break;
    allEvents.push(...sim.step(entry.input));
  }

  return { events: allEvents, finalState: sim.state as SimState };
}

// ---------------------------------------------------------------------------
// Public exports
// ---------------------------------------------------------------------------

export { World };
export type { HeroState, ItemState, DirectorState, ScoreState, SimState };
