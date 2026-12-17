"""kit_border_rail_station: small brick-and-plaster station, 22 x 11 m body (long axis X) plus a 4.3 m canopy on the +Y front.

Plan (sheet's floor plan, mirrored into the front-at-+Y frame: the sheet's left is +X): office with counter and two stools in the +X
room; a ticket hall / waiting room in the middle with a bench and a stove; a toilet in the back (-Y) wall; a storage room with shelves
at the -X end. Single storey, 3.0 m eaves, hip roof of dark slates (ridge 5.9 m), one brick chimney, a timber-post canopy with a
glazed roof on the front.
"""
import math

import numpy as np

import build_props_common as C
import kit_decals as DC
from kit_yard_common import Kit, loft, seg_box, slab
from kit_yard_skins import hip_uv, plan_uv, wall_uv
import bmesh
from build_ak import obj, skin as _skin  # noqa: F401
from mathutils import Vector

BRK, PLS, SLT, GLZ, WDD, WDL, DOOR, CONC, FLR = (9, 6), (10, 6), (7, 6), (14, 6), (4, 6), (4, 7), (6, 8), (8, 8), (8, 7)
SKIN_OF = {BRK: "tex_ky_brick", PLS: "tex_ky_plaster", SLT: "tex_ky_slate", GLZ: "tex_ky_glaze", WDD: "tex_ky_wood_dark",
           WDL: "tex_ky_wood", DOOR: "tex_ky_door_grey", CONC: "tex_ky_conc", FLR: "tex_ky_floor"}
UV_RULES = {"tex_ky_brick": wall_uv, "tex_ky_plaster": lambda p, n: (wall_uv(p, n)[0], p.z - 0.85) if abs(n.z) < .7 else (p.x, p.y),
            "tex_ky_slate": hip_uv, "tex_ky_floor": plan_uv}
STEEL_D = C.STEEL_D

W, D, CD = 22.0, 11.0, 4.3         # body length, body depth, canopy depth
FZ, ZW, ZBR = 0.15, 3.0, 0.85      # floor top, wall top, top of the brick band
RUN = 5.5                          # half depth = hip run
RISE = 2.9
S = RISE / RUN
ZE = ZW - 0.5 * S                  # roof edge height at the 0.5 m overhang
ZR = ZW + RISE


def ajar(k, name, hinge, direction, length, z1=2.3, color=WDL, t=.05, group="main"):
    """A door leaf standing open at `direction` (unit plan vector) from its hinge."""
    h = (hinge[0], hinge[1])
    e = (h[0] + direction[0] * length, h[1] + direction[1] * length)
    k.put(seg_box(name, h, e, t, FZ + .02, z1, color), group)


def rot(d, a):
    return (d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a))


def frame(k, axis, s0, s1, zs, zt_, c0, c1, window, group="main", color=WDD):
    """Timber frame of an opening (jambs, head; windows get a concrete sill, a mullion and a transom)."""
    e = .035
    if axis == "x":
        k.box(s0, s0 + .09, c0 - e, c1 + e, zs, zt_, color, group)
        k.box(s1 - .09, s1, c0 - e, c1 + e, zs, zt_, color, group)
        k.box(s0, s1, c0 - e, c1 + e, zt_ - .1, zt_, color, group)
        if window:
            k.box(s0 - .06, s1 + .06, c0 - .09 if c0 < 5 else c0 - e, c1 + e if c0 < 5 else c1 + .09, zs - .06, zs, C.CONCRETE_L, group)
            k.box((s0 + s1) / 2 - .03, (s0 + s1) / 2 + .03, c0 - .01, c1 + .01, zs, zt_, color, group)
            k.box(s0, s1, c0 - .01, c1 + .01, (zs + zt_) / 2 + .1, (zs + zt_) / 2 + .15, color, group)
    else:
        k.box(c0 - e, c1 + e, s0, s0 + .09, zs, zt_, color, group)
        k.box(c0 - e, c1 + e, s1 - .09, s1, zs, zt_, color, group)
        k.box(c0 - e, c1 + e, s0, s1, zt_ - .1, zt_, color, group)
        if window:
            west = c0 < 5
            k.box(c0 - .09 if west else c0 - e, c1 + e if west else c1 + .09, s0 - .06, s1 + .06, zs - .06, zs, C.CONCRETE_L, group)
            k.box(c0 - .01, c1 + .01, (s0 + s1) / 2 - .03, (s0 + s1) / 2 + .03, zs, zt_, color, group)
            k.box(c0 - .01, c1 + .01, s0, s1, (zs + zt_) / 2 + .1, (zs + zt_) / 2 + .15, color, group)


