"""kit_border_barracks_soviet: single-storey plastered-brick barracks, 40 x 13 m, long axis X, front (main entrance) at +Y.

Layout in sheet coordinates u (from the west end, 0..40) and v (from the rear wall, 0..13); world x = 40 - u, y = v.
A 4.5 m central hall (u 17.75-22.25) joins the front door (+Y, canopy, steps) and the rear door (-Y); a 1.5 m corridor (v 5.75-7.25)
runs the length of the building through the hall. Four bunk rooms (R2, R3 rear; R6, R7 front) with two rows of bunks each, a day room
(R1) and a store (R5) at the west end (end door with a small canopy), a washroom with stalls (R4) and the boiler room (R8) at the east
end, which has a door onto a covered side porch (lean-to on the east end wall). Four brick chimneys, one per bunk room.
Plaster is peeling to brick at the base and in patches; several windows are boarded.
"""
import math

import kit_barracks_common as K
from kit_barracks_common import (BLACK, BRICK, CONC, DOOR, FLOOR, INNER, INTERIOR, METAL_D, PLAST, PLAST_IN, ROOF,
                                 TRIM, BOARD, GLASS, box, col, door, drum, leaf, pipe, prism_x, wall, win)
import build_props_common as C
from kit_barracks_decals import DC, roof_rust, sheet, slope

L, W = 40.0, 13.0
ET, IT = .3, .15
ZF = .36
ZC = ZF + 3.0
ZW = ZF + 3.2
TAN = math.tan(math.radians(30))
ROVER, GOVER = .45, .4
X = lambda u: L - u
HW, HH, HS = 1.1, 1.45, ZF + .95        # window
SW, SH, SS = .8, .6, ZF + 1.7           # small window
DW, DH = 1.8, 2.3
IW, IH = 1.05, 2.15

SKIN_OF = {PLAST: "tex_kb_plaster", PLAST_IN: "tex_kb_plaster_in", ROOF: "tex_kb_roof_dark", BRICK: "tex_kb_brick",
           CONC: "tex_kb_conc", TRIM: "tex_kb_trim", FLOOR: "tex_kb_floor", DOOR: "tex_kb_door", BOARD: "tex_kb_board",
           INNER: "tex_kb_plaster_in"}
PLANAR = {"tex_kb_plaster": .25, "tex_kb_plaster_in": 1.0, "tex_kb_roof_dark": .25, "tex_kb_brick": 1.0, "tex_kb_conc": 1.0,
          "tex_kb_floor": 1.0, "tex_kb_dado": 1.0}
VERT = set()
HERO = (1.0, 1.25, .45)

# (u, kind, style): kind 't' tall / 's' small; style g glazed, b boarded across, v boarded vertical, m mullions only
REAR_WIN = [(3.2, 't', 'b'), (6.2, 't', 'g'), (11.25, 't', 'g'), (15.05, 't', 'b'), (26.45, 't', 'g'), (30.25, 't', 'b'),
            (35.0, 's', 'g'), (37.8, 's', 'g')]
FRONT_WIN = [(3.2, 't', 'g'), (6.2, 't', 'm'), (11.25, 't', 'b'), (15.05, 't', 'g'), (26.45, 't', 'g'), (30.25, 't', 'm'),
             (35.0, 't', 'v'), (37.8, 't', 'g')]
BLANKET = [(0, 0), (2, 0), (13, 0), (9, 0)]
BUNK_U = {"A": [8.4 + 1.9 * k for k in range(5)], "B": [23.6 + 1.9 * k for k in range(5)]}


def ub(g, u0, u1, v0, v1, z0, z1, color, faces=None, collide=False):
    return box(g, X(u1), X(u0), v0, v1, z0, z1, color, faces, collide)


def opening(c, kind):
    return (c, HW, HS, HS + HH) if kind == 't' else (c, SW, SS, SS + SH)


def window(g, ax, spec, d0, d1, out):
    """One window of the table above in a wall (centre already in wall coordinates)."""
    c, kind, style = spec
    cc, w, zs, zh = opening(c, kind)
    h = zh - zs
    do, di = (d1, d0) if out > 0 else (d0, d1)
    win(g, ax, c, w, zs, h, d0, d1, out, TRIM, cross=(style in "gm" and kind == 't'), sill=(kind == 't'),
        glass=GLASS if style == "g" else None)
    if style in "bv":                                             # boards nailed across the outside
        a, b = sorted((do, do + out * .04))
        if style == "v":
            for k in range(3):
                K.boxu(g, ax, c - w / 2 - .02 + k * (w + .04) / 3, c - w / 2 - .02 + (k + 1) * (w + .04) / 3 - .03, a, b, zs - .02, zs + h + .02, BOARD)
        else:
            for k, z in enumerate((zs + .2, zs + h / 2, zs + h - .25)):
                K.boxu(g, ax, c - w / 2 - .08, c + w / 2 + .08, a - out * .0, b, z - .08, z + .08, BOARD)
            K.beam(g, _pt(ax, c - w / 2, do + out * .06, zs), _pt(ax, c + w / 2, do + out * .06, zs + h), .12, .03, BOARD,
                   up=(0, 1, 0) if ax == "x" else (1, 0, 0))


def _pt(ax, u, d, z):
    return (u, d, z) if ax == "x" else (d, u, z)


def shell():
    box("body", -.04, L + .04, -.04, W + .04, 0, ZF, CONC, {"+z": FLOOR}, collide=True)
    box("roof", ET, L - ET, ET, W - ET, ZC, ZW, INNER, collide=True)
    face_out = {"-y": PLAST, "+y": PLAST_IN, "-x": PLAST, "+x": PLAST}
    # rear (y 0..0.3): windows + the rear door of the hall
    rear = [opening(X(u), k) for u, k, s in REAR_WIN] + [(X(20.0), DW, ZF, ZF + DH)]
    wall("body", "x", 0, L, 0, ET, ZF, ZW, rear, BRICK, face_out)
    for (u, k, s) in REAR_WIN:
        window("body", "x", (X(u), k, s), 0, ET, -1)
    door("body", "x", X(20.0), DW, ZF, ZF + DH, 0, ET, -1, TRIM, DOOR, ajar=70, hinge_left=True)
    leaf("body", "x", X(20.0) + DW / 2 - .03, ET / 2, DW / 2 - .05, 40, 1, ZF + .02, ZF + DH - .02, DOOR, sgn=-1)
    # front: windows + the main entrance
    front = [opening(X(u), k) for u, k, s in FRONT_WIN] + [(X(20.0), DW, ZF, ZF + DH)]
    wall("front", "x", 0, L, W - ET, W, ZF, ZW, front, BRICK, {"+y": PLAST, "-y": PLAST_IN, "-x": PLAST, "+x": PLAST})
    for (u, k, s) in FRONT_WIN:
        window("front", "x", (X(u), k, s), W - ET, W, 1)
    door("front", "x", X(20.0), DW, ZF, ZF + DH, W - ET, W, 1, TRIM, DOOR, ajar=75, hinge_left=True)
    leaf("front", "x", X(20.0) + DW / 2 - .03, W - ET / 2, DW / 2 - .05, 55, -1, ZF + .02, ZF + DH - .02, DOOR, sgn=-1)
    # west end (x = L): window into the day room, door with a canopy into the store; east end (x 0..0.3): door to the side porch
    wall("body", "y", ET, W - ET, L - ET, L, ZF, ZW, [(4.5, HW, HS, HS + HH), (10.2, 1.3, ZF, ZF + DH)], BRICK,
         {"+x": PLAST, "-x": PLAST_IN, "+y": PLAST, "-y": PLAST})
    window("body", "y", (4.5, 't', 'g'), L - ET, L, 1)
    door("body", "y", 10.2, 1.3, ZF, ZF + DH, L - ET, L, 1, TRIM, DOOR, ajar=65, hinge_left=False)
    wall("body", "y", ET, W - ET, 0, ET, ZF, ZW, [(10.2, 1.3, ZF, ZF + DH)], BRICK, {"-x": PLAST, "+x": PLAST_IN, "+y": PLAST, "-y": PLAST})
    door("body", "y", 10.2, 1.3, ZF, ZF + DH, 0, ET, -1, TRIM, DOOR, ajar=80)


def partitions():
    def vwall(u, v0, v1):
        wall("body", "y", v0, v1, X(u) - IT / 2, X(u) + IT / 2, ZF, ZC, [], PLAST_IN)

    def hwall(v, u0, u1, door_us):
        wall("body", "x", X(u1), X(u0), v - IT / 2, v + IT / 2, ZF, ZC, [(X(u), IW, ZF, ZF + IH) for u in door_us], PLAST_IN)
    for u in (7.075, 17.675, 22.325, 33.075):
        vwall(u, ET, 5.6)
        vwall(u, 7.4, W - ET)
    hwall(5.675, ET, 17.6, (3.65, 12.4)); hwall(5.675, 22.4, L - ET, (27.7, 36.4))
    hwall(7.325, ET, 17.6, (3.65, 12.4)); hwall(7.325, 22.4, L - ET, (27.7, 36.4))
    for u, ang in ((3.65, 70), (12.4, 0), (27.7, 60), (36.4, 85)):
        if ang:
            door("body", "x", X(u), IW, ZF, ZF + IH, 5.675 - IT / 2, 5.675 + IT / 2, 1, TRIM, DOOR, ajar=ang, exterior=False)
    for u, ang in ((3.65, 0), (12.4, 75), (27.7, 0), (36.4, 55)):
        if ang:
            door("body", "x", X(u), IW, ZF, ZF + IH, 7.325 - IT / 2, 7.325 + IT / 2, -1, TRIM, DOOR, ajar=ang, exterior=False, hinge_left=False)


def roof():
    zt = lambda y: ZW + .10 + min(y, W - y) * TAN
    ze, zr = zt(-ROVER), zt(W / 2)
    for sgn in (1, -1):
        f = (lambda y: y) if sgn > 0 else (lambda y: W - y)
        pts = [(f(-ROVER), ze), (f(W / 2), zr), (f(W / 2), zr - .12), (f(-ROVER), ze - .12)]
        prism_x("roof", pts, -GOVER, L + GOVER, ROOF, collide=True)
    box("roof", -GOVER - .05, L + GOVER + .05, W / 2 - .22, W / 2 + .22, zr - .12, zr + .07, ROOF)
    for x0, x1 in ((0, ET), (L - ET, L)):
        prism_x("roof", [(0, ZW), (W, ZW), (W / 2, zr - .13)], x0, x1, PLAST, collide=True)
    for x0 in (-.01, L):
        box("roof", x0, x0 + .03, W / 2 - .45, W / 2 + .45, ZW + .75, ZW + 1.75, INTERIOR)
        box("roof", x0 - .02, x0 + .05, W / 2 - .55, W / 2 - .45, ZW + .7, ZW + 1.8, TRIM)
        box("roof", x0 - .02, x0 + .05, W / 2 + .45, W / 2 + .55, ZW + .7, ZW + 1.8, TRIM)
        box("roof", x0 - .02, x0 + .05, W / 2 - .55, W / 2 + .55, ZW + 1.75, ZW + 1.85, TRIM)
        box("roof", x0 - .02, x0 + .05, W / 2 - .55, W / 2 + .55, ZW + .62, ZW + .7, TRIM)
    for x in (-GOVER - .03, L + GOVER + .03):
        for sgn in (1, -1):
            a = (x, -ROVER if sgn > 0 else W + ROVER, ze - .06)
            K.GROUPS.setdefault("roof", []).append(C.beam("barge", a, (x, W / 2, zr - .04), .2, .04, TRIM, up=(1, 0, 0)))
    # gutters on both eaves and downpipes at the corners
    for y, s in ((-ROVER, -1), (W + ROVER, 1)):
        box("roof", -.3, L + .3, y - .06 if s < 0 else y - .1, y + .1 if s < 0 else y + .06, ze - .24, ze - .12, METAL_D)
    for x in (.8, L - .8):
        for y, s in ((-ROVER + .03, -1), (W + ROVER - .03, 1)):
            pipe("body", [(x, y, ze - .2), (x, y, 2.55), (x, y - s * (ROVER - .13) * 1.0, 2.25), (x, y - s * (ROVER - .13), .45), (x, y - s * (ROVER - .2), .2)], .045, METAL_D)
    # four chimneys, one per bunk room, standing on the slopes beside the ridge
    for x in (8.8, 31.0):
        for y in (4.2, 8.8):
            zs = zt(y)
            box("roof", x - .33, x + .33, y - .33, y + .33, zs - .6, zr + .55, BRICK, collide=True)
            box("roof", x - .42, x + .42, y - .42, y + .42, zr + .55, zr + .66, CONC)
            box("roof", x - .2, x + .2, y - .2, y + .2, zr + .66, zr + .68, INTERIOR)


def porches():
    # main entrance: landing, step, canopy on two small posts
    for yw, hw, dep, canopy_w in ((W, 1.8, 1.5, 4.0), (0.0, 1.5, 1.2, 3.0)):
        s = 1 if yw > 0 else -1
        y0, y1 = sorted((yw, yw + s * dep))
        g = "front" if s > 0 else "body"
        box("body", X(20.0) - hw, X(20.0) + hw, y0, y1, 0, ZF, CONC, {"+z": FLOOR}, collide=True)
        ys0, ys1 = sorted((yw + s * dep, yw + s * (dep + .5)))
        box("body", X(20.0) - hw + .4, X(20.0) + hw - .4, ys0, ys1, 0, ZF - .18, CONC, collide=True)
        z0, z1 = ZF + 2.9, ZF + 2.55
        yo = yw + s * (dep + .1)
        pts = [(yw, z0), (yo, z1), (yo, z1 - .08), (yw, z0 - .08)]
        prism_x("proof", pts, X(20.0) - canopy_w / 2, X(20.0) + canopy_w / 2, ROOF, collide=True)
        for sx in (-1, 1):
            yp = yw + s * (dep - .1)
            box(g, X(20.0) + sx * (canopy_w / 2 - .12) - .05, X(20.0) + sx * (canopy_w / 2 - .12) + .05, yp - .05, yp + .05, ZF, z1 - .05, TRIM, collide=True)
    # west end door canopy (small, on brackets) and step
    box("body", L, L + .9, 9.4, 11.0, 0, ZF - .18, CONC, collide=True)
    bm_pts = [(L, 9.3), (L + 1.0, 9.3), (L + 1.0, 11.1), (L, 11.1)]
    K.prism_z("proof", bm_pts, ZF + 2.65, ZF + 2.72, ROOF)
    for y in (9.35, 11.05):
        K.beam("proof", (L + .03, y, ZF + 2.2), (L + .95, y, ZF + 2.63), .06, .05, TRIM, up=(0, 1, 0))
    # east covered side porch: slab, two posts, lean-to roof, a step down at the end
    box("body", -2.2, 0, 8.3, 11.7, 0, ZF, CONC, {"+z": FLOOR}, collide=True)
    box("body", -2.7, -2.2, 9.0, 11.0, 0, ZF - .18, CONC, collide=True)
    for y in (8.45, 11.55):
        box("front", -2.15, -2.05, y - .06, y + .06, ZF, ZF + 2.4, TRIM, collide=True)
    box("proof", -2.3, 0, 8.2, 11.8, ZF + 2.4, ZF + 2.48, ROOF, collide=True)
    box("front", -2.25, 0, 8.2, 8.3, ZF + 2.3, ZF + 2.4, TRIM)
    box("front", -2.25, 0, 11.7, 11.8, ZF + 2.3, ZF + 2.4, TRIM)


