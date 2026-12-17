"""kit_border_customs_east: the eastern two-storey grey concrete-panel customs block (see tools/build_kit_customs.py).

Plan coordinates as in kit_customs_lib: p along the long axis as the front view shows it (left to right), q from the back
wall to the front wall, 44 x 32 m. 4 m wall panels (eleven along the long sides, eight on the ends) carry one window each,
so every interior wall lands on a panel joint. Ground floor: four cells on the left end, a long north-south corridor, three
offices + WC + stair across the back, a customs hall with a U counter in front. Upper floor designed to match; the roof is
reached by a stair from the front-left upper cell into the glazed watch cabin.
"""
import numpy as np

import kit_decals as DC
from kit_customs_lib import *  # noqa: F401,F403
from kit_customs_lib import Kit
from kit_customs_west import door_frame, part

L, D = 44.0, 32.0
TW = 0.30
F0, CEIL0, F1, ROOFB, ROOFT, PARP, CAPT = 0.15, 3.15, 3.35, 6.35, 6.55, 7.05, 7.2
GREENB = 0.75
CEN = [2.0 + 4 * i for i in range(11)]
RISE = 3.2 / 18

SKIN_OF = {PLASTER: "tex_kc_panel", CONC: "tex_kc_conc_e", BAND: "tex_kc_gband", ROOFM: "tex_kc_roof_e", INT: "tex_kc_inte",
           WOODT: "tex_kc_wood", PLY: "tex_kc_ply", STEELP: "tex_kc_steel", RUSTP: "tex_kc_rust"}

ZB = {"bar0": (1.05, 2.4), "bar1": (4.45, 5.8), "hop1": (4.85, 5.45), "hop0": (1.75, 2.35)}


def band_color(za, zb):
    return BAND if za >= F0 - 1e-3 and zb <= GREENB + 1e-3 else PLASTER


# ---------------------------------------------------------------- openings
def long_ops(side, up):
    out = []
    for i, c in enumerate(CEN):
        if side == "front":
            if not up and i == 5:
                continue                                             # the door panel
            kind = "hop1" if up else "bar0"
        else:
            if not up and i == 2:
                continue                                             # the rear door panel
            kind = "bar1" if up else "bar0"
        out.append((c - .7, c + .7, *ZB[kind], kind[:3]))
    return out


def long_doors(side, up):
    if up:
        return []
    return [(21.0, 23.0, F0, 2.4)] if side == "front" else [(9.2, 10.8, F0, 2.4)]


def end_ops(side, up):
    if side == "left":
        spec = [(6, "hop1"), (14, "bar1"), (22, "hop1"), (30, "bar1")] if up else [(6, "bar0"), (14, "bar0"), (18, "bar0"), (30, "bar0")]
    else:
        spec = ([(22, "bar1"), (26, "bar1"), (30, "bar1"), (14, "hop1"), (6, "hop1")] if up
                else [(22, "bar0"), (26, "bar0"), (30, "bar0"), (2, "hop0")])
    return [(c - .7, c + .7, *ZB[kind], kind[:3]) for c, kind in spec]


def end_doors(side, up):
    if up:
        return []
    return [(1.3, 2.7, F0, 2.4)] if side == "left" else [(13.3, 14.7, F0, 2.4)]


# ---------------------------------------------------------------- envelope
def glaze(k, axis, c0, c1, out, ops, tag):
    """out = -1 when the outside is the c0 face, +1 for c1."""
    cm = (c0 + c1) / 2
    co = c0 if out < 0 else c1
    for a0, a1, zb, zt, kind in ops:
        k.pane(axis, a0, a1, cm, zb, zt, GLASS, tag=tag)
        w = a1 - a0

        def bx(x0, x1, z0, z1, depth=.04, sk=()):
            q0, q1 = (co - depth, co) if out < 0 else (co, co + depth)
            args = (x0, x1, q0, q1) if axis == "p" else (q0, q1, x0, x1)
            wf = ("y+" if out < 0 else "y-") if axis == "p" else ("x+" if out < 0 else "x-")      # face against the wall
            k.box(*args, z0, z1, STEEL_D, tuple(sk) + (wf,), tag)

        if kind == "bar":                                            # two bars and a rail on the outside
            for i in (1, 2):
                a = a0 + w * i / 3
                bx(a - .015, a + .015, zb, zt, sk=("z-", "z+"))
            bx(a0, a1, (zb + zt) / 2 - .015, (zb + zt) / 2 + .015, .03, ("x-", "x+") if axis == "p" else ("y-", "y+"))
        else:                                                        # hopper: frame top and bottom, one mullion
            bx(a0 - .04, a1 + .04, zt, zt + .05, .05)
            bx(a0 - .04, a1 + .04, zb - .05, zb, .05)
            bx(a0 + w / 2 - .02, a0 + w / 2 + .02, zb, zt, .05, ("z-", "z+"))


