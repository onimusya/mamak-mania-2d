#!/usr/bin/env python3
"""
task08_redraw_ateh_v2.py

Enhanced pixel-art redraw of Abang Teh (iteration 12, fixes critic round-11).

What this adds over iteration-11:
  - 3-tone facial shading: SKIN_HI highlight on forehead, SKIN base, SKIN2 cheeks + chin
  - Eye irises (SKIN3 oval inside white sclera) + catch-light pixel
  - Visible nose mark (3px SKIN2/INK)
  - Better mouth curve (not a flat line)
  - Hair pixels at temples (visible below towel edge)
  - Shirt fold lines: left-side shade, diagonal crease lines, waist crease
  - Breast pocket detail
  - Button shadows
  - Hand: wider palm (8x6), finger separation marks, knuckle shading
  - Neck right-side shadow
  - Raised-sleeve dome: after draw_shirt(), a rounded CREAM1 dome at the shoulder
    for every frame where an arm exits upward through the shirt top (all 8
    idle_pull frames + cheer F2 both arms)

The H-shaped shirt polygon that fixed rounds 4-10 is preserved intact.

Outputs (overwrites):
  assets/sprites/characters/ateh_idle_pull.png   (512x80, 8 frames)
  assets/sprites/characters/ateh_throw.png        (256x80, 4 frames)
  assets/sprites/characters/ateh_cheer.png        (256x80, 4 frames)
"""
import os, math
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(
    os.path.join(SCRIPT_DIR, '..', '..', 'assets', 'sprites', 'characters'))
FW, FH = 64, 80

# ── Master palette (DESIGN.md section 4) ─────────────────────────────────
INK     = (0x2B, 0x1B, 0x17, 255)   # ink-warm – outlines
CREAM1  = (0xFF, 0xF1, 0xD6, 255)   # lightest cream – shirt, eye whites
CREAM2  = (0xF2, 0xD9, 0xAE, 255)   # shirt shade / fold lines
CREAM3  = (0xD9, 0xB4, 0x7F, 255)   # cuff fold / deep shirt shadow
SKIN_HI = (0xF6, 0xD2, 0xB0, 255)   # skin-a – face forehead highlight
SKIN    = (0xD9, 0x91, 0x4A, 255)   # wood-1 – base skin tone
SKIN2   = (0xA9, 0x62, 0x2F, 255)   # wood-2 – face cheeks / arm shade
SKIN3   = (0x6E, 0x3B, 0x1E, 255)   # wood-3 – deep shadow, eye iris
HAIR    = (0x2A, 0x20, 0x26, 255)   # hair-black – eyebrows, sideburn pixels
TR1     = (0x14, 0x1A, 0x33, 255)   # night-1 – trousers dark
TR2     = (0x22, 0x2B, 0x52, 255)   # night-2 – trousers highlight
TR3     = (0x3A, 0x3F, 0x73, 255)   # night-3 – waistband accent
TEH1    = (0xE8, 0xC0, 0x8A, 255)   # teh-1 – tea colour
TEH2    = (0xC6, 0x8A, 0x4E, 255)   # teh-2 – tea shade
MUG1    = (0xF2, 0xF5, 0xF7, 255)   # steel-1 – mug body
MUG2    = (0xC5, 0xCE, 0xD6, 255)   # steel-2 – mug shade
TRANS   = (0, 0, 0, 0)

# 16 unique colors (SKIN_HI + HAIR + SKIN3 newly active, still << 24)

# ── Geometry constants ────────────────────────────────────────────────────
LEFT_CUFF   = (17, 52)
RIGHT_CUFF  = (47, 52)
SHIRT_TOP_Y = 40     # top edge of shirt polygon – do not change

# H-shaped shirt polygon – this is the sleeve-visibility mechanism.
# Full 42 px wide at y=40-52 (sleeve caps + torso), narrows to 18 px at y=52-60.
# The step from sleeve cap width to 6 px forearm width IS the rolled-sleeve effect.
SHIRT_PTS = [
    (11, 40), (53, 40),
    (53, 52),
    (41, 52), (41, 60),
    (23, 60), (23, 52),
    (11, 52),
]

