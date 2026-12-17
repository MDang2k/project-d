"""kit_border_barracks_allied: single-storey timber-clad barracks, 34 x 14 m, long axis X, front (porch) at +Y.

Layout in sheet coordinates u (from the stove-room end, 0..34) and v (from the rear wall, 0..14); world x = 34 - u, y = v.
Stove/day room u 0.3-7.3 (front door, stove, table); a 3.3 m corridor v 5.35-8.65 from the stove-room door to a door in the far
end wall; four bunk rooms (rear T1 T2, front B1 B2), a store with a drying closet (rear, far end) and a small washroom (front,
far end). Porch 2.6 m deep along the whole front on timber posts, two steps at each front door.
"""
import math

import kit_barracks_common as K
from kit_barracks_common import (BLACK, BRICK, CONC, DECK, DOOR, FLOOR, GABLE, GLASS, INNER, INTERIOR, METAL_D, ROOF, SHUT,
                                 SIDING, TRIM, box, col, door, drum, leaf, pipe, prism_x, wall, win)
import build_props_common as C
from kit_barracks_decals import DC, peel_boards, roof_rust, rot_boards, sheet, slope, turned

L, W = 34.0, 14.0
ET, IT = .3, .15
ZF = .36                      # floor top (two 0.18 steps up from the ground)
ZC = ZF + 3.0                 # ceiling underside
ZW = ZF + 3.2                 # wall top = eaves line
TAN = math.tan(math.radians(23))
ROVER, GOVER = .5, .45        # eaves / gable overhang
X = lambda u: L - u
HW, HH, HS = 1.0, 1.3, ZF + 1.0      # tall window width, height, sill
SW, SH, SS = .8, .55, ZF + 1.65      # small window
DW, DH = 1.3, 2.3                    # exterior door
IW, IH = 1.05, 2.15                  # interior door

SKIN_OF = {SIDING: "tex_kb_siding", GABLE: "tex_kb_siding_v", TRIM: "tex_kb_trim", FLOOR: "tex_kb_floor", DECK: "tex_kb_deck",
           SHUT: "tex_kb_shutter", DOOR: "tex_kb_door", ROOF: "tex_kb_roof", INNER: "tex_kb_inner", CONC: "tex_kb_conc",
           BRICK: "tex_kb_brick"}
PLANAR = {n: 1.0 for n in ("tex_kb_siding", "tex_kb_inner", "tex_kb_floor", "tex_kb_deck", "tex_kb_conc", "tex_kb_brick")}
PLANAR["tex_kb_roof"] = .25
VERT = {"tex_kb_siding_v"}
HERO = (1.0, 1.25, .45)

REAR_WIN = [(3.6, 't'), (11.2, 't'), (14.8, 't'), (19.25, 't'), (23.05, 't'), (27.8, 's'), (31.6, 's')]
FRONT_WIN = [(2.4, 't'), (11.2, 't'), (14.8, 't'), (19.25, 't'), (23.05, 't'), (31.6, 's')]
FRONT_DOORS = [6.3, 28.1]
BLANKET = [(0, 0), (1, 0), (2, 0), (13, 0)]


def ub(g, u0, u1, v0, v1, z0, z1, color, faces=None, collide=False):
    """box in sheet coordinates (u from the stove end, v from the rear wall)."""
    return box(g, X(u1), X(u0), v0, v1, z0, z1, color, faces, collide)


def opening(c, kind):
    return (c, HW, HS, HS + HH) if kind == 't' else (c, SW, SS, SS + SH)


def shell():
    # floor slab / plinth, ceiling
    box("body", -.04, L + .04, -.04, W + .04, 0, ZF, CONC, {"+z": FLOOR}, collide=True)
    box("roof", ET, L - ET, ET, W - ET, ZC, ZW, INNER, collide=True)
    # ---- rear wall (y 0..0.3, outer face -Y)
    rear = [opening(X(u), k) for u, k in REAR_WIN]
    wall("body", "x", 0, L, 0, ET, ZF, ZW, rear, TRIM, {"-y": SIDING, "+y": INNER})
    for (c, w, zs, zh), (u, k) in zip(rear, REAR_WIN):
        win("body", "x", c, w, zs, zh - zs, 0, ET, -1, TRIM, cross=(k == 't'), sill=(k == 't'))
    # ---- front wall (y 13.7..14, outer face +Y)
    front = [opening(X(u), k) for u, k in FRONT_WIN] + [(X(u), DW, ZF, ZF + DH) for u in FRONT_DOORS]
    wall("front", "x", 0, L, W - ET, W, ZF, ZW, front, TRIM, {"+y": SIDING, "-y": INNER})
    for (u, k) in FRONT_WIN:
        c, w, zs, zh = opening(X(u), k)
        win("front", "x", c, w, zs, zh - zs, W - ET, W, 1, TRIM, cross=(k == 't'), sill=(k == 't'))
    for i, u in enumerate(FRONT_DOORS):
        door("front", "x", X(u), DW, ZF, ZF + DH, W - ET, W, 1, TRIM, DOOR, ajar=(75, 55)[i], hinge_left=(True, False)[i])
    # ---- end walls: stove-room end (x = L) with a window, far end (x 0..0.3) with the corridor door
    wall("body", "y", ET, W - ET, L - ET, L, ZF, ZW, [(4.0, .9, ZF + 1.2, ZF + 2.2)], TRIM, {"+x": SIDING, "-x": INNER})
    win("body", "y", 4.0, .9, ZF + 1.2, 1.0, L - ET, L, 1, TRIM, cross=False, sill=True)
    wall("body", "y", ET, W - ET, 0, ET, ZF, ZW, [(7.0, DW, ZF, ZF + DH)], TRIM, {"-x": SIDING, "+x": INNER})
    door("body", "y", 7.0, DW, ZF, ZF + DH, 0, ET, -1, TRIM, DOOR, ajar=80)
    # corner boards and rear battens
    for x in (-.04, L - .12):
        for y in (-.04, W - .12):
            box("body", x, x + .16, y, y + .16, ZF, ZW, TRIM)
    for x in (8.5, 17.0, 25.5):
        box("body", x - .05, x + .05, -.03, .0, ZF, ZW, TRIM)
    for y in (3.5, 10.5):
        box("body", L, L + .03, y - .05, y + .05, ZF, ZW, TRIM)


def partitions():
    def vwall(u, v0, v1, opens, outs=()):
        wall("body", "y", v0, v1, X(u) - IT / 2, X(u) + IT / 2, ZF, ZC, opens, INNER)
    def hwall(v, u0, u1, opens):
        wall("body", "x", X(u1), X(u0), v - IT / 2, v + IT / 2, ZF, ZC, [(X(uc), w, ZF, ZF + IH) for uc, w in opens], INNER)
    vwall(7.3, ET, W - ET, [(7.0, IW, ZF, ZF + IH)])
    vwall(16.97, ET, 5.2, []); vwall(16.97, 8.8, W - ET, [])
    vwall(25.47, ET, 5.2, []); vwall(29.5, 8.8, W - ET, [])
    vwall(29.0, ET, 2.2, [(1.3, IW, ZF, ZF + IH)])
    hwall(5.275, 7.375, 33.7, [(12.2, IW), (21.2, IW), (27.1, IW)])
    hwall(8.725, 7.375, 33.7, [(12.2, IW), (21.2, IW), (31.6, IW)])
    hwall(2.2, 29.0, 33.7, [])
    # door leaves: ajar into the rooms
    for uc, ang in ((12.2, 70), (21.2, 0), (27.1, 55)):
        if ang:
            door("body", "x", X(uc), IW, ZF, ZF + IH, 5.275 - IT / 2, 5.275 + IT / 2, 1, TRIM, DOOR, ajar=ang, exterior=False)
    for uc, ang in ((12.2, 0), (21.2, 80), (31.6, 60)):
        if ang:
            door("body", "x", X(uc), IW, ZF, ZF + IH, 8.725 - IT / 2, 8.725 + IT / 2, -1, TRIM, DOOR, ajar=ang, exterior=False, hinge_left=False)
    door("body", "y", 7.0, IW, ZF, ZF + IH, X(7.3) - IT / 2, X(7.3) + IT / 2, -1, TRIM, DOOR, ajar=65, exterior=False)
    door("body", "y", 1.3, IW, ZF, ZF + IH, X(29.0) - IT / 2, X(29.0) + IT / 2, -1, TRIM, DOOR, ajar=85, exterior=False, hinge_left=False)


def roof():
    zt = lambda y: ZW + .10 + min(y, W - y) * TAN          # top of the roof sheets at y
    ze, zr = zt(-ROVER), zt(W / 2)
    for sgn in (1, -1):
        f = (lambda y: y) if sgn > 0 else (lambda y: W - y)
        pts = [(f(-ROVER), ze), (f(W / 2), zr), (f(W / 2), zr - .12), (f(-ROVER), ze - .12)]
        prism_x("roof", pts if sgn > 0 else pts[::-1], -GOVER, L + GOVER, ROOF, collide=True)
    box("roof", -GOVER - .05, L + GOVER + .05, W / 2 - .22, W / 2 + .22, zr - .12, zr + .07, ROOF)
    for x0, x1 in ((0, ET), (L - ET, L)):                    # gable ends (closed attic): vertical boards
        prism_x("roof", [(0, ZW), (W, ZW), (W / 2, zr - .13)], x0, x1, GABLE, collide=True)
    for x in (-GOVER - .03, L + GOVER + .03):               # barge boards
        for sgn in (1, -1):
            a = (x, -ROVER if sgn > 0 else W + ROVER, ze - .06)
            b = (x, W / 2, zr - .04)
            C_ = C.beam("barge", a, b, .2, .04, TRIM, up=(1, 0, 0))
            K.GROUPS.setdefault("roof", []).append(C_)
    # rear gutter and two downpipes (with an elbow to the wall)
    box("roof", -.4, L + .4, -ROVER - .04, -ROVER + .1, ze - .24, ze - .12, METAL_D)
    for x in (.9, L - .9):
        pipe("body", [(x, -ROVER + .03, ze - .2), (x, -ROVER + .03, 2.55), (x, -.1, 2.25), (x, -.1, .45), (x, -.2, .2)], .045, METAL_D)
    # chimneys through the ridge
    for x in (8.8, 25.3):
        box("roof", x - .4, x + .4, W / 2 - .4, W / 2 + .4, ZW, zr + 1.25, BRICK, collide=True)
        box("roof", x - .5, x + .5, W / 2 - .5, W / 2 + .5, zr + 1.25, zr + 1.37, CONC)
        box("roof", x - .22, x + .22, W / 2 - .22, W / 2 + .22, zr + 1.37, zr + 1.39, INTERIOR)


def porch():
    box("body", -.0, L, W, W + 2.6, 0, ZF, TRIM, {"+z": DECK}, collide=True)
    for u in FRONT_DOORS:
        box("body", X(u) - .95, X(u) + .95, W + 2.6, W + 3.15, 0, ZF - .18, TRIM, {"+z": DECK}, collide=True)
    xs = [.5, 3.2, 5.0, 8.4, 10.9, 13.7, 16.5, 19.3, 22.1, 24.4, 26.6, 28.8, 31.3, 33.5]
    for x in xs:
        box("front", x - .08, x + .08, W + 2.37, W + 2.53, ZF, ZF + 2.18, TRIM, collide=True)
    box("front", -.15, L + .15, W + 2.3, W + 2.6, ZF + 2.18, ZF + 2.40, TRIM)
    for sgn_x in (-1, 1):                                         # braces at every second post
        for x in xs[::2]:
            K.beam("front", (x, W + 2.45, ZF + 1.55), (x + sgn_x * .55, W + 2.45, ZF + 2.18), .07, .06, TRIM, up=(0, 1, 0))
    prism_x("proof", [(W, ZF + 2.8), (W + 2.8, ZF + 2.45), (W + 2.8, ZF + 2.37), (W, ZF + 2.72)], -.15, L + .15, ROOF, collide=True)
    # shutters beside the front windows: flat against the wall, some ajar
    for i, (u, k) in enumerate(FRONT_WIN):
        if k != 't':
            continue
        c = X(u)
        right_ang = (0, 55, 0, 0, 80)[i % 5]
        for s in (-1, 1):
            if s == 1 and right_ang:
                leaf("front", "x", c + s * (HW / 2 + .03), W + .05, .5, right_ang, 1, HS, HS + HH, SHUT, t=.04, sgn=-s)
            else:
                box("front", c + s * (HW / 2 + .06) + (0 if s > 0 else -.5), c + s * (HW / 2 + .06) + (.5 if s > 0 else 0), W, W + .045, HS, HS + HH, SHUT)


def furniture():
    def bunk(xc, yw, d, k):
        g = "body"
        ya, yb = sorted((yw, yw + d * 2.0))
        box(g, xc - .45, xc + .45, min(yw, yw + d * .05), max(yw, yw + d * .05), ZF, ZF + 1.75, TRIM)
        box(g, xc - .45, xc + .45, min(yb, yb - d * .05), max(yb, yb - d * .05), ZF, ZF + 1.55, TRIM)
        for zb in (.35, 1.15):
            box(g, xc - .45, xc + .45, ya, yb, ZF + zb, ZF + zb + .1, TRIM, {"+z": BLANKET[(k + int(zb * 3)) % 4]})
        col(xc - .45, xc + .45, ya, yb, ZF, ZF + 1.75)
    for k, uc in enumerate((8.5, 10.3, 12.1, 13.9, 15.7)):          # T1 (rear), B1 (front)
        bunk(X(uc), ET, 1, k)
        bunk(X(uc), W - ET, -1, k + 1)
    for k, uc in enumerate((18.3, 20.2, 22.1, 24.0)):               # T2
        bunk(X(uc), ET, 1, k + 2)
    for k, uc in enumerate((18.3, 20.2, 22.1, 24.0, 25.9)):         # B2
        bunk(X(uc), W - ET, -1, k)
    # stove room: stove with a pipe, table, two benches, a shelf
    ub("body", .8, 1.8, 6.5, 7.5, ZF, ZF + .03, CONC)
    ub("body", .95, 1.65, 6.65, 7.35, ZF + .03, ZF + .85, METAL_D, collide=True)
    x0, y0 = X(1.3), 7.0
    drum("body", (x0, y0, ZF + .85), (x0, y0, ZC), .06, METAL_D)
    ub("body", 2.8, 4.6, 6.4, 7.2, ZF + .73, ZF + .79, TRIM, collide=True)
    ub("body", 2.9, 2.96, 6.45, 7.15, ZF, ZF + .73, TRIM)
    ub("body", 4.44, 4.5, 6.45, 7.15, ZF, ZF + .73, TRIM)
    for v in (5.7, 7.9):
        ub("body", 2.8, 4.6, v - .17, v + .17, ZF + .42, ZF + .47, TRIM, collide=True)
        ub("body", 2.9, 2.96, v - .15, v + .15, ZF, ZF + .42, TRIM)
        ub("body", 4.44, 4.5, v - .15, v + .15, ZF, ZF + .42, TRIM)
    ub("body", .35, 1.0, 11.2, 13.65, ZF, ZF + .9, TRIM, collide=True)          # a bench/crate along the front end wall
    ub("body", .35, 1.0, .35, 2.4, ZF + 1.2, ZF + 1.26, TRIM)                    # shelf at the rear corner
    ub("body", .35, .45, .35, 2.4, ZF, ZF + 1.2, TRIM)
    # store (T3a): crates; closet: shelf; washroom B3: bench and a sink block
    for k, (u, v, s) in enumerate(((26.2, 1.0, .7), (26.2, 1.8, .6), (27.4, 4.5, .8))):
        ub("body", u - s / 2, u + s / 2, v - s / 2, v + s / 2, ZF, ZF + s * .8, TRIM, collide=True)
    ub("body", 30.0, 33.6, .35, .85, ZF + 1.0, ZF + 1.06, TRIM)
    ub("body", 30.0, 33.6, .35, .85, ZF + 1.8, ZF + 1.86, TRIM)
    ub("body", 30.2, 33.4, 12.3, 13.65, ZF, ZF + .9, CONC, collide=True)
    ub("body", 30.2, 33.4, 12.2, 13.65, ZF + .9, ZF + .96, TRIM)
    ub("body", 30.0, 30.4, 9.0, 11.2, ZF, ZF + .45, TRIM, collide=True)


DECALS = {
    "peel": (512, 240, peel_boards), "peel2": (512, 240, peel_boards),
    "rot": (512, 120, rot_boards), "rot2": (512, 120, rot_boards),
    "rust_r": (320, 384, roof_rust((134, 88, 62))), "rust_r2": (320, 384, roof_rust((142, 98, 70))),
    "sheet_rust": (192, 384, sheet((138, 112, 94))), "sheet_new": (192, 384, sheet((112, 124, 132))),
}


