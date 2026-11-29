"""Prompts for task-20261129-10 (environment art). One entry per generation call; see env_gen.py."""

STYLE = (
    "Art style: polished, cosy indie-game pixel art with a distinct Malaysian identity, the same look as the rest of the game. "
    "The picture is one 864x360-pixel game background enlarged with nearest-neighbour scaling, so every art pixel is a crisp "
    "square block of the same size, about 864 art pixels across the full width. No anti-aliasing, no blur, no smooth "
    "gradients, no film grain or noise texture, no painterly texture, no 3D rendering, no photorealism, no grunge, rust "
    "streaks or stains. Warm saturated colours against cool night blues; 1-pixel outlines in dark brown (#2B1B17) or dark "
    "navy (#1C2233), never pure black; 3 to 4 shading tones per material with light from the top-left; chunky rounded "
    "shapes. Clean flat areas stay clean (no speckle). Use a small limited palette: mint tiles #A8E0CC #7CC4AF #4F9585, "
    "cream and marble #FFF1D6 #F2D9AE #D9B47F, steel #F2F5F7 #C5CED6 #8C99A6 #56616E, wood #D9914A #A9622F #6E3B1E, "
    "red stools #F0605A #C73C3F #8A2433, blue stools #5FA2F0 #3A6FC7 #26488A, terrazzo floor #D8C7B0 #B39E86 #857160, "
    "night blues #141A33 #222B52 #3A3F73 #5B4A86, warm lights #FFF6D8 #FFD36E #FFAA4C. "
    "No animals, no food flying in the air. No real brands, logos or trademarks, no real "
    "landmarks, no religious symbols, no alcohol, no pork, no smoking. No watermark, signature or frame around the "
    "picture; the picture is the background itself, full-bleed from edge to edge."
)

FLAT = (
    " The background of the picture is one perfectly flat solid magenta (#FF00FF) colour with nothing else on it: no ground "
    "line, no shadow, no gradient, no border."
)

PROMPTS: dict[str, str] = {}

PROMPTS["mamak-base-01"] = (
    "A flat side-view game background, 2.4:1 landscape: the interior of the Malaysian mamak restaurant 'Restoran Mamak "
    "Mania' at night, one fixed screen, flat front view with no perspective tilt, no characters. Layout by height: the top "
    "11% is a plain dark-wood ceiling with white fluorescent tubes and one line of warm string-light bulbs hung just below "
    "it; there are NO ceiling fans (the ceiling must be empty of fans); 11% to 42% is a back wall of plain, calm, "
    "low-contrast square mint-green tiles (#A8E0CC with thin #7CC4AF grout lines, no stains) carrying a maroon price board "
    "with gold frame reading 'ROTI CANAI RM1.50' and 'TEH TARIK RM2.00' on the left, a round wall clock with a plain white "
    "face and NO clock hands in the middle, a small framed photo of a shopfront, a wall-mounted flat TV on the right whose "
    "screen is plain dark grey and blank, and a swag of Jalur Gemilang flag bunting between the clock and the TV; 42% to "
    "56% is a long stainless-steel kitchen counter platform spanning the whole arena, with a flat roti tawa griddle and two "
    "empty curry pots (no steam, lids off) on its left and a drinks station with steel mugs and a kettle at its right end; "
    "56% to 84% is a calm, low-contrast dining area with three cream marble-top tables, each with red and blue plastic "
    "stools, napkin holders and chilli-sauce bottles; the floor line is at 84% of the height; the bottom 16% is the front "
    "edge of a beige terrazzo floor with one round drain cover. The air above the floor must stay calm and uncluttered. "
    "The left 13% of the picture, outside the shop, shows a dark shop pillar and a small parked kapchai motorbike on the "
    "night pavement under a street lamp; the right 13% shows a drinks fridge with plain unlabelled bottles and the dark "
    "night street beyond. " + STYLE
)

PROMPTS["title-base-01"] = (
    "A flat front-view game background, 2.4:1 landscape: the storefront of a cheerful 24-hour Malaysian mamak restaurant at "
    "night, one fixed screen, no characters, no menu, no buttons, no logo. Top 38%: a night-sky gradient from deep navy "
    "(#141A33) at the top through #222B52 and #3A3F73 to dusky purple (#5B4A86) near the horizon, with small single-pixel "
    "twinkling stars, a thin crescent moon at upper left, and a dark generic city skyline of boxy high-rise silhouettes with "
    "a few tiny lit windows, no real landmarks. Middle band: a low shophouse storefront spanning the central 75% of the "
    "width, with open roller shutters and warm yellow light spilling from the interior (ceiling fans, steel counter, "
    "tables), green pillars, and above the entrance a big yellow-and-red signboard reading exactly 'RESTORAN MAMAK MANIA "
    "24 JAM'; strings of warm light bulbs swag from the signboard to two tall street lamps at the far left and far right. "
    "Below: a pavement with a few cream marble tables with red and blue plastic stools, a small parked kapchai motorbike "
    "at the right edge, and a kerb with a yellow-and-dark painted edge along the bottom. Keep the lower 16% a plain calm "
    "pavement. " + STYLE
)

