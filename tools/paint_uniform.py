"""Paints the Allied uniform picture, assets/source/characters/uniform_allied.png.

    blender -b --factory-startup --python-exit-code 1 --python tools/paint_uniform.py

A pixel-art ERDL camouflage field uniform (about 1970) with collar, placket, pockets, cuffs, the side's light-blue
armband, strapped knee pads, bloused trousers, laced black boots with soles, and dark gloves. Running it again
overwrites any painting done on the picture by hand.
"""
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
sys.dont_write_bytecode = True
from uniform_layout import SIZE, TEXEL, parts  # noqa: E402

OUT = os.path.join(os.getcwd(), "assets", "source", "characters", "uniform_allied.png")

# sRGB
CAMO = {"light": (126, 128, 82), "olive": (97, 104, 62), "brown": (96, 76, 50), "dark": (48, 52, 36)}
SEAM, BUTTON, UNDERSHIRT = (52, 56, 38), (38, 40, 28), (86, 92, 60)
PAD, PAD_LIGHT, STRAP = (54, 54, 46), (100, 102, 84), (132, 114, 74)
BAND, BAND_EDGE = (143, 166, 200), (104, 124, 158)
LEATHER, LEATHER_LIGHT, LACE, SOLE, WELT = (36, 34, 31), (56, 52, 46), (120, 116, 104), (22, 19, 16), (108, 84, 54)
GLOVE, GLOVE_LIGHT, GLOVE_SEAM = (46, 46, 40), (62, 62, 54), (28, 28, 24)


