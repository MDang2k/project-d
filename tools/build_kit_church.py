"""Builds kit_border_church: the ruined village church of the Border Strip kit.

Run from the repo root:
  "D:/SteamLibrary/steamapps/common/Blender/blender.exe" -b --factory-startup --python-exit-code 1 -P tools/build_kit_church.py
Writes assets/source/kit/kit_border_church.blend + previews, assets/models/kit/kit_border_church.glb and review renders
(left, front, rear, top, hero, hero2, plan, inside, tower, col_plan, col_hero, entry) into .superpowers/vehicle-work/kit/.
Rebuilding overwrites hand edits.

Metres, Z up, glTF. Unlike the long kit halls this piece's FRONT is its SHORT end: the tower and the door face +Y, the long
axis runs along Y (20 m), the footprint is 10 m (X) x 20 m (Y), origin on the minimum corner at ground level. Ground z = 0,
the nave floor top is z = 0.45 (three steps up at the door), see FL. Plan, from the rear (y = 0) to the front (y = 20):
  apse (half hexagon, y 0..3.3) | chancel wall + arch | nave 7.5 x 9.9 inside, four tall arched windows a side | nave front
  wall with a wide arch | the tower, a separate 5 x 5 block (rear wall y 14.2..14.8) whose vestibule (x 3.1..6.9, y 14.8..18.6)
  has a stair up to a gallery over the entrance | three steps.
Tags for the review cuts: "roof" (all roofs, rafters, spire stump), "front" (tower, front gable wall, steps, gallery).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import kit_customs_lib as K  # noqa: E402
import kit_decals as DC  # noqa: E402
import prop_textures as T  # noqa: E402
from kit_church_lib import Church, Op  # noqa: E402
from kit_customs_lib import CONC, FRAME, INT, METAL_D, PLASTER, PLY, ROOFM, WOOD_D, WOODT  # noqa: E402

GREEN, GREEN_D, GREEN_L = (3, 0), (3, 1), (3, 2)

# ---------------------------------------------------------------- skins: calm tones, the damage comes from the decals
T.SKINS["tex_ch_plaster"] = ((204, 198, 174), (((208, 202, 178), 0.30, 2, 2, 0.02), ((200, 194, 170), 0.25, 3, 2, -0.02)))
T.SKINS["tex_ch_stone"] = ((166, 162, 148), (((170, 166, 152), 0.30, 2, 2, 0.03), ((162, 158, 144), 0.25, 3, 3, -0.03)))
T.SKINS["tex_ch_int"] = ((190, 188, 170), (((196, 194, 176), 0.28, 3, 3, 0.15), ((182, 180, 162), 0.14, 4, 6, -0.20)))
T.SKINS["tex_ch_wood"] = ((116, 92, 66), (((124, 98, 72), 0.30, 2, 50, 0.20), ((104, 82, 58), 0.22, 3, 40, -0.30)))
T.SKINS["tex_ch_floor"] = ((146, 142, 130), (((150, 146, 134), 0.30, 2, 2, 0.02), ((142, 138, 126), 0.25, 3, 3, -0.02)))
SKIN_OF = {PLASTER: "tex_ch_plaster", CONC: "tex_ch_stone", INT: "tex_ch_int", WOODT: "tex_ch_wood", PLY: "tex_ch_floor",
           ROOFM: "tex_ch_slate"}

# ---------------------------------------------------------------- dimensions (metres)
FL = 0.45                                    # nave floor top; ground is 0
X0, X1, XI0, XI1 = 0.75, 9.25, 1.25, 8.75    # nave outer / inner faces
YR0, YR1, YF0, YF1 = 3.3, 3.8, 13.7, 14.2    # chancel wall, nave front wall (the tower stands against it)
TX0, TX1, TXI0, TXI1 = 2.5, 7.5, 3.1, 6.9    # tower outer / inner (x)
TYR, TYI, TY1 = 14.8, 18.6, 19.2             # tower rear wall inner face, front wall inner face, front outer face
TOWER_Z = 12.3
EAVE_X, EAVE_Z, RIDGE_Z, THK = 0.3, 7.25, 11.0, 0.2
SLOPE = (RIDGE_Z - EAVE_Z) / (5.0 - EAVE_X)
VT = THK * math.sqrt(1 + SLOPE ** 2)
BAYS = [3.55 + 2.6 * i for i in range(5)]     # buttress centres along each long wall
WIN_C = [(a + b) / 2 for a, b in zip(BAYS, BAYS[1:])]
APSE_O = [(8.35, 3.3), (6.6, 0.15), (3.4, 0.15), (1.65, 3.3)]   # half hexagon; frames bring it to y = 0


def _inner(o, t=0.5):
    """The outline pulled in by the wall thickness t (open polyline whose ends lie on the chancel wall)."""
    lines = []
    for (x0, y0), (x1, y1) in zip(o, o[1:]):
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        nx, ny = dy / ln, -dx / ln                   # to the right of the run: into the apse
        lines.append(((x0 + nx * t, y0 + ny * t), (dx, dy)))
    pts = [_cross(lines[0], ((0, YR0), (1, 0)))]
    pts += [_cross(a, b) for a, b in zip(lines, lines[1:])]
    pts.append(_cross(lines[-1], ((0, YR0), (1, 0))))
    return pts


def _cross(l1, l2):
    (px, py), (dx, dy) = l1
    (qx, qy), (ex, ey) = l2
    s = ((qx - px) * ey - (qy - py) * ex) / (dx * ey - dy * ex)
    return (px + dx * s, py + dy * s)


APSE_I = _inner(APSE_O)
APSE_Z = 5.2
V = Vector


def roof_top(x):
    return EAVE_Z + SLOPE * (min(x, 10 - x) - EAVE_X)


def wtop(x):
    """Top of a wall under the roof: just inside the slab."""
    return roof_top(x) - VT + 0.08


def mx(fx, bx):
    return (lambda a, z: V((fx, a, z))), (lambda a, z: V((bx, a, z)))


def my(fy, by):
    return (lambda a, z: V((a, fy, z))), (lambda a, z: V((a, by, z)))


# ---------------------------------------------------------------- walls
def nave_walls(k):
    wins = lambda: [Op(c, 1.2, 1.7, 5.2, 0.95) for c in WIN_C]
    for xf, xb, sgn in ((X0, XI0, -1), (X1, XI1, 1)):
        F, B = mx(xf, xb)
        top = lambda a, pl, xf=xf, xb=xb: wtop(xf if pl == 0 else xb)
        k.panel(F, B, YR0, YF1, 0.0, top, wins(), (PLASTER, INT))
        for o in wins():
            k.frame(F, (sgn, 0, 0), o, 0.2, 0.12, CONC)
        k.wall("q", YR0, YF1, min(xf, xb), max(xf, xb), 0, 7.6, [o.rect() for o in wins()], PLASTER, vis=False, col=True)
        for yc in BAYS:                                  # stepped buttresses
            for proud, z0, z1 in ((0.75, 0, 3.4), (0.55, 3.4, 5.6), (0.35, 5.6, 6.8)):
                xa, xb2 = (xf - proud, xf) if sgn < 0 else (xf, xf + proud)
                k.box(xa, xb2, yc - .225, yc + .225, z0, z1, CONC, ("x+" if sgn < 0 else "x-", "z-"))
            k.cbox(xf - .6 if sgn < 0 else xf, xf if sgn < 0 else xf + .6, yc - .225, yc + .225, 0, 6.0)
        px0, px1 = (xf - .1, xf) if sgn < 0 else (xf, xf + .1)       # plinth strip
        k.box(px0, px1, YR0, YF1, 0, .9, CONC, ("x+" if sgn < 0 else "x-", "z-"))
    gable = lambda a, pl: wtop(a)
    # rear (chancel) wall: gable with the pointed chancel arch
    ch = Op(5.0, 3.2, FL, 4.7, 1.6)
    F, B = my(YR0, YR1)
    k.panel(F, B, XI0, XI1, 0.0, gable, [ch], (PLASTER, INT), tbreaks=(5.0,))
    k.wall("p", XI0, XI1, YR0, YR1, 0, 7.6, [ch.rect()], PLASTER, vis=False, col=True)
    pent = lambda y: [V((XI0, y, 7.6)), V((XI1, y, 7.6)), V((XI1, y, wtop(XI1))), V((5.0, y, wtop(5.0))), V((XI0, y, wtop(XI0)))]
    k.cprism(pent(YR0), pent(YR1))
    # front wall of the nave with the wide arch to the tower; the tower (see tower()) stands against it
    k.tag = "front"
    pas = Op(5.0, 3.0, FL, 4.6, 1.5)
    F, B = my(YF1, YF0)
    k.panel(F, B, XI0, XI1, 0.0, gable, [pas], (PLASTER, INT))
    k.wall("p", XI0, XI1, YF0, YF1, 0, 7.6, [pas.rect()], PLASTER, vis=False, col=True)
    k.cprism(pent(YF0), pent(YF1))
    F, B = my(YF1, TYR)                                          # the tower's own rear wall, same arch
    k.panel(F, B, TXI0, TXI1, 0.0, lambda a, pl: TOWER_Z, [pas], (PLASTER, INT))
    k.wall("p", TXI0, TXI1, YF1, TYR, 0, TOWER_Z, [pas.rect()], PLASTER, vis=False, col=True)
    k.tag = None
    k.box(XI0, XI1, YR1, YF0, 0, FL, PLY, ("z-",))               # nave floor
    k.cbox(XI0, XI1, YR1, YF0, 0, FL)
    k.box(3.5, 6.5, YF0, TYR, 0, FL, PLY, ("z-",))                # threshold through the two walls
    k.cbox(3.5, 6.5, YF0, TYR, 0, FL)


def tower(k):
    k.tag = "front"
    belfry = lambda a: Op(a, 1.4, 8.8, 9.7, 1.2)
    sides = ((TX0, TXI0, -1), (TX1, TXI1, 1))
    for xf, xb, sgn in sides:                                    # flanks, y 10.2..15.2 (they own the corners)
        F, B = mx(xf, xb)
        lan, bel = Op(16.7, 0.5, 2.2, 3.3, 0.45), belfry(16.7)
        k.panel(F, B, YF1, TY1, 0.0, lambda a, pl: TOWER_Z, [lan, bel], (PLASTER, INT))
        k.frame(F, (sgn, 0, 0), lan, 0.1, 0.1, CONC)
        k.frame(F, (sgn, 0, 0), bel, 0.18, 0.12, CONC)
        k.ring12((xf, 16.7, 7.2), (sgn, 0, 0), 0.95, 0.72, 0.14, CONC, FRAME)
        k.wall("q", YF1, TY1, min(xf, xb), max(xf, xb), 0, TOWER_Z, [lan.rect(), bel.rect()], PLASTER, vis=False, col=True)
        px0, px1 = (xf - .1, xf) if sgn < 0 else (xf, xf + .1)
        k.box(px0, px1, YF1, TY1, 0, .9, CONC, ("x+" if sgn < 0 else "x-", "z-"))
    F, B = my(TY1, TYI)
    door, slit, bel = Op(5.0, 1.6, FL, 2.27, 1.38), Op(5.0, 0.4, 4.9, 5.6, 0.35), belfry(5.0)
    k.panel(F, B, TXI0, TXI1, 0.0, lambda a, pl: TOWER_Z, [door, slit, bel], (PLASTER, INT))
    k.frame(F, (0, 1, 0), door, 0.22, 0.14, CONC, sill=False)
    k.frame(F, (0, 1, 0), slit, 0.08, 0.08, CONC)
    k.frame(F, (0, 1, 0), bel, 0.18, 0.12, CONC)
    k.ring12((5.0, TY1, 7.2), (0, 1, 0), 0.95, 0.72, 0.14, CONC, FRAME)
    k.wall("p", TXI0, TXI1, TYI, TY1, 0, TOWER_Z, [door.rect(), bel.rect()], PLASTER, vis=False, col=True)
    for a, b in ((TXI0, 3.9), (6.1, TXI1)):
        k.box(a, b, TY1, TY1 + .1, 0, .9, CONC, ("y-", "z-"))
    for xs in (1, -1):                                           # corner buttresses, two tiers each
        for x0, x1, y0, y1, z0, z1 in ((1.95, 3.05, TY1 - .75, TY1 + .6, 0, 4.5), (2.15, 3.05, TY1 - .45, TY1 + .45, 4.5, 8.0)):
            xa, xb = (x0, x1) if xs > 0 else (10 - x1, 10 - x0)
            k.box(xa, xb, y0, y1, z0, z1, CONC, ("z-",) if z0 == 0 else ("z-",))
            if z0 == 0:
                k.cbox(xa, xb, y0, y1, 0, 6.0)
    k.box(TXI0, TXI1, TYR, TYI, 0, FL, PLY, ("z-",))             # vestibule floor
    k.cbox(TXI0, TXI1, TYR, TYI, 0, FL)
    # three steps up to the door
    for x0, x1, y1, z1 in ((3.6, 6.4, TY1 + .8, .15), (3.75, 6.25, TY1 + .53, .30), (3.9, 6.1, TY1 + .27, .45)):
        k.both(x0, x1, TY1, y1, 0, z1, CONC, ("z-", "y-"))
    # gallery over the entrance, its stair and a rail on the nave side
    k.both(4.2, TXI1, TYR, TYI, 3.65, 3.9, WOODT)
    k.both(TXI0, 4.2, TYR, TYR + .4, 3.65, 3.9, WOODT)
    k.both(3.5, 6.5, YF0, TYR, 3.65, 3.9, WOODT)                 # the gallery floor runs on through the arch
    k.both(3.5, 6.5, YF0, YF0 + .2, 3.9, 4.95, WOODT)            # rail on the nave side
    n, rise = 18, (3.9 - FL) / 18
    sd = (TYI - TYR - .4) / n
    prof = [(TYI, FL)]
    for i in range(n):
        y = TYI - sd * i
        prof += [(y, FL + rise * (i + 1)), (y - sd, FL + rise * (i + 1))]
    prof.append((TYR + .4, FL))
    k.prism([V((TXI0, y, z)) for y, z in prof], [V((4.2, y, z)) for y, z in prof], WOODT, capA=False, floor=FL)
    k.ramp((3.65, TYI, FL), (3.65, TYR + .4, 3.9), 1.1)
    # the door: one leaf left, hanging from the left jamb
    hp, hq, ln, ang, th = 4.25, TY1 - .25, 0.78, -55, .07
    a = math.radians(ang)
    d, nn = (math.cos(a), math.sin(a)), (-math.sin(a) * th, math.cos(a) * th)
    pts = [(hp, hq), (hp + d[0] * ln, hq + d[1] * ln), (hp + d[0] * ln + nn[0], hq + d[1] * ln + nn[1]), (hp + nn[0], hq + nn[1])]
    k.loft([[(p, q, FL) for p, q in pts], [(p, q, FL + (2.6 if i in (0, 3) else 2.05)) for i, (p, q) in enumerate(pts)]], WOODT)
    k.tag = None


def apse(k):
    mid = V((5.0, YR0, 0))
    for i in range(3):
        O0, O1 = V((*APSE_O[i], 0)), V((*APSE_O[i + 1], 0))
        I0, I1 = V((*APSE_I[i], 0)), V((*APSE_I[i + 1], 0))
        ln = (O1 - O0).length
        d, di = (O1 - O0) / ln, (I1 - I0) / ln
        F = lambda a, z, O0=O0, d=d: O0 + d * a + V((0, 0, z))
        B = lambda a, z, I0=I0, di=di: I0 + di * a + V((0, 0, z))
        win = Op(ln / 2, 0.7, 1.9, 3.6, 0.6)
        k.panel(F, B, 0.0, ln, 0.0, lambda a, pl: APSE_Z, [win], (PLASTER, INT))
        out = ((O0 + O1) / 2 - mid)
        out.z = 0
        k.frame(F, out.normalized(), win, 0.08, 0.08, CONC)
        k.cprism([O0, O1, I1, I0], [p + V((0, 0, APSE_Z)) for p in (O0, O1, I1, I0)])
    ip = [V((x, y, FL + .2)) for x, y in APSE_I]                 # raised floor (the altar step)
    k.prism(ip, [V((p.x, p.y, 0)) for p in ip], CONC, colors=(PLY, PLY), capB=False)
    k.cprism(ip, [V((p.x, p.y, 0)) for p in ip])
    k.both(4.2, 5.8, 1.0, 1.8, FL + .2, FL + 1.05, CONC)         # stone altar block, slab on top
    k.both(4.1, 5.9, 0.9, 1.9, FL + 1.05, FL + 1.15, CONC)


# ---------------------------------------------------------------- roofs
def slab(k, side, y0, y1, s0, s1):
    def P(s, y):
        x = EAVE_X + 4.7 * s
        return V((x if side == "L" else 10 - x, y, EAVE_Z + 3.75 * s))
    n = V((-3.75 if side == "L" else 3.75, 0, 4.7)).normalized()
    A = [P(s0, y0), P(s1, y0), P(s1, y1), P(s0, y1)]
    B = [p - n * THK for p in A]
    k.prism(A, B, ROOFM, "roof", colors=(ROOFM, WOODT))
    k.cprism(A, B)


def roofs(k):
    k.tag = "roof"
    ys, ye = YR0 - .25, YF1                                      # the nave roof runs from just past the chancel wall to the tower
    for y0, y1 in ((ys, 7.2), (10.4, ye)):
        slab(k, "L", y0, y1, 0, 1)
    for y0, y1, s in ((7.2, 8.2, .38), (8.2, 9.6, .28), (9.6, 10.4, .42)):
        slab(k, "L", y0, y1, 0, s)
    for y0, y1 in ((ys, 8.0), (9.8, 11.4), (12.2, ye)):
        slab(k, "R", y0, y1, 0, 1)
    for y0, y1, s in ((8.0, 8.8, .62), (8.8, 9.8, .55)):
        slab(k, "R", y0, y1, 0, s)
    slab(k, "R", 11.4, 12.2, 0, .2)
    slab(k, "R", 11.4, 12.2, .5, 1)
    for y0, y1 in ((ys, 7.2), (10.4, ye)):                       # ridge cap
        A = [V((4.55, y0, roof_top(4.55))), V((5.0, y0, 11.2)), V((5.45, y0, roof_top(4.55)))]
        k.prism(A, [p + V((0, y1 - y0, 0)) for p in A], ROOFM, "roof")
        k.cprism(A, [p + V((0, y1 - y0, 0)) for p in A])
    # bare timbers: a pair of rafters per bay, a ridge beam, ties across the hole
    under = lambda x: roof_top(x) - VT - .13
    stops = {(8.3, 1): 7.3, (9.1, 1): 6.5}                       # right rafters that end short (broken)
    for y in (3.9, 5.0, 6.1, 7.2, 8.3, 9.1, 10.2, 11.3, 12.4, 13.5):
        for side in (-1, 1):
            x0 = 0.85 if side < 0 else 9.15
            x1 = 4.95 if side < 0 else stops.get((y, 1), 5.05)
            k.bar(V((x0, y, under(x0))), V((x1, y, under(x1))), .2, .12, WOODT, up=(0, 1, 0))
    for y0, y1 in ((3.2, 7.4), (10.2, 14.1)):
        k.bar((5, y0, 10.62), (5, y1, 10.62), .16, .16, WOODT, up=(0, 0, 1))
    for y, x0, x1 in ((8.3, 2.96, 7.04), (9.4, 2.96, 5.6), (5.0, 1.25, 8.75), (13.2, 1.25, 8.75)):
        z = 9.0 if x1 < 8 else 7.45
        k.bar((x0, y, z), (x1, y, z), .12, .18, WOODT, up=(0, 0, 1))
    # apse: half a hexagon of slate, the left face mostly gone
    ap = V((5.0, YR0, 7.4))
    base = [V((x, y, APSE_Z)) for x, y in APSE_I]
    for i, cut in enumerate(((1, 1, 1), (.8, .55, .4), (.45, .65, .25))):
        k.tri_panel(base[i], base[i + 1], ap, cut, .16, ROOFM, WOODT, "roof")
    for p, f in zip(base, (.95, .9, .6, .5)):
        k.bar(p - V((0, 0, .12)), p.lerp(ap, f) - V((0, 0, .12)), .12, .14, WOODT, up=(0, 0, 1))
    # tower: a pyramid of slate with the top blown off, hip timbers and a bent stump sticking out
    cs = [V((2.2, YF1 - .3, 12.1)), V((7.8, YF1 - .3, 12.1)), V((7.8, TY1 + .3, 12.1)), V((2.2, TY1 + .3, 12.1))]
    tp = V((5.0, 16.7, 14.5))
    for i, cut in enumerate(((.9, .75, .6), (.72, .55, .35), (.62, .78, .45), (.8, .5, .3))):
        k.tri_panel(cs[i], cs[(i + 1) % 4], tp, cut, .18, ROOFM, WOODT, "roof")
    for p, f in zip(cs, (.88, .75, .92, .65)):
        k.bar(p - V((0, 0, .1)), p.lerp(tp, f), .16, .18, WOODT, up=(0, 0, 1))
    k.bar((5.0, 16.7, 12.3), (5.25, 16.6, 13.8), .3, .3, WOODT, up=(1, 0, 0))
    k.bar((5.25, 16.6, 13.8), (5.75, 16.4, 14.2), .22, .22, WOODT, up=(1, 0, 0))
    k.cbox(4.85, 5.35, 16.45, 16.95, 12.3, 13.9)
    k.tag = None


# ---------------------------------------------------------------- furniture, debris
def interior(k):
    k.tag = None
    plan = {0: ("ok", "ok"), 1: ("ok", "short"), 2: ("short", "ok"), 3: ("tilt", "ok"), 4: ("ok", "gone"), 5: ("gone", "tilt"),
            6: ("ok", "ok"), 7: ("tilt", "short")}
    for row in range(8):
        y = 5.4 + 1.0 * row
        for side, state in enumerate(plan[row]):
            x0, x1 = (1.5, 4.0) if side == 0 else (6.0, 8.5)
            if state == "gone":
                continue
            if state == "short":
                x0, x1 = (x0, x0 + 1.3) if side == 0 else (x1 - 1.3, x1)
            if state == "tilt":
                k.bar((x0, y, FL + .55), (x1, y + .25, FL + .12), .42, .09, WOODT, up=(0, 0, 1))
                continue
            k.both(x0, x1, y - .2, y + .2, FL, FL + .45, WOODT)
            k.box(x0, x1, y + .15, y + .25, FL + .45, FL + .95, WOODT)
    # fallen debris under the roof hole: slate slabs, a broken rafter, blocks (the aisle stays clear of the floor decals)
    for x0, x1, y0, y1, h in ((2.2, 3.0, 8.1, 8.7, .16), (3.1, 3.9, 8.8, 9.4, .1), (2.6, 3.2, 9.6, 10.1, .24),
                              (6.3, 7.0, 8.4, 9.0, .14), (6.8, 7.4, 9.8, 10.3, .1), (7.3, 7.8, 7.8, 8.3, .3)):
        k.box(x0, x1, y0, y1, FL, FL + h, CONC, ("z-",))
    k.bar((2.0, 7.8, FL + .55), (4.1, 9.4, FL + .12), .2, .14, WOODT, up=(0, 0, 1))
    k.bar((7.6, 10.1, FL + .4), (6.0, 8.5, FL + .1), .18, .12, WOODT, up=(0, 0, 1))
    for x0, x1, y0, y1, h in ((0.9, 1.9, 14.3, 15.1, .3), (1.3, 1.9, 14.9, 15.4, .18), (8.1, 9.1, 14.3, 15.1, .26),
                              (8.3, 8.8, 14.9, 15.4, .16), (9.35, 9.95, 8.0, 8.8, .22), (7.3, 8.0, 0.2, 0.8, .25),
                              (7.7, 8.2, 0.6, 1.1, .14)):
        k.box(x0, x1, y0, y1, 0, h, CONC, ("z-",))
    # ivy on the +X wall: tilted leaf slabs up the pier left of the last window and along the sill zone
    rnd = random.Random(5)
    iy = BAYS[3] + .3
    spots = [(iy + rnd.uniform(-.07, .07), 1.0 + .36 * i) for i in range(14)]
    spots += [(iy + .23 + .22 * i + rnd.uniform(-.05, .05), 1.02 + rnd.uniform(0, .4)) for i in range(4)]
    spots += [(iy - .07 + rnd.uniform(-.05, .08), 1.2 + .72 * i) for i in range(6)]
    for i, (y, z) in enumerate(spots):
        hw, hh, ang = rnd.uniform(.12, .2), rnd.uniform(.1, .17), rnd.uniform(0, math.pi)
        ring = [V((X1, y + math.cos(ang) * dx - math.sin(ang) * dz, z + math.sin(ang) * dx + math.cos(ang) * dz))
                for dx, dz in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        k.prism(ring, [p + V((.2 if i % 3 else .15, 0, 0)) for p in ring], (GREEN_D, GREEN, GREEN_L)[i % 3], capA=False)
    k.tag = "front"                                              # a downpipe down the tower flank
    k.box(7.6, 7.72, TY1 - 1.1, TY1 - .98, .9, 12.0, METAL_D)
    k.tag = None


def make(hidden=()):
    k = Church(10.0, 20.0, hidden, floors=(FL,))
    nave_walls(k)
    tower(k)
    apse(k)
    roofs(k)
    interior(k)
    return k


# ---------------------------------------------------------------- slate skin and UVs
def slate_skin():
    """tex_ch_slate: rows of slates 0.25 m high, 0.25 m wide (2 m tile), calm tones, dark gaps."""
    S = T.SIZE
    rng = np.random.default_rng(7)
    g = 0.5 * T.noise(rng, 4, 4) + 0.5 * T.noise(rng, 24, 24)
    rgb = np.ones((S, S, 3)) * np.array((78, 84, 94)) * (0.94 + 0.08 * g)[..., None]
    height = np.zeros((S, S))
    for r in range(8):
        off = 16 if r % 2 else 0
        y0 = r * 32
        for c in range(-1, 9):
            xs = np.arange(c * 32 + off + 1, c * 32 + off + 31) % S
            rgb[y0 + 2:y0 + 32, xs] *= rng.uniform(.93, 1.07)
            rgb[y0:y0 + 32, (c * 32 + off) % S] *= .6
            height[y0:y0 + 32, (c * 32 + off) % S] -= 1
        rgb[y0:y0 + 2, :] *= .55
        height[y0:y0 + 2, :] -= 1
    K.custom_skin("tex_ch_slate", rgb, height, K.WORK)


def reuv_slate(ob):
    """After T.apply: slate faces get UVs along their own slope (u horizontal, v up the roof), 2 m per tile."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name != "tex_ch_slate" or f.normal.z < .2:
            continue
        u = f.normal.cross(V((0, 0, 1))).normalized()
        v = f.normal.cross(u).normalized()
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = (p.dot(u) / T.TILE, p.dot(v) / T.TILE)