def envelope(k):
    k.tag = None
    k.both(0, L, 0, D, 0, F0, CONC)                                          # plinth
    for up in (False, True):
        z0, z1 = (F1, ROOFT) if up else (F0, F1)
        for side in ("back", "front"):
            c0, c1 = (0, TW) if side == "back" else (D - TW, D)
            tag = ("frontup" if up else "front") if side == "front" else ("upper" if up else None)
            ops4 = long_ops(side, up)
            ops = [o[:4] for o in ops4] + long_doors(side, up)
            k.wall("p", 0, L, c0, c1, z0, z1, ops, PLASTER, breaks=(GREENB,), colorfn=band_color, tag=tag, skip=("z-",))
            cops = [o[:4] for o in ops4 if o[4] != "bar"] + long_doors(side, up)       # barred windows are solid collision
            k.wall("p", 0, L, c0, c1, z0, z1, cops, PLASTER, vis=False, col=True)
            glaze(k, "p", c0, c1, -1 if side == "back" else 1, ops4, tag)
            for a0, a1, zb, zt in long_doors(side, up):
                door_frame(k, "p", a0, a1, c0, c1, zb, zt, tag)
        for side in ("left", "right"):
            c0, c1 = (0, TW) if side == "left" else (L - TW, L)
            tag = "upper" if up else None
            ops4 = end_ops(side, up)
            ops = [o[:4] for o in ops4] + end_doors(side, up)
            k.wall("q", TW, D - TW, c0, c1, z0, z1, ops, PLASTER, breaks=(GREENB,), colorfn=band_color, tag=tag, skip=("z-",))
            cops = [o[:4] for o in ops4 if o[4] != "bar"] + end_doors(side, up)
            k.wall("q", TW, D - TW, c0, c1, z0, z1, cops, PLASTER, vis=False, col=True)
            glaze(k, "q", c0, c1, -1 if side == "left" else 1, ops4, tag)
            for a0, a1, zb, zt in end_doors(side, up):
                door_frame(k, "q", a0, a1, c0, c1, zb, zt, tag)
    # first-floor slab with the stair well, roof slab with the cabin-stair hole, parapet and cap
    k.tag = "upper"
    k.both(.2, 39.4, .2, D - .2, CEIL0, F1, CONC)
    k.both(39.4, L - .2, 12.0, D - .2, CEIL0, F1, CONC)
    k.tag = "roof"
    HP = (2.6, 5.8, 24.2, 25.3)
    for rect in ((.2, HP[0], .2, D - .2), (HP[1], L - .2, .2, D - .2), (HP[0], HP[1], .2, HP[2]), (HP[0], HP[1], HP[3], D - .2)):
        k.both(*rect, ROOFB, ROOFT, CONC)
    for rect in ((.3, HP[0], .3, D - .3), (HP[1], L - .3, .3, D - .3), (HP[0], HP[1], .3, HP[2]), (HP[0], HP[1], HP[3], D - .3)):
        k.box(*rect, ROOFT, ROOFT + .04, ROOFM)
    for p0, p1, q0, q1 in ((0, L, 0, .3), (0, L, D - .3, D), (0, .3, .3, D - .3), (L - .3, L, .3, D - .3)):
        k.box(p0, p1, q0, q1, ROOFT, PARP, PLASTER)
        k.box(p0, p1, q0, q1, PARP, CAPT, CONC)
        k.cbox(p0, p1, q0, q1, ROOFT, CAPT)


