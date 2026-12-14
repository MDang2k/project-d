"""Builds the sandbag props of the Border Strip (catalog 11, docs/superpowers/specs/art/props-common-set-design.md):
sandbag_wall, sandbag_corner, sandbag_row, sandbag_pit, sandbag_heap.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_sandbags.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre (footprint centred on x and y, lowest point on z = 0), Z up, +Y is the front (the
side with the spill; the entrance of the pit). Collision comes from the layout box.
Every model shares one bag generator: a pillow with tied ends, three detail levels (see bag()).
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
from build_ak import ROOT, obj  # noqa: E402
from build_props_road import solid  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# new skins: low-contrast burlap, name prefix tex_sb_ (weave suggested by the small cells)
T.SKINS["tex_sb_sand"] = ((190, 168, 124), (
    ((200, 178, 134), 0.30, 30, 30, 0.15), ((172, 150, 108), 0.25, 38, 38, -0.15), ((150, 138, 104), 0.08, 4, 4, -0.10)))
T.SKINS["tex_sb_light"] = ((212, 192, 148), (
    ((222, 202, 158), 0.30, 30, 30, 0.15), ((194, 172, 130), 0.25, 38, 38, -0.15), ((170, 160, 124), 0.06, 4, 4, -0.10)))
T.SKINS["tex_sb_dark"] = ((158, 134, 98), (
    ((168, 144, 106), 0.30, 30, 30, 0.15), ((136, 114, 80), 0.25, 38, 38, -0.15), ((104, 92, 62), 0.07, 4, 4, -0.20)))
T.SKINS["tex_sb_olive"] = ((140, 138, 98), (
    ((150, 148, 108), 0.30, 30, 30, 0.15), ((120, 120, 82), 0.25, 38, 38, -0.15), ((140, 122, 86), 0.05, 4, 4, -0.10)))
T.SKINS["tex_sb_earth"] = ((156, 130, 96), (
    ((168, 142, 106), 0.30, 6, 6, 0.20), ((132, 108, 80), 0.25, 9, 9, -0.25), ((112, 96, 72), 0.05, 14, 14, 0.0)))
T.SKINS["tex_sb_spill"] = ((208, 188, 144), (
    ((218, 198, 154), 0.30, 18, 18, 0.20), ((190, 170, 128), 0.25, 24, 24, -0.15)))

# palette cells used as skin keys (the fallback colour is the cell's own)
SAND, SAND_L, SAND_D, SPILL, OLIVE_B, EARTH = (13, 0), (13, 2), (13, 1), (13, 3), (3, 1), (9, 1)
SKIN_OF = {k: {SAND: "tex_sb_sand", SAND_L: "tex_sb_light", SAND_D: "tex_sb_dark", SPILL: "tex_sb_spill",
               OLIVE_B: "tex_sb_olive", EARTH: "tex_sb_earth"}
           for k in ("wall", "corner", "row", "pit", "heap")}
MIX = [SAND, SAND, SAND, SAND, SAND_L, SAND_L, SAND_L, SAND_D, SAND_D, OLIVE_B, SAND, SAND_L]       # bag colours: mostly sand, a few darker or greener


# ---------------------------------------------------------------- the bag

def bag(name, c, yaw=0.0, tilt=(0.0, 0.0), L=.5, W=.27, H=.165, color=SAND, seed=0, kind="hex", rest=None):
    """A sandbag, origin at the middle of its underside, long axis along local X, then tilted (x, y) and turned (yaw), degrees.
    kind: 'rect' 10 verts / 14 tris (tent top), 'ridge' 14 verts / 20 tris (tied tips, tent top), 'hex' 16 verts / 24 tris (tied tips,
    flat top), 'full' 18 verts / 28 tris (tied tips, rounder top). Size and every vertex are jittered by seed so the stack looks hand-built. rest: the z the lowest
    point is moved to (the bag sits on that level, sunk a hair into it)."""
    rnd = random.Random(seed)
    L, W, H = L * rnd.uniform(.95, 1.05), W * rnd.uniform(.95, 1.06), H * rnd.uniform(.95, 1.06)
    hx, hy = L / 2, W / 2
    j = lambda: Vector((rnd.uniform(-1, 1) * L * .018, rnd.uniform(-1, 1) * W * .03, rnd.uniform(-1, 1) * H * .04))
    bm = bmesh.new()
    if kind == "rect":
        pl = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        bot = [bm.verts.new(Vector((x * hx * .97, y * hy * .9, 0)) + j()) for x, y in pl]
        mid = [bm.verts.new(Vector((x * hx, y * hy * 1.04, H * .55)) + j()) for x, y in pl]
        r0, r1 = bm.verts.new(Vector((-hx * .62, 0, H)) + j()), bm.verts.new(Vector((hx * .62, 0, H)) + j())
        for i in range(4):
            bm.faces.new((bot[i], bot[(i + 1) % 4], mid[(i + 1) % 4], mid[i]))
        bm.faces.new((mid[0], mid[1], r1, r0))
        bm.faces.new((mid[2], mid[3], r0, r1))
        bm.faces.new((mid[1], mid[2], r1))
        bm.faces.new((mid[3], mid[0], r0))
    else:
        pl = [(1.12, 0), (.82, 1), (-.82, 1), (-1.12, 0), (-.82, -1), (.82, -1)]            # tip, shoulder, shoulder, tip, shoulder, shoulder
        bot = [bm.verts.new(Vector((x * hx * .9, y * hy * .86, 0)) + j()) for x, y in pl]
        mid = [bm.verts.new(Vector((x * hx, y * hy * 1.04, H * (.3 if y == 0 else .55))) + j()) for x, y in pl]
        for i in range(6):
            bm.faces.new((bot[i], bot[(i + 1) % 6], mid[(i + 1) % 6], mid[i]))
        if kind == "full":
            top = [bm.verts.new(Vector((x * hx * .62, y * hy * .55, H)) + j()) for x, y in pl]
            for i in range(6):
                bm.faces.new((mid[i], mid[(i + 1) % 6], top[(i + 1) % 6], top[i]))
            bm.faces.new(top)
        elif kind == "hex":                                                       # flat quad top
            t = {(sx, sy): bm.verts.new(Vector((sx * hx * .55, sy * hy * .5, H)) + j()) for sx in (-1, 1) for sy in (-1, 1)}
            bm.faces.new((mid[1], mid[2], t[-1, 1], t[1, 1]))
            bm.faces.new((mid[4], mid[5], t[1, -1], t[-1, -1]))
            bm.faces.new((mid[5], mid[0], t[1, -1]))
            bm.faces.new((mid[0], t[1, 1], t[1, -1]))
            bm.faces.new((mid[0], mid[1], t[1, 1]))
            bm.faces.new((mid[2], mid[3], t[-1, 1]))
            bm.faces.new((mid[3], t[-1, -1], t[-1, 1]))
            bm.faces.new((mid[3], mid[4], t[-1, -1]))
            bm.faces.new((t[-1, -1], t[1, -1], t[1, 1], t[-1, 1]))
        else:                                                                     # 'ridge'
            rp, rm = bm.verts.new(Vector((hx * .38, 0, H)) + j()), bm.verts.new(Vector((-hx * .38, 0, H)) + j())
            bm.faces.new((mid[1], mid[2], rm, rp))
            bm.faces.new((mid[4], mid[5], rp, rm))
            bm.faces.new((mid[5], mid[0], rp))
            bm.faces.new((mid[0], mid[1], rp))
            bm.faces.new((mid[2], mid[3], rm))
            bm.faces.new((mid[3], mid[4], rm))
    m = Euler([math.radians(tilt[0]), math.radians(tilt[1]), math.radians(yaw)], "XYZ").to_matrix()
    for v in bm.verts:
        v.co = m @ v.co + Vector(c)
    if rest is not None:
        dz = rest - .004 - min(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z += dz
    return obj(name, bm, color)


def mound(name, c, r, h, color, seed, sides=6):
    """A little cone of spilled sand: sides quads up to a flat top (16 tris)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    bot = [bm.verts.new(Vector((c[0] + math.cos(a) * r * rnd.uniform(.85, 1.1), c[1] + math.sin(a) * r * rnd.uniform(.8, 1.1), c[2]))) for a in ang]
    top = [bm.verts.new(Vector((c[0] + math.cos(a) * r * .3, c[1] + math.sin(a) * r * .3, c[2] + h))) for a in ang]
    for i in range(sides):
        bm.faces.new((bot[i], bot[(i + 1) % sides], top[(i + 1) % sides], top[i]))
    bm.faces.new(top)
    return obj(name, bm, color)


