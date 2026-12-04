/**
 * sim/types.ts — core types for the headless deterministic simulation.
 * No Phaser, no DOM, no scene/render/ui/input/audio imports (AGENTS.md §8).
 */

// ---------------------------------------------------------------------------
// Item and path types
// ---------------------------------------------------------------------------

/** Food and hazard item types in Mamak mode. */
export type ItemType =
  | 'roti_canai'
  | 'roti_telur'
  | 'nasi_lemak'
  | 'satay'
  | 'teh_tarik'
  | 'golden_roti'
  | 'bomb';

export const ItemType = {
  ROTI_CANAI:  'roti_canai'  as const,
  ROTI_TELUR:  'roti_telur'  as const,
  NASI_LEMAK:  'nasi_lemak'  as const,
  SATAY:       'satay'       as const,
  TEH_TARIK:   'teh_tarik'   as const,
  GOLDEN_ROTI: 'golden_roti' as const,
  BOMB:        'bomb'        as const,
} as const;

/** Trajectory flavour. Physics is determined by flight time; 'wavy' adds
 *  a sinusoidal x component on top of the standard parabolic arc. */
export type PathType = 'standard' | 'wavy';

/** Game mode (phase 3 adds pasar_malam). */
export type GameMode = 'mamak' | 'pasar_malam';

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------

/** One frame of digital input state. */
export interface SimInput {
  left:  boolean;
  right: boolean;
  jump:  boolean;
  dive:  boolean;
}

/** Entry in the recorded input log for deterministic replay. */
export interface InputLogEntry {
  /** Sim frame number (0-indexed). */
  frame: number;
  input: SimInput;
}

// ---------------------------------------------------------------------------
// Hero state
// ---------------------------------------------------------------------------

export type HeroMotionState = 'ground' | 'air' | 'dive' | 'slide' | 'getup';

export interface HeroState {
  /** Centre x in arena coordinates (px). */
  x: number;
  /** Feet y; equals FLOOR_Y when on the ground (px). */
  y: number;
  /** Horizontal velocity (px/s, positive = right). */
  vx: number;
  /** Vertical velocity (px/s, positive = down). */
  vy: number;
  /** Last committed facing direction (1 = right, −1 = left). */
  facing: 1 | -1;
  motionState: HeroMotionState;
  /** Time remaining in the dive lunge phase (s). */
  diveTimer: number;
  /** Time remaining in the belly slide phase (s). */
  slideTimer: number;
  /** Time remaining in the get-up phase (s). */
  getupTimer: number;
  /** Dive cooldown; 0 means available (s). */
  diveCooldown: number;
  /** Edge-detection: was jump pressed on the PREVIOUS frame? */
  prevJump: boolean;
  /** Edge-detection: was dive pressed on the PREVIOUS frame? */
  prevDive: boolean;
}

// ---------------------------------------------------------------------------
// Item state
// ---------------------------------------------------------------------------

export interface ItemState {
  id: number;
  type: ItemType;
  path: PathType;
  /** Sim elapsed time when this item was spawned (s). */
  spawnTime: number;
  /** Planned flight duration from spawn to landing (s). */
  flightTime: number;
  /** Chef x at throw time. */
  startX: number;
  /** Food launch y. */
  startY: number;
  /** Planned landing x. */
  targetX: number;
  /** Planned landing y (= FLOOR_Y). */
  targetY: number;
  /** Constant horizontal component (px/s). */
  vx: number;
  /** Initial vertical velocity at spawn (px/s, negative = upward). */
  vy0: number;
  /** Gravity for this item (px/s²). */
  gravity: number;
  /** Current centre x (px). */
  x: number;
  /** Current centre y (px). */
  y: number;
  /** Current vertical velocity at this instant (px/s). */
  vy: number;
  /** Time elapsed since spawn (s); used for analytical position. */
  elapsed: number;
  /** True once the item was successfully caught. */
  caught: boolean;
  /** True once the item reached FLOOR_Y without being caught. */
  landed: boolean;
  /** Bomb only: true if it already hit the hero (prevents double-hit). */
  hitHero: boolean;
  // Phase 2 extension: spawnedFromCeiling (surprise bomb) — not used in phase 1.
  spawnedFromCeiling: boolean;
}

// ---------------------------------------------------------------------------
// Director state
// ---------------------------------------------------------------------------

/** A throw that has been decided and is waiting for the wind-up to finish. */
export interface PendingThrow {
  items: Array<{
    type: ItemType;
    targetX: number;
    flightTime: number;
  }>;
  isFeint: boolean;
}

