import { expect, test, type ConsoleMessage } from '@playwright/test';

/** Expected logical width per Playwright project (SPEC sections 3 and 16.2). Height is always 360. */
const EXPECTED_WIDTH: Record<string, number> = {
  'desktop-1080': 640,
  'desktop-720-chromium': 640,
  'desktop-720-firefox': 640,
  'desktop-720-webkit': 640,
  'iphone-14-landscape': 794,
  'pixel-7-landscape': 863,
  'iphone-14-portrait': 640,
};

/** Exact integer canvas scale expected where the viewport is a multiple of 640x360. */
const EXPECTED_INTEGER_SCALE: Record<string, number> = {
  'desktop-1080': 3,
  'desktop-720-chromium': 2,
  'desktop-720-firefox': 2,
  'desktop-720-webkit': 2,
};

/**
 * Browser and engine noise that is not produced by our code. Anything else, including any
 * Phaser warning about our own setup, fails the test.
 * - Chromium headless (software GL) reports ReadPixels stalls from the driver.
 * - Firefox warns about premultiplied-alpha texture uploads done inside Phaser's renderer.
 * - Firefox warns that Phaser's WebAudio context starts before a user gesture; the audio
 *   manager (phase 2) resumes it on the first input.
 */
const KNOWN_ENGINE_NOISE: RegExp[] = [
  /GL Driver Message \(OpenGL, Performance, GL_CLOSE_PATH_NV, High\): GPU stall due to ReadPixels/,
  /WebGL warning: texImage: Alpha-premult and y-flip are deprecated for non-DOM-Element uploads/,
  /An AudioContext was prevented from starting automatically/,
];

test('boots, shows a canvas at the right logical size, and logs no errors or warnings', async ({ page }, testInfo) => {
  const name = testInfo.project.name;
  const problems: string[] = [];
  page.on('console', (msg: ConsoleMessage) => {
    if ((msg.type() === 'error' || msg.type() === 'warning') && !KNOWN_ENGINE_NOISE.some((re) => re.test(msg.text()))) problems.push(`console.${msg.type()}: ${msg.text()}`);
  });
  page.on('pageerror', (err) => problems.push(`pageerror: ${err.message}`));
  page.on('requestfailed', (req) => problems.push(`requestfailed: ${req.url()}`));

  await page.goto('?debug=1&seed=42');
  await page.waitForFunction(() => window.__MAMAK__?.ready === true);

  await expect(page.locator('canvas')).toHaveCount(1);

  const snap = await page.evaluate(() => window.__MAMAK__!.snapshot());
  const expectedWidth = EXPECTED_WIDTH[name];
  expect(expectedWidth, `no expected width for project ${name}`).toBeDefined();

  expect(snap.logical.height).toBe(360);
  expect(Math.abs(snap.logical.width - expectedWidth!)).toBeLessThanOrEqual(1);
  expect(snap.canvas.width).toBe(snap.logical.width);
  expect(snap.canvas.height).toBe(360);
  expect(snap.scene).toBe('Boot');
  expect(snap.seed).toBe(42);
  expect(snap.commit).toMatch(/^([0-9a-f]{40}|unknown)$/);

  const scale = EXPECTED_INTEGER_SCALE[name];
  if (scale !== undefined) {
    expect(snap.canvas.cssWidth).toBe(640 * scale);
    expect(snap.canvas.cssHeight).toBe(360 * scale);
  }

  await testInfo.attach('snapshot', { body: JSON.stringify(snap, null, 2), contentType: 'application/json' });
  expect(problems).toEqual([]);
});

test('debug hook is absent without ?debug=1', async ({ page }) => {
  await page.goto('');
  await page.waitForSelector('canvas');
  expect(await page.evaluate(() => window.__MAMAK__)).toBeUndefined();
});
