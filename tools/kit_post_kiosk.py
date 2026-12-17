"""kit_border_kiosk: the roadside shop at the Border Strip crossing. 8 x 7 m footprint (long side along X), front (awning, serving
window, roller shutter) on +Y, entrance door in the -X wall (the sheet's "left side"), crates outside that wall, a barred window in
the rear wall, flat roof with a blank sign frame and a round vent. Interior: front shop room (counters, safe), partition with a
pass-through hatch and a doorway, rear stock room with shelves, and a store closet in the rear -X corner.
"""
import math

import numpy as np

import kit_decals as DC
import kit_post_lib as K
from kit_post_lib import S, box, colbox, wall, frame, bars, crate, beam, drum, pipe, lathe, loft, turn, T

# palette cells (rows 6+ repeat the base colours; here they are only keys for the skins)
PL, PLD, CEIL, RD = (0, 6), (0, 7), (0, 8), (12, 6)
CONC, FLOOR, STR, DOOR, CRATE, WD = (8, 6), (8, 7), (12, 7), (4, 6), (4, 7), (4, 8)
MET, FRM, SHUT, ROOF = (5, 6), (6, 6), (6, 7), (7, 6)

# calm base skins (near-base tones only: no spots or streaks that repeat every 2 m tile); wear comes from the damage decals
T.SKINS["tex_kp_plaster"] = ((222, 212, 182), (((227, 218, 190), .30, 3, 3, .05), ((215, 204, 173), .22, 5, 5, -.05)))
T.SKINS["tex_kp_plaster_d"] = ((158, 144, 120), (((140, 126, 104), .3, 3, 3, -.3), ((176, 162, 136), .2, 4, 4, .2)))
T.SKINS["tex_kp_ceiling"] = ((196, 188, 164), (((176, 166, 140), .25, 3, 3, -.2), ((214, 206, 182), .2, 4, 4, .2), ((120, 108, 86), .03, 4, 6, -.5)))
T.SKINS["tex_kp_red"] = ((158, 62, 52), (((165, 68, 58), .30, 3, 3, .05), ((149, 58, 49), .22, 5, 5, -.05)))
T.SKINS["tex_kp_conc"] = ((152, 150, 140), (((145, 143, 134), .30, 3, 3, -.1), ((158, 156, 146), .22, 5, 5, .1)))
T.SKINS["tex_kp_floor"] = ((124, 120, 110), (((112, 108, 98), .30, 3, 3, -.15), ((134, 130, 120), .22, 4, 4, .15), ((92, 88, 80), .04, 6, 6, -.3)))
T.SKINS["tex_kp_door"] = ((182, 140, 88), (
    ((200, 160, 104), .30, 2, 50, .3), ((132, 96, 58), .22, 3, 40, -.45), ((220, 206, 172), .04, 4, 30, -.5), ((90, 64, 40), .04, 6, 20, -.7)))
T.SKINS["tex_kp_crate"] = ((176, 138, 90), (
    ((196, 158, 106), .30, 2, 40, .3), ((128, 92, 56), .22, 3, 36, -.45), ((96, 70, 44), .05, 6, 20, -.7), ((150, 148, 120), .04, 4, 6, 0)))
T.SKINS["tex_kp_wood_d"] = ((120, 86, 58), (
    ((140, 104, 72), .30, 2, 50, .3), ((84, 58, 38), .22, 3, 40, -.45), ((60, 42, 28), .04, 6, 20, -.7)))
T.SKINS["tex_kp_metal"] = ((90, 84, 76), (
    ((150, 86, 52), .22, 4, 12, -.5), ((60, 56, 52), .25, 3, 6, -.2), ((112, 104, 92), .2, 4, 4, .2), ((176, 112, 66), .04, 3, 20, -.4)))
T.SKINS["tex_kp_frame"] = ((76, 94, 90), (
    ((92, 110, 104), .30, 3, 3, .2), ((58, 72, 70), .22, 4, 4, -.2), ((160, 150, 124), .05, 6, 8, -.5)))
T.SKINS["tex_kp_shutter"] = ((138, 140, 136), (
    ((120, 124, 122), .30, 3, 14, .2), ((158, 160, 154), .20, 4, 4, .2), ((140, 96, 64), .05, 3, 20, -.4)))
