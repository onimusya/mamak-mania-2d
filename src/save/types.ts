/**
 * save/types.ts — Save schema types from SPEC §13.
 *
 * Type declarations only. Task 14 builds the storage layer (localStorage,
 * validation, corruption handling, in-memory fallback). No imports from
 * Phaser, DOM, sim, or other modules are needed here.
 *
 * localStorage key: "mamak-mania:v1"
 */

/** A single high-score entry (SPEC §13). */
export interface ScoreEntry {
  /** 3-character uppercase initials, validated to [A-Z0-9]{3}. */
  initials: string;
  score: number;
  maxCombo: number;
  /** ISO 8601 date string. */
  date: string;
}

/** Per-mode high-score table (top 10). */
export interface HighScores {
  mamak:      ScoreEntry[];
  pasarMalam: ScoreEntry[];
}

/** Unlocked game modes. */
export interface Unlocks {
  /** True once a single Mamak run first reaches 2,000 points (SPEC §9). */
  pasarMalam: boolean;
}

/** Persistent settings (SPEC §13). */
export interface Settings {
  /** Music volume 0–1. */
  music: number;
  /** SFX volume 0–1. */
  sfx: number;
  /** Voice callout volume 0–1. */
  voice: number;
  /** Screen shake enabled. */
  screenShake: boolean;
  /** Reduced motion preference. */
  reduceMotion: 'system' | 'on' | 'off';
  /** Haptic feedback (Android). */
  haptics: boolean;
  /** Touch button size. */
  buttonSize: 'normal' | 'large';
}

/** One-time flags. */
export interface SaveFlags {
  tutorialDone:   boolean;
  unlockSeen:     boolean;
}

/** Root save data stored at "mamak-mania:v1". */
export interface SaveData {
  version: 1;
  highScores: HighScores;
  unlocks:    Unlocks;
  settings:   Settings;
  flags:      SaveFlags;
}

/** Default settings value (used by task 14 when resetting). */
export const DEFAULT_SETTINGS: Settings = {
  music:        0.8,
  sfx:          1.0,
  voice:        1.0,
  screenShake:  true,
  reduceMotion: 'system',
  haptics:      true,
  buttonSize:   'normal',
};

/** Default save data (used by task 14 when no save exists or data is corrupt). */
export const DEFAULT_SAVE_DATA: SaveData = {
  version: 1,
  highScores: { mamak: [], pasarMalam: [] },
  unlocks:    { pasarMalam: false },
  settings:   DEFAULT_SETTINGS,
  flags:      { tutorialDone: false, unlockSeen: false },
};
