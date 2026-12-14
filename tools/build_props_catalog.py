"""Builds the small clutter props of catalogs 1 and 2 (docs/art/prop-reference-prompts.md, section F) from the designer's sheets:
jerrycan, bucket, milk_can, tin_cans (catalog 1) and crate, crate_broken, sacks, firewood, planks, sawhorse, stump (catalog 2).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_catalog.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre (the footprint is centred on x and y, the lowest point sits on z = 0), +Y is the front
(the jerrycan's broad face, the milk can's lid bar runs along X, the open mouth of the sacks, the slatted long side of the
crates), Z up. Collision comes from the layout box.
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

# new skins: low-contrast, name prefix tex_ct_
T.SKINS["tex_ct_olive"] = ((108, 118, 74), (
    ((122, 132, 86), 0.30, 3, 3, 0.20), ((84, 92, 58), 0.20, 4, 4, -0.20), ((132, 88, 54), 0.07, 6, 8, -0.50),
    ((150, 104, 64), 0.02, 9, 9, -0.60)))
T.SKINS["tex_ct_zinc"] = ((172, 176, 172), (
    ((190, 194, 190), 0.30, 3, 3, 0.20), ((146, 150, 146), 0.20, 4, 6, -0.20), ((144, 100, 72), 0.06, 5, 8, -0.50)))
T.SKINS["tex_ct_burlap"] = ((166, 138, 98), (
    ((182, 154, 112), 0.30, 26, 26, 0.15), ((144, 118, 82), 0.25, 34, 34, -0.15), ((122, 100, 68), 0.05, 5, 5, -0.20)))
T.SKINS["tex_ct_wood_fresh"] = ((198, 170, 122), (
    ((212, 186, 138), 0.30, 2, 40, 0.20), ((176, 146, 102), 0.25, 3, 30, -0.25), ((150, 120, 84), 0.04, 6, 6, -0.30)))

T.SKINS["tex_ct_wood_grey"] = ((152, 142, 120), (
    ((166, 156, 132), 0.30, 2, 60, 0.25), ((124, 112, 90), 0.22, 3, 46, -0.35), ((96, 84, 66), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ct_wood_tan"] = ((158, 132, 98), (
    ((172, 146, 110), 0.30, 2, 60, 0.25), ((126, 102, 74), 0.22, 3, 46, -0.35), ((100, 80, 58), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ct_wood_dark"] = ((110, 90, 66), (
    ((124, 102, 76), 0.30, 2, 60, 0.25), ((82, 66, 48), 0.22, 3, 46, -0.35), ((60, 48, 36), 0.04, 6, 20, -0.60)))

T.SKINS["tex_ct_bark"] = ((108, 88, 66), (
    ((124, 102, 78), 0.30, 2, 50, 0.30), ((84, 68, 50), 0.24, 3, 40, -0.45), ((60, 48, 36), 0.05, 6, 20, -0.70)))

OLIVE = C.OLIVE
FRESH = (2, 2)                           # pale cut wood
GRAIN = (0, 5)
ROPE = (13, 1)
BURLAPS = [C.KHAKI, C.CANVAS, (13, 2)]
WOODS = [C.WOOD, C.WOOD_L, C.WOOD]

SKIN_OF = {
    "jerrycan": {OLIVE: "tex_ct_olive"},
    "bucket": {C.STEEL_L: "tex_ct_zinc"},
    "milk_can": {C.STEEL_L: "tex_ct_zinc"},
    "tin_cans": {C.STEEL_L: "tex_ct_zinc", C.RUST: "tex_rust_red"},
    "crate": {C.WOOD: "tex_ct_wood_grey", C.WOOD_L: "tex_ct_wood_tan", C.WOOD_D: "tex_ct_wood_dark"},
    "crate_broken": {C.WOOD: "tex_ct_wood_grey", C.WOOD_L: "tex_ct_wood_tan", C.WOOD_D: "tex_ct_wood_dark"},
    "sacks": {c: "tex_ct_burlap" for c in BURLAPS},
    "firewood": {C.WOOD_D: "tex_ct_bark", FRESH: "tex_ct_wood_fresh"},
    "planks": {C.WOOD: "tex_ct_wood_grey", C.WOOD_L: "tex_ct_wood_tan", C.WOOD_D: "tex_ct_wood_dark"},
    "sawhorse": {C.WOOD: "tex_ct_wood_grey", C.WOOD_L: "tex_ct_wood_tan", C.WOOD_D: "tex_ct_wood_dark"},
    "stump": {C.WOOD_D: "tex_ct_bark", FRESH: "tex_ct_wood_fresh", C.KHAKI: "tex_ct_wood_fresh"},
}


# ---------------------------------------------------------------- helpers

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


def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def paint(ob, pick):
    """Re-colours faces: pick(face) returns a palette cell or None."""
    uv = ob.data.uv_layers["UVMap"].data
    for f in ob.data.polygons:
        c = pick(f)
        if c:
            u, v = (c[0] * 16 + 8) / 256, 1 - (c[1] * 16 + 8) / 256
            for i in f.loop_indices:
                uv[i].uv = (u, v)


def lathe_f(name, prof, sides, color, c=(0, 0, 0), jit=0.0, seed=0, dent=None):
    """Solid of revolution round a vertical axis, prof = [(radius, height)] from the bottom up (radius > 0), closed by end caps.
    jit scatters the radii, dent(angle, z) scales them (dented sheet metal)."""
    rnd = random.Random(seed)
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    rings = []
    for r, z in prof:
        ring = []
        for a in ang:
            k = 1 + (rnd.uniform(-jit, jit) if jit else 0)
            if dent:
                k *= dent(a, z)
            ring.append(Vector((c[0] + math.cos(a) * r * k, c[1] + math.sin(a) * r * k, c[2] + z)))
        rings.append(ring)
    return ring_loft(name, rings, color)


def rr_ring(hx, hy, z, ch):
    """A rectangle with chamfered corners at height z (8 points)."""
    return [Vector(p + (z,)) for p in ((-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
                                       (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch))]


# ---------------------------------------------------------------- catalog 1: metal containers

def jerrycan():
    """Jerrycan 0.35 x 0.17 x 0.45 (handle and spout included): a chamfered olive body, a raised boss and four ridges that
    make the pressed X on both broad faces, a three-bar grab handle on top and a spout with a cap and a lever at the left."""
    hx, hy = .175, .085
    parts = [ring_loft("body", [rr_ring(.16, .072, 0, .02), rr_ring(hx, hy, .014, .026), rr_ring(hx, hy, .355, .026),
                                rr_ring(.165, .078, .38, .02)], OLIVE)]
    for s in (-1, 1):
        y = s * (hy + .004)
        parts.append(C.block(f"boss{s}", (0, y, .19), (.09, .012, .09), OLIVE))
        for sx in (-1, 1):
            for sz in (-1, 1):
                a = (sx * .04, y, .19 + sz * .04)
                b = (sx * .15, y, .19 + sz * .135)
                parts.append(C.beam(f"ridge{s}{sx}{sz}", a, b, .035, .012, OLIVE, up=(0, 1, 0)))
    for x in (-.095, .035):                                                                     # the grab handle
        parts.append(C.block(f"post{x}", (x, 0, .405), (.03, .05, .09), OLIVE))
    parts.append(C.block("grip", (-.03, 0, .44), (.17, .05, .03), OLIVE))
    parts.append(C.drum("spout", (.12, 0, .37), (.12, 0, .41), .026, OLIVE, 6))
    parts.append(C.drum("cap", (.12, 0, .41), (.12, 0, .435), .033, C.STEEL, 6))
    parts.append(C.block("lever", (.15, 0, .43), (.05, .018, .02), C.STEEL))
    parts.append(C.block("lever_post", (.165, 0, .405), (.02, .018, .05), C.STEEL))
    return C.join_all("jerrycan", parts)


def bucket():
    """Galvanised bucket, 0.31 across the rim and 0.3 tall: a tapering wall with two pressed ribs, a rolled rim, a dent on the
    front, a pour lip, two ears and a wire bail standing up."""
    dent = lambda a, z: 1 - .08 * max(0, math.cos(a - math.pi * .35)) ** 2 * (1 if .06 < z < .26 else 0)
    prof = [(.105, 0), (.12, .012), (.131, .11), (.138, .122), (.138, .14), (.131, .15), (.144, .24), (.151, .252), (.151, .268), (.144, .278), (.155, .284),
            (.155, .30), (.145, .30), (.14, .28), (.13, .12), (.11, .03)]
    # ponytail: the ribs are two ring bumps in the profile
    parts = [lathe_f("wall", prof, 10, C.STEEL_L, jit=.012, seed=4, dent=dent)]
    parts.append(C.block("lip", (.0, .155, .29), (.07, .03, .022), C.STEEL_L))
    for s in (-1, 1):
        parts.append(C.block(f"ear{s}", (s * .157, 0, .262), (.026, .03, .045), C.STEEL))
    arc = [(.16 * math.cos(math.radians(t)), .0, .262 + .17 * math.sin(math.radians(t))) for t in (180, 150, 120, 90, 60, 30, 0)]
    parts.append(tube_path("bail", arc, .007, C.STEEL, 4))
    return C.join_all("bucket", parts)


def milk_can():
    """Milk can 0.35 across the foot and 0.6 tall: a bottom bead, a straight body, a sloping shoulder, a narrow neck and a lid
    with a bar handle across it (along X), a loop handle on each side of the shoulder."""
    prof = [(.17, 0), (.175, .016), (.175, .05), (.16, .056), (.16, .42), (.14, .462), (.095, .506), (.09, .53),
            (.113, .54), (.113, .556), (.095, .57), (.05, .574)]
    body = lathe_f("body", prof, 10, C.STEEL_L, jit=.01, seed=2)
    paint(body, lambda f: C.RUST_D if f.center.z < .056 else None)
    parts = [body]
    parts.append(C.block("bar", (0, 0, .586), (.12, .028, .024), C.STEEL_L))
    for s in (-1, 1):
        pts = [(s * .158, 0, .39), (s * .2, 0, .41), (s * .207, 0, .47), (s * .18, 0, .525), (s * .12, 0, .525)]
        parts.append(tube_path(f"handle{s}", pts, .014, C.STEEL_L, 4))
    return C.join_all("milk_can", parts)


def tin_can(name, c, h, color, seed, open_top=False):
    """A tin can 0.1 across; an open one has a sunken dark mouth."""
    prof = [(.047, 0), (.05, .008), (.05, h - .012), (.053, h - .008), (.053, h), (.047, h - .02 if open_top else h - .004)]
    ob = lathe_f(name, prof, 8, color, c=c, jit=.01, seed=seed)
    if open_top:
        paint(ob, lambda f: C.RUST_D if f.index == len(ob.data.polygons) - 1 else None)
    return ob


def tin_cans():
    """Four tin cans, 0.1 across, standing close together: a tall one with its lid on, a short rusty one and a plain one with
    open tops, and one crushed to an hourglass with a bitten rim."""
    pinch = [(.047, 0), (.05, .008), (.034, .026), (.026, .042), (.03, .056), (.047, .066), (.05, .074), (.047, .078)]
    dent = lambda a, z: 1 - .35 * max(0, math.cos(a - 2.0)) ** 2 * (z / .078)
    parts = [tin_can("can_a", (-.055, .045, 0), .12, C.STEEL_L, 1), tin_can("can_b", (.055, .05, 0), .105, C.STEEL_L, 2, True),
             tin_can("can_c", (.0, -.055, 0), .095, C.RUST, 3, True),
             lathe_f("crushed", pinch, 8, C.STEEL_L, c=(-.13, -.045, 0), jit=.05, seed=9, dent=dent)]
    return C.join_all("tin_cans", parts)


# ---------------------------------------------------------------- catalog 2: wood and sacks

def crate(broken):
    """Wooden crate 0.6 x 0.4 x 0.4: four corner posts (a little taller than the lid), four slats on each long side and each end
    with gaps between, three slats across the lid and a floor board. The broken one: two slats gone from the front, the top
    one snapped half way, a slat fallen inside across the floor, the front-right corner post snapped short with its end
    slats hanging, and the lid half caved in."""
    sl_z = [.0425 + k * .0983 for k in range(4)]
    parts = []
    rnd = random.Random(5)
    post_h = {(1, 1): .24} if broken else {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = post_h.get((sx, sy), .40)
            parts.append(solid(f"post{sx}{sy}", (sx * .2775, sy * .1775, h / 2), (.045, .045, h), C.WOOD_D, rot=(5, -5, 0) if h < .3 else (0, 0, 0),
                               jit=.003, seed=sx * 3 + sy + 10))
    parts.append(C.block("floor", (0, 0, .01), (.52, .31, .02), C.WOOD_D))
    for k, z in enumerate(sl_z):
        col = WOODS[k % 3]
        for sy in (-1, 1):                                                                      # the long sides
            if broken and sy == 1:
                if k in (1, 2):
                    continue
                if k == 3:
                    parts.append(solid("front_top_snapped", (-.115, .1875, z), (.28, .025, .085), col, rot=(0, 0, 0), jit=.007, seed=30))
                    parts.append(solid("front_top_splinter", (.045, .1875, z - .012), (.06, .025, .05), col, rot=(0, 0, -12), jit=.01, seed=31))
                    continue
            parts.append(solid(f"side{sy}{k}", (0, sy * .1875, z), (.51, .025, .085), col, jit=.003, seed=40 + k + sy))
        for sx in (-1, 1):                                                                      # the ends
            if broken and sx == 1:
                if k == 3:
                    parts.append(solid("end_hang", (.29, .12, .21), (.025, .2, .085), col, rot=(-35, 0, 0), jit=.007, seed=33))
                    continue
                if k == 2:
                    parts.append(solid("end_half", (.2875, -.05, z), (.025, .17, .085), col, jit=.007, seed=34))
                    continue
            parts.append(solid(f"end{sx}{k}", (sx * .2875, 0, z), (.025, .31, .085), col, jit=.003, seed=50 + k + sx))
    if broken:
        parts.append(solid("lid_back", (0, -.1375, .37), (.51, .125, .02), WOODS[1], jit=.003, seed=60))
        parts.append(solid("lid_sagging", (-.1, .01, .33), (.3, .125, .02), WOODS[0], rot=(0, -14, 8), jit=.006, seed=61))
        parts.append(solid("fallen_a", (.05, .09, .17), (.5, .085, .02), WOODS[2], rot=(0, -34, 18), jit=.006, seed=62))
        parts.append(solid("fallen_b", (.0, -.03, .035), (.46, .09, .02), WOODS[1], rot=(0, 4, -22), jit=.006, seed=63))
    else:
        for k, y in enumerate((-.1375, 0, .1375)):
            parts.append(solid(f"lid{k}", (0, y, .37), (.51, .125, .02), WOODS[k], jit=.003, seed=70 + k))
    return C.join_all("crate_broken" if broken else "crate", parts)


def sack(name, pos, rot, L, W, H, tied, seed, color):
    """A jute sack lying along its local Y (mouth at +Y): a pillow with pinched bottom corners and either a tied neck with a
    cord or an open rolled mouth showing the grain. Built on the floor round x = y = 0, then turned and moved."""
    rnd = random.Random(seed)
    if tied:
        prof = [(-.5, .55, .5), (-.4, .95, .88), (-.15, 1, 1), (.15, 1, 1), (.36, .94, .88), (.45, .5, .5), (.54, .24, .26), (.62, .22, .24), (.72, .42, .4)]
    else:
        prof = [(-.5, .55, .5), (-.4, .95, .88), (-.15, 1, 1), (.15, 1, 1), (.36, .96, .88), (.46, .82, .74), (.5, .86, .78), (.48, .68, .62)]
    rings = []
    for t, ws, hs in prof:
        ring = []
        for a in (2 * math.pi * (i + .5) / 8 for i in range(8)):
            k = rnd.uniform(.94, 1.05)
            ring.append(Vector((math.cos(a) * W / 2 * ws * k, t * L, hs * H / 2 + math.sin(a) * hs * H / 2 * k)))
        rings.append(ring)
    parts = [ring_loft(name + "_body", rings, color)]
    if tied:
        zc = .22 * H / 2
        parts.append(C.drum(name + "_cord", (0, .53 * L - .016, zc), (0, .53 * L + .016, zc), W / 2 * .26, ROPE, 6))
    else:
        paint(parts[0], lambda f: GRAIN if f.index == len(parts[0].data.polygons) - 1 else None)
    return group(parts, name, pos=pos, rot=rot)


def sacks():
    """Three jute sacks slumped in a pile 0.9 x 0.6 x 0.35: two tied sacks lying side by side with their necks apart, and a
    third lying across them with its mouth open and rolled down, grain showing."""
    parts = [sack("sack_a", (-.09, -.1, .05), (12, 0, 100), .46, .36, .23, True, 1, BURLAPS[0]),
             sack("sack_b", (.1, .13, .04), (10, 0, -72), .46, .34, .22, True, 2, BURLAPS[1]),
             sack("sack_c", (-.02, .0, .15), (18, 0, 24), .46, .34, .23, False, 3, BURLAPS[2])]
    return C.join_all("sacks", parts)


def firewood():
    """Firewood bundle 0.5 long (Y) x 0.45 wide x 0.3 tall: 12 split logs in three rows (hexagonal and half-round, dark bark
    outside, pale cut faces and ends) bound with two ropes and a knot."""
    rnd = random.Random(11)
    parts = []
    rows = [(.056, [-.165 + .11 * i for i in range(4)]), (.148, [-.11 + .11 * i for i in range(4)]), (.242, [-.165 + .11 * i for i in range(4)])]
    n = 0
    x0 = x1 = z1 = 0.0
    for z, xs in rows:
        for x in xs:
            r = rnd.uniform(.054, .06)
            L = rnd.uniform(.47, .5)
            yc = rnd.uniform(-.012, .012)
            half = n % 4 == 1
            rot0 = rnd.uniform(0, 360)
            if half:
                pts = [(math.cos(math.radians(rot0 + d)) * r, math.sin(math.radians(rot0 + d)) * r) for d in (0, 45, 90, 135, 180)]
            else:
                pts = [(math.cos(math.radians(rot0 + d)) * r, math.sin(math.radians(rot0 + d)) * r) for d in range(0, 360, 60)]
            rings = [[Vector((x + px, yc + y, z + pz)) for px, pz in pts] for y in (-L / 2, L / 2)]
            log = ring_loft(f"log{n}", rings, C.WOOD_D)
            m = len(pts)
            paint(log, lambda f, m=m, half=half: FRESH if abs(f.normal.y) > .9 or (half and f.index == m - 1) else None)
            parts.append(log)
            x0, x1, z1 = min(x0, x - r), max(x1, x + r), max(z1, z + r)
            n += 1
    cx = (x0 + x1) / 2
    hw, e = (x1 - x0) / 2 + .014, .014
    for k, y in enumerate((-.16, .16)):
        pts = [(-hw + .05, e), (hw - .05, e), (hw, .06), (hw, z1 - .05), (hw - .05, z1 + e), (-hw + .05, z1 + e), (-hw, z1 - .05), (-hw, .06),
               (-hw + .05, e), (hw - .05, e)]
        parts.append(tube_path(f"rope{k}", [(cx + x, y, z) for x, z in pts], .014, ROPE, 4))
        parts.append(C.block(f"knot{k}", (cx, y + .012, z1 + .02), (.05, .03, .03), ROPE))
    return C.join_all("firewood", parts)


def planks():
    """Plank pile: six rough planks about 2.0 long, 0.18 to 0.22 wide and 0.035 thick, stacked 0.25 high on two bearers, shifted
    sideways and along their length with slightly crooked ends."""
    parts = [C.block(f"bearer{s}", (s * .7, 0, .02), (.05, .4, .04), C.WOOD_D) for s in (-1, 1)]
    spec = [(-.04, .26, 2.0, 0.0, 1.2), (.06, .22, 1.9, .05, -2.2), (-.06, .2, 1.95, -.05, 2.6),
            (.05, .27, 2.0, 0.0, -1.6), (-.02, .21, 1.85, .08, 3.2), (.07, .24, 1.97, -.03, -2.4)]
    for k, (y, w, L, xo, yaw) in enumerate(spec):
        parts.append(solid(f"plank{k}", (xo, y, .04 + .035 * k + .0175), (L, w, .035), WOODS[k % 3], rot=(rnd_roll(k), 0, yaw), jit=.008, seed=80 + k))
    return C.join_all("planks", parts)


def rnd_roll(k):
    return (-.8, .6, -.4, .9, -.6, .5)[k]


def sawhorse():
    """Sawhorse 0.9 x 0.5 x 0.75: a 0.9 long top beam, two A-frames of splayed legs at the ends (front and back leg of each
    end joined by a short board), a rail between the legs on each side and diagonal braces up to the beam."""
    parts = [C.block("beam", (0, 0, .7125), (.9, .11, .075), C.WOOD_L)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(C.beam(f"leg{sx}{sy}", (sx * .385, sy * .22, 0), (sx * .365, sy * .04, .68), .06, .05, C.WOOD, up=(1, 0, 0)))
        parts.append(C.block(f"tie{sx}", (sx * .375, 0, .36), (.045, .27, .035), C.WOOD_D))
    for sy in (-1, 1):
        parts.append(C.block(f"rail{sy}", (0, sy * .149, .27), (.78, .03, .07), C.WOOD_L))
        for sx in (-1, 1):
            parts.append(C.beam(f"brace{sx}{sy}", (sx * .02, sy * .06, .675), (sx * .345, sy * .15, .29), .045, .03, C.WOOD_D, up=(0, 1, 0)))
    return C.join_all("sawhorse", parts)


def stump():
    """Tree stump 0.5 across and 0.4 tall: dark furrowed bark, five roots flaring out at the foot, a pale cut top with growth
    rings, a slanted axe cut on one side and two chop notches in the rim."""
    rnd = random.Random(21)
    n = 15
    ang = [2 * math.pi * (i + .5) / n for i in range(n)]
    lobe = lambda a: max(0.0, math.cos(5 * (a - .4))) ** 1.5
    cut = lambda a: max(0.0, (math.cos(a) - .45) / .55)
    rim = {3: .045, 11: .04, 12: .03}
    levels = [(0.0, .24, .95), (.05, .235, .55), (.12, .232, .2), (.3, .235, 0), (.385, .25, 0)]
    rings = []
    for z, r, am in levels:
        rings.append([Vector((math.cos(a) * r * (1 + am * lobe(a)) * rnd.uniform(.96, 1.04),
                              math.sin(a) * r * (1 + am * lobe(a)) * rnd.uniform(.96, 1.04), z)) for a in ang])
    rim_z = .4
    rings.append([Vector((math.cos(a) * .25, math.sin(a) * .25, rim_z - .06 * cut(a) - rim.get(i, 0))) for i, a in enumerate(ang)])
    top = [Vector((math.cos(a) * .215, math.sin(a) * .215, rim_z - .075 * cut(a) - rim.get(i, 0) * .6)) for i, a in enumerate(ang)]
    bm = bmesh.new()
    skin(bm, rings + [top], caps=False)
    bm.faces.new(list(bm.verts)[:n][::-1])                                          # the foot
    top_v = list(bm.verts)[len(rings) * n: (len(rings) + 1) * n]
    centre = bm.verts.new(Vector((0, 0, rim_z)))
    for i in range(n):
        bm.faces.new((top_v[i], top_v[(i + 1) % n], centre))
    body = obj("stump", bm, C.WOOD_D)
    # the top: the rim bevel and the cap are pale wood; the growth rings are discs lying on the cap
    paint(body, lambda f: FRESH if f.center.z > rim_z - .08 and f.normal.z > .4 else None)
    parts = [body]
    for k, (r, col) in enumerate(((.13, C.KHAKI), (.085, FRESH), (.04, C.KHAKI))):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, rim_z + .004 * (k + 1))))
                      for a in (2 * math.pi * (i + .5) / 9 for i in range(9))])
        parts.append(obj(f"ring{k}", bm, col))
    return C.join_all("stump", parts)


# ---------------------------------------------------------------- build

MODELS = {
    "jerrycan": jerrycan, "bucket": bucket, "milk_can": milk_can, "tin_cans": tin_cans,
    "crate": lambda: crate(False), "crate_broken": lambda: crate(True), "sacks": sacks, "firewood": firewood,
    "planks": planks, "sawhorse": sawhorse, "stump": stump,
}


def small_render(path, direction, bounds):
    """C.render with a smaller minimum frame so tiny props fill the picture."""
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .15)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size * 1.05
    cam.location = centre + d * (size * 2 + 3)
    cam.data.clip_end = size * 6 + 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.55, 0.6, 0.66)
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


C.render = small_render                                                                         # C.finish renders through this too


def recentre(ob):
    """Footprint centred on x and y, lowest point on z = 0."""
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.data.update()


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    recentre(ob)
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
