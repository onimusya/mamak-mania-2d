/**
 * Display setup (SPEC section 3). Height is fixed at 360 logical px. Width follows the
 * screen aspect ratio between 640 (16:9) and 864 (2.4:1). Narrower screens keep 640 and
 * letterbox, wider screens keep 864 and pillarbox; Phaser's FIT mode does the boxing.
 */
export const LOGICAL_HEIGHT = 360;
export const MIN_LOGICAL_WIDTH = 640;
export const MAX_LOGICAL_WIDTH = 864;
/** The central play area. Food, bombs and the hero never leave it. */
export const ARENA_WIDTH = 640;

export interface LogicalSize {
  readonly width: number;
  readonly height: number;
}

export function logicalSizeFor(viewportWidth: number, viewportHeight: number): LogicalSize {
  const valid = Number.isFinite(viewportWidth) && Number.isFinite(viewportHeight) && viewportWidth > 0 && viewportHeight > 0;
  const raw = valid ? Math.round((LOGICAL_HEIGHT * viewportWidth) / viewportHeight) : MIN_LOGICAL_WIDTH;
  const width = Math.min(MAX_LOGICAL_WIDTH, Math.max(MIN_LOGICAL_WIDTH, raw));
  return { width, height: LOGICAL_HEIGHT };
}
