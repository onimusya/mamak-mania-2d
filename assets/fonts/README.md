# Fonts (task 11)

Two pixel fonts, both SIL Open Font License 1.1, downloaded from the Google Fonts repository (`google/fonts`, `ofl/`), which carries the upstream licence text. The licence file sits next to each font.

| Role | Font | Designer and upstream | Licence file | Source |
|---|---|---|---|---|
| Display (titles, numbers, callouts) | Jersey 10 | Sarah Cadigan-Fried, Soft Type Project (`scfried/soft-type-jersey`) | `source/jersey10/OFL.txt` | `google/fonts` `ofl/jersey10/Jersey10-Regular.ttf`, folder last changed in `google/fonts` commit `6e4b84c` |
| Body (UI text, receipts, labels) | Tiny5 | Gissio, Tiny5 Project (`Gissio/font_tiny5`) | `source/tiny5/OFL.txt` | `google/fonts` `ofl/tiny5/Tiny5[BLED,JITT,ROND,wdth,wght].ttf`, folder last changed in commit `8dc5b4f`; the file name is shortened to `Tiny5-Variable.ttf`, the font is unmodified |

The OFL allows bundling and use in a game with the licence text kept. The fonts are not sold on their own. No reserved font name is declared in either licence file.

Why these two: Jersey 10 is the chunky condensed face the approved references use for `PLAY`, `RESUME` and the score digits, and its digits stay clean from 14 px up. Tiny5 has readable lowercase and exact pixels at 8, 16 and 24 px. Pixelify Sans, Silkscreen and Silkscreen Bold were rendered as well and dropped: Pixelify has no strict pixel grid (its outline coordinates are not on a whole-pixel lattice, so strokes vary at small sizes) and Silkscreen is too wide for score chips. monogram (CC0) is only distributed through itch.io, so its licence could not be verified from an official repository.

## Bitmap fonts for Phaser

`bitmap/<font>-<size>.png` + `.xml` (BMFont XML, `this.load.bitmapFont(key, png, xml)`), made by `python scripts/assets/fonts/make_bitmap_fonts.py`. Glyphs are white with binary alpha, so tint them at runtime. They cover ASCII 32 to 126 plus `×`, `·`, `•`, `–`, `…`, `’`. Digits have one fixed advance (DESIGN 9.3). `fonts.json` lists every size with its measured values.

A pixel font is only crisp when one font pixel lands on a whole number of screen pixels, so each nominal size is rendered at the pixel size that stays clean. Sizes that break (holes, torn letters) were measured and skipped.

| Nominal | Jersey 10 pixel size | cap height | line height | Tiny5 pixel size | cap height | line height |
|---|---|---|---|---|---|---|
| 8 | 14 | 8 | 16 | 8 | 5 | 9 |
| 12 | 18.667 (1:1 with the font grid) | 10 | 20 | 14 | 9 | 17 |
| 16 | 28 | 15 | 31 | 16 | 10 | 18 |
| 24 | 37.333 (2:1) | 20 | 40 | 24 | 15 | 27 |

Jersey 10 below pixel size 14 (and Tiny5 at 10 to 13 and at 20) lose pixels, so there is no cleaner way to get a smaller display font. Use Tiny5 8 for text that must be 8 px.

Text rule from DESIGN 9.3: 1 px `ink-warm` drop shadow, or a 1 px outline on busy backgrounds, and at least 4.5:1 against the panel (measured table: `assets/ui/README.md`).
