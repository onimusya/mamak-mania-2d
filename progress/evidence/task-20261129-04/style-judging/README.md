# task-20261129-04, work item 2: blind style judging

Three judges compared the style-exploration candidates without knowing which model made which image. The key was unsealed only after all three had answered.

| What | File |
|---|---|
| Judged images (true size and @3x preview) and the index the judges read | `candidates/` |
| Judge answers, verbatim | `judge-1.md`, `judge-2.md`, `judge-3.md` |
| Sealed key: letter to model, raw and snapped paths, prompt record, SHA-256 of every judged file | `style-key.json` |
| Tally | `results.json` |

Setup: R02 title and R05 gameplay (early), desktop 640x360 and phone 794x360, from three models. Each image was snapped with `scripts/assets/snap-reference.py` to true size and the 88-colour master palette, then shuffled and lettered A-L. The R05 phone candidates are take 2 for every model (prompt amended to ask for no real landmarks). Each judge was a separate wf-code-reviewer sub-agent with fresh context that saw only `candidates/` and the AGENTS.md section 5 rubric.

## Result

| Screen (letters) | Judge 1, claude-sonnet-5.5 | Judge 2, gpt-5.6-sol | Judge 3, claude-opus-5 | Winner |
|---|---|---|---|---|
| R02 title, desktop (C, D, G) | C | C | C | C, gpt-image-2, 3 of 3 |
| R02 title, phone (E, F, L) | F | F | F | F, gpt-image-2, 3 of 3 |
| R05 gameplay, desktop (H, I, J) | I | I | I | I, gpt-image-2, 3 of 3 |
| R05 gameplay, phone (A, B, K) | B | B | B | B, gpt-image-2, 3 of 3 |
| Overall style pick | C | B | I | gpt-image-2, 3 of 3 |

Letters by model: OpenAI gpt-image-2 B, C, F, I; Google Nano Banana 2.1 D, J, K, L; Recraft V4.1 (OpenRouter) A, E, G, H.

Winner: **OpenAI gpt-image-2 at quality high**, preferred by all three judges on all four screens (pass rule: at least 2 of 3). Judge 1 also ranked the losers: Nano Banana 2.1 second and Recraft V4.1 third on every screen.

Integrity: the SHA-256 of all 24 images in `candidates/` matches `style-key.json`, and `style-key.json` is byte-identical to the sealed key in `assets/_raw/task-20261129-04/` (checked on 2026-11-29 when copying).
