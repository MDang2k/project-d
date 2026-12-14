"""Builds the nature and stacked-material props (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
boulder (+ _s _l), woodpile, log_pile, trunks_felled, pipe_stack, shrine.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_nature.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre, +Y is the front (the end grain of the woodpile, the open bore end of the pipes, the niche of the
shrine), Z up. Nothing sits below z = 0. Collision comes from the layout box.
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
from build_ak import ROOT, material, obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

MOSS = (3, 1)
PALE, PALE_2, PALE_3 = (2, 2), (13, 2), (2, 0)          # pale end grain and cut wood
CRACK = C.METAL_D                                       # the dark inside of a crack
ROPE = C.CANVAS

# own skins: low contrast on purpose (name: base, ((stain, share, cells u, cells v, height rise), ...))
T.SKINS["tex_na_rock"] = ((158, 158, 150), (
    ((134, 134, 128), 0.30, 3, 3, -0.30), ((172, 172, 164), 0.22, 4, 4, 0.20), ((164, 170, 118), 0.05, 5, 5, 0.0)))
T.SKINS["tex_na_rock_l"] = ((178, 178, 170), (
    ((158, 158, 152), 0.28, 3, 3, -0.25), ((192, 192, 184), 0.22, 4, 4, 0.20), ((166, 170, 120), 0.07, 5, 5, 0.0)))
T.SKINS["tex_na_rock_d"] = ((128, 128, 124), (
    ((112, 112, 108), 0.30, 3, 3, -0.30), ((144, 144, 138), 0.20, 4, 4, 0.20), ((112, 120, 88), 0.04, 5, 5, 0.0)))
T.SKINS["tex_na_bark"] = ((150, 137, 118), (
    ((112, 102, 88), 0.30, 2, 50, -0.40), ((152, 140, 122), 0.20, 3, 40, 0.25), ((112, 118, 92), 0.04, 4, 6, 0.0)))
T.SKINS["tex_na_pine"] = ((226, 196, 136), (
    ((222, 196, 148), 0.30, 2, 50, 0.30), ((186, 156, 108), 0.22, 3, 46, -0.40), ((160, 128, 86), 0.04, 6, 20, -0.60)))
T.SKINS["tex_na_slate"] = ((122, 126, 126), (
    ((106, 110, 112), 0.30, 3, 3, -0.30), ((138, 142, 140), 0.22, 4, 4, 0.20), ((110, 120, 92), 0.04, 5, 5, 0.0)))

T.SKINS["tex_na_concrete"] = ((166, 164, 156), (
    ((154, 152, 144), 0.30, 3, 3, -0.20), ((176, 174, 166), 0.22, 4, 4, 0.15), ((140, 136, 124), 0.06, 2, 14, -0.30), ((142, 150, 122), 0.012, 5, 5, 0.0)))

ROCKS = {C.CONCRETE: "tex_na_rock", C.CONCRETE_L: "tex_na_rock_l", C.CONCRETE_D: "tex_na_rock_d"}
SKIN_OF = {
    "boulder": ROCKS, "boulder_s": ROCKS, "boulder_l": ROCKS,
    "woodpile": {C.WOOD_D: "tex_na_bark", C.WOOD: "tex_wood_grey"},
    "log_pile": {C.WOOD_D: "tex_na_bark", C.WOOD_L: "tex_na_pine"},
    "trunks_felled": {C.WOOD_D: "tex_na_bark"},
    "pipe_stack": {C.CONCRETE: "tex_na_concrete", C.CONCRETE_L: "tex_na_concrete"},
    "shrine": {**ROCKS, C.STEEL_D: "tex_na_slate"},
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


def poly(name, pts, y0, y1, color):
    """A slab from a polygon in the XZ plane, pushed from y0 to y1."""
    bm = bmesh.new()
    skin(bm, [[Vector((x, y0, z)) for x, z in pts], [Vector((x, y1, z)) for x, z in pts]])
    return obj(name, bm, color)


def cell_uv(c):
    return (c[0] * 16 + 8) / 256, 1 - (c[1] * 16 + 8) / 256


def paint(ob, fn):
    """Repaints faces: fn(polygon) returns a palette cell or None (keep)."""
    uv = ob.data.uv_layers["UVMap"].data
    for f in ob.data.polygons:
        c = fn(f)
        if c is not None:
            for i in f.loop_indices:
                uv[i].uv = cell_uv(c)


def caps(ob, cell):
    """Colours the two end caps (the last two faces skin() writes) of a round bar."""
    paint_idx = {len(ob.data.polygons) - 1, len(ob.data.polygons) - 2}
    paint(ob, lambda f: cell if f.index in paint_idx else None)


def clamp_floor(ob):
    for v in ob.data.vertices:
        if v.co.z < 0:
            v.co.z = 0.0
    ob.data.update()


def bar(name, pts, radii, sides, color, cap=None, wob=0.0, seed=0, rough=.04, ring=None, ring_k=.86):
    """A round bar through pts with a radius at each point (logs, stakes, trunks), wobbling a little; caps coloured `cap`.
    With ring=cell each end gets a thin annulus of that colour round the cap (the dark ring of a cut)."""
    rnd = random.Random(seed)
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u)
        o = Vector((0, 0, 0)) if (i in (0, len(pts) - 1) or not wob) else u * rnd.uniform(-wob, wob) + v * rnd.uniform(-wob, wob)
        rings.append([p + o + (u * math.cos(t) + v * math.sin(t)) * radii[i] * rnd.uniform(1 - rough, 1 + rough)
                      for t in (2 * math.pi * (k + .5) / sides for k in range(sides))])
    if ring:
        for first in (True, False):
            r = rings[0] if first else rings[-1]
            c = sum(r, Vector()) / sides
            d = (pts[0] - pts[1]).normalized() if first else (pts[-1] - pts[-2]).normalized()
            inner = [c + (q - c) * ring_k + d * .004 for q in r]
            if first:
                rings.insert(0, inner)
            else:
                rings.append(inner)
    ob = ring_loft(name, rings, color)
    if ring:
        band = set(range(sides)) | set(range(sides * (len(rings) - 2), sides * (len(rings) - 1)))
        paint(ob, lambda f: ring if f.index in band else None)
    if cap:
        caps(ob, cap)
    return ob


def multi(name, faces):
    """One object from single faces [(points, palette cell)] wound so each faces outward from `towards` (a point inside), no
    normal recalculation (cheap flat pieces: a log end is one triangle)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    for pts, cell, inside in faces:
        pts = [Vector(q) for q in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.dot(sum(pts, Vector()) / len(pts) - Vector(inside)) < 0:
            pts.reverse()
        f = bm.faces.new([bm.verts.new(q) for q in pts])
        f.smooth = True
        for l in f.loops:
            l[uvl].uv = cell_uv(cell)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material())
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o["group"] = "body"
    return o