# ---------------------------------------------------------------- partitions
def rail(k, axis, c, a0, a1, gaps, z0, tag):
    """A low barrier (posts and two rails) with gaps; collision is a thin 1 m slab per segment."""
    cuts = [a0] + [v for g in gaps for v in g] + [a1]
    for s, e in zip(cuts[0::2], cuts[1::2]):
        if e - s < .1:
            continue
        args = (s, e, c - .025, c + .025) if axis == "p" else (c - .025, c + .025, s, e)
        k.box(*args, z0 + .95, z0 + 1.0, STEEL_D, tag=tag)
        k.box(*args, z0 + .5, z0 + .54, STEEL_D, tag=tag)
        k.cbox(*args, z0, z0 + 1.0)
        n = max(2, int((e - s) / 2.0) + 1)
        for i in range(n):
            a = s + (e - s) * i / (n - 1)
            args = (a - .03, a + .03, c - .03, c + .03) if axis == "p" else (c - .03, c + .03, a - .03, a + .03)
            k.box(*args, z0, z0 + 1.0, STEEL_D, tag=tag)


def partitions(k, up):
    z0, z1, tag = (F1, ROOFB, "upper") if up else (F0, CEIL0, None)
    k.tag = tag
    cellgaps = [(5.6, 7.0), (11.0, 12.4), (18.2, 19.6), (25.5, 26.9)]
    part(k, "q", 8.0, TW, D - TW, cellgaps, z0, z1, tag)                      # cells / corridor wall
    for q in (8.0, 16.0, 24.0):
        part(k, "p", q, TW, 8.0, [], z0, z1, tag)
    part(k, "q", 11.4, TW, 12.0, [], z0, z1, tag)                             # offices
    part(k, "q", 19.6, TW, 12.0, [], z0, z1, tag)
    part(k, "q", 27.6, TW, 12.0, [], z0, z1, tag)
    part(k, "q", 35.2, TW, 12.0, [(2.5, 3.9)], z0, z1, tag)
    part(k, "p", 12.0, 11.4, 39.4, [(14.4, 15.8), (22.8, 24.2), (31.4, 32.8), (36.6, 38.0)], z0, z1, tag)
    part(k, "p", 6.1, 35.2, 39.4, [], z0, z1, tag)                            # WC cubicles
    part(k, "q", 39.4, TW, 12.0, [], z0, z1, tag)                             # WC / stair
    if up:
        part(k, "p", 16.0, 11.4, L - TW, [(12.0, 13.6), (32.0, 35.4)], z0, z1, tag)
    else:
        part(k, "p", 16.0, 16.0, L - TW, [(32.0, 35.4)], z0, z1, tag)         # cross wall of the customs hall
        part(k, "q", 29.45, 16.0, 23.3, [], z0, z1, tag)
        rail(k, "q", 11.6, 16.0, D - TW, [(23.4, 25.2)], z0, tag)             # barrier along the corridor
        rail(k, "p", 16.0, 13.0, 16.0, [], z0, tag)
    for hp, hq, ln, ang in ((8.075, 5.6, 1.3, 20), (8.075, 18.2, 1.3, -20)):
        k.leaf(hp, hq, ln, ang, z0, z0 + 2.2, .04, STEEL_D)
    k.leaf(32.0, 16.075, 1.6, 70, z0, z0 + 2.2, .04, STEEL_D)
    k.leaf(35.4, 16.075, 1.6, 110, z0, z0 + 2.2, .04, STEEL_D)


def lobby_stair(k):
    k.tag = None
    TD, foot = 0.4, 12.0
    ql = foot - 8 * TD
    A0, A1, B0, B1 = 39.55, 41.55, 41.75, 43.55
    k.both(39.45, L - .42, TW, ql, F0, F0 + 9 * RISE, CONC)
    for kk in range(1, 9):
        k.box(A0, A1, foot - TD * kk, foot - TD * (kk - 1), F0, F0 + RISE * kk, CONC)
    for kk in range(10, 18):
        k.box(B0, B1, ql + TD * (kk - 10), ql + TD * (kk - 9), F0, F0 + RISE * kk, CONC)
    k.ramp(((A0 + A1) / 2, foot, F0), ((A0 + A1) / 2, ql, F0 + 9 * RISE), A1 - A0)
    k.ramp(((B0 + B1) / 2, ql, F0 + 9 * RISE), ((B0 + B1) / 2, foot, F1), B1 - B0)
    k.tag = "upper"
    k.box(39.45, 41.65, 11.95, 12.05, F1 + .95, F1 + 1.0, STEEL_D)
    k.box(39.45, 41.65, 11.97, 12.03, F1 + .45, F1 + .5, STEEL_D)
    for p in (39.5, 40.5, 41.6):
        k.box(p - .03, p + .03, 11.97, 12.03, F1, F1 + 1.0, STEEL_D)
    k.cbox(39.45, 41.65, 11.95, 12.05, F1, F1 + 1.0)


def roof_stair(k):
    k.tag = "upper"
    for kk in range(1, 18):
        k.box(1.3 + .25 * (kk - 1), 1.3 + .25 * kk, 24.2, 25.2, F1, F1 + RISE * kk, CONC)
    k.ramp((1.3, 24.7, F1), (5.8, 24.7, ROOFT), 1.0)
    k.tag = "roof"
    for (p0, p1, q0, q1) in ((2.6, 5.8, 25.3, 25.36), (2.54, 2.6, 24.2, 25.36)):
        k.box(p0, p1, q0, q1, ROOFT + .9, ROOFT + .95, STEEL_D)
        k.box(p0, p1, q0, q1, ROOFT + .45, ROOFT + .5, STEEL_D)
        k.cbox(p0, p1, q0, q1, ROOFT, ROOFT + 1.0)


# ---------------------------------------------------------------- furniture
def furniture_ground(k):
    k.tag = None
    for q0 in (0.5, 8.5, 16.5, 24.5):                                         # cell cots and a shelf each
        k.box(.5, 1.4, q0 + .2, q0 + 2.2, F0, F0 + .45, WOOD_D)
        k.box(.5, 1.4, q0 + 5.6, q0 + 7.0, F0, F0 + .9, WOOD_D)
    for p in (13.5, 21.7, 29.7):                                              # offices: desk, chair, cabinet
        k.both(p, p + 1.8, 3.5, 4.4, F0, F0 + .76, WOODT)
        k.box(p + .7, p + 1.14, 4.8, 5.24, F0, F0 + .46, WOOD_D)
        k.box(p + 5.2, p + 5.7, .5, 1.1, F0, F0 + 1.8, WOOD_D)
    k.box(37.0, 37.4, 1.5, 2.1, F0, F0 + .4, WHITE_L)                         # WC
    k.box(37.0, 37.4, 8.0, 8.6, F0, F0 + .4, WHITE_L)
    k.box(38.8, 39.3, 9.5, 10.1, F0, F0 + .9, WHITE_L)
    k.both(20.0, 27.0, 16.2, 17.8, F0, F0 + .76, WOODT)                       # inspector desk behind the counter
    k.box(23.0, 23.44, 18.2, 18.64, F0, F0 + .46, WOOD_D)
    k.both(16.0, 29.3, 22.0, 23.2, F0, F0 + 1.05, WOODT)                      # U counter
    k.box(15.95, 29.35, 21.95, 23.25, F0 + 1.05, F0 + 1.1, WOOD_D)
    k.both(16.0, 17.3, 19.6, 22.0, F0, F0 + 1.05, WOODT)
    for p0, p1 in ((12.5, 17.5), (28.0, 33.0), (36.0, 41.0)):                 # waiting benches along the front wall
        k.box(p0, p1, 30.9, 31.5, F0, F0 + .45, WOOD_D)
    k.both(35.0, 38.0, 24.0, 25.2, F0, F0 + .8, WOODT)                        # table


