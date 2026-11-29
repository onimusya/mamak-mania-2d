# Mamak Mania

A casual arcade catch-and-survive game set in a Malaysian mamak restaurant. Anneh Rajan, the chef, throws roti canai, nasi lemak, satay and teh tarik across the room. You run the floor, catch the food, build combos and dodge the bombs. Side view, pixel art, desktop and phone browsers.

Play: https://onimusya.github.io/mamak-mania-2d/ (deployed from `master`)

Status: foundation phase. The page currently shows a placeholder scene at the game's logical resolution.

## Run it

Needs Node 24.

```
npm ci
npm run dev          # http://localhost:5173/mamak-mania-2d/
npm run build        # typecheck + production build to dist/
npm run preview      # serve dist/ at http://127.0.0.1:4173/mamak-mania-2d/
npm run lint
npm run typecheck
npm test             # Vitest unit tests
npx playwright install chromium firefox webkit   # once
npm run test:e2e     # Playwright smoke tests on every viewport project
```

Progress page: https://onimusya.github.io/mamak-mania-2d/progress/ (latest build, screenshots, critic verdicts, test evidence). Rebuild its data with `npm run progress`.

Add `?debug=1` (and optionally `&seed=42`) to the URL to expose `window.__MAMAK__` for tests.

## Built with

Phaser 4.2.1, Vite 8, TypeScript 6, Vitest, Playwright. Rules live in `src/sim/` as pure TypeScript with no Phaser imports; scenes and views only read sim state.

## Docs

- [AGENTS.md](AGENTS.md): how agents work on this project, commands, task lifecycle
- [docs/SPEC.md](docs/SPEC.md): rules, numbers, architecture, quality targets, phases
- [docs/DESIGN.md](docs/DESIGN.md): art direction, UI kit, audio, asset pipeline
- [docs/HANDOFFS.md](docs/HANDOFFS.md): log of finished tasks
- [docs/tasks/](docs/tasks/): task board (pending, in-progress, testing, done, failed)
- [docs/research/](docs/research/): comparisons done before building
- Progress page: https://onimusya.github.io/mamak-mania-2d/progress/ (added in task 03)
