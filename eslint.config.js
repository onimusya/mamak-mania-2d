import js from '@eslint/js';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist/', 'node_modules/', 'coverage/', 'test-results/', 'playwright-report/', '.worktrees/', '.research/', 'assets/_raw/', 'progress/evidence/'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ['**/*.{ts,js,mjs}'],
    languageOptions: { globals: { ...globals.browser, ...globals.node } },
    rules: {
      '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
    },
  },
  {
    // SPEC 15.3: the simulation is pure TypeScript. It must never import Phaser,
    // and it must never reach into the layers that read its state.
    files: ['src/sim/**/*.ts'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            { group: ['phaser', 'phaser/*'], message: 'src/sim must stay pure TypeScript: no Phaser imports (AGENTS.md section 8).' },
            { group: ['**/scenes/**', '**/render/**', '**/ui/**', '**/input/**', '**/audio/**'], message: 'src/sim must not import rendering, UI, input or audio code.' },
          ],
        },
      ],
    },
  },
);
