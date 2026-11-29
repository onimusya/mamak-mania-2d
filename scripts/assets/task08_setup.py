#!/usr/bin/env python3
"""Task-20261129-08: set up reference boards, anchor specs and chunk specs for all 8 supporting-cast characters.
Run once from the repo root before any API calls:
  python scripts/assets/task08_setup.py [--dry-run]
Outputs under assets/_raw/task-20261129-08/ (main checkout, git-ignored).
Needs Pillow.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TASK = "task-20261129-08"
RAW = ROOT / "assets" / "_raw" / TASK
REF = ROOT / "assets" / "reference"
MAGENTA = (255, 0, 255, 255)
CAP = 12

# ---------------------------------------------------------------------------
# Reference crop specs: (source_file, box, dest_name)
# box = (x0, y0, x1, y1) in @3x coordinates (1920x1080 source).
# ---------------------------------------------------------------------------
CROPS = {
    # Abang Teh – visible in R06 (right side of counter, pulling tea)
    "ateh_r06_body": ("R06-gameplay-chaos.desktop@3x.png", (1035, 190, 1270, 525)),
    "ateh_r06_face": ("R06-gameplay-chaos.desktop@3x.png", (1055, 190, 1200, 330)),
    "ateh_r06_body2": ("R06-gameplay-chaos.desktop@3x.png", (1032, 220, 1275, 510)),  # slight offset for variety

    # Oyen – not visible in references; we describe it purely in text (no reference crop).

    # Customer A: pakcik, batik shirt, newspaper, glasses – visible in R06, R07, R08
    "custa_r06_body": ("R06-gameplay-chaos.desktop@3x.png", (0, 495, 210, 765)),
    "custa_r07_body": ("R07-chef-amuk.desktop@3x.png", (0, 490, 215, 765)),
    "custa_r08_duck": ("R08-bomb-hit.desktop@3x.png", (0, 475, 220, 795)),

    # Customer B: student, green hoodie, glasses, laptop – visible in R06, R07, R08
    "custb_r06_body": ("R06-gameplay-chaos.desktop@3x.png", (190, 495, 390, 760)),
    "custb_r07_body": ("R07-chef-amuk.desktop@3x.png", (185, 490, 390, 760)),
    "custb_r08_duck": ("R08-bomb-hit.desktop@3x.png", (180, 575, 395, 795)),

    # Customer C: auntie, patterned blouse, hand fan, shopping bag – right side in R06, R07
    "custc_r06_body": ("R06-gameplay-chaos.desktop@3x.png", (880, 490, 1095, 760)),
    "custc_r07_body": ("R07-chef-amuk.desktop@3x.png", (1245, 490, 1440, 765)),

    # Customer D: football fan, plain red jersey – far right in R06, R07
    "custd_r06_body": ("R06-gameplay-chaos.desktop@3x.png", (1140, 490, 1350, 760)),
    "custd_r07_body": ("R07-chef-amuk.desktop@3x.png", (1455, 490, 1680, 765)),

    # Abang Burger – R15 (calm, behind stall), R16 (rush, center)
    "burger_r15_body": ("R15-gameplay-pasar.desktop@3x.png", (30, 190, 245, 460)),
    "burger_r16_body": ("R16-burger-rush.desktop@3x.png", (715, 180, 1100, 720)),
    "burger_r16_face": ("R16-burger-rush.desktop@3x.png", (780, 185, 980, 395)),
}

# Character text descriptions (costume locks for every generation call).
CHARACTERS = {
    "ateh": (
        "The character is Abang Teh, a lanky young tea master (teh tarik specialist), about 22, drawn exactly like "
        "the reference tiles: warm brown skin (medium skin-b tone), short neat dark hair, friendly wide grin with "
        "bright teeth, big dark eyes with small white highlights, a white sleeveless undershirt, dark long trousers, "
        "brown sandals, a folded white cloth on top of his head (the classic towel worn by teh-stall workers). "
        "He holds a tall steel mug (teh-tarik mug, stainless, slightly tapered) in each hand unless a frame says "
        "otherwise. Tall and lanky with a slim build; his head is large and chunky, about one third of his body "
        "height. Wide or low poses are drawn so the whole figure stays inside its cell with a margin. "
        "No religious symbols, no logos, no text, no brands."
    ),
    "oyen": (
        "The character is Oyen, a chubby orange tabby cat with a smug face. Drawn exactly like the reference "
        "tiles: solid orange body with two or three darker orange tabby stripes on the back and tail, white "
        "belly and white inner paws, big round golden-yellow eyes with slitted pupils, a small triangular pink "
        "nose, a wide smug closed-mouth smirk, small rounded triangular ears, a thick curling tail. Very chunky "
        "cartoon proportions: round barrel body, short legs, large flat head. No text, no accessories, no hat."
    ),
    "cust_a": (
        "The character is Customer A, a friendly older pakcik (uncle) in his 50s, drawn exactly like the "
        "reference tiles: slightly heavyset, medium-dark warm brown skin (skin-c tone), short salt-and-pepper "
        "grey-black hair, small neat black moustache, wire-frame rectangular glasses, big expressive dark eyes. "
        "Wearing a loose short-sleeve batik shirt in warm brown/orange/cream with a traditional batik pattern "
        "(rounded organic shapes in ochre, brown, cream). He is SEATED throughout all animations: sitting on a "
        "red or blue plastic stool at a marble-top table. A folded Malay-language newspaper is visible on the "
        "table beside him in seated frames. No religious symbols, no logos, no football crests."
    ),
    "cust_b": (
        "The character is Customer B, a young university student about 20, drawn exactly like the reference "
        "tiles: slim, medium warm brown skin (skin-b tone), short dark hair, round wire-frame glasses, big dark "
        "eyes with small white highlights, round cheerful face. Wearing a plain green hoodie (or green long-"
        "sleeve top). He is SEATED throughout all animations: sitting on a red or blue plastic stool at a "
        "marble-top table. An open silver-grey laptop is on the table in front of him in seated frames. "
        "No religious symbols, no logos, no football crests."
    ),
    "cust_c": (
        "The character is Customer C, a friendly auntie in her 40s, drawn exactly like the reference tiles: "
        "medium brown skin (skin-b/c tone), black hair in a neat bun, big warm dark eyes with small white "
        "highlights, wearing a cheerful patterned blouse in purple/pink tones with a small floral print. "
        "She is SEATED throughout all animations: sitting on a red or blue plastic stool. She holds a green "
        "folding hand fan in one hand; a woven-checkered green-and-white shopping bag sits on the floor "
        "beside her stool in seated frames. No religious symbols, no logos, no football crests."
    ),
    "cust_d": (
        "The character is Customer D, an enthusiastic young man in his 20s, drawn exactly like the reference "
        "tiles: athletic medium-dark build, darker warm brown skin (skin-d tone), short dark hair, big dark "
        "eyes with small white highlights, broad grin. Wearing a plain red jersey (no badge, no crest, no "
        "number, no brand, no logo — a completely plain red jersey). He is SEATED throughout all animations: "
        "sitting on a red or blue plastic stool at a marble-top table. No religious symbols, no logos."
    ),
    "burger": (
        "The character is Abang Burger, a stocky energetic burger vendor in his 30s, drawn exactly like the "
        "reference tiles: medium-dark warm brown skin (skin-c/d tone), short dark hair, wide excited grin "
        "with bright teeth, big dark eyes, wearing a dark navy snapback cap worn backwards, a white apron "
        "over a dark t-shirt, the apron has three to four red-brown tomato-sauce stain blobs. Strong thick "
        "arms. His head is large and chunky, about one third of his body height. Wide poses are drawn so the "
        "whole figure, arms included, stays inside its cell with at least 40 px of margin. "
        "No religious symbols, no logos, no text, no brands, no football crests."
    ),
}

# Anchor specs: for each character, which reference crops are used and what the anchor should show.
ANCHOR_SPECS = {
    "ateh": {
        "ref_crops": ["ateh_r06_body", "ateh_r06_face", "ateh_r06_body2"],
        "frame_size": "64x80", "k": 6,
        "poses": [
            "STANDING POSE, full body: Abang Teh standing upright, facing right, feet together, holding one "
            "tall steel teh-tarik mug in each hand at his sides. All costume details clear: white undershirt, "
            "dark trousers, white cloth on head, brown sandals. Friendly grin. Feet on the bottom baseline.",
            "RUNNING POSE: Abang Teh running to the right, one mug held high, the other at his side, body "
            "leaning forward, long legs in mid-stride, the cloth on his head flying back.",
            "FACE CLOSE-UP: just Abang Teh's head and face, large and clear, friendly wide grin, white cloth "
            "on head, dark hair visible. No body.",
        ],
    },
    "oyen": {
        "ref_crops": [],  # No reference crops; described purely in text
        "frame_size": "32x24", "k": 12,
        "poses": [
            "RUNNING POSE: Oyen the orange tabby cat running to the right, low to the ground, all four paws "
            "in mid-stride, mouth in a smug grin, tail raised up and curling, chubby body.",
            "SITTING POSE: Oyen sitting facing right (slight 3/4 view), front paws together on the ground, "
            "tail curled around his side, smug face, big golden eyes half-closed contentedly.",
            "FACE CLOSE-UP: just Oyen's large flat head and face, big golden eyes, smug smirk, tiny pink "
            "nose, orange fur with darker stripe on forehead, small rounded ears.",
        ],
    },
    "cust_a": {
        "ref_crops": ["custa_r07_body", "custa_r06_body", "custa_r08_duck"],
        "frame_size": "48x64", "k": 8,
        "poses": [
            "SEATED WATCHING POSE: Customer A seated on a red plastic stool, turned slightly right to watch "
            "food flying, hands folded on a marble-top table, newspaper beside him, slight raised-eyebrow "
            "expression of interest. Feet on the floor baseline.",
            "SEATED CHEERING POSE: Customer A seated, both arms raised up in celebration, big grin, "
            "newspaper fluttering.",
            "FACE CLOSE-UP: Customer A's head and face, wire-frame glasses, salt-and-pepper hair, small "
            "moustache, interested expression.",
        ],
    },
    "cust_b": {
        "ref_crops": ["custb_r07_body", "custb_r06_body"],
        "frame_size": "48x64", "k": 8,
        "poses": [
            "SEATED WATCHING POSE: Customer B seated on a blue plastic stool, turned slightly right, one "
            "hand on the laptop, mouth open in surprise watching food fly, round glasses, green hoodie.",
            "SEATED CHEERING POSE: Customer B seated, fist raised, big grin, laptop screen visible, "
            "glasses gleaming.",
            "FACE CLOSE-UP: Customer B's head and face, round glasses, short dark hair, cheerful round "
            "face.",
        ],
    },
    "cust_c": {
        "ref_crops": ["custc_r07_body", "custc_r06_body"],
        "frame_size": "48x64", "k": 8,
        "poses": [
            "SEATED WATCHING POSE: Customer C seated on a red plastic stool, holding her green fan in one "
            "hand, turning her head to watch, wide-eyed expression, patterned blouse, bag beside stool.",
            "SEATED CHEERING POSE: Customer C seated, waving her green fan enthusiastically, big smile, "
            "one hand raised.",
            "FACE CLOSE-UP: Customer C's head and face, black hair in a bun, warm smile, bright eyes.",
        ],
    },
    "cust_d": {
        "ref_crops": ["custd_r07_body", "custd_r06_body"],
        "frame_size": "48x64", "k": 8,
        "poses": [
            "SEATED WATCHING POSE: Customer D seated on a blue plastic stool, leaning forward on a marble "
            "table, eyes wide watching food fly, plain red jersey (no logo), hands on table.",
            "SEATED CHEERING POSE: Customer D seated, both fists raised, mouth open in a shout of "
            "excitement, red jersey.",
            "FACE CLOSE-UP: Customer D's head and face, short dark hair, excited grin, athletic face.",
        ],
    },
    "burger": {
        "ref_crops": ["burger_r16_body", "burger_r15_body", "burger_r16_face"],
        "frame_size": "64x80", "k": 6,
        "poses": [
            "STANDING POSE, full body: Abang Burger standing upright, facing right, arms at his sides, "
            "backwards cap, white apron with sauce stains, calm confident expression. Feet on the "
            "bottom baseline.",
            "ACTION POSE: Abang Burger leaning forward, one arm raised with a burger held in his hand "
            "(a round burger bun, the game will spawn it as a separate item), ready to throw, excited "
            "face, the apron swinging forward.",
            "FACE CLOSE-UP: just Abang Burger's head and face, backwards dark cap, wide grin, big dark "
            "eyes with white highlights, sauce-stain apron visible at the neckline.",
        ],
    },
}

# Chunk specs for each character's animations.
CHUNKS = {
    # --- Abang Teh ---
    "ateh_idle_pull_a": {
        "char": "ateh", "sheet": "ateh_idle_pull",
        "fps": 10, "loop": True,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "TEH TARIK PULL 1 of 8, start: Abang Teh stands slightly crouched, holding one tall steel mug "
            "high above his head with the right arm extended up, and the other mug at waist level in his "
            "left hand, feet apart. A thin stream of dark brown teh tarik liquid pours from the high mug "
            "in a slight arc (this stream IS part of this animation). Grinning proudly.",
            "TEH TARIK PULL 2 of 8, pour: the right arm extends higher, the stream of teh tarik is now "
            "longer, reaching from the high mug to the low mug, a slight steamy swirl near the top. "
            "Body upright, proud showman posture.",
            "TEH TARIK PULL 3 of 8, peak: arms at their maximum stretch — right arm fully extended above "
            "head, left arm fully extended downward, the teh tarik stream at its longest between them, "
            "rising slightly on tiptoe.",
            "TEH TARIK PULL 4 of 8, mid-pull: beginning to bring the arms back, the stream still "
            "flowing, body settling back down from tiptoe, eyes following the stream.",
        ],
    },
    "ateh_idle_pull_b": {
        "char": "ateh", "sheet": "ateh_idle_pull",
        "fps": 10, "loop": True,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "TEH TARIK PULL 5 of 8, return: arms returning toward each other, the stream shortening, "
            "body settling, the right arm coming down toward chest level.",
            "TEH TARIK PULL 6 of 8, reverse: left arm now rising, right arm lowering, preparing to pour "
            "back the other way, stream reconnecting between both mugs.",
            "TEH TARIK PULL 7 of 8, reverse pour: left arm rising above the head, right arm lower, "
            "the stream flowing upward from low-mug to high-mug, the same teh tarik stream. Body leaning "
            "slightly to the left side now.",
            "TEH TARIK PULL 8 of 8, reverse peak: left arm fully extended above head, right arm "
            "extended downward, teh tarik stream at full length from high-left to low-right — the mirror "
            "of frame 3. This frame flows back to frame 1.",
        ],
    },
    "ateh_throw": {
        "char": "ateh", "sheet": "ateh_throw",
        "fps": 15, "loop": False,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "THROW 1 of 4, windup: Abang Teh draws his right arm back behind his shoulder, one steel mug "
            "held in that raised hand ready to throw, left hand held out for balance, feet apart in a "
            "throwing stance, one eyebrow raised in focus.",
            "THROW 2 of 4, release: arm swings forward in a throwing motion, hand now open (the mug has "
            "just left his hand — do NOT draw the mug in his hand), body rotating into the throw, "
            "leaning forward, eyes locked forward.",
            "THROW 3 of 4, follow-through: throwing arm swings fully through the motion, now pointing "
            "forward and downward, other arm swept back for balance, body leaning forward, satisfied grin.",
            "THROW 4 of 4, recovery: standing upright, both arms returning to relaxed sides, the second "
            "mug still held in left hand, taking a breath, grinning.",
        ],
    },
    "ateh_cheer": {
        "char": "ateh", "sheet": "ateh_cheer",
        "fps": 8, "loop": True,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "CHEER 1 of 4, anticipation: crouching slightly, both mugs held together at chest, preparing "
            "to celebrate, big grin, knees slightly bent.",
            "CHEER 2 of 4, jump: jumping up slightly, both mugs raised high above his head, big open-"
            "mouth cheer, the white cloth on his head flying up.",
            "CHEER 3 of 4, peak: at the peak of the small jump, mugs held high, biggest grin, the cloth "
            "flapping, eyes wide with joy.",
            "CHEER 4 of 4, land: landing back down, mugs still raised, bouncing with energy, laughing.",
        ],
    },

    # --- Oyen the cat ---
    "oyen_run_a": {
        "char": "oyen", "sheet": "oyen_run",
        "fps": 14, "loop": True,
        "frame_size": "32x24", "k": 12,
        "poses": [
            "OYEN RUN 1 of 6, right contact: running to the right, right front paw and left back paw "
            "extended forward in a gallop, left front and right back paws pulling back, body low, smug face.",
            "OYEN RUN 2 of 6, airborne: all four paws off the ground in the floating phase of a gallop, "
            "body fully stretched horizontal, tail streaming behind.",
            "OYEN RUN 3 of 6, left contact: left front paw and right back paw striking the ground, right "
            "front and left back paws pulling through, body low, mouth slightly open.",
            "OYEN RUN 4 of 6, right contact mirror: right front paw landing, left back paw landing, "
            "slightly different position than frame 1, chubby body squashing slightly on impact.",
        ],
    },
    "oyen_run_b": {
        "char": "oyen", "sheet": "oyen_run",
        "fps": 14, "loop": True,
        "frame_size": "32x24", "k": 12,
        "poses": [
            "OYEN RUN 5 of 6, airborne 2: all four paws off the ground again, body stretched, tail up, "
            "smug grin wide.",
            "OYEN RUN 6 of 6, left contact mirror: left front paw touching down, chubby body low, "
            "this frame flows back into frame 1.",
        ],
    },
    "oyen_grab": {
        "char": "oyen", "sheet": "oyen_grab",
        "fps": 12, "loop": False,
        "frame_size": "32x24", "k": 12,
        "poses": [
            "OYEN GRAB 1 of 3, lunge: Oyen lunges forward to the right, front paws reaching out wide to "
            "grab something off the floor, back haunches raised, eyes wide and greedy.",
            "OYEN GRAB 2 of 3, snatch: front paws clamped down on the ground (the game object is NOT "
            "drawn — Oyen grabs empty air here), crouching low with haunches in the air, smug triumphant "
            "face, eyes narrowed with satisfaction.",
            "OYEN GRAB 3 of 3, pull back: pulling back with the imaginary item, all four paws flat on "
            "the ground, haunches low, the smug face with a wide grin, preparing to run.",
        ],
    },
    "oyen_carry_run_a": {
        "char": "oyen", "sheet": "oyen_carry_run",
        "fps": 14, "loop": True,
        "frame_size": "32x24", "k": 12,
        "poses": [
            "OYEN CARRY RUN 1 of 6: running to the right carrying a small generic morsel in his mouth "
            "(a tiny pale yellow blob — a small piece of food, NOT a game-sized item), right contact "
            "phase of gallop, smug triumphant expression even while running.",
            "OYEN CARRY RUN 2 of 6: airborne phase, all four paws off the ground, body stretched, "
            "small morsel visible in mouth.",
            "OYEN CARRY RUN 3 of 6: left contact phase, body low, paws repositioned, morsel still in "
            "mouth, tail streaming.",
            "OYEN CARRY RUN 4 of 6: right contact again, chubby body bouncing slightly, smug face, "
            "small morsel in mouth.",
        ],
    },
    "oyen_carry_run_b": {
        "char": "oyen", "sheet": "oyen_carry_run",
        "fps": 14, "loop": True,
        "frame_size": "32x24", "k": 12,
        "poses": [
            "OYEN CARRY RUN 5 of 6: second airborne phase, body fully stretched, morsel in mouth, tail up.",
            "OYEN CARRY RUN 6 of 6: left contact landing, body settling, this frame flows back to frame 1.",
        ],
    },

    # --- Customer A (pakcik) ---
    "custa_cheer": {
        "char": "cust_a", "sheet": "custa_cheer",
        "fps": 10, "loop": True,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER A CHEER 1 of 4, anticipation: seated on a stool, leaning forward excitedly, one "
            "arm starting to raise, newspaper on the table, mouth open in growing excitement.",
            "CUSTOMER A CHEER 2 of 4, raised: seated, right arm raised high with a fist pump, big grin, "
            "glasses gleaming, slight body lean forward.",
            "CUSTOMER A CHEER 3 of 4, both arms: seated, both arms raised in celebration, newspaper "
            "flying off the table, biggest open-mouth cheer.",
            "CUSTOMER A CHEER 4 of 4, settle: seated, one arm raised and one on the table, satisfied big "
            "smile, newspaper fluttering back down.",
        ],
    },
    "custa_duck": {
        "char": "cust_a", "sheet": "custa_duck",
        "fps": 12, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER A DUCK 1 of 3, flinch: seated, seeing danger coming, eyes going wide, starting to "
            "raise arms to shield the head.",
            "CUSTOMER A DUCK 2 of 3, full duck: seated low, bent way down, both arms raised over head, "
            "head tucked between arms, eyes squeezed shut, newspaper scattering.",
            "CUSTOMER A DUCK 3 of 3, hold: same crouched duck position, peeking one eye open cautiously, "
            "still arms over head.",
        ],
    },
    "custa_groan": {
        "char": "cust_a", "sheet": "custa_groan",
        "fps": 8, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER A GROAN 1 of 3: seated, slumping in disappointment, one hand going to the forehead, "
            "mouth turned down in a groan.",
            "CUSTOMER A GROAN 2 of 3: seated, both hands on the table in frustration, head down, big "
            "frown, shoulders dropped.",
            "CUSTOMER A GROAN 3 of 3: seated, arms crossed and head turned away with a 'haiya' expression, "
            "eyes closed, the pained disappointed face.",
        ],
    },

    # --- Customer B (student) ---
    "custb_cheer": {
        "char": "cust_b", "sheet": "custb_cheer",
        "fps": 10, "loop": True,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER B CHEER 1 of 4, anticipation: seated, one hand on the laptop, the other starting "
            "to raise in excitement, eyes widening behind glasses.",
            "CUSTOMER B CHEER 2 of 4, fist pump: seated, right fist raised, big grin, laptop visible.",
            "CUSTOMER B CHEER 3 of 4, both arms: seated, both hands raised in a 'yes!' gesture, mouth "
            "open in a cheer, glasses slightly askew.",
            "CUSTOMER B CHEER 4 of 4, settle: seated, one hand raised and one on the laptop, satisfied "
            "smile, laptop gleaming.",
        ],
    },
    "custb_duck": {
        "char": "cust_b", "sheet": "custb_duck",
        "fps": 12, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER B DUCK 1 of 3: seated, eyes going wide behind glasses, starting to duck.",
            "CUSTOMER B DUCK 2 of 3: seated, ducking low behind the laptop, arms up shielding head, "
            "laptop pushed forward like a shield, eyes squeezed shut.",
            "CUSTOMER B DUCK 3 of 3: same crouched position, peeking one eye over the laptop screen "
            "cautiously.",
        ],
    },
    "custb_groan": {
        "char": "cust_b", "sheet": "custb_groan",
        "fps": 8, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER B GROAN 1 of 3: seated, putting head down on the laptop keyboard in disappointment.",
            "CUSTOMER B GROAN 2 of 3: seated, head on the table beside the laptop, arms dropped, "
            "big visible sad frown.",
            "CUSTOMER B GROAN 3 of 3: seated, sitting back up slowly, head shaking slightly in disbelief, "
            "one hand adjusting glasses.",
        ],
    },

    # --- Customer C (auntie) ---
    "custc_cheer": {
        "char": "cust_c", "sheet": "custc_cheer",
        "fps": 10, "loop": True,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER C CHEER 1 of 4, anticipation: seated, fan in one hand starting to wave faster, "
            "the other hand pressing to her cheek in excitement.",
            "CUSTOMER C CHEER 2 of 4, cheer: seated, waving the fan enthusiastically above her head, "
            "other arm raised, big smile.",
            "CUSTOMER C CHEER 3 of 4, peak: seated, both arms raised, fan waving high, biggest smile, "
            "eyes crinkled with joy.",
            "CUSTOMER C CHEER 4 of 4, settle: seated, fan held at chest, one hand raised, satisfied "
            "warm smile, the shopping bag visible.",
        ],
    },
    "custc_duck": {
        "char": "cust_c", "sheet": "custc_duck",
        "fps": 12, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER C DUCK 1 of 3: seated, eyes wide, starting to duck, fan raised to shield face.",
            "CUSTOMER C DUCK 2 of 3: seated, fully ducking behind the fan held in front of her face, "
            "other arm over her head, bun hair slightly mussed.",
            "CUSTOMER C DUCK 3 of 3: same duck position, peeking over the fan with one cautious eye.",
        ],
    },
    "custc_groan": {
        "char": "cust_c", "sheet": "custc_groan",
        "fps": 8, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER C GROAN 1 of 3: seated, shaking her head slowly, fan in lap, 'aiyo' expression.",
            "CUSTOMER C GROAN 2 of 3: seated, pressing both cheeks in hands with a pained face, "
            "eyes squeezed, big exaggerated disappointment.",
            "CUSTOMER C GROAN 3 of 3: seated, arms crossed, head turned to the side with a 'haiya!' "
            "pout, fan resting on the table.",
        ],
    },

    # --- Customer D (football fan) ---
    "custd_cheer": {
        "char": "cust_d", "sheet": "custd_cheer",
        "fps": 10, "loop": True,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER D CHEER 1 of 4, anticipation: seated, leaning forward on the table, eyes lit up "
            "with excitement, fists forming, red jersey.",
            "CUSTOMER D CHEER 2 of 4, fist pump: seated, one fist raised high above his head, "
            "big open-mouth cheer, red jersey.",
            "CUSTOMER D CHEER 3 of 4, both fists: seated, both fists raised in a full-body football-fan "
            "celebration shout, mouth open wide, red jersey.",
            "CUSTOMER D CHEER 4 of 4, settle: seated, one fist still raised, big satisfied grin, "
            "nodding, red jersey.",
        ],
    },
    "custd_duck": {
        "char": "cust_d", "sheet": "custd_duck",
        "fps": 12, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER D DUCK 1 of 3: seated, eyes going wide with shock, starting to drop below the "
            "table level.",
            "CUSTOMER D DUCK 2 of 3: seated, fully crouched low, arms over head, red jersey visible, "
            "eyes squeezed shut.",
            "CUSTOMER D DUCK 3 of 3: crouched under the table, peeking out cautiously, one eye open.",
        ],
    },
    "custd_groan": {
        "char": "cust_d", "sheet": "custd_groan",
        "fps": 8, "loop": False,
        "frame_size": "48x64", "k": 8,
        "poses": [
            "CUSTOMER D GROAN 1 of 3: seated, slumping back, throwing his hands up in disappointment, "
            "red jersey, 'wah lah' expression.",
            "CUSTOMER D GROAN 2 of 3: seated, elbows on table, face in both hands, big visible pout.",
            "CUSTOMER D GROAN 3 of 3: seated, arms crossed, head turned away with a sulking expression, "
            "red jersey.",
        ],
    },

    # --- Abang Burger ---
    "burger_idle_flip_a": {
        "char": "burger", "sheet": "burger_idle_flip",
        "fps": 10, "loop": True,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "BURGER FLIP 1 of 6, prep: Abang Burger behind his counter, holding a burger bun in both "
            "hands (the bun is part of this animation), drawing it down and back slightly with bent knees, "
            "smiling eagerly at the player.",
            "BURGER FLIP 2 of 6, toss: flipping the burger bun upward with a quick snap of the wrists, "
            "the round bun rising beside his head, eyes following it up.",
            "BURGER FLIP 3 of 6, apex: the burger bun (a round golden bun, full details) floating above "
            "his head in the air, arms spread out below it, up on tiptoe, big grin.",
        ],
    },
    "burger_idle_flip_b": {
        "char": "burger", "sheet": "burger_idle_flip",
        "fps": 10, "loop": True,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "BURGER FLIP 4 of 6, catch: arms coming together above his head to catch the bun as it "
            "descends, body settling down from tiptoe, mouth open in concentration.",
            "BURGER FLIP 5 of 6, caught: both hands holding the caught bun triumphantly above his head, "
            "proud grin, body straight.",
            "BURGER FLIP 6 of 6, return: lowering the bun to working level, settling back into a ready "
            "stance, satisfied smirk, this frame flows back to frame 1.",
        ],
    },
    "burger_windup": {
        "char": "burger", "sheet": "burger_windup",
        "fps": 12, "loop": False,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "BURGER WINDUP 1 of 3, notice: Abang Burger raises his head and spots Ali, one eyebrow up, "
            "a burger held at his side.",
            "BURGER WINDUP 2 of 3, draw back: drawing his right arm far back behind his shoulder, holding "
            "a wrapped burger (the game spawns it as a separate item), feet set wide, leaning back, "
            "manic grin.",
            "BURGER WINDUP 3 of 3, coil: fully coiled, body twisted in a pitcher stance, arm at "
            "maximum draw-back, wild eyes, sauce-stained apron swinging.",
        ],
    },
    "burger_throw": {
        "char": "burger", "sheet": "burger_throw",
        "fps": 16, "loop": False,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "BURGER THROW 1 of 3, launch: arm swinging forward in a full overhead throw, body rotating "
            "into the throw, hand releasing (do NOT draw the burger in his hand at this frame), leaning "
            "forward, face showing effort.",
            "BURGER THROW 2 of 3, follow-through: throwing arm fully extended forward then sweeping down, "
            "other arm swung back for balance, body leaning far forward, big satisfied grin.",
            "BURGER THROW 3 of 3, recovery: straightening up, both arms coming to ready position, "
            "reaching for the next burger on the counter with one hand, smirk.",
        ],
    },
    "burger_rush": {
        "char": "burger", "sheet": "burger_rush",
        "fps": 20, "loop": True,
        "frame_size": "64x80", "k": 6,
        "poses": [
            "BURGER RUSH 1 of 4, left throw: Abang Burger in a frenzy, throwing rapidly to the left "
            "with the left arm in a throwing follow-through, body twisted left, right arm reaching for "
            "another burger, wild excited face, sweat drops, apron flying.",
            "BURGER RUSH 2 of 4, right throw: throwing to the right with the right arm follow-through, "
            "left arm pulling back another burger, body twisted right, mouth open in a battle cry.",
            "BURGER RUSH 3 of 4, centre burst: both arms spreading wide from a just-released double "
            "throw, body leaning forward, biggest wild-eyed excited face, apron blown back.",
            "BURGER RUSH 4 of 4, reload: quickly grabbing two burgers from the counter, both hands "
            "reaching down, body bent slightly, manic grin, eyes locked on target.",
        ],
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def extract_crop(src: Path, box: tuple[int, int, int, int], dst: Path) -> None:
    img = Image.open(src).convert("RGBA").crop(box)
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)


def build_ref_board(crops: list[Path], canvas_w: int, canvas_h: int, dst: Path) -> None:
    """Paste crops side by side on a magenta canvas, filling the width."""
    canvas = Image.new("RGBA", (canvas_w, canvas_h), MAGENTA)
    n = len(crops)
    if n == 0:
        canvas.save(dst)
        return
    slot_w = canvas_w // n
    for i, p in enumerate(crops):
        img = Image.open(p).convert("RGBA")
        s = min(slot_w / img.width, canvas_h / img.height)
        nw, nh = max(1, int(img.width * s)), max(1, int(img.height * s))
        scaled = img.resize((nw, nh), Image.NEAREST)
        x = i * slot_w + (slot_w - nw) // 2
        y = (canvas_h - nh) // 2
        canvas.paste(scaled, (x, y), scaled)
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst)


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def make_anchor_spec(char: str, info: dict, raw: Path) -> dict:
    tile_paths = []
    # Oyen has no reference crops
    ref_board = raw / "anchor" / char / "ref_board.png"
    if ref_board.exists():
        tile_paths = [f"anchor/{char}/ref_board.png"]
    return {
        "task": TASK,
        "sheet": f"{char}_anchor",
        "chunk": f"{char}_anchor",
        "cap": CAP,
        "frame_size": info["frame_size"],
        "k": info["k"],
        "tiles": tile_paths,
        "character": CHARACTERS[char],
        "poses": info["poses"],
    }


def make_chunk_spec(key: str, info: dict, raw: Path) -> dict:
    char = info["char"]
    tiles = [
        f"anchor/{char}/stand_crop.png",
        f"anchor/{char}/tile_snapped.png",
        f"anchor/{char}/action_crop.png",
        f"anchor/{char}/face_crop.png",
    ]
    spec = {
        "task": TASK,
        "sheet": info["sheet"],
        "chunk": key,
        "cap": CAP,
        "frame_size": info["frame_size"],
        "k": info["k"],
        "tiles": tiles,
        "character": CHARACTERS[char],
        "poses": info["poses"],
    }
    if info.get("extra"):
        spec["extra"] = info["extra"]
    return spec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="show what would be done without writing files")
    a = ap.parse_args(argv)
    raw = RAW

    # 1. Extract reference crops
    print("=== Extracting reference crops ===")
    for name, (src_name, box) in CROPS.items():
        src = REF / src_name
        dst = raw / "anchor" / "crops" / f"{name}.png"
        if not a.dry_run:
            extract_crop(src, box, dst)
        print(f"  {'(dry) ' if a.dry_run else ''}crop {name} → {dst.relative_to(raw)}")

    # 2. Build reference boards for each character
    print("\n=== Building reference boards ===")
    for char, info in ANCHOR_SPECS.items():
        board_dir = raw / "anchor" / char
        board_dir.mkdir(parents=True, exist_ok=True)
        crop_names = info["ref_crops"]
        crops = [raw / "anchor" / "crops" / f"{n}.png" for n in crop_names]
        dst = board_dir / "ref_board.png"
        if not a.dry_run:
            build_ref_board(crops, 1536, 1024, dst)
        print(f"  {'(dry) ' if a.dry_run else ''}ref_board {char}: {len(crops)} crops → {dst.relative_to(raw)}")

    # 3. Write anchor specs
    print("\n=== Writing anchor specs ===")
    for char, info in ANCHOR_SPECS.items():
        spec = make_anchor_spec(char, info, raw)
        dst = raw / "specs" / f"{char}_anchor.json"
        if not a.dry_run:
            write_json(dst, spec)
        print(f"  {'(dry) ' if a.dry_run else ''}anchor spec {char} → {dst.relative_to(raw)}")

    # 4. Write chunk specs (tiles paths will need update after anchor generation)
    print("\n=== Writing chunk specs ===")
    for key, info in CHUNKS.items():
        spec = make_chunk_spec(key, info, raw)
        dst = raw / "specs" / f"{key}.json"
        if not a.dry_run:
            write_json(dst, spec)
        print(f"  {'(dry) ' if a.dry_run else ''}chunk spec {key} → {dst.relative_to(raw)}")

    # 5. Summary
    n_anchors = len(ANCHOR_SPECS)
    n_chunks = len(CHUNKS)
    total_calls = n_anchors + n_chunks
    cost_est = total_calls * 0.23
    print(f"\nSummary: {n_anchors} anchor calls + {n_chunks} chunk calls = {total_calls} API calls, "
          f"estimated ${cost_est:.2f} (cap ${CAP})")
    print(f"Run anchor specs first with:")
    for char in ANCHOR_SPECS:
        print(f"  python scripts/assets/char_chunk.py --spec assets/_raw/{TASK}/specs/{char}_anchor.json --take 1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