# ── Low-level draw helpers ────────────────────────────────────────────────
def nf():
    return Image.new('RGBA', (FW, FH), TRANS)

def pp(img, x, y, c):
    if 0 <= x < FW and 0 <= y < FH:
        img.putpixel((x, y), c)

def ppc(img, x, y, c):
    """Paint only if current pixel matches SKIN or is transparent."""
    if 0 <= x < FW and 0 <= y < FH:
        curr = img.getpixel((x, y))
        if curr[3] == 0 or curr[:3] == SKIN[:3]:
            img.putpixel((x, y), c)

def poly(img, pts, f, o=None):
    ImageDraw.Draw(img).polygon(pts, fill=f, outline=o)

def ell(img, x0, y0, x1, y1, f, o=None):
    ImageDraw.Draw(img).ellipse([x0, y0, x1, y1], fill=f, outline=o)

def seg(img, x0, y0, x1, y1, f=INK, w=1):
    ImageDraw.Draw(img).line([(x0, y0), (x1, y1)], fill=f, width=w)

def arm_pts(cx, cy, hx, hy, w=6):
    dx, dy = hx - cx, hy - cy
    L = math.hypot(dx, dy)
    if L < 0.5:
        hw = w // 2
        return [(cx - hw, cy), (cx + hw, cy), (cx + hw, cy + 2), (cx - hw, cy + 2)]
    nx = -dy / L * (w / 2)
    ny =  dx / L * (w / 2)
    return [
        (round(cx + nx), round(cy + ny)),
        (round(cx - nx), round(cy - ny)),
        (round(hx - nx), round(hy - ny)),
        (round(hx + nx), round(hy + ny)),
    ]

# ── Character-part drawing functions ─────────────────────────────────────

def draw_legs(img, dy=0):
    # Left leg (slight trapezoid)
    poly(img, [(23, 58+dy), (33, 58+dy), (32, 78), (22, 78)], TR1, INK)
    poly(img, [(23, 58+dy), (27, 58+dy), (26, 76), (22, 76)], TR2)
    # Right leg
    poly(img, [(31, 58+dy), (41, 58+dy), (42, 78), (32, 78)], TR1, INK)
    poly(img, [(31, 58+dy), (35, 58+dy), (34, 76), (32, 76)], TR2)
    # Waistband + belt mark
    seg(img, 22, 59+dy, 42, 59+dy, TR3)
    pp(img, 32, 59+dy, INK)
    # Sandals
    poly(img, [(19, 76), (32, 76), (32, 80), (19, 80)], SKIN2, INK)
    poly(img, [(32, 76), (45, 76), (45, 80), (32, 80)], SKIN2, INK)


def draw_shirt(img):
    """H-shaped shirt + fold lines. Sleeve mechanism is preserved."""
    # Base polygon
    poly(img, SHIRT_PTS, CREAM1, INK)

    # Right-side shade on torso body
    for y in range(42, 61):
        for x in range(39, 42):
            if img.getpixel((x, y)) == CREAM1:
                img.putpixel((x, y), CREAM2)

    # Left-side shade on torso body (symmetric)
    for y in range(42, 61):
        for x in range(23, 26):
            if img.getpixel((x, y)) == CREAM1:
                img.putpixel((x, y), CREAM2)

    # Cloth fold crease 1: upper-left → lower-centre diagonal
    for i in range(9):
        x, y = 27 + i, 43 + i
        if 0 <= x < FW and 0 <= y < FH and img.getpixel((x, y)) == CREAM1:
            img.putpixel((x, y), CREAM2)

    # Cloth fold crease 2: upper-right → lower-centre (opposing)
    for i in range(8):
        x, y = 37 - i, 43 + i
        if 0 <= x < FW and 0 <= y < FH and img.getpixel((x, y)) == CREAM1:
            img.putpixel((x, y), CREAM2)

    # Deep waist crease
    for x in range(29, 36):
        y = 55
        if 0 <= y < FH and img.getpixel((x, y)) == CREAM1:
            img.putpixel((x, y), CREAM3)

    # Sleeve cuff folds (existing – keep)
    seg(img, 11, 50, 22, 50, CREAM2)
    seg(img, 11, 51, 22, 51, CREAM3)
    seg(img, 42, 50, 53, 50, CREAM2)
    seg(img, 42, 51, 53, 51, CREAM3)

    # V-collar with shadow depth
    for i in range(5):
        pp(img, 32 - i, 42 + i, CREAM2)
        pp(img, 32 + i, 42 + i, CREAM2)
    for i in range(3):
        pp(img, 32 - i, 43 + i, CREAM3)
        pp(img, 32 + i, 43 + i, CREAM3)

    # Three buttons + shadows
    for by in [46, 50, 54]:
        pp(img, 32, by, INK)
        if 0 <= by + 1 < FH and img.getpixel((32, by + 1))[3] > 0:
            pp(img, 32, by + 1, CREAM3)

    # Breast pocket (top-left of shirt, 6x4 px)
    for y in range(44, 48):
        for x in range(27, 33):
            if img.getpixel((x, y)) == CREAM1:
                img.putpixel((x, y), CREAM2)   # pocket fill
    for x in range(27, 33):
        pp(img, x, 44, INK)   # pocket top edge
    for y in range(44, 48):
        pp(img, 27, y, INK)   # left edge
        pp(img, 32, y, INK)   # right edge