def outer(k, axis, a0, a1, c0, c1, ops, group="main"):
    """An outer wall: a red brick band (z 0..ZBR), cream plaster above, openings cut through; collision for the full height."""
    for b in C_wall(axis, a0, a1, c0, c1, 0, ZBR, ops):
        k.box(*b, BRK, group)
    for b in C_wall(axis, a0, a1, c0, c1, ZBR, ZW, ops):
        k.box(*b, PLS, group)
    for b in C_wall(axis, a0, a1, c0, c1, 0, ZW, ops):
        k.cbox(*b)


def C_wall(*a):
    from kit_yard_common import wall_boxes
    return wall_boxes(*a)


def part(k, axis, a0, a1, c0, c1, ops):
    """An interior partition (plaster, full height)."""
    k.wall(axis, a0, a1, c0, c1, 0, ZW, PLS, ops)


def hip_roof(k):
    E = [Vector(p) for p in ((-.5, -.5, ZE), (W + .5, -.5, ZE), (W + .5, D + .5, ZE), (-.5, D + .5, ZE))]
    R = [Vector((RUN, RUN, ZR)), Vector((W - RUN, RUN, ZR))]
    top = E + R

    def build(thick):
        bm = bmesh.new()
        T = [bm.verts.new(p) for p in top]
        B = [bm.verts.new(p - Vector((0, 0, thick))) for p in top]
        # indices: 0..3 eave corners (back-W, back-E, front-E, front-W), 4 ridge W, 5 ridge E
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5)):
            bm.faces.new([T[i] for i in f])
            bm.faces.new([B[i] for i in reversed(f)])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((T[j], T[i], B[i], B[j]))
        return bm
    k.put(obj("roof", build(.14), SLT), "roof")
    k.cobj(obj("roof_c", build(.2), C.BLACK))
    cap = .035
    k.beam((RUN, RUN, ZR + cap), (W - RUN, RUN, ZR + cap), .2, .09, STEEL_D, up=(0, 0, 1), group="roof")
    for p, q in ((E[0], R[0]), (E[3], R[0]), (E[1], R[1]), (E[2], R[1])):
        a = Vector((q.x, q.y, q.z + cap + .02))
        b = Vector((p.x, p.y, p.z + cap + .02))
        k.beam(tuple(a), tuple(b), .17, .08, STEEL_D, up=(0, 0, 1), group="roof")


