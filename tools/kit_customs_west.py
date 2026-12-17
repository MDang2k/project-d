"""kit_border_customs_west: the western two-storey plaster customs hall (see tools/build_kit_customs.py).

Plan coordinates (p along the long axis as the front view shows it, q from the back wall to the front wall), 44 x 30 m.
Ground floor: central glazed entrance hall with the inspection counter line, a service block at the back left (stair,
WC, stores), a central lobby with the rear door, two offices at the back right. Upper floor designed to match.
"""
import math

from kit_customs_lib import *  # noqa: F401,F403
from kit_customs_lib import Kit

L, D = 44.0, 30.0
REC, TW = 0.12, 0.30                 # wall recess behind the piers, wall thickness
F0, CEIL0, F1, ROOFB, ROOFT, PARB, PARC, PART = 0.15, 3.15, 3.35, 6.35, 6.55, 6.15, 7.15, 7.3
SILL0, HEAD0, SILL1, HEAD1 = 1.05, 2.45, 4.25, 5.65
DOORH = 2.25
PC = [0.45 + 8.62 * k for k in range(6)]
BAYS = [(PC[k] + .45, PC[k + 1] - .45) for k in range(5)]
QC = [0.45, 14.7, 22.3, 29.55]
QBAYS = [(QC[k] + .45, QC[k + 1] - .45) for k in range(3)]
RISE = 3.2 / 18

SKIN_OF = {PLASTER: "tex_kc_plaster", CONC: "tex_kc_conc", BAND: "tex_kc_band", ROOFM: "tex_kc_roof", INT: "tex_kc_int",
           WOODT: "tex_kc_wood", PLY: "tex_kc_ply", STEELP: "tex_kc_steel", RUSTP: "tex_kc_rust"}


def band_color(za, zb):
    """Pale green apron under the windows of both storeys."""
    return BAND if (za >= F0 - 1e-3 and zb <= SILL0 + 1e-3) or (za >= F1 - 1e-3 and zb <= SILL1 + 1e-3) else PLASTER


def nwin(a0, a1):
    return max(2, round((a1 - a0) / 1.75))


# ---------------------------------------------------------------- openings (a0, a1, zb, zt) per wall and storey
def long_openings(side, up):
    wz = (SILL1, HEAD1) if up else (SILL0, HEAD0)
    if side == "front":
        if up:
            return [(b0 + .3, b1 - .3, *wz) for b0, b1 in BAYS]
        return [(1.2, 8.3, *wz), (9.82, 16.94, *wz), (18.44, 20.4, *wz), (23.6, 25.56, *wz), (27.06, 34.18, *wz),
                (35.68, 42.8, *wz)]
    wz = (SILL1, 5.45) if up else (SILL0, 2.25)
    ws = [(1.3, 5.7, *wz), (6.3, 8.3, *wz), (10.7, 13.0, *wz), (13.6, 17.0, *wz), (27.1, 34.1, *wz), (35.7, 42.8, *wz)]
    return ws


def long_doors(side, up):
    if up:
        return []
    return [(20.7, 23.3, F0, HEAD0)] if side == "front" else [(20.8, 23.2, F0, HEAD0)]


def end_openings(side, up):
    """End walls (left = p 0 with the door, right = p L)."""
    if side == "left":
        if up:
            return [(3.8, 5.0, SILL1, 5.55), (7.0, 8.2, SILL1, 5.55), (16.6, 17.8, SILL1, 5.55), (19.2, 20.4, SILL1, 5.55),
                    (25.0, 26.2, SILL1, 5.55)]
        return [(3.4, 4.6, SILL0, 2.05), (6.4, 7.6, SILL0, 2.05), (16.0, 21.0, SILL0, 2.05), (24.0, 27.6, SILL0, 2.25)]
    if up:
        return [(3.8, 5.0, SILL1, 5.55), (7.4, 8.6, SILL1, 5.55), (17.4, 19.2, SILL1, 5.55), (25.0, 26.2, SILL1, 5.55)]
    return [(3.4, 4.8, SILL0, 2.25), (7.4, 8.8, SILL0, 2.25), (16.4, 20.6, SILL0, 2.25), (24.0, 27.6, SILL0, 2.25)]


def end_doors(side, up):
    return [(11.7, 13.1, F0, HEAD0)] if side == "left" and not up else []


# ---------------------------------------------------------------- envelope
def envelope(k):
    k.tag = None
    k.both(0, L, 0, D, 0, F0, CONC)                                          # plinth
    for up in (False, True):
        z0, z1 = (F1, PARB) if up else (F0, F1)
        for side in ("back", "front"):
            c0, c1 = (REC, REC + TW) if side == "back" else (D - REC - TW, D - REC)
            fs = "front" if side == "front" else None
            tag = ("frontup" if up else "front") if side == "front" else ("upper" if up else None)
            ops = long_openings("back" if side == "back" else "front", up) + long_doors(side, up)
            for b0, b1 in BAYS:
                k.wall("p", b0, b1, c0, c1, z0, z1, ops, PLASTER, breaks=(SILL0, SILL1), colorfn=band_color, tag=tag,
                       skip=("z-",))
            k.wall("p", BAYS[0][0], BAYS[-1][1], c0, c1, z0, z1, ops, PLASTER, vis=False, col=True)
            cm = (c0 + c1) / 2
            glaze_long(k, side, up, cm, tag)
        for side in ("left", "right"):
            c0, c1 = (REC, REC + TW) if side == "left" else (L - REC - TW, L - REC)
            tag = "upper" if up else None
            ops = end_openings(side, up) + end_doors(side, up)
            for b0, b1 in QBAYS:
                k.wall("q", b0, b1, c0, c1, z0, z1, ops, PLASTER, breaks=(SILL0, SILL1), colorfn=band_color, tag=tag,
                       skip=("z-",))
            k.wall("q", QBAYS[0][0], QBAYS[-1][1], c0, c1, z0, z1, ops, PLASTER, vis=False, col=True)
            cm = (c0 + c1) / 2
            for a0, a1, zb, zt in end_openings(side, up):
                k.window("q", a0, a1, cm, zb, zt, nwin(a0, a1) if a1 - a0 > 1.5 else 1, GLASS, FRAME, tag=tag)
            for a0, a1, zb, zt in end_doors(side, up):
                door_frame(k, "q", a0, a1, c0, c1, zb, zt, tag)
    # piers (pilasters), 0.9 wide, flush with the footprint, 0.6 deep inside
    k.tag = None
    for kk in range(6):
        c = PC[kk]
        for q0, q1, tg in ((0, .6, None), (D - .6, D, "front")):
            if kk in (0, 5):
                continue
            k.box(c - .45, c + .45, q0, q1, F0, PARB, CONC, skip=("z-",), tag=tg)
    for pc in (0, L - .9):                                                    # corner piers
        for q0, tg in ((0, None), (D - .9, "front")):
            k.box(pc, pc + .9, q0, q0 + .9, F0, PARB, CONC, skip=("z-",), tag=tg)
    for c in QC[1:3]:
        for p0 in (0, L - .6):
            k.box(p0, p0 + .6, c - .45, c + .45, F0, PARB, CONC, skip=("z-",))
    # first floor slab with the stair well, roof slab with the roof-stair hole, parapet
    k.tag = "upper"
    k.both(6.0, L - .2, .2, D - .2, CEIL0, F1, CONC)
    k.both(.2, 6.0, 8.8, D - .2, CEIL0, F1, CONC)
    k.tag = "roof"
    HP = (11.9, 13.1, 2.8, 6.2)                                               # roof-stair hole
    for rect in ((.2, HP[0], .2, D - .2), (HP[1], L - .2, .2, D - .2), (HP[0], HP[1], .2, HP[2]), (HP[0], HP[1], HP[3], D - .2)):
        k.both(*rect, ROOFB, ROOFT, CONC)
    for rect in ((.3, HP[0], .3, D - .3), (HP[1], L - .3, .3, D - .3), (HP[0], HP[1], .3, HP[2]), (HP[0], HP[1], HP[3], D - .3)):
        k.box(*rect, ROOFT, ROOFT + .04, ROOFM, skip=("z-",))
    for p0, p1, q0, q1 in ((0, L, 0, .3), (0, L, D - .3, D), (0, .3, .3, D - .3), (L - .3, L, .3, D - .3)):
        k.box(p0, p1, q0, q1, PARB, PARC, PLASTER)
        k.box(p0, p1, q0, q1, PARC, PART, CONC)
        k.cbox(p0, p1, q0, q1, ROOFT, PART)