def noise(seed, columns, x, y):
    """Smooth value noise that repeats after `columns` cells across, so the pattern closes round a limb."""
    def at(i, j):
        return random.Random((i % columns) * 73856093 ^ j * 19349663 ^ seed).random()

    i, j, u, v = int(x // 1), int(y // 1), x % 1, y % 1
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    top = at(i, j) * (1 - u) + at(i + 1, j) * u
    bottom = at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u
    return top * (1 - v) + bottom * v


def camo(seed, around, s, along):
    """ERDL-like: broad olive and brown patches over light green, with thin dark blobs, stretched sideways."""
    cells = max(2, round(around / .12))
    x = (s + around / 2) / around * cells
    jitter = random.Random(int(s / TEXEL) * 31 + int(along / TEXEL) * 977 + seed).random() * .025
    if noise(seed + 3, cells * 2, x * 2, along / .036) + jitter > .73:
        return CAMO["dark"]
    if noise(seed + 2, cells, x, along / .075) + jitter > .64:
        return CAMO["brown"]
    if noise(seed + 1, cells, x, along / .090) + jitter > .50:
        return CAMO["olive"]
    return CAMO["light"]


def between(value, low, high):
    return low <= value < high


def pocket(s, along, centre, top, width, height, base):
    """A patch pocket: stitched outline, a flap and its button over the cloth colour."""
    x, y = s - centre, along - top
    if not (abs(x) <= width / 2 and 0 <= y <= height):
        return None
    if abs(x) > width / 2 - TEXEL or y > height - TEXEL or y < TEXEL or between(y, .028, .028 + TEXEL):
        return SEAM
    if abs(x) < TEXEL and between(y, .012, .012 + TEXEL):
        return BUTTON
    return base


def shade(colour, factor):
    return tuple(min(255, int(c * factor)) for c in colour)


def torso(part, s, along):
    z, front = 1.47 - along, abs(s) < part.a + .02
    cloth = camo(11, part.around, s, along)
    if front and z > 1.35:
        opening = (z - 1.35) * .65
        if abs(s) < opening:
            return UNDERSHIRT
        if abs(s) < opening + .028:  # the collar points
            return SEAM if abs(s) > opening + .028 - TEXEL else shade(cloth, 1.12)
    if front and abs(s) < .018 and z < 1.37:
        if abs(s) < TEXEL / 2 and (z % .10) < TEXEL:
            return BUTTON
        return SEAM if abs(s) > .018 - TEXEL else shade(cloth, .9)
    if front:
        for side in (-1, 1):
            for centre_z, width, height in ((1.29, .10, .11), (1.04, .115, .12)):
                made = pocket(s, along, side * .108, 1.47 - centre_z, width, height, cloth)
                if made:
                    return made
    elif between(z, 1.355, 1.355 + TEXEL):
        return SEAM  # the yoke across the back
    return cloth


def arm(part, s, along, left):
    cloth = camo(23 if left else 29, part.around, s, along)
    down = along - .06  # from the shoulder joint
    if left and between(down, .105, .185):
        return BAND_EDGE if down < .105 + TEXEL or down > .185 - TEXEL else BAND
    if between(down, .555, .64):
        return SEAM if down < .555 + TEXEL or between(down, .595, .595 + TEXEL) else shade(cloth, .88)
    if between(down, .30, .30 + TEXEL) and abs(s) > part.a:
        return shade(cloth, .8)  # the elbow's crease
    return cloth


def hand(part, s, along):
    if along < .02:
        return GLOVE_SEAM
    if between(along, .095, .095 + TEXEL):
        return GLOVE_LIGHT  # knuckles
    if along > .105 and int((s + 1) / TEXEL) % 3 == 0:
        return GLOVE_SEAM  # finger seams
    return GLOVE


def leg(part, s, along, left):
    z = .85 - along
    cloth = camo(37 if left else 41, part.around, s, along)
    front = abs(s) < .068
    corner = abs(s) > .068 - TEXEL * 1.5 and (z < .405 + TEXEL * 1.5 or z > .545 - TEXEL * 1.5)
    if front and between(z, .405, .545) and not corner:
        if abs(s) > .068 - TEXEL or z < .405 + TEXEL or z > .545 - TEXEL:
            return GLOVE_SEAM
        return PAD_LIGHT if between(z, .47, .515) and abs(s) < .040 else PAD
    if between(z, .452, .49):
        return STRAP
    outer = -1 if left else 1
    made = pocket(s, along, outer * (part.a + part.b), .85 - .70, .14, .15, cloth)
    if made:
        return made
    if between(z, .205, .275) and int(z / TEXEL) % 2 == 0 and int((s + 1) / .033) % 2 == 0:
        return shade(cloth, .72)  # folds where the trousers blouse over the boot
    return cloth


def boot(part, s, along, left):
    z = .20 - along
    if z >= .185:
        return camo(37 if left else 41, part.around, s, along)
    if z < .040:
        return SOLE
    if z < .040 + TEXEL:
        return WELT
    if abs(s) < .034 and z > .055:  # laces: crosses down the front
        column, row = int((s + .034) / TEXEL), int(z / TEXEL)
        return LACE if (column + row) % 4 == 0 or (column - row) % 4 == 0 else LEATHER_LIGHT
    if between(z, .17, .17 + TEXEL) or (abs(s) < part.a and between(z, .05, .05 + TEXEL)):
        return LEATHER_LIGHT
    return LEATHER


def main():
    width, height = SIZE
    pixels = [0.0] * (width * height * 4)
    painted = set()
    for name, part in parts().items():
        left = name.endswith("_L")
        for row in range(part.height):
            for column in range(part.width):
                s, along = part.spot(column, row)
                if "Torso" in name:
                    colour = torso(part, s, along)
                elif "Arm" in name:
                    colour = arm(part, s, along, left)
                elif "Hand" in name:
                    colour = hand(part, s, along)
                elif "Leg" in name:
                    colour = leg(part, s, along, left)
                else:
                    colour = boot(part, s, along, left)
                x, y = part.column + column, part.row + row
                assert x < width and y < height, (name, x, y)
                assert (x, y) not in painted, f"{name} overlaps another part at {(x, y)}"
                painted.add((x, y))
                at = ((height - 1 - y) * width + x) * 4
                pixels[at:at + 4] = (colour[0] / 255, colour[1] / 255, colour[2] / 255, 1.0)
    image = bpy.data.images.new("uniform_allied", width, height, alpha=True)
    image.pixels = pixels
    image.filepath_raw, image.file_format = OUT, "PNG"
    image.save()
    print("PAINTED", OUT, width, height, len(painted), "texels")


main()
