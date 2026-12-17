"""kit_border_motor_pool: open-fronted steel-frame vehicle shed, 38 x 22 m (long axis X), front (open) side at +Y.

Plan (sheet's floor plan, mirrored into the front-at-+Y frame: the sheet's left is +X): five bays of columns on the back (y = 0.2) and
front (y = 21.8) lines, block lower walls on the back and both ends, corrugated cladding above, rust-red portal frames and a gable
roof of corrugated panels (two holes in the front slope), concrete floor with a 12 m inspection pit along Y at x = 19, a
workbench, a steel counter and a rack along the back wall, a hoist over the pit and an office in the +X rear corner.
"""
import math

import numpy as np
from mathutils import Vector

import build_props_common as C
import kit_decals as DC
from kit_yard_common import Kit, loft, prism_x, seg_box, slab
from kit_yard_skins import plan_uv, roof_uv, wall_uv

# skin trigger cells (palette rows 6+ repeat the base colours)
RED_ST, ROOF, ROOFR, WALL, BLK, FLR, CONC, DOOR = (12, 6), (6, 6), (9, 6), (6, 7), (8, 6), (8, 7), (8, 8), (6, 8)
SKIN_OF = {RED_ST: "tex_ky_steel_red", ROOF: "tex_ky_roof", ROOFR: "tex_ky_roof_rust", WALL: "tex_ky_wall", BLK: "tex_ky_block",
           FLR: "tex_ky_floor", CONC: "tex_ky_conc", DOOR: "tex_ky_door_grey"}
UV_RULES = {"tex_ky_roof": roof_uv, "tex_ky_roof_rust": roof_uv, "tex_ky_wall": wall_uv, "tex_ky_block": wall_uv,
            "tex_ky_floor": plan_uv}
STEEL_D, STEEL_L = C.STEEL_D, C.STEEL_L

W, D = 38.0, 22.0
FZ = 0.15                      # floor top
ZB = 3.0                       # top of the block walls
XS = [0.2 + i * 7.52 for i in range(6)]          # column lines (centres)
FX = [0.12] + XS[1:5] + [37.88]                  # portal frame planes (the end ones stand outside the gable cladding)
PIT = (18.0, 20.0, 5.6, 17.7)                    # x0, x1, y0, y1 of the pit (inside the liner)
PIT_DEPTH = 1.0                                  # below the floor top


def zt(y):
    """Top surface of the roof at depth y (gable ridge along X at y = 11)."""
    return 6.15 + 0.168 * min(y, D - y)


def zr(y):
    """Centre line of a rafter."""
    return zt(y) - 0.32


def frame_opening(k, axis, s0, s1, zs, zt_, c0, c1, window, color=STEEL_D):
    """Steel frame of an opening in a wall: jambs, head, (sill and mullion for windows)."""
    e = 0.03
    if axis == "x":
        k.box(s0, s0 + .08, c0 - e, c1 + e, zs, zt_, color)
        k.box(s1 - .08, s1, c0 - e, c1 + e, zs, zt_, color)
        k.box(s0, s1, c0 - e, c1 + e, zt_ - .08, zt_, color)
        if window:
            k.box(s0 - .05, s1 + .05, c0 - .12, c1 + e, zs - .06, zs, C.CONCRETE_L)
            k.box((s0 + s1) / 2 - .03, (s0 + s1) / 2 + .03, c0 - .01, c1 + .01, zs, zt_, color)
    else:
        k.box(c0 - e, c1 + e, s0, s0 + .08, zs, zt_, color)
        k.box(c0 - e, c1 + e, s1 - .08, s1, zs, zt_, color)
        k.box(c0 - e, c1 + e, s0, s1, zt_ - .08, zt_, color)
        if window:
            k.box(c0 - .12 if c0 < 5 else c0 - e, c1 + e if c0 < 5 else c1 + .12, s0 - .05, s1 + .05, zs - .06, zs, C.CONCRETE_L)
            k.box(c0 - .01, c1 + .01, (s0 + s1) / 2 - .03, (s0 + s1) / 2 + .03, zs, zt_, color)


