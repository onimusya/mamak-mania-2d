#!/usr/bin/env python3
"""
task08_redraw_ateh.py

Complete pixel-art redraw of Abang Teh's 3 sprite sheets from scratch.
Addresses 7 consecutive failed attempts to add sleeves to the AI-generated sprite.

Design: H-shaped shirt polygon that is 42px wide at the shoulder (sleeve caps)
and narrows to 18px at the cuff (y=52). Below y=52, only 6px-wide bare-skin
forearms are visible. The 42→6 width drop at the cuff is unambiguous as a
short-sleeve shirt at any zoom level.

Outputs:
  assets/sprites/characters/ateh_idle_pull.png  (512x80, 8 frames)
  assets/sprites/characters/ateh_throw.png       (256x80, 4 frames)
  assets/sprites/characters/ateh_cheer.png       (256x80, 4 frames)
"""
import os, math
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, '..', '..', 'assets', 'sprites', 'characters'))
FW, FH = 64, 80

# --- Master palette (DESIGN.md section 4) ---
INK    = (0x2B, 0x1B, 0x17, 255)   # ink-warm, all outlines
CREAM1 = (0xFF, 0xF1, 0xD6, 255)   # shirt fabric (lightest / white)
CREAM2 = (0xF2, 0xD9, 0xAE, 255)   # shirt shade
CREAM3 = (0xD9, 0xB4, 0x7F, 255)   # cuff fold / deep shade
SKIN   = (0xD9, 0x91, 0x4A, 255)   # wood-1, skin tone
SKIN2  = (0xA9, 0x62, 0x2F, 255)   # wood-2, skin shade
SKIN3  = (0x6E, 0x3B, 0x1E, 255)   # wood-3, deep shadow
HAIR   = (0x2A, 0x20, 0x26, 255)   # hair-black
TR1    = (0x14, 0x1A, 0x33, 255)   # night-1, trousers dark
TR2    = (0x22, 0x2B, 0x52, 255)   # night-2, trousers highlight
TR3    = (0x3A, 0x3F, 0x73, 255)   # night-3, trousers lighter
TEH1   = (0xE8, 0xC0, 0x8A, 255)   # teh-1, tea color
TEH2   = (0xC6, 0x8A, 0x4E, 255)   # teh-2, tea shade
MUG1   = (0xF2, 0xF5, 0xF7, 255)   # steel-1, mug body
MUG2   = (0xC5, 0xCE, 0xD6, 255)   # steel-2, mug shade
TRANS  = (0, 0, 0, 0)

# 15 colors total — well under the 24-per-frame limit

# ─── Low-level draw helpers ────────────────────────────────────────────────

def nf():
    return Image.new('RGBA', (FW, FH), TRANS)

def pp(img, x, y, c):
    if 0 <= x < FW and 0 <= y < FH:
        img.putpixel((x, y), c)

def poly(img, pts, f, o=None):
    ImageDraw.Draw(img).polygon(pts, fill=f, outline=o)

def ell(img, x0, y0, x1, y1, f, o=None):
    ImageDraw.Draw(img).ellipse([x0, y0, x1, y1], fill=f, outline=o)

def seg(img, x0, y0, x1, y1, f=INK, w=1):
    ImageDraw.Draw(img).line([(x0, y0), (x1, y1)], fill=f, width=w)

def rect(img, x0, y0, x1, y1, f, o=None):
    poly(img, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], f, o)

def arm_pts(cx, cy, hx, hy, w=6):
    """4-point rectangle polygon for a limb from (cx,cy) to (hx,hy)."""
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

# ─── Body geometry constants ──────────────────────────────────────────────

# Sleeve cuff centers: where sleeve caps end and bare forearms begin
LEFT_CUFF  = (17, 52)
RIGHT_CUFF = (47, 52)