def draw_raised_sleeve_dome(img, cuff_xy, hand_xy):
    """
    After draw_shirt(): draw a rounded CREAM dome at the shoulder for a
    raised arm (hand_y < SHIRT_TOP_Y - 2).
    Shows sleeve fabric where the arm exits upward through the shirt top.
    """
    cx, cy = cuff_xy
    hx, hy = hand_xy
    if hy >= SHIRT_TOP_Y - 2:
        return  # arm isn't raised above shirt top

    # Exit x: where the arm vector crosses SHIRT_TOP_Y
    if cy != hy:
        t = (SHIRT_TOP_Y - hy) / float(cy - hy)
        exit_x = round(hx + t * (cx - hx))
    else:
        exit_x = cx

    dome_cx = exit_x
    dome_hw = 5    # half-width at base
    dome_h  = 7    # dome rises 7 px above shirt top

    for row in range(dome_h):
        y = SHIRT_TOP_Y - 1 - row   # row 0 = one pixel above shirt, row 6 = apex
        if y < 0:
            continue
        t = row / max(1.0, dome_h - 1)
        hw = round(dome_hw * math.cos(t * math.pi / 2))

        for x in range(dome_cx - hw, dome_cx + hw + 1):
            if 0 <= x < FW:
                # 3-tone: CREAM3 at base fold, CREAM2 edges, CREAM1 centre
                if row == 0:
                    color = CREAM3
                elif x in (dome_cx - hw, dome_cx + hw):
                    color = CREAM2
                else:
                    color = CREAM1
                img.putpixel((x, y), color)


def draw_forearms_and_hands(img, lh, rh):
    """Bare-skin forearms + wider palm + finger marks + knuckle shading."""
    for cuff, hand, shade_dx in [
        (LEFT_CUFF,  lh,  +1),
        (RIGHT_CUFF, rh,  -1),
    ]:
        pts = arm_pts(cuff[0], cuff[1], hand[0], hand[1], w=6)
        poly(img, pts, SKIN, INK)
        # Shade stripe along the medial edge of the forearm
        pts2 = arm_pts(cuff[0] + shade_dx, cuff[1], hand[0] + shade_dx, hand[1], w=3)
        poly(img, pts2, SKIN2)

        hx, hy = hand
        # Wider palm (8x6 instead of 6x6)
        ell(img, hx - 4, hy - 3, hx + 4, hy + 3, SKIN, INK)
        # Palm underside shading
        for x in range(hx - 3, hx + 4):
            if img.getpixel((x, hy + 2)) == SKIN:
                pp(img, x, hy + 2, SKIN2)
        # Three finger separation marks (top of hand)
        for fi in (-2, 0, 2):
            fx = hx + fi
            fy = hy - 3
            if 0 <= fx < FW and 0 <= fy < FH and img.getpixel((fx, fy))[3] > 0:
                pp(img, fx, fy, INK)           # knuckle mark
                if img.getpixel((fx, fy - 1))[3] > 0:
                    ppc(img, fx, fy - 1, SKIN2)  # knuckle shadow


