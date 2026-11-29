# Mamak Mania: UI Style and Design

Companion to `docs/SPEC.md` (rules and scope). This file defines how the game looks, moves and sounds, and the specs every art, UI and audio task must meet.
Version 1.0, 2026-11-29. Art-direction changes after the style checkpoint (task 04) must be recorded in the change log at the bottom.

---

## 1. Design pillars

| Pillar | What it means on screen |
|---|---|
| Cute and warm | Rounded chunky shapes, warm saturated colours, soft 3-4 tone shading, friendly faces |
| Readable chaos | Strong silhouettes, one dominant colour per item, floor shadows, clean backgrounds behind the play area |
| Malaysian through and through | Mamak and pasar malam materials, food, words and sounds in every screen, not just the menu |
| Funny physicality | Squash and stretch, anticipation, slapstick reactions; every hit and miss gets a comic animation |

---

## 2. Reference analysis

### 2.1 Stardew Valley (art and UI bar)
Studied from https://www.stardewvalley.net and 10 Steam store screenshots (local copies in `.research/`, not committed).

What it does:
- **Pixel scale.** 16 px tiles, characters about 16x32 px, rendered at a whole-number zoom (x4 at 1080p, so about 480x270 art pixels on screen). Nothing is blurred or rotated off-grid.
- **Colour.** Warm and saturated. Outlines are dark tinted colours (brown, deep green, navy), never pure black. Each material has 3-4 shades with a consistent top-left light. Night scenes contrast cool blues with warm lamp light and string lights.
- **UI.** Thick wooden frames (orange-brown with a light top-left edge and dark bottom-right edge) around parchment panels; a chunky pixel font with a drop shadow; dialogue boxes with a framed portrait and a name plate; inventory slots with 1 px inner frames; a hand cursor; panels pop open with a small bounce.
- **Logo and title.** Golden plank letters with nail highlights and leaves growing out of them, over a navy-to-cyan sky with stars and layered green hills.

What we borrow: integer-scaled crisp pixels, tinted outlines, 3-4 tone shading, framed-panel structure with bevels, chunky shadowed font, portrait + name-plate tip boxes, bouncy panel motion, warm-versus-cool night lighting, an organic decorated logo.

What we change for a Malaysian identity:
| Stardew | Mamak Mania |
|---|---|
| Wood and parchment panels | Brushed steel trays, cream marble table tops, songket-pattern borders, mamak signboards, thermal receipts |
| Golden planks with leaves (logo) | Golden flaky roti-dough letters with pandan leaves and steam curls, plus a "24 JAM" neon badge |
| Farm greens and earth browns | Mint wall tiles, stainless steel, red and blue plastic stools, teh-tarik browns, songket maroon and gold |
| Calm cosy farm | Busy night energy: fluorescent tubes, string lights, TV glow, steam |

Resolution note: we use **640x360** logical pixels (SPEC section 3), about 1.33x finer than Stardew's on-screen density. This keeps integer scaling at both 1280x720 (x2) and 1920x1080 (x3), the two desktop sizes critics test. Characters are drawn larger (48x64 frames) to keep Stardew-like chunkiness on screen and room for expressive faces.

### 2.2 Gameplay ancestors
- **Kaboom!** (Activision, 1981). A bomber shuffles erratically along the top of the screen and drops bombs; every wave is faster. Takeaway: unpredictability comes from the thrower's jittery movement and varied timing, and short pauses give rhythm. Anneh Rajan's movement copies this.
- **Game & Watch Chef** (Nintendo, 1981). Dropped food is stolen by a mouse; three misses end the game, and misses are forgiven at 200 and 500 points. Takeaway: misses should be funny (Oyen the cat), and score milestones should forgive (extra lives every 2,500).
- **WarioWare, Fruit Ninja.** Escalating speed, huge readable callouts, hit-stop and particles on success, rare bonus items. Takeaway: our feedback table (section 12).

---

## 3. Pixel-art rules

| Rule | Value |
|---|---|
| Logical resolution | 640x360 (width extends to 864 on wide screens), 1 art px = 1 logical px |
| Scaling | Integer where possible, nearest-neighbour always. No sub-pixel rotation of pixel sprites except fast-spinning items, where frame-based spin is preferred |
| Outlines | 1 px, tinted dark from the palette (`ink-warm` for warm objects, `ink-cool` for steel/night objects). Inner lines may use the darkest shade of the material instead of the outline colour |
| Shading | 3-4 tones per material, light from the top-left, ambient warm bounce on floors |
| Anti-aliasing | None automatic. Hand-placed single in-between pixels on curves are allowed |
| Dithering | Avoid, except small checker dithers in sky gradients and glows |
| Colour count | Characters <= 24 colours per frame, items <= 16, all from the master palette (section 4) |
| Alpha | Binary (0 or 255) in sprites. Soft alpha only for in-engine effects (shadows, glows, dim overlays) |
| Animation principles | Anticipation before actions (wind-ups), squash on landing and catching, stretch on jumps, follow-through on apron/towel/hair, holds on key poses |

