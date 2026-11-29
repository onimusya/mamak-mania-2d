import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

// The asset pipeline (scripts/assets) is Python. Its unit tests live in tests/assets and use unittest;
// this wrapper runs them inside `npm test` so one command covers the repo. Without Python and its
// packages the wrapper skips locally and fails in CI, where setup-python installs them.
const repoRoot = fileURLToPath(new URL('../..', import.meta.url));

function findPython(): string | null {
  const candidates = [process.env['PYTHON'], 'python', 'python3'].filter((c): c is string => Boolean(c));
  for (const candidate of candidates) {
    const probe = spawnSync(candidate, ['-c', 'import numpy, PIL, scipy'], { encoding: 'utf8' });
    if (probe.status === 0) return candidate;
  }
  return null;
}

const python = findPython();
const requiredInCi = process.env['CI'] === 'true';

describe('asset pipeline (scripts/assets, 9 checks, process, preview)', () => {
  it('passes the Python unit tests in tests/assets', (ctx) => {
    if (python === null) {
      if (requiredInCi) throw new Error('Python 3.10+ with numpy, Pillow and scipy is required: pip install -r scripts/assets/requirements.txt');
      ctx.skip();
      return;
    }
    const run = spawnSync(python, ['-m', 'unittest', 'discover', '-s', 'tests/assets', '-p', 'test_*.py'], {
      cwd: repoRoot,
      encoding: 'utf8',
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    });
    // unittest writes its report to stderr.
    expect(run.status, `${run.stdout}\n${run.stderr}`).toBe(0);
  }, 240_000);
});