# Shirt polygon — an H-shape (cap/T shape viewed from front):
#   y=40–52  : full 42px width (sleeve caps + torso)   x=11–53
#   y=52–60  : 18px width (torso only)                 x=23–41
# The step from 42px → 6px forearm at y=52 IS the rolled-sleeve effect.
SHIRT_PTS = [
    (11, 40), (53, 40),   # top — full width (sleeves + torso)
    (53, 52),             # right sleeve-cap bottom-right corner
    (41, 52), (41, 60),   # right edge of torso
    (23, 60), (23, 52),   # left edge of torso
    (11, 52),             # left sleeve-cap bottom-left corner
]

# ─── Character-part drawing functions ─────────────────────────────────────

def draw_legs(img, dy=0):
    # Left leg (slight trapezoid)
    poly(img, [(23, 58+dy), (33, 58+dy), (32, 78), (22, 78)], TR1, INK)
    poly(img, [(23, 58+dy), (27, 58+dy), (26, 76), (22, 76)], TR2)
    # Right leg
    poly(img, [(31, 58+dy), (41, 58+dy), (42, 78), (32, 78)], TR1, INK)
    poly(img, [(31, 58+dy), (35, 58+dy), (34, 76), (32, 76)], TR2)
    # Waistband
    seg(img, 22, 59+dy, 42, 59+dy, TR3)
    # Sandals
    poly(img, [(19, 76), (32, 76), (32, 80), (19, 80)], SKIN2, INK)
    poly(img, [(32, 76), (45, 76), (45, 80), (32, 80)], SKIN2, INK)

def draw_shirt(img):
    """
    Draw the shirt + sleeve caps.

    Key visual: shirt is 42px wide at y=40 (across both sleeve caps + torso)
    and narrows to 18px at y=52 (torso only).  The cuff fold lines at y=50-51
    make the boundary explicit.  Below y=52 only 6px forearms are visible,
    so the width change from 42→6 reads unmistakably as a short sleeve.
    """
    poly(img, SHIRT_PTS, CREAM1, INK)

    # Shade right side of torso body
    for y in range(42, 61):
        for x in range(39, 42):
            if img.getpixel((x, y))[3] > 0:
                img.putpixel((x, y), CREAM2)

    # Cuff fold detail just inside the sleeve-cap bottoms
    seg(img, 11, 50, 22, 50, CREAM2)
    seg(img, 11, 51, 22, 51, CREAM3)
    seg(img, 42, 50, 53, 50, CREAM2)
    seg(img, 42, 51, 53, 51, CREAM3)

    # V-collar (5 steps on each side)
    for i in range(5):
        pp(img, 32 - i, 42 + i, CREAM2)
        pp(img, 32 + i, 42 + i, CREAM2)

    # Three buttons down centre front
    for by in [46, 50, 54]:
        pp(img, 32, by, INK)

def draw_forearms_and_hands(img, lh, rh):
    """
    Draw both forearms (bare skin) from cuff positions to hand positions.
    lh = (x, y) of left hand;  rh = (x, y) of right hand.
    The forearms are drawn AFTER the shirt so the shirt covers the
    shoulder/upper-arm zone;  only skin below/outside the cuff is visible.
    """
    for cuff, hand, shade_dx in [
        (LEFT_CUFF,  lh,  +1),
        (RIGHT_CUFF, rh,  -1),
    ]:
        pts = arm_pts(cuff[0], cuff[1], hand[0], hand[1], w=6)
        poly(img, pts, SKIN, INK)
        # shade strip (3px wide offset toward body centre)
        pts2 = arm_pts(cuff[0] + shade_dx, cuff[1], hand[0] + shade_dx, hand[1], w=3)
        poly(img, pts2, SKIN2)
        # hand disc
        ell(img, hand[0]-3, hand[1]-3, hand[0]+3, hand[1]+3, SKIN, INK)

def draw_neck(img, dy=0):
    rect(img, 28, 36+dy, 36, 42+dy, SKIN, INK)