def build(k: Kit):
    px0, px1, py0, py1 = PIT
    pb = FZ - PIT_DEPTH                      # pit floor top
    # ------------------------------------------------ floor, pit, apron
    for x0, x1, y0, y1 in ((0.3, px0 - .2, 0.3, D), (px1 + .2, W - .3, 0.3, D), (px0 - .2, px1 + .2, 0.3, py0 - .2),
                           (px0 - .2, px1 + .2, py1 + .2, D)):
        k.box(x0, x1, y0, y1, 0, FZ, FLR)
        k.cbox(x0, x1, y0, y1, 0, FZ)
    for x0, x1, y0, y1, z0, z1, c in ((px0 - .2, px0, py0 - .2, py1 + .2, pb - .1, FZ, BLK), (px1, px1 + .2, py0 - .2, py1 + .2, pb - .1, FZ, BLK),
                                      (px0, px1, py0 - .2, py0, pb - .1, FZ, BLK), (px0, px1, py1, py1 + .2, pb - .1, FZ, BLK),
                                      (px0, px1, py0, py1, pb - .1, pb, CONC)):
        k.box(x0, x1, y0, y1, z0, z1, c)
        k.cbox(x0, x1, y0, y1, z0, z1)
    for i in range(5):                                                   # six steps down at the rear end (half the width)
        top = FZ - (i + 1) * PIT_DEPTH / 6
        k.box(px0, px0 + 1.0, py0, py0 + .25 * (i + 1), pb, top, CONC)
        k.cbox(px0, px0 + 1.0, py0, py0 + .25 * (i + 1), pb, top)
    for x0, x1, y0, y1 in ((px0 - .2, px0 + .02, py0 - .2, py1 + .2), (px1 - .02, px1 + .2, py0 - .2, py1 + .2),
                           (px0, px1, py0 - .2, py0 - .02), (px0, px1, py1 + .02, py1 + .2)):    # red edge angles
        k.box(x0, x1, y0, y1, FZ, FZ + .07, RED_ST)
    for gx in (11.6, 26.5):                                              # two floor drains
        k.box(gx - .6, gx + .6, 10.5, 11.7, FZ, FZ + .03, STEEL_D)
        for j in range(4):
            k.box(gx - .5, gx + .5, 10.62 + j * .3, 10.72 + j * .3, FZ + .03, FZ + .045, STEEL_L)
    wedge = loft("apron", [[(1.0, D, 0), (W - 1.0, D, 0), (W - 1.0, D, FZ), (1.0, D, FZ)],
                           [(1.0, D + 1.1, 0), (W - 1.0, D + 1.1, 0), (W - 1.0, D + 1.1, .01), (1.0, D + 1.1, .01)]], FLR)
    k.put(wedge)
    k.cobj(loft("apron_c", [[(1.0, D, 0), (W - 1.0, D, 0), (W - 1.0, D, FZ), (1.0, D, FZ)],
                            [(1.0, D + 1.1, 0), (W - 1.0, D + 1.1, 0), (W - 1.0, D + 1.1, .01), (1.0, D + 1.1, .01)]], C.BLACK))

    # ------------------------------------------------ block walls with openings
    back_ops = [(4.9, 6.1, FZ, 2.4), (16.3, 17.7, 1.0, 2.2), (25.5, 26.9, 1.0, 2.2)]
    west_ops = [(9.5, 10.9, 1.0, 2.2), (16.6, 17.8, FZ, 2.4)]
    east_ops = [(2.8, 4.2, 1.0, 2.2), (16.6, 17.8, FZ, 2.4)]
    k.wall("x", 0, W, 0, .3, 0, ZB, BLK, back_ops)
    k.wall("y", 0, D, 0, .3, 0, ZB, BLK, west_ops)
    k.wall("y", 0, D, W - .3, W, 0, ZB, BLK, east_ops)
    for s0, s1, zs, zt_ in back_ops:
        frame_opening(k, "x", s0, s1, zs, zt_, 0.0, 0.3, zs > FZ)
    for s0, s1, zs, zt_ in west_ops:
        frame_opening(k, "y", s0, s1, zs, zt_, 0.0, 0.3, zs > FZ)
    for s0, s1, zs, zt_ in east_ops:
        frame_opening(k, "y", s0, s1, zs, zt_, W - .3, W, zs > FZ)
    # ajar steel door leaves, swung into the shed
    k.put(seg_box("leaf_b", (4.95, .12), (4.95 + math.cos(math.radians(55)) * 1.1, .12 + math.sin(math.radians(55)) * 1.1), .05, FZ + .02, 2.38, DOOR))
    k.put(seg_box("leaf_w", (.12, 16.65), (.12 + math.cos(math.radians(35)) * 1.1, 16.65 + math.sin(math.radians(35)) * 1.1), .05, FZ + .02, 2.38, DOOR))
    k.put(seg_box("leaf_e", (W - .12, 16.65), (W - .12 - math.cos(math.radians(35)) * 1.1, 16.65 + math.sin(math.radians(35)) * 1.1), .05, FZ + .02, 2.38, DOOR))

    # ------------------------------------------------ corrugated cladding above the blocks, sill beams, girts
    zc = lambda y: zt(y) - 0.21
    k.box(0, W, .10, .22, ZB, zc(.16), WALL)
    k.cbox(0, W, .10, .22, ZB, zc(.16))
    for x0, x1 in ((.18, .28), (W - .28, W - .18)):
        pts = [(.10, ZB), (D - .1, ZB), (D - .1, zc(D - .1)), (11, zc(11)), (.10, zc(.10))]
        k.put(prism_x("gable", x0, x1, pts, WALL))
        k.cobj(prism_x("gable_c", x0, x1, pts, C.BLACK))
    k.box(0, W, 0, .34, ZB, ZB + .14, RED_ST)                                      # sill beams on top of the blocks
    k.box(0, .34, 0, D, ZB, ZB + .14, RED_ST)
    k.box(W - .34, W, 0, D, ZB, ZB + .14, RED_ST)
    k.box(0, W, .22, .34, 4.4, 4.56, RED_ST)                                       # inner girts
    k.box(.28, .40, 0, D, 4.4, 4.56, RED_ST)
    k.box(W - .40, W - .28, 0, D, 4.4, 4.56, RED_ST)
    for xa, xb in ((.45, XS[1] - .2), (XS[4] + .2, W - .45)):                       # X braces on the back wall, end bays
        k.beam((xa, .45, 3.15), (xb, .45, 5.7), .12, .05, RED_ST, up=(0, 1, 0))
        k.beam((xb, .45, 3.15), (xa, .45, 5.7), .12, .05, RED_ST, up=(0, 1, 0))

    # ------------------------------------------------ columns, footings
    for i, x in enumerate(XS):
        for yc, edge in ((.2, False), (D - .2, True)):
            corner = edge and i in (0, 5)
            if not corner:
                k.box(x - .45, x + .45, yc - .45, yc + .45, 0, .3, CONC)
            k.box(x - .2, x + .2, yc - .2, yc + .2, .3 if not corner else 1.3, 5.85, RED_ST)
            k.cbox(x - .2, x + .2, yc - .2, yc + .2, FZ, 5.85)
    for x0, x1 in ((-.7, .9), (W - .9, W + .7)):                                     # big concrete footings at the front corners
        k.box(x0, x1, D - .8, D + .8, 0, 1.3, CONC)
        k.cbox(x0, x1, D - .8, D + .8, 0, 1.3)
    k.box(0, W, D - .38, D - .02, 5.45, 5.8, RED_ST, "front")                       # header beam along the open front
    k.box(-.6, W + .6, D + .6, D + .74, zt(D + .7) - .26, zt(D + .7) - .06, STEEL_D, "roof")     # front fascia and gutter
    k.box(-.6, W + .6, -.74, -.6, zt(-.7) - .26, zt(-.7) - .06, STEEL_D, "roof")
    for x in (-.45, W + .45):
        k.drum((x, -.66, 2.0), (x, -.66, zt(-.7) - .2), .055, STEEL_D, 6, "roof")
        k.drum((x, -.66, 0), (x, -.66, 2.0), .055, STEEL_D, 6, "roof")
        k.drum((x, D + .66, 1.3), (x, D + .66, zt(D + .7) - .2), .055, STEEL_D, 6, "roof")

    # ------------------------------------------------ portal frames
    for fi, x in enumerate(FX):
        for s in (0, 1):
            my = (lambda y: y) if s == 0 else (lambda y: D - y)
            ya, yb = my(-.5), 11.0
            k.beam((x, ya, zr(ya)), (x, yb, zr(yb)), .26, .16, RED_ST, up=(1, 0, 0), group="roof")
            hy = 2.8
            k.beam((x, my(.4), 4.75), (x, my(hy), zr(hy) - .14), .14, .12, RED_ST, up=(1, 0, 0))
        k.box(x - .08, x + .08, .4, D - .4, 5.45, 5.65, RED_ST, "roof")                         # tie
        if fi in (0, 5):                                                                  # gable truss
            for y in (7.3, 14.7):
                k.box(x - .08, x + .08, y - .08, y + .08, ZB + .14, zr(y) - .13, RED_ST)
            k.box(x - .08, x + .08, 10.92, 11.08, 5.65, zr(11) - .13, RED_ST, "roof")
            for y in (7.3, 14.7):
                k.beam((x, y, 5.65), (x, 11, zr(11) - .55), .12, .1, RED_ST, up=(1, 0, 0), group="roof")
    # purlins, panels, ridge
    ys = [-.7 + 2.925 * r for r in range(5)]
    ps = [(y, 0) for y in ys] + [(D - y, 1) for y in ys[:-1]]
    for y, _ in ps:
        k.box(-.5, W + .5, y - .06, y + .06, zt(y) - .19, zt(y) - .06, STEEL_D, "roof")
    xk = [-.6 + 3.92 * c for c in range(11)]
    rusty = {(0, 1, 1), (0, 3, 4), (0, 0, 6), (0, 2, 8), (0, 1, 9), (0, 3, 0), (1, 0, 2), (1, 2, 5), (1, 3, 8), (1, 0, 9), (1, 3, 3),
             (1, 1, 0), (0, 2, 2), (0, 0, 3), (1, 2, 1), (0, 3, 7), (1, 1, 6)}
    holes = {(1, 1, 2), (1, 2, 7)}
    for s in (0, 1):
        for r in range(4):
            for c in range(10):
                if (s, r, c) in holes:
                    continue
                ya, yb = ys[r], ys[r + 1]
                if s:
                    ya, yb = D - ya, D - yb
                k.put(slab(f"p{s}{r}{c}", xk[c] + .01, xk[c + 1] - .01, ya, zt(ya), yb, zt(yb), .06, ROOFR if (s, r, c) in rusty else ROOF), "roof")
    for s, r, c in holes:                                                                # boards across the holes
        ym = D - (ys[r] + ys[r + 1]) / 2
        k.box(xk[c] + .05, xk[c + 1] - .05, ym - .07, ym + .07, zt(ym) - .19, zt(ym) - .06, C.WOOD_D, "roof")
    k.box(-.6, W + .6, 10.65, 11.35, zt(11) - .02, zt(11) + .09, STEEL_D, "roof")
    k.cobj(slab("roof_c0", -.6, W + .6, -.7, zt(-.7), 11, zt(11), .2, C.BLACK))
    k.cobj(slab("roof_c1", -.6, W + .6, D + .7, zt(D + .7), 11, zt(11), .2, C.BLACK))

    # ------------------------------------------------ hoist over the pit
    hx = (px0 + px1) / 2
    k.box(14.6, 23.4, 10.9, 11.1, 5.05, 5.25, STEEL_D, "roof")
    for x in (XS[2], XS[3]):
        k.box(x - .05, x + .05, 10.95, 11.05, 5.25, 5.45, STEEL_D, "roof")
    k.box(hx - .22, hx + .22, 10.85, 11.15, 4.5, 5.05, C.RUST_D, "roof")
    k.drum((hx, 11, 3.25), (hx, 11, 4.5), .025, C.BLACK, 4, "roof")
    k.box(hx - .05, hx + .05, 10.95, 11.05, 3.05, 3.25, STEEL_D, "roof")

    # ------------------------------------------------ furniture along the back wall and the west end
    wx0, wx1 = 23.9, 28.5                                                                # workbench
    k.box(wx0, wx1, .3, 1.3, .9, .98, C.WOOD)
    for x in (wx0 + .05, wx1 - .05):
        for y in (.38, 1.22):
            k.box(x - .04, x + .04, y - .04, y + .04, FZ, .9, STEEL_D)
    k.box(wx0, wx1, .4, 1.2, .4, .45, C.WOOD_D)
    k.box(wx1 - .6, wx1 - .2, .5, .8, .98, 1.12, STEEL_D)                               # vise
    k.cbox(wx0, wx1, .3, 1.3, FZ, .98)
    k.box(16.0, 22.0, .3, 1.15, FZ, 1.0, STEEL_D)                                        # steel counter
    k.box(15.95, 22.05, .3, 1.2, 1.0, 1.06, STEEL_L)
    for x in (17.0, 19.0, 21.0):
        k.box(x - .05, x + .05, 1.15, 1.18, .5, .6, C.BLACK)
    k.cbox(16.0, 22.0, .3, 1.2, FZ, 1.06)
    rx0, rx1 = 9.0, 14.0                                                                 # rack with tyres and red crates
    for x in (rx0, rx1):
        for y in (.4, 1.4):
            k.box(x - .04, x + .04, y - .04, y + .04, FZ, 1.9, STEEL_D)
    for z in (.5, 1.2, 1.9):
        k.box(rx0, rx1, .36, 1.44, z - .03, z, STEEL_D)
    for x in (9.8, 10.7):
        k.drum((x, .6, .5 + .36), (x, .9, .5 + .36), .34, C.RUBBER, 10)
    for x in (11.6, 12.8):
        k.box(x - .5, x + .5, .45, 1.3, .53, 1.1, C.RED)
    k.drum((10.3, .6, 1.2 + .3), (10.3, .85, 1.2 + .3), .27, C.RUBBER, 10)
    k.cbox(rx0, rx1, .36, 1.44, FZ, 1.9)
    k.box(.3, .8, 13.3, 16.2, FZ, .55, C.WOOD)                                           # bench by the west door
    k.cbox(.3, .8, 13.3, 16.2, FZ, .55)
    for x, y in ((2.2, .75), (3.0, .75)):                                                # two oil drums in the back corner
        k.drum((x, y, FZ), (x, y, FZ + .85), .29, C.RED_D if x < 2.5 else C.METAL_D, 8)
    k.cbox(1.9, 3.3, .45, 1.05, FZ, FZ + .85)

    # ------------------------------------------------ office in the +X rear corner
    ox0, oy1 = 29.7, 7.35
    k.wall("y", .3, oy1, ox0, ox0 + .15, FZ, ZB, BLK, [(4.6, 5.8, FZ, 2.4)])
    k.wall("x", ox0 + .15, W - .3, oy1 - .15, oy1, FZ, ZB, BLK, [(32.4, 34.6, 1.0, 2.1)])
    frame_opening(k, "y", 4.6, 5.8, FZ, 2.4, ox0, ox0 + .15, False)
    frame_opening(k, "x", 32.4, 34.6, 1.0, 2.1, oy1 - .15, oy1, True)
    hinge = (ox0 - .02, 4.62)
    k.put(seg_box("leaf_o", hinge, (hinge[0] - math.sin(math.radians(65)) * 1.12, hinge[1] + math.cos(math.radians(65)) * 1.12), .05, FZ + .02, 2.38, DOOR))
    k.box(ox0, W - .3, .3, oy1, ZB - .15, ZB, C.CONCRETE_L, "roof")
    k.cbox(ox0, W - .3, .3, oy1, ZB - .15, ZB)
    k.box(35.0, 37.4, .35, 1.3, .72, .78, C.WOOD)                                         # desk and two pedestals
    for x0, x1 in ((35.0, 35.5), (36.9, 37.4)):
        k.box(x0, x1, .35, 1.3, FZ, .72, C.WOOD_D)
    k.cbox(35.0, 37.4, .35, 1.3, FZ, .78)
    k.box(36.0, 36.5, 1.5, 1.95, FZ, .5, C.WOOD_D)                                        # stool
    k.box(30.0, 30.6, 1.4, 4.0, FZ, 1.9, STEEL_D)                                         # shelf unit against the partition
    k.cbox(30.0, 30.6, 1.4, 4.0, FZ, 1.9)
    k.box(30.1, 30.5, 1.5, 3.9, 1.05, 1.1, C.WOOD_L)
    k.box(37.0, 37.6, 5.2, 6.2, FZ, 1.9, STEEL_D)                                         # locker
    k.cbox(37.0, 37.6, 5.2, 6.2, FZ, 1.9)


# ---------------------------------------------------------------- damage decals (kit_decals; Blender world coordinates)
# Outside: block walls z 0..3 on "-y" 0, "-x" 0, "+x" W; cladding above on "-y" .10, "-x" .18, "+x" W - .18 (gable trusses in
# front of it at y 7.3, 11, 14.7 and z 5.45). Inside (seen through the open front): back wall "+y" .30 blocks, .22 cladding.
RUST = ((142, 90, 60), (112, 70, 50), (164, 112, 78))


def _ribs(c, px):
    c.rgb *= (1 + .11 * np.sin(2 * np.pi * c.x / px))[..., None]


def _fade(c, reach, up):
    """A ragged speckled fringe reaching `reach` pixels (per pixel) from the top (up=False) or bottom edge, ends tapered."""
    bell = np.clip(1 - np.abs(c.x / c.w * 2 - 1) ** 4, 0, 1)
    d = (c.h - c.y if up else c.y) / np.maximum(reach * bell, 1)
    return (d + (c.noise(7, 13) - .5) * 1.1 + (c.noise(3) - .5) * .5 < .85) & (c.x > 3) & (c.x < c.w - 4) & (c.y > 2) & (c.y < c.h - 2)


def _rust_lap(c):
    """Rust bleeding down from a row of screws (the girt line): flat top, ragged runs along the ribs."""
    m = _fade(c, c.h * (.15 + 1.0 * c.noise(34, c.h) * c.noise(90, c.h) + .35 * c.noise(12, c.h)), False)
    c.put(m, RUST[0])
    c.put(m & (c.noise(20, 34) > .6), RUST[1])
    c.put(m & (c.noise(8) > .74), RUST[2])
    _ribs(c, 12)
    c.put((c.y < 11) & (c.x > 14) & (c.x < c.w - 15) & (c.noise(30) > .28), RUST[1])
    for x in np.linspace(24, c.w - 24, 5):
        c.disc(x, 8, 4.0, (72, 58, 50))


