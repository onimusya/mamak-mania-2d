/**
 * sim/bot.ts — Bot interface and reference bot implementations.
 *
 * The Bot interface is for task 22 (difficulty tuning). NaiveBot is a
 * minimal reference used in tests: it runs toward the nearest falling item
 * and jumps when the item is above its current tray height.
 *
 * Pure TypeScript, no Phaser or DOM imports (AGENTS.md §8).
 */

import type { Bot, BotStateView, ItemState, SimInput } from './types.js';
import { FLOOR_Y } from '../config/gameplay.js';

export type { Bot, BotStateView };

/**
 * NaiveBot: runs horizontally toward the nearest airborne food item.
 * Jumps if the item apex will be above the current tray (vy < 0).
 * Never dives. Used in tests and as the reference bot for task 22.
 */
export class NaiveBot implements Bot {
  decide(state: BotStateView): SimInput {
    const { hero, items } = state;

    // Find the nearest airborne food item (not a bomb, not caught/landed).
    let nearest: ItemState | null = null;
    let nearestDist = Infinity;
    for (const item of items) {
      if (item.caught || item.landed || item.type === 'bomb') continue;
      const dist = Math.abs(item.x - hero.x);
      if (dist < nearestDist) {
        nearestDist = dist;
        nearest = item;
      }
    }

    if (!nearest) {
      return { left: false, right: false, jump: false, dive: false };
    }

    const dx = nearest.targetX - hero.x;
    const left  = dx < -4;
    const right = dx > 4;

    // Jump if item is above current tray height and hero is on the ground.
    const trayY = hero.y - 24;  // TRAY_Y_OFFSET = 24
    const shouldJump = hero.y >= FLOOR_Y && nearest.y < trayY && nearest.vy < 0;

    return { left, right, jump: shouldJump, dive: false };
  }
}

/**
 * StillBot: never moves. Used in tests to verify passive behaviour.
 */
export class StillBot implements Bot {
  decide(_state: BotStateView): SimInput {
    return { left: false, right: false, jump: false, dive: false };
  }
}