def glaze_long(k, side, up, cm, tag):
    c0 = cm - TW / 2
    front = side == "front"
    for i, (a0, a1, zb, zt) in enumerate(long_openings("front" if front else "back", up)):
        n = nwin(a0, a1)
        opts = {}
        if front and not up:
            if abs(a0 - 1.2) < .01:
                opts = dict(cracked={1})
            if abs(a0 - 9.82) < .01:
                opts = dict(cracked={1, 2}, cracked_color=GLASS_CR, missing={1})
            if abs(a0 - 27.06) < .01:
                opts = dict(cracked={2})
            if a1 - a0 < 2.5:
                n = 2
        if front and up and abs(a0 - (BAYS[1][0] + .3)) < .01:
            opts = dict(cracked={1, 2}, missing={2})
        if n > 1:
            opts.setdefault("cracked_color", GLASS_CR)
        k.window("p", a0, a1, cm, zb, zt, n, GLASS, FRAME, tag=tag, transom=(zt - .3 if (front and not up and a1 - a0 > 3) else None),
                 **opts)
        if front and not up and abs(a0 - 1.2) < .01:                          # plywood board over pane 2 of bay 0
            w = (a1 - a0) / n
            k.box(a0 + w * 2 + .04, a0 + w * 3 - .04, c0 + TW, c0 + TW + .04, zb + .1, zt - .3, PLY, tag=tag)
        if front and not up and abs(a0 - 35.68) < .01:                        # and over pane 1 of bay 4
            w = (a1 - a0) / n
            k.box(a0 + w * 1 + .04, a0 + w * 2 - .04, c0 + TW, c0 + TW + .04, zb + .1, zt - .3, PLY, tag=tag)
    for a0, a1, zb, zt in long_doors(side, up):
        door_frame(k, "p", a0, a1, REC if not front else D - REC - TW, REC + TW if not front else D - REC, zb, zt, tag)


def door_frame(k, axis, a0, a1, c0, c1, zb, zt, tag):
    for a in (a0 - .1, a1):
        args = (a, a + .1, c0 - .04, c1 + .04) if axis == "p" else (c0 - .04, c1 + .04, a, a + .1)
        k.box(*args, zb, zt, FRAME, tag=tag)
    args = (a0 - .1, a1 + .1, c0 - .04, c1 + .04) if axis == "p" else (c0 - .04, c1 + .04, a0 - .1, a1 + .1)
    k.box(*args, zt - .08, zt, FRAME, tag=tag)


# ---------------------------------------------------------------- partitions
def part(k, axis, c, a0, a1, gaps, z0, z1, tag, col=True, t=.15):
    ops = [(g[0], g[1], z0, z1 + 1 if len(g) > 2 else z0 + DOORH) for g in gaps]
    c0, c1 = c - t / 2, c + t / 2
    k.wall(axis, a0, a1, c0, c1, z0, z1, ops, INT, tag=tag, vis=True, col=col, skip=("z-",))
    for g in gaps:
        if len(g) == 2:                                                       # door frame head
            args = (g[0], g[1], c0 - .02, c1 + .02) if axis == "p" else (c0 - .02, c1 + .02, g[0], g[1])
            k.box(*args, z0 + DOORH - .05, z0 + DOORH, FRAME, tag=tag)


def partitions(k, up):
    z0, z1, tag = (F1, ROOFB, "upper") if up else (F0, CEIL0, None)
    k.tag = tag
    # H walls (run along p), c = q
    part(k, "p", 14.7, .3, 34.7, [(10.8, 12.2), (18.0, 26.2, 0)], z0, z1, tag)
    part(k, "p", 10.65, 6.0, 10.4, [(7.9, 9.2)], z0, z1, tag)
    part(k, "p", 10.65, 13.3, 17.8, [], z0, z1, tag)
    part(k, "p", 10.65, 26.4, 43.7, [(32.6, 34.0), (35.5, 36.9)], z0, z1, tag)
    part(k, "p", 3.5, 6.0, 10.4, [], z0, z1, tag)
    part(k, "p", 6.2, 6.0, 10.4, [], z0, z1, tag)
    part(k, "p", 7.3, 13.3, 17.8, [], z0, z1, tag)
    # V walls (run along q), c = p
    part(k, "q", 6.0, .3, 14.7, [(11.9, 13.3)], z0, z1, tag)
    part(k, "q", 10.4, .3, 10.65, [(1.0, 2.4), (4.0, 5.4)], z0, z1, tag)
    part(k, "q", 13.3, .3, 10.65, [(8.0, 9.4)], z0, z1, tag)
    part(k, "q", 17.8, .3, 14.7, [(2.4, 4.0), (11.7, 13.3)], z0, z1, tag)
    part(k, "q", 26.4, .3, 10.65, [], z0, z1, tag)
    part(k, "q", 34.9, .3, 10.65, [], z0, z1, tag)
    if up:                                                                    # enclosed supervisor office, front right
        part(k, "q", 34.9, 22.3, 29.4, [], z0, z1, tag)
        part(k, "p", 22.3, 34.9, 43.7, [(36.2, 37.6)], z0, z1, tag)
    # ajar door leaves: hinge (p, q), length, angle from +p
    for hp, hq, ln, ang in ((10.8, 14.775, 1.3, -70), (7.9, 10.725, 1.2, -100), (6.075, 11.9, 1.3, 20),
                            (34.0, 10.725, 1.3, 110), (36.9, 10.725, 1.3, 80)):
        k.leaf(hp, hq, ln, ang, z0, z0 + 2.2, .04, STEEL_D)