### 3.1 Sprite sizes (frame size; content may be smaller)
| Asset | Frame size (px) | Anchor |
|---|---|---|
| Ali | 48x64 | bottom-centre at the feet; tray top at about y = 8 when standing |
| Anneh Rajan, Abang Teh, Abang Burger | 64x80 | bottom-centre |
| Customers (seated) | 48x64 | bottom-centre |
| Oyen the cat | 32x24 | bottom-centre |
| Food, bomb, hazards | 24x24 (Roti John 32x24) | centre |
| HUD and menu icons | 16x16 | centre |
| Explosion | 64x64 | centre |
| Other VFX | see section 8 | centre |
| Touch buttons | 56x56 (Jump 64x64) | centre |

---

## 4. Master palette

All sprites are locked to this palette by the asset pipeline. Add colours only through a DESIGN.md change.

| Group | Name: hex |
|---|---|
| Inks and shadow | ink-warm `#2B1B17`, ink-cool `#1C2233`, shadow `#3A2A2A` (used at 40% alpha in-engine) |
| Night | night-1 `#141A33`, night-2 `#222B52`, night-3 `#3A3F73`, dusk `#5B4A86` |
| Lights | bulb-core `#FFF6D8`, bulb-warm `#FFD36E`, glow-amber `#FFAA4C`, neon-pink `#FF5FA2`, neon-cyan `#5FE3FF` |
| Wall tiles | mint-1 `#A8E0CC`, mint-2 `#7CC4AF`, mint-3 `#4F9585` |
| Cream and marble | cream-1 `#FFF1D6`, cream-2 `#F2D9AE`, cream-3 `#D9B47F` |
| Steel | steel-1 `#F2F5F7`, steel-2 `#C5CED6`, steel-3 `#8C99A6`, steel-4 `#56616E` |
| Wood | wood-1 `#D9914A`, wood-2 `#A9622F`, wood-3 `#6E3B1E` |
| Stools | red-1 `#F0605A`, red-2 `#C73C3F`, red-3 `#8A2433`, blue-1 `#5FA2F0`, blue-2 `#3A6FC7`, blue-3 `#26488A` |
| Floor terrazzo | floor-1 `#D8C7B0`, floor-2 `#B39E86`, floor-3 `#857160` |
| Dough (roti, apam) | dough-1 `#FFE3A1`, dough-2 `#F2B65E`, dough-3 `#C9813A`, dough-4 `#8E4F22`, egg `#FFD34D` |
| Leaf (banana, pandan, cendol) | leaf-1 `#7BC75A`, leaf-2 `#4E9A3E`, leaf-3 `#2E6A2F`, cendol `#6CC24A` |
| Rice and coconut | rice `#FFFDF5`, coconut `#FAF3E3` |
| Sambal and chilli | sambal-1 `#E0503A`, sambal-2 `#A8302A`, chilli `#E8332A` |
| Satay | satay-1 `#C9773A`, satay-2 `#8F4A25`, skewer `#EAD3A2` |
| Teh tarik | teh-1 `#E8C08A`, teh-2 `#C68A4E`, teh-3 `#8E5A2E`, gula-melaka `#6B3A1E` |
| Glass | glass-hi `#E6F7FF`, glass `#B8DCE8` |
| Gold (golden items, songket) | gold-1 `#FFF3A6`, gold-2 `#FFD447`, gold-3 `#E8A21F`, gold-4 `#A8640F` |
| Bomb and fire | bomb-1 `#5A5D78`, bomb-2 `#34364A`, bomb-3 `#1E1F2B`, fuse `#D9A066`, spark-1 `#FFF07A`, spark-2 `#FF9A2E` |
| Durian | durian-1 `#C8C45A`, durian-2 `#8E8A2E` |
| Songket | maroon-1 `#8C2A3C`, maroon-2 `#5E1A2A` (with the gold group) |
| Skin (4 tones, light/shade) | skin-a `#F6D2B0`/`#E3AE86`, skin-b `#E0AE84`/`#C08660`, skin-c `#B97E57`/`#94603D`, skin-d `#8A5A3C`/`#6B412A` |
| Hair | hair-black `#2A2026`, hair-brown `#5A3A2A`, hair-grey `#B8B2AE` |
| UI text and states | text-dark `#3B2416`, text-light `#FFF6E0`, good `#6CCB5F`, warn `#FFB13B`, danger `#E8453C`, info `#4FB3E8` |

