import Phaser from 'phaser';
import { LOGICAL_HEIGHT, logicalSizeFor } from './config/display';
import { installDebugHook } from './debug/hook';
import { parseDebugParams } from './debug/params';
import { BootScene } from './scenes/BootScene';

const initial = logicalSizeFor(window.innerWidth, window.innerHeight);

const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: initial.width,
  height: initial.height,
  backgroundColor: '#000000',
  pixelArt: true,
  banner: false,
  scale: {
    // FIT gives exact integer scale at 1280x720 (x2) and 1920x1080 (x3); other sizes scale
    // to fit and pixelArt keeps the sampling nearest-neighbour. Width follows the aspect ratio.
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
  scene: [BootScene],
});

// The logical width depends on the screen aspect ratio, so follow window and phone rotation changes.
const syncLogicalSize = (): void => {
  const next = logicalSizeFor(window.innerWidth, window.innerHeight);
  if (next.width !== game.scale.width || next.height !== LOGICAL_HEIGHT) {
    game.scale.setGameSize(next.width, next.height);
  }
};
window.addEventListener('resize', syncLogicalSize);
window.addEventListener('orientationchange', syncLogicalSize);

const debug = parseDebugParams(window.location.search, import.meta.env.VITE_E2E === '1');
if (debug.enabled) installDebugHook(game, debug.seed);