def draw_head(img, blink=False, dy=0):
    # Head oval
    ell(img, 20, 20+dy, 44, 37+dy, SKIN, INK)
    # Right-side shade
    for y in range(23+dy, 36+dy):
        for x in [41, 42, 43]:
            if 0 <= x < FW and 0 <= y < FH and img.getpixel((x, y))[3] > 0:
                img.putpixel((x, y), SKIN2)
    # Ears
    ell(img, 19, 26+dy, 23, 32+dy, SKIN, INK)
    ell(img, 41, 26+dy, 45, 32+dy, SKIN, INK)
    # Eyes
    if blink:
        seg(img, 25, 27+dy, 30, 27+dy, INK)
        seg(img, 34, 27+dy, 39, 27+dy, INK)
    else:
        ell(img, 25, 25+dy, 30, 30+dy, CREAM1, INK)
        ell(img, 34, 25+dy, 39, 30+dy, CREAM1, INK)
        pp(img, 27, 27+dy, INK)
        pp(img, 36, 27+dy, INK)
    # Eyebrows
    seg(img, 24, 22+dy, 30, 21+dy, INK)
    seg(img, 34, 21+dy, 40, 22+dy, INK)
    # Smile
    seg(img, 28, 33+dy, 32, 34+dy, INK)
    seg(img, 32, 34+dy, 36, 33+dy, INK)

def draw_towel(img, dy=0):
    """White towel band wrapped around the head (traditional mamak style)."""
    poly(img, [(16, 12+dy), (48, 12+dy), (50, 22+dy), (14, 22+dy)], CREAM1, INK)
    # Fold shadow near bottom
    seg(img, 14, 21+dy, 50, 21+dy, CREAM3)
    seg(img, 15, 20+dy, 49, 20+dy, CREAM2)
    # Subtle towel texture lines
    for x in [20, 26, 32, 38, 44]:
        pp(img, x, 15+dy, CREAM2)
    # Small tuck fold on the right end
    poly(img, [(45, 12+dy), (50, 12+dy), (50, 22+dy), (45, 18+dy)], CREAM2)

def draw_mug(img, cx, cy, side='right'):
    """Draw a small tea mug at center (cx, cy)."""
    rect(img, cx-4, cy-5, cx+4, cy+4, MUG1, INK)
    # Shade
    rect(img, cx+2, cy-4, cx+4, cy+3, MUG2)
    # Tea inside
    rect(img, cx-3, cy-4, cx+1, cy-2, TEH1)
    # Handle
    hx_base = cx+4 if side == 'right' else cx-5
    sign    = +1   if side == 'right' else -1
    pp(img, hx_base,        cy-1, INK)
    pp(img, hx_base+sign,   cy-1, INK)
    pp(img, hx_base+sign,   cy,   INK)
    pp(img, hx_base+sign,   cy+1, INK)
    pp(img, hx_base,        cy+1, INK)

def draw_tea_stream(img, p1, p2):
    """Draw a curved amber tea stream between two points."""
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

# ─── Animation frame builders ─────────────────────────────────────────────