# ---------------------------------------------------------------- stairs
def lobby_stair(k):
    k.tag = None
    W0, W1, WB0, WB1 = .7, 3.0, 3.2, 5.5
    k.both(.42, 5.9, .42, 4.8, F0, F0 + 9 * RISE, CONC)                       # mid landing
    for kk in range(1, 9):                                                    # flight A, foot at q = 8.8, climbing toward the back
        k.box(W0, W1, 8.8 - .5 * kk, 8.8 - .5 * (kk - 1), F0, F0 + RISE * kk, CONC, skip=("z-",))
    for kk in range(10, 18):                                                  # flight B, up toward the front
        k.box(WB0, WB1, 4.8 + .5 * (kk - 10), 4.8 + .5 * (kk - 9), F0, F0 + RISE * kk, CONC, skip=("z-",))
    k.ramp(((W0 + W1) / 2, 8.8, F0), ((W0 + W1) / 2, 4.8, F0 + 9 * RISE), W1 - W0)
    k.ramp(((WB0 + WB1) / 2, 4.8, F0 + 9 * RISE), ((WB0 + WB1) / 2, 8.8, F1), WB1 - WB0)
    k.tag = "upper"                                                           # guard rail round the well on the upper floor
    for p0, p1 in ((.42, 3.1), (5.5, 5.9)):
        k.box(p0, p1, 8.75, 8.85, F1 + .95, F1 + 1.0, STEEL_D)
        k.box(p0, p1, 8.77, 8.83, F1 + .45, F1 + .5, STEEL_D)
        for p in (p0 + .03, p1 - .03):
            k.box(p - .03, p + .03, 8.77, 8.83, F1, F1 + 1.0, STEEL_D)
    k.cbox(.42, 3.1, 8.75, 8.85, F1, F1 + 1.0)
    k.cbox(5.5, 5.9, 8.75, 8.85, F1, F1 + 1.0)


def roof_stair(k):
    k.tag = "upper"
    r = 3.2 / 18
    for kk in range(1, 18):
        k.box(12.0, 13.0, 1.7 + .25 * (kk - 1), 1.7 + .25 * kk, F1, F1 + r * kk, CONC, skip=("z-",))
    k.ramp((12.5, 1.7, F1), (12.5, 6.2, ROOFT), 1.0)
    k.tag = "roof"                                                            # guard rails round the hole inside the box
    for (p0, p1, q0, q1) in ((11.88, 13.1, 2.74, 2.8), (11.88, 11.94, 2.8, 6.2)):
        k.box(p0, p1, q0, q1, ROOFT + .9, ROOFT + .95, STEEL_D)
        k.box(p0, p1, q0, q1, ROOFT + .45, ROOFT + .5, STEEL_D)
        k.cbox(p0, p1, q0, q1, ROOFT, ROOFT + 1.0)


