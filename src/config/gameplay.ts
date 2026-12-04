/**
 * Every gameplay number lives here (AGENTS.md §8, SPEC §5.1, 6, 7).
 * All values are starting values; task 22 (difficulty tuning) may change them.
 * Phase 2 and 3 numbers are marked with comments and left as placeholders.
 */

// ---------------------------------------------------------------------------
// Sim timestep (SPEC §15.3)
// ---------------------------------------------------------------------------

/** Fixed physics timestep in seconds (120 Hz). */
export const SIM_DT = 1 / 120;

// ---------------------------------------------------------------------------
// Arena layout (SPEC §3)
// ---------------------------------------------------------------------------

/** Logical arena width at 16:9. */
export const ARENA_WIDTH = 640;
/** Logical arena height. */
export const ARENA_HEIGHT = 360;
/** Y coordinate of the floor line (hero's feet). */
export const FLOOR_Y = 304;
/** Y range of the counter platform (top, bottom). */
export const COUNTER_PLATFORM_TOP = 150;
export const COUNTER_PLATFORM_BOTTOM = 200;
/** Counter platform centre Y (food spawn Y base). */
export const COUNTER_CENTRE_Y = (COUNTER_PLATFORM_TOP + COUNTER_PLATFORM_BOTTOM) / 2; // 175

// ---------------------------------------------------------------------------
// Hero movement (SPEC §5.1)
// ---------------------------------------------------------------------------

/** Maximum horizontal run speed (px/s). */
export const HERO_MAX_SPEED = 220;
/** Ground acceleration (px/s²). */
export const HERO_ACCEL = 1600;
/** Ground deceleration (px/s²). */
export const HERO_DECEL = 2200;
/** Air control factor (fraction of ground acceleration). */
export const HERO_AIR_CONTROL = 0.8;

/** Jump initial vertical velocity (px/s, upward = negative).
 *  Tuned against the real 1/120 s integrator (semi-implicit Euler) so the
 *  measured apex is 44.0 px and the airtime 62 frames = 0.517 s (SPEC 5.1).
 *  The analytic values (g = 1302, vy0 = -338) measure only 42.6 px at 1/120 s. */
export const HERO_GRAVITY = 1368;          // px/s²
export const HERO_JUMP_APEX = 44;          // px above standing (SPEC, measured in the sim)
export const HERO_JUMP_VY0 = -352.7;       // px/s

/** Dive lunge phase: 0.25 s at 400 px/s, then slide 0.35 s, then get-up 0.15 s. */
export const DIVE_LUNGE_TIME = 0.25;       // s
export const DIVE_LUNGE_SPEED = 400;       // px/s
export const DIVE_SLIDE_TIME = 0.35;       // s
export const DIVE_GETUP_TIME = 0.15;       // s
export const DIVE_TOTAL_TIME = DIVE_LUNGE_TIME + DIVE_SLIDE_TIME + DIVE_GETUP_TIME; // 0.75 s
/** Cooldown measured from dive start. */
export const DIVE_COOLDOWN = 1.0;          // s

// ---------------------------------------------------------------------------
// Tray and hero collision (SPEC §6.1)
// ---------------------------------------------------------------------------

/** Tray width in px. */
export const TRAY_WIDTH = 30;
export const TRAY_HALF_WIDTH = TRAY_WIDTH / 2; // 15

/** Tray top surface offset above hero's feet (y_tray = heroY − this). */
export const TRAY_Y_OFFSET = 24;           // px

/** Vertical tolerance for catch detection (±px around tray surface). */
export const CATCH_TOLERANCE_Y = 4;        // px (SPEC §6.1)

/** Centre-third width of the tray for perfect catch (SPEC §6.1). */
export const PERFECT_ZONE_WIDTH = 10;      // px
export const PERFECT_ZONE_HALF = PERFECT_ZONE_WIDTH / 2; // 5

/** Item size (px, square). */
export const ITEM_SIZE = 24;
export const ITEM_HALF_SIZE = ITEM_SIZE / 2; // 12

/** Hero body half-width for bomb touch detection. */
export const HERO_BODY_HALF_WIDTH = 10;    // px
/** Effective horizontal half-width for bomb touch (max of body and tray). */
export const BOMB_TOUCH_HALF_WIDTH = Math.max(HERO_BODY_HALF_WIDTH, TRAY_HALF_WIDTH); // 15
/** Hero total height for bomb vertical check (feet to tray top). */
export const HERO_TOTAL_HEIGHT = TRAY_Y_OFFSET + ITEM_HALF_SIZE; // 36

/** Floor blast radius for bomb explosion (SPEC §6.3). */
export const BOMB_BLAST_RADIUS = 26;       // px

// ---------------------------------------------------------------------------
// Scoring and combo (SPEC §6.2)
// ---------------------------------------------------------------------------

/** Combo streak threshold for x2 multiplier. */
export const COMBO_TIER2_THRESHOLD = 5;
/** Combo streak threshold for x3 multiplier. */
export const COMBO_TIER3_THRESHOLD = 10;
/** Perfect catch bonus points. */
export const PERFECT_BONUS = 10;

