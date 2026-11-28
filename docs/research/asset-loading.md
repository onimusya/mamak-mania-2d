# Asset loading approach

Task: task-20261129-02. Date: 2026-11-29. Question: how do game-ready files in `assets/` (sprites, backgrounds, UI, fonts, audio) reach Phaser's loader in a Vite build served from `/mamak-mania-2d/`?

Constraints:
- `assets/` also holds references, prompts, ledger and raw generations. Only game-ready folders may ship (SPEC 16.1: first download under 5 MB).
- The site lives under a base path (`/mamak-mania-2d/`), so hard-coded `assets/...` URLs break on Pages.
- Phaser's `load.image/atlas/audio` take URLs, and the task 03+ critics need cache-safe URLs after each deploy.

## Options compared

| | A. `import.meta.glob(..., { query: '?url' })` from `assets/` | B. Copy game-ready files into `public/` (copy step) | C. `publicDir: 'assets'` |
|---|---|---|---|
| How | Vite resolves each file to a hashed URL that includes `base` | Script or plugin copies `assets/{sprites,backgrounds,ui,fonts,audio}` to `public/`; code uses `import.meta.env.BASE_URL + 'sprites/x.png'` | Vite serves and copies the whole `assets/` as-is |
| Base path | Handled by Vite | Manual string building | Manual string building |
| Cache busting | Content hash in file name | None (needs query strings) | None |
| Ships unused or non-game files | Only files matched by the glob | Only copied folders, but an extra generated folder to keep out of git | Everything, including `reference/`, `prompts/`, `ledger.csv` (rejected) |
| Extra tooling | None | Copy script, ignore rules, risk of stale copies | None |
| Dev server | Works, HMR on changes | Needs the copy to run first | Works |
| Typing | Glob result is a typed record of URLs | Strings | Strings |

Open-source Phaser + Vite templates were checked first (GitHub API, 2026-11-29):
- `phaserjs/template-vite-ts` (official): assets live in `public/assets` and `Preloader.ts` calls `this.load.setPath('assets')`. That is option C style: plain paths, no hashing, relative to the page.
- `ourcade/phaser3-typescript-vite-template`: `public/` is empty and its sample scene loads from a remote base URL (`load.setBaseURL('https://labs.phaser.io')`), so it shows no local-asset approach.

Neither template handles a sub-path base or content hashing, so neither is reused.

## Verified behaviour (Vite 8.4.0, probe build)

A one-file probe with `import.meta.glob('./a/*.png', { query: '?url', import: 'default', eager: true })` and `--base /mamak-mania-2d/` produced:

- with the default `assetsInlineLimit` (4096): `data:image/png;base64,...` (small files are inlined, which Phaser's loader should not be given);
- with `assetsInlineLimit: 0`: `` `/mamak-mania-2d/assets/x-Byt54u-j.png` `` and the file in `dist/assets/`.

## Decision

**Option A.** Game-ready files stay in `assets/` (one source of truth, matches DESIGN.md section 15) and are imported with `import.meta.glob(..., { query: '?url', import: 'default', eager: true })`, limited to the shipping folders:

```ts
const urls = import.meta.glob('/assets/{sprites,backgrounds,ui,fonts,audio}/**/*.{png,webp,json,ogg,mp3,woff2}', {
  query: '?url',
  import: 'default',
  eager: true,
}) as Record<string, string>;
```

Rules that follow:
1. `build.assetsInlineLimit` is `0` (set in `vite.config.ts`) so every asset is a real file URL.
2. Atlases are loaded with explicit image and JSON URLs (`this.load.atlas(key, urls[png], urls[json])`). Do not rely on the `meta.image` name inside atlas JSON, because hashing renames the PNG. Use single-sheet atlases; multi-atlas files that reference sibling images by relative name are not supported.
3. Folders not in the glob (`reference/`, `prompts/`, `_raw/`, `ledger.csv`) never reach `dist/`.
4. The glob helper and the typed key lookup are written by the first task that loads real assets (Preload scene, task 05 or later). This task only fixes the decision and the build setting.

Rejected: B (stale-copy risk, no hashing), C (ships references and prompts).
