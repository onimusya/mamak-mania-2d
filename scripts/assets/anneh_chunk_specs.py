"""Chunk specs for task 07 (Anneh Rajan): python scripts/assets/anneh_chunk_specs.py <raw dir>
Writes <raw>/specs/anneh_<chunk>.json for scripts/assets/char_chunk.py. Method: docs/research/sprite-consistency.md.
Two tile sets: NORMAL (calm Anneh) and AMUK (flushed red, steam from the ears, comic panic).
The pose lines copy the notes column of DESIGN section 6.2 word by word where it names something to draw."""
import json
import sys

raw = sys.argv[1]
COMMON = (
    "The character is Anneh Rajan, a warm, proud mamak restaurant owner and roti master in his 40s, drawn exactly like the "
    "reference tiles: short wavy black hair swept back, thick black moustache, medium warm brown skin, kind eyes with small white "
    "highlights, a white collared shirt with the sleeves rolled to the elbows (open collar, one chest pocket), a blue-and-white "
    "chequered kain pelikat sarong tied at the waist with large chunky check squares, brown sandals, no cap, no apron. A stocky "
    "friendly build with a round belly; his head is large and chunky, about one third of his body height. He is a skilled showman, "
    "lovable and respectful, never a caricature. Keep the face, moustache, hair, shirt and sarong check identical in every frame; "
    "only the pose changes. Wide poses are drawn so the whole figure, arms included, stays inside its cell with at least 40 px of "
    "margin. Do not draw any food, plate, tray or other object in his hands unless a frame says so (an empty hand means the game "
    "adds the item later). No religious symbols, no text, no brands."
)
NORMAL = (
    COMMON + " The top band, left to right: his large standing model drawing, the same standing pose at game size, a walking "
    "pose, and his face."
)
NORMAL_THROW = (
    COMMON + " The top band, left to right: his large standing model drawing, the same standing pose at game size, the LAST FRAME "
    "OF HIS WIND-UP (the pose the throw continues from: throwing arm raised behind his head, other arm pointing forward), and his face."
)
AMUK = (
    COMMON + " In the CHEF AMUK frames his face, neck, hands and forearms are a flushed tomato red (chilli red with a darker red "
    "shade) and white steam puffs blow out of both ears. CHEF AMUK is comic overwhelm from too many orders, never anger: wide round "
    "eyes with small white highlights, eyebrows raised and tilted up in the middle like a worried person (never a V-shaped angry "
    "frown), a wobbly open mouth like a startled 'aiyo!', blue-white sweat drops, a few hair strands sticking up. He looks funny "
    "and lovable, never threatening. The top band, left to right: his calm model drawing (normal skin colour), his chef amuk "
    "model drawing (red), the chef amuk drawing at game size, and the chef amuk face."
)
NORMAL_TILES = ["anchor/a1/stand_crop.png", "anchor/a1/tile_snapped_6x.png", "anchor/a1/walk_crop.png", "anchor/a1/face_crop.png"]
THROW_TILES = ["anchor/a1/stand_crop.png", "anchor/a1/tile_snapped_6x.png", "anchor/a1/windup_peak_6x.png", "anchor/a1/face_crop.png"]
AMUK_TILES = ["anchor/a1/stand_crop.png", "anchor/a2/stand_crop.png", "anchor/a2/tile_snapped_6x.png", "anchor/a2/face_crop.png"]
DOUGH = ("a thin round roti dough disc, pale cream-yellow with a darker golden edge, about as wide as his shoulders, a part of "
         "this animation")