# ---------------------------------------------------------------- furniture
def furniture_ground(k):
    k.tag = None
    for p0, p1 in ((1.2, 9.0), (9.4, 17.3), (18.1, 20.6), (23.4, 25.9), (26.5, 34.3)):     # inspection counters
        k.box(p0, p1, 20.4, 21.3, F0, F0 + 1.0, WOODT, skip=("z-",))
        k.box(p0 - .05, p1 + .05, 20.3, 21.4, F0 + 1.0, F0 + 1.06, WOOD_D)
        k.cbox(p0, p1, 20.4, 21.3, F0, F0 + 1.06)
    for c in (9.2, 17.7, 26.2, 34.7):                                         # glass screen posts
        k.box(c - .1, c + .1, 18.4, 21.35, F0, F0 + 2.3, STEEL_D, skip=("z-",))
    for p in (2.4, 4.8, 11.2, 13.6, 19.0, 24.6, 28.4, 31.4):                  # stools behind the counters
        k.box(p - .22, p + .22, 19.3, 19.74, F0, F0 + .46, WOOD_D, skip=("z-",))
    k.both(38.2, 38.9, 17.2, 21.3, F0, F0 + 1.0, WOODT)                       # L counter right
    k.both(38.9, 43.4, 20.6, 21.3, F0, F0 + 1.0, WOODT)
    k.box(41.2, 41.64, 18.6, 19.04, F0, F0 + .46, WOOD_D)
    k.both(38.2, 39.0, 10.9, 14.5, F0, F0 + 1.0, WOODT)                       # desk at the east wall of the corridor
    k.box(40.0, 40.44, 12.3, 12.74, F0, F0 + .46, WOOD_D)
    k.both(24.9, 26.0, 6.0, 9.3, F0, F0 + 1.0, WOODT)                         # lobby counter
    k.box(27.0, 34.0, 14.85, 15.3, F0, F0 + .9, WOOD_D)                       # bench along the wall
    k.box(1.0, 4.2, 28.6, 29.4, F0, F0 + .8, WOOD_D, skip=("z-",))            # bench in the hall, front left
    # WC fixtures, store shelves
    for q in (1.9, 4.9):
        k.box(7.4, 7.9, q - .2, q + .2, F0, F0 + .4, WHITE_L)
        k.box(7.4, 7.6, q - .22, q + .22, F0 + .4, F0 + .9, WHITE_L)
    k.box(9.6, 10.1, 8.7, 9.1, F0, F0 + .4, WHITE_L)
    k.box(9.9, 10.3, 6.5, 7.1, F0, F0 + .9, WHITE_L)
    k.box(13.3, 13.7, .5, 6.8, F0, F0 + 1.9, WOOD_D)                          # shelves in R1
    k.box(14.5, 17.0, .45, .85, F0, F0 + 1.9, WOOD_D)
    k.box(17.25, 17.65, 7.9, 10.4, F0, F0 + 1.8, WOOD_D)                      # locker row in R2
    for p, q in ((29.0, 4.0), (38.0, 4.5)):                                   # desks, chairs and cabinets in the offices
        k.both(p, p + 1.8, q, q + .9, F0, F0 + .76, WOODT)
        k.box(p + .7, p + 1.14, q + 1.2, q + 1.64, F0, F0 + .46, WOOD_D)
        k.box(p + 4.8, p + 5.3, 0.55, 1.15, F0, F0 + 1.8, WOOD_D)


def furniture_upper(k):
    k.tag = "upper"
    for q in (17.0, 21.5, 25.5):                                              # open-plan desks, two rows of four
        for p in (3.0, 10.0, 17.0, 24.0):
            k.box(p, p + 1.6, q, q + .8, F1, F1 + .76, WOODT)
            k.box(p + .6, p + 1.04, q + 1.1, q + 1.54, F1, F1 + .46, WOOD_D)
    for p in (8.5, 15.5, 22.5):                                               # low dividers
        k.both(p, p + .08, 17.0, 20.0, F1, F1 + 1.4, INT)
    for q in (17.0, 22.0):                                                    # filing cabinets along the right wall
        k.box(42.8, 43.5, q, q + .6, F1, F1 + 1.5, STEEL_D)
    for p, q in ((29.0, 4.0), (38.0, 4.5)):                                   # offices
        k.both(p, p + 1.8, q, q + .9, F1, F1 + .76, WOODT)
        k.box(p + .7, p + 1.14, q + 1.2, q + 1.64, F1, F1 + .46, WOOD_D)
    k.both(38.0, 40.2, 26.0, 26.9, F1, F1 + .76, WOODT)                       # supervisor desk
    k.box(7.4, 7.9, 1.7, 2.1, F1, F1 + .4, WHITE_L)                           # WC fixtures
    k.box(7.4, 7.9, 4.7, 5.1, F1, F1 + .4, WHITE_L)
    k.box(17.25, 17.65, 7.9, 10.4, F1, F1 + 1.8, WOOD_D)
    k.box(13.5, 13.9, .6, 4.0, F1, F1 + 1.9, WOOD_D)                          # shelves in the corridor


