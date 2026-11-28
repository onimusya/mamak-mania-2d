export interface DebugParams {
  readonly enabled: boolean;
  readonly seed: number;
}

function randomSeed(): number {
  return Math.floor(Math.random() * 2 ** 32);
}

/**
 * Reads `?debug=1` and `?seed=<uint32>`. The debug hook is on with `?debug=1` or in an
 * E2E build (`VITE_E2E=1`). A seed given in the URL is honoured only when the hook is on.
 */
export function parseDebugParams(search: string, e2eBuild: boolean): DebugParams {
  const params = new URLSearchParams(search);
  const enabled = e2eBuild || params.get('debug') === '1';
  const rawSeed = params.get('seed');
  const parsed = rawSeed !== null && /^\d+$/.test(rawSeed) ? Number(rawSeed) : NaN;
  const seed = enabled && Number.isSafeInteger(parsed) && parsed <= 0xffffffff ? parsed : randomSeed();
  return { enabled, seed };
}