---

## 5. Malaysian identity and cultural guidelines

Motifs to use: 24-hour mamak shopfronts and signboards, roti flipping on a tawa griddle, teh tarik pulled between two mugs, curry pots with steam, stainless counters, marble-top tables, red and blue plastic stools, napkin holders and chilli-sauce bottles, football on a wall TV, ceiling fans, string lights, Jalur Gemilang bunting, bunga raya (hibiscus), songket and pucuk rebung (bamboo-shoot) patterns, RM price boards, receipts, kapchai motorbikes, orange cats, pasar malam tarps and hanging bulbs.

Words (check spelling every time): Mantap, Shiok, Terbaik, Fuyoh, Alamak, Aiyo, Cepat sikit, Chef amuk, Puas hati, Rekod baru, Pedas, Pusing sikit, Resit, Jumlah, 24 Jam.

Do:
- Show mamak culture the way Malaysians know it, with affection.
- Make Anneh Rajan skilled, proud and lovable. His "amuk" is comic overwhelm from too many orders, never aggression toward people.
- Show Malaysia's mix among customers through varied skin tones, ages and everyday clothes.

Don't:
- No exaggerated ethnic features, accents used as jokes, or caricatured skin tones.
- No religious symbols or religious text, no halal certification marks, no alcohol, pork or smoking.
- No real brands, logos or trademarks (for example Ramly, Milo, Maggi, football club crests) and no real people or recognisable landmarks.
- Bombs are cartoon firecrackers, never realistic weapons.
- No Stardew Valley assets, fonts or exact UI art. We borrow structure and quality, not pixels.

---

## 6. Characters

### 6.1 Ali (player), 48x64
Young trainee waiter, about 18. Messy black hair, white short-sleeve shirt, red apron slightly too big, chequered towel over one shoulder, black trousers, sandals. Holds a round steel tray flat above his head with one hand. Big expressive eyes; reacts with his whole body.

| Animation | Frames | FPS | Loop | Notes |
|---|---|---|---|---|
| idle | 4 | 6 | yes | 1 px tray bob, blink |
| run | 8 | 14 | yes | tray stays level, apron and towel flap |
| jump_up | 2 | 12 | no | crouch squash, then stretch |
| fall | 2 | 10 | yes | |
| land | 2 | 16 | no | squash |
| dive | 3 | 16 | no | lunge, tray pushed forward |
| slide | 4 | 12 | yes | belly slide, sweat drop |
| getup | 3 | 14 | no | |
| hurt | 5 | 12 | no | bomb: soot face, frizzled hair, coughs smoke |
| slip | 6 | 12 | no | phase 2, puddle |
| stumble | 4 | 14 | no | phase 2, stool |
| stun | 4 | 10 | yes | phase 3, durian, stars circling |
| faint | 6 | 10 | no | game over |
| celebrate | 6 | 10 | yes | results, new best |

The tray is part of the body sprite. Catch reactions are a 2 px dip tween plus VFX on top of the current animation.

### 6.2 Anneh Rajan (thrower), 64x80
Mamak owner and roti master in his 40s. Thick moustache, warm smile, white vest-style shirt with rolled sleeves, checked sarong-style kain pelikat or trousers, white cap optional. Showman posture. Never a caricature.

| Animation | Frames | FPS | Loop | Notes |
|---|---|---|---|---|
| idle_flip | 6 | 8 | yes | stretches and flips roti dough (signature move) |
| walk | 6 | 10 | yes | along the counter |
| windup | 3 | 12 | no | 0.25 s tell; reversed for feints |
| throw | 3 | 16 | no | release and follow-through |
| react_drop | 3 | 10 | no | facepalm |
| amuk_transform | 6 | 12 | no | phase 2: turns red, steam from ears |
| amuk_idle | 4 | 12 | yes | phase 2: shaking with steam |
| rapid_throw | 4 | 20 | yes | phase 2 |
| pant | 4 | 8 | yes | phase 2, after the burst |
| happy | 4 | 8 | no | phase 2, PUAS HATI |