def tear(parts, name, c, yaw, size=(.12, .03, .05), seed=0):
    """The ripped seam of a split bag: a dark gash proud of the cloth."""
    parts.append(solid(name, c, size, SAND_D, rot=(0, 0, yaw), jit=.004, seed=seed))


def trickle(parts, name, x, y, z_top, seed):
    """Sand running out of a tear down the front of the stack, piled at the foot."""
    parts.append(solid(name + "_run", (x, y, (z_top + .02) / 2), (.07, .03, z_top - .02), SPILL, jit=.004, seed=seed, taper=.4))
    parts.append(mound(name + "_pile", (x, y + .05, 0), .15, .05, SPILL, seed + 1))


def _seed(*a):
    return sum(ord(ch) * (k + 7) for k, ch in enumerate("|".join(map(str, a)))) & 0xffff


def pick(rnd):
    return MIX[rnd.randrange(len(MIX))]


# ---------------------------------------------------------------- stacking

def fill(parts, tag, rect, along, z0, mode, c, kind="hex", pitch_h=.165, depth_rows=2, rowphase=0, rest=True):
    """One course inside rect (x0, x1, y0, y1): mode 'S' = stretchers (long axis along the arm, two staggered rows across it),
    'H' = headers (long axis across the arm, 0.25 m apart). Segments run along `along` ('x' or 'y')."""
    x0, x1, y0, y1 = rect
    a0, a1, b0, b1 = (x0, x1, y0, y1) if along == "x" else (y0, y1, x0, x1)
    depth = b1 - b0
    rnd = random.Random(_seed(tag, c))
    spots = []                                                                    # (along centre, across centre, L, W)
    if mode == "S":
        rows = [b0 + depth * (k + .5) / depth_rows for k in range(depth_rows)]
        for k, rowc in enumerate(rows):
            bounds, a = [a0], a0 + (.25 if (k + rowphase) % 2 else .5)
            while a < a1 - .12:
                bounds.append(a)
                a += .5
            bounds.append(a1)
            for s, e in zip(bounds, bounds[1:]):
                spots.append(((s + e) / 2, rowc, (e - s) * 1.03, depth / depth_rows * 1.0))
    else:
        n = max(1, round((a1 - a0) / .25))
        for i in range(n):
            spots.append((a0 + (i + .5) * (a1 - a0) / n, (b0 + b1) / 2, depth * 1.0, (a1 - a0) / n * 1.05))
    out = []
    for i, (u, v, L, W) in enumerate(spots):
        u += rnd.uniform(-.008, .008)
        v += rnd.uniform(-.012, .012)
        yaw = (0 if (mode == "S") == (along == "x") else 90) + rnd.uniform(-4, 4)
        x, y = (u, v) if along == "x" else (v, u)
        out.append(bag(f"{tag}{c}_{i}", (x, y, z0), yaw, (rnd.uniform(-1.5, 1.5), rnd.uniform(-1.5, 1.5)), min(L, .56), W, pitch_h,
                       pick(rnd), seed=_seed(tag, c, i), kind=kind, rest=z0 if rest else None))
    parts.extend(out)
    return out


