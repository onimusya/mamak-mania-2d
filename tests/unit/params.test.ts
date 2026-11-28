import { describe, expect, it } from 'vitest';
import { parseDebugParams } from '../../src/debug/params';

describe('parseDebugParams', () => {
  it('is off by default', () => {
    expect(parseDebugParams('', false).enabled).toBe(false);
    expect(parseDebugParams('?debug=0', false).enabled).toBe(false);
  });

  it('turns on with ?debug=1 or an E2E build', () => {
    expect(parseDebugParams('?debug=1', false).enabled).toBe(true);
    expect(parseDebugParams('', true).enabled).toBe(true);
  });

  it('honours ?seed= only when debug is on', () => {
    expect(parseDebugParams('?debug=1&seed=1234', false).seed).toBe(1234);
    const ignored = parseDebugParams('?seed=1234', false);
    expect(ignored.enabled).toBe(false);
    expect(Number.isSafeInteger(ignored.seed)).toBe(true);
  });

  it('rejects malformed seeds', () => {
    for (const seed of ['abc', '-5', '1.5', '99999999999']) {
      const result = parseDebugParams(`?debug=1&seed=${seed}`, false);
      expect(result.seed).not.toBe(Number(seed));
      expect(Number.isSafeInteger(result.seed)).toBe(true);
    }
  });
});