### 6.3 Supporting cast
| Character | Frame | Animations (frames @ fps) | Description |
|---|---|---|---|
| Abang Teh | 64x80 | idle_pull 8@10 (long tea stream between two mugs), throw 4@15, cheer 4@8 | Lanky young tea master, rolled sleeves, towel on head |
| Oyen | 32x24 | run 6@14, grab 3@12, carry_run 6@14, sit 4@6 | Chubby orange cat, smug face |
| Customer A | 48x64 | watch 4@6, cheer 4@10, duck 3@12, groan 3@8 (all four customers) | Pakcik in a batik shirt with a newspaper |
| Customer B | 48x64 | as above | University student with glasses and a laptop |
| Customer C | 48x64 | as above | Auntie with a shopping bag and a hand fan |
| Customer D | 48x64 | as above | Football fan in a plain red jersey (no crest) |
| Abang Burger | 64x80 | idle_flip 6@10, windup 3@12, throw 3@16, rush 4@20, pant 4@8 | Pasar Malam burger vendor, cap backwards, apron with sauce stains |
| Crowd strip | 128x48 tiles | bob 2@4 | Three layers of simple silhouettes for the night market |

---

## 7. Environments

### 7.1 Restoran Mamak Mania (gameplay), 864x360 so every aspect ratio is covered; the arena is the central 640
| Layer | Content | Animation |
|---|---|---|
| Back wall | mint tiles, RM price board (Roti Canai RM1.50, Teh Tarik RM2.00, ...), wall clock, framed shop photo, Jalur Gemilang bunting | clock hands |
| Ceiling | ceiling fans, fluorescent tubes, string lights | fans 4 frames; lights twinkle; rare tube flicker |
| TV | wall TV showing football | 4 frames |
| Kitchen counter platform (y 150-200) | stainless counter, roti tawa griddle on the left, curry pots, drinks station on the right end for Abang Teh | curry steam 6 frames |
| Dining | marble tables, red/blue stools, napkin holders, chilli bottles, customers' seats | |
| Floor | terrazzo, floor line at y = 304 | |
| Foreground band (y 304-360) | floor front edge, drain cover | |
| Side extensions (x < 112 and x > 752 on the 864 canvas) | left: shop pillar and a parked kapchai on the pavement; right: drinks fridge and the street | |

Keep the play volume (above the floor line, inside the arena) low in contrast and detail so items read clearly.

### 7.2 Title exterior
Storefront at night: yellow and red signboard "RESTORAN MAMAK MANIA 24 JAM", string lights, outdoor tables, a kapchai, night sky gradient (night-1 to dusk) with twinkling stars and a crescent moon, a generic city skyline (no real landmarks).

### 7.3 Pasar Malam street (phase 3)
Row of stalls under blue, orange and striped tarps on the raised back platform, hanging bulbs on cables, a generator, stall banners ("APAM BALIK", "CENDOL", "BURGER"), shophouse facades behind, three crowd layers, road with painted lines in the foreground. Rain variant: rain streaks, tarp drips, puddles.

---

## 8. Items, hazards and VFX

### 8.1 Items and hazards (24x24 unless noted)
| Asset | Animation | Read at a glance by |
|---|---|---|
| Roti Canai | spin 8@16 | flat golden disc |
| Roti Telur | spin 8@16 | folded square with egg yellow |
| Nasi Lemak | tumble 6@12 | green banana-leaf pyramid |
| Satay | spin 8@20 | three skewers, brown on cream sticks |
| Teh Tarik | wobble 6@12 | glass mug, brown with cream foam |
| Golden Roti | spin 8@16 + sparkle | gold disc with shine |
| Bomb (mercun bola) | fuse 4@16 + rotation | round dark ball, bright spark |
| Apam Balik | spin 8@16 | folded pancake, peanut filling |
| Keropok Lekor | spin 8@18 | bundle of long brown sticks |
| Roti John (32x24) | tumble 8@14 | long sandwich with egg |
| Burger Special | spin 8@20 | burger wrapped in egg |
| Cendol | wobble 6@12 | cup with green jelly and gula melaka |
| Golden Apam Balik | spin 8@16 + sparkle | gold folded pancake |
| Durian | roll 4@10 | spiky green-yellow ball |
| Cili padi | spin 4@16 | small red chilli |

Each item also has a 16x16 icon for the HUD and How to play.

### 8.2 VFX
| VFX | Size | Animation |
|---|---|---|
| Floor shadow | 8, 14, 20 px ellipses | in-engine scale and alpha |
| Catch puff | 24x16 | 4@20 |
| Perfect burst | 32x32 | 6@20 |
| Splats: dough, rice, glass shatter, generic | 32x16 | 6@16 |
| Explosion | 64x64 | 8@20 |
| Soot cloud | 32x32 | 6@12 |
| Steam | 16x24 | 6@12 |
| Sparkle trail | 8x8 | 4@16 |
| Puddle (teh, cendol) | 40x8 | spread 4@12, idle 2@4 |
| Rain drop and splash | 4x8, 8x4 | 3 and 4 frames |
| Confetti | 8x8 | 6@16 |
| Run dust | 12x8 | 4@16 |
| Stun stars | 24x12 | 4@10 |