# ---------------------------------------------------------------- boulders

BOULDER_PROF = [(0, .90), (.18, 1.0), (.45, .98), (.72, .86), (.9, .68), (1.0, .5)]


def rock_rings(W, D, H, seed, n, prof, tilt, rough, box, skew, crack=None, zj=.08):
    """Rings of a faceted rock. crack=(angle, depth): four columns packed close at that angle, the middle two pulled in (more
    toward the top, nothing at the foot): a narrow V groove that stops short of the ground and leaves the rock in one piece."""
    rnd = random.Random(seed)
    tau = 2 * math.pi
    if crack:
        a0, dep = crack
        m = n - 4
        angs = [(a0 + .24 + (tau - .48) * (i + .5 + rnd.uniform(-.28, .28)) / m) % tau for i in range(m)]
        cols = [a0 - .07, a0 - .025, a0 + .025, a0 + .07]
        angs += [c % tau for c in cols]
        order = sorted(range(n), key=lambda i: angs[i])
        angs = [angs[i] for i in order]
        crack_idx = {k for k, i in enumerate(order) if i >= m}
        mid_idx = {k for k, i in enumerate(order) if i in (m + 1, m + 2)}
    else:
        angs = [tau * (i + rnd.uniform(-.2, .2)) / n for i in range(n)]
        crack_idx = mid_idx = set()
    col = [rnd.uniform(1 - rough, 1 + rough) for _ in range(n)]
    sq = lambda t: math.copysign(abs(t) ** box, t)
    rings = []
    for k, (zf, rf) in enumerate(prof):
        top = k == len(prof) - 1
        ring = []
        for i in range(n):
            if i in crack_idx:
                a = angs[i]
                j = 1.0
            else:
                a = angs[i] + (tau / n * .3 if k % 2 else 0) + rnd.uniform(-.1, .1) * tau / n       # staggered rings: diamond facets
                j = col[i] * rnd.uniform(1 - rough / 1.5, 1 + rough / 1.5)
            if crack and i in crack_idx:
                j *= 1 - (crack[1] * zf ** .8 if i in mid_idx else .1 * zf)
            x, y = sq(math.cos(a)) * W / 2 * rf * j, sq(math.sin(a)) * D / 2 * rf * j
            z = H * zf * (1.0 if (k == 0 or top or i in crack_idx) else rnd.uniform(1 - zj, 1 + zj))
            z += (tilt[0] * x + tilt[1] * y) * zf
            ring.append(Vector((x + skew * H * zf, y, z)))
        rings.append(ring)
    return rings