PRE, POST = (slate_skin,), (reuv_slate,)
ENTRY = (V((3.0, 18.0, 0)), V((7.0, 20.2, 4.5)))


# ---------------------------------------------------------------- damage decals (kit_decals; Blender world coordinates)
# Wall planes: nave sides x = 0.75 ("-x") and 9.25 ("+x"), inner faces x = 1.25 ("+x") and 8.75 ("-x"); tower front y = 19.2 ("+y"),
# tower flanks x = 2.5 ("-x") and 7.5 ("+x"); gable pieces beside the tower y = 14.2 ("+y"); chancel wall y = 3.3 ("-y") outside /
# 3.8 ("+y") inside; apse back face y = 0.15 ("-y"). Windows sit in the bays between the buttresses (BAYS), 1.2 m wide.
RUST = ((132, 100, 76), (118, 92, 70), (146, 114, 88))


def _soot(c):
    """Smoke smear hanging from the top edge: ragged lower edge, dark core, paler halo."""
    w, h = c.w, c.h
    prof = DC._noise(c.rng, 7, 1, w, h)
    bell = np.clip(1 - np.abs(c.x / w * 2 - 1) ** 3, 0, 1)
    edge = (c.y - h * (.25 + .7 * prof) * (.35 + .65 * bell)) / h + (c.noise(14) - .5) * .35
    ok = (c.x > 3) & (c.x < w - 4) & (edge < 0)
    c.put(ok, (96, 90, 82))
    c.put(ok & (edge < -.1), (52, 48, 44))
    c.put(ok & (edge < -.1) & (c.noise(8) > .6), (36, 33, 31))