def furniture_upper(k):
    k.tag = "upper"
    for q0 in (0.5, 8.5, 16.5, 24.5):                                         # bunks in the four cells
        for dz in (0.0, .8):
            k.box(.5, 1.5, q0 + .3, q0 + 2.3, F1 + dz, F1 + dz + .1, WOOD_D)
        for q in (q0 + .3, q0 + 2.2):
            k.box(.5, .6, q, q + .1, F1, F1 + 1.5, WOOD_D)
    for p in (13.5, 21.7, 29.7):                                              # offices
        k.both(p, p + 1.8, 3.5, 4.4, F1, F1 + .76, WOODT)
        k.box(p + .7, p + 1.14, 4.8, 5.24, F1, F1 + .46, WOOD_D)
        k.box(p + 5.2, p + 5.7, .5, 1.1, F1, F1 + 1.8, WOOD_D)
    for q in (19.0, 25.0):                                                    # open-plan desks in the hall above
        for p in (14.0, 20.5, 27.0, 33.5):
            k.box(p, p + 1.6, q, q + .8, F1, F1 + .76, WOODT)
            k.box(p + .6, p + 1.04, q + 1.1, q + 1.54, F1, F1 + .46, WOOD_D)
    for p in (17.0, 24.0, 30.0):                                              # filing cabinets along the cross wall
        k.box(p, p + .6, 16.3, 16.9, F1, F1 + 1.5, STEEL_D)
    k.box(37.0, 37.4, 1.5, 2.1, F1, F1 + .4, WHITE_L)
    k.box(37.0, 37.4, 8.0, 8.6, F1, F1 + .4, WHITE_L)


# ---------------------------------------------------------------- exterior fittings, roof, cabin
def exterior(k):
    k.tag = "front"
    k.box(19.5, 24.5, D, D + 1.4, 2.75, 2.95, CONC)                           # door canopy, braces, lamps
    for p in (19.8, 24.2):
        k.bar((p, D - .05, 2.0), (p, D + 1.2, 2.75), .08, .06, RUSTP, up=(1, 0, 0))
    k.box(20.0, 24.0, D + .05, D + .5, 2.55, 2.75, METAL_D)
    k.box(19.3, 24.7, D, D + 1.9, 0, .075, CONC)                              # porch steps
    k.box(20.0, 24.0, D, D + .9, .075, F0, CONC)
    for p in (18.4, 25.6):
        k.bar((p, D, 2.9), (p, D + .4, 3.05), .05, .05, METAL_D, up=(1, 0, 0))
        k.box(p - .12, p + .12, D + .25, D + .6, 2.95, 3.1, METAL_D)
    k.tag = None
    k.box(9.0, 11.0, -.6, 0, 0, .075, CONC)                                   # rear door step
    k.box(-.6, 0, 1.2, 2.8, 0, .075, CONC)                                    # left end door step
    k.box(L, L + .6, 13.2, 14.8, 0, .075, CONC)                               # right end door step
    k.leaf(21.0, D - .15, 1.0, -110, F0, F0 + 2.2, .05, STEEL_D)
    k.leaf(9.2, .15, 1.2, 100, F0, F0 + 2.2, .05, STEEL_D)
    for p in (4.0, 40.0):                                                     # downpipes on the rear
        k.tube((p, -.05, 7.0), (p, -.05, .2), .06, METAL_D, 4)
    k.tag = "roof"
    # glazed watch cabin over the front-left corner (p .7..6.9, q 24..30.4)
    CP0, CP1, CQ0, CQ1, CH = .7, 6.9, 24.0, 30.4, ROOFT + 2.5
    cwin = (ROOFT + 1.0, CH - .2)
    k.wall("p", CP0, CP1, CQ1 - .2, CQ1, ROOFT, CH, [(1.1, 6.5, *cwin)], PLASTER, col=True, skip=("z-",))      # front
    k.wall("p", CP0, CP1, CQ0, CQ0 + .2, ROOFT, CH, [], PLASTER, col=True, skip=("z-",))                      # back
    k.wall("q", CQ0 + .2, CQ1 - .2, CP0, CP0 + .2, ROOFT, CH, [(24.8, 29.6, *cwin)], PLASTER, col=True, skip=("z-",))
    k.wall("q", CQ0 + .2, CQ1 - .2, CP1 - .2, CP1, ROOFT, CH, [(24.8, 26.2, *cwin), (26.4, 27.6, ROOFT, ROOFT + 2.1),
                                                           (28.0, 29.6, *cwin)], PLASTER, col=True, skip=("z-",))
    k.window("p", 1.1, 6.5, CQ1 - .1, *cwin, 3, GLASS, FRAME)
    k.window("q", 24.8, 29.6, CP0 + .1, *cwin, 3, GLASS, FRAME)
    k.window("q", 24.8, 26.2, CP1 - .1, *cwin, 1, GLASS, FRAME)
    k.window("q", 28.0, 29.6, CP1 - .1, *cwin, 1, GLASS, FRAME)
    door_frame(k, "q", 26.4, 27.6, CP1 - .2, CP1, ROOFT, ROOFT + 2.1, "roof")
    k.leaf(CP1 - .1, 26.4, 1.15, -60, ROOFT, ROOFT + 2.05, .04, STEEL_D)
    k.box(CP0 - .15, CP1 + .15, CQ0 - .15, CQ1 + .15, CH, CH + .2, CONC)       # cabin roof
    k.cbox(CP0, CP1, CQ0, CQ1, CH, CH + .2)
    for (p0, p1, q0, q1) in ((.4, 7.5, 23.5, 23.55), (7.5, 7.55, 23.5, 26.0), (7.5, 7.55, 28.0, 30.8)):   # railing round the cabin deck
        k.box(p0, p1, q0, q1, ROOFT + .95, ROOFT + 1.0, STEEL_D)
        k.box(p0, p1, q0, q1, ROOFT + .5, ROOFT + .54, STEEL_D)
        k.cbox(p0, p1, q0, q1, ROOFT, ROOFT + 1.0)
    for p, q in ((.5, 23.52), (4.0, 23.52), (7.52, 23.52), (7.52, 25.9), (7.52, 28.1), (7.52, 30.7)):
        k.box(p - .03, p + .03, q - .03, q + .03, ROOFT, ROOFT + 1.0, STEEL_D)
    for p, q in ((12.0, 9.2), (32.5, 9.2)):                                   # mushroom vents
        k.tube((p, q, ROOFT), (p, q, ROOFT + .6), .22, METAL_D, 8)
        k.tube((p, q, ROOFT + .6), (p, q, ROOFT + .8), .42, METAL_D, 8)
        k.cbox(p - .4, p + .4, q - .4, q + .4, ROOFT, ROOFT + .8)
    k.both(34.0, 36.4, 18.6, 21.0, ROOFT, ROOFT + .7, CONC)                   # roof hatch
    k.box(34.2, 36.2, 18.8, 20.8, ROOFT + .7, ROOFT + .78, METAL_D)


