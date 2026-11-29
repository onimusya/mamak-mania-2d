# task-20261129-06: Ali sprite sheets, prompts and settings

Method and reasons: `docs/research/sprite-consistency.md`. One JSON per call in this folder (`<chunk>.take<N>.json`: full prompt, input board path, size, cost). The prompt of a call is the shared text from `scripts/assets/char_chunk.py` (board instructions, costume lock, style rules) plus the pose lines of that chunk from `scripts/assets/ali_chunk_specs.py`. Every call: provider `openai`, model `gpt-image-2`, `image edit`, 1536x1024 (portrait 1024x1024), no quality or seed option exists for edits.

Process settings (all: `--kind character --frame-size 48x64 --key magenta --key-holes`, fixed `--scale 7` unless noted; one fixed scale keeps Ali the same size in every sheet):

| Sheet | Frames @ fps, loop | Raw edit(s) used | Scale | squashFrames | Notes |
|---|---|---|---|---|---|
| ali_idle | 4 @ 6, loop | idle.take1 | 7 | none | bob 1 px, blink |
| ali_run | 8 @ 14, loop | run_a.take1 + run_b.take1 | 7 | none | two calls of 4 frames, joined |
| ali_jump_up | 2 @ 12, no loop | jump_fall.take1 frames 0-1 | 7 | 0,1 | crouch then stretch |
| ali_fall | 2 @ 10, loop | jump_fall.take1 frames 2-3 | 7 | none | |
| ali_land | 2 @ 16, no loop | land.take1 | 7 | 0,1 | |
| ali_dive | 3 @ 16, no loop | dive.take2 | 7 | 2 | take 1 was cut off at the cell edge; take 2 cut with `--recentre` |
| ali_slide | 4 @ 12, loop | slide.take1 | 8 | 1,3 | low and wide pose, scale 8 so the figure fits 48 px |
| ali_getup | 3 @ 14, no loop | getup.take1 | 7 | 0,1 | |
| ali_hurt | 5 @ 12, no loop | hurt_a.take1 + hurt_b.take1 | 7 | none | soot, frizzled hair, smoke cough |
| ali_slip | 6 @ 12, no loop | slip_a.take1 + slip_b.take1 | 7 | 1-5 | cell 3 of slip_b cut with `--shift 2:56` (tray crossed the cell edge); slip_b.take2 was worse and is unused |
| ali_stumble | 4 @ 14, no loop | stumble.take1 | 7 | 2 | red stool |
| ali_stun | 4 @ 10, loop | stun.take2 | 7 | none | attempt 2: spiky durian stuck on the head (DESIGN 6.1 "phase 3, durian, stars circling"; take 1 had no durian). The three gold stars are redrawn in code by `scripts/art/ali_stun_stars.py` (the model's stars were 6-12 px specks the palette lock turned dark): orbit ellipse 40x12 px, 30 degrees per frame so 4 frames loop seamlessly, 7x7 sparkle in gold-2 with outline ink; run it after `process.py`. Rarest colours are merged to stay at 24 per frame |
| ali_faint | 6 @ 10, no loop | faint_a.take2 + faint_b.take1 | 7 | 1-5 | take 1 of faint_a had an arm cut off at the cell edge |
| ali_celebrate | 6 @ 10, loop | celebrate_a.take1 + celebrate_b.take1 | 7 | 0,3,4,5 | |
| ali_portrait | 1 frame, 32x32 | portrait.take1 | fit | n/a | `--fit contain --margin 0`, from the anchor face crop |

The anchor model sheet is `ali-anchor.take1.json` (input: reference board of crops from R02, R05, R06, R08, R10).
Note on the CLI: the media-generation CLI of 2026-11-29 uploads the `image edit` image as `application/octet-stream`, which the OpenAI API rejects. The calls ran through an unmodified copy of the CLI with one change (`new Blob([o],{type:"image/png"})`), kept in the git-ignored `assets/_raw/task-20261129-06/tools/`. `gen_log.py` takes the path from `MEDIA_GEN_CLI`.