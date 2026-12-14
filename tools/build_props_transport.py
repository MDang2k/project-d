"""Builds the transport and carried props (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
handcart_loaded, cart_broken, wheelbarrow, bicycle_fallen, pram, crate_para.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_transport.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, origin at the floor centre of the whole prop, +Y is the front (the drawbar of the carts, the wheel of the
wheelbarrow, the front of the bicycle and of the pram, the side the parachute trails to). Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# two skins of our own (low contrast): painted olive boards, and the dark slate pram paint
T.SKINS["tex_tr_olive_paint"] = ((98, 102, 66), (
    ((112, 116, 78), 0.30, 3, 3, 0.20), ((82, 86, 56), 0.22, 4, 4, -0.20), ((150, 128, 96), 0.04, 6, 8, -0.50)))
T.SKINS["tex_tr_wood_grey"] = ((146, 138, 116), (
    ((160, 152, 128), 0.30, 2, 60, 0.30), ((112, 104, 84), 0.22, 3, 46, -0.40), ((86, 78, 60), 0.04, 6, 20, -0.70)))
T.SKINS["tex_tr_wood_pale"] = ((176, 166, 140), (
    ((188, 178, 152), 0.30, 2, 60, 0.30), ((138, 128, 104), 0.22, 3, 46, -0.40), ((100, 90, 70), 0.04, 6, 20, -0.70)))
T.SKINS["tex_tr_wood_brown"] = ((118, 94, 68), (
    ((132, 106, 78), 0.30, 2, 60, 0.30), ((88, 68, 48), 0.22, 3, 46, -0.40), ((62, 46, 34), 0.04, 6, 20, -0.70)))
T.SKINS["tex_tr_rust_dark"] = ((104, 62, 46), (
    ((124, 76, 52), 0.30, 4, 4, 0.20), ((72, 48, 40), 0.25, 4, 6, -0.40), ((150, 110, 76), 0.04, 6, 6, 0.0)))
T.SKINS["tex_tr_slate_paint"] = ((66, 80, 98), (
    ((78, 94, 114), 0.30, 3, 3, 0.20), ((54, 64, 80), 0.22, 4, 4, -0.20), ((124, 84, 60), 0.04, 6, 8, -0.50)))

OLIVE_P = C.OLIVE                       # painted crate boards
SLATE_P = (14, 3)                       # pram paint (a spare palette cell used only as the skin trigger)
YEL = (0, 3)
CHUTE, CHUTE_D, CHUTE_L = C.GREEN, (3, 1), (3, 2)
LEATHER = C.TIMBER                      # suitcase, saddle, grips
ROPE = C.CANVAS
IRON = C.TIMBER_D                       # rusty iron: tyres, straps
FENDER = (13, 1)

SKIN_OF = {
    "handcart_loaded": {C.WOOD_L: "tex_tr_wood_grey", C.WOOD_D: "tex_wood", C.WOOD: "tex_wood_warm"},
    "cart_broken": {C.WOOD_L: "tex_tr_wood_grey", C.WOOD: "tex_tr_wood_pale", C.TIMBER: "tex_tr_wood_brown", C.WOOD_D: "tex_wood", C.RUST: "tex_tr_rust_dark"},
    "wheelbarrow": {C.RUST: "tex_rust_red", C.WOOD_L: "tex_tr_wood_grey", C.WOOD: "tex_wood"},
    "bicycle_fallen": {},
    "pram": {SLATE_P: "tex_tr_slate_paint"},
    "crate_para": {OLIVE_P: "tex_tr_olive_paint", C.WOOD_D: "tex_wood"},
}


# ---------------------------------------------------------------- helpers

def group(parts, name, pos=(0, 0, 0), rot=(0, 0, 0), pivot=(0, 0, 0)):
    """Joins parts, turns the lot (Euler degrees) about `pivot`, then moves it by pos."""
    ob = C.join_all(name, parts)
    ob.data.transform(Matrix.Translation(-Vector(pivot)))
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.location = Vector(pivot) + Vector(pos)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return ob


def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def tube(name, pts, r, color, sides=4):
    return tube_path(name, pts, r, color, sides)


def settle(ob, floor=0.0):
    """Centres the footprint on the origin and drops the lowest point to z = floor."""
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, floor - lo.z)))
    ob.data.update()
    return ob


def torus(name, c, axis, R, w, t, seg, color):
    """A ring round `axis` through c: mean radius R, w wide along the axis, t thick radially, a rectangular section."""
    c, ax = Vector(c), Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    prof = [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)]
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        d = u * math.cos(a) + v * math.sin(a)
        rings.append([bm.verts.new(c + d * (R + dr) + ax * da) for dr, da in prof])
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(4):
            bm.faces.new((rings[i][k], rings[j][k], rings[j][(k + 1) % 4], rings[i][(k + 1) % 4]))
    return obj(name, bm, color)


def wheel(name, c, axis, R, tyre_w, tyre_t, spokes, spoke_r, hub_r, hub_w, tyre_col, spoke_col, hub_col, seg=16, dish=0.0, twist=0.0):
    """A spoked wheel: a rectangular-section tyre, round spokes from the hub, a hub drum."""
    c, ax = Vector(c), Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    parts = [torus(name + "_tyre", c, ax, R, tyre_w, tyre_t, seg, tyre_col),
             C.drum(name + "_hub", c - ax * hub_w / 2, c + ax * hub_w / 2, hub_r, hub_col, 8)]
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + twist
        d = u * math.cos(a) + v * math.sin(a)
        off = ax * (dish if k % 2 else -dish)
        parts.append(tube(f"{name}_sp{k}", [c + d * hub_r * .6 + off, c + d * (R - tyre_t / 2 + .004)], spoke_r, spoke_col, 3))
    return parts


def pillow(name, c, size, rot, color, seed, jit=.04, k_end=.8):
    """A soft lump: rounded outline, fullest in the middle, scaled by size (x, y, z), turned by Euler degrees."""
    rnd = random.Random(seed)
    m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
    hx, hy, hz = (s / 2 for s in size)
    q = [(-.6, -1), (.6, -1), (1, -.45), (1, .45), (.6, 1), (-.6, 1), (-1, .45), (-1, -.45)]

    def rr(k, z):
        return [m @ Vector((x * hx * k * rnd.uniform(1 - jit, 1 + jit), y * hy * k * rnd.uniform(1 - jit, 1 + jit), z)) + Vector(c) for x, y in q]

    return ring_loft(name, [rr(k_end, -hz), rr(1.0, -hz * .35), rr(1.0, hz * .35), rr(k_end, hz)], color)


def chair(h=.92):
    """A plain wooden chair 0.4 x 0.4, seat at 0.45, spindle-less slat back, built round the origin on its feet."""
    p = []
    for sx in (-1, 1):
        p.append(C.block(f"cf{sx}", (sx * .18, .18, .225), (.035, .035, .45), C.WOOD))
        p.append(C.block(f"cb{sx}", (sx * .18, -.18, h / 2), (.035, .035, h), C.WOOD))
        p.append(C.block(f"cs{sx}", (sx * .18, 0, .2), (.025, .36, .025), C.WOOD))
    p.append(C.block("seat", (0, 0, .465), (.41, .41, .035), C.WOOD))
    for k, z in enumerate((.6, .72, .84)):
        p.append(C.block(f"slat{k}", (0, -.18, z), (.33, .025, .07), C.WOOD))
    return p


# ---------------------------------------------------------------- handcart

def handcart_loaded():
    """Two-wheeled wooden handcart 2.2 x 1.1 x 1.5, drawbar to +Y: a plank bed (four boards a side, three at the ends, iron-strapped
    stakes) on two spoked wheels with iron tyres, two legs under the front, a bent drawbar with a crossbar, and the load: a mattress,
    a suitcase, a rolled blanket and a chair, roped down."""
    parts = []
    BY0, BY1, AY = -1.0, .4, -.3
    rnd = random.Random(3)
    parts.append(C.block("floor", (0, (BY0 + BY1) / 2, .57), (.76, BY1 - BY0, .05), C.WOOD_D))
    for s in (-1, 1):
        parts.append(C.block(f"rail{s}", (s * .3, -.175, .5), (.07, 1.45, .07), C.WOOD_D))
        for k in range(4):
            z = .64 + .0475 + k * .107
            a, b = BY0 + rnd.uniform(0, .03), BY1 - rnd.uniform(0, .03)
            parts.append(solid(f"side{s}{k}", (s * .385, (a + b) / 2, z), (.035, b - a, .095), C.WOOD_L, jit=.004, seed=10 + k + (s > 0) * 5))
        for y in (-.95, AY, .35):                                                              # stakes with an iron strap
            parts.append(C.block(f"stake{s}{y}", (s * .41, y, .86), (.04, .07, .5), C.WOOD_D))
            parts.append(C.block(f"strap{s}{y}", (s * .43, y, .78), (.015, .09, .12), C.METAL_D))
    for y, nm in ((BY1 - .0175, "f"), (BY0 + .0175, "b")):
        for k in range(3):
            parts.append(C.block(f"end{nm}{k}", (0, y, .64 + .0475 + k * .107), (.735, .035, .095), C.WOOD_L))
    parts.append(C.block("cross_f", (0, .5, .5), (.76, .07, .07), C.WOOD_D))
    parts.append(C.block("bolster", (0, AY, .44), (.72, .12, .06), C.WOOD_D))
    parts.append(C.drum("axle", (-.55, AY, .4), (.55, AY, .4), .03, C.METAL_D, 6))
    for s in (-1, 1):
        parts += wheel(f"wh{s}", (s * .46, AY, .4), (1, 0, 0), .4, .06, .035, 10, .02, .07, .13, IRON, C.WOOD, C.WOOD_D, seg=14, dish=.012)
        parts.append(C.drum(f"cap{s}", (s * .5, AY, .4), (s * .56, AY, .4), .04, C.METAL_D, 6))
        parts.append(C.beam(f"leg{s}", (s * .3, .3, .5), (s * .33, .46, 0), .055, .05, C.WOOD_D, up=(0, 1, 0)))
        parts.append(tube(f"brace{s}", [(s * .32, .4, .22), (s * .3, .0, .46)], .014, C.METAL_D, 4))
    parts.append(C.block("leg_bar", (0, .39, .22), (.66, .035, .035), C.WOOD_D))
    parts.append(tube("drawbar", [(0, .3, .5), (0, .75, .52), (0, 1.0, .56), (0, 1.15, .68), (0, 1.2, .8)], .032, C.WOOD_D, 5))
    parts.append(C.block("handle", (0, 1.2, .82), (.4, .05, .05), C.WOOD_D))
    parts.append(C.block("hook", (0, .62, .5), (.12, .03, .03), C.METAL_D))
    # the load
    parts.append(C.block("pile", (0, -.3, .8), (.68, 1.2, .4), C.KHAKI))
    parts.append(pillow("mattress", (0, -.3, .95), (.8, 1.3, .26), (0, 0, 0), C.WHITE, 5, jit=.02))
    case = [C.block("case", (0, 0, 0), (.5, .34, .15), LEATHER), C.block("seam", (0, 0, 0), (.505, .345, .015), C.TIMBER_D),
            C.block("grip", (0, .18, .0), (.12, .03, .05), C.METAL_D), C.block("latch_a", (-.14, .175, .03), (.05, .02, .05), C.METAL),
            C.block("latch_b", (.14, .175, .03), (.05, .02, .05), C.METAL)]
    parts.append(group(case, "suitcase", pos=(0, -.72, 1.17), rot=(0, 0, 12)))
    parts.append(C.drum("roll", (-.24, -.25, 1.2), (-.24, .3, 1.2), .12, C.OLIVE, 8))
    parts.append(C.drum("roll_band_a", (-.24, -.12, 1.2), (-.24, -.08, 1.2), .13, ROPE, 8))
    parts.append(C.drum("roll_band_b", (-.24, .16, 1.2), (-.24, .2, 1.2), .13, ROPE, 8))
    parts.append(group(chair(), "chair", pos=(.18, .28, .98), rot=(62, 0, 15)))
    parts.append(tube("rope_a", [(-.44, -.8, .98), (-.3, -.8, 1.2), (0, -.8, 1.3), (.3, -.8, 1.2), (.44, -.8, .98)], .014, ROPE, 4))
    parts.append(tube("rope_b", [(-.44, .1, .98), (-.3, .1, 1.18), (0, .1, 1.32), (.3, .1, 1.18), (.44, .1, .98)], .014, ROPE, 4))
    parts.append(tube("rope_c", [(-.44, -.3, .98), (-.25, -.3, 1.18), (.1, -.3, 1.36), (.3, -.3, 1.2), (.44, -.3, .98)], .014, ROPE, 4))
    return settle(C.join_all("handcart_loaded", parts))


# ---------------------------------------------------------------- broken cart

def taper(name, a, b, w0, t0, w1, t1, color, up=(1, 0, 0)):
    """A bar from a to b whose section shrinks from w0 x t0 to w1 x t1 (w along axis x up, t across): shafts and splinters."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(Vector(up))
    if side.length < 1e-4:
        side = axis.cross(Vector((0, 1, 0)))
    side.normalize()
    deep = axis.cross(side).normalized()
    ring = lambda p, w, t: [p + side * sx * w / 2 + deep * sy * t / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm = bmesh.new()
    skin(bm, [ring(a, w0, t0), ring(b, w1, t1)])
    return obj(name, bm, color)


def cart_broken():
    """Broken horse cart 3.0 x 1.9 x 1.5, shafts to +Y: an open plank bed (five floor boards with gaps, one missing and one split, three
    plank rows a side with one broken, iron-strapped stakes, a front board) tipped about 14 degrees onto the side where the wheel is gone
    and 8 degrees rear-up so the shafts rest on the ground; one wheel (1.1 m, iron tyre, 12 spokes, a proud hub) on the other side, a broken
    axle stub with an iron collar and a splintered leg on the missing-wheel side, two shafts splintered at the tips, a tail board hanging
    from one hinge at the back, and the missing wheel lying flat near the front-right corner."""
    rnd = random.Random(9)
    body = []
    Y0, Y1, HX = -.95, .95, .53
    PL = [C.WOOD_L, C.WOOD, C.TIMBER, C.WOOD_L, C.WOOD]                                          # per-plank colour: three weathered wood skins
    FZ = .72
    PITCH, ROLL = 14, 14                                                                         # rear-up and tip toward the missing wheel (degrees)
    # floor: five boards with gaps; the middle one is gone but for its ends, the next is split with the rear half sagging
    for i, (xc, w) in enumerate(((-.405, .19), (-.195, .19), (.02, .2), (.225, .17), (.415, .17))):
        rj = lambda r: rnd.uniform(-r, r)
        if i == 2:
            body.append(solid("fl2a", (xc, -.78, FZ), (w, .34, .04), PL[1], rot=(0, 0, 2), jit=.008, seed=42))
            body.append(solid("fl2b", (xc, .8, FZ), (w, .3, .04), PL[1], rot=(0, 0, -3), jit=.008, seed=43))
        elif i == 3:
            body.append(solid("fl3a", (xc, -.42, FZ - .02), (w, .96, .04), PL[2], rot=(-5, 0, 1), jit=.01, seed=44))
            body.append(solid("fl3b", (xc, .55, FZ), (w, .75, .04), PL[0], rot=(0, 0, 1), jit=.008, seed=45))
        elif i == 1:
            body.append(solid("fl1a", (xc, -.15, FZ), (w, 1.5, .04), PL[0], rot=(0, 0, 0), jit=.008, seed=41))
            body.append(solid("fl1b", (xc, .78, FZ), (w, .3, .04), PL[2], rot=(0, 0, -2), jit=.008, seed=46))
        else:
            body.append(solid(f"fl{i}", (xc, 0, FZ), (w, 1.9, .04), PL[i], rot=(0, 0, rj(.5)), jit=.006, seed=40 + i))
    for s in (-1, 1):
        body.append(C.block(f"rail{s}", (s * .3, .1, FZ - .06), (.07, 2.1, .07), C.WOOD_D))
    body.append(C.block("cross_f", (0, .88, FZ - .06), (.8, .07, .07), C.WOOD_D))
    body.append(C.block("cross_b", (0, -.85, FZ - .06), (.8, .07, .07), C.WOOD_D))
    # side walls: three plank rows, a gap between them; the +x (low) wall loses a long plank, the -x wall has a short broken one
    for s in (-1, 1):
        for k in range(3):
            z = .74 + .055 + k * .128 + rnd.uniform(-.004, .004)
            col = PL[(k + (s > 0) * 2) % 3 + (0 if k != 1 else 0)]
            rot = (rnd.uniform(-1.2, 1.2), 0, rnd.uniform(-.5, .5))
            if s == 1 and k == 1:
                body.append(solid("sd_a", (s * HX, -.62, z), (.035, .62, .108), col, rot=rot, jit=.012, seed=60))
                body.append(solid("sd_b", (s * HX, .78, z - .01), (.035, .32, .108), col, rot=(3, 0, 0), jit=.014, seed=61))
                continue
            if s == -1 and k == 2:
                body.append(solid("sd_c", (s * HX, -.3, z), (.035, 1.3, .108), col, rot=rot, jit=.012, seed=62))
                body.append(solid("sd_d", (s * HX, .72, z - .03), (.035, .45, .108), col, rot=(8, 0, 0), jit=.012, seed=63))
                continue
            ln = 1.9 - rnd.uniform(0, .08)
            body.append(solid(f"sd{s}{k}", (s * HX, (rnd.uniform(-.03, .03)), z), (.035, ln, .108), col, rot=rot, jit=.008, seed=65 + k + (s > 0) * 4))
        for y in (-.88, -.3, .3, .88):                                                           # stakes and rusty straps
            body.append(C.block(f"stake{s}{y}", (s * (HX + .03), y, .94), (.04, .08, .42), C.WOOD_D))
            body.append(C.block(f"strap{s}{y}", (s * (HX + .055), y, .94), (.012, .1, .36), C.RUST))
    for k in range(3):                                                                           # front board
        body.append(solid(f"fr{k}", (0, Y1 - .02, .795 + k * .128), (1.06, .035, .108), PL[(k + 1) % 3], rot=(0, 0, rnd.uniform(-1, 1)), jit=.006, seed=90 + k))
    # axle: a wooden beam, an iron collar and a broken end on the missing-wheel side
    AZ = .55
    body.append(C.block("bolster", (0, 0, AZ + .07), (.95, .16, .08), C.WOOD_D))
    body.append(taper("axle", (-.72, 0, AZ), (.5, 0, AZ), .09, .09, .09, .09, C.WOOD_D, up=(0, 1, 0)))
    body.append(taper("axle_end", (.5, 0, AZ), (.78, 0, AZ - .02), .09, .09, .03, .035, C.WOOD_D, up=(0, 1, 0)))
    body.append(C.drum("collar", (.46, 0, AZ), (.56, 0, AZ), .07, C.RUST, 6))
    body.append(C.block("pin", (.52, 0, AZ), (.03, .03, .17), C.METAL_D))
    # shafts: out of the underside of the front, sloping to the ground, splintered tips; plus a short splintered leg on the low side
    def zpre(x, y, zf=.03):                                                                      # pre-tilt height that lands at zf after the pitch and roll
        zp = (zf + (x + .66) * math.sin(math.radians(ROLL))) / math.cos(math.radians(ROLL))
        return AZ + (zp - AZ + y * math.sin(math.radians(PITCH))) / math.cos(math.radians(PITCH))

    for s, end in ((-1, 1.78), (1, 1.36)):
        x = s * .32
        zend = zpre(x, end + .32) + .1
        body.append(taper(f"shaft{s}", (x, .0, FZ - .06), (x, end, zend), .1, .075, .075, .06, C.WOOD_D))
        body.append(taper(f"tip{s}a", (x, end, zend), (x + s * .01, end + .32, zend - .1), .075, .06, .018, .02, C.WOOD_L))
        body.append(taper(f"tip{s}b", (x + s * .02, end, zend + .02), (x + s * .05, end + .15, zend - .03), .05, .04, .012, .014, C.WOOD_L))
        body.append(C.block(f"shaft_strap{s}", (x, .75, FZ - .06), (.1, .12, .12), C.RUST))
    lz = zpre(.52, .24)
    body.append(taper("leg", (.42, .3, FZ - .07), (.5, .26, lz + .16), .08, .06, .05, .04, C.WOOD_D, up=(0, 1, 0)))
    body.append(taper("leg_tip", (.5, .26, lz + .16), (.52, .24, lz), .05, .04, .012, .014, C.WOOD_L, up=(0, 1, 0)))
    # tail board hanging from one hinge (-x corner) at the back, its far end dropped
    gate = [solid("gate0", (.51, 0, -.07), (1.0, .035, .12), PL[0], jit=.006, seed=80), solid("gate1", (.51, 0, -.2), (1.0, .035, .12), PL[1], jit=.006, seed=81),
            solid("gate2", (.51, 0, -.33), (1.0, .035, .12), PL[2], jit=.006, seed=82),
            C.block("gate_cl_a", (.1, -.03, -.2), (.08, .03, .38), C.WOOD_D), C.block("gate_cl_b", (.9, -.03, -.2), (.08, .03, .38), C.WOOD_D),
            C.block("gate_strap", (.5, -.05, -.07), (.8, .012, .05), C.RUST)]
    body.append(group(gate, "gate", pos=(-HX, Y0 - .03, 1.08), rot=(-14, 32, 6)))
    pitched = group(body, "body", rot=(-PITCH, 0, 0), pivot=(0, 0, AZ))
    left = wheel("wl", (-.66, 0, AZ), (1, 0, 0), .55, .07, .04, 12, .024, .085, .24, IRON, C.WOOD_D, C.WOOD_D, seg=16, dish=.014)
    left.append(C.drum("cap_l", (-.82, 0, AZ), (-.72, 0, AZ), .075, C.RUST, 6))
    both = group([pitched] + left, "cart", rot=(0, ROLL, 0), pivot=(-.66, 0, 0))
    loose = wheel("wf", (.5, 1.5, .09), (.08, .05, 1), .55, .07, .04, 12, .024, .085, .24, IRON, C.WOOD_D, C.WOOD_D, seg=16, dish=.014)
    ob = settle(C.join_all("cart_broken", [both] + loose))
    return ob


# ---------------------------------------------------------------- wheelbarrow

def wheelbarrow():
    """Farm wheelbarrow 1.5 x 0.6 x 0.7, wheel at +Y: a rusted steel tray (open, flared, with a rolled lip) tipped a little forward on two
    wooden handles that run from the axle to the grips, a fork of two iron plates, one iron-tyred wheel with wooden spokes, and
    two splayed wooden legs with a cross bar and braces."""
    parts = []

    def octa(hx, hy, z, c=.28):
        q = [(-hx * (1 - c), -hy), (hx * (1 - c), -hy), (hx, -hy * (1 - c)), (hx, hy * (1 - c)), (hx * (1 - c), hy), (-hx * (1 - c), hy),
             (-hx, hy * (1 - c)), (-hx, -hy * (1 - c))]
        return [Vector((x, y, z)) for x, y in q]

    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in (octa(.16, .24, 0, .35), octa(.25, .34, .14), octa(.3, .4, .27))]
    for a, b in zip(vr, vr[1:]):
        for i in range(8):
            bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]))
    bm.faces.new(vr[0])
    tray_o = obj("tray", bm, C.RUST, solidify=.014)
    lip = []
    for sx in (-1, 1):
        lip.append(C.block(f"lip_x{sx}", (sx * .3, 0, .27), (.03, .78, .03), C.RUST_D))
    for sy in (-1, 1):
        lip.append(C.block(f"lip_y{sy}", (0, sy * .4, .27), (.58, .03, .03), C.RUST_D))
    for sx in (-1, 1):                                                                           # tray ribs
        lip.append(C.block(f"rib{sx}", (sx * .18, .0, .08), (.025, .5, .02), C.RUST_D))
    parts.append(group([tray_o] + lip, "tray_g", pos=(0, -.02, .43), rot=(-6, 0, 0)))
    for s in (-1, 1):
        parts.append(C.beam(f"handle{s}", (s * .11, .52, .23), (s * .31, -.62, .6), .055, .045, C.WOOD_L, up=(0, 0, 1)))
        parts.append(C.drum(f"grip{s}", (s * .31, -.6, .6), (s * .31, -.78, .6), .03, C.WOOD_L, 6))
        parts.append(C.beam(f"fork{s}", (s * .1, .5, .22), (s * .13, .38, .4), .03, .02, C.METAL_D, up=(1, 0, 0)))
        parts.append(C.beam(f"leg{s}", (s * .23, -.22, .45), (s * .29, -.5, 0), .05, .045, C.WOOD_L, up=(1, 0, 0)))
        parts.append(tube(f"brace{s}", [(s * .27, -.43, .2), (s * .21, -.1, .38)], .016, C.WOOD_L, 4))
        parts.append(C.block(f"bar{s}", (s * .17, -.08 + .0, .4), (.04, .06, .05), C.WOOD_D))
    parts.append(C.block("tray_bar_a", (0, .22, .4), (.4, .05, .04), C.WOOD_D))
    parts.append(C.block("tray_bar_b", (0, -.2, .45), (.52, .05, .04), C.WOOD_D))
    parts.append(C.block("leg_bar", (0, -.45, .16), (.52, .035, .035), C.WOOD_D))
    parts.append(C.drum("axle", (-.14, .5, .24), (.14, .5, .24), .016, C.METAL_D, 6))
    parts += wheel("wh", (0, .5, .24), (1, 0, 0), .24, .06, .035, 8, .016, .045, .09, IRON, C.WOOD_L, C.METAL_D, seg=14)
    return settle(C.join_all("wheelbarrow", parts))