def rock(name, c, W, D, H, seed, n=10, prof=None, tilt=(0, 0), rough=.12, box=.85, skew=0.0, crack=None, zj=.08):
    """A faceted rock: lofted rings with rough corners, a flat tilted top, base ring on the ground."""
    rings = rock_rings(W, D, H, seed, n, prof or BOULDER_PROF, tilt, rough, box, skew, crack, zj)
    c = Vector(c)
    return [ring_loft(name, [[p + c for p in r] for r in rings], C.CONCRETE)]


def paint_rock(ob, seed, crack_angle=None):
    rnd = random.Random(seed)

    def fn(f):
        if crack_angle is not None and f.center.z > .1:
            da = (math.atan2(f.center.y, f.center.x) - crack_angle + math.pi) % (2 * math.pi) - math.pi
            if abs(da) < .1 and f.center.length > .6:
                return C.CONCRETE_D                                                            # the groove walls, a shade darker
        if f.normal.z > .55:
            return C.CONCRETE_L if rnd.random() > .2 else C.CONCRETE
        if f.normal.z < .02:
            return C.CONCRETE_D if rnd.random() > .3 else C.CONCRETE
        return rnd.choice((C.CONCRETE, C.CONCRETE, C.CONCRETE_D, C.CONCRETE_L))

    paint(ob, fn)


def boulder(short):
    parts = []
    if short == "boulder":
        # wide, flat top sloping down toward +Y
        parts += rock("main", (0, 0, 0), 2.0, 1.6, 1.2, 4, n=11, tilt=(.16, -.10), rough=.14,
                      prof=[(0, .90), (.16, 1.0), (.36, .99), (.58, .94), (.8, .8), (.92, .66), (1.0, .5)])
        parts += rock("s1", (-1.02, .72, 0), .55, .5, .3, 31, n=7, rough=.2, prof=[(0, .9), (.3, 1.0), (.7, .8), (1.0, .5)])
        parts += rock("s2", (.95, -.7, 0), .46, .42, .26, 32, n=7, rough=.2, prof=[(0, .9), (.3, 1.0), (.7, .8), (1.0, .5)])
    elif short == "boulder_s":
        # a squat, rounder, more angular little rock, taller toward the back
        parts += rock("main", (0, 0, 0), .78, .6, .5, 9, n=9, tilt=(-.10, .16), rough=.16, box=.8,
                      prof=[(0, .86), (.22, 1.0), (.55, .96), (.85, .78), (1.0, .56)])
        parts += rock("s1", (.42, .26, 0), .2, .18, .12, 33, n=6, rough=.2, prof=[(0, .9), (.4, 1.0), (1.0, .5)])
    else:
        # one heavy rounded granite mass, half buried, many irregular facets, a flat sloped top, a narrow V crack on the front
        # left that runs from the top edge down the face and dies out before the foot; fallen stones snug against the base
        parts += rock("main", (0, 0, 0), 3.5, 2.9, 2.3, 23, n=14, tilt=(-.09, .07), rough=.2, box=1.0, skew=-.05, zj=.13,
                      prof=[(0, .90), (.2, 1.0), (.45, .99), (.68, .91), (.85, .77), (.95, .63), (1.0, .52)],
                      crack=(math.radians(104), .32))
        for i, (ang, w, h, sd) in enumerate(((212, .8, .5, 41), (325, .6, .4, 42), (28, .5, .3, 43))):
            a = math.radians(ang)
            parts += rock(f"fall{i}", (math.cos(a) * 1.5, math.sin(a) * 1.22, 0), w, w * .85, h, sd, n=7, rough=.2,
                          prof=[(0, .9), (.3, 1.0), (.7, .8), (1.0, .5)])
    ob = C.join_all(short, parts)
    paint_rock(ob, {"boulder": 1, "boulder_s": 2, "boulder_l": 3}[short], math.radians(104) if short == "boulder_l" else None)
    return ob


# ---------------------------------------------------------------- woodpile

def piece(cx, cz, R, rot, kind, yf, yb, cap, side, sides):
    """One split log lying along Y from yb to yf: a solid prism with a flat cut face at each end (cap colour) and the curved
    bark sides (side colour; only written for the pieces whose sides can be seen). Round = 6 sides, half = half round,
    quarter = a quarter-round wedge."""
    if kind == "round":
        pts = [(math.cos(rot + i * math.pi / 3) * R, math.sin(rot + i * math.pi / 3) * R) for i in range(6)]
    elif kind == "half":
        pts = [(math.cos(rot + i * math.pi / 3) * R * 1.25, math.sin(rot + i * math.pi / 3) * R * 1.25) for i in range(4)]
        mx, mz = math.cos(rot + math.pi / 2) * R * .53, math.sin(rot + math.pi / 2) * R * .53
        pts = [(x - mx, z - mz) for x, z in pts]
    else:
        pts = [(0, 0)] + [(math.cos(rot + i * math.pi / 4) * R * 1.6, math.sin(rot + i * math.pi / 4) * R * 1.6) for i in range(3)]
        mx, mz = math.cos(rot + math.pi / 4) * R * .71, math.sin(rot + math.pi / 4) * R * .71
        pts = [(x - mx, z - mz) for x, z in pts]
    pts = [(cx + x, cz + z) for x, z in pts]
    mid = (cx, (yf + yb) / 2, cz)
    out = [([(x, yf, z) for x, z in pts], cap, mid), ([(x, yb, z) for x, z in pts], cap, mid)]
    if sides:
        for i in range(len(pts)):
            (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % len(pts)]
            out.append(([(x0, yb, z0), (x1, yb, z1), (x1, yf, z1), (x0, yf, z0)], side, mid))
    return out