---

## 9. UI kit

### 9.1 Panels (9-slice, 6 px corners)
| Panel | Use | Look |
|---|---|---|
| Songket | modal frames, headers, boss banners | gold pucuk-rebung lattice border on maroon |
| Steel | HUD chips, small panels, secondary buttons | brushed steel, 1 px light top-left, rivets in the corners |
| Marble | menus | cream marble with faint veins inside a steel or songket frame |
| Receipt | results | thermal paper with zigzag torn edges, dotted separators |

Panels open with a bounce: scale 0.95 -> 1.02 -> 1.0 over 150 ms (instant fade when reduced motion is on).

### 9.2 Buttons
- Primary: red signboard with gold display text and a dark outline, steel frame. The face is `red-3` with a `red-2` highlight band, because `gold-1` text on a `red-2` face measures 4.49:1 (task 11).
- Secondary: steel. Danger (reset data): maroon.
- States: normal; hover (lift 1 px, lighter); pressed (down 1 px, darker); focused (2 px gold ring, slow pulse); disabled (50% desaturated).
- Minimum hit area: 48 CSS px on touch devices.

### 9.3 Typography
- Two pixel fonts: a **display** font for titles, numbers and callouts, and a **body** font for UI text. Candidates were Pixelify Sans (OFL), Jersey 10 (OFL), Silkscreen (OFL), Tiny5 (OFL) and monogram (CC0). Chosen in task 11: **Jersey 10** (display) and **Tiny5** (body), both OFL 1.1 with licence files in `assets/fonts/source/`. Bitmap fonts for the four nominal sizes are in `assets/fonts/bitmap/`; each nominal size maps to the pixel size that renders clean (`assets/fonts/README.md`).
- Sizes: 8, 12, 16, 24 logical px. Score digits use fixed-width figures.
- Text always has a 1 px drop shadow (`ink-warm`) or a 1 px outline on busy backgrounds. Contrast at least 4.5:1 against its panel.

### 9.4 Icons (16x16)
Heart full/empty; chef face calm/annoyed/furious; meter segment empty/full; combo flame; pause; play; settings; music on/off; SFX on/off; voice on/off; home; retry; trophy; crown; lock; unlock; star (perfect); arrows; jump; dive; close; check; plus one icon per food and hazard.

### 9.5 Logo, cursor, callouts
- **Logo** "MAMAK MANIA": chunky letters textured like golden flaky roti canai, small pandan leaves, steam curls, "24 JAM" neon badge. Large (about 320x120) and small (about 120x40) versions.
- **Cursor**: pixel hand pointer, normal and pressed, 16x16 drawn at 2x for CSS.
- **Callouts**: display font, 2 px dark outline, one colour scheme per word: MANTAP! gold, SHIOK! cyan, TERBAIK! magenta, FUYOH! gold with sparkle, ALAMAK! red with soot, AIYO! orange, PEDAS! red-orange, CHEF AMUK! red and shaking, PUAS HATI! green, LEVEL UP! blue, NEW BEST! gold. Pop: scale 0 -> 1.25 -> 1.0 over 0.25 s, tilt up to 6 degrees, float up 12 px, fade out after 0.6 s.

---

## 10. HUD layout

Coordinates are logical px. HUD elements anchor to the **screen** edges (so they use the extra width on phones); gameplay stays in the 640 arena.

| Element | Position | Notes |
|---|---|---|
| Score chip | top-left (8, 8), about 120x28 | "SCORE" label + 6-digit score; below it "BEST" and a "LV n" chip |
| Combo badge | top-centre, y 8 | hidden below a streak of 2; shows streak and multiplier; x3 uses songket gold with a flame |
| Toasts | top-centre below the combo badge | extra life, unlock |
| Lives | top-right, left of the pause button | up to 5 hearts, 2 px gaps |
| Boss Marah meter | under the lives | chef face icon + 3 segments of 12x8; the face gets angrier per segment |
| Pause button | top-right corner | 24x24 visual, at least 48 CSS px hit area |
| Touch: left/right | bottom-left | 56x56 each; inside the side margin when the screen is at least 760 wide, otherwise over the foreground band |
| Touch: Jump, Dive | bottom-right | Jump 64x64, Dive 56x56; same margin rule |