def build(k: Kit):
    # ------------------------------------------------ floor, canopy slab
    k.box(0, W, 0, D, 0, FZ, FLR)
    k.cbox(0, W, 0, D, 0, FZ)
    k.box(-.1, W + .1, D, D + CD, 0, FZ, FLR)
    k.cbox(-.1, W + .1, D, D + CD, 0, FZ)
    k.box(-.1, W + .1, D + CD, D + CD + .3, 0, .08, CONC)

    # ------------------------------------------------ outer walls
    front = [(2.4, 3.6, FZ, 2.35), (6.8, 8.2, 1.0, 2.3), (10.65, 12.65, FZ, 2.35), (14.3, 15.6, 1.0, 2.3), (18.2, 19.5, 1.0, 2.3)]
    back = [(3.6, 4.8, 1.0, 2.2), (6.05, 6.95, 1.3, 2.1), (8.1, 9.3, 1.0, 2.2), (13.0, 14.2, FZ, 2.35)]
    west = [(4.2, 5.6, 1.0, 2.2), (9.1, 10.3, FZ, 2.35)]
    east = [(4.7, 6.2, 1.0, 2.2), (9.1, 10.3, FZ, 2.35)]
    outer(k, "x", 0, W, D - .3, D, front, "front")
    outer(k, "x", 0, W, 0, .3, back)
    outer(k, "y", .3, D - .3, 0, .3, west)
    outer(k, "y", .3, D - .3, W - .3, W, east)
    # the corner blocks the end walls leave out (the end walls run between the front and back walls)
    for (s0, s1, zs, zt_) in front:
        frame(k, "x", s0, s1, zs, zt_, D - .3, D, zs > FZ, "front")
    for (s0, s1, zs, zt_) in back:
        frame(k, "x", s0, s1, zs, zt_, 0, .3, zs > FZ)
    for (s0, s1, zs, zt_) in west:
        frame(k, "y", s0, s1, zs, zt_, 0, .3, zs > FZ)
    for (s0, s1, zs, zt_) in east:
        frame(k, "y", s0, s1, zs, zt_, W - .3, W, zs > FZ)
    a = math.radians
    # doors standing open, swung into the rooms
    ajar(k, "dl_f1", (10.7, D - .35), rot((1, 0), a(-72)), 1.0, group="front")
    ajar(k, "dl_f2", (12.6, D - .35), rot((-1, 0), a(72)), 1.0, group="front")
    ajar(k, "dl_f3", (2.45, D - .35), rot((1, 0), a(-50)), 1.1, color=DOOR, group="front")
    ajar(k, "dl_b", (13.05, .35), rot((1, 0), a(62)), 1.1, color=DOOR)
    ajar(k, "dl_w", (.35, 9.15), rot((0, 1), a(-48)), 1.1, color=DOOR)
    ajar(k, "dl_e", (W - .35, 9.15), rot((0, 1), a(48)), 1.1)
    # boards over the hall window on the back wall, a shutter beside the front window
    for z in (1.2, 1.5, 1.8):
        k.box(8.05, 9.35, -.05, 0.0, z, z + .1, C.WOOD_D)
    k.box(13.45, 14.25, D, D + .05, 1.0, 2.3, WDL, "front")
    k.box(13.45, 14.25, D + .05, D + .07, 1.2, 1.3, WDD, "front")
    # wall lamp between the windows and a drain pipe at each front corner
    k.box(11.9, 12.0, D + .0, D + .35, 2.55, 2.6, STEEL_D, "front")
    k.drum((11.95, D + .3, 2.3), (11.95, D + .3, 2.5), .12, C.METAL_D, 6, "front")

    # ------------------------------------------------ partitions
    part(k, "y", .3, D - .3, 5.35, 5.53, [(7.4, 8.6, FZ, 2.3)])                      # storage | hall
    part(k, "y", .3, 4.7, 7.35, 7.53, [])                                                # toilet, hall side
    part(k, "x", 5.53, 7.35, 4.7, 4.88, [(5.9, 6.9, FZ, 2.2)])                            # toilet front, with its door
    part(k, "y", .3, D - .3, 16.4, 16.58, [(2.7, 3.9, FZ, 2.3), (6.3, 8.3, 1.0, 2.0)])  # hall | office, a door and the ticket window
    frame(k, "y", 7.4, 8.6, FZ, 2.3, 5.35, 5.53, False)
    frame(k, "x", 5.9, 6.9, FZ, 2.2, 4.7, 4.88, False)
    frame(k, "y", 2.7, 3.9, FZ, 2.3, 16.4, 16.58, False)
    frame(k, "y", 6.3, 8.3, 1.0, 2.0, 16.4, 16.58, True)
    ajar(k, "dl_p1", (5.45, 7.45), rot((0, 1), a(40)), 1.1)
    ajar(k, "dl_wc", (5.95, 4.79), rot((1, 0), a(-65)), .95)
    ajar(k, "dl_p3", (16.5, 2.75), rot((0, 1), a(-62)), 1.1)

    # ------------------------------------------------ ceiling, roof, chimney, gutters
    k.box(.3, W - .3, .3, D - .3, ZW, ZW + .15, PLS, "roof")                 # inset: at the edges it poked through the roof
    k.cbox(0, W, 0, D, ZW, ZW + .15)
    hip_roof(k)
    cx, cy = 15.2, 2.2
    k.box(cx - .32, cx + .32, cy - .32, cy + .32, 3.7, 6.2, BRK, "roof")
    k.box(cx - .42, cx + .42, cy - .42, cy + .42, 6.2, 6.32, CONC, "roof")
    k.box(cx - .12, cx + .12, cy - .12, cy + .12, 6.32, 6.4, C.BLACK, "roof")
    k.box(cx - .6, cx + .6, cy - .5, cy + .5, 4.0, 4.18, STEEL_D, "roof")                # lead flashing
    k.cbox(cx - .32, cx + .32, cy - .32, cy + .32, 3.7, 6.2)
    for y, sgn in ((-.5, -1), (D + .5, 1)):                                              # gutters (long sides)
        k.box(-.55, W + .55, y - .06 + sgn * .04, y + .06 + sgn * .04, ZE - .12, ZE, STEEL_D, "roof")
    for x, sgn in ((-.5, -1), (W + .5, 1)):
        k.box(x - .06 + sgn * .04, x + .06 + sgn * .04, -.5, D + .5, ZE - .12, ZE, STEEL_D, "roof")
    for x, y in ((-.55, -.55), (W + .55, -.55), (-.55, D + .55), (W + .55, D + .55)):
        k.drum((x, y, .1), (x, y, ZE - .1), .055, STEEL_D, 6, "roof")

    # ------------------------------------------------ canopy on timber posts, glazed roof
    ya, yb = D, D + CD
    zc = lambda y: 2.75 - 0.109 * (y - D)
    for x in (.7, 5.7, 16.4, 21.3):
        k.box(x - .17, x + .17, D + 3.3, D + 3.3 + .34, 0, .25, CONC)
        k.box(x - .08, x + .08, D + 3.42, D + 3.58, .25, 2.2, WDD)
        k.cbox(x - .08, x + .08, D + 3.42, D + 3.58, FZ, 2.2)
    k.box(.3, W - .3, D + 3.42, D + 3.58, 2.05, 2.25, WDD, "roof")                       # beam over the posts
    for x in (.7, 5.7, 16.4, 21.3):
        for s in (-1, 1):
            k.beam((x, D + 3.5, 1.65), (x + s * .85, D + 3.5, 2.07), .1, .07, WDD, up=(0, 1, 0), group="roof")
    for i in range(12):                                                                   # rafters
        x = -.1 + i * (W + .2) / 11
        k.beam((x, ya + .05, zc(ya + .05) - .05), (x, yb, zc(yb) - .05), .1, .07, STEEL_D, up=(1, 0, 0), group="roof")
    for i in range(11):                                                                   # glazed panels between the rafters
        x0 = -.1 + i * (W + .2) / 11 + .04
        x1 = -.1 + (i + 1) * (W + .2) / 11 - .04
        k.put(slab(f"gl{i}", x0, x1, ya + .05, zc(ya + .05), yb + .15, zc(yb + .15), .04, GLZ), "roof")
    k.box(-.15, W + .15, yb + .1, yb + .22, zc(yb) - .2, zc(yb) + .02, STEEL_D, "roof")   # canopy gutter / fascia
    k.cobj(slab("can_c", -.15, W + .15, ya, zc(ya), yb + .2, zc(yb + .2), .2, C.BLACK))
    for x in (-.2, W + .2):
        k.drum((x, yb + .15, .1), (x, yb + .15, zc(yb) - .15), .05, STEEL_D, 6, "roof")

    # ------------------------------------------------ furniture
    # waiting hall: two benches and the stove
    for y0, y1, tag in ((1.5, 2.0, "a"), (2.7, 3.2, "b")):
        k.put(seg_box("seat" + tag, (9.9, y0), (13.1, y1), .42, .45, .5, WDL))
        k.put(seg_box("back" + tag, (9.9, y0 + (.2 if tag == "a" else -.2)), (13.1, y1 + (.2 if tag == "a" else -.2)), .05, .6, .95, WDL))
        for x in (10.1, 12.9):
            k.box(x - .03, x + .03, y0 - .03 + (x - 9.9) / 3.2 * (y1 - y0), y0 + .03 + (x - 9.9) / 3.2 * (y1 - y0), FZ, .45, WDD)
    k.cbox(9.8, 13.2, 1.3, 3.4, FZ, .5)
    sx, sy = 15.2, 2.2
    k.drum((sx, sy, FZ), (sx, sy, FZ + .75), .32, C.METAL_D, 8)
    k.drum((sx, sy, FZ + .75), (sx, sy, ZW), .07, C.METAL_D, 6)
    k.box(sx - .25, sx + .25, sy - .4, sy - .3, FZ, FZ + .4, C.BLACK)
    k.cbox(sx - .35, sx + .35, sy - .35, sy + .35, FZ, FZ + .75)
    # office: the counter on the ticket window, two stools
    k.box(16.58, 17.38, 5.9, 10.0, .85, .93, C.WOOD)
    k.box(16.7, 17.3, 5.95, 9.95, FZ, .85, C.WOOD_D)
    k.cbox(16.58, 17.38, 5.9, 10.0, FZ, .93)
    for x, y in ((18.8, 7.3), (19.1, 9.0)):
        k.drum((x, y, FZ), (x, y, .5), .17, C.WOOD_D, 6)
    # toilet
    k.drum((6.45, .75, FZ), (6.45, .75, .5), .2, C.WHITE_D, 6)
    k.box(6.25, 6.65, .35, .55, .5, 1.05, C.WHITE_D)
    k.cbox(6.2, 6.7, .35, 1.0, FZ, .55)
    # storage: a shelf unit on the partition, one on the west wall, crates on the back wall
    for z in (.15, .75, 1.35, 1.95):
        k.box(4.5, 5.33, .9, 6.4, z, z + .05, C.WOOD_D)
    for y in (.9, 3.65, 6.35):
        k.box(4.5, 5.33, y, y + .05, FZ, 2.0, C.WOOD_D)
    k.cbox(4.5, 5.33, .9, 6.4, FZ, 2.0)
    for z in (.15, .75, 1.35, 1.95):
        k.box(.3, 1.1, 6.8, 8.6, z, z + .05, C.WOOD_D)
    for y in (6.8, 8.55):
        k.box(.3, 1.1, y, y + .05, FZ, 2.0, C.WOOD_D)
    k.cbox(.3, 1.1, 6.8, 8.6, FZ, 2.0)
    k.box(.8, 2.1, .35, 1.3, FZ, .95, C.WOOD)
    k.box(2.2, 3.3, .35, 1.3, FZ, .6, C.WOOD_L)
    k.cbox(.8, 3.3, .35, 1.3, FZ, .95)