def draw_neck(img, dy=0):
    """Neck with right-side shadow."""
    poly(img, [(28, 36+dy), (36, 36+dy), (36, 42+dy), (28, 42+dy)], SKIN, INK)
    for y in range(37+dy, 42+dy):
        pp(img, 35, y, SKIN2)


def draw_head(img, blink=False, dy=0):
    """
    3-4 tone pixel-art head.
    Tones: SKIN_HI (forehead highlight), SKIN (base), SKIN2 (cheek edges / chin line).
    Features: irises, nose mark, improved smile, ear canals, arched brows.
    Kept light so the face reads as warm brown skin, not shadowed.
    """
    # Base head oval (24x20 px)
    ell(img, 20, 18+dy, 44, 38+dy, SKIN, INK)

    # ── Forehead highlight (SKIN_HI center, 4 rows, visible between towel and eyes) ──
    for y in range(23+dy, 27+dy):
        for x in range(27, 38):
            if img.getpixel((x, y)) == SKIN:
                img.putpixel((x, y), SKIN_HI)

    # ── Cheek shading: single column on each side only (subtle, not beard-like) ──
    for y in range(28+dy, 35+dy):
        if img.getpixel((22, y)) == SKIN:
            img.putpixel((22, y), SKIN2)
        if img.getpixel((42, y)) == SKIN:
            img.putpixel((42, y), SKIN2)

    # ── Chin line: single row of SKIN2 at the very base of the face oval ──
    for x in range(27, 38):
        if img.getpixel((x, 36+dy)) == SKIN:
            img.putpixel((x, 36+dy), SKIN2)

    # ── Ears ──
    ell(img, 18, 26+dy, 23, 33+dy, SKIN, INK)
    ell(img, 41, 26+dy, 46, 33+dy, SKIN, INK)
    # Ear canal marks
    pp(img, 20, 29+dy, SKIN2)
    pp(img, 44, 29+dy, SKIN2)

    # ── Eyes (smaller ovals — 5x4, not goggle-sized 6x6) ──
    if blink:
        seg(img, 26, 27+dy, 30, 27+dy, INK)
        seg(img, 34, 27+dy, 38, 27+dy, INK)
        for x in range(26, 31):
            ppc(img, x, 28+dy, SKIN2)
        for x in range(34, 39):
            ppc(img, x, 28+dy, SKIN2)
    else:
        # White sclera — 5×4 oval (not goggle-sized)
        ell(img, 25, 25+dy, 30, 29+dy, CREAM1, INK)
        ell(img, 33, 25+dy, 38, 29+dy, CREAM1, INK)
        # Iris — small 3×2 oval so whites are clearly visible
        ell(img, 26, 26+dy, 29, 28+dy, SKIN2, None)
        ell(img, 34, 26+dy, 37, 28+dy, SKIN2, None)
        # Pupil
        pp(img, 27, 27+dy, INK)
        pp(img, 35, 27+dy, INK)
        # Catch-light
        pp(img, 28, 26+dy, CREAM1)
        pp(img, 36, 26+dy, CREAM1)

    # ── Eyebrows — arched HAIR arc with single SKIN2 shadow row below ──
    brow_l = [(24, 23), (25, 22), (26, 22), (27, 22), (28, 22), (29, 22), (30, 23)]
    brow_r = [(34, 23), (35, 22), (36, 22), (37, 22), (38, 22), (39, 22), (40, 23)]
    for bx, by in brow_l:
        pp(img, bx, by+dy, HAIR)
        ppc(img, bx, by+1+dy, SKIN2)   # shadow below brow
    for bx, by in brow_r:
        pp(img, bx, by+dy, HAIR)
        ppc(img, bx, by+1+dy, SKIN2)

    # ── Nose (2-pixel nostril dots in SKIN2 — subtle, not a dark blob) ──
    pp(img, 30, 31+dy, SKIN2)
    pp(img, 34, 31+dy, SKIN2)

    # ── Smile (curved arc + 3 tooth pixels) ──
    for x, y_off in [(28, 1), (29, 2), (30, 2), (31, 3),
                     (32, 3), (33, 3), (34, 2), (35, 2), (36, 1)]:
        pp(img, x, 32+y_off+dy, INK)
    pp(img, 31, 34+dy, CREAM1)
    pp(img, 32, 34+dy, CREAM1)
    pp(img, 33, 34+dy, CREAM1)