def woodpile():
    """Woodpile 3.0 x 1.2 x 1.7: real firewood, every piece its own solid lying along Y. Two layers (front and back, ends
    staggered a few cm) of 0.4 to 0.45 m pieces, 7 brick-offset rows of 6-sided round-ish logs, half rounds and quarter wedges
    about 0.2 to 0.25 m across, honey and tan cut faces to the front and back, brown bark sides; whole round logs close each
    row at the ends so the sides read as stacked bark. A thin dark slab hides deep in the middle. Two crossed stake pairs with
    rope at each end, and a roof of planks and two corrugated sheets with four stones."""
    rnd = random.Random(3)
    rows, dz, dx = 7, .19, .245
    caps_ = (C.BRASS_L, C.BRASS_L, C.BRASS_L, C.BRASS_L, PALE_2, PALE_2, PALE_2, (13, 0), (4, 2))
    barks = ((4, 2), (4, 2), (7, 0), (4, 2))
    faces = []
    parts = [C.block("filler", (0, 0, .7), (2.1, .08, 1.15), (7, 1))]
    for r in range(rows):
        z = .115 + r * dz
        n = 11 if r % 2 == 0 else 10
        n = 10 if r % 2 == 0 else 11
        for k in range(n):
            x = (k - (n - 1) / 2) * dx + rnd.uniform(-.008, .008)
            end = k in (0, n - 1)
            for sg in (1, -1):                                                              # front layer and back layer
                L = rnd.uniform(.4, .45)
                yo = rnd.uniform(.405, .45)
                y_out, y_in = sg * yo, sg * (yo - L)
                kind = "round" if (end or rnd.random() < .5) else rnd.choice(("half", "half", "quarter"))
                R = rnd.uniform(.12, .14) * (1.08 if end else 1.0)
                faces += piece(x, z + rnd.uniform(-.008, .008), R, rnd.uniform(0, 2 * math.pi), kind, y_out, y_in, rnd.choice(caps_), rnd.choice(barks),
                               end or rnd.random() < .35)
    parts.append(multi("firewood", faces))
    # stakes: two crossed pairs, one at each end
    for sx in (-1, 1):
        x = sx * 1.4
        parts.append(bar(f"stake_a{sx}", [(x, -.47, 0), (x, .34, 1.42)], [.045, .04], 6, C.WOOD_D, cap=PALE_3))
        parts.append(bar(f"stake_b{sx}", [(x + sx * .09, .47, 0), (x + sx * .09, -.34, 1.48)], [.045, .04], 6, C.WOOD_D, cap=PALE_3))
        parts.append(tube_path(f"rope{sx}", [(x - .06, -.09, .93), (x + .13 * sx, -.09, .93), (x + .13 * sx, .09, .87), (x - .06, .09, .87), (x - .06, -.09, .93)],
                               .014, ROPE, 3))
    # roof, 3.0 x 1.2: planks and two corrugated sheets, a deck beneath, two battens
    roof = []
    sheet = lambda name, x0, x1, color: poly(name, [(x0 + k * (x1 - x0) / 12, .075 + (.03 if k % 2 else 0)) for k in range(13)] +
                                              [(x1, .06), (x0, .06)], -.6, .6, color)
    roof.append(C.block("deck", (0, 0, .02), (3.0, 1.2, .03), C.WOOD))
    for i, (x0, x1) in enumerate(((-.56, .04), (.98, 1.46))):
        px = x0
        while px < x1 - .01:
            roof.append(C.block(f"plank{i}_{px:.2f}", (px + .085, rnd.uniform(-.02, .02), .06), (.16, rnd.uniform(1.14, 1.2), .035), C.WOOD))
            px += .17
    roof.append(sheet("sheet_a", -1.5, -.58, C.STEEL_L))
    roof.append(sheet("sheet_b", .04, .96, C.STEEL))
    for sy in (-1, 1):
        roof.append(C.block(f"batten{sy}", (0, sy * .45, .13), (3.1, .08, .06), C.WOOD))
    for i, (x, y) in enumerate(((-1.2, .45), (-.2, -.45), (.55, .45), (1.15, -.45))):
        roof.append(C.stone(f"stone{i}", (x, y, .14), .17 + .03 * (i % 2), C.CONCRETE, 50 + i))
    parts.append(group(roof, "grp_roof", pos=(0, 0, 1.44), rot=(-7, 0, 0)))
    return C.join_all("woodpile", parts)


# ---------------------------------------------------------------- log pile

def log_x(name, x0, x1, y, z, r0, r1, seed, wob=.012):
    """A debarked log along X, a little crooked and tapering, pale cut ends."""
    xs = [x0 + (x1 - x0) * t / 4 for t in range(5)]
    return bar(name, [(x, y, z) for x in xs], [r0 + (r1 - r0) * t / 4 for t in range(5)], 8, C.WOOD_L, cap=PALE, wob=wob, seed=seed)