def furniture():
    def bunk(xc, yw, d, k):
        ya, yb = sorted((yw, yw + d * 2.0))
        box("body", xc - .45, xc + .45, min(yw, yw + d * .05), max(yw, yw + d * .05), ZF, ZF + 1.75, TRIM)
        for zb in (.35, 1.15):
            box("body", xc - .45, xc + .45, ya, yb, ZF + zb, ZF + zb + .1, TRIM, {"+z": BLANKET[(k + int(zb * 3)) % 4]})
        col(xc - .45, xc + .45, ya, yb, ZF, ZF + 1.75)
    for r, (us, rear) in enumerate(((BUNK_U["A"], True), (BUNK_U["A"], False), (BUNK_U["B"], True), (BUNK_U["B"], False))):
        for k, u in enumerate(us):
            if rear:
                bunk(X(u), ET, 1, k + r)
                bunk(X(u), 5.6, -1, k + r + 1)
            else:
                bunk(X(u), W - ET, -1, k + r)
                bunk(X(u), 7.4, 1, k + r + 1)
    # stoves under the chimneys' rooms: a small iron stove in the aisle of each bunk room, pipe to the ceiling
    for u in (7.6, 32.6):
        for v in (3.0 + .0, 10.0):
            ub("body", u - .3, u + .3, v - .3, v + .3, ZF, ZF + .8, METAL_D, collide=True)
            drum("body", (X(u), v, ZF + .8), (X(u), v, ZC), .055, METAL_D)
    # day room R1: two tables with benches; store R5: floor hatch and shelf; washroom R4: stalls and a trough; boiler R8
    for v in (2.0, 4.2):
        ub("body", 2.2, 4.4, v - .4, v + .4, ZF + .72, ZF + .78, TRIM, collide=True)
        ub("body", 2.3, 2.36, v - .35, v + .35, ZF, ZF + .72, TRIM)
        ub("body", 4.24, 4.3, v - .35, v + .35, ZF, ZF + .72, TRIM)
    ub("body", 2.0, 2.4, 1.0, 5.2, ZF, ZF + .42, TRIM)
    ub("body", 4.2, 4.6, 1.0, 5.2, ZF, ZF + .42, TRIM)
    ub("body", 2.5, 4.0, 9.0, 10.2, ZF, ZF + .03, METAL_D)
    ub("body", 2.0, 3.0, 8.0, 9.0, ZF, ZF + .6, TRIM, collide=True)
    for k, vc in enumerate((1.1, 2.7, 4.3)):
        ub("body", 37.6, 39.7, vc + .8 - .025, vc + .8 + .025, ZF, ZF + 1.6, TRIM, collide=True)   # stall dividers
        ub("body", 39.0, 39.6, vc - .3, vc + .3, ZF, ZF + .4, CONC)                                # pans
    ub("body", 33.3, 33.8, .4, 5.4, ZF, ZF + .9, CONC, collide=True)                         # trough
    ub("body", 36.0, 38.0, 8.0, 9.4, ZF, ZF + 1.5, METAL_D, collide=True)                    # boiler
    drum("body", (X(37.0), 8.7, ZF + 1.5), (X(37.0), 8.7, ZC), .1, METAL_D)
    ub("body", 33.5, 35.0, 11.2, 12.6, ZF, ZF + .5, BOARD, collide=True)                     # coal bin
    # the hall: a bench and a notice board without text
    ub("body", 17.9, 18.3, 9.0, 11.6, ZF + .4, ZF + .46, TRIM, collide=True)
    ub("body", 17.9, 18.3, 9.1, 9.2, ZF, ZF + .4, TRIM)
    ub("body", 17.9, 18.3, 11.4, 11.5, ZF, ZF + .4, TRIM)


DECALS = {
    "rust_r": (320, 384, roof_rust((120, 78, 56))), "rust_r2": (320, 384, roof_rust((132, 90, 66))),
    "sheet_rust": (192, 384, sheet((108, 88, 78))), "sheet_new": (192, 384, sheet((116, 124, 128))),
}


