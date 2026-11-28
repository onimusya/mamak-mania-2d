import { describe, expect, it } from 'vitest';
import { logicalSizeFor } from '../../src/config/display';

describe('logicalSizeFor', () => {
  it('uses 640x360 at 16:9', () => {
    expect(logicalSizeFor(1280, 720)).toEqual({ width: 640, height: 360 });
    expect(logicalSizeFor(1920, 1080)).toEqual({ width: 640, height: 360 });
  });

  it('extends the width on wide phone screens', () => {
    expect(logicalSizeFor(750, 340).width).toBe(794);
    expect(logicalSizeFor(863, 360).width).toBe(863);
  });

  it('clamps to 640 for narrow screens and 864 for ultra-wide screens', () => {
    expect(logicalSizeFor(1024, 768).width).toBe(640);
    expect(logicalSizeFor(390, 664).width).toBe(640);
    expect(logicalSizeFor(3840, 1080).width).toBe(864);
  });

  it('falls back to 640x360 for unusable viewports', () => {
    expect(logicalSizeFor(0, 0)).toEqual({ width: 640, height: 360 });
    expect(logicalSizeFor(Number.NaN, 720)).toEqual({ width: 640, height: 360 });
  });
});