# ---------------------------------------------------------------- exterior fittings and roof
def exterior(k):
    k.tag = "front"
    k.box(16.4, 27.6, D, D + 3.4, 3.0, 3.3, CONC)                             # entrance canopy
    k.box(16.4, 27.6, D + 3.2, D + 3.4, 2.8, 3.0, CONC)
    for p in (17.4, 26.6):
        k.bar((p, D - .05, 1.9), (p, D + 2.8, 3.0), .1, .08, RUSTP, up=(1, 0, 0))
    for p in (20.4, 23.6):
        k.tube((p, D + 1.6, 3.0), (p, D + 1.6, 2.7), .02, STEEL_D, 4)
        k.box(p - .2, p + .2, D + 1.4, D + 1.8, 2.55, 2.7, METAL_D)
    k.box(18.9, 25.1, D, D + .55, 0, .075, CONC)                              # steps (front, rear, left end door)
    k.tag = None
    k.box(20.3, 23.7, -.5, 0, 0, .075, CONC)
    k.box(-.5, 0, 11.4, 13.4, 0, .075, CONC)
    for p in (9.65, 34.35):                                                   # downpipes on the rear wall
        k.tube((p, REC - .07, 6.05), (p, REC - .07, .2), .07, METAL_D, 4)
        k.tube((p, REC - .07, .2), (p, REC - .3, .12), .07, METAL_D, 4)
        for z in (1.5, 3.2, 5.0):
            k.box(p - .13, p + .13, REC - .16, REC, z, z + .09, METAL_D)
    for qq in (REC,):
        pass
    k.tag = "roof"
    # roof box above the stair (p 8.9..13.5, q 1.0..7.6): hollow, door in its west face
    BP0, BP1, BQ0, BQ1, BZ = 8.9, 13.5, 1.0, 7.6, ROOFT + 2.5
    for p0, p1, q0, q1 in ((BP0, BP1, BQ0, BQ0 + .3), (BP0, BP1, BQ1 - .3, BQ1), (BP1 - .3, BP1, BQ0 + .3, BQ1 - .3)):
        k.box(p0, p1, q0, q1, ROOFT, BZ - .3, PLASTER, skip=("z-",))
        k.cbox(p0, p1, q0, q1, ROOFT, BZ - .3)
    ops = [(4.2, 5.4, ROOFT, ROOFT + 2.1)]
    k.wall("q", BQ0 + .3, BQ1 - .3, BP0, BP0 + .3, ROOFT, BZ - .3, ops, PLASTER, vis=True, col=True, skip=("z-",))
    for a in (4.2 - .1, 5.4):
        k.box(BP0 - .04, BP0 + .34, a, a + .1, ROOFT, ROOFT + 2.1, FRAME)
    k.box(BP0 - .05, BP1 + .05, BQ0 - .05, BQ1 + .05, BZ - .3, BZ, CONC)      # box roof slab and lip
    k.cbox(BP0, BP1, BQ0, BQ1, BZ - .3, BZ)
    k.leaf(BP0 + .1, 4.2, 1.1, 60, ROOFT, ROOFT + 2.05, .04, STEEL_D)
    # vents, mast, panel antenna, yagi
    for p, q in ((6.3, 6.0), (14.8, 5.0), (15.8, 8.8)):
        k.tube((p, q, ROOFT), (p, q, ROOFT + .55), .07, METAL_D, 6)
        k.tube((p, q, ROOFT + .55), (p, q, ROOFT + .62), .13, METAL_D, 6)
    k.tube((31.0, 24.6, ROOFT), (31.0, 24.6, ROOFT + .4), .2, RUSTP, 6)
    k.tube((31.0, 24.6, ROOFT + .4), (31.0, 24.6, ROOFT + 4.8), .04, METAL_D, 4)
    k.tube((37.2, 23.0, ROOFT), (37.2, 23.0, ROOFT + 2.0), .04, METAL_D, 4)
    for dz in (.0, .9):
        k.box(37.0, 37.4, 22.9, 23.0, ROOFT + 1.0 + dz, ROOFT + 1.7 + dz, WHITE_L)
    k.tube((9.2, 2.0, BZ), (9.2, 2.0, BZ + 1.8), .03, METAL_D, 4)               # yagi on the box
    for dz, ln in ((.7, .5), (1.2, .45), (1.7, .4)):
        k.box(9.2 - ln, 9.2 + ln, 1.97, 2.03, BZ + dz, BZ + dz + .03, METAL_D)
    k.both(5.0, 6.0, 4.6, 5.6, ROOFT, ROOFT + .5, PLASTER)                     # roof hatch