def draw_towel(img, dy=0):
    """White towel band wrapped around the head (traditional mamak style)."""
    poly(img, [(16, 12+dy), (48, 12+dy), (50, 22+dy), (14, 22+dy)], CREAM1, INK)
    # Fold shadow near bottom of towel
    seg(img, 14, 21+dy, 50, 21+dy, CREAM3)
    seg(img, 15, 20+dy, 49, 20+dy, CREAM2)
    # Vertical crease lines on towel fabric
    for x in [19, 24, 29, 35, 41, 46]:
        pp(img, x, 15+dy, CREAM2)
        pp(img, x, 16+dy, CREAM2)
    # Tuck fold on the right end
    poly(img, [(45, 12+dy), (50, 12+dy), (50, 22+dy), (45, 18+dy)], CREAM2)
    # Small fold shadow line midway
    seg(img, 20, 17+dy, 44, 17+dy, CREAM2)


def draw_mug(img, cx, cy, side='right'):
    rect_pts = [(cx-4, cy-5), (cx+4, cy-5), (cx+4, cy+4), (cx-4, cy+4)]
    poly(img, rect_pts, MUG1, INK)
    # Shade on far side
    for y in range(cy-4, cy+4):
        pp(img, cx+3, y, MUG2)
        pp(img, cx+2, y, MUG2)
    # Tea inside
    for y in range(cy-4, cy-2):
        for x in range(cx-3, cx+2):
            pp(img, x, y, TEH1)
    # Handle
    hx_base = cx+4 if side == 'right' else cx-5
    sign    = +1   if side == 'right' else -1
    pp(img, hx_base,        cy-1, INK)
    pp(img, hx_base+sign,   cy-1, INK)
    pp(img, hx_base+sign,   cy,   INK)
    pp(img, hx_base+sign,   cy+1, INK)
    pp(img, hx_base,        cy+1, INK)


def draw_tea_stream(img, p1, p2):
    x0, y0 = p1
    x1, y1 = p2
    dx, dy = x1 - x0, y1 - y0
    L = max(abs(dx), abs(dy), 1)
    for i in range(1, int(L) + 1):
        t = i / L
        x = round(x0 + dx * t)
        y = round(y0 + dy * t)
        arc = round(math.sin(t * math.pi) * 2)
        pp(img, x + arc,     y, TEH1)
        pp(img, x + arc + 1, y, TEH2)


# ── Animation frame builders ──────────────────────────────────────────────

def make_throw_frames():
    """4 frames: ready → wind-up → release → follow-through."""
    specs = [
        # (left_hand, right_hand, mug_pos, mug_side, draw_mug_flag)
        ((14, 68), (50, 68), (50, 68), 'right', True),   # F0 ready
        ((14, 66), (56, 38), (56, 38), 'right', True),   # F1 wind-up
        ((12, 64), (60, 60), (60, 60), 'right', True),   # F2 release
        ((14, 66), (54, 56), None,     'right', False),  # F3 follow-through
    ]
    frames = []
    for lh, rh, mug_pos, mug_side, do_mug in specs:
        img = nf()
        draw_legs(img)
        draw_forearms_and_hands(img, lh, rh)
        draw_shirt(img)
        # Sleeve domes for raised arms (throw: right arm swings up in F1)
        draw_raised_sleeve_dome(img, LEFT_CUFF,  lh)
        draw_raised_sleeve_dome(img, RIGHT_CUFF, rh)
        draw_neck(img)
        draw_head(img)
        draw_towel(img)
        if do_mug and mug_pos:
            draw_mug(img, mug_pos[0], mug_pos[1], side=mug_side)
        frames.append(img)
    return frames