Touch buttons rest at 75% opacity and 100% when pressed. The "large buttons" setting scales them by 1.25.

---

## 11. Screen specs

Reference images live in `assets/reference/` (naming in section 15). Each screen needs a desktop version (640x360) and a phone version (794x360, the iPhone 14 landscape aspect), except R13.

| ID | Screen | Must show |
|---|---|---|
| R01 | Preloader | night sky, a roti being flipped, progress bar drawn as a teh tarik glass filling up, then a pulsing "Tap to start" / "Click to start" |
| R02 | Title | storefront exterior, logo, buttons Play / How to play / High scores / Settings, best score chip, Ali and Anneh Rajan idling, twinkling lights |
| R03 | Mode select | two framed cards: Restoran Mamak (art + best score) and Pasar Malam (locked: dark silhouette, lock, "Score 2,000 in one Mamak run"); back button |
| R04 | How to play | two pages: controls (keyboard and touch drawings); food points with icons; hazards; combo, perfect, meter and lives rules |
| R05 | Gameplay, early | interior, chef on the counter, Ali running with the tray, 2-3 items in flight with shadows, full HUD |
| R06 | Gameplay, chaos | level 8: six or more objects including bombs, combo x3 badge with flame, MANTAP! callout, Ali mid-dive |
| R07 | CHEF AMUK! | red steaming chef, songket banner, five-object burst; no full-screen flash |
| R08 | Bomb hit | explosion, soot-faced Ali, ALAMAK! callout, heart breaking in the HUD, customers ducking |
| R09 | Pause | dimmed game; songket panel with Resume, Restart, Settings, Quit to title |
| R10 | Results | mamak receipt: "RESTORAN MAMAK MANIA 24 JAM / RESIT", line items (Roti Canai x12 ...), perfects, max combo, level, time, JUMLAH = score, NEW BEST! stamp; Retry (primary) and Menu; Ali celebrating or fainted beside it |
| R11 | High scores | Mamak / Pasar Malam tabs; top 10 with rank, initials, score, max combo, date; initials entry state with three big slots and a touch letter grid |
| R12 | Settings | music, SFX, voice sliders; screen shake toggle; reduce motion System/On/Off; haptics; button size; Reset data with confirm; back |
| R13 | Rotate prompt | phone portrait (390x664 CSS, 2 CSS px per art px): rotating-phone animation, "Rotate your phone to play", "Pusing sikit!", Ali illustration |
| R14 | Pasar Malam unlock | popup over results: "PASAR MALAM UNLOCKED!", stall art, confetti, "Play now" / "Later" |
| R15 | Gameplay, Pasar Malam | stalls, Abang Burger on the platform, rain, durian and cendol in flight, puddles, HUD |
| R16 | Burger Rush | Abang Burger frenzy, five-burger burst, "BURGER RUSH!" banner |

Tutorial tips (phase 2) use a Stardew-style tip box: Ali's portrait with a name plate and a short line of text.

---

## 12. Motion and feedback table

P1 = phase 1 minimum, P2 = phase 2 juice. Voice callouts are rate-limited so they never stack.

| Event | Visual | Audio | Voice | Haptic (Android, optional) |
|---|---|---|---|---|
| Catch | P1: item pops into the tray. P2: tray dip, puff, floating +points, score chip bump | pop + tray clink | none | none |
| Perfect | P1: MANTAP! callout. P2: gold burst, 40 ms hit-stop | ding | "Mantap!" (max once per 3 s) | none |
| Combo x2 reached | P1: badge appears. P2: badge slam, SHIOK! | rising arpeggio | "Shiok!" | none |
| Combo x3 reached | P1: badge flame. P2: TERBAIK!, customers cheer | bigger arpeggio | "Terbaik!" | none |
| Combo break | P2: badge shatters | falling blip | none | none |
| Drop | P1: splat, meter segment fills. P2: Oyen may steal it, chef facepalm | type-specific splat | "Aiyo!" (max once per 5 s) | none |
| Meter full, life lost | P1: heart breaks, meter flashes (max 3 Hz). P2: small shake | chef grunt + life-lost sting | none | 60 ms |
| Bomb touch | P1: explosion, soot Ali, ALAMAK!. P2: shake, 80 ms hit-stop, customers duck | explosion | "Alamak!" | 120 ms |
| Bomb floor blast | P1: explosion | smaller explosion | none | none |
| Golden catch | P1: FUYOH! callout. P2: gold burst, shimmer trail | shimmer | "Fuyoh!" | none |
| Level up | P1: LEVEL UP! banner | level-up jingle | P2: "Cepat sikit!" | none |
| Extra life | P1: heart pops in, toast | 1-up jingle | none | none |
| Boss warning | P2: chef turns red, banner | siren + wok clang | "Chef amuk!" | pattern |
| Boss cleared | P2: PUAS HATI!, chef happy | fanfare | "Puas hati!" | none |
| Game over | P1: slow-motion faint | game-over jingle | "Game over lah!" | 200 ms |
| New best | P1: NEW BEST! stamp. P2: confetti | fanfare | "Rekod baru!" | none |
| Unlock (P3) | toast + popup | unlock fanfare | none | none |