def damage(p):
    """Five clusters, clean boards between them. Peel quads are 6 boards tall on multiples of 0.25 m, like the siding."""
    def rear(name, x0, x1, z0, z1, **kw):
        p.wall(name, "-y", 0.0, x0, x1, z0, z1, **kw)

    def front(name, x0, x1, z0, z1, **kw):
        p.wall(name, "+y", W, x0, x1, z0, z1, **kw)

    def right(name, y0, y1, z0, z1, **kw):               # the +X end (stove room)
        p.wall(name, "+x", L, y0, y1, z0, z1, **kw)

    def left(name, y0, y1, z0, z1, **kw):                # the -X end (corridor door)
        p.wall(name, "-x", 0.0, y0, y1, z0, z1, **kw)

    foot, rot_top = ZF + .004, ZF + .79                  # rot quads are 3 boards tall

    # 1. the rear corner by the stove room: both walls, the downpipe's rust
    rear("peel", 30.98, 33.85, 1.25, 2.75, check=False)
    rear("rot", 31.0, 33.86, foot, rot_top, check=False)
    rear("rust_edge", 32.57, 33.07, .5, 1.9, mirror=True, check=False)
    p.wall("moss", "-y", -.04, 30.4, 33.9, .005, ZF - .004, check=False)     # past the downpipe shoe
    right("peel2", .18, 3.4, .75, 2.25)
    right("rot2", .14, 3.3, foot, rot_top)
    p.wall("moss", "+x", L + .04, .1, 3.2, .005, ZF - .004)
    turned(p, "peel", "+x", L, 2.6, 3.8, 3.6, 4.4)

    # 2. rear middle, between two bunk-room windows
    rear("peel2", 11.54, 14.16, 1.25, 2.75)
    rear("rot2", 11.52, 14.18, foot, rot_top, mirror=True)
    p.wall("moss", "-y", -.04, 11.2, 14.4, .005, ZF - .004)

    # 3. rear, the washroom end: rot under the small windows, the other downpipe
    rear("rot", 2.6, 5.7, foot, rot_top, mirror=True)
    rear("peel", 2.9, 5.7, .5, 2.0, mirror=True)
    rear("rust_edge", .93, 1.43, .5, 1.9, check=False)

    # 4. under the porch, left of the middle and beside the far door
    front("peel", 15.85, 18.12, 1.0, 2.5)
    front("rot", 15.82, 18.15, foot, rot_top)
    front("peel2", 7.0, 9.86, 1.5, 3.0, mirror=True)
    front("rot2", 6.7, 9.86, foot, rot_top)

    # 5. the corridor-door end: long rot run, boards peeled up into the gable
    left("peel2", 9.3, 12.5, .75, 2.25)
    left("rot", 9.2, 13.0, foot, rot_top)
    left("peel", 10.4, 13.6, 1.75, 3.25)
    p.wall("moss", "-x", -.04, 8.6, 13.6, .005, ZF - .004)
    turned(p, "peel2", "-x", 0.0, 8.6, 9.8, 3.6, 5.1)

    # roof: rust below the chimneys and in two sheets at the eaves, replaced sheets, a felt strip
    roof_at = slope(p, W, ZW + .10, TAN)
    roof_at("rust_r", 7.9, 9.9, 4.2, 6.55, -1)
    roof_at("rust_r2", 24.3, 26.3, 4.0, 6.55, 1)
    roof_at("rust_r2", 8.0, 9.6, 5.0, 6.55, 1)
    roof_at("rust_r2", 28.6, 31.1, -.45, 2.6, -1)
    roof_at("rust_r", 1.5, 3.9, -.45, 2.3, 1)
    roof_at("sheet_rust", 29.9, 31.15, 2.4, 4.9, -1)
    roof_at("sheet_new", 14.25, 15.5, .5, 3.0, 1)
    roof_at("sheet_rust", 3.25, 4.5, 2.1, 4.6, 1)
    roof_at("sheet_new", 19.0, 20.25, 3.2, 5.7, -1)
    roof_at("felt", 15.3, 20.0, 5.6, 6.4, 1)
    porch_at = slope(p, W, ZF + 2.8, .125)                     # d runs negative outwards from the front wall
    porch_at("sheet_rust", 20.5, 21.75, -2.75, -.6, 1)
    porch_at("rust_r", 9.0, 11.0, -2.75, -.75, 1)


def build():
    shell()
    partitions()
    roof()
    porch()
    furniture()
