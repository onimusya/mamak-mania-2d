#!/usr/bin/env node
// Builds one blind A/B pair image for the judges (AGENTS.md section 5, rule 4).
//
// Our image and a reference are scaled to the same size and placed side by side in random order,
// labelled only "A" and "B". The pair PNG has no file names, text chunks or other hints.
// Which side is ours goes to a separate key file that is only opened after every judge answered.
//
// Usage:
//   node scripts/critic/make-ab.mjs --ours <image> --reference <image> [--out <dir>] [--size WxH]
// Output (default <out> is test-results/ab, git-ignored):
//   <out>/pairs/pair-<id>.png        send ONLY this folder (or file) to the judges
//   <out>/keys/pair-<id>.key.json    sealed key, read by score-ab.mjs
// The size defaults to the reference image's size. The side of our image comes from a shuffled
// bag of 2 "A" and 2 "B" entries kept in <out>/keys/.bag.json, so any 4 pairs are balanced and
// the choice is still unpredictable from one pair to the next.

import { createHash, randomBytes, randomInt } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { chromium } from '@playwright/test';

const MIME = { '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif' };
const GAP = 16;
const HEADER = 44;

function usage(message) {
  if (message) console.error(message);
  console.error('Usage: node scripts/critic/make-ab.mjs --ours <image> --reference <image> [--out <dir>] [--size WxH]');
  process.exit(2);
}

function dataUri(file) {
  const mime = MIME[extname(file).toLowerCase()];
  if (!mime) usage(`Unsupported image type: ${file}`);
  if (!existsSync(file)) usage(`File not found: ${file}`);
  return `data:${mime};base64,${readFileSync(file).toString('base64')}`;
}

/** Draws a shuffled bag entry; refills with 2 x "A" and 2 x "B" when empty. */
function nextOursSide(keysDir) {
  const bagFile = join(keysDir, '.bag.json');
  let bag = [];
  if (existsSync(bagFile)) {
    try {
      bag = JSON.parse(readFileSync(bagFile, 'utf8'));
    } catch {
      bag = [];
    }
  }
  if (!Array.isArray(bag) || bag.length === 0) {
    bag = ['A', 'A', 'B', 'B'];
    for (let i = bag.length - 1; i > 0; i--) {
      const j = randomInt(i + 1);
      [bag[i], bag[j]] = [bag[j], bag[i]];
    }
  }
  const side = bag.pop();
  writeFileSync(bagFile, JSON.stringify(bag));
  return side;
}

async function main() {
  const { values } = parseArgs({
    options: { ours: { type: 'string' }, reference: { type: 'string' }, out: { type: 'string', default: 'test-results/ab' }, size: { type: 'string' }, help: { type: 'boolean', default: false } },
    strict: true,
  });
  if (values.help) usage();
  if (!values.ours || !values.reference) usage('Missing --ours or --reference');
  const oursFile = resolve(values.ours);
  const referenceFile = resolve(values.reference);
  const out = resolve(values.out);
  const pairsDir = join(out, 'pairs');
  const keysDir = join(out, 'keys');
  mkdirSync(pairsDir, { recursive: true });
  mkdirSync(keysDir, { recursive: true });

  let size = null;
  if (values.size) {
    const m = /^(\d+)x(\d+)$/.exec(values.size);
    if (!m) usage('--size must look like 1280x720');
    size = { width: Number(m[1]), height: Number(m[2]) };
  }
  const oursSide = nextOursSide(keysDir);
  const leftIsOurs = oursSide === 'A';

  const browser = await chromium.launch();
  let result;
  try {
    const page = await browser.newPage();
    await page.setContent('<!doctype html><meta charset="utf-8"><body></body>');
    result = await page.evaluate(
      async ({ oursUri, refUri, forced, gap, header, leftOurs }) => {
        const load = (src) =>
          new Promise((ok, fail) => {
            const img = new Image();
            img.onload = () => ok(img);
            img.onerror = () => fail(new Error('Could not decode an image'));
            img.src = src;
          });
        const [ours, ref] = await Promise.all([load(oursUri), load(refUri)]);
        const w = forced ? forced.width : ref.naturalWidth;
        const h = forced ? forced.height : ref.naturalHeight;
        const canvas = document.createElement('canvas');
        canvas.width = w * 2 + gap;
        canvas.height = h + header;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#202020';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        const left = leftOurs ? ours : ref;
        const right = leftOurs ? ref : ours;
        for (const [img, x] of [
          [left, 0],
          [right, w + gap],
        ]) {
          // Nearest-neighbour when enlarging (keeps pixel art crisp), smooth when shrinking.
          const enlarging = w >= img.naturalWidth && h >= img.naturalHeight;
          ctx.imageSmoothingEnabled = !enlarging;
          ctx.imageSmoothingQuality = 'high';
          ctx.drawImage(img, x, header, w, h);
        }
        ctx.fillStyle = '#f0f0f0';
        ctx.font = `bold ${header - 12}px sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('A', w / 2, header / 2);
        ctx.fillText('B', w + gap + w / 2, header / 2);
        return {
          dataUrl: canvas.toDataURL('image/png'),
          width: w,
          height: h,
          ours: { width: ours.naturalWidth, height: ours.naturalHeight },
          reference: { width: ref.naturalWidth, height: ref.naturalHeight },
        };
      },
      { oursUri: dataUri(oursFile), refUri: dataUri(referenceFile), forced: size, gap: GAP, header: HEADER, leftOurs: leftIsOurs },
    );
  } finally {
    await browser.close();
  }

  const png = Buffer.from(result.dataUrl.split(',')[1], 'base64');
  const id = randomBytes(4).toString('hex');
  const pairFile = join(pairsDir, `pair-${id}.png`);
  writeFileSync(pairFile, png);
  const aspect = (d) => d.width / d.height;
  const key = {
    pair: `pair-${id}`,
    ours: oursSide,
    reference: oursSide === 'A' ? 'B' : 'A',
    oursImage: oursFile,
    referenceImage: referenceFile,
    pairSha256: createHash('sha256').update(png).digest('hex'),
    scaledTo: { width: result.width, height: result.height },
    sourceSizes: { ours: result.ours, reference: result.reference },
    createdAt: new Date().toISOString(),
  };
  writeFileSync(join(keysDir, `pair-${id}.key.json`), JSON.stringify(key, null, 2) + '\n');
  if (Math.abs(aspect(result.ours) - aspect(result.reference)) > 0.02) {
    console.error(`Warning: aspect ratios differ (ours ${result.ours.width}x${result.ours.height}, reference ${result.reference.width}x${result.reference.height}); both were stretched to ${result.width}x${result.height}.`);
  }
  // The side is deliberately not printed: the lead and the judges must not see it before scoring.
  console.log(`pair ${key.pair}: ${pairFile} (${result.width}x${result.height} per side)`);
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