chunks = {
    # idle_flip, 6 frames, 8 fps, loop: "stretches and flips roti dough (signature move)"
    "idle_flip_a": ("N", [
        f"ROTI FLIP 1 of 6, stretch: both hands hold {DOUGH}, pulled wide in front of his chest, elbows out, the dough sagging between his hands, feet apart, grinning proudly out at the player.",
        f"ROTI FLIP 2 of 6, toss: both arms swing down and sweep up, knees bent, the dough has just left his hands and rises beside his head as a tilted pale oval, his eyes follow it.",
        f"ROTI FLIP 3 of 6, apex: the roti dough (the same pale cream-yellow disc with a golden edge) spins high above his head as a flat thin oval, arms stretched up and open, up on his toes, eyes looking up at it, happy open-mouth smile."]),
    "idle_flip_b": ("N", [
        f"ROTI FLIP 4 of 6, falling: the same pale cream-yellow roti dough disc comes down as a wide thin oval just above head height, both hands reaching up under it, knees bending, eyes on the dough.",
        f"ROTI FLIP 5 of 6, catch: he catches the same pale cream-yellow dough with both hands at chest height, stretching it wide, a small bounce in the knees, the dough rippling, a big proud grin.",
        f"ROTI FLIP 6 of 6, show-off: both hands hold the same dough disc stretched wide in front of his chest, elbows out, proud wink; this frame is almost the same as frame 1 of the animation (stretch) so the loop is smooth."]),
    # walk, 6 frames, 10 fps, loop: "along the counter"
    "walk_a": ("N", [
        "WALK CYCLE 1 of 6, contact: facing right, the front foot lands heel first, the back leg stretched behind with the toes down, the arm nearer the viewer swings forward and the other arm back, upright showman posture, head up, proud smile, the sarong swinging behind.",
        "WALK CYCLE 2 of 6, down: weight comes onto the front foot, knees slightly bent, the body at its lowest, arms close to the sides, the back foot lifting.",
        "WALK CYCLE 3 of 6, passing: the back leg swings forward under the body, the standing leg straight, body at its highest, arms level with the body."]),
    "walk_b": ("N", [
        "WALK CYCLE 4 of 6, contact: the other foot lands ahead now, heel first, the first foot stretched behind with toes down, the arms swapped compared to cycle 1 (the arm farther from the viewer swings forward), upright posture, proud smile, sarong swinging.",
        "WALK CYCLE 5 of 6, down: weight comes onto the front foot, knees slightly bent, the body at its lowest, arms close to the sides.",
        "WALK CYCLE 6 of 6, passing: the back leg swings forward under the body, standing leg straight, body at its highest, arms level with the body; the next frame is cycle 1 again."]),
    # windup, 3 frames, 12 fps: "0.25 s tell; reversed for feints"
    "windup": ("N", [
        "WIND-UP 1 of 3, start: showman stance leaning back a little, his throwing arm (the arm nearer the viewer) drawn back beside his hip with the hand open and cupped palm-up as if holding a roti (nothing is drawn in the hand), the other arm out in front for balance, knees slightly bent, eyes locked on the player, a confident grin.",
        "WIND-UP 2 of 3, coil: knees bent more, torso leaning back and twisting, the throwing arm cocked far back behind his shoulder at head height with the open cupped hand, the other arm pointing forward at the player, a big readable preparation pose, a determined grin.",
        "WIND-UP 3 of 3, peak: the biggest coil, body arched back, the throwing arm stretched fully back and up behind his head with the open cupped hand, the other arm pointing forward, one foot lifting, chest out, a wide mischievous grin, a clear tell that the throw is about to come."]),
    # throw, 3 frames, 16 fps: "release and follow-through". Take 3 (critic round 1): the same arm that winds up throws, so the
    # held item follows one continuous hand path. The third tile is the last windup frame (windup_peak_6x).
    "throw": ("T", [
        "THROW 1 of 3, whip: the continuation of the pose in the third top tile. The SAME throwing arm (the arm on the LEFT side of the picture, raised high behind his head in the third tile) now swings up and forward over his head as a straight arm, the open hand about one head-height above his head and just in front of his face, the body snapping forward, the other arm (the one that pointed forward in the third tile) pulled back beside his hip for balance, front knee bending, a focused grin. Nothing is drawn in the hand.",
        "THROW 2 of 3, release: the same throwing arm is now fully extended forward at shoulder height with the hand open and fingers spread just after letting go (nothing is drawn in the hand), the body leaning forward, the other arm back for balance, front knee bent, a focused grin.",
        "THROW 3 of 3, follow-through: the same throwing arm sweeps on forward and down across his body, the torso leaning far forward, the back foot lifting off the ground, the sarong swinging, mouth open in a cheerful shout."]),
    # react_drop, 3 frames, 10 fps: "facepalm"
    "react_drop": ("N", [
        "REACT TO A DROPPED ITEM 1 of 3: both hands lifted beside his head, eyes huge and round, mouth open in a startled 'aiyo!', one blue-white sweat drop, body leaning back.",
        "REACT TO A DROPPED ITEM 2 of 3, facepalm: he slaps one hand flat on his forehead, eyes squeezed shut, mouth in a comic grimace, head tilted down, the other hand on his hip.",
        "REACT TO A DROPPED ITEM 3 of 3, facepalm hold: the hand stays on his face with the fingers spread, shoulders slumped, head shaking slightly, a small sigh puff by his mouth, a sweat drop."]),
    # amuk_transform, 6 frames, 12 fps, no loop: "turns red, steam from ears"
    "amuk_transform_a": ("A", [
        "CHEF AMUK TRANSFORM 1 of 6, start: calm normal brown skin, he suddenly freezes, eyes widening, a tiny sweat drop, both hands rising to chest height, only a slight pink on his cheeks, no steam yet.",
        "CHEF AMUK TRANSFORM 2 of 6, flush: the colour of his face and neck turning orange-red, forehead sweat drops, eyes bulging round, mouth open, hands starting to flap at shoulder height, tiny steam puffs starting at both ears.",
        "CHEF AMUK TRANSFORM 3 of 6, turns red: face, neck and hands now fully tomato red, steam puffs blowing out of both ears, hands flapping at shoulder height, hair bristling, eyes wide with worry."]),
    "amuk_transform_b": ("A", [
        "CHEF AMUK TRANSFORM 4 of 6: bright red face, bigger steam puffs from both ears, both arms swinging up overhead, mouth open in a startled shout, bouncing up on his toes.",
        "CHEF AMUK TRANSFORM 5 of 6: red, both arms flapping beside his head, body leaning forward, steam jetting out of both ears, sweat drops flying off, wobbly open mouth.",
        "CHEF AMUK TRANSFORM 6 of 6, final: red face, both arms flung up with open hands, knees slightly bent, big steam puffs at both ears, flustered worried face; this is the same pose as the chef amuk model drawing."]),
    # amuk_idle, 4 frames, 12 fps, loop: "shaking with steam"
    "amuk_idle": ("A", [
        "CHEF AMUK IDLE 1 of 4: red face, both arms up beside his head with trembling open hands, the whole body shifted a little to the left, big steam puffs at both ears. Same pose as the chef amuk model drawing.",
        "CHEF AMUK IDLE 2 of 4: exactly the same pose and face, the whole body shifted a little to the right, the steam puffs smaller, the fingers spread differently, a sweat drop in the air.",
        "CHEF AMUK IDLE 3 of 4: the same pose and face, body shifted a little to the left again, steam puffs big again, a sweat drop falling.",
        "CHEF AMUK IDLE 4 of 4: the same pose and face, body shifted a little to the right, steam puffs smaller, the other sweat drop in the air. Only the shaking and the steam change; the face, hair, moustache and costume stay identical in all four."]),
    # rapid_throw, 4 frames, 20 fps, loop
    "rapid_throw": ("A", [
        "RAPID THROW 1 of 4: red face, flustered, the arm nearer the viewer flinging forward at shoulder height with the hand open just after letting go (nothing is drawn in the hand), the other arm back, torso twisting forward, steam puffs at both ears.",
        "RAPID THROW 2 of 4: the other arm (farther from the viewer) flings forward with the hand open after the release, the first arm swings back, torso twisting the other way, sweat drop, steam puffs.",
        "RAPID THROW 3 of 4: the nearer arm flings forward again, open hand, leaning forward on the front foot, steam puffs, mouth open.",
        "RAPID THROW 4 of 4: the farther arm flings forward again, the nearer arm back, torso twisting, steam puffs; the next frame is rapid throw 1 again. The face, hair, moustache and costume are identical in all four frames."]),
    # pant, 4 frames, 8 fps, loop: "phase 2, after the burst"
    "pant": ("A", [
        "PANT 1 of 4, after the burst: bent forward with both hands on his knees, head hanging forward, mouth open wide gasping, the face still flushed red (a little less intense), sweat drops falling, no steam.",
        "PANT 2 of 4: the same bent-over pose and face, the back and shoulders risen about 2 px as he breathes in, a sweat drop flying off.",
        "PANT 3 of 4: the same pose and face, back lowered as he breathes out, a small puff of breath, a sweat drop falling.",
        "PANT 4 of 4: the same pose and face, the back risen again, a sweat drop in the air. Only the breathing movement and the sweat drops change; face, hair, moustache and costume stay identical in all four."]),
    # happy, 4 frames, 8 fps, no loop: "PUAS HATI"
    "happy": ("N", [
        "HAPPY 1 of 4, relief: standing up straight, wiping his forehead with the back of one hand, eyes closed, a long relieved smile, the red flush gone and his normal brown skin back.",
        "HAPPY 2 of 4, puas hati: a beaming grin, both fists pumped up at shoulder height, eyes sparkling, up on his toes, proud and satisfied.",
        "HAPPY 3 of 4: clapping his hands together in front of his chest, laughing with an open smile, eyes crinkled, head tilted back a little.",
        "HAPPY 4 of 4, final hold: a proud showman pose, hands on his hips, chest out, chin up, a big grin and a wink."]),
}
sheet_of = {"idle_flip_a": "anneh_idle_flip", "idle_flip_b": "anneh_idle_flip", "walk_a": "anneh_walk", "walk_b": "anneh_walk",
            "amuk_transform_a": "anneh_amuk_transform", "amuk_transform_b": "anneh_amuk_transform"}