PITCH = .145


def wall():
    """Straight wall 2.0 x 0.5 x 0.6: four courses of bags, the stretcher courses two staggered rows deep (half bags at the
    ends), one course of headers tying the rows together; a split bag on the front with sand running down, one more gash."""
    parts = []
    for c, mode in enumerate("SHSS"):
        fill(parts, "w", (-1.0, 1.0, -.25, .25), "x", c * PITCH, mode, c, rowphase=c)
    tear(parts, "tear_a", (.52, .285, .29), 0, seed=1)
    trickle(parts, "spill", .52, .29, .26, 3)
    tear(parts, "tear_b", (-.55, .27, .43), 3, size=(.1, .03, .04), seed=5)
    return C.join_all("wall", parts)


def corner():
    """L-shaped corner, two arms 1.5 m, 0.5 deep, 0.6 tall: the arms swap which one runs through at every course so the
    joint interlocks. A split bag with a trickle on the outside of the long arm, another gash on the short arm."""
    parts = []
    for c, mode in enumerate("SHSS"):
        z = c * PITCH
        if c % 2 == 0:
            fill(parts, "cx", (0, 1.5, -.5, 0), "x", z, mode, c, rowphase=c, kind="rect")
            fill(parts, "cy", (0, .5, -1.5, -.5), "y", z, mode, c, rowphase=c, kind="rect")
        else:
            fill(parts, "cy", (0, .5, -1.5, 0), "y", z, mode, c, rowphase=c, kind="rect")
            fill(parts, "cx", (.5, 1.5, -.5, 0), "x", z, mode, c, rowphase=c, kind="rect")
    tear(parts, "tear_a", (1.0, -.515, .29), 180, seed=2)
    trickle(parts, "spill", 1.0, -.53, .26, 4)
    tear(parts, "tear_b", (.515, -1.05, .43), 90, size=(.1, .03, .04), seed=7)
    ob = C.join_all("corner", parts)
    ob.data.transform(Matrix.Translation((-.75, .75, 0)))                       # footprint centre to the origin
    return ob


