import type Phaser from 'phaser';

export interface FrameStats {
  /** Frames Phaser has rendered since boot. */
  readonly frame: number;
  /** Phaser's smoothed frames per second. */
  readonly fps: number;
  /** Last frame time in ms. */
  readonly delta: number;
}

export interface MamakSnapshot {
  readonly commit: string;
  readonly seed: number;
  readonly scene: string;
  readonly logical: { readonly width: number; readonly height: number };
  readonly canvas: { readonly width: number; readonly height: number; readonly cssWidth: number; readonly cssHeight: number };
}

/** `window.__MAMAK__`: test hook for Playwright and critics. Present only when debug is on. */
export interface MamakDebugHook {
  readonly commit: string;
  readonly seed: number;
  readonly ready: boolean;
  snapshot(): MamakSnapshot;
  frameStats(): FrameStats;
}

declare global {
  interface Window {
    __MAMAK__?: MamakDebugHook;
  }
}

export function installDebugHook(game: Phaser.Game, seed: number): void {
  const activeScene = (): string => game.scene.getScenes(true)[0]?.scene.key ?? '';

  const hook: MamakDebugHook = {
    commit: __COMMIT_SHA__,
    seed,
    get ready(): boolean {
      return game.isBooted && activeScene() !== '';
    },
    snapshot(): MamakSnapshot {
      const canvas = game.canvas;
      const rect = canvas.getBoundingClientRect();
      return {
        commit: __COMMIT_SHA__,
        seed,
        scene: activeScene(),
        logical: { width: game.scale.width, height: game.scale.height },
        canvas: { width: canvas.width, height: canvas.height, cssWidth: rect.width, cssHeight: rect.height },
      };
    },
    frameStats(): FrameStats {
      return { frame: game.getFrame(), fps: game.loop.actualFps, delta: game.loop.delta };
    },
  };

  window.__MAMAK__ = hook;
}