def log_pile():
    """Log pile 4.0 x 2.0 x 1.5: three layers of debarked logs (5, 4, 3) stacked in a pyramid on two bearer logs, a stake at each
    corner tied with rope, pale cut ends, dark bark patches."""
    rnd = random.Random(8)
    R = .19
    parts = []
    for sx in (-1, 1):
        parts.append(bar(f"bearer{sx}", [(sx * 1.5, y, .19) for y in (-1.02, -.35, .35, 1.02)], [.19] * 4, 8, C.WOOD_D, cap=PALE_3, wob=.008, seed=sx + 5))
    z0 = .38 + R * .86
    patches = []
    for k, n in enumerate((5, 4, 3)):
        z = z0 + k * R * 1.78
        for i in range(n):
            y = (i - (n - 1) / 2) * (2 * R + .012) + rnd.uniform(-.008, .008)
            L = rnd.uniform(3.6, 3.84)
            cx = rnd.uniform(-.08, .08)
            parts.append(log_x(f"log{k}_{i}", cx - L / 2, cx + L / 2, y, z, R * rnd.uniform(.96, 1.0), R * rnd.uniform(.88, .94), 100 + 10 * k + i))
            if rnd.random() > .35:
                px = cx + rnd.uniform(-1.1, 1.1)
                patches.append(C.block(f"bark{k}_{i}", (px, y, z + R * .97), (rnd.uniform(.35, .65), .13, .03), C.WOOD_D))
    parts += patches
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.62, sy * 1.07
            parts.append(bar(f"stake{sx}{sy}", [(x, y, 0), (x, y + sy * .03, .98)], [.065, .055], 6, C.WOOD_D, cap=PALE_3, seed=sx * 3 + sy))
            parts.append(tube_path(f"rope{sx}{sy}", [(x - .06, y, .86), (x, y - .06, .86), (x + .06, y, .84), (x, y + .06, .84), (x - .06, y, .86)], .014, ROPE, 4))
    return C.join_all("log_pile", parts)


# ---------------------------------------------------------------- felled trunks

def trunk(name, pts, r0, r1, seed, n_stubs=8):
    """A felled trunk through pts (a straight line or nearly): rough ridged bark, a thicker butt, a thinner top, flat round
    honey-coloured cut ends with a dark ring, and branch stubs trimmed short, tapered, angled up and out, pale at the cut."""
    rnd = random.Random(seed)
    pts = [Vector(p) for p in pts]
    n = len(pts)
    radii = [r0 + (r1 - r0) * i / (n - 1) for i in range(n)]
    parts = [bar(name, pts, radii, 12, C.WOOD_D, cap=C.BRASS_L, ring=(7, 2), ring_k=.78, rough=.07, seed=seed)]
    seg = [0.0]
    for i in range(1, n):
        seg.append(seg[-1] + (pts[i] - pts[i - 1]).length)
    ts = sorted(rnd.uniform(.07, .93) for _ in range(n_stubs))
    for k, t in enumerate(ts):
        dist = t * seg[-1]
        i = max(j for j in range(n - 1) if seg[j] <= dist)
        f = (dist - seg[i]) / (seg[i + 1] - seg[i])
        p = pts[i].lerp(pts[i + 1], f)
        r = radii[i] + (radii[i + 1] - radii[i]) * f
        ax = (pts[i + 1] - pts[i]).normalized()
        up = (Vector((0, 0, 1)) - ax * ax.z).normalized()
        side = ax.cross(up).normalized()
        phi = math.radians(rnd.uniform(-75, 75))
        d = ((up * math.cos(phi) + side * math.sin(phi)) * math.cos(.45) + ax * math.sin(.45) * rnd.choice((-1, 1))).normalized()
        L = rnd.uniform(.13, .2)
        parts.append(bar(f"{name}_stub{k}", [p + d * r * .6, p + d * (r + L)], [.062, .036], 5, C.WOOD_D, cap=PALE_2))
    return parts


def trunks_felled():
    """Three straight felled trunks about 5 m long and 0.4 m thick, tapering: two lie side by side on the ground, touching, the
    third lies dead straight across both about 25 degrees to them, resting in the groove between their backs at its high end
    and sloping down to the ground at its cut end; 7 to 9 branch stubs each, grey-brown bark, honey cut ends."""
    parts = []
    parts += trunk("a", [(-2.5, -.2, .2), (0, -.2, .2), (2.4, -.2, .19)], .21, .17, 1, 8)
    parts += trunk("b", [(-2.3, .2, .2), (0, .2, .2), (2.55, .2, .19)], .2, .17, 2, 8)
    ca, sa = math.cos(math.radians(25)), math.sin(math.radians(25))
    xc = 1.3                                                                                # where it crosses the pair, 85% along its length
    cp = lambda t, z: (xc + (t - .85) * 4.9 * ca, (t - .85) * 4.9 * sa, z)
    parts += trunk("c", [cp(0, .21), cp(.85, .56), cp(1, .62)], .2, .16, 3, 9)
    ob = C.join_all("trunks_felled", parts)
    ob.data.transform(Matrix.Translation((0, .73, 0)))                                      # centre the footprint on the origin
    return ob