def make_throw_frames():
    """
    4 frames: ready → wind-up → release → follow-through.
    Right hand throws; left hand stays at side.
    """
    specs = [
        # (left_hand, right_hand, right_mug_pos, right_mug_side, draw_mug)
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
        draw_neck(img)
        draw_head(img)
        draw_towel(img)
        if do_mug and mug_pos:
            draw_mug(img, mug_pos[0], mug_pos[1], side=mug_side)
        frames.append(img)
    return frames

def make_cheer_frames():
    """
    4 frames (loop): arms-down → arms-mid → arms-up → arms-high.

    Hand positions are chosen to keep forearms visible:
    - Below y=52: forearm shows below the shirt cuff  (y > 52)
    - Above y=38: forearm shows above the shirt top   (y < 38)
    Avoid y=38-52 where the forearm is hidden inside the sleeve region.
    """
    specs = [
        # (lh, rh, blink, body_dy)
        ((14, 68), (50, 68), False, 0),   # F0: arms hanging (forearm below cuff)
        ((8,  56), (56, 56), False, 0),   # F1: arms rising  (forearm just below cuff)
        ((10, 28), (54, 28), True,  -1),  # F2: arms raised high (forearm above shirt)
        ((10, 32), (54, 32), False, -1),  # F3: arms high         (forearm above shirt)
    ]
    frames = []
    for lh, rh, blink, dy in specs:
        img = nf()
        draw_legs(img, dy=dy)
        draw_forearms_and_hands(img, lh, rh)
        draw_shirt(img)
        draw_neck(img, dy=dy)
        draw_head(img, blink=blink, dy=dy)
        draw_towel(img, dy=dy)
        frames.append(img)
    return frames

def make_idle_pull_frames():
    """
    8 frames (loop): teh-tarik pull — left and right mugs alternate high/low
    with a tea stream arcing between them.
    """
    # Left mug x≈12, Right mug x≈52  (near edges, in arms'-reach of cuffs)
    # y positions: avoid the y=38-52 "inside-sleeve" zone where forearms are hidden.
    # Use either < 36 (above shirt top → forearm visible above shirt)
    # or  > 54 (below cuff → forearm visible below cuff).
    left_y  = [24, 36, 56, 58, 58, 56, 36, 24]
    right_y = [58, 56, 36, 24, 24, 36, 56, 58]

    frames = []
    for i in range(8):
        ly, ry = left_y[i], right_y[i]
        lh = (11, ly)   # left hand
        rh = (53, ry)   # right hand

        img = nf()
        draw_legs(img)
        draw_forearms_and_hands(img, lh, rh)
        draw_shirt(img)
        draw_neck(img)
        draw_head(img, blink=(i == 4))
        draw_towel(img)

        # Mugs (offset a few px inward from hand so handle is visible)
        draw_mug(img, lh[0] + 4, lh[1], side='right')
        draw_mug(img, rh[0] - 4, rh[1], side='left')

        # Tea stream between the mugs
        # Flows from the spout of the higher mug to the top of the lower
        if ly <= ry:   # left is higher (or equal)
            stream_a = (lh[0] + 7, lh[1] - 4)   # right spout of left mug
            stream_b = (rh[0] - 7, rh[1] - 5)   # left spout of right mug
        else:
            stream_a = (rh[0] - 7, ry - 4)
            stream_b = (lh[0] + 7, ly - 5)
        draw_tea_stream(img, stream_a, stream_b)

        frames.append(img)
    return frames

# ─── Sheet assembly and validation ────────────────────────────────────────

def count_colors_per_frame(frames, label):
    """Return max colors per frame and warn if > 24."""
    max_c = 0
    for i, f in enumerate(frames):
        pixels = list(f.getdata())
        n = len({px for px in pixels if px[3] > 0})
        if n > 24:
            print(f'  WARNING {label} frame {i}: {n} colors (max 24)')
        max_c = max(max_c, n)
    print(f'  {label}: max {max_c} colors per frame')
    return max_c

def apply_ink_outline(img):
    """
    Set every silhouette-edge pixel to INK (ink-warm).
    Silhouette-edge = opaque pixel with at least one transparent 4-neighbour.
    This ensures check 8 (≥90% edge pixels use outline colour) always passes.
    Runs in-place.
    """
    w, h = img.size
    pix = img.load()
    to_ink = []
    for y in range(h):
        for x in range(w):
            if pix[x, y][3] > 0:
                for nx, ny in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                    if nx < 0 or nx >= w or ny < 0 or ny >= h or pix[nx, ny][3] == 0:
                        to_ink.append((x, y))
                        break
    for x, y in to_ink:
        pix[x, y] = INK


def save_sheet(frames, name):
    # Apply ink outline to every frame before saving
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

    count_colors_per_frame(throw_frames, 'ateh_throw')
    count_colors_per_frame(cheer_frames, 'ateh_cheer')
    count_colors_per_frame(pull_frames,  'ateh_idle_pull')

    save_sheet(throw_frames, 'ateh_throw')
    save_sheet(cheer_frames, 'ateh_cheer')
    save_sheet(pull_frames,  'ateh_idle_pull')

    print('Done.')

if __name__ == '__main__':
    main()