def _rust_foot(c):
    """Rust creeping up from the lower edge of the sheets."""
    m = _fade(c, c.h * (.12 + .9 * c.noise(70, c.h) * c.noise(23, c.h) + .2 * c.noise(9, c.h)), True)
    c.put(m, RUST[0])
    c.put(m & (c.noise(30, 20) > .58), RUST[1])
    c.put(m & (c.noise(8) > .74), RUST[2])
    _ribs(c, 12)


def _sheet(base):
    """A replaced sheet of another tone: ribs, screws along top and bottom, a dark gap at the lower edge."""
    def draw(c):
        wob = (c.noise(70) - .5) * 4
        m = (c.x > 4) & (c.x < c.w - 4) & (c.y + wob > 4) & (c.y + wob < c.h - 4)
        c.put(m, base)
        c.put(m & (c.noise(50, 90) > .66), [v - 14 for v in base])
        _ribs(c, 12)
        c.put(m & (c.y + wob > c.h - 11), [v - 45 for v in base])
        for x in np.linspace(16, c.w - 16, 5):
            for y in (13, c.h - 18):
                c.disc(x, y, 3.2, (62, 62, 60))
    return draw


def _chips(c):
    """Broken block faces: a few part-blocks on the block grid with ragged edges and a shadow under the top lip."""
    rough = (c.noise(11) - .5) * 9 + (c.noise(4) - .5) * 4
    x, y = c.x + rough, c.y + rough
    for x0, y0, w in ((30, 24, 66), (99, 24, 34), (64, 55, 72), (139, 55, 30), (172, 86, 56)):
        m = (x > x0) & (x < x0 + w) & (y > y0) & (y < y0 + 28)
        c.put(m, (128, 123, 111))
        c.put(m & (c.noise(8) > .64), (142, 136, 122))
        c.put(m & (y < y0 + 7), (88, 84, 76))
        c.put(m & (y > y0 + 24), (188, 184, 172))