Limits: screen shake at most 3 logical px for at most 200 ms; hit-stop at most 80 ms; both off with reduced motion or the screen-shake setting.

---

## 13. Audio direction

| Track | Direction |
|---|---|
| Title | warm, relaxed chiptune lounge, about 96 BPM, tabla and a soft plucked melody, 60-90 s seamless loop |
| Mamak gameplay | upbeat chiptune about 140 BPM with tabla and kompang hits and a catchy hook, family-friendly, 90 s seamless loop |
| Boss layer | 8-bar intensified version (extra percussion, siren synth) in the same key and tempo, crossfaded or layered |
| Pasar Malam | dangdut-flavoured chiptune groove about 120 BPM (gendang, synth bass) plus a crowd ambience bed |
| Jingles | game over (comic descending, 2 s), new best (fanfare, 3 s), unlock (kompang fanfare, 3 s) |

SFX list: ui_click, ui_back, ui_toggle, catch_pop, tray_clink, perfect_ding, splat_dough, splat_rice, glass_shatter, splat_generic, bomb_fuse (loop), bomb_explode, bomb_explode_small, life_lost, jump, land, dive_whoosh, belly_slide, combo_up_x2, combo_up_x3, combo_break, level_up, extra_life, boss_siren, wok_clang, rapid_whoosh, cat_meow, cat_steal, stool_clatter, puddle_slip, crowd_cheer, crowd_groan, durian_thud, chilli_sizzle, rain_loop, receipt_print, countdown_tick, countdown_go.

Voices: short (at most 1 s), dry, trimmed, natural Malaysian pronunciation, playful energy. Ali voices his own reactions (Aiyo!, Alamak!); an upbeat announcer-style voice does the praise callouts. The audio task picks voices and records choices in `assets/audio/README.md`.

Loudness targets: SPEC section 11.

---

## 14. Accessibility rules

- Reduced motion (defaults to the OS setting): no shake, no hit-stop, fewer particles, no full-screen flashes, panels fade instead of bounce.
- No flashing faster than 3 Hz anywhere.
- Every item and hazard is distinguishable by silhouette and animation, and hazards also by sound.
- Text at least 8 logical px and 4.5:1 contrast against its panel.
- Visible keyboard focus on every interactive element.

---

## 15. Asset formats, naming and pipeline checks

### 15.1 Folders and names
```
assets/
  reference/    R05-gameplay-early.desktop.png (640x360) + .desktop@3x.png (1920x1080 preview)
                R05-gameplay-early.phone.png (794x360)   + .phone@3x.png
  sprites/      characters/ali_run.png + ali_run.json, items/item_roti_canai.png, vfx/vfx_explosion.png
                _preview/ animated GIF previews for critics
  backgrounds/  bg_mamak_wall.png, bg_mamak_ceiling.png, bg_title_exterior.png, bg_pasar_stalls.png
  ui/           ui_panel_songket.png, ui_button_primary.png, icon_heart.png, logo_large.png
  fonts/        chosen pixel fonts + LICENSE files + generated bitmap fonts
  audio/        music/, sfx/, voice/ + README.md (sources, voices, loudness)
  prompts/      one JSON per generated asset: provider, model, prompt, parameters, seed, date, cost
  ledger.csv    every generation call with its estimated cost
  _raw/         raw generations (git-ignored)
```
Names are `snake_case`. Character sheets are `<character>_<animation>`. Items `item_<name>`, hazards `hazard_<name>`, VFX `vfx_<name>`, icons `icon_<name>`.

### 15.2 Sheet format
- One horizontal strip per animation, fixed frame size, frames left to right, 0 px padding.
- A JSON file next to each sheet: `{ frameWidth, frameHeight, frames, fps, loop, anchor: {x, y}, squashFrames: [] }`.
- Backgrounds are separate layer PNGs at the 864x360 canvas size (or tileable strips) so they can parallax or animate.