DECALS = {
    "soot": (256, 192, _soot),
    "wet": (192, 192, lambda c: DC.stain(c, (46, 52, 60))),
    "lichen": (192, 192, lambda c: DC.stain(c, (104, 120, 106))),
    "damp": (192, 192, lambda c: DC.stain(c, (150, 156, 138))),
    "sootr": (192, 192, lambda c: DC.stain(c, (30, 32, 36))),
    "wet2": (192, 192, lambda c: DC.stain(c, (52, 58, 66))),
    "sootr2": (192, 192, lambda c: DC.stain(c, (34, 36, 40))),
    "damp2": (192, 192, lambda c: DC.stain(c, (154, 160, 142))),
    "lichen2": (192, 192, lambda c: DC.stain(c, (110, 124, 108))),
    "moss2": (384, 128, DC.moss),
    "moss3": (384, 128, DC.moss),
    "rust_m": (128, 256, lambda c: DC.rust(c, 1, edge=True, colours=RUST)),
}


def damage(p):
    W = lambda name, face, plane, a0, a1, z0, z1, **kw: p.wall(name, face, plane, a0, a1, z0, z1, **kw)
    C = lambda name, face, plane, a, z, da, dz, **kw: p.crack(name, face, plane, a, z, da, dz, **kw)
    bay = lambda i: (BAYS[i] + .24, BAYS[i + 1] - .24)           # free wall between two buttresses

    def slope(name, side, y0, y1, s0, s1, **kw):                 # nave roof: s 0 = eave, 1 = ridge
        P = lambda s, y: V((EAVE_X + 4.7 * s if side == "L" else 10 - EAVE_X - 4.7 * s, y, EAVE_Z + 3.75 * s))
        n = V((-3.75 if side == "L" else 3.75, 0, 4.7)).normalized()
        up = (P(1, 0) - P(0, 0)).normalized()
        p.add((P(s0, y0) + P(s1, y1)) / 2, n, up.cross(n), up, y1 - y0, (P(s1, y0) - P(s0, y0)).length, name, **kw)

    cs = (V((2.2, YF1 - .3, 12.1)), V((7.8, YF1 - .3, 12.1)), V((7.8, TY1 + .3, 12.1)), V((2.2, TY1 + .3, 12.1)))

    def tpanel(name, i, du, tv, w, h, **kw):                     # tower roof panel i, du m along the eave from its middle
        P0, P1, ap = cs[i], cs[(i + 1) % 4], V((5.0, 16.7, 14.5))
        m = (P0 + P1) / 2
        n = (P1 - P0).cross(ap - P0).normalized()
        n = n if n.z > 0 else -n
        up = (ap - m).normalized()
        p.add(m.lerp(ap, tv) + (P1 - P0).normalized() * du, n, up.cross(n), up, w, h, name, **kw)

    ctr = lambda i: (BAYS[i] + BAYS[i + 1]) / 2
    above = lambda i, name, face, plane, **kw: W(name, face, plane, ctr(i) - .85, ctr(i) + .85, 6.55, 6.95, **kw)   # over a window apex

    # nave +X side (the ivy wall): plaster fallen at the foot, brick showing over some windows
    # (z stays under 6.95 above the windows: the roof overhang is there; the frame apex tops out at 6.5)
    W("base_brick", "+x", X1, *bay(0), .93, 1.5)
    above(0, "top_brick", "+x", X1)
    W("damp", "+x", X1, *bay(1), .93, 1.5)
    W("moss2", "+x", X1, *bay(2), .93, 1.5)
    above(2, "top_brick", "+x", X1, mirror=True)
    C("crack_a", "+x", X1, BAYS[1] + .45, 1.45, .8, -.5)
    above(3, "top_brick", "+x", X1)
    # nave -X side: a different cluster
    W("moss", "-x", .75, *bay(0), .93, 1.45)
    W("base_brick", "-x", .75, *bay(1), .93, 1.4, mirror=True)
    above(1, "top_brick", "-x", .75, mirror=True)
    W("damp2", "-x", .75, *bay(2), .93, 1.5)
    W("base_conc", "-x", .75, *bay(3), .93, 1.5)
    above(3, "top_brick", "-x", .75)
    # tower front: cornice plaster gone, a hole beside the door, a crack beside the slit
    W("top_brick", "+y", TY1, 3.3, 6.7, 11.3, 11.85)
    W("blob_brick", "+y", TY1, 3.15, 3.9, .93, 1.9)
    W("moss", "+y", TY1, 6.1, 6.9, .93, 1.4)
    C("crack_b", "+y", TY1, 3.15, 4.3, .75, 1.3)
    W("blob_brick", "+y", TY1, 6.15, 6.85, 1.6, 2.5, vflip=True)
    W("damp", "+y", TY1, 6.1, 6.9, 3.4, 4.5)
    # tower +X flank
    W("top_brick", "+x", TX1, 14.4, 17.9, 11.3, 11.85)
    W("base_brick", "+x", TX1, 14.4, 17.8, .93, 1.95)
    W("blob_brick", "+x", TX1, 14.4, 16.0, 3.9, 6.0)
    C("crack_a", "+x", TX1, 16.2, 4.1, 1.3, 1.9)
    W("drips_w", "+x", TX1, 14.4, 15.7, 9.0, 11.0)
    W("rust_m", "+x", TX1, 17.62, 18.07, 4.7, 6.2, mirror=True)
    W("moss", "+x", TX1, 14.4, 16.2, 2.0, 2.6)
    # tower -X flank
    W("top_brick", "-x", TX0, 14.4, 17.9, 11.3, 11.85, mirror=True)
    W("blob_brick", "-x", TX0, 17.0, 18.2, 4.0, 6.0)
    W("base_brick", "-x", TX0, 14.4, 18.0, .93, 1.9, mirror=True)
    C("crack_b", "-x", TX0, 17.9, 4.0, -1.4, 1.9)
    W("damp2", "-x", TX0, 14.4, 15.7, 8.6, 11.0)
    W("moss3", "-x", TX0, 15.0, 18.0, .93, 1.5)
    # tower rear face, above the nave gable (seen from the roof side)
    W("top_brick", "-y", YF1, 3.0, 7.0, 11.3, 11.85)
    # front gable pieces either side of the tower
    W("blob_brick", "+y", YF1, 1.4, 2.4, 4.0, 6.4)
    W("base_brick", "+y", YF1, 1.4, 2.4, .93, 1.8)
    W("top_brick", "+y", YF1, 7.6, 8.7, 5.9, 7.2, mirror=True)
    W("moss2", "+y", YF1, 7.6, 8.7, .93, 1.4)
    C("crack_a", "+y", YF1, 7.65, 2.0, 1.0, 1.6)
    # chancel wall above the apse, apse back
    W("blob_brick", "-y", YR0, 2.0, 3.3, 6.1, 7.4)
    W("top_brick", "-y", YR0, 6.5, 8.1, 7.5, 8.2, mirror=True)
    W("base_brick", "-y", .15, 3.45, 4.5, .93, 1.9)
    W("moss3", "-y", .15, 5.5, 6.55, .93, 1.4)
    C("crack_b", "-y", .15, 5.55, 2.4, 1.0, 1.9)
    # inside: soot under the roof hole on both long walls and the gables, plaster gone below the sills, rain on the floor
    W("soot", "+x", XI0, 8.2, 11.4, 6.3, 7.4)
    W("soot", "-x", XI1, 8.4, 11.2, 6.3, 7.4, mirror=True)
    W("soot", "+y", YR1, 1.4, 3.3, 5.8, 7.4)
    W("soot", "-y", YF0, 1.4, 2.45, 5.8, 7.4)
    W("soot", "-y", YF0, 7.5, 8.6, 5.8, 7.4, mirror=True)
    W("blob_brick", "+x", XI0, 5.55, 6.75, 1.6, 3.0)
    W("blob_brick", "-x", XI1, 8.15, 9.35, 2.4, 3.8, vflip=True)
    W("top_brick", "+x", XI0, 6.9, 8.2, 6.4, 7.2)
    W("damp2", "+x", XI0, 8.15, 9.35, 3.2, 4.6)
    W("damp", "-x", XI1, 5.55, 6.75, 2.6, 4.0)
    for name, x0, x1, y0, y1, turn in (("damp", 4.2, 5.8, 4.4, 6.2, 0), ("wet", 4.2, 5.8, 9.2, 10.8, 1),
                                       ("lichen", 4.4, 5.6, 6.8, 7.8, 2), ("moss", 4.3, 5.7, 11.6, 12.4, 0)):
        p.flat(name, x0, x1, y0, y1, FL, turn=turn)
    # slate: dark soot round the hole, wet patches, lichen, moss along the eaves (edges inset: a ray at the border misses)
    slope("sootr", "L", 7.3, 9.4, .1, .27)
    slope("sootr2", "R", 8.0, 9.7, .12, .5, vflip=True)
    slope("wet", "L", 4.0, 6.7, .35, .8)
    slope("wet2", "L", 11.0, 13.2, .2, .5, mirror=True)
    slope("wet", "R", 3.8, 7.5, .3, .78, vflip=True)
    slope("wet2", "R", 12.4, 13.6, .5, .9)
    slope("lichen", "L", 4.2, 5.5, .08, .4)
    slope("lichen2", "R", 12.3, 13.6, .08, .35, mirror=True)
    slope("moss", "L", 3.2, 8.2, .02, .12)
    slope("moss2", "R", 9.9, 13.0, .02, .12)
    slope("moss3", "R", 3.4, 7.6, .02, .12, mirror=True)
    slope("moss", "L", 10.5, 13.6, .02, .12, mirror=True)
    tpanel("moss", 2, 0.0, .11, 3.4, .6)
    tpanel("wet", 2, 0.0, .27, 1.4, 1.0)
    tpanel("moss2", 3, 0.0, .11, 3.4, .6)
    tpanel("lichen2", 1, 0.0, .2, 1.6, .9)
    tpanel("moss3", 1, 0.0, .11, 3.4, .6, mirror=True)


