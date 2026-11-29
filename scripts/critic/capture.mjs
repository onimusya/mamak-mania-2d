#!/usr/bin/env node
// Captures a named screen or state from the running game with Playwright (AGENTS.md section 5).
// Uses `?debug=1&seed=<n>` and waits for window.__MAMAK__.ready, then writes a PNG and a JSON
// file with the hook snapshot, frame stats, commit and console messages next to it.
//
// Start the game first: `npm run build && npm run preview` (http://127.0.0.1:4173/mamak-mania-2d/).
//
// Usage:
//   node scripts/critic/capture.mjs --name <screen> [--viewport <name>|all] [--seed <n>] [--out <dir>]
//        [--url <url>] [--engine chromium|firefox|webkit] [--query "k=v&k2=v2"] [--press "Space,ArrowLeft"]
//        [--eval "<js run in the page after ready>"] [--wait-ms <n>] [--css-pixels] [--full-page] [--no-hook]
// Viewports (SPEC 16.2): desktop-1080, desktop-720, iphone-14-landscape, pixel-7-landscape, iphone-14-portrait.
// Output: <out>/<name>-<viewport>.png and .json (default <out> is test-results/captures, git-ignored).
// Use --no-hook for pages that are not the game (for example the progress page).

import { mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { chromium, devices, firefox, webkit } from '@playwright/test';

const ENGINES = { chromium, firefox, webkit };
const DEFAULT_URL = 'http://127.0.0.1:4173/mamak-mania-2d/';

/** Same projects as playwright.config.ts (SPEC 16.2). */
const VIEWPORTS = {
  'desktop-1080': { engine: 'chromium', device: 'Desktop Chrome', viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 },
  'desktop-720': { engine: 'chromium', device: 'Desktop Chrome', viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 },
  'iphone-14-landscape': { engine: 'webkit', device: 'iPhone 14 landscape', viewport: { width: 750, height: 340 }, deviceScaleFactor: 3 },
  'pixel-7-landscape': { engine: 'chromium', device: 'Pixel 7 landscape', viewport: { width: 863, height: 360 }, deviceScaleFactor: 2.625 },
  'iphone-14-portrait': { engine: 'webkit', device: 'iPhone 14', viewport: { width: 390, height: 664 }, deviceScaleFactor: 3 },
};

function usage(message) {
  if (message) console.error(message);
  console.error('Usage: node scripts/critic/capture.mjs --name <screen> [--viewport <name>|all] [--seed <n>] [--out <dir>] [--url <url>] [--engine <name>] [--query "k=v"] [--press "Key,Key"] [--eval "<js>"] [--wait-ms <n>] [--css-pixels] [--full-page] [--no-hook]');
  console.error(`Viewports: ${Object.keys(VIEWPORTS).join(', ')}, all`);
  process.exit(2);
}

function safeName(name) {
  return name.toLowerCase().replace(/[^a-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '');
}

async function captureOne(opts, viewportName) {
  const vp = VIEWPORTS[viewportName];
  const engine = ENGINES[opts.engine ?? vp.engine];
  const browser = await engine.launch();
  const messages = [];
  try {
    const context = await browser.newContext({ ...devices[vp.device], viewport: vp.viewport, deviceScaleFactor: vp.deviceScaleFactor });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error' || msg.type() === 'warning') messages.push({ type: msg.type(), text: msg.text() });
    });
    page.on('pageerror', (err) => messages.push({ type: 'pageerror', text: err.message }));

    const url = new URL(opts.url);
    if (!opts.noHook) {
      url.searchParams.set('debug', '1');
      url.searchParams.set('seed', String(opts.seed));
    }
    for (const [k, v] of new URLSearchParams(opts.query)) url.searchParams.set(k, v);
    await page.goto(url.toString(), { waitUntil: 'load' });

    let hook = null;
    if (!opts.noHook) {
      await page.waitForFunction(() => window.__MAMAK__?.ready === true, undefined, { timeout: 30_000 });
      for (const key of opts.press) await page.keyboard.press(key);
      if (opts.eval) await page.evaluate(opts.eval);
    }
    if (opts.waitMs > 0) await page.waitForTimeout(opts.waitMs);
    if (!opts.noHook) {
      hook = await page.evaluate(() => ({ snapshot: window.__MAMAK__?.snapshot(), frameStats: window.__MAMAK__?.frameStats() }));
    }

    mkdirSync(opts.out, { recursive: true });
    const base = join(opts.out, `${safeName(opts.name)}-${viewportName}`);
    await page.screenshot({ path: `${base}.png`, scale: opts.cssPixels ? 'css' : 'device', fullPage: opts.fullPage });
    const meta = {
      name: opts.name,
      viewport: viewportName,
      engine: opts.engine ?? vp.engine,
      viewportSize: vp.viewport,
      deviceScaleFactor: vp.deviceScaleFactor,
      url: url.toString(),
      seed: opts.noHook ? null : opts.seed,
      commitMeta: await page.evaluate(() => document.querySelector('meta[name="commit"]')?.content ?? null),
      hook,
      consoleMessages: messages,
    };
    writeFileSync(`${base}.json`, JSON.stringify(meta, null, 2) + '\n');
    console.log(`${base}.png  (${viewportName}, ${meta.engine}${messages.length ? `, ${messages.length} console message(s)` : ''})`);
  } finally {
    await browser.close();
  }
}

async function main() {
  const { values } = parseArgs({
    options: {
      name: { type: 'string' },
      viewport: { type: 'string', default: 'desktop-720' },
      seed: { type: 'string', default: '1' },
      out: { type: 'string', default: 'test-results/captures' },
      url: { type: 'string', default: DEFAULT_URL },
      engine: { type: 'string' },
      query: { type: 'string', default: '' },
      press: { type: 'string', default: '' },
      eval: { type: 'string' },
      'wait-ms': { type: 'string', default: '0' },
      'css-pixels': { type: 'boolean', default: false },
      'full-page': { type: 'boolean', default: false },
      'no-hook': { type: 'boolean', default: false },
      help: { type: 'boolean', default: false },
    },
    strict: true,
  });
  if (values.help) usage();
  if (!values.name) usage('Missing --name');
  if (values.engine && !ENGINES[values.engine]) usage(`Unknown --engine ${values.engine}`);
  if (!/^\d+$/.test(values.seed) || Number(values.seed) > 0xffffffff) usage('--seed must be an unsigned 32-bit integer');
  const names = values.viewport === 'all' ? Object.keys(VIEWPORTS) : values.viewport.split(',');
  for (const n of names) if (!VIEWPORTS[n]) usage(`Unknown viewport ${n}`);
  const opts = {
    name: values.name,
    seed: Number(values.seed),
    out: resolve(values.out),
    url: values.url,
    engine: values.engine,
    query: values.query,
    press: values.press ? values.press.split(',').map((k) => k.trim()).filter(Boolean) : [],
    eval: values.eval,
    waitMs: Number(values['wait-ms']),
    cssPixels: values['css-pixels'],
    fullPage: values['full-page'],
    noHook: values['no-hook'],
  };
  for (const n of names) await captureOne(opts, n);
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
