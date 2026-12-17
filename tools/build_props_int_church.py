"""Church fittings of catalog E10 (designer's sheet catalog_e10_church_fittings, local reference): pew, pew_smashed, altar,
pulpit, font, candle_stand, organ (+ organ_closed), cross. Imported by build_props_int_signals.py, which owns the build loop and
the E9 props; the helpers defined here (group, wrap_loft, lathe_f, extrude_yz, ...) are shared with it.

Metres, Z up, origin at the floor centre, lowest point z = 0, +Y is the front: the seating side of the pews, the altar front
(the steps), the organ keyboard, the font and candle stand have no front; the pulpit stair climbs from -X to the bowl at +X.
No lettering, numerals or religious text anywhere; the cross is a plain wooden cross.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Vector

import build_props_common as C
import prop_textures as T
from build_ak import obj, skin
from build_props_road import solid, tube_path

# ---------------------------------------------------------------- skins (low contrast, name prefix tex_ig_)
T.SKINS["tex_ig_wood"] = ((118, 82, 54), (
    ((132, 94, 62), 0.30, 2, 60, 0.30), ((92, 62, 40), 0.22, 3, 46, -0.40), ((150, 128, 100), 0.05, 3, 7, 0.0),
    ((70, 50, 36), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ig_wood_dark"] = ((90, 62, 42), (
    ((102, 72, 50), 0.30, 2, 60, 0.30), ((66, 46, 32), 0.24, 3, 46, -0.40), ((120, 100, 78), 0.04, 3, 7, 0.0),
    ((50, 36, 26), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ig_wood_light"] = ((150, 112, 78), (
    ((164, 126, 90), 0.30, 2, 60, 0.30), ((118, 86, 58), 0.22, 3, 46, -0.40), ((90, 66, 46), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ig_wood_grey"] = ((140, 126, 104), (
    ((154, 140, 116), 0.30, 2, 60, 0.30), ((102, 90, 72), 0.24, 3, 46, -0.45), ((76, 66, 50), 0.04, 6, 20, -0.70)))
T.SKINS["tex_ig_stone"] = ((150, 148, 140), (
    ((164, 162, 154), 0.30, 3, 3, 0.20), ((124, 122, 114), 0.24, 4, 4, -0.30), ((116, 126, 104), 0.03, 5, 5, 0.0),
    ((96, 92, 84), 0.04, 3, 12, -0.50)))
T.SKINS["tex_ig_stone_l"] = ((172, 170, 162), (
    ((184, 182, 174), 0.30, 3, 3, 0.20), ((146, 144, 136), 0.24, 4, 4, -0.30), ((128, 134, 112), 0.03, 5, 5, 0.0)))
T.SKINS["tex_ig_stone_d"] = ((124, 122, 114), (
    ((136, 134, 126), 0.30, 3, 3, 0.20), ((100, 98, 90), 0.24, 4, 4, -0.30), ((96, 108, 84), 0.04, 5, 5, 0.0)))
T.SKINS["tex_ig_iron"] = ((66, 62, 58), (
    ((78, 74, 68), 0.30, 3, 3, 0.20), ((50, 46, 42), 0.22, 4, 4, -0.20), ((124, 80, 56), 0.06, 6, 8, -0.50)))

WOOD, WOOD_D, WOOD_L = C.WOOD, C.WOOD_D, C.WOOD_L
ST, ST_L, ST_D = C.CONCRETE, C.CONCRETE_L, C.CONCRETE_D
IRON, WAX, WAX_L, BLACK = C.METAL, C.WHITE, C.WHITE_L, C.BLACK
BRASS = (0, 3)


# ---------------------------------------------------------------- helpers (shared with build_props_int_signals)

def group(parts, name, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Joins parts built round a local origin, then turns the lot (Euler degrees) and moves it to pos."""
    ob = C.join_all(name, parts)
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.location = pos
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return ob


def ring_loft(name, rings, color, caps=True):
    bm = bmesh.new()
    skin(bm, rings, caps=caps)
    return obj(name, bm, color)


def wrap_loft(name, rings, color):
    """A closed hoop: the rings join in a cycle (a torus-like solid, no end caps)."""
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vr[0])
    for k in range(len(vr)):
        a, b = vr[k], vr[(k + 1) % len(vr)]
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return obj(name, bm, color)