# ---------------------------------------------------------------- entry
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


PRE, POST = (), (lambda ob: reuv_top(ob, "tex_kc_roof"),)
ENTRY = ((12, 26, 0), (32, 36, 8))


# ---------------------------------------------------------------- damage decals (kit_decals; Blender world coordinates)
# side: (facing, plane of the recessed wall, plane of the piers and parapet)
SIDES = {"front": ("+y", 29.88, 30.0), "back": ("-y", 0.12, 0.0), "east": ("+x", 43.88, 44.0), "west": ("-x", 0.12, 0.0)}


def damage(p):
    def W(name, side, a0, a1, z0, z1, proud=False, **kw):       # proud: on a pier or the parapet face
        face, plane, outer = SIDES[side]
        p.wall(name, face, outer if proud else plane, a0, a1, z0, z1, **kw)

    def C(name, side, a, z, da, dz):
        face, plane, _ = SIDES[side]
        p.crack(name, face, plane, a, z, da, dz)

    def F(name, x0, x1, y0, y1, **kw):
        p.flat(name, x0, x1, y0, y1, 6.59, **kw)

    foot, band_top, coping = .153, 1.043, 7.146
    band1, sill1 = 3.36, 4.245                  # the green apron under the upper windows: sill drips live in it

    # 1. north-east corner (front x 35..44, east y 24..30)
    W("base_brick", "front", 36.2, 40.6, foot, band_top)
    W("moss", "front", 38.6, 42.9, foot, .62)
    C("crack_a", "front", 42.79, 4.24, -2.5, -1.75)
    W("drips_g", "front", 36.4, 39.6, band1, sill1)
    W("blob_conc", "front", 43.11, 43.99, .2, 1.9, proud=True)
    W("top_conc", "front", 40.4, 43.98, 6.25, coping, proud=True)
    W("drips_w", "front", 40.4, 43.08, 5.66, 6.146)
    W("blob_brick", "east", 27.62, 29.08, .25, 2.2)
    C("crack_b", "east", 27.61, 2.27, 1.45, 1.9)
    W("base_conc", "east", 23.0, 27.4, foot, band_top)
    W("moss", "east", 25.2, 29.0, foot, .68)
    W("drips_w", "east", 25.6, 29.65, 6.25, coping, proud=True, mirror=True)
    W("drips_w", "east", 27.7, 29.05, 5.0, 6.146)

    # 2. south-west corner (west y 0..7, back x 0..8)
    W("blob_brick", "west", .95, 3.36, foot, 2.5)
    W("base_conc", "west", 2.6, 7.0, foot, band_top)
    C("crack_a", "west", 3.79, 4.24, -2.8, -1.7)
    W("drips_w", "west", .95, 3.6, 4.9, 6.146, mirror=True)
    W("top_brick", "west", .02, 4.3, 6.17, coping, proud=True)
    W("moss", "west", .9, 5.0, foot, .7)
    W("base_brick", "back", .92, 5.0, foot, band_top)
    W("drips_g", "back", 1.2, 4.0, band1, sill1)
    W("moss", "back", 1.0, 3.6, foot, .55)
    W("drips_w", "back", .02, 3.4, 6.25, coping, proud=True)

    # 3. front: a broken stretch of parapet and the damaged bay under it (x 9.5..22)
    W("top_brick", "front", 13.2, 18.0, 6.16, coping, proud=True)
    W("top_conc", "front", 17.6, 20.8, 6.45, coping, proud=True)
    W("drips_w", "front", 13.6, 17.0, 5.66, 6.146)
    W("blob_brick", "front", 13.9, 16.35, 2.48, 4.22)
    C("crack_a", "front", 9.83, 2.47, 2.8, 1.7)
    W("base_brick", "front", 12.4, 16.6, foot, band_top)
    W("moss", "front", 10.0, 13.6, foot, .6)
    W("drips_g", "front", 9.9, 12.9, band1, sill1, mirror=True)

    # 4. front: one window bay (x 27..34.5) and the piers beside it
    C("crack_a", "front", 34.19, 2.46, -2.6, 1.75)
    W("blob_brick", "front", 27.65, 30.0, 2.47, 4.22)
    W("base_conc", "front", 28.6, 33.2, foot, band_top)
    W("moss", "front", 31.0, 34.4, foot, .62)
    W("drips_g", "front", 29.6, 33.0, band1, sill1)
    W("blob_conc", "front", 34.5, 35.36, 2.2, 4.0, proud=True)
    W("top_brick", "front", 29.8, 33.6, 6.35, coping, proud=True)
    W("drips_w", "front", 30.2, 33.2, 5.66, 6.146, mirror=True)

    # 5. base round the rear door (back x 18..26)
    W("blob_brick", "back", 18.2, 20.55, foot, 2.35)
    W("blob_conc", "back", 23.45, 25.5, foot, 1.9)
    C("crack_a", "back", 20.69, 2.47, -2.45, 1.9)
    C("crack_b", "back", 23.31, 2.47, 2.4, 1.55)
    W("moss", "back", 18.2, 20.6, foot, .66)
    W("moss", "back", 23.4, 25.8, foot, .55)
    W("top_conc", "back", 19.6, 23.8, 6.25, coping, proud=True)
    W("drips_w", "back", 20.2, 23.4, 5.2, 6.146)

    # 6. the leaking downpipe on the rear wall (x 34.35)
    W("base_brick", "back", 30.8, 34.2, foot, band_top)
    W("moss", "back", 31.4, 34.22, foot, .6)
    W("drips_g", "back", 31.0, 33.3, band1, sill1, mirror=True)
    W("blob_conc", "back", 34.5, 35.36, .3, 2.0, proud=True)
    W("drips_w", "back", 31.4, 33.8, 5.47, 6.146)

    # rust only under metal. Downpipe collars (z 5.0, 3.2, 1.5): the run starts behind the collar and drops away from it.
    # No ray check: the pipe is in the way.
    for top, bottom in ((5.08, 3.6), (3.28, 1.9), (1.58, .45)):
        W("rust_edge", "back", 33.83, 34.35, bottom, top, mirror=True, check=False)
    W("rust_edge", "back", 9.65, 10.19, 2.3, 3.28, check=False)
    W("rust_edge", "back", 9.65, 10.17, .35, 1.06, check=False)
    W("rust_a", "front", 26.33, 26.75, .45, 1.87, proud=True, check=False)       # canopy strut anchors
    W("rust_b", "front", 17.27, 17.69, .45, 1.87, proud=True, check=False)

    # roof: felt repairs laid along the seams (Y), dried puddles, moss in the corners, rust under the masts
    for x, y0, y1 in ((12.0, 13.0, 18.5), (13.15, 14.4, 19.6), (24.6, 5.0, 9.6), (25.75, 6.2, 12.0), (26.9, 5.6, 9.0),
                      (37.6, 17.0, 22.4), (38.75, 18.2, 24.0), (5.0, 21.0, 26.0)):
        F("felt", x, x + 1.05, y0, y1, turn=1)
    for name, x0, x1, y0, y1, turn in (("stain_a", 37.4, 43.2, 24.6, 28.8, 0), ("stain_b", 1.6, 5.0, 1.8, 7.2, 0),
                                       ("stain_c", 18.6, 23.4, 23.8, 26.6, 0), ("stain_b", 15.2, 17.2, 10.4, 12.2, 1),
                                       ("stain_a", 33.2, 35.8, 10.4, 14.6, 1), ("stain_c", 1.8, 3.8, 14.8, 17.0, 3)):
        F(name, x0, x1, y0, y1, turn=turn)
    F("moss", 36.0, 43.5, 27.2, 29.68, turn=2)          # along the front parapet, dense edge against it
    F("moss", 41.2, 43.68, 21.0, 28.0, turn=1)          # east
    F("moss", .32, 2.8, .9, 8.0, turn=3)                # west
    F("moss", .9, 8.0, .32, 2.8, turn=0)                # back
    F("rust_a", 12.55, 13.45, 23.1, 24.7, check=False)
    F("rust_b", 6.45, 7.15, 21.8, 23.1, check=False)