def make_cheer_frames():
    """4 frames (loop): arms-down → arms-mid → arms-up → arms-high."""
    specs = [
        # (lh, rh, blink, body_dy)
        ((14, 68), (50, 68), False, 0),   # F0: arms hanging
        ((8,  56), (56, 56), False, 0),   # F1: arms rising
        ((10, 28), (54, 28), True,  -1),  # F2: arms raised high
        ((10, 32), (54, 32), False, -1),  # F3: arms high
    ]
    frames = []
    for lh, rh, blink, dy in specs:
        img = nf()
        draw_legs(img, dy=dy)
        draw_forearms_and_hands(img, lh, rh)
        draw_shirt(img)
        # Sleeve domes (F2 and F3 have both arms raised above shirt top)
        draw_raised_sleeve_dome(img, LEFT_CUFF,  lh)
        draw_raised_sleeve_dome(img, RIGHT_CUFF, rh)
        draw_neck(img, dy=dy)
        draw_head(img, blink=blink, dy=dy)
        draw_towel(img, dy=dy)
        frames.append(img)
    return frames


def make_idle_pull_frames():
    """8 frames (loop): teh-tarik pull — left and right mugs alternate high/low."""
    left_y  = [24, 36, 56, 58, 58, 56, 36, 24]
    right_y = [58, 56, 36, 24, 24, 36, 56, 58]

    frames = []
    for i in range(8):
        ly, ry = left_y[i], right_y[i]
        lh = (11, ly)
        rh = (53, ry)

        img = nf()
        draw_legs(img)
        draw_forearms_and_hands(img, lh, rh)
        draw_shirt(img)
        # Every idle_pull frame has at least one raised arm
        draw_raised_sleeve_dome(img, LEFT_CUFF,  lh)
        draw_raised_sleeve_dome(img, RIGHT_CUFF, rh)
        draw_neck(img)
        draw_head(img, blink=(i == 4))
        draw_towel(img)

        # Mugs
        draw_mug(img, lh[0] + 4, lh[1], side='right')
        draw_mug(img, rh[0] - 4, rh[1], side='left')

        # Tea stream between mugs
        if ly <= ry:
            stream_a = (lh[0] + 7, lh[1] - 4)
            stream_b = (rh[0] - 7, rh[1] - 5)
        else:
            stream_a = (rh[0] - 7, ry - 4)
            stream_b = (lh[0] + 7, ly - 5)
        draw_tea_stream(img, stream_a, stream_b)

        frames.append(img)
    return frames


# ── Sheet assembly ────────────────────────────────────────────────────────

def apply_ink_outline(img):
    """Set every silhouette-edge pixel to INK."""
    w, h = img.size
    pix = img.load()
    to_ink = []
    for y in range(h):
        for x in range(w):
            if pix[x, y][3] > 0:
                for nx_, ny_ in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                    if nx_ < 0 or nx_ >= w or ny_ < 0 or ny_ >= h or pix[nx_,ny_][3] == 0:
                        to_ink.append((x, y))
                        break
    for x, y in to_ink:
        pix[x, y] = INK


def count_colors(frames, label):
    max_c = 0
    for i, f in enumerate(frames):
        n = len({px[:3] for px in f.getdata() if px[3] > 0})
        if n > 24:
            print(f'  WARNING {label} frame {i}: {n} colors (max 24)')
        max_c = max(max_c, n)
    print(f'  {label}: max {max_c} colors per frame')
    return max_c


def save_sheet(frames, name):
    for f in frames:
        apply_ink_outline(f)
    sheet = Image.new('RGBA', (FW * len(frames), FH), TRANS)
    for i, f in enumerate(frames):
        sheet.paste(f, (FW * i, 0))
    out = os.path.join(OUT_DIR, name + '.png')
    sheet.save(out)
    print(f'Saved {len(frames)} frames → {out}')


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    throw_frames = make_throw_frames()
    cheer_frames = make_cheer_frames()
    pull_frames  = make_idle_pull_frames()

    count_colors(throw_frames, 'ateh_throw')
    count_colors(cheer_frames, 'ateh_cheer')
    count_colors(pull_frames,  'ateh_idle_pull')

    save_sheet(throw_frames, 'ateh_throw')
    save_sheet(cheer_frames, 'ateh_cheer')
    save_sheet(pull_frames,  'ateh_idle_pull')

    print('Done.')

if __name__ == '__main__':
    main()