def circ(c, r, z, sides, rot0=0.0):
    return [Vector((c[0] + math.cos(2 * math.pi * (i + .5) / sides + rot0) * r, c[1] + math.sin(2 * math.pi * (i + .5) / sides + rot0) * r, z))
            for i in range(sides)]


def lathe_f(name, prof, sides, color, c=(0, 0, 0)):
    """Solid of revolution round a vertical axis through c, prof = [(radius, height)] bottom up, closed by end caps."""
    return ring_loft(name, [circ(c, r, c[2] + z, sides) for r, z in prof], color)


def lathe_wrap(name, prof, sides, color, c=(0, 0, 0)):
    """A hollow (thin-walled) revolved shape: prof is a closed loop of (radius, height)."""
    return wrap_loft(name, [circ(c, r, c[2] + z, sides) for r, z in prof], color)


def oct_ring(flat, z, c=(0, 0, 0)):
    """Regular octagon, `flat` across the flats, flats facing +-X and +-Y."""
    return circ(c, flat / 2 / math.cos(math.pi / 8), z, 8)


def extrude_yz(name, pts, x0, x1, color):
    """A side-view outline (y, z) extruded across from x0 to x1."""
    bm = bmesh.new()
    skin(bm, [[Vector((x, y, z)) for y, z in pts] for x in (x0, x1)])
    return obj(name, bm, color)


def bar(name, a, b, r, color, sides=3):
    return tube_path(name, [a, b], r, color, sides)