SIZE_LOCK = ("SIZE LOCK: draw him exactly as large as in the second top tile (the game-size drawing): standing upright his whole "
             "body is about 400 px tall and his head about 105 px wide inside a cell, in every frame, never bigger. The whole figure "
             "including both feet and the sandals is fully inside its cell, with the feet about 16 px above the bottom edge of the "
             "cell, and no hand, arm or foot touches or crosses any cell edge (keep at least 30 px of free magenta on every side).")
EXTRA = {"windup": SIZE_LOCK + " The arm that points toward the player is bent at the elbow and short: the hand stays well inside the cell.",
         "throw": SIZE_LOCK + " (The third top tile is the last wind-up frame, not a running pose.) The extended throwing arm ends with the hand well inside the cell, so lean his body to the left of the cell centre.",
         "react_drop": SIZE_LOCK,
         "amuk_transform_b": SIZE_LOCK + " Both feet stay flat on the ground in every frame, never on tiptoes; his bare feet and ankles are red like his hands, the sandals stay brown. The steam puffs are small separate white clouds beside his ears, clearly apart from his raised hands, and they are not white sleeves or cuffs."}
for key, (kind, poses) in chunks.items():
    spec = {"task": "task-20261129-07", "sheet": sheet_of.get(key, f"anneh_{key}"), "chunk": key, "cap": 10,
            "frame_size": "64x80", "k": 6, "tiles": {"N": NORMAL_TILES, "T": THROW_TILES, "A": AMUK_TILES}[kind],
            "character": AMUK if kind == "A" else (NORMAL_THROW if kind == "T" else NORMAL), "poses": poses}
    if key in EXTRA:
        spec["extra"] = EXTRA[key]
    with open(f"{raw}/specs/anneh_{key}.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(spec, indent=1))
print(len(chunks))