# ---------------------------------------------------------------- bicycle

def fender(name, cy, cz, R, a0, a1, w, color, n=8):
    rings = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        d = Vector((0, math.cos(a), math.sin(a)))
        c = Vector((0, cy, cz))
        rings.append([c + d * ro + Vector((sx * w / 2, 0, 0)) for sx, ro in ((-1, R + .035), (1, R + .035), (1, R + .02), (-1, R + .02))])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def bicycle_fallen():
    """Old city bicycle 1.85 x 0.6 x 1.0, built upright (the game tips it over), front at +Y: a black step-through frame, a fork with a
    dynamo and a headlamp, swept handlebars with brown grips, a sprung saddle, two spoked wheels with flat-looking tyres, mudguards,
    a rear carrier with a lamp, cranks, pedals, a chainring and a rusty chain guard."""
    parts = []
    R, RY, FY, Z = .36, -.55, .55, .36
    fr, st = C.METAL_D, .011
    for s in (-1, 1):
        for nm, yy, hh in (("r", RY, RY), ("f", FY, FY)):
            pass
    parts += wheel("wr", (0, RY, Z), (1, 0, 0), R, .045, .05, 7, .012, .035, .08, C.RUBBER, C.STEEL, C.STEEL_D, seg=14, dish=.012)
    parts += wheel("wf", (0, FY, Z), (1, 0, 0), R, .045, .05, 7, .012, .035, .08, C.RUBBER, C.STEEL, C.STEEL_D, seg=14, dish=.012, twist=.2)
    # frame
    parts.append(tube("down", [(0, .41, .78), (0, .33, .5), (0, .16, .36), (0, -.02, .31)], .017, fr, 4))
    parts.append(tube("top", [(0, .4, .84), (0, .15, .68), (0, -.1, .62), (0, -.23, .63)], .015, fr, 4))
    parts.append(tube("seat_tube", [(0, -.02, .31), (0, -.14, .6), (0, -.3, .9)], .017, fr, 4))
    parts.append(tube("head", [(0, .46, .62), (0, .4, .92)], .02, fr, 5))
    for s in (-1, 1):
        parts.append(tube(f"chainstay{s}", [(s * .045, -.02, .31), (s * .045, RY, Z)], .012, fr, 3))
        parts.append(tube(f"seatstay{s}", [(s * .04, -.27, .75), (s * .045, RY, Z)], .012, fr, 3))
        parts.append(tube(f"fork{s}", [(s * .04, .45, .66), (s * .04, FY, Z)], .014, C.STEEL_D, 3))
    parts.append(tube("stem", [(0, .4, .88), (0, .37, 1.0)], .016, C.STEEL, 4))
    parts.append(tube("bars", [(-.3, .22, .98), (-.28, .31, 1.01), (-.12, .36, 1.01), (.12, .36, 1.01), (.28, .31, 1.01), (.3, .22, .98)], .012, C.STEEL, 4))
    for s in (-1, 1):
        parts.append(C.drum(f"grip{s}", (s * .3, .22, .98), (s * .3, .12, .96), .019, LEATHER, 6))
    # lamp, dynamo, saddle
    parts.append(C.drum("lamp", (0, .46, .93), (0, .56, .93), .055, C.STEEL, 8))
    parts.append(C.drum("lens", (0, .555, .93), (0, .575, .93), .04, C.WHITE_L, 8))
    parts.append(C.drum("dynamo", (.055, .52, .54), (.055, .6, .5), .022, C.STEEL_D, 6))
    parts.append(tube("seat_post", [(0, -.3, .9), (0, -.31, .98)], .013, C.STEEL, 4))
    parts.append(C.block("saddle_b", (0, -.37, 1.0), (.2, .16, .045), LEATHER))
    parts.append(C.block("saddle_n", (0, -.24, 1.0), (.07, .16, .04), LEATHER))
    # mudguards
    parts.append(fender("fend_f", FY, Z, R, 10, 150, .09, FENDER, 7))
    parts.append(fender("fend_r", RY, Z, R, 30, 175, .09, FENDER, 7))
    parts.append(C.block("flap_r", (0, RY - R - .05, Z + .03), (.07, .03, .15), FENDER))
    # carrier, lamp
    for s in (-1, 1):
        parts.append(C.beam(f"car_rail{s}", (s * .07, -.28, .82), (s * .07, -.88, .79), .02, .015, C.METAL_D, up=(1, 0, 0)))
        parts.append(tube(f"car_leg{s}", [(s * .07, -.82, .79), (s * .05, RY, Z + .04)], .011, C.METAL_D, 3))
    for y in (-.45, -.62, -.8):
        parts.append(C.block(f"car_x{y}", (0, y, .8), (.16, .02, .02), C.METAL_D))
    parts.append(C.block("tail", (0, -.92, .72), (.06, .03, .06), C.RED))
    # drive
    parts.append(C.drum("bb", (-.1, -.02, .31), (.1, -.02, .31), .02, C.STEEL, 6))
    parts.append(C.drum("ring", (.065, -.02, .31), (.075, -.02, .31), .1, C.RUST_D, 12))
    parts.append(C.block("guard", (.085, -.28, .36), (.012, .56, .11), IRON))
    parts.append(C.beam("crank_r", (.09, -.02, .31), (.09, .06, .14), .035, .02, C.STEEL_D, up=(1, 0, 0)))
    parts.append(C.beam("crank_l", (-.09, -.02, .31), (-.09, -.1, .5), .035, .02, C.STEEL_D, up=(1, 0, 0)))
    parts.append(C.block("pedal_r", (.14, .06, .14), (.1, .1, .03), C.RUBBER))
    parts.append(C.block("pedal_l", (-.14, -.1, .5), (.1, .1, .03), C.RUBBER))
    return settle(C.join_all("bicycle_fallen", parts))