# ---------------------------------------------------------------- damage decals (kit_decals; Blender world coordinates)
# Walls: front "+y" at D (under the canopy, clear up to z 2.55), back "-y" at 0, west "-x" at 0, east "+x" at W; all clear up
# to z 2.66 (eaves). Brick band up to ZBR, so fallen plaster (s_base) stands on it.
CREAM_LIP = (212, 201, 176)


def _peel(shape, under):
    """DC.peel in concrete, then recoloured: cream lip, and either small station bricks or a tan undercoat in the hole."""
    def draw(c):
        DC.peel(c, shape, False)
        d = c.rgb[..., 0] - c.rgb[..., 2]                      # concrete greys are r-b 14 (7.7 shaded), lip 18, chips 24
        shaded = c.a & np.isclose(d, 7.7)
        hole = (c.a & np.isclose(d, 14)) | shaded
        c.rgb[c.a & (np.isclose(d, 18) | np.isclose(d, 24))] = CREAM_LIP
        if under == "brick":
            bw, bh = 32, 10                                    # about the size of the band's bricks
            row = (c.y // bh).astype(int)
            shade = c.rng.random((31, 37))[row % 31, ((c.x + (row % 2) * 16) // bw).astype(int) % 37]
            face = np.array((148, 82, 60)) + (shade[..., None] - .5) * np.array((56, 34, 26))
            face[(c.y % bh < 2) | ((c.x + (row % 2) * 16) % bw < 2)] = (180, 169, 148)
        else:
            face = np.array((190, 173, 142)) + ((c.noise(22) - .5) * 34)[..., None]
        c.rgb[hole] = face[hole]
        c.rgb[shaded] *= .65
    return draw


def _moss_patch(c):
    DC.stain(c, (102, 112, 66))
    c.put(c.a & (c.noise(9) > .58), (122, 132, 74))
    c.put(c.a & (c.noise(7) > .68), (78, 90, 52))


def _slate_hole(c):
    """A few slipped slates: dark battens in three staggered courses."""
    rh = c.h // 3
    for r, (x0, x1) in enumerate(((.30, .62), (.12, .80), (.40, .94))):
        m = (c.x >= x0 * c.w) & (c.x < x1 * c.w) & (c.y >= r * rh + 2) & (c.y < (r + 1) * rh)
        c.put(m, (52, 44, 38))
        c.put(m & (c.y < r * rh + 9), (32, 28, 26))
        c.put(m & (np.abs(c.y - r * rh - rh * .6) < 3), (100, 78, 56))


DECALS = {
    "s_base": (512, 192, _peel("base", "brick")),
    "s_top": (512, 192, _peel("top", "brick")),
    "s_blob": (320, 192, _peel("blob", "brick")),
    "s_blob2": (320, 192, _peel("blob", "brick")),
    "s_scab": (256, 256, _peel("blob", "undercoat")),
    "s_drips": (320, 256, lambda c: DC.drips(c, ((212, 203, 180), (220, 212, 190), (202, 192, 168)))),
    "s_moss1": (256, 192, _moss_patch),
    "s_moss2": (192, 192, _moss_patch),
    "s_slip": (192, 128, _slate_hole),
}
SIDES = {"front": ("+y", D), "back": ("-y", 0.0), "west": ("-x", 0.0), "east": ("+x", W)}
SLOPES = {  # hip roof faces: (normal, up-slope direction, point at plan distance t up from the eave, a along the eave)
    "front": ((0, S, 1), (0, -1, S), lambda a, t: (a, D + .5 - t, ZE + S * t)),
    "back": ((0, -S, 1), (0, 1, S), lambda a, t: (a, -.5 + t, ZE + S * t)),
    "west": ((-S, 0, 1), (1, 0, S), lambda a, t: (-.5 + t, a, ZE + S * t)),
    "east": ((S, 0, 1), (-1, 0, S), lambda a, t: (W + .5 - t, a, ZE + S * t)),
    "canopy": ((0, .109, 1), (0, -1, .109), lambda a, t: (a, D + CD - t, 2.75 - .109 * (CD - t))),     # t from its outer edge
}


def damage(p):
    def Wd(name, side, a0, a1, z0, z1, **kw):
        p.wall(name, *SIDES[side], a0, a1, z0, z1, **kw)

    def Cr(name, side, a, z, da, dz):
        p.crack(name, *SIDES[side], a, z, da, dz)

    def R(name, side, a, t, w, h, **kw):                        # centre (a, t) on a roof face, w along the eave, h up the slope
        n, v, at = SLOPES[side]
        n, v = Vector(n).normalized(), Vector(v).normalized()
        p.add(Vector(at(a, t)), n, v.cross(n), v, w, h, name, **kw)

    foot, top = FZ + .006, 2.66                                # higher rays clip the roof overhang

    # 1. back-west corner: most of the plaster gone round the corner
    Wd("s_top", "back", .05, 3.3, 1.9, top)
    Wd("s_base", "back", .05, 3.45, ZBR, 1.75)
    Cr("crack_a", "back", 3.55, 2.0, -1.9, .6)
    Wd("moss", "back", .15, 3.4, foot, .68)
    Wd("s_drips", "west", .1, 3.6, 1.7, top)
    Wd("s_blob", "west", .25, 2.4, 1.15, 2.45)
    Wd("s_base", "west", .05, 3.4, ZBR, 1.5, mirror=True)
    Wd("moss", "west", .1, 3.7, foot, .72)

    # 2. back, between the boarded hall window and the back door
    Wd("s_drips", "back", 9.7, 12.8, 1.75, top, mirror=True)
    Wd("s_blob", "back", 9.9, 12.0, 1.3, 2.58, mirror=True)
    Wd("s_scab", "back", 11.6, 12.7, .9, 1.75)
    Cr("crack_b", "back", 12.95, 2.12, -1.5, .48)
    Wd("moss", "back", 9.8, 12.7, foot, .6, mirror=True)

    # 3. back-east corner and the east end behind the side window
    Wd("s_top", "back", 18.6, 21.95, 1.95, top, mirror=True)
    Wd("s_scab", "back", 19.9, 21.6, .9, 2.2)
    Wd("moss", "back", 19.0, 21.85, foot, .55)
    Wd("s_base", "east", .05, 3.9, ZBR, 1.9)
    Wd("s_drips", "east", .3, 4.2, 1.7, top)
    Wd("s_blob2", "east", 1.6, 3.75, 1.2, 2.5)
    Wd("moss", "east", .15, 3.3, foot, .7)

    # 4. east end between the window and the door
    Wd("s_scab", "east", 6.5, 8.5, 1.15, 2.62, mirror=True)
    Wd("s_base", "east", 6.3, 8.9, ZBR, 1.45, mirror=True)
    Cr("crack_a", "east", 6.25, 2.0, 1.6, .6)
    Wd("moss", "east", 6.4, 8.8, foot, .5)

    # 5. front, under the canopy between the two office windows, plus the far left corner
    Wd("s_blob2", "front", 15.75, 17.9, 1.2, 2.5)
    Wd("s_base", "front", 15.75, 18.05, ZBR, 1.4)
    Cr("crack_b", "front", 18.15, 2.12, -1.3, .35)
    Wd("moss", "front", 15.8, 18.1, foot, .55)
    Wd("s_top", "front", .05, 2.3, 1.7, 2.55)
    Wd("moss", "front", .1, 2.3, foot, .5, mirror=True)

    # roof: moss in a few places only, slipped slates beside it, debris on the canopy glass
    for name, side, a, t, w, h in (
            ("s_moss1", "front", 3.6, .8, 2.6, 1.3), ("s_moss2", "front", 5.2, 1.6, 1.3, 1.1), ("s_moss1", "front", 14.0, 3.6, 2.2, 1.5),
            ("s_moss1", "back", 18.8, .9, 2.8, 1.4), ("s_moss2", "back", 17.2, 1.7, 1.2, 1.0), ("s_moss2", "back", 7.6, 3.4, 1.7, 1.4),
            ("s_moss1", "west", 3.0, .9, 2.4, 1.3), ("s_moss2", "east", 7.4, 1.4, 1.8, 1.5),
            ("s_slip", "front", 16.0, 3.0, 1.15, .7), ("s_slip", "back", 9.3, 2.7, 1.05, .65), ("s_slip", "west", 6.8, 2.2, 1.0, .6)):
        R(name, side, a, t, w, h)
    R("moss", "front", 13.0, .42, 3.4, .55)
    for name, a, t, w, h in (("s_moss1", 1.0, .75, 1.7, 1.3), ("s_moss2", 15.1, .65, 1.4, 1.1), ("s_moss2", 21.0, 2.6, 1.5, 1.6)):
        R(name, "canopy", a, t, w, h)