def row():
    """A single low course 2.0 m long, 0.3 deep, 0.2 high: five bags end to end, tied tips touching; the fourth split along
    the top with sand spilled beside it."""
    rnd = random.Random(11)
    parts = []
    for i in range(5):
        parts.append(bag(f"b{i}", (-.8 + i * .4, rnd.uniform(-.012, .012), 0), rnd.uniform(-4, 4), (rnd.uniform(-1, 1), rnd.uniform(-1, 1)),
                         L=.44, W=.30, H=.2, color=pick(rnd), seed=40 + i, kind="full", rest=0))
    tear(parts, "tear", (.4, -.02, .2), 8, size=(.16, .03, .03), seed=9)
    parts.append(mound("spill", (.46, .2, 0), .11, .035, SPILL, 10))
    return C.join_all("row", parts)


def pit():
    """Round emplacement ring, 3.0 outer / 2.0 inner diameter, 0.8 high: four courses, two rows of staggered bags (every course
    shifted half a bag), an entrance 0.8 wide towards +Y with ragged ends, three loose bags in front, a disc of bare earth
    inside. Origin at the centre of the ring."""
    parts = []
    H, pitch = .21, .196
    rows = [(1.125, 11), (1.375, 14)]
    gh = math.degrees(math.asin(.4 / 1.25))
    for k in range(4):
        rnd = random.Random(70 + k)
        for ri, (r, n) in enumerate(rows):
            step = (360 - 2 * gh) / n
            half = (k + ri) % 2 == 1
            arc = math.radians(step) * r
            if half:                                                              # a half bag at each end, the rest shifted half a step
                centres = ([(90 + gh + step * .25, arc * .5)] + [(90 + gh + (i + 1) * step, arc) for i in range(n - 1)]
                           + [(90 + gh + (n - .25) * step, arc * .5)])
            else:
                centres = [(90 + gh + (i + .5) * step, arc) for i in range(n)]
            for i, (ang, ln) in enumerate(centres):
                a = math.radians(ang)
                parts.append(bag(f"p{k}_{ri}_{i}", (r * math.cos(a), r * math.sin(a), k * pitch), ang + 90 + rnd.uniform(-4, 4),
                                 (rnd.uniform(-1.5, 1.5), rnd.uniform(-1.5, 1.5)), L=ln * 1.05, W=.27, H=H, color=pick(rnd),
                                 seed=500 + k * 50 + ri * 20 + i, kind="rect", rest=k * pitch))
    for i, (x, y, yaw, z, tl) in enumerate(((-.32, 1.78, 12, 0, (0, 0)), (.3, 1.7, -22, 0, (0, 0)), (-.02, 1.74, 95, .15, (3, 0)))):
        parts.append(bag(f"loose{i}", (x, y, z), yaw, tl, L=.5, W=.27, H=.19, color=pick(random.Random(i + 3)), seed=900 + i, kind="rect", rest=z))
    tear(parts, "tear_a", (1.22, .66, .43), 30, size=(.1, .03, .05), seed=12)
    bm = bmesh.new()                                                              # the bare earth inside, a ragged disc
    rnd = random.Random(5)
    bm.faces.new([bm.verts.new(Vector((math.cos(a) * 1.1 * rnd.uniform(.97, 1.03), math.sin(a) * 1.1 * rnd.uniform(.97, 1.03), .012)))
                  for a in (2 * math.pi * i / 12 for i in range(12))][::-1])
    parts.append(obj("earth", bm, EARTH))
    return C.join_all("pit", parts)


