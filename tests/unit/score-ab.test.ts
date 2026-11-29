import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const script = 'scripts/critic/score-ab.mjs';
const keys = 'tests/fixtures/ab/keys';

describe('score-ab.mjs', () => {
  it('scores the fixture: 2 of 3 judges preferring ours passes, anything less fails', () => {
    const dir = mkdtempSync(join(tmpdir(), 'score-ab-'));
    try {
      const out = join(dir, 'result.json');
      const run = spawnSync('node', [script, '--answers', 'tests/fixtures/ab/answers.json', '--keys', keys, '--out', out], { encoding: 'utf8' });
      expect(run.status).toBe(1); // pair 2 and 3 fail, so the overall result fails
      const result = JSON.parse(readFileSync(out, 'utf8')) as { result: string; pairs: Array<{ pair: string; oursVotes: number; referenceVotes: number; ties: number; result: string }> };
      const byPair = Object.fromEntries(result.pairs.map((p) => [p.pair, p]));
      // pair-fixture01: ours is A, judges said A, A, B -> 2 for ours.
      expect(byPair['pair-fixture01']).toMatchObject({ oursVotes: 2, referenceVotes: 1, ties: 0, result: 'PASS' });
      // pair-fixture02: ours is B, judges said A, tie, A -> 0 for ours.
      expect(byPair['pair-fixture02']).toMatchObject({ oursVotes: 0, referenceVotes: 2, ties: 1, result: 'FAIL' });
      // pair-fixture03: ours is A, judges said A, B, tie -> 1 for ours.
      expect(byPair['pair-fixture03']).toMatchObject({ oursVotes: 1, referenceVotes: 1, ties: 1, result: 'FAIL' });
      expect(result.result).toBe('FAIL');
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it('rejects an answers file that does not have exactly 3 judges', () => {
    const run = spawnSync('node', [script, '--answers', 'tests/fixtures/ab/answers.json', '--keys', keys, '--judges', '4', '--need', '2'], { encoding: 'utf8' });
    expect(run.status).toBe(2);
    expect(run.stderr).toContain('expected 4 judge answers');
  });
});