def board(name, a, b, w, t, color, up=(0, 0, 1), jag=0.0, seed=0):
    """A board from a to b (centre line), w wide along (axis x up) and t thick; jag scatters the corners along the axis
    (snapped, splintered ends). up=(0,0,1) lies flat, up=(0,1,0) stands on edge."""
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    side = ax.cross(Vector(up))
    if side.length < 1e-4:
        side = ax.cross(Vector((0, 1, 0)))
    side.normalize()
    deep = ax.cross(side).normalized()
    rnd = random.Random(seed)
    ring = lambda p: [p + side * sx * w / 2 + deep * sy * t / 2 + (ax * rnd.uniform(-jag, jag) if jag else Vector())
                      for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm = bmesh.new()
    skin(bm, [ring(a), ring(b)])
    return obj(name, bm, color)


def face_poly(name, pts_uv, phi_deg, apothem, t, color, c=(0, 0, 0)):
    """A thin plate on the face of an octagon whose outward normal is at phi (0 = +X): outline (u along the face, v = height)."""
    phi = math.radians(phi_deg)
    tan = Vector((-math.sin(phi), math.cos(phi), 0))
    nor = Vector((math.cos(phi), math.sin(phi), 0))
    ring = lambda off: [Vector((c[0], c[1], 0)) + tan * u + nor * off + Vector((0, 0, v)) for u, v in pts_uv]
    bm = bmesh.new()
    skin(bm, [ring(apothem - .004), ring(apothem + t)])
    return obj(name, bm, color)


def loop_tube(name, pts, r, sides, color):
    """A closed hoop of round bar through the points (the loops of a tubular frame), the points lie in the YZ plane."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
        u = d.cross(Vector((1, 0, 0))).normalized()
        v = d.cross(u)
        rings.append([p + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * (k + .5) / sides for k in range(sides))])
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    for k in range(len(vr)):
        a, b = vr[k], vr[(k + 1) % len(vr)]
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    return obj(name, bm, color)


def twist_bar(name, z0, z1, half, n, turn_deg, color, c=(0, 0, 0)):
    """A square bar twisted about the Z axis (the wrought-iron stem): n rings turning turn_deg in all."""
    rings = []
    for i in range(n):
        t = i / (n - 1)
        a0 = math.radians(turn_deg * t)
        rings.append([Vector((c[0] + math.cos(a0 + k * math.pi / 2 + math.pi / 4) * half * 1.414,
                              c[1] + math.sin(a0 + k * math.pi / 2 + math.pi / 4) * half * 1.414, z0 + (z1 - z0) * t)) for k in range(4)])
    return ring_loft(name, rings, color)


# ---------------------------------------------------------------- 1 pew

PEW_END = [(-.45, 0), (.34, 0), (.34, .50), (.28, .58), (.14, .58), (-.10, .60), (-.10, .90), (-.14, .95), (-.22, .96),
           (-.30, .95), (-.30, .12), (-.45, .12)]


def pew_end(name, x):
    return extrude_yz(name, PEW_END, x - .03, x + .03, WOOD_D)


def pew():
    """Church pew 2.2 long (X), 0.8 deep, 0.96 tall; the seat faces +Y. Two solid ends (a tall back stile, an armrest with a scroll
    at the front, a kneeler foot behind), a panelled back (capped top rail, two recessed panels, a low rail), a seat board on a
    front apron, a stretcher near the floor and a kneeler board behind the back."""
    p = [pew_end("endL", -1.07), pew_end("endR", 1.07)]
    p.append(C.block("toprail", (0, -.21, .90), (2.08, .075, .06), WOOD_D))
    p.append(C.block("cap", (0, -.21, .945), (2.14, .105, .03), WOOD_L))
    p.append(C.block("lowrail", (0, -.21, .255), (2.08, .06, .07), WOOD_D))
    for s in (-1, 1):
        p.append(C.block(f"endstile{s}", (s * 1.0, -.21, .575), (.075, .06, .66), WOOD_D))
        p.append(C.block(f"panel{s}", (s * .5, -.225, .575), (.94, .03, .62), WOOD))
    p.append(C.block("midstile", (0, -.21, .575), (.07, .06, .66), WOOD_D))
    p.append(C.block("seat", (0, .04, .445), (2.08, .45, .035), WOOD_L))
    p.append(C.block("apron", (0, .265, .40), (2.08, .04, .09), WOOD_D))
    p.append(C.block("stretch", (0, .2, .13), (2.08, .05, .05), WOOD_D))
    p.append(C.block("kneeler", (0, -.37, .06), (2.08, .15, .12), WOOD_L))
    return C.join_all("pew", p)


def pew_smashed():
    """The pew wrecked: the left end and the left half of the back still stand, the top rail and panel sag toward the middle, the
    seat board snapped, the right end fallen inward onto its stile, and planks, a panel and splinters strewn across the floor."""
    p = [pew_end("endL", -1.07)]
    fall = group([pew_end("endR_fallen", 0)], "endR_fallen", pos=(1.1, .05, .02), rot=(0, -66, 6))
    p.append(fall)
    p.append(board("toprail_L", (-1.04, -.21, .90), (-.1, -.17, .66), .07, .06, WOOD_D, up=(0, 1, 0), jag=.03, seed=1))
    p.append(board("cap_L", (-1.07, -.21, .945), (-.45, -.2, .84), .10, .03, WOOD_L, up=(0, 0, 1), jag=.03, seed=2))
    p.append(board("panel_L", (-.95, -.225, .57), (-.2, -.19, .42), .5, .03, WOOD, up=(0, 1, 0), jag=.035, seed=3))
    p.append(board("stile_L", (-1.0, -.21, .25), (-1.0, -.21, .88), .075, .06, WOOD_D, up=(0, 1, 0), jag=.02, seed=4))
    p.append(board("lowrail_L", (-1.04, -.2, .255), (-.35, -.2, .255), .07, .06, WOOD_D, up=(0, 1, 0), jag=.03, seed=5))
    p.append(board("seat_L", (-1.04, .04, .445), (-.15, .06, .40), .45, .035, WOOD_L, jag=.035, seed=6))
    p.append(board("apron_L", (-1.04, .265, .40), (-.4, .28, .37), .09, .04, WOOD_D, up=(0, 1, 0), jag=.02, seed=7))
    p.append(board("kneeler_L", (-1.04, -.37, .06), (-.2, -.37, .06), .15, .12, WOOD_L, jag=.03, seed=8))
    # fallen pieces on the floor
    p.append(board("seat_R", (.1, .36, .03), (.82, .12, .16), .42, .035, WOOD_L, jag=.04, seed=9))
    p.append(board("apron_R", (.3, .58, .03), (1.0, .5, .035), .09, .04, WOOD_D, up=(0, 0, 1), jag=.03, seed=10))
    p.append(board("kneeler_R", (.3, -.42, .06), (1.0, -.33, .07), .15, .12, WOOD_L, jag=.03, seed=11))
    p.append(board("lowrail_R", (-.05, .0, .03), (.75, -.12, .035), .06, .06, WOOD_D, up=(0, 0, 1), jag=.03, seed=12))
    p.append(board("panel_R1", (.1, -.18, .05), (.62, -.32, .06), .32, .03, WOOD, jag=.05, seed=13))
    p.append(board("panel_R2", (.55, .22, .04), (.98, .1, .05), .26, .03, WOOD, jag=.05, seed=14))
    p.append(board("toprail_R", (.2, .42, .035), (.9, .56, .04), .07, .06, WOOD_D, up=(0, 0, 1), jag=.04, seed=15))
    p.append(board("stretch_R", (-.7, .5, .03), (-.15, .42, .03), .05, .05, WOOD_D, up=(0, 0, 1), jag=.03, seed=16))
    for k, (a, b) in enumerate((((-.5, .35, .02), (-.3, .46, .025)), ((.0, .5, .02), (.2, .43, .03)), ((.62, .35, .03), (.75, .5, .025)),
                                ((-.2, -.25, .02), (-.05, -.33, .02)))):
        p.append(board(f"splinter{k}", a, b, .04, .015, WOOD_L, jag=.012, seed=20 + k))
    return C.join_all("pew_smashed", p)


# ---------------------------------------------------------------- 3 altar

def altar():
    """Stone altar 1.74 x 0.9 x 1.0: two steps (2.0 wide) that run out to the front (+Y), a plain block with a raised border on its
    front face and a slightly overhanging worn slab on top."""
    p = [solid("step1", (0, .175, .06), (2.0, 1.35, .12), ST_D, jit=.008, seed=1),
         solid("step2", (0, .075, .18), (1.84, 1.05, .12), ST, jit=.008, seed=2),
         solid("block", (0, 0, .56), (1.6, .8, .64), ST, jit=.006, seed=3),
         solid("slab", (0, 0, .94), (1.74, .9, .12), ST_L, jit=.007, seed=4)]
    y = .405
    p.append(C.block("bord_top", (0, y, .755), (1.16, .02, .05), ST_D))
    p.append(C.block("bord_bot", (0, y, .385), (1.16, .02, .05), ST_D))
    for s in (-1, 1):
        p.append(C.block(f"bord{s}", (s * .555, y, .57), (.05, .02, .42), ST_D))
    for k, (x, yy, yaw) in enumerate(((.7, .78, 30), (-.75, .8, -20))):
        p.append(solid(f"chip{k}", (x, yy, .125), (.14, .1, .05), ST_D, rot=(0, 3, yaw), jit=.012, seed=10 + k))
    return C.join_all("altar", p)


# ---------------------------------------------------------------- 4 pulpit

P_FLAT, P_CX, P_XF, P_FLOOR, P_STEPS = 1.15, .375, -.95, 1.7, 10


def pulpit():
    """Octagonal pulpit 1.9 (X, with the stair) x 1.15 x 2.6: a stone stem on a flared foot with a flared capital, a hollow wooden
    bowl (tapered foot, moulded cap, pointed-arch panels with a slit on seven faces, a dark door in the stair face) and a steep
    ten-step stair with closed risers, two plank stringers, newels, balusters and a handrail on each side, climbing from the foot
    at -X to the bowl floor at z = 1.7. Too steep to walk (no collision boxes)."""
    cx = P_CX
    p = [lathe_f("stem", [(.40, 0), (.40, .12), (.32, .18), (.27, .28), (.27, 1.12), (.33, 1.2), (.40, 1.26), (.42, 1.32)], 8, ST, c=(cx, 0, 0))]
    shell = [(.70, 1.32), (1.0, 1.52), (1.15, 1.64), (1.15, 2.46), (1.07, 2.46), (1.07, 1.78), (.92, 1.66), (.60, 1.40)]
    p.append(wrap_loft("bowl", [oct_ring(f, z, (cx, 0)) for f, z in shell], WOOD))
    p.append(ring_loft("floor", [oct_ring(.98, 1.66, (cx, 0)), oct_ring(.98, 1.72, (cx, 0))], WOOD_L))
    p.append(wrap_loft("rim", [oct_ring(f, z, (cx, 0)) for f, z in ((1.26, 2.46), (1.26, 2.60), (1.0, 2.60), (1.0, 2.46))], WOOD_L))
    a0 = P_FLAT / 2
    arch = [(-.15, 1.86), (.15, 1.86), (.15, 2.28), (.07, 2.40), (0, 2.45), (-.07, 2.40), (-.15, 2.28)]
    slit = [(-.022, 1.98), (.022, 1.98), (.022, 2.24), (-.022, 2.24)]
    for k in range(8):
        phi = 45 * k
        if phi == 180:                                                                   # the stair face: a dark doorway
            p.append(face_poly("door", [(-.2, 1.72), (.2, 1.72), (.2, 2.38), (-.2, 2.38)], phi, a0, .014, BLACK, (cx, 0)))
            continue
        p.append(face_poly(f"arch{k}", arch, phi, a0, .014, WOOD_D, (cx, 0)))
        p.append(face_poly(f"slit{k}", slit, phi, a0 + .014, .006, BLACK, (cx, 0)))
    # the stair
    run, w = .75, .55
    rise = P_FLOOR / P_STEPS
    for i in range(P_STEPS):
        x0 = P_XF + i * run / (P_STEPS - 1) * .92
        z = (i + 1) * rise
        p.append(C.block(f"tread{i}", (x0 + .10, 0, z - .02), (.20, w, .04), WOOD_L))
        p.append(C.block(f"riser{i}", (x0 + .01, 0, z - rise / 2 - .02), (.02, w - .02, rise - .04), WOOD))
    xe = cx - a0 + .02
    for s in (-1, 1):
        y = s * .285
        p.append(board(f"stringer{s}", (P_XF + .06, y, .05), (xe, y, P_FLOOR - .1), .2, .04, WOOD_D, up=(0, 1, 0)))
        r0, r1 = (P_XF + .04, y, .98), (xe - .02, y, P_FLOOR + .78)
        p.append(board(f"handrail{s}", r0, r1, .05, .06, WOOD_L, up=(0, 1, 0)))
        p.append(C.block(f"newel_foot{s}", (P_XF + .04, y, .55), (.07, .07, 1.1), WOOD_D))
        p.append(C.block(f"newel_top{s}", (xe - .02, y, P_FLOOR + .44), (.07, .07, .88), WOOD_D))
        for j in range(4):
            x = P_XF + .17 + j * .15
            zr = r0[2] + (x - r0[0]) / (r1[0] - r0[0]) * (r1[2] - r0[2])
            zs = (x - P_XF) / (xe - P_XF) * (P_FLOOR - .1) + .05 + .1
            p.append(C.block(f"bal{s}{j}", (x, y, (zr + zs) / 2), (.03, .03, zr - zs), WOOD_D))
    return C.join_all("pulpit", p)


# ---------------------------------------------------------------- 5 font

def font():
    """Stone font 0.7 across x 1.0 tall: a stepped octagonal foot, a shaft with eight pointed-arch niches, a collar, a flaring bowl
    with a thick rim, a wooden lid (low dome) and a small iron grab ring on top."""
    prof = [(.30, 0), (.30, .06), (.265, .09), (.265, .12), (.185, .15), (.165, .21), (.165, .47), (.19, .51), (.205, .56), (.205, .60),
            (.27, .67), (.335, .80), (.365, .86), (.375, .93), (.345, .93)]
    p = [lathe_f("stone", prof, 8, ST)]
    a = .165 * math.cos(math.pi / 8)
    niche = [(-.05, .24), (.05, .24), (.05, .38), (.0, .44), (-.05, .38)]
    for k in range(8):
        p.append(face_poly(f"niche{k}", niche, 45 * k, a, .008, ST_D))
    p.append(lathe_f("lid", [(.345, .925), (.345, .95), (.31, .96), (.20, .985), (.12, 1.0), (.10, 1.0)], 8, WOOD))
    p.append(tube_path("ring", [(-.06, 0, 1.0), (-.06, 0, 1.04), (.06, 0, 1.04), (.06, 0, 1.0)], .009, IRON, 4))
    return C.join_all("font", p)


# ---------------------------------------------------------------- 6 candle stand

def candle_stand():
    """Wrought-iron candle stand 1.35 tall: four scroll legs splaying to a 0.66 foot, a plain lower shaft with a collar, a twisted
    square bar, four scroll brackets under a shallow dish 0.48 across and seven candles of different heights with wax drips and
    a puddle on the dish."""
    p = []
    leg = [(.015, .30), (.08, .21), (.17, .09), (.25, .035), (.30, .03), (.33, .065)]
    for k in range(4):
        a = math.radians(90 * k)
        p.append(tube_path(f"leg{k}", [(math.cos(a) * r, math.sin(a) * r, z) for r, z in leg], .011, IRON, 4))
    p.append(C.drum("collar_lo", (0, 0, .27), (0, 0, .31), .034, IRON, 6))
    p.append(bar("shaft_lo", (0, 0, .30), (0, 0, .46), .013, IRON, 4))
    p.append(twist_bar("twist", .46, .98, .011, 12, 540, IRON))
    p.append(bar("shaft_hi", (0, 0, .97), (0, 0, 1.16), .013, IRON, 4))
    p.append(C.drum("collar_hi", (0, 0, 1.08), (0, 0, 1.12), .032, IRON, 6))
    br = [(.012, 1.10), (.07, 1.07), (.14, 1.11), (.19, 1.18), (.205, 1.24)]
    for k in range(4):
        a = math.radians(90 * k + 45)
        p.append(tube_path(f"scroll{k}", [(math.cos(a) * r, math.sin(a) * r, z) for r, z in br], .008, IRON, 4))
    dish = [(.03, 1.205), (.14, 1.225), (.235, 1.275), (.24, 1.305), (.225, 1.305), (.22, 1.285), (.14, 1.25), (.03, 1.235)]
    p.append(lathe_wrap("dish", dish, 8, IRON))
    cand = [(0, 0, .24), (.09, .03, .15), (-.07, .08, .2), (-.05, -.09, .13), (.07, -.09, .18), (.13, .0, .1), (-.13, -.01, .14)]
    for k, (x, y, h) in enumerate(cand):
        p.append(C.drum(f"candle{k}", (x, y, 1.30), (x, y, 1.30 + h), .016, WAX, 5))
    p.append(C.drum("puddle", (0, 0, 1.30), (0, 0, 1.31), .05, WAX_L, 6))
    for k, (x, y, z, hh) in enumerate(((.0, .0, 1.50, .06), (.096, .03, 1.40, .05), (-.07, .088, 1.45, .05), (.07, -.1, 1.40, .04), (-.14, -.01, 1.37, .035))):
        p.append(C.block(f"drip{k}", (x, y, z), (.008, .008, hh), WAX_L))
    return C.join_all("candle_stand", p)


# ---------------------------------------------------------------- 7 organ

def organ(closed=False):
    """Small pipe organ / harmonium 1.16 x 0.74 x 1.2 in dark wood: side panels, back and top, a stop board (a row of ivory stop
    knobs and two slotted panels) over a cream key bank with black keys on a projecting key shelf (+Y), a tilted music desk with a
    pediment on top. Open (as drawn): the lower front shows the mechanism, two crossing lever boards, rods, a bellows box and two
    grey pedals. closed: a panelled front board covers the mechanism."""
    p = [C.block("plinth", (0, -.04, .03), (1.16, .56, .06), WOOD_D), C.block("back", (0, -.275, .53), (1.07, .03, .94), WOOD_D),
         C.block("top", (0, -.03, 1.01), (1.16, .56, .04), WOOD_L)]
    for s in (-1, 1):
        p.append(C.block(f"side{s}", (s * .5575, -.04, .53), (.045, .5, .94), WOOD))
        p.append(C.block(f"cheek{s}", (s * .5575, .325, .63), (.045, .25, .1), WOOD_D))
    p.append(C.block("stopboard", (0, .195, .82), (1.07, .03, .34), WOOD))
    for k in range(6):
        x = -.4 + .16 * k
        p.append(C.drum(f"stop{k}", (x, .21, .93), (x, .245, .93), .014, WAX, 5))
    for s in (-1, 1):
        p.append(C.block(f"vent_fr{s}", (s * .27, .21, .76), (.44, .014, .12), WOOD_L))
        p.append(C.block(f"vent{s}", (s * .27, .22, .76), (.36, .014, .05), BLACK))
    p.append(C.block("keybed", (0, .33, .62), (1.0, .26, .04), WOOD_D))
    p.append(C.block("keys", (0, .35, .65), (.88, .16, .02), WAX_L))
    for k, i in enumerate((1, 2, 4, 5, 6, 8, 9, 11, 12, 13)):
        p.append(C.block(f"black{k}", (-.44 + i * .0629, .31, .67), (.035, .1, .02), BLACK))
    p.append(C.block("lip", (0, .465, .625), (.88, .02, .05), WOOD_D))
    p.append(C.block("rail", (0, .195, .575), (1.07, .03, .08), WOOD))
    rack = Euler((math.radians(12), 0, 0)).to_matrix()
    for nm, c, sz, col in (("desk", (0, -.1, 1.115), (.78, .02, .17), WOOD), ("pediment", (0, -.1, 1.2), (.3, .02, .08), WOOD_D)):
        o = C.block(nm, (0, 0, 0), sz, col)
        o.data.transform(rack.to_4x4())
        o.location = c
        p.append(o)
    for s in (-1, 1):
        p.append(C.block(f"desk_foot{s}", (s * .3, -.1, 1.05), (.04, .06, .05), WOOD_D))
    if closed:
        p.append(C.block("front", (0, .195, .31), (1.07, .03, .5), WOOD))
        for s in (-1, 1):
            p.append(C.block(f"front_panel{s}", (s * .26, .212, .31), (.46, .012, .38), WOOD_D))
    else:
        p.append(C.block("bellows", (0, -.12, .17), (.62, .24, .22), WOOD_D))
        p.append(board("lever_a", (-.40, .08, .56), (.30, .08, .15), .09, .022, WOOD_L, up=(0, 1, 0)))
        p.append(board("lever_b", (.40, .04, .54), (-.30, .04, .16), .09, .022, WOOD_L, up=(0, 1, 0)))
        for k, x in enumerate((-.38, -.02, .36)):
            p.append(bar(f"rod{k}", (x, .14, .12), (x, .14, .55), .008, IRON))
        for s in (-1, 1):
            o = C.block(f"pedal{s}", (0, 0, 0), (.17, .22, .025), C.STEEL_L)
            o.data.transform(Euler((math.radians(-14), 0, 0)).to_matrix().to_4x4())
            o.location = (s * .15, .14, .125)
            p.append(o)
            p.append(C.block(f"pedal_post{s}", (s * .15, .02, .1), (.05, .04, .08), WOOD_D))
    return C.join_all("organ_closed" if closed else "organ", p)


# ---------------------------------------------------------------- 8 cross

def cross():
    """Plain rough wooden cross 1.5 tall and 0.9 across: a 0.11 x 0.06 upright and a 0.1 x 0.05 arm nailed across the front (+Y)
    with two nail heads and a small cleat on the back, the boards slightly crooked."""
    p = [solid("upright", (0, 0, .75), (.11, .06, 1.5), WOOD_D, jit=.006, seed=1),
         solid("arm", (0, .055, 1.12), (.9, .05, .11), WOOD, rot=(0, 0, 1.5), jit=.008, seed=2)]
    for k, x in enumerate((-.03, .03)):
        p.append(C.block(f"nail{k}", (x, .084, 1.12), (.016, .008, .016), BLACK))
    p.append(C.block("cleat", (0, -.04, 1.12), (.2, .02, .05), WOOD))
    return C.join_all("cross", p)


# ---------------------------------------------------------------- tables for the build loop

MODELS = {"pew": pew, "pew_smashed": pew_smashed, "altar": altar, "pulpit": pulpit, "font": font,
          "candle_stand": candle_stand, "organ": organ, "organ_closed": lambda: organ(True), "cross": cross}
_WOODS = {WOOD: "tex_ig_wood", WOOD_D: "tex_ig_wood_dark", WOOD_L: "tex_ig_wood_light"}
_STONES = {ST: "tex_ig_stone", ST_L: "tex_ig_stone_l", ST_D: "tex_ig_stone_d"}
SKIN_OF = {"pew": _WOODS, "pew_smashed": _WOODS, "altar": _STONES, "pulpit": {**_WOODS, **_STONES}, "font": {**_STONES, WOOD: "tex_ig_wood"},
           "candle_stand": {IRON: "tex_ig_iron"}, "organ": _WOODS, "organ_closed": _WOODS, "cross": {WOOD: "tex_ig_wood_grey", WOOD_D: "tex_ig_wood_grey"}}
HERO = {"pew": (-1.0, 1.3, .8), "pew_smashed": (-1.0, 1.3, .8), "pulpit": (-1.3, 1.1, .5), "candle_stand": (-1.0, 1.3, .5),
        "cross": (-1.0, 1.3, .3)}