# ---------------------------------------------------------------- pram

def pram():
    """Old pram 1.05 x 0.55 x 1.0, the front (small wheels) at +Y: a deep boat-shaped body in worn slate paint holding a torn blanket,
    a folded hood over the rear half, a curved push handle with a wooden grip, a long spring rail and crossed struts on each side, four
    spoked wheels (rear 0.45 m, front 0.35 m) on cross axles."""
    parts = []

    def prof(w, zb, zr, y):
        q = [(-w, zr), (-w * .98, zr - .1), (-w * .75, zb + .04), (-w * .35, zb), (w * .35, zb), (w * .75, zb + .04), (w * .98, zr - .1), (w, zr)]
        return [Vector((x, y, z)) for x, z in q]

    parts.append(ring_loft("body", [prof(.17, .46, .62, -.4), prof(.225, .4, .63, -.3), prof(.255, .36, .64, .0), prof(.25, .37, .64, .28),
                                    prof(.21, .41, .62, .46), prof(.12, .5, .6, .52)], SLATE_P))
    parts.append(pillow("blanket_a", (0, .22, .64), (.4, .6, .1), (0, 0, 0), (13, 2), 11, jit=.07))
    parts.append(pillow("blanket_b", (.02, -.14, .65), (.4, .42, .13), (0, 0, 12), C.WHITE_D, 12, jit=.07))
    parts.append(C.block("drape", (.265, .08, .53), (.025, .4, .22), (13, 2)))
    # hood: arches over the rear half, falling toward the front
    def arch(hw, h, y, th=.025):
        outer = [(-hw, 0), (-hw * .92, h * .6), (-hw * .55, h * .93), (0, h), (hw * .55, h * .93), (hw * .92, h * .6), (hw, 0)]
        inner = [(x * .88, z * .94) for x, z in reversed(outer)]
        return [Vector((x, y, .62 + z)) for x, z in outer + inner]

    parts.append(ring_loft("hood", [arch(.235, .36, -.4), arch(.24, .32, -.3), arch(.235, .2, -.2), arch(.23, .06, -.13)], SLATE_P))
    # handle
    for s in (-1, 1):
        parts.append(tube(f"handle{s}", [(s * .2, -.36, .56), (s * .25, -.45, .7), (s * .27, -.55, .93)], .013, C.STEEL_D, 4))
    parts.append(tube("handle_bar", [(-.27, -.55, .94), (0, -.56, .96), (.27, -.55, .94)], .013, C.STEEL_D, 4))
    parts.append(C.drum("grip", (-.18, -.56, .96), (.18, -.56, .96), .026, LEATHER, 6))
    # chassis: spring rails, crossed struts, cross axles
    RZ, FZ, RY2, FY2 = .225, .175, -.12, .3
    for s in (-1, 1):
        x = s * .205
        parts.append(tube(f"spring{s}", [(x, .46, .44), (x, .3, .38), (x, 0, .33), (x, -.3, .36), (x, -.46, .46)], .017, C.METAL_D, 4))
        parts.append(tube(f"x1{s}", [(x, FY2, FZ), (x, .08, .34)], .014, C.METAL_D, 4))
        parts.append(tube(f"x2{s}", [(x, RY2, RZ), (x, .08, .34)], .014, C.METAL_D, 4))
        parts.append(tube(f"x3{s}", [(x, FY2, .35), (x, RY2, .26)], .014, C.METAL_D, 4))
        parts.append(tube(f"x4{s}", [(x, RY2, .35), (x, FY2, .24)], .014, C.METAL_D, 4))
        parts += wheel(f"wr{s}", (s * .262, RY2, RZ), (1, 0, 0), .225, .04, .03, 6, .011, .03, .06, C.RUBBER, C.METAL_D, C.STEEL, seg=12, dish=.01)
        parts += wheel(f"wf{s}", (s * .262, FY2, FZ), (1, 0, 0), .175, .04, .03, 6, .011, .03, .06, C.RUBBER, C.METAL_D, C.STEEL, seg=10, dish=.01, twist=.3)
    parts.append(C.drum("axle_r", (-.27, RY2, RZ), (.27, RY2, RZ), .014, C.METAL_D, 5))
    parts.append(C.drum("axle_f", (-.27, FY2, FZ), (.27, FY2, FZ), .014, C.METAL_D, 5))
    return settle(C.join_all("pram", parts))


