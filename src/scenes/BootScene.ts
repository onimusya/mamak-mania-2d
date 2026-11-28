import Phaser from 'phaser';
import { ARENA_WIDTH } from '../config/display';
import { en } from '../i18n/en';

const COLOR_BG = 0x1b1424;
const COLOR_FRAME = 0xf2b134;
const COLOR_ARENA = 0x3a2a4d;

/** Placeholder scene: fills the logical screen and marks the 640 px arena. */
export class BootScene extends Phaser.Scene {
  constructor() {
    super('Boot');
  }

  create(): void {
    this.build();
    this.scale.on(Phaser.Scale.Events.RESIZE, this.build, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, this.build, this));
  }

  private build(): void {
    this.children.removeAll(true);
    const { width, height } = this.scale;
    const arenaX = Math.round((width - ARENA_WIDTH) / 2);

    this.add.rectangle(0, 0, width, height, COLOR_BG).setOrigin(0, 0);
    this.add.rectangle(arenaX, 0, ARENA_WIDTH, height, COLOR_ARENA).setOrigin(0, 0);
    this.add.rectangle(0, 0, width, height).setOrigin(0, 0).setStrokeStyle(2, COLOR_FRAME);

    const textStyle = { fontFamily: 'monospace', color: '#ffffff' };
    this.add.text(width / 2, height / 2 - 16, en.title, { ...textStyle, fontSize: '32px' }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, `${en.bootPlaceholder} ${width}x${height}`, { ...textStyle, fontSize: '16px' }).setOrigin(0.5);
  }
}