# ---------------------------------------------------------------- panel skin and UVs
def panel_skin():
    """tex_kc_panel: calm pale concrete panels 4 m x 3.2 m per tile (joints on the tile edge, bolts). Damage = decals."""
    S = T.SIZE
    rng = np.random.default_rng(11)
    g = 0.5 * T.noise(rng, 5, 5) + 0.3 * T.noise(rng, 16, 16) + 0.2 * T.noise(rng, 64, 64)
    rgb = np.ones((S, S, 3)) * np.array((186, 183, 170)) * (0.95 + 0.09 * g)[..., None]
    height = (g - .5) * .3
    for x in (0, 1, S - 1):                                                    # joints
        rgb[:, x] *= .55
        height[:, x] -= 1.2
    for y in (0, 1, S - 1):
        rgb[y, :] *= .55
        height[y, :] -= 1.2
    for bx in (14, S - 15):
        for by in (14, S - 15):
            rgb[by - 2:by + 3, bx - 2:bx + 3] *= .7
            height[by - 2:by + 3, bx - 2:bx + 3] += .4
    custom_skin("tex_kc_panel", rgb, height, WORK)


def reuv_panel(ob):
    """After T.apply: panel faces get world UVs, one tile = 4 m along the wall x 3.2 m (storey), joints on multiples of 4 m."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name != "tex_kc_panel":
            continue
        n = f.normal
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            if abs(n.z) > .7:
                uv[i].uv = (p.x / 4, p.y / 4)
            else:
                uv[i].uv = ((p.x if abs(n.y) > abs(n.x) else p.y) / 4, (p.z - .15) / 3.2)


# ---------------------------------------------------------------- damage decals (kit_decals; Blender world coordinates)
# Walls are flush with the footprint: front y = D ("+y"), back y = 0 ("-y"), plan p = 0 end x = L ("+x"), p = L end x = 0.
# Windows are 1.4 wide, centred on x = 2 + 4i (long sides) and on the end_ops q; sills: ground 1.05, upper front 4.8, back 4.45.
RUST = ((150, 112, 82), (132, 100, 76), (164, 130, 100))      # muted: old stains on pale concrete
DECALS = {
    "sill": (256, 192, lambda c: DC.sill(c, RUST)),
    "rust_e": (128, 256, lambda c: DC.rust(c, 1, colours=RUST)),
    "drips_e": (320, 256, lambda c: DC.drips(c, ((176, 169, 152), (184, 178, 162), (166, 156, 138)))),
    "stain_e1": (256, 192, lambda c: DC.stain(c, (86, 90, 86))),
    "stain_e2": (192, 256, lambda c: DC.stain(c, (90, 93, 88))),
}
SIDES = {"front": ("+y", D), "back": ("-y", 0.0), "left": ("+x", L), "right": ("-x", 0.0)}


def damage(p):
    def W(name, side, a0, a1, z0, z1, **kw):
        p.wall(name, *SIDES[side], a0, a1, z0, z1, **kw)

    def S(side, c, zb, depth=.8, **kw):                  # rust runs under the sill of the window centred on c
        W("sill", side, c - .72, c + .72, zb - depth, zb - .055, **kw)

    def C(name, side, a, z, da, dz):
        p.crack(name, *SIDES[side], a, z, da, dz)

    def F(name, x0, x1, y0, y1, **kw):
        p.flat(name, x0, x1, y0, y1, ROOFT + .04, **kw)

    foot, top = F0 + .006, CAPT - .006

    # 1. front, the plan-left corner under the watch cabin (front x 32..44, left end y 20..32)
    W("drips_e", "front", 39.0, 43.9, 5.6, top)
    W("top_conc", "front", 40.0, 43.98, 6.2, top)
    W("rust_e", "front", 39.55, 40.35, 4.6, 6.6)
    W("blob_conc", "front", 42.85, 43.98, .2, 1.9)
    W("base_conc", "front", 35.2, 40.4, foot, 1.0)
    W("moss", "front", 38.6, 43.4, foot, .6)
    C("crack_a", "front", 37.3, 2.4, -2.4, 1.7)
    S("front", 38, 1.05)
    S("front", 34, 4.8, 1.2)
    W("drips_e", "left", 27.8, 31.95, 5.86, top, mirror=True)
    W("base_conc", "left", 25.0, 29.6, foot, 1.0)
    W("moss", "left", 27.6, 31.6, foot, .62)
    S("left", 30, 4.45, 1.1)

    # 2. front, the plan-right end of the facade (x 0..13): broken parapet, two leaking sills
    W("top_conc", "front", 6.6, 11.2, 6.15, top)
    W("drips_e", "front", 6.8, 10.8, 5.55, 6.5)
    W("blob_conc", "front", 7.0, 9.0, 2.5, 4.3)
    S("front", 10, 1.05)
    S("front", 6, 1.05, .6)
    S("front", 10, 4.8, 1.3)
    C("crack_b", "front", 6.7, 2.4, 2.4, 1.8)
    W("base_conc", "front", 2.8, 7.6, foot, 1.0)
    W("moss", "front", 3.0, 6.8, foot, .55)
    W("rust_e", "front", 3.55, 4.35, 5.2, top)

    # canopy braces on the door panel: rust only under metal
    W("rust_e", "front", 23.98, 24.42, .55, 2.0, check=False)
    W("rust_e", "front", 19.58, 20.02, .55, 2.0, check=False)

    # 3. back, the x = 0 corner (back x 0..13, right end y 0..10)
    W("drips_e", "back", .05, 3.6, 5.86, top)
    W("top_conc", "back", .02, 3.7, 6.25, top)
    W("blob_conc", "back", .02, 1.2, .2, 2.2)
    W("base_conc", "back", 4.4, 9.0, foot, 1.0)
    W("moss", "back", 4.6, 8.4, foot, .58)
    S("back", 6, 4.45, 1.05)
    S("back", 2, 1.05)
    C("crack_a", "back", 10.7, 2.4, 2.4, 1.7)
    W("drips_e", "right", .05, 4.0, 4.9, top, mirror=True)
    W("base_conc", "right", 2.9, 7.6, foot, 1.0)
    W("moss", "right", .4, 4.4, foot, .6)
    W("blob_conc", "right", 8.0, 10.4, .2, 2.6)
    W("rust_e", "right", 9.3, 10.1, 4.9, top)

    # 4. back, round the rear door and the far downpipe (x 30..40)
    W("top_conc", "back", 30.4, 35.4, 6.2, top)
    W("drips_e", "back", 32.6, 35.3, 5.86, 7.0, mirror=True)
    W("blob_conc", "back", 30.8, 32.9, .2, 2.0)
    C("crack_b", "back", 32.7, 2.4, -2.2, 1.8)
    W("moss", "back", 30.6, 33.05, foot, .64)
    W("moss", "back", 34.98, 37.25, foot, .52)
    W("rust_e", "back", 36.1, 36.9, 3.0, 5.0)
    S("back", 38, 4.45, 1.05)
    S("back", 30, 1.05)

    # 5. the long blank stretch of the plan-left end (y 7..13) and the right end by its door
    W("drips_e", "left", 8.2, 12.8, 5.4, top)
    W("rust_e", "left", 9.6, 10.4, 4.5, 6.7)
    W("blob_conc", "left", 8.4, 10.6, 2.6, 4.5)
    W("base_conc", "left", 8.0, 12.8, foot, 1.0)
    W("moss", "left", 9.0, 12.6, foot, .6)
    S("left", 14, 4.45, 1.2)
    S("left", 6, 1.05)
    W("drips_e", "right", 15.4, 19.6, 5.3, top)
    W("rust_e", "right", 17.0, 17.8, 3.6, 5.6)
    W("base_conc", "right", 15.0, 19.2, foot, 1.0)
    W("moss", "right", 15.0, 18.4, foot, .55)
    S("right", 26, 4.45, 1.1)

    # roof: felt along the seams, dried puddles, moss against the parapets, rust round the vents and the hatch
    for x, y0, y1 in ((6.0, 4.0, 9.5), (7.15, 5.2, 11.0), (20.6, 17.0, 22.0), (21.75, 18.2, 24.6), (28.4, 3.0, 7.4),
                      (15.2, 24.0, 29.2)):
        F("felt", x, x + 1.05, y0, y1, turn=1)
    for name, x0, x1, y0, y1, turn in (("stain_e1", 1.0, 7.4, 24.4, 29.6, 0), ("stain_e2", 17.0, 20.2, 3.0, 8.4, 0),
                                       ("stain_e1", 24.6, 29.4, 12.2, 15.4, 2), ("stain_e2", 36.6, 39.4, 3.6, 7.8, 0),
                                       ("stain_e1", 12.4, 15.6, 16.0, 18.4, 0), ("stain_e2", 31.6, 34.0, 25.6, 29.0, 2)):
        F(name, x0, x1, y0, y1, turn=turn)
    F("moss", .32, 2.8, 1.0, 9.0, turn=3)
    F("moss", 1.0, 9.0, .32, 2.6, turn=0)
    F("moss", 6.0, 13.0, D - 2.6, D - .32, turn=2)
    F("moss", L - 2.6, L - .32, 8.0, 15.0, turn=1)
    for x, y in ((32.0, 9.2), (11.5, 9.2)):              # the vent caps hide the top of the run
        F("rust_a", x - .45, x + .45, y - 1.6, y - .15, check=False)
    F("rust_b", 8.3, 9.3, 17.1, 18.6, check=False)


PRE, POST = (panel_skin,), (lambda ob: reuv_top(ob, "tex_kc_roof_e"), reuv_panel)
ENTRY = ((12, 26, 0), (32, 36, 8))


def make(hidden=()):
    k = Kit(L, D, hidden, floors=(F0, F1, ROOFT), ceils=(CEIL0, ROOFB))
    envelope(k)
    partitions(k, False)
    partitions(k, True)
    lobby_stair(k)
    roof_stair(k)
    furniture_ground(k)
    furniture_upper(k)
    exterior(k)
    return k