T.SKINS["tex_kp_roof"] = ((86, 86, 80), (((90, 90, 84), .25, 3, 3, .03), ((82, 82, 77), .20, 5, 5, -.03)))


def _stripe(rng):
    """Awning cloth: 0.25 m red and cream stripes (256 px = 1 m = two pairs), faded and dusty, with soft folds."""
    n = T.SIZE
    cream = ((np.arange(n) // 64) % 2 == 1)[None, :] * np.ones((n, 1))
    rgb = np.where(cream[..., None] > 0, np.array((222, 212, 184)), np.array((172, 62, 52))).astype(float)
    dirt = np.clip((T.noise(rng, 3, 3) + .5 * T.noise(rng, 8, 8) - 1.0) / .3, 0, 1)[..., None]
    rgb = rgb * (1 - .35 * dirt) + np.array((120, 100, 80)) * .35 * dirt
    fade = (T.noise(rng, 2, 6) * .3)[..., None]
    rgb = rgb * (1 - fade) + np.array((214, 200, 180)) * fade
    height = np.sin(np.arange(n) * 2 * np.pi / 64)[None, :] * .12 + (T.noise(rng, 6, 6) - .5) * .2
    return rgb, height


K.SPECIAL["tex_kp_stripe"] = _stripe

SKIN_OF = {PL: "tex_kp_plaster", PLD: "tex_kp_plaster_d", CEIL: "tex_kp_ceiling", RD: "tex_kp_red", CONC: "tex_kp_conc", FLOOR: "tex_kp_floor",
           STR: "tex_kp_stripe", DOOR: "tex_kp_door", CRATE: "tex_kp_crate", WD: "tex_kp_wood_d", MET: "tex_kp_metal", FRM: "tex_kp_frame",
           SHUT: "tex_kp_shutter", ROOF: "tex_kp_roof"}
REUV = [K.reuv_planar({"tex_kp_plaster": .5, "tex_kp_ceiling": .5, "tex_kp_red": .5, "tex_kp_conc": .5, "tex_kp_floor": .5, "tex_kp_roof": .5,
                       "tex_kp_shutter": .8}), K.reuv_stripe("tex_kp_stripe")]

W, D, T_, PT = 8.0, 7.0, .2, .15
Z0, Z1 = .15, 3.15                       # floor top, ceiling underside
YP = 3.25                                # partition (y), closet wall (x) below
XC = 2.2
DOOR_Y = (3.55, 4.55)


def shell():
    box("plinth", (0, 0, 0), (W, D, Z0), FLOOR, "body", True)
    for i, (lo, hi) in enumerate((((-.05, -.05, Z0), (W + .05, 0, .35)), ((-.05, D, Z0), (W + .05, D + .05, .35)),
                                  ((-.05, 0, Z0), (0, D, .35)), ((W, 0, Z0), (W + .05, D, .35)))):
        box(f"skirt{i}", lo, hi, CONC)
    # exterior walls: rear (barred window), front (two windows and the serving shutter), -X (door), +X (solid)
    wall("rear", "x", T_ / 2, T_, 0, W, Z0, Z1, PL, [(5.45, 6.35, 1.3, 2.5)])
    wall("front", "x", D - T_ / 2, T_, 0, W, Z0, Z1, PL, [(.7, 2.7, .95, 2.3), (3.1, 4.9, .95, 2.3), (5.3, 7.3, .95, 2.3)], "front")
    wall("wx0", "y", T_ / 2, T_, T_, D - T_, Z0, Z1, PL, [(DOOR_Y[0], DOOR_Y[1], Z0, 2.4)])
    wall("wx1", "y", W - T_ / 2, T_, T_, D - T_, Z0, Z1, PL)
    # interior: partition y = 3.25 (doorway + pass-through hatch), closet wall x = 2.2 (door to the stock room)
    wall("part", "x", YP, PT, T_, W - T_, Z0, Z1, PL, [(3.4, 4.5, Z0, 2.3), (5.05, 7.45, 1.05, 2.05)])
    wall("closet", "y", XC, PT, T_, YP - PT / 2, Z0, Z1, PL, [(1.75, 2.75, Z0, 2.3)])
    frame("dw", "x", YP, PT, 3.4, 4.5, Z0, 2.3, DOOR, ft=.07, bottom=False)
    frame("hatch", "x", YP, PT, 5.05, 7.45, 1.05, 2.05, DOOR, ft=.06)
    box("hatch_mull", (6.22, YP - .03, 1.05), (6.28, YP + .03, 2.05), DOOR)
    frame("cd", "y", XC, PT, 1.75, 2.75, Z0, 2.3, DOOR, ft=.07, bottom=False)
    # corner pilasters, plaster seams, base of the vertical joints
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        x, y = (-.06 if sx == 0 else W - .24), (-.06 if sy == 0 else D - .24)
        box(f"pil{sx}{sy}", (x, y, .35), (x + .3, y + .3, 2.95), RD)
    for x in (1.6, 3.2, 4.8, 6.9):
        box(f"seam_r{x}", (x - .015, -.012, .4), (x + .015, 0, 2.95), PLD)
    for y in (1.2, 2.4, 3.6, 4.8, 5.9):
        box(f"seam_e{y}", (W, y - .015, .4), (W + .012, y + .015, 2.95), PLD)
    for y in (1.0, 2.2, 5.4):
        box(f"seam_w{y}", (-.012, y - .015, .4), (0, y + .015, 2.95), PLD)


def roof():
    box("ceiling", (-.1, -.1, Z1), (W + .1, D + .1, 3.3), CEIL, "roof")
    box("membrane", (-.1, -.1, 3.3), (W + .1, D + .1, 3.35), ROOF, "roof")
    colbox("roof", (0, 0, Z1), (W, D, 3.35))
    for i, (lo, hi) in enumerate((((-.15, -.15, 2.95), (W + .15, 0, 3.45)), ((-.15, D, 2.95), (W + .15, D + .15, 3.45)),
                                  ((-.15, 0, 2.95), (0, D, 3.45)), ((W, 0, 2.95), (W + .15, D, 3.45)))):
        box(f"fascia{i}", lo, hi, RD, "roof")
    # blank sign frame on the roof edge, braced to the rear
    xa, xb, y, z0, z1 = 2.3, 5.7, 6.55, 3.35, 4.35
    for i, x in enumerate((xa, (xa + xb) / 2, xb)):
        box(f"sf_post{i}", (x - .04, y - .04, z0), (x + .04, y + .04, z1), MET, "roof")
    for i, z in enumerate((z1 - .03, 3.85, 3.6)):
        box(f"sf_rail{i}", (xa, y - .025, z - .025), (xb, y + .025, z + .025), MET, "roof")
    for i in range(7):
        x = xa + (xb - xa) * (i + 1) / 8
        if abs(x - (xa + xb) / 2) > .05:
            box(f"sf_bar{i}", (x - .015, y - .015, 3.6), (x + .015, y + .015, z1 - .03), MET, "roof")
    for i, x in enumerate((xa, xb)):
        beam(f"sf_strut{i}", (x, y - .04, z1 - .1), (x, y - 1.0, z0), .06, .04, MET, (1, 0, 0), "roof")
    lathe("vent", [(.12, 3.35), (.12, 3.78), (.2, 3.83), (.2, 3.88), (.08, 3.98)], 8, MET, (1.55, 1.55), "roof")
    drum("vent_base", (1.55, 1.55, 3.35), (1.55, 1.55, 3.42), .17, CONC, 8, "roof")
    # downpipe at the rear -X corner, clamped to the wall
    pipe("downpipe", [(.45, -.07, 2.92), (.45, -.07, .38), (.45, -.12, .26), (.45, -.28, .2)], .045, MET, 4, "body")
    box("hopper", (.35, -.16, 2.82), (.55, 0, 3.0), MET)
    for z in (.9, 1.8, 2.6):
        box(f"clamp{z}", (.4, -.11, z), (.5, 0, z + .05), MET)


def awning():
    """Striped awning over the serving front: sloping cloth, scalloped valance, three iron arms."""
    x0, x1, y0, y1, zt0, zt1 = .3, W - .3, D, D + 1.3, 2.95, 2.6
    loft("awn_top", [[(x0, y0, zt0), (x1, y0, zt0), (x1, y0, zt0 + .03), (x0, y0, zt0 + .03)],
                     [(x0, y1, zt1), (x1, y1, zt1), (x1, y1, zt1 + .03), (x0, y1, zt1 + .03)]], STR, "roof")
    n = 15
    wd = (x1 - x0) / n
    for i in range(n):
        xa, xb = x0 + wd * i, x0 + wd * (i + 1)
        zb = zt1 - .3
        poly = lambda y: [(xa + .002, y, zt1), (xb - .002, y, zt1), (xb - .002, y, zb + .07), ((xa + xb) / 2, y, zb), (xa + .002, y, zb + .07)]
        loft(f"awn_v{i}", [poly(y1), poly(y1 + .03)], STR, "roof")
    for i, x in enumerate((1.0, 4.0, 7.0)):
        beam(f"awn_arm{i}", (x, D + .02, 1.95), (x, y1 - .05, zt1 - .04), .05, .04, MET, (1, 0, 0), "roof")
        box(f"awn_bracket{i}", (x - .05, D, 1.9), (x + .05, D + .05, 2.0), MET, "roof")
    box("awn_rod", (x0, y1 - .06, zt1 - .045), (x1, y1 - .01, zt1), MET, "roof")


def front_fittings():
    """Windows, mullions, X boards, the half-lowered roller shutter, sills, interior counter."""
    for i, (o0, o1) in enumerate(((.7, 2.7), (3.1, 4.9), (5.3, 7.3))):
        frame(f"fw{i}", "x", D - T_ / 2, T_, o0, o1, .95, 2.3, FRM, ft=.07, grp="front")
        box(f"fsill{i}", (o0 - .06, D, .9), (o1 + .06, D + .1, .95), CONC, "front")
    for i, xm in enumerate((1.7, 6.3)):
        box(f"fmull{i}", (xm - .03, D - .15, .95), (xm + .03, D + .02, 2.3), FRM, "front")
    # X boards over the right window (planks nailed outside)
    for i, (a, b) in enumerate((((5.4, 1.05), (7.2, 2.2)), ((5.4, 2.2), (7.2, 1.05)))):
        beam(f"board{i}", (a[0], D + .045, a[1]), (b[0], D + .045, b[1]), .16, .035, WD, (0, 1, 0), "front")
    # roller shutter, half lowered: slats, ribs, bottom rail, the drum in its box
    box("shutter", (3.12, D - .16, 1.42), (4.88, D - .12, 2.28), SHUT, "front")
    for k in range(5):
        box(f"rib{k}", (3.12, D - .12, 1.5 + k * .16), (4.88, D - .1, 1.54 + k * .16), SHUT, "front")
    box("shutter_rail", (3.1, D - .18, 1.36), (4.9, D - .1, 1.42), MET, "front")
    drum("shutter_drum", (3.1, D - .5, 2.18), (4.9, D - .5, 2.18), .12, MET, 6, "front")
    box("shutter_hood", (3.05, D - .66, 2.28), (4.95, D - .2, 2.34), MET, "front")
    box("tray", (3.9, D - .8, 1.0), (4.4, D - .5, 1.2), WD, "front")


def doors():
    # entrance door in the -X wall, ajar outward about 40 degrees: leaf, window frame, glass, handle
    y0, y1 = DOOR_Y
    frame("door_f", "y", T_ / 2, T_, y0, y1, Z0, 2.4, DOOR, ft=.09, bottom=False)
    leaf = [box("leaf_lo", (.02, y0 + .09, Z0 + .02), (.07, y1 - .09, 1.2), DOOR), box("leaf_hi_l", (.02, y0 + .09, 1.2), (.07, y0 + .3, 2.3), DOOR),
            box("leaf_hi_r", (.02, y1 - .3, 1.2), (.07, y1 - .09, 2.3), DOOR), box("leaf_top", (.02, y0 + .3, 2.0), (.07, y1 - .3, 2.3), DOOR),
            box("leaf_mid", (.02, y0 + .3, 1.2), (.07, y1 - .3, 1.3), DOOR),
            box("leaf_glass", (.035, y0 + .3, 1.3), (.055, y1 - .3, 2.0), K.GLASS),
            box("leaf_handle", (-.03, y1 - .2, 1.05), (.03, y1 - .14, 1.1), MET)]
    turn(leaf, (.05, y0 + .09), 40)
    # store closet door in the x = 2.2 wall, open about 70 degrees into the stock room
    cl = [box("cleaf", (XC - .025, 1.84, Z0 + .02), (XC + .025, 2.66, 2.3), DOOR), box("chandle", (XC + .02, 1.88, 1.05), (XC + .07, 1.95, 1.1), MET)]
    turn(cl, (XC, 2.7), 70)
    # one step outside the door
    box("step", (-.55, 3.45, 0), (0, 4.65, .1), CONC, "body", True)


def rear_window():
    frame("rw", "x", T_ / 2, T_, 5.45, 6.35, 1.3, 2.5, FRM, ft=.06)
    bars("rwb", "x", -.02, 5.5, 6.3, 1.36, 2.44, 5, MET, w=.04)
    box("rw_sill", (5.4, -.1, 1.25), (6.4, 0, 1.3), CONC)


def crates_outside():
    crate("crate_a", -.75, 1.95, 0, .72, .8, .55, CRATE, WD)
    crate("crate_b", -.7, 2.0, .55, .6, .7, .48, CRATE, WD)
    crate("crate_c", -.7, .95, 0, .6, .72, .5, CRATE, WD)


def shelf(name, x0, x1, y0, y1, h, boards, items=True):
    box(f"{name}_ul", (x0, y0, Z0), (x0 + .06, y1, Z0 + h), WD, "body", True)
    box(f"{name}_ur", (x1 - .06, y0, Z0), (x1, y1, Z0 + h), WD, "body", True)
    box(f"{name}_back", (x0, y0, Z0), (x1, y0 + .025, Z0 + h), WD)
    for k in range(boards):
        z = Z0 + .08 + (h - .1) * k / (boards - 1)
        box(f"{name}_b{k}", (x0 + .06, y0, z), (x1 - .06, y1, z + .035), WD)
    if items:
        for k in range(boards - 1):
            z = Z0 + .115 + (h - .1) * k / (boards - 1)
            for j in range(int((x1 - x0) / .55)):
                xx = x0 + .15 + j * .55
                box(f"{name}_i{k}{j}", (xx, y0 + .06, z), (xx + .3 + .06 * ((j + k) % 3), y1 - .08, z + .22 + .05 * ((j * 2 + k) % 3)), CRATE)


def furniture():
    # rear stock room: a tall unit and a low one under the barred window, two stacked crates, the closet gets a rack
    shelf("shA", 2.45, 5.1, .2, .7, 1.9, 5)
    shelf("shB", 5.25, 7.75, .2, .7, 1.1, 3, items=False)
    for j in range(3):
        box(f"shB_box{j}", (5.45 + j * .8, .3, 1.28), (5.95 + j * .8, .62, 1.42), CRATE)
    crate("rc_a", 7.0, 2.2, Z0, .7, .6, .5, CRATE, WD)
    crate("rc_b", 7.05, 2.25, Z0 + .5, .55, .5, .4, CRATE, WD)
    shelf("cl", .3, 2.1, .25, .7, 1.8, 4)
    # front shop room: counters against the partition, one along the -X wall, a front counter under the windows, the safe
    box("cnt_a", (5.0, 3.4, Z0), (7.6, 3.95, 1.05), WD, "body", True)
    box("cnt_a_top", (4.95, 3.35, 1.05), (7.65, 4.0, 1.1), DOOR)
    box("case", (5.05, 3.45, 1.1), (6.8, 3.9, 1.3), K.GLASS)
    box("cnt_b", (1.2, 3.4, Z0), (3.3, 3.95, 1.0), WD, "body", True)
    box("cnt_b_top", (1.15, 3.35, 1.0), (3.35, 4.0, 1.05), DOOR)
    box("cnt_w", (.2, 4.9, Z0), (.75, 6.2, 1.0), WD, "body", True)
    box("cnt_w_top", (.2, 4.85, 1.0), (.8, 6.25, 1.05), DOOR)
    box("cnt_f", (.2, 6.3, Z0), (7.8, 6.78, .92), WD, "body", True)
    box("cnt_f_top", (.2, 6.25, .92), (7.8, 6.8, .97), DOOR)
    box("safe", (1.4, 5.3, Z0), (2.0, 5.9, 1.0), FRM, "body", True)
    box("safe_hatch", (1.55, 5.3 - .02, .45), (1.85, 5.3, .8), MET)
    box("safe_handle", (1.68, 5.3 - .05, .58), (1.72, 5.3 - .02, .68), MET)
    for i, (x, y) in enumerate(((1.6, 3.6), (2.5, 3.55))):
        box(f"goods{i}", (x, y, 1.05), (x + .3, y + .25, 1.25), CRATE)


# ---------------------------------------------------------------- damage decals (kit_decals; four clusters, clean wall between)

def _flake(shape):
    """Paint flaked off a panel: the DC.peel shape tinted to the tan board under the paint."""
    def draw(c):
        DC.peel(c, shape, False)
        c.rgb *= np.array((1.02, .93, .78))
    return draw


def _fascia_flake(c):
    DC.peel(c, "blob", False)
    c.rgb *= np.array((.86, .68, .62))


DECALS = {
    "flake_base": (512, 192, _flake("base")), "flake_top": (512, 192, _flake("top")), "flake_blob": (256, 256, _flake("blob")),
    "flake_fascia": (384, 128, _fascia_flake),
    "flake_base2": (384, 144, _flake("base")), "flake_base3": (384, 144, _flake("base")),
    "flake_blob2": (192, 256, _flake("blob")), "flake_blob3": (256, 192, _flake("blob")),
    "sill": (256, 192, DC.sill),
    "drips_c": (320, 256, lambda c: DC.drips(c, ((202, 192, 167), (210, 201, 178), (192, 181, 155)))),
    "stain_k": (256, 192, lambda c: DC.stain(c, (112, 110, 98))),
}


def damage(p):
    def rear(name, *q, **kw):
        p.wall(name, "-y", 0.0, *q, **kw)

    def side(name, *q, **kw):                    # the solid +X wall; panels between the seams at y = 1.2, 2.4 ... 5.9
        p.wall(name, "+x", W, *q, **kw)
    foot, top = .356, 2.944

    # 1. rear, the downpipe corner
    rear("drips_c", .56, 1.56, 2.3, top)
    rear("drips_c", 1.66, 3.14, 2.5, top, mirror=True)
    rear("rust_edge", .51, .91, 1.05, 1.79)
    rear("flake_base", .56, 1.56, foot, .95)
    rear("flake_blob3", 1.68, 3.05, .55, 1.5)
    p.wall("flake_fascia", "-y", -.15, .3, 1.3, 3.04, 3.36)
    p.wall("moss", "-y", -.05, .65, 2.3, .156, .344)
    # 2. rear, rust under the window bars
    rear("sill", 5.42, 6.38, .6, 1.244)
    rear("flake_base2", 5.7, 6.85, foot, .75)
    # 3. the +X wall, one badly peeled pair of panels
    side("flake_top", 3.64, 4.76, 2.45, top)
    side("flake_blob2", 3.75, 4.7, 1.05, 2.3)
    side("flake_base", 3.64, 4.76, foot, .85)
    side("flake_base3", 4.84, 5.86, foot, 1.15)
    side("drips_c", 4.84, 5.86, 2.2, top)
    p.crack("crack_a", "+x", W, 5.84, 1.25, -.95, .9)
    p.wall("moss", "+x", W + .05, 3.5, 5.6, .156, .344)
    # 4. front left corner: foot of the shop front and round onto the door wall
    p.wall("flake_base2", "+y", D, .8, 2.5, foot, .88, mirror=True)
    p.wall("flake_blob2", "+y", D, .25, .68, 1.3, 2.0, mirror=True)
    p.wall("flake_base3", "-x", 0.0, 5.45, 6.75, foot, 1.0, mirror=True)
    p.wall("flake_blob3", "-x", 0.0, 5.45, 6.7, 1.75, 2.65, mirror=True)
    p.crack("crack_b", "-x", 0.0, 4.6, 2.4, .7, .5)
    p.wall("flake_fascia", "+y", D + .15, .4, 1.3, 3.06, 3.36, mirror=True)
    # roof
    p.flat("stain_k", .4, 2.9, 3.2, 5.2, 3.35)
    p.flat("stain_k", 5.3, 7.4, .5, 2.2, 3.35, turn=2)
    p.flat("felt", 3.6, 4.5, 1.2, 4.4, 3.35, turn=1)
    p.flat("rust_a", 1.2, 1.9, .2, 1.4, 3.35, check=False)


def build():
    K.reset()
    shell()
    roof()
    awning()
    front_fittings()
    doors()
    rear_window()
    crates_outside()
    furniture()
    K.assemble("kit_border_kiosk", SKIN_OF, REUV, hero=(1.0, 1.3, .7), inside_dir=(-.5, 1.0, .95), plan_bounds=(K.Vector((0, 0, 0)), K.Vector((W, D, 0))),
               damage=damage, decals=DECALS)