PROMPTS["pasar-base-01"] = (
    "A flat side-view game background, 2.4:1 landscape: a Pasar Malam night-market street at night, one fixed screen, flat "
    "front view, no characters, no rain, dry weather. From back to front: a night sky strip at the top with a few stars; "
    "generic low shophouse facades with a few lit windows behind; a row of three and a half market stalls on a raised back "
    "platform under blue, orange-red and red-and-white striped tarps, with warm hanging bulbs on cables, a small red "
    "generator on the right, empty stall counters with goods (stacked apam balik, cendol jar with green jelly, burger "
    "griddle) and no vendors, and stall banners reading exactly 'APAM BALIK', 'BURGER' and 'CENDOL'; in front of the stalls "
    "three layers of simple dark crowd silhouettes (faceless, back view, mixed heights) in rows; then a dark asphalt road "
    "in the foreground with painted white dashed lines. The floor line is at 84% of the height. Keep the air above the floor "
    "calm and uncluttered, and the crowd rows dark and low in contrast. " + STYLE
)

GRID_STYLE = (
    "Art style: polished, cosy indie-game pixel art with a distinct Malaysian identity, the same look as the rest of the game. "
    "Every art pixel is a crisp square block of the same size. No anti-aliasing, no blur, no smooth gradients, no film "
    "grain or noise texture, no 3D rendering, no photorealism. 1-pixel outlines in dark brown (#2B1B17), never pure black; "
    "3 to 4 shading tones per material with light from the top-left. No text, no letters, no watermark, no signature, no "
    "labels, no frame numbers, no dividing lines between the cells."
)

PROMPTS["fan-grid-01"] = (
    "A 2x2 grid of four equal square cells (two rows of two), each cell holding the SAME ceiling fan as an animation "
    "frame of one spinning cycle, left to right then top to bottom. The fan is a dark-wood ceiling fan with a short steel "
    "down-rod starting at the very top edge of the cell, a dark steel motor housing and three wide dark-wood blades, seen "
    "from the side and slightly from below, centred horizontally, about 90% of the cell width wide, identical size and "
    "position in every cell. Each frame rotates the blades by 30 degrees further than the previous one, so the blade tips "
    "sweep in a flat ellipse around the motor; in every frame two blades are visible on the left and right and one points "
    "toward the viewer or away. Nothing else in the cells. " + FLAT + " " + GRID_STYLE
)

PROMPTS["steam-grid-01"] = (
    "A 3x2 grid of six equal square cells (three columns, two rows), each cell holding one animation frame of a looping "
    "wisp of white steam rising from the bottom centre of the cell upward, as from a hot curry pot. The wisp is made of "
    "chunky hard-edged pixel puffs in three flat tones (white #F2F5F7, light grey #C5CED6, mid grey-blue #8C99A6), "
    "starting thin and bright at the bottom edge, curling gently left and right and fading into smaller puffs near the "
    "top. Each of the six frames shows the wisp in a different phase of one smooth loop, the base at the same place at "
    "the bottom centre of every cell, about 35% of the cell width wide and 90% of the cell height tall. Nothing else in the "
    "cells. " + FLAT + " " + GRID_STYLE
)

PROMPTS["tv-grid-01"] = (
    "A 2x2 grid of four equal 16:9 landscape cells (two rows of two), each cell holding one animation frame of the picture "
    "on a wall TV screen showing a football match on a green pitch seen from the side stand: a light-and-dark striped "
    "green pitch, white line markings, a goal on the right, a blurry dark crowd in the top strip, and about six tiny "
    "players in plain red and plain blue shirts (no logos, no numbers, no crests) and a white ball. In the four frames the "
    "players run and the ball moves a little further each time, so the four frames loop as a short play. Only the "
    "screen picture fills each cell completely edge to edge, with no TV frame. No text, no scoreboard. " + GRID_STYLE
)

PROMPTS["pasar-base-02"] = (
    "A flat side-view game background, 2.4:1 landscape: a Pasar Malam night-market street at night, one fixed screen, flat "
    "front view, no characters in front, dry weather, no rain. Layout by height from the top: 0% to 10% night sky with a "
    "few small stars; 8% to 30% generic low shophouse facades with a few lit windows and tiled roofs; 18% to 60% a row of "
    "three and a half market stalls on a raised back platform under blue, orange-red and red-and-white striped tarps, with "
    "warm hanging bulbs on cables, a small red generator at the right end, stall counters showing goods (stacked apam balik, "
    "a cendol jar with green jelly, a burger griddle) and no vendors, and wooden stall banners reading exactly 'APAM "
    "BALIK', 'BURGER' and 'CENDOL'; 60% to 78% three rows of simple faceless dark crowd silhouettes seen from behind "
    "(heads and shoulders only, mixed heights, all in dark navy, low contrast), the third row ending exactly at 78%; then "
    "from 78% a plain dark asphalt road filling the whole bottom 22% of the picture, with a low kerb line at 78% and a "
    "row of white dashed painted lane lines at 92%, and nothing else on the road. The road must be completely empty. Keep "
    "the air in front of the stalls calm and uncluttered. " + STYLE
)