import { execSync } from 'node:child_process';
import { defineConfig } from 'vitest/config';
import { progressPlugin } from './scripts/progress/progress-plugin.ts';

function resolveCommit(): string {
  const fromCi = process.env['GITHUB_SHA'];
  if (fromCi) return fromCi;
  try {
    return execSync('git rev-parse HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim();
  } catch {
    return 'unknown';
  }
}

const commit = resolveCommit();

const base = '/mamak-mania-2d/';

export default defineConfig({
  // GitHub Pages serves the project site under /mamak-mania-2d/ (SPEC 15.4).
  base,
  define: {
    __COMMIT_SHA__: JSON.stringify(commit),
  },
  plugins: [
    progressPlugin(base),
    {
      // Puts the commit SHA in the page source so a deployed build can be matched to a commit.
      name: 'mamak-commit-meta',
      transformIndexHtml: (html) => html.replace('%COMMIT_SHA%', commit),
    },
  ],
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 2000,
    // Phaser's loader wants real file URLs, not data: URIs, so never inline small assets.
    assetsInlineLimit: 0,
  },
  test: {
    include: ['tests/unit/**/*.test.ts'],
    environment: 'node',
  },
});
