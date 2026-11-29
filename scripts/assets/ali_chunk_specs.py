import json, sys
raw = sys.argv[1]
character = ("The character is Ali, a young trainee waiter of about 18, drawn exactly like the reference tiles: messy spiky black hair, "
 "warm tan skin, big expressive dark eyes with small white highlights, white short-sleeve shirt with rolled cuffs, a red apron slightly "
 "too big with ties, a red-and-white chequered towel over one shoulder, black trousers, brown sandals, and a round steel serving tray with "
 "a darker rim. Unless a frame says otherwise he holds the tray flat above his head with one hand. His head is large and chunky, about one "
 "third of his body height. Wide or low poses are drawn foreshortened so the whole figure, tray included, stays inside its cell with a margin. "
 "No religious symbols, no text, no brands.")
tiles = ["anchor/stand_crop.png", "anchor/tile_snapped.png", "anchor/run_crop.png", "anchor/face_crop.png"]
chunks = {
 "run_a": ["RUN CYCLE 1 of 8, right foot contact: front (right) foot just landing ahead, back leg stretched behind, body leaning forward, tray level above the head, apron and towel flapping backwards, arm swinging.",
           "RUN CYCLE 2 of 8, down: both knees bent, body at its lowest, front foot flat on the ground, back foot lifting, tray level, apron and towel flying back.",
           "RUN CYCLE 3 of 8, passing: the back leg swings forward under the body, standing leg straight, body upright, tray level.",
           "RUN CYCLE 4 of 8, up: the body at its highest in the air, push-off foot just leaving the ground, front knee raised, tray level, apron and towel lifting."],
 "run_b": ["RUN CYCLE 5 of 8, left foot contact: the other foot (left) landing ahead now, the right leg stretched behind, body leaning forward, tray level, apron and towel flapping backwards, arms swapped compared to cycle 1.",
           "RUN CYCLE 6 of 8, down: both knees bent, body at its lowest, left foot flat, right foot lifting, tray level.",
           "RUN CYCLE 7 of 8, passing: the right leg swings forward under the body, standing leg straight, tray level.",
           "RUN CYCLE 8 of 8, up: body at its highest in the air, left foot leaving the ground, right knee raised, tray level, apron and towel lifting."],
 "land": ["LANDING, impact: heavy squash, knees deeply bent, body low and wide, tray lowered close to the head, apron bouncing up, a little dust at the feet. Feet flat on the bottom line.",
          "LANDING, recovery: rising, nearly upright, knees slightly bent, tray back up, towel and apron following through, a relieved smile."],
 "slide": ["BELLY SLIDE 1 of 4: Ali lies flat on his belly sliding forward to the right along the ground, head and arm with the tray stretched far forward, legs trailing behind and kicking up, a sweat drop by his head, a small dust puff behind. Drawn low and foreshortened, filling the cell width with a margin.",
           "BELLY SLIDE 2 of 4: same slide, legs kicked up higher behind him, sweat drop flying off, dust puff bigger.",
           "BELLY SLIDE 3 of 4: same slide, legs back down, body flat, eyes squeezed with effort, dust puff trailing.",
           "BELLY SLIDE 4 of 4: same slide, legs kicked up again, a second sweat drop, dust puff trailing."],
 "getup": ["GET UP 1 of 3: pushing himself up from the floor with one hand, one knee under him, head up, tray still in the other hand on the floor beside him, dazed grin.",
           "GET UP 2 of 3: crouching low, grabbing the tray and starting to stand, squash pose, knees bent, determined face.",
           "GET UP 3 of 3: standing up straight, tray raised above his head again, the idle pose, towel swinging."],
 "stumble": ["STUMBLE 1 of 4: a red plastic stool is on the ground at the right edge; Ali's toe hits the stool, startled face, tray lifting off balance.",
             "STUMBLE 2 of 4: pitching forward, arms flailing, tray tilting wildly above him, eyes wide, mouth open, the stool tipping behind him.",
             "STUMBLE 3 of 4: bent far over, nearly falling, catching the tray with both hands just before it falls, sweat drop.",
             "STUMBLE 4 of 4: straightening up with a wobble, tray back in one hand, sheepish smile, the red stool beside his feet."],
 "jump_fall": ["JUMP 1 of 2, anticipation: deep crouch squash, knees fully bent, body low and compact, tray lowered close to the head, about to spring up.",
               "JUMP 2 of 2, take-off stretch: body fully stretched upward, toes pointed, legs together, tray high, apron lifting, in the air.",
               "FALL 1 of 2: airborne, falling downward, arms and legs spread, apron flared up, eyes wide, mouth open, tray held up, hair pushed upward.",
               "FALL 2 of 2: same falling pose, the towel and hair fluttering the other way, legs kicking, apron flared."],
 "dive": ["DIVE 1 of 3, coil: crouched low coiling forward, tray drawn back, body leaning forward like a sprinter, determined face.",
          "DIVE 2 of 3, launch: leaping forward, body diagonal in the air, tray pushed forward in one hand, other arm stretched forward, legs trailing.",
          "DIVE 3 of 3, full stretch: body fully horizontal in the air like a superhero dive, arm and tray stretched far forward, legs trailing behind, grin. Drawn foreshortened to fit the cell width."],
 "hurt_a": ["BOMB HIT 1 of 5, blast impact: eyes huge and wide, mouth open in a shout, hair frizzled and standing straight up, face covered in black soot, body leaning back, a puff of black smoke on the tray, no explosion drawn.",
            "BOMB HIT 2 of 5, blown back: body thrown backwards leaning far back, arms flung out, tray flying up and smoking, soot-black face, frizzled hair, shocked eyes.",
            "BOMB HIT 3 of 5, dazed: standing dazed, soot-black face, frizzled hair, tray held low and smoking, eyes spinning, wobbling."],
 "hurt_b": ["BOMB HIT 4 of 5, cough: soot-black face, frizzled hair, coughing, a puff of grey smoke coming out of the mouth, one hand on the chest, tray smoking in the other hand.",
            "BOMB HIT 5 of 5, second cough: still sooty, hunched forward coughing a bigger smoke puff, eyes squeezed shut, hair still frizzled."],
 "slip_a": ["SLIP 1 of 6: a small blue water puddle on the floor; Ali's foot lands in the puddle, surprised face, tray wobbling.",
            "SLIP 2 of 6: the foot shoots forward out of the puddle, body tipping backward, arms up, wide eyes.",
            "SLIP 3 of 6: both legs up in the air, leaning far back, arms flailing, tray flying up, the puddle below."],
 "slip_b": ["SLIP 4 of 6: flat in the air, horizontal, back to the ground, the puddle below, tray spinning above him.",
            "SLIP 5 of 6: lands flat on his back on the puddle, a splash of water, legs up, tray rolling away on the floor, dazed face.",
            "SLIP 6 of 6: sitting up dazed in the puddle, stars of dizziness, tray beside him, rubbing his head, wet apron."],
 "stun": ["STUN 1 of 4: a big spiky green-yellow durian fruit (round, covered in sharp pointed thorns, pale yellow-green with darker olive shading) has landed on top of his head and is stuck there, tilted to the left; dizzy swirl-spiral eyes, three small gold stars circling around the durian (one in front left), body swaying to the left, the tray hanging low in his hand at his side.",
          "STUN 2 of 4: the same spiky durian stuck on top of his head, now upright; same dizzy swirl eyes, the three gold stars circling at new positions, body swaying to the centre, tray hanging at his side.",
          "STUN 3 of 4: the same spiky durian stuck on top of his head, tilted to the right; same dizzy swirl eyes, three gold stars at new positions, body swaying to the right.",
          "STUN 4 of 4: the same spiky durian stuck on top of his head, upright, bobbing a little lower; same dizzy swirl eyes, three gold stars at new positions, swaying back to the centre, tongue slightly out."],
 "faint_a": ["FAINT 1 of 6: swirl eyes, staggering, tray drooping to one side, knees starting to wobble.",
             "FAINT 2 of 6: knees buckling, body sagging, eyes rolled up, tray slipping from the hand.",
             "FAINT 3 of 6: tipping backwards, arms flopping, tray flying away, mouth open."],
 "faint_b": ["FAINT 4 of 6: falling backwards, body diagonal in the air, limp arms and legs, tray tumbling beside him.",
             "FAINT 5 of 6: flat on his back on the floor, body horizontal, limp, tray lying beside him, swirl eyes. Drawn foreshortened to fit the cell width.",
             "FAINT 6 of 6: final hold, flat on his back, tongue out, a tiny puff of stars above his head, tray beside him. Same placement as frame 5."],
 "celebrate_a": ["CELEBRATE 1 of 6, anticipation: deep crouch, knees bent, tray lowered, big determined grin, about to jump.",
                 "CELEBRATE 2 of 6, jump: jumping up, one arm raised with the tray high, other fist pumped, legs tucked, open-mouth cheer.",
                 "CELEBRATE 3 of 6, apex: at the peak of the jump, the tray held high above the head, huge grin, legs apart in the air."],
 "celebrate_b": ["CELEBRATE 4 of 6, landing: landing squash, knees bent, tray lowered, happy.",
                 "CELEBRATE 5 of 6: standing tall, tray raised high, other fist up, winking one eye, big grin.",
                 "CELEBRATE 6 of 6: small bounce, slightly crouched and rising, tray held high, laughing; this frame flows back into the first (crouch)."],
}
sheet_of = lambda c: {"run_a":"ali_run","run_b":"ali_run","jump_fall":"ali_jump_up+ali_fall","hurt_a":"ali_hurt","hurt_b":"ali_hurt","slip_a":"ali_slip","slip_b":"ali_slip","faint_a":"ali_faint","faint_b":"ali_faint","celebrate_a":"ali_celebrate","celebrate_b":"ali_celebrate"}.get(c, "ali_"+c)
for k, poses in chunks.items():
    spec = {"task":"task-20261129-06","sheet":sheet_of(k),"chunk":k,"cap":14,"frame_size":"48x64","k":8,"tiles":tiles,"character":character,"poses":poses}
    open(f"{raw}/specs/ali_{k}.json","w",encoding="utf-8").write(json.dumps(spec,indent=1))
print(len(chunks))