def heap():
    """Five bags dumped in a small pile, about 0.8 x 0.7 x 0.35: three on the ground at different angles, one across them, one
    leaning on top; the top bag split open with a trail of sand over the side."""
    parts = []
    spec = []                                                                     # centre, yaw, tilt, z, rest
    for k, a in enumerate((80, 200, 320)):                                        # three bags radiating from the middle
        spec.append(((.15 * math.cos(math.radians(a)), .15 * math.sin(math.radians(a))), a + 8 * (k - 1), (0, 0), 0, 0))
    spec += [((.0, .02), 35, (3, 5), .1, None), ((.02, -.02), 160, (-8, 10), .18, None)]
    for i, (c, yaw, tl, z, rest) in enumerate(spec):
        parts.append(bag(f"b{i}", (c[0], c[1], z), yaw, tl, L=.46, W=.27, H=.15, color=(SAND, SAND_L, SAND, SAND_D, SAND)[i], seed=60 + i,
                         kind="full", rest=rest))
    tear(parts, "tear", (.4, -.02, .2), 8, size=(.16, .03, .03), seed=9)
    parts.append(mound("spill", (.46, .2, 0), .11, .035, SPILL, 10))
    return C.join_all("row", parts)


def pit():
    """Round emplacement ring, 3.0 outer / 2.0 inner diameter, 0.8 high: four courses, two rows of staggered bags (every course
    shifted half a bag), an entrance 0.8 wide towards +Y with ragged ends, three loose bags in front, a disc of bare earth
    inside. Origin at the centre of the ring."""
    parts = []
    H, pitch = .21, .196
    rows = [(1.125, 11), (1.375, 14)]
    gh = math.degrees(math.asin(.4 / 1.25))
    for k in range(4):
        rnd = random.Random(70 + k)
        for ri, (r, n) in enumerate(rows):
            step = (360 - 2 * gh) / n
            half = (k + ri) % 2 == 1
            arc = math.radians(step) * r
            if half:                                                              # a half bag at each end, the rest shifted half a step
                centres = ([(90 + gh + step * .25, arc * .5)] + [(90 + gh + (i + 1) * step, arc) for i in range(n - 1)]
                           + [(90 + gh + (n - .25) * step, arc * .5)])
            else:
                centres = [(90 + gh + (i + .5) * step, arc) for i in range(n)]
            for i, (ang, ln) in enumerate(centres):
                a = math.radians(ang)
                parts.append(bag(f"p{k}_{ri}_{i}", (r * math.cos(a), r * math.sin(a), k * pitch), ang + 90 + rnd.uniform(-4, 4),
                                 (rnd.uniform(-1.5, 1.5), rnd.uniform(-1.5, 1.5)), L=ln * 1.05, W=.27, H=H, color=pick(rnd),
                                 seed=500 + k * 50 + ri * 20 + i, kind="rect", rest=k * pitch))
    for i, (x, y, yaw, z, tl) in enumerate(((-.32, 1.78, 12, 0, (0, 0)), (.3, 1.7, -22, 0, (0, 0)), (-.02, 1.74, 95, .15, (3, 0)))):
        parts.append(bag(f"loose{i}", (x, y, z), yaw, tl, L=.5, W=.27, H=.19, color=pick(random.Random(i + 3)), seed=900 + i, kind="rect", rest=z))
    tear(parts, "tear_a", (1.22, .66, .43), 30, size=(.1, .03, .05), seed=12)
    bm = bmesh.new()                                                              # the bare earth inside, a ragged disc
    rnd = random.Random(5)
    bm.faces.new([bm.verts.new(Vector((math.cos(a) * 1.1 * rnd.uniform(.97, 1.03), math.sin(a) * 1.1 * rnd.uniform(.97, 1.03), .012)))
                  for a in (2 * math.pi * i / 12 for i in range(12))][::-1])
    parts.append(obj("earth", bm, EARTH))
    return C.join_all("pit", parts)