# ---------------------------------------------------------------- parachute crate

def crate_para():
    """Air-dropped supply crate 1.0 x 1.2 x 0.9 plus its collapsed parachute, trailing 2 m toward +Y: olive-painted boards (four a
    side) with a faded yellow stripe, iron corner plates and two iron straps over the lid, four feet, a rope handle on each end;
    a crumpled olive canopy draped over the lid and the +Y end and fanning out along the ground in lobes, loose flaps, and
    eight suspension lines trailing in loops past the canopy."""
    rnd = random.Random(21)
    parts = []
    X, Y, Z0, Z1 = 1.0, 1.2, .06, .9
    hz = (Z1 - Z0) / 4
    for k in range(4):                                                                           # boards: four a side, four across the lid
        z = Z0 + hz * (k + .5)
        for sx in (-1, 1):
            parts.append(solid(f"bx{sx}{k}", (sx * (X / 2 - .015), 0, z), (.03, Y, hz - .012), OLIVE_P, jit=.004, seed=k + (sx > 0) * 9))
        for sy in (-1, 1):
            parts.append(solid(f"by{sy}{k}", (0, sy * (Y / 2 - .015), z), (X - .06, .03, hz - .012), OLIVE_P, jit=.004, seed=20 + k + (sy > 0) * 9))
        parts.append(solid(f"lid{k}", (-X / 2 + .125 + k * .25, 0, Z1 - .012), (.238, Y, .03), OLIVE_P, jit=.004, seed=40 + k))
    parts.append(C.block("core", (0, 0, .48), (X - .06, Y - .06, .8), C.WOOD_D))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(C.block(f"foot{sx}{sy}", (sx * .36, sy * .46, .03), (.14, .14, .06), C.WOOD_D))
            for z in (Z0 + .07, Z1 - .07):
                parts.append(C.block(f"plate{sx}{sy}{z}", (sx * (X / 2 + .005), sy * (Y / 2 + .005), z), (.045, .045, .13), IRON))
        parts.append(C.block(f"stripe_x{sx}", (sx * (X / 2 + .004), 0, .52), (.01, Y - .1, .09), YEL))
    for sy in (-1, 1):
        parts.append(C.block(f"stripe_y{sy}", (0, sy * (Y / 2 + .004), .52), (X - .12, .01, .09), YEL))
        yb = sy * .38                                                                            # iron straps over the lid and down the sides
        parts.append(C.block(f"band_top{sy}", (0, yb, Z1 + .004), (X + .02, .08, .015), C.METAL_D))
        for sx in (-1, 1):
            parts.append(C.block(f"band_side{sx}{sy}", (sx * (X / 2 + .01), yb, .48), (.015, .08, .84), C.METAL_D))
        parts.append(C.block(f"buckle{sy}", (-.3, yb, Z1 + .02), (.1, .09, .02), C.STEEL_L))
        hy = sy * (Y / 2 + .01)                                                                   # rope handle on each end
        parts.append(tube(f"rope{sy}", [(-.17, hy, .66), (-.2, hy + sy * .09, .56), (0, hy + sy * .14, .5), (.2, hy + sy * .09, .56), (.17, hy, .66)], .022, ROPE, 4))
    # canopy: stations (y, half-width, half-height, centre z) along +Y, an uneven lobed outline at each; wide at the far end like a fan
    st = [(-.15, .26, .05, .94), (.2, .4, .07, .96), (.52, .42, .1, .9), (.7, .45, .14, .6), (.92, .55, .17, .32), (1.25, .68, .2, .2),
          (1.6, .76, .16, .13), (1.95, .6, .08, .07)]
    rings = []
    for k, (y, hw, ht, zc) in enumerate(st):
        n = 12
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            f = (1.0 + .18 * math.cos(3 * a + k * .7)) * rnd.uniform(.92, 1.08)
            ring.append(Vector((math.cos(a) * hw * f, y + rnd.uniform(-.04, .04), zc + math.sin(a) * ht * f)))
        rings.append(ring)
    parts.append(ring_loft("canopy", rings, CHUTE_L))

    def surf(y):                                                                                 # height of the canopy top at y
        for (y0, _, h0, z0), (y1, _, h1, z1) in zip(st, st[1:]):
            if y0 <= y <= y1:
                t = (y - y0) / (y1 - y0)
                return (z0 + (z1 - z0) * t) + (h0 + (h1 - h0) * t) * .95
        return .05

    def half(y):
        for (y0, w0, _, _), (y1, w1, _, _) in zip(st, st[1:]):
            if y0 <= y <= y1:
                return w0 + (w1 - w0) * (y - y0) / (y1 - y0)
        return .3

    for i, (x, y, w, d, rz, col) in enumerate(((-.62, 1.3, .45, .4, 30, CHUTE), (.62, 1.5, .4, .45, -25, CHUTE_D), (-.45, 1.8, .4, .35, 70, CHUTE_D),
                                                (.5, 1.0, .4, .35, 15, CHUTE), (0.0, 1.92, .45, .35, 0, CHUTE))):
        parts.append(solid(f"flap{i}", (x, y, .05), (w, d, .045), col, rot=(rnd.uniform(-8, 8), rnd.uniform(-8, 8), rz), jit=.02, seed=100 + i))
    parts.append(solid("corner", (.37, .1, .82), (.5, .55, .035), CHUTE, rot=(0, -62, 0), jit=.02, seed=110))          # a corner hanging down the +x side
    parts.append(solid("corner_top", (.1, .0, Z1 + .045), (.62, .62, .05), CHUTE_D, rot=(0, 4, 8), jit=.03, seed=111))
    for k in range(7):                                                                           # suspension lines: over the canopy, then loose on the ground
        d = (k - 3) / 3
        pts = []
        for y in (.62, .9, 1.3, 1.7):
            pts.append((d * half(y) * .8 + .12 * math.sin(k * 1.7 + y * 4), y, surf(y) + .02))
        pts += [(d * .75 + .2 * math.sin(k), 2.05, .03), (d * .7 - .25 * ((k % 2) - .5), 2.3 + .06 * (k % 3), .025)]
        parts.append(tube(f"line{k}", pts, .014, ROPE, 3))
    return settle(C.join_all("crate_para", parts))


# ---------------------------------------------------------------- build

MODELS = {
    "handcart_loaded": handcart_loaded, "cart_broken": cart_broken, "wheelbarrow": wheelbarrow,
    "bicycle_fallen": bicycle_fallen, "pram": pram, "crate_para": crate_para,
}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    if SKIN_OF.get(short):
        T.apply(ob, SKIN_OF[short], WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=(-1.0, -1.3, .7))
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", (-1.0, -1.3, .7)), ("hero2", (1.0, 1.3, .7))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
