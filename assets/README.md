# Assets

Source of truth for all art and audio. Specs, folder layout, naming, sheet format and automated checks are in `docs/DESIGN.md` sections 3, 4, 15 and 16. Generation rules are in `AGENTS.md` section 9.

| Folder | Holds |
|---|---|
| `reference/` | Reference screens R01-R16 (true logical size + @3x previews) and the contact sheet |
| `sprites/` | Character, item and VFX sheets with JSON; `_preview/` animated GIFs for critics |
| `backgrounds/` | Layered backgrounds for the Mamak interior, title exterior and Pasar Malam street |
| `ui/` | Panels, buttons, icons, logo, cursor, callouts, touch buttons |
| `fonts/` | Pixel fonts with their licence files, generated bitmap fonts |
| `audio/` | Music, SFX and voices with a README of sources, voices and loudness |
| `prompts/` | One JSON per generated asset: provider, model, prompt, parameters, seed, date, cost |
| `ledger.csv` | Every generation call with its estimated cost. Total must stay at or below $100 (audio included) |
| `_raw/` | Raw generations, git-ignored |

Pipeline usage (process, check, preview) is added here by task 05.