# ---------------------------------------------------------------- pipe stack

def pipe(name, cx, cz, y0, y1, sides=20, r_out=.6, r_in=.5, bell=.045, socket=.3, flip=False):
    """A concrete drainage pipe along Y, 1.2 outside and 1.0 bore: the barrel, a step up to a bell (socket flange) at the +Y end
    that is a shade wider than the barrel, the flat end face across the whole wall, and the bore."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    ys = y1 - socket
    prof = [(r_out, y0), (r_out, ys), (r_out + bell, ys), (r_out + bell, y1), (r_in, y1), (r_in, y0)]       # closed wall section (radius, y)
    ym = (y0 + y1) / 2
    rings = [[Vector((cx + math.cos(t) * r, (2 * ym - y) if flip else y, cz + math.sin(t) * r)) for t in ang] for r, y in prof]
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a_, b_ in zip(vr, vr[1:] + vr[:1]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a_[i], a_[j], b_[j], b_[i]))
    return obj(name, bm, C.CONCRETE)


def pipe_stack():
    """Six concrete drainage pipes 2.8 long, 1.2 across (1.0 bore, 20 sides) with a bell flange at one end, stacked 3-2-1 in a
    pyramid and lined up to within 2 cm. The bottom three and the top one have the flange at +Y; the middle two are turned
    end for end (flange at -Y), as on the sheet: 3.6 x 2.9 x 3.3."""
    spec = [(-1.2, .6), (0, .6), (1.2, .6), (-.6, .6 + 1.039), (.6, .6 + 1.039), (0, .6 + 2.078)]
    slide = [0, -.02, .015, .02, -.01, 0]
    parts = [pipe(f"pipe{i}", x, z, -1.4 + slide[i], 1.4 + slide[i], flip=i in (3, 4)) for i, (x, z) in enumerate(spec)]
    ob = C.join_all("pipe_stack", parts)
    axes = spec

    def fn(f):
        c = Vector(f.center)
        cx, cz = min(axes, key=lambda a: (a[0] - c.x) ** 2 + (a[1] - c.z) ** 2)
        rx, rz = c.x - cx, c.z - cz
        if abs(f.normal.y) < .5 and f.normal.x * rx + f.normal.z * rz < 0:
            return C.CONCRETE_D                                                              # the bore, dark
        if abs(f.normal.y) > .5:
            return C.CONCRETE_L                                                              # end faces and the step, paler
        return None

    paint(ob, fn)
    return ob


# ---------------------------------------------------------------- shrine

def shrine():
    """Wayside shrine (Bildstock) 1.0 x 1.0 x 2.4: three stone steps, a masonry pillar built of courses, an arched niche in the
    front holding a wooden cross and a small pale statue over a wooden shelf on two brackets, a pitched slate roof over a stone
    gable with a small cross on the front end of the ridge; moss at the foot, a chipped corner."""
    parts = []
    st = lambda n, c, s, col, seed: solid(n, c, s, col, jit=.006, seed=seed)
    parts += [st("step1", (0, 0, .04), (1.0, 1.0, .08), C.CONCRETE_D, 1), st("step2", (0, 0, .115), (.88, .88, .07), C.CONCRETE, 2),
              st("step3", (0, 0, .185), (.76, .76, .07), C.CONCRETE_L, 3)]
    z = .22
    for i, (h, col) in enumerate(((.26, C.CONCRETE), (.28, C.CONCRETE_L), (.26, C.CONCRETE_D), (.2, C.CONCRETE))):         # the lower pillar
        parts.append(st(f"course{i}", (0, 0, z + h / 2), (.6 - .01 * (i % 2), .6, h - .006), col, 10 + i))
        z += h
    zn0, zn1, za = 1.22, 1.56, 1.72                                                         # niche floor, springing, top of the arch
    parts.append(st("niche_floor", (0, 0, (z + zn0) / 2), (.6, .6, zn0 - z), C.CONCRETE_L, 20))
    parts.append(st("niche_back", (0, -.11, (zn0 + 1.86) / 2), (.6, .38, 1.86 - zn0), C.CONCRETE, 21))
    for sx in (-1, 1):
        parts.append(st(f"jamb{sx}", (sx * .225, .11, (zn0 + zn1) / 2), (.15, .38, zn1 - zn0), C.CONCRETE_D if sx < 0 else C.CONCRETE, 22 + sx))
    arch = [(-.3, zn1), (-.15, zn1), (-.135, zn1 + .06), (-.08, zn1 + .12), (0, za - .03), (.08, zn1 + .12), (.135, zn1 + .06), (.15, zn1), (.3, zn1), (.3, 1.86), (-.3, 1.86)]
    parts.append(poly("arch", arch, -.0, .3, C.CONCRETE_L))
    parts.append(C.block("shelf", (0, .35, 1.19), (.4, .13, .035), C.WOOD_D))
    for sx in (-1, 1):
        parts.append(C.beam(f"bracket{sx}", (sx * .13, .3, 1.1), (sx * .13, .39, 1.19), .03, .03, C.WOOD_D, up=(1, 0, 0)))
    parts.append(C.block("cross_v", (-.05, .15, 1.45), (.04, .03, .4), C.WOOD_D))
    parts.append(C.block("cross_h", (-.05, .15, 1.55), (.22, .03, .04), C.WOOD_D))
    prof = [(.06, 0), (.065, .04), (.05, .12), (.055, .18), (.04, .21), (.045, .26), (.0, .29)]
    bm = bmesh.new()
    skin(bm, [[Vector((.09 + math.cos(a) * r, .17 + math.sin(a) * r, 1.225 + zz)) for a in [2 * math.pi * (i + .5) / 6 for i in range(6)]] for r, zz in prof[:-1]]
         + [[Vector((.09, .17, 1.225 + prof[-1][1]))] * 6])
    parts.append(obj("statue", bm, C.WHITE_D))
    # the roof: a stone gable under two slate slabs, a ridge cap, a cross on the front end
    parts.append(poly("gable", [(-.3, 1.86), (.3, 1.86), (0, 2.1)], -.3, .3, C.CONCRETE_D))
    ang = math.degrees(math.atan2(.24, .3))
    for sx in (-1, 1):
        parts.append(solid(f"slab{sx}", (sx * .26, 0, 1.935), (.64, .8, .06), C.STEEL_D, rot=(0, sx * ang, 0), jit=.008, seed=40 + sx))
    parts.append(C.block("ridge", (0, 0, 2.145), (.1, .82, .05), C.STEEL_D))
    parts.append(C.block("cross_top_v", (0, .3, 2.26), (.035, .035, .3), C.RUST_D))
    parts.append(C.block("cross_top_h", (0, .3, 2.32), (.16, .035, .035), C.RUST_D))
    # moss and wear
    for k, (x, y, face) in enumerate(((.0, .305, 0), (-.22, .305, 0), (.305, .1, 1), (-.305, -.15, 1))):
        parts.append(C.block(f"moss{k}", (x, y, .28), (.22 if not face else .02, .02 if not face else .22, .1), MOSS))
    parts.append(C.block("moss_step", (.2, .505, .06), (.4, .02, .08), MOSS))
    parts.append(C.block("chip", (.31, .31, .24), (.09, .09, .05), C.CONCRETE_L))
    return C.join_all("shrine", parts)


# ---------------------------------------------------------------- build

MODELS = {
    "boulder": lambda: boulder("boulder"), "boulder_s": lambda: boulder("boulder_s"), "boulder_l": lambda: boulder("boulder_l"),
    "woodpile": woodpile, "log_pile": log_pile, "trunks_felled": trunks_felled, "pipe_stack": pipe_stack, "shrine": shrine,
}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    clamp_floor(ob)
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
