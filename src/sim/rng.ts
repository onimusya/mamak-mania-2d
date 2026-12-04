/**
 * sim/rng.ts — mulberry32 seeded PRNG (public domain, Tommy Ettinger).
 *
 * Chosen over sfc32 because a single 32-bit seed maps 1:1 to the ?seed=
 * URL parameter and the save schema, keeping replay trivial.
 * See docs/research/sim-architecture.md for the full comparison.
 */

/** Returns a function that produces uniform float values in [0, 1). */
export function mulberry32(seed: number): () => number {
  let s = seed >>> 0;
  return (): number => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Returns a random integer in [min, max] (inclusive). */
export function randInt(rng: () => number, min: number, max: number): number {
  return Math.floor(rng() * (max - min + 1)) + min;
}

/** Returns a random float in [min, max). */
export function randFloat(rng: () => number, min: number, max: number): number {
  return rng() * (max - min) + min;
}

/** Returns true with probability `prob` (0–1). */
export function randBool(rng: () => number, prob: number): boolean {
  return rng() < prob;
}

/**
 * Weighted random pick from a list of [value, weight] pairs.
 * Weights need not sum to 1; they are relative.
 * Returns the value, or the first entry's value if the list is empty.
 */
export function weightedPick<T>(
  rng: () => number,
  entries: ReadonlyArray<readonly [T, number]>,
): T {
  if (entries.length === 0) throw new Error('weightedPick: empty entries');
  let total = 0;
  for (const [, w] of entries) total += w;
  let r = rng() * total;
  for (const [value, weight] of entries) {
    r -= weight;
    if (r <= 0) return value;
  }
  // Floating-point rounding fallback: return last entry.
  const last = entries[entries.length - 1];
  if (last === undefined) throw new Error('weightedPick: undefined last entry');
  return last[0];
}