### 15.3 Automated checks (run by `scripts/assets/check`, built in task 05)
1. Alpha is binary (0 or 255) in every sprite.
2. Every opaque colour is in the master palette.
3. Image size equals frame size times frame count.
4. Ground animations keep the feet baseline on the same row in every frame.
5. Silhouette height varies at most 2 px between frames, except frames listed in `squashFrames`.
6. No stray single pixels (islands of 1 px) except in sparkle VFX.
7. Colour count per frame within the limits in section 3.
8. At least 90% of silhouette edge pixels use an outline or darkest-shade colour.
9. Reference screens are true pixel art at their logical size (grid check passes at scale 1).

A sheet that passes the checks still needs a critic verdict (consistency, readability, appeal, cultural guidelines) from its animated preview.

---

## 16. Generation budget ($100 total, all generation including audio)

| Task | Cap (USD) |
|---|---|
| 04 Style exploration and reference screens | 20 |
| 05 Pipeline samples | 3 |
| 06 Ali | 14 |
| 07 Anneh Rajan | 10 |
| 08 Supporting cast | 12 |
| 09 Items, hazards, VFX | 8 |
| 10 Environments and title art | 10 |
| 11 UI kit and logo | 6 |
| 20 Mamak audio (ElevenLabs) | 4 |
| 26 Pasar Malam audio | 1 |
| Reserve (released by the lead on request) | 12 |

Rules: check the provider's current published price before each batch and log every call in `assets/ledger.csv`. Explore with cheaper models, use premium models only for finals. A task that would exceed its cap stops and reports to the lead agent. Redrawing in code costs nothing and is allowed after a failed critic verdict.

---

## Change log
- 2026-11-29: v1.0.
- 2026-11-29: generation budget raised from $50 to $100 by the user; caps in section 16 re-split.
- 2026-11-29: art style locked by blind judging (task-20261129-04). Winner: **OpenAI gpt-image-2 at quality high**, preferred by all three judges on all four screens. R01-R16 are generated with it.
  - Candidates: R02 title and R05 gameplay (early), desktop 640x360 and phone 794x360, from gpt-image-2, Google Nano Banana 2.1 (2K) and Recraft V4.1 (via OpenRouter), each snapped to true size and the master palette and lettered A-L at random. Judges: three separate fresh-context wf-code-reviewer sub-agents (claude-sonnet-5.5, gpt-5.6-sol, claude-opus-5) with the AGENTS.md section 5 rubric. Result: gpt-image-2 took 12 of 12 screen picks and 3 of 3 overall picks; the other two models took none.
  - Why it won: one pixel density and palette across background, characters and UI; warm amber shop light against a navy night; the most Malaysian detail, all of it correct (24 JAM signboard, Jalur Gemilang bunting with crescent and star, RM price board, teh tarik station, football TV, plastic stools, kapchai); one riveted brushed-steel UI kit shared by the title menu and the HUD; food that stays nameable over a detailed set. The losing models were flatter or chunkier and showed clipped signs and HUD plates, misread pixel glyphs ("NOW TO PLAY", "BEST DD4800"), bunting that reads as US flags, and item shadows painted on the wall.
  - Weaknesses the full set must fix: it is the darkest and grainiest of the three looks (about twice the single-pixel speckle); the desktop gameplay candidate drew no floor shadow under the items (the phone one did); the title's dark navy labels on slate secondary buttons are a weak spot; satay is the weakest item against the steel counter. No candidate showed a bomb, so hazard clarity in this style is still unproven.
  - Evidence: `progress/evidence/task-20261129-04/style-judging/`.
- 2026-11-29: reference set review round 1 (task-20261129-04). R04 how-to-play is two pages: R04 is page 1 (controls, food points, bomb, page dots 1/2, Back and Next) and the new R04b is page 2 (perfect, combo, Boss Marah meter rule, lives, bombs, Prev and Back). The new R12b shows the Reset data confirmation (maroon dialog, Cancel focused by default) over the dimmed settings screen. R14 is redrawn over the dimmed results screen. The reference set is now 35 images (R04b and R12b, each desktop and phone, added).
- 2026-11-29: UI kit, fonts, logos and touch controls built (task-20261129-11). Fonts: Jersey 10 (display) and Tiny5 (body). Primary button face is ed-3, not ed-2, to reach 4.5:1 with gold text. Adds a dark steel panel (ui_panel_steel_dark) for light text on HUD chips, tileable trims (songket lattice, receipt teeth, dashes, marble) beside the 9-slice panels, and the wordmark one-line logo. Sheet JSON may carry 	ile: true; check skips the outline check for tiles.