// ---------------------------------------------------------------------------
// Lives and Boss Marah meter (SPEC §6.3)
// ---------------------------------------------------------------------------

/** Starting lives. */
export const STARTING_LIVES = 3;
/** Maximum lives. */
export const MAX_LIVES = 5;
/** Score milestone for extra life (repeating). */
export const LIFE_MILESTONE = 2500;
/** Bonus points when at max lives and milestone is hit. */
export const MILESTONE_MAX_LIVES_BONUS = 250;
/** Number of Boss Marah meter segments. */
export const MARAH_SEGMENTS = 3;
/** Invulnerability duration after taking damage (s). */
export const INVULNERABLE_TIME = 1.5;      // s

// ---------------------------------------------------------------------------
// Item points (SPEC §6.4)
// ---------------------------------------------------------------------------

/** Food points by item type. */
export const ITEM_POINTS: Record<string, number> = {
  roti_canai:  10,
  roti_telur:  20,
  nasi_lemak:  30,
  satay:       40,
  teh_tarik:   50,
  golden_roti: 100,
  bomb:        0,
};

// ---------------------------------------------------------------------------
// Item flight times at level 1 (SPEC §6.4)
// Flight time divides by the speed multiplier at higher levels.
// ---------------------------------------------------------------------------

/** Base flight times at level 1 (s). */
export const ITEM_FLIGHT_TIME: Record<string, number> = {
  roti_canai:  1.7,
  roti_telur:  1.5,
  nasi_lemak:  2.3,
  satay:       1.0,
  teh_tarik:   1.9,
  golden_roti: 1.7 / 1.3,  // 1.3× speed (SPEC §6.4)
  bomb:        1.7,         // standard arc, same base as roti canai
};

// ---------------------------------------------------------------------------
// Item physics
// ---------------------------------------------------------------------------

/** Gravity for all thrown items (px/s²). Single constant; arc shape comes
 *  from flight time (long flight → high lob, short flight → line drive).
 *  Chosen so Nasi Lemak (2.3 s) reaches apex y ≈ 49 (near top of screen)
 *  and Satay (1.0 s) barely rises (line-drive feel). See sim-architecture.md. */
export const ITEM_GRAVITY = 280;           // px/s²

/** Food spawn Y (SPEC §3: counter platform centre minus throw offset). */
export const FOOD_SPAWN_Y = COUNTER_CENTRE_Y - 10; // 165

/** Anneh Rajan's x range on the counter. */
export const CHEF_MIN_X = 64;
export const CHEF_MAX_X = 576;

/** Food spawn x offset relative to chef x (hand position). */
export const CHEF_THROW_OFFSET_X = 0;     // px (centred on chef sprite; tune in task 22)

// Teh Tarik wavy path parameters (SPEC §6.4).
export const WAVY_AMPLITUDE = 20;         // px
export const WAVY_CYCLES = 1.5;           // cycles over full flight

// ---------------------------------------------------------------------------
// Golden Roti (SPEC §6.4)
// ---------------------------------------------------------------------------

/** Minimum time before first golden roti (s). */
export const GOLDEN_ROTI_MIN_DELAY = 20;
/** Interval range: 50-70 s between appearances. */
export const GOLDEN_ROTI_INTERVAL_MIN = 50;
export const GOLDEN_ROTI_INTERVAL_MAX = 70;

// ---------------------------------------------------------------------------
// Level system (SPEC §7.1)
// ---------------------------------------------------------------------------

/** Level duration in seconds. */
export const LEVEL_DURATION = 30;         // s
/** Maximum level. */
export const MAX_LEVEL = 10;

// Values at key levels (L1, L5, L10) for linear interpolation.
// Bomb-share and double-throw use separate step-change overrides.

/** Throw interval (s) at key levels. */
export const THROW_INTERVAL_L1 = 1.2;
export const THROW_INTERVAL_L5 = 0.8;
export const THROW_INTERVAL_L10 = 0.45;

/** Flight speed multiplier (flight times divide by this). */
export const SPEED_MULT_L1 = 1.0;
export const SPEED_MULT_L5 = 1.25;
export const SPEED_MULT_L10 = 1.6;

/** Bomb fraction of throws (0–1). */
export const BOMB_SHARE_L1 = 0.05;
export const BOMB_SHARE_L5 = 0.15;
export const BOMB_SHARE_L10 = 0.25;

/** Double-throw chance (0–1); step changes apply (see SPEC §7.1 notes). */
export const DOUBLE_THROW_L4 = 0.15;     // step at L4
export const DOUBLE_THROW_L5 = 0.20;
export const DOUBLE_THROW_L10 = 0.35;

/** Feint chance (0–1); step changes apply (see SPEC §7.1 notes). */
export const FEINT_L6 = 0.10;            // step at L6
export const FEINT_L10 = 0.15;

/** Chef walk speed (px/s) at key levels. */
export const CHEF_SPEED_L1 = 90;
export const CHEF_SPEED_L5 = 150;
export const CHEF_SPEED_L10 = 220;