def damage(p):
    """Five clusters where the plaster is gone to brick (ragged decals), clean render between them."""
    def rear(name, x0, x1, z0, z1, **kw):
        p.wall(name, "-y", 0.0, x0, x1, z0, z1, **kw)

    def front(name, x0, x1, z0, z1, **kw):
        p.wall(name, "+y", W, x0, x1, z0, z1, **kw)

    def west(name, y0, y1, z0, z1, **kw):                # x = L
        p.wall(name, "+x", L, y0, y1, z0, z1, **kw)

    def east(name, y0, y1, z0, z1, **kw):                # x = 0
        p.wall(name, "-x", 0.0, y0, y1, z0, z1, **kw)

    foot, top = ZF + .004, ZW - .004

    # 1. the rear-west corner, both walls
    rear("base_brick", 37.45, 39.98, foot, 1.55, check=False)
    rear("blob_brick", 37.6, 39.1, .95, 2.5)
    p.crack("crack_a", "-y", 0.0, 37.38, 2.78, 1.6, .7, check=False)     # the eave gutter blocks the rays up there
    west("base_brick", .02, 3.7, foot, 1.5)
    west("blob_brick", .02, 1.8, .85, 2.7)
    west("top_brick", .02, 2.6, 2.65, top)
    p.wall("moss", "+x", L + .04, .1, 3.8, .005, ZF - .004)

    # 2. front, between the day-room side windows and the entrance canopy
    front("base_brick", 14.25, 17.85, foot, 1.6)
    front("blob_brick", 15.3, 17.3, .9, 2.8)
    p.crack("crack_b", "+y", W, 14.15, 2.78, 1.5, .7, check=False)
    p.wall("moss", "+y", W + .04, 14.4, 17.9, .005, ZF - .004)

    # 3. front east half: plaster fallen from under the eaves
    front("top_brick", 29.4, 33.15, 2.35, top, check=False)
    front("blob_brick", 31.4, 32.9, 1.5, 2.85)
    front("base_brick", 30.0, 32.6, foot, 1.05)
    p.crack("crack_a", "+y", W, 29.4, 1.22, 1.5, -.8)

    # 4. rear middle: one tall breach between two windows, another high patch past the door
    rear("base_brick", 10.4, 12.9, foot, 1.24)
    rear("blob_brick", 10.55, 12.75, .7, 2.9)
    p.crack("crack_b", "-y", 0.0, 10.34, 2.78, 1.9, .7, check=False)
    rear("top_brick", 21.2, 24.2, 2.55, top, check=False)
    p.wall("moss", "-y", -.04, 9.8, 13.6, .005, ZF - .004)

    # 5. the boiler-room end wall and up into its gable
    east("base_brick", .02, 3.9, foot, 1.55)
    east("blob_brick", 2.0, 4.5, 1.0, 3.4)
    east("blob_brick", 3.0, 4.6, 3.45, 4.95)
    p.crack("crack_a", "-x", 0.0, 4.3, 2.9, 2.4, -1.6)
    p.wall("moss", "-x", -.04, .2, 4.4, .005, ZF - .004)

    # rust only under metal: beside the downpipes
    rear("rust_edge", 39.24, 39.74, .5, 1.9, check=False)
    front("rust_edge", .84, 1.34, .5, 1.9, check=False)

    # roof: rust below the chimneys and at the eaves, replaced sheets, a felt strip
    roof_at = slope(p, W, ZW + .10, TAN)
    roof_at("rust_r", 8.0, 9.6, 1.9, 3.8, -1)
    roof_at("rust_r2", 30.1, 31.9, 1.5, 3.8, 1)
    roof_at("rust_r", 30.2, 31.8, 2.0, 3.8, -1)
    roof_at("rust_r2", 16.5, 19.0, -.4, 2.7, -1)
    roof_at("rust_r", 36.0, 38.4, -.4, 2.4, 1)
    roof_at("sheet_rust", 17.75, 19.0, 2.0, 4.6, -1)
    roof_at("sheet_new", 25.0, 26.25, .6, 3.2, 1)
    roof_at("sheet_rust", 3.0, 4.25, 2.4, 5.0, 1)
    roof_at("sheet_new", 34.0, 35.25, 3.0, 5.6, -1)
    roof_at("felt", 11.0, 16.0, 5.2, 6.0, 1)


def build():
    shell()
    partitions()
    roof()
    porches()
    furniture()