/** Phase 2 director extension points (not implemented in phase 1). */
export interface Phase2DirectorHooks {
  bossAmukScheduled: boolean;
  bossAmukTimer: number;
  bossAmukActive: boolean;
  bossThrowCount: number;
  abangTehActive: boolean;
  surpriseBombTimer: number;
}

export interface DirectorState {
  chefX: number;
  chefFacing: 1 | -1;
  walkTargetX: number;
  walkTimer: number;

  /** Time until the next throw (or wind-up start) begins (s). */
  throwTimer: number;
  /** Wind-up countdown; > 0 = winding up, 0 = no active wind-up (s). */
  windupTimer: number;
  pendingThrow: PendingThrow | null;

  /** Golden roti independent timer (s). */
  goldenRotiTimer: number;
  /** True after GOLDEN_ROTI_MIN_DELAY seconds have passed. */
  goldenRotiEligible: boolean;
  /** True while a golden roti is airborne (at most one at a time). */
  goldenRotiAirborne: boolean;

  /** Phase 2 extension (not implemented). */
  phase2: Phase2DirectorHooks;
}

// ---------------------------------------------------------------------------
// Score / lives state
// ---------------------------------------------------------------------------

export interface ScoreState {
  score: number;
  /** Current consecutive-catch streak. */
  combo: number;
  /** Highest combo streak in this run. */
  maxCombo: number;
  lives: number;
  /** Invulnerability countdown; > 0 = cannot lose a life (s). */
  invulnerableTimer: number;
  /** Number of filled Boss Marah meter segments (0–3). */
  marahSegments: number;
  /** Next score multiple of LIFE_MILESTONE that awards a life. */
  nextLifeMilestone: number;
}

// ---------------------------------------------------------------------------
// Full simulation state
// ---------------------------------------------------------------------------

export interface SimState {
  frame: number;
  elapsedS: number;
  level: number;      // integer 1–10
  gameOver: boolean;

  hero: HeroState;
  items: ItemState[];
  director: DirectorState;
  score: ScoreState;

  inputLog: InputLogEntry[];

  mode: GameMode;

  /** Phase 3: unlocked flag. */
  pasarMalamUnlocked: boolean;
  /** Phase 3: whether the unlock event has been emitted. */
  pasarMalamUnlockSeen: boolean;
}

// ---------------------------------------------------------------------------
// Events
// ---------------------------------------------------------------------------

export type GameEvent =
  | { kind: 'catch';          itemId: number; itemType: ItemType; points: number; newScore: number; perfect: boolean; comboStreak: number }
  | { kind: 'perfect';        itemId: number; bonus: number }
  | { kind: 'drop';           itemId: number; itemType: ItemType; marahSegments: number }
  | { kind: 'bomb_touch';     itemId: number }
  | { kind: 'bomb_blast';     itemId: number; hitHero: boolean }
  | { kind: 'life_lost';      livesRemaining: number; cause: 'bomb_touch' | 'bomb_blast' | 'marah_full' }
  | { kind: 'extra_life';     lives: number }
  | { kind: 'milestone_bonus'; points: number; newScore: number }
  | { kind: 'level_up';       level: number }
  | { kind: 'combo_tier';     tier: 2 | 3; streak: number }
  | { kind: 'game_over';      finalScore: number; maxCombo: number }
  | { kind: 'marah_fill';     segments: number }
  | { kind: 'marah_reset' }
  | { kind: 'golden_roti_spawn'; itemId: number }
  | { kind: 'windup';         chefX: number; isFeint: boolean }
  | { kind: 'pasar_malam_unlock' }   // phase 3 hook
  | { kind: 'boss_amuk_start' }      // phase 2 hook
  | { kind: 'boss_amuk_end';  allCaught: boolean }; // phase 2 hook

// ---------------------------------------------------------------------------
// Bot interface (for task 22, used in tests here)
// ---------------------------------------------------------------------------

/** Read-only view of the state passed to bots each step. */
export type BotStateView = Readonly<SimState>;

/** A bot reads the game state and returns input for the current frame. */
export interface Bot {
  decide(state: BotStateView): SimInput;
}

// ---------------------------------------------------------------------------
// Public sim interface
// ---------------------------------------------------------------------------

/** Debug commands available when ?debug=1 is active. */
export interface SimDebug {
  setLevel(level: number): void;
  spawnItem(type: ItemType, targetX: number): void;
  giveScore(points: number): void;
}

export interface Sim {
  /** Advance one fixed timestep (1/120 s) and return all events that occurred. */
  step(input: SimInput): GameEvent[];
  readonly state: Readonly<SimState>;
  readonly debug: SimDebug;
}
