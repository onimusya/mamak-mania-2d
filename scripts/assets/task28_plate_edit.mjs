/**
 * Clean-plate edit caller for task-20261129-28.
 * Extends task08_openai_edit.mjs with --size, --quality, and optional --mask support.
 *
 * Usage:
 *   node scripts/assets/task28_plate_edit.mjs <image.png> <prompt.txt> <output.png>
 *       [--mask mask.png] [--size 1536x1024] [--quality high] [--model gpt-image-2]
 *
 * Returns JSON on stdout: { ok, outputFile, durationMs } or { ok:false, error }
 * API key loaded from ~/.media-gen/.env.
 */
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

function loadKey() {
  const envFile = path.join(os.homedir(), '.media-gen', '.env');
  if (fs.existsSync(envFile)) {
    for (const line of fs.readFileSync(envFile, 'utf8').split('\n')) {
      const m = line.match(/^OPENAI_API_KEY=(.+)$/);
      if (m) return m[1].trim().replace(/^["']|["']$/g, '');
    }
  }
  return process.env.OPENAI_API_KEY || '';
}

function parseArgs(argv) {
  const args = {
    image: argv[2],
    promptFile: argv[3],
    output: argv[4],
    mask: null,
    size: '1536x1024',
    quality: 'high',
    model: 'gpt-image-2',
  };
  for (let i = 5; i < argv.length; i++) {
    switch (argv[i]) {
      case '--mask': args.mask = argv[++i]; break;
      case '--size': args.size = argv[++i]; break;
      case '--quality': args.quality = argv[++i]; break;
      case '--model': args.model = argv[++i]; break;
    }
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.image || !args.promptFile || !args.output) {
    const err = 'Usage: node task28_plate_edit.mjs <image.png> <prompt.txt> <output.png> [--mask mask.png] [--size WxH] [--quality low|medium|high] [--model gpt-image-2]';
    console.error(JSON.stringify({ ok: false, error: err }));
    process.exit(1);
  }

  const apiKey = loadKey();
  if (!apiKey) {
    console.error(JSON.stringify({ ok: false, error: 'No OPENAI_API_KEY found in ~/.media-gen/.env' }));
    process.exit(1);
  }

  const prompt = fs.readFileSync(args.promptFile, 'utf8').trim();
  const imageData = fs.readFileSync(args.image);

  const form = new FormData();
  form.append('image', new Blob([imageData], { type: 'image/png' }), 'image.png');
  form.append('prompt', prompt);
  form.append('model', args.model);
  form.append('size', args.size);
  form.append('quality', args.quality);

  if (args.mask) {
    const maskData = fs.readFileSync(args.mask);
    // mask: RGBA PNG where alpha=0 means "edit here", alpha=255 means "keep"
    form.append('mask', new Blob([maskData], { type: 'image/png' }), 'mask.png');
  }

  const t0 = Date.now();
  let response;
  try {
    response = await fetch('https://api.openai.com/v1/images/edits', {
      method: 'POST',
      headers: { Authorization: `Bearer ${apiKey}` },
      body: form,
    });
  } catch (err) {
    console.error(JSON.stringify({ ok: false, error: `fetch error: ${err.message}` }));
    process.exit(1);
  }

  if (!response.ok) {
    let errMsg = `HTTP ${response.status}`;
    try {
      const json = await response.json();
      errMsg = json?.error?.message || errMsg;
    } catch { /* keep HTTP status */ }
    console.error(JSON.stringify({ ok: false, error: errMsg }));
    process.exit(1);
  }

  const data = await response.json();
  const item = data?.data?.[0];
  if (!item) {
    console.error(JSON.stringify({ ok: false, error: 'No data in API response' }));
    process.exit(1);
  }

  fs.mkdirSync(path.dirname(path.resolve(args.output)), { recursive: true });
  if (item.b64_json) {
    fs.writeFileSync(args.output, Buffer.from(item.b64_json, 'base64'));
  } else if (item.url) {
    const imgResp = await fetch(item.url);
    fs.writeFileSync(args.output, Buffer.from(await imgResp.arrayBuffer()));
  } else {
    console.error(JSON.stringify({ ok: false, error: 'No b64_json or url in response item' }));
    process.exit(1);
  }

  console.log(JSON.stringify({ ok: true, outputFile: args.output, durationMs: Date.now() - t0, model: args.model, size: args.size, quality: args.quality }));
}

main().catch(err => {
  console.error(JSON.stringify({ ok: false, error: err.message }));
  process.exit(1);
});