/** Sudden reversal chance at key levels. */
export const CHEF_REVERSAL_L1 = 0.20;
export const CHEF_REVERSAL_L5 = 0.30;
export const CHEF_REVERSAL_L10 = 0.45;

/** Max airborne items by level range. */
export const AIRBORNE_CAP_L1_3 = 4;
export const AIRBORNE_CAP_L4_7 = 6;
export const AIRBORNE_CAP_L8_10 = 8;

/** Chef walk direction change interval range (s). */
export const CHEF_WALK_TIMER_MIN = 0.4;
export const CHEF_WALK_TIMER_MAX = 1.2;

/** After L10: bomb share increases by this fraction per 30 s, capped at 0.30. */
export const POST_L10_BOMB_INCREMENT = 0.01;
export const POST_L10_BOMB_CAP = 0.30;

// ---------------------------------------------------------------------------
// Item weights (SPEC §7.2, relative, golden roti excluded)
// ---------------------------------------------------------------------------

/** Item weights at L1, L5, L10. Bomb weight is handled via bomb share; use 0 here. */
export const ITEM_WEIGHTS_L1: Record<string, number> = {
  roti_canai:  45,
  roti_telur:  25,
  nasi_lemak:  15,
  satay:        5,
  teh_tarik:    5,
};

export const ITEM_WEIGHTS_L5: Record<string, number> = {
  roti_canai:  25,
  roti_telur:  22,
  nasi_lemak:  18,
  satay:       12,
  teh_tarik:    8,
};

export const ITEM_WEIGHTS_L10: Record<string, number> = {
  roti_canai:  15,
  roti_telur:  18,
  nasi_lemak:  18,
  satay:       14,
  teh_tarik:   10,
};

// ---------------------------------------------------------------------------
// Director / fairness (SPEC §7.3, 7.4)
// ---------------------------------------------------------------------------

/** Landing target near-hero probability. */
export const TARGET_NEAR_HERO_PROB = 0.60;
/** Radius around hero for "near" target. */
export const TARGET_NEAR_RADIUS = 120;    // px

/** Hero reach for fairness constraint 7.4.1:
 *  |target − heroX| ≤ runSpeed × (flightTime − 0.25) + diveReach */
export const FAIRNESS_WIND_UP_TIME = 0.25; // s
export const FAIRNESS_DIVE_REACH = DIVE_LUNGE_SPEED * DIVE_LUNGE_TIME; // 100 px

/** Stretch throw probability (L5+): up to 10% need a dive. */
export const STRETCH_THROW_PROB = 0.10;

/** Bomb proximity constraint 7.4.2 (px). */
export const BOMB_PROXIMITY_X = 32;       // px
export const BOMB_PROXIMITY_T = 0.35;     // s (time window)

/** Item arena landing margin (px from each side). */
export const ITEM_LAND_MARGIN = 32;       // px

/** Max retries for target fairness checks. */
export const FAIRNESS_RETRIES = 20;

// ---------------------------------------------------------------------------
// Phase 2 placeholders (not implemented — section 8)
// ---------------------------------------------------------------------------

/** Phase 2: Boss Amuk first eligibility (s). */
export const BOSS_AMUK_FIRST_ELIGIBLE = 60;    // s
/** Phase 2: Boss Amuk scheduling interval range (s). */
export const BOSS_AMUK_INTERVAL_MIN = 45;
export const BOSS_AMUK_INTERVAL_MAX = 75;
/** Phase 2: Boss Amuk burst object count. */
export const BOSS_AMUK_BURST_COUNT = 5;
/** Phase 2: Boss Amuk burst throw interval (s). */
export const BOSS_AMUK_BURST_INTERVAL = 0.35;
/** Phase 2: Abang Teh joins at this elapsed time (s). */
export const ABANG_TEH_JOIN_TIME = 30;
/** Phase 2: Teh Tarik puddle duration (s). */
export const PUDDLE_DURATION = 5.0;
/** Phase 2: puddle width (px). */
export const PUDDLE_WIDTH = 40;
/** Phase 2: puddle friction multiplier. */
export const PUDDLE_FRICTION = 0.25;

// ---------------------------------------------------------------------------
// Phase 3 placeholders (not implemented — section 9.1)
// ---------------------------------------------------------------------------

/** Phase 3: Pasar Malam unlock score threshold. */
export const PASAR_MALAM_UNLOCK_SCORE = 2000;
/** Phase 3: Durian stun duration (s). */
export const DURIAN_STUN_TIME = 1.0;
/** Phase 3: Cili padi reverse duration (s). */
export const CILI_PADI_REVERSE_TIME = 3.0;
/** Phase 3: Rain event interval range (s). */
export const RAIN_INTERVAL_MIN = 60;
export const RAIN_INTERVAL_MAX = 90;
/** Phase 3: Rain event duration (s). */
export const RAIN_DURATION = 8.0;
/** Phase 3: Rain floor friction multiplier. */
export const RAIN_FRICTION = 0.30;