# ---------------------------------------------------------------- build
VIEWS = (("left", (1, 0, 0)), ("front", (0, 1, 0)), ("rear", (0, -1, 0)), ("top", (.001, 0, 1)),
         ("hero", (1, 1.3, .7)), ("hero2", (-1, -1.3, .7)))


def run(damage=damage):
    out_id = "kit_border_church"
    pp = dict(pre=PRE, post=POST)
    bounds = K.build(out_id, make, SKIN_OF, (1, 1.3, .7), VIEWS, damage=damage, decals=DECALS if damage else None, **pp)
    cut = lambda tag, hidden, d, b=bounds, roll=0: K.review_cut(out_id, make, SKIN_OF, tag, hidden, d, b, roll, **pp)
    cut("plan", {"roof", "plan"}, (.001, 0, 1))
    cut("inside", {"roof", "front"}, (0, 1.0, 1.1))
    cut("inside2", {"roof", "front"}, (-1, .8, .9))
    cut("entry", set(), (-.5, 1, .3), ENTRY)
    cut("tower", set(), (-.6, 1, .25), (V((1.5, 13.0, 0)), V((8.5, 20.2, 14.6))))
    K.review_col(out_id, make, "col_plan", (.001, 0, 1), bounds)
    K.review_col(out_id, make, "col_hero", (1, 1.3, .7), bounds)


if __name__ == "__main__":
    run()