def _step_crack(c):
    """A crack stepping up through the mortar joints of a block wall."""
    pts = [(2, 253), (40, 251), (43, 222), (96, 218), (99, 186), (126, 184), (130, 152), (176, 150), (178, 108), (214, 104),
           (217, 62), (246, 56)]
    pts = [(x + c.rng.uniform(-4, 4), y + c.rng.uniform(-4, 4)) for x, y in pts]
    c.stroke(pts, np.linspace(6.5, 2.0, len(pts)), (98, 92, 82))


def _damp(c):
    """Damp and splashed mud at the foot of the blocks: a low flat tide band, not a heap."""
    bell = np.clip(1 - np.abs(c.x / c.w * 2 - 1) ** 6, 0, 1)
    rise = c.h - c.y
    reach = c.h * (.2 + .2 * c.noise(90, c.h) + .12 * c.noise(18, c.h)) * bell
    m = (rise < reach + (c.noise(5) - .5) * 12) & (bell > .05) & (c.y < c.h - 2)
    c.put(m, (146, 142, 128))
    c.put(m & (rise < reach * .6), (128, 124, 110))
    c.put(m & (c.noise(5) > .74), (156, 152, 140))


def _oil(c):
    DC.stain(c, (112, 107, 95))
    c.put(c.a & (c.noise(40) > .58), (86, 82, 74))


