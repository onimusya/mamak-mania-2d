"""Prompts for task-20261129-09 (items and hazards). One 1536x1024 sheet holds six sprites in a 3x2 grid on flat magenta."""
from __future__ import annotations

FLAT = ("The background of the picture is one perfectly flat solid magenta (#FF00FF) colour with nothing else on it: "
        "no ground line, no shadow, no gradient, no border, no dividing lines between the cells.")

STYLE = ("Art style: polished, cosy indie-game pixel art with a distinct Malaysian identity, the same look as the rest of the game. "
         "These are tiny game sprites: each one is drawn on a 24 by 24 art-pixel grid and enlarged about 12 times with nearest-neighbour "
         "scaling, so every art pixel is a crisp square block of the same size (about 12 by 12 real pixels), and every sprite is built from "
         "bold, simple, chunky shapes with only a few flat tones, never fine texture. Each sprite is about 20 art pixels wide. "
         "No anti-aliasing, no blur, no smooth gradients, no film grain or noise texture, no painterly texture, no 3D rendering, no photorealism. "
         "Warm saturated colours; a 1-pixel (one block) outline in dark brown (#2B1B17), never pure black; 3 tones per material with light from "
         "the top-left; no speckle on flat areas. Every sprite is seen from the front or side, upright, centred in its cell, with the same size "
         "and the same outline thickness as the others. No text, no letters, no watermark, no signature, no labels, no numbers.")

GRID = ("A 3 by 2 grid of six equal cells (three columns, two rows), reading left to right then top to bottom, each cell holding ONE separate "
        "game sprite centred with a wide empty margin around it so nothing touches another sprite. ")

PROMPTS = {
    "mamak-items-01": GRID + (
        "The six sprites are: (1) Roti canai: a flat round golden-brown flatbread disc seen flat-on, crisp ripple lines swirling from the centre, "
        "buttery gold highlights, a round silhouette. (2) Roti telur: a square folded flatbread parcel with a bright egg-yellow patch showing at the "
        "folded corner, a clearly square silhouette. (3) Nasi lemak: a small green banana-leaf bungkus pyramid, a triangular leaf parcel opened at "
        "the top showing white coconut rice, one red sambal dollop and a slice of cucumber. (4) Satay: three wooden skewers fanned out like a hand "
        "of cards, each with four brown grilled meat chunks and a pale cream stick, a long thin diagonal silhouette. (5) Teh tarik: a tall tapered "
        "glass mug seen from the side, brown milk tea inside with a thick cream foam top, a clear glass rim and a small handle on the right. "
        "(6) Golden roti: a flat round disc of roti canai that is solid shining gold (bright yellow and orange gold tones), with two small white "
        "shine glints on the upper left, a round silhouette. ") + FLAT + " " + STYLE,
    "pasar-items-01": GRID + (
        "The six sprites are: (1) Apam balik: a folded half-moon pancake, golden brown, with crushed peanut and sweet corn filling spilling out "
        "of the open flat edge, a half-circle silhouette with the flat side on top. (2) Keropok lekor: a bundle of four long chewy fish-sausage "
        "sticks tied loosely together, pale cream-brown with darker brown tips, a bundle of parallel sticks lying diagonally. (3) Roti john: a "
        "long baguette-shaped sandwich omelette lying horizontally, golden egg on top with red chilli sauce zigzag and a bit of green lettuce, a "
        "long wide horizontal silhouette about twice as wide as it is tall. (4) Burger special: a round burger wrapped in a yellow egg omelette "
        "blanket, a round bun showing at the bottom edge, red sauce and a green lettuce frill, a rounded square silhouette. (5) Cendol: a short "
        "clear glass cup filled with shaved ice, bright green cendol jelly worms, dark gula melaka brown syrup and white coconut milk on top, "
        "a small red bean pile. (6) Golden apam balik: the same half-moon folded pancake shape as an apam balik but solid shining gold (bright "
        "yellow and orange gold tones), two small white shine glints on the upper left. ") + FLAT + " " + STYLE,
    "hazards-01": GRID + (
        "Only the first four cells hold sprites; the last two cells stay empty magenta. The four sprites are: (1) Bomb: a cartoon mercun bola "
        "firecracker bomb, a perfectly round dark navy-grey ball with one small light highlight on the upper left, a short thick tan rope fuse "
        "on top curling slightly and a bright yellow and orange spark burst at the tip of the fuse, a round silhouette with a spark; clearly a "
        "cute cartoon firework, not a weapon. (2) Durian: a round spiky durian fruit, green-yellow husk covered in short sharp triangular thorns, "
        "a small brown stem on top, a spiky round silhouette. (3) Cili padi: one small curved bright red chilli pepper with a green cap and a "
        "short green stalk, a thin curved silhouette. (4) Bomb seen again as a plain dark ball without any spark, identical to the first bomb "
        "but with the fuse tip unlit (a dark burnt tip). ") + FLAT + " " + STYLE,
}
