/**
 * Minimal OpenAI image-edit caller that correctly sets Content-Type: image/png.
 * Workaround for the media-gen CLI bug where new Blob([data]) defaults to
 * application/octet-stream.
 *
 * Usage:
 *   node scripts/assets/task08_openai_edit.mjs <board.png> <prompt.txt> <output.png>
 *
 * Returns JSON on stdout: { ok: true, outputFile } or { ok: false, error }
 * The API key is loaded from ~/.media-gen/.env (same source as the media-gen CLI).
 */
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

function loadKey() {
  const envFile = path.join(os.homedir(), '.media-gen', '.env');
  if (!fs.existsSync(envFile)) {
    // Fall back to process env
    return process.env.OPENAI_API_KEY || '';
  }
  const lines = fs.readFileSync(envFile, 'utf8').split('\n');
  for (const line of lines) {
    const m = line.match(/^OPENAI_API_KEY=(.+)$/);
    if (m) return m[1].trim().replace(/^["']|["']$/g, '');
  }
  return process.env.OPENAI_API_KEY || '';
}

async function main() {
  const [,, boardPath, promptFile, outputPath] = process.argv;
  if (!boardPath || !promptFile || !outputPath) {
    console.error(JSON.stringify({ ok: false, error: 'Usage: node task08_openai_edit.mjs <board.png> <prompt.txt> <output.png>' }));
    process.exit(1);
  }

  const apiKey = loadKey();
  if (!apiKey) {
    console.error(JSON.stringify({ ok: false, error: 'No OPENAI_API_KEY found' }));
    process.exit(1);
  }

  const prompt = fs.readFileSync(promptFile, 'utf8');
  const imageData = fs.readFileSync(boardPath);

  const form = new FormData();
  // FIX: use Blob with explicit type: 'image/png' — this is what the media-gen CLI misses
  form.append('image', new Blob([imageData], { type: 'image/png' }), 'image.png');
  form.append('prompt', prompt);
  form.append('model', 'gpt-image-2');
  form.append('size', '1536x1024');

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
    } catch {
      // response body wasn't JSON; keep the HTTP status as errMsg
    }
    console.error(JSON.stringify({ ok: false, error: errMsg }));
    process.exit(1);
  }

  const data = await response.json();
  const item = data?.data?.[0];
  if (!item) {
    console.error(JSON.stringify({ ok: false, error: 'No data in response' }));
    process.exit(1);
  }

  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  if (item.b64_json) {
    fs.writeFileSync(outputPath, Buffer.from(item.b64_json, 'base64'));
  } else if (item.url) {
    const imgResp = await fetch(item.url);
    const buf = Buffer.from(await imgResp.arrayBuffer());
    fs.writeFileSync(outputPath, buf);
  } else {
    console.error(JSON.stringify({ ok: false, error: 'No b64_json or url in response' }));
    process.exit(1);
  }

  const durationMs = Date.now() - t0;
  console.log(JSON.stringify({ ok: true, outputFile: outputPath, durationMs }));
}

main().catch(err => {
  console.error(JSON.stringify({ ok: false, error: err.message }));
  process.exit(1);
});