def heap():
    """Five bags dumped in a small pile, about 0.8 x 0.7 x 0.35: three on the ground at different angles, one across them, one
    leaning on top; the top bag split open with a trail of sand over the side."""
    parts = []
    spec = [  # centre, yaw, tilt, z, rest
        ((-.1, -.12), 18, (0, 0), 0, 0), ((.14, .1), -38, (0, 0), 0, 0), ((-.18, .14), 74, (0, 0), 0, 0),
        ((.0, .0), 105, (3, 5), .1, None), ((.03, -.02), 28, (-8, 10), .18, None)]
    for i, (c, yaw, tl, z, rest) in enumerate(spec):
        parts.append(bag(f"b{i}", (c[0], c[1], z), yaw, tl, L=.46, W=.27, H=.15, color=(SAND, SAND_L, SAND, SAND_D, SAND)[i], seed=60 + i,
                         kind="full", rest=rest))
    tear(parts, "tear", (.05, -.08, .325), 28, size=(.13, .03, .04), seed=13)
    parts.append(mound("pile", (.27, -.2, 0), .15, .04, SPILL, 15))
    parts.append(solid("trail", (.44, -.3, .008), (.28, .1, .016), SPILL, rot=(0, 0, 35), jit=.004, seed=16, taper=.5))
    return C.join_all("heap", parts)


MODELS = {"sandbag_wall": ("wall", wall), "sandbag_corner": ("corner", corner), "sandbag_row": ("row", row), "sandbag_pit": ("pit", pit),
          "sandbag_heap": ("heap", heap)}


# ---------------------------------------------------------------- build

def build(short):
    skinkey, fn = MODELS[short]
    out_id = "prop_common_" + short
    C.clear()
    ob = fn()
    ob.name = ob.data.name = out_id
    zmin = min(v.co.z for v in ob.data.vertices)
    ob.data.transform(Matrix.Translation((0, 0, -zmin)))                       # lowest point on the floor
    ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[skinkey], WORK)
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
