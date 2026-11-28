import { defineConfig, devices } from '@playwright/test';

const PORT = 4173;
const isCi = Boolean(process.env['CI']);

/** Viewports from SPEC section 16.2. Project names are used by the tests as keys. */
export default defineConfig({
  testDir: 'tests/e2e',
  outputDir: 'test-results',
  fullyParallel: true,
  forbidOnly: isCi,
  retries: 0,
  reporter: isCi
    ? [['list'], ['html', { open: 'never' }], ['json', { outputFile: 'test-results/results.json' }]]
    : [['list'], ['json', { outputFile: 'test-results/results.json' }]],
  use: {
    baseURL: `http://127.0.0.1:${PORT}/mamak-mania-2d/`,
    trace: 'retain-on-failure',
  },
  webServer: {
    // CI builds before this step (the tested build is the deployed build).
    command: isCi ? 'npm run preview -- --host 127.0.0.1' : 'npm run build && npm run preview -- --host 127.0.0.1',
    url: `http://127.0.0.1:${PORT}/mamak-mania-2d/`,
    reuseExistingServer: !isCi,
    timeout: 180_000,
  },
  projects: [
    {
      name: 'desktop-1080',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 },
    },
    {
      name: 'desktop-720-chromium',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 },
    },
    {
      name: 'desktop-720-firefox',
      use: { ...devices['Desktop Firefox'], viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 },
    },
    {
      name: 'desktop-720-webkit',
      use: { ...devices['Desktop Safari'], viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 },
    },
    {
      name: 'iphone-14-landscape',
      use: { ...devices['iPhone 14 landscape'], viewport: { width: 750, height: 340 }, deviceScaleFactor: 3 },
    },
    {
      name: 'pixel-7-landscape',
      use: { ...devices['Pixel 7 landscape'], viewport: { width: 863, height: 360 }, deviceScaleFactor: 2.625 },
    },
    {
      name: 'iphone-14-portrait',
      use: { ...devices['iPhone 14'], viewport: { width: 390, height: 664 }, deviceScaleFactor: 3 },
    },
  ],
});