DECALS = {
    "m_rust1": (256, 192, _rust_lap),
    "m_rust2": (192, 192, _rust_lap),
    "m_bloom": (192, 192, lambda c: (DC.stain(c, RUST[0]), c.put(c.a & (c.noise(14) > .6), RUST[1]))),
    "m_rfoot": (512, 128, _rust_foot),
    "m_new": (192, 256, _sheet((126, 138, 138))),
    "m_old": (192, 256, _sheet((136, 92, 66))),
    "m_chips": (256, 128, _chips),
    "m_step": (256, 256, _step_crack),
    "m_damp": (512, 128, _damp),
    "m_oil1": (256, 256, _oil),
    "m_oil2": (192, 192, _oil),
}
SIDES = {"back": ("-y", 0.0), "back_c": ("-y", .10), "west": ("-x", 0.0), "west_c": ("-x", .18), "east": ("+x", W),
         "east_c": ("+x", W - .18), "in": ("+y", .30), "in_c": ("+y", .22)}


def damage(p):
    def Wd(name, side, a0, a1, z0, z1, **kw):
        p.wall(name, *SIDES[side], a0, a1, z0, z1, **kw)

    def roof(name, x0, x1, y0, y1, **kw):                # on one roof sheet; y measured from the nearer eave side
        s = 1 if y0 < 11 else -1
        n, v = Vector((0, -.168 * s, 1)).normalized(), Vector((0, s, .168 * s * s)).normalized()
        ym = (y0 + y1) / 2
        p.add(Vector(((x0 + x1) / 2, ym, zt(ym))), n, v.cross(n), v, x1 - x0, y1 - y0, name, **kw)

    foot, sheet = .006, ZB + .15                         # sheet: the cladding shows from just above the red sill beam

    # 1. back-left corner (x 0..7) wrapping onto the west end
    Wd("m_old", "back_c", 2.3, 3.7, sheet, 5.35)
    Wd("m_rust1", "back_c", .5, 2.2, 3.35, 4.55)
    Wd("m_rfoot", "back_c", .5, 6.2, sheet, 4.15)
    Wd("m_chips", "back", 1.0, 2.9, .95, 1.9)
    Wd("m_damp", "back", .7, 4.7, foot, 1.0)
    Wd("moss", "back", 1.3, 4.4, foot, .55)
    Wd("m_rfoot", "west_c", .7, 6.4, sheet, 4.2, mirror=True)
    Wd("m_rust2", "west_c", 3.1, 5.0, 3.3, 4.55)
    Wd("m_damp", "west", .75, 4.8, foot, .95, mirror=True)

    # 2. back, middle bay: a replaced sheet and a stepped crack under it
    Wd("m_new", "back_c", 17.0, 18.55, sheet, 5.55)
    Wd("m_rfoot", "back_c", 18.4, 22.3, sheet, 3.95, mirror=True)
    Wd("m_step", "back", 18.0, 19.8, .65, 2.45)
    Wd("m_chips", "back", 20.2, 22.0, .2, 1.1, mirror=True)
    Wd("m_damp", "back", 17.6, 22.2, foot, .75)

    # 3. back-right corner (x 31..38) wrapping onto the east end
    Wd("m_rust1", "back_c", 34.1, 36.5, 3.3, 4.55, mirror=True)
    Wd("m_rfoot", "back_c", 31.2, 37.4, sheet, 4.05)
    Wd("m_chips", "back", 35.2, 36.9, 1.7, 2.55)
    Wd("m_damp", "back", 32.6, 37.3, foot, 1.05)
    Wd("moss", "back", 33.6, 37.0, foot, .6)
    Wd("m_old", "east_c", 3.0, 4.45, sheet, 5.35)
    Wd("m_rfoot", "east_c", .7, 6.8, sheet, 4.15)
    Wd("m_step", "east", .5, 2.2, .5, 2.2, mirror=True)
    Wd("m_damp", "east", .75, 5.4, foot, .85)

    # 4. east end near the door
    Wd("m_old", "east_c", 15.2, 16.55, sheet, 5.35, mirror=True)
    Wd("m_rust1", "east_c", 17.0, 19.3, 3.35, 4.55)
    Wd("m_rfoot", "east_c", 14.9, 20.6, sheet, 4.1, mirror=True)
    Wd("m_step", "east", 18.1, 19.7, .45, 2.05)
    Wd("m_chips", "east", 13.2, 15.0, .7, 1.6)
    Wd("m_damp", "east", 12.4, 16.4, foot, .95)
    Wd("moss", "east", 18.2, 21.0, foot, .5)

    # 5. west end near the door and the front footing
    Wd("m_new", "west_c", 12.2, 13.7, sheet, 5.35, mirror=True)
    Wd("m_rfoot", "west_c", 17.4, 21.0, sheet, 3.7)
    Wd("m_step", "west", 12.3, 14.1, .5, 2.3)
    Wd("m_damp", "west", 13.6, 16.4, foot, .9)
    Wd("m_chips", "west", 18.6, 20.6, .35, 1.35, mirror=True)
    p.wall("blob_conc", "-x", -.7, 21.3, 22.7, .1, 1.25)
    p.wall("moss", "+y", D + .8, -.65, .85, foot, .45)

    # inside, seen through the open front: rust behind the rack and by the office, oil on the floor
    Wd("m_rfoot", "in_c", 8.2, 13.6, sheet, 4.35)
    Wd("m_rust2", "in_c", 10.4, 12.2, 3.3, 4.38)
    Wd("m_rust1", "in_c", 24.2, 26.4, 3.3, 4.38)
    Wd("m_old", "in_c", 26.6, 28.0, 4.62, 5.9)
    Wd("m_damp", "in", 6.2, 7.22, FZ + .006, 1.0)
    Wd("m_chips", "in", 23.05, 23.85, .7, 1.35)
    for name, x0, x1, y0, y1, turn in (("m_oil1", 15.0, 17.6, 9.4, 12.2, 0), ("m_oil2", 20.6, 22.0, 12.6, 14.0, 1),
                                       ("m_oil2", 14.6, 15.8, 13.0, 14.2, 2), ("m_oil1", 8.0, 10.2, 15.6, 17.6, 1),
                                       ("m_oil2", 26.6, 28.2, 4.4, 6.0, 3)):
        p.flat(name, x0, x1, y0, y1, FZ, turn=turn)

    # roof: rust spreading onto a few grey sheets beside the rusty ones
    xk = [-.6 + 3.92 * c for c in range(11)]
    for name, c, dx, w, y0, y1 in (("m_bloom", 1, .2, 2.2, -.4, 1.9), ("m_bloom", 7, 1.6, 1.8, 19.9, 22.4),
                                   ("m_bloom", 4, 1.4, 2.0, 2.5, 4.7), ("m_bloom", 5, .15, 1.6, 17.1, 19.4)):
        roof(name, xk[c] + dx, xk[c] + dx + w, y0, y1)
