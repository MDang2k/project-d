"""Builds the border obstacle props of catalog 9 (docs/art/prop-reference-prompts.md) for the "Border Strip" map from the
designer's sheet: wire_coil, tank_trap, tank_trap_row, patrol_slab, trench_lip.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_border_obstacles.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, +Y front, origin at the floor centre, lowest point z = 0. Exception: trench_lip, a ditch module 4 m long (Y), whose
origin sits at ground level in the middle of the ditch: the ground is z = 0, the floor z = -1.5 and the lip up to z = +0.25.
wire_coil lies along X, patrol_slab slabs run along Y at x = -1 and +1, the trench's steep concrete wall and lip are on +X (east),
its gentle earth bank (the ramp) on -X (west). Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# new skins: low-contrast, name prefix tex_bo_ (u runs along the longest face edge, a few cells along u and many along v draw the
# rust as thin streaks)
T.SKINS["tex_bo_rust"] = ((122, 74, 54), (
    ((136, 84, 60), 0.30, 3, 3, 0.20), ((100, 62, 46), 0.20, 4, 4, -0.20), ((150, 98, 62), 0.05, 14, 3, -0.40),
    ((84, 70, 62), 0.03, 6, 6, -0.30)))
T.SKINS["tex_bo_steel"] = ((98, 100, 100), (
    ((110, 112, 112), 0.30, 3, 3, 0.20), ((84, 86, 86), 0.20, 4, 4, -0.20), ((130, 92, 66), 0.05, 14, 3, -0.40)))
T.SKINS["tex_bo_concrete"] = ((146, 144, 136), (
    ((132, 130, 122), 0.30, 3, 3, -0.30), ((160, 158, 150), 0.22, 4, 4, 0.20), ((112, 108, 100), 0.05, 2, 12, -0.40),
    ((124, 134, 108), 0.012, 5, 5, 0.0)))
T.SKINS["tex_bo_slab"] = ((142, 140, 132), (                       # as tex_bo_concrete; perforated() punches the round holes
    ((128, 126, 118), 0.30, 3, 3, -0.30), ((156, 154, 146), 0.22, 4, 4, 0.20), ((110, 106, 98), 0.05, 2, 12, -0.40),
    ((122, 132, 106), 0.015, 5, 5, 0.0)))
T.SKINS["tex_bo_earth"] = ((98, 80, 60), (
    ((110, 90, 68), 0.30, 3, 3, 0.20), ((80, 64, 48), 0.22, 4, 4, -0.20), ((128, 112, 88), 0.04, 8, 8, 0.0)))
T.SKINS["tex_bo_grass"] = ((98, 108, 62), (
    ((110, 120, 72), 0.30, 3, 3, 0.20), ((82, 92, 52), 0.20, 4, 4, -0.20), ((124, 104, 64), 0.05, 6, 6, -0.20)))

PITCH = 64                                                         # slab holes: a 0.25 m grid, 0.08 m wide, on the 256 px = 1 m tile
_image = T.image


def perforated(name, pixels, data=False):
    """Hands tex_bo_slab and its normal map to the texture writer with a grid of round holes drawn in."""
    if name.startswith("tex_bo_slab"):
        n = pixels.shape[0]
        yy, xx = np.mgrid[0:n, 0:n]
        d = np.hypot(xx % PITCH - (PITCH - 1) / 2, yy % PITCH - (PITCH - 1) / 2)
        hole = np.clip((10.5 - d) / 1.5, 0, 1)                      # 10.24 px = 0.04 m radius
        if data:
            h = -hole
            gy, gx = np.gradient(h)
            nrm = pixels * 2 - 1
            nrm[..., 0] += -gx * 5
            nrm[..., 1] += -gy * 5
            nrm /= np.linalg.norm(nrm, axis=2)[..., None]
            pixels = nrm * .5 + .5
        else:
            rim = np.clip(1 - np.abs(d - 12.5) / 1.8, 0, 1) * .06    # a faint pale lip round each hole
            pixels = pixels * (1 - hole[..., None]) + np.array((.17, .16, .15)) * hole[..., None] + rim[..., None]
    return _image(name, pixels, WORK, data)


T.image = lambda name, pixels, folder, data=False: perforated(name, pixels, data)

EARTH = C.WOOD_D                                                    # palette cell standing for the earth skin
GRASS = (3, 1)
TUFT = [(3, 2), (3, 0), (3, 2)]
RUST_P, RUST_N = C.RUST, C.RUST_D
STEEL = C.STEEL_D

SKIN_OF = {
    "wire_coil": {RUST_P: "tex_bo_rust"},
    "tank_trap": {RUST_P: "tex_bo_rust", RUST_N: "tex_bo_rust"},
    "tank_trap_row": {RUST_P: "tex_bo_rust", RUST_N: "tex_bo_rust", EARTH: "tex_bo_earth"},
    "patrol_slab": {C.CONCRETE_L: "tex_bo_concrete", C.CONCRETE: "tex_bo_concrete", RUST_P: "tex_bo_rust", GRASS: "tex_bo_grass"},
    "trench_lip": {EARTH: "tex_bo_earth", C.CONCRETE_L: "tex_bo_concrete", C.CONCRETE: "tex_bo_concrete", STEEL: "tex_bo_steel"},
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


def ring_loft(name, rings, color, caps=True):
    bm = bmesh.new()
    skin(bm, rings, caps=caps)
    return obj(name, bm, color)


def bounds(ob):
    vs = [v.co for v in ob.data.vertices]
    return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
            Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))


def ground(ob, centre=True):
    """Moves the mesh so its lowest point is z = 0 (and its footprint centred on x and y)."""
    lo, hi = bounds(ob)
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2 if centre else 0, -(lo.y + hi.y) / 2 if centre else 0, -lo.z)))
    ob.data.update()


def prism_xz(name, pts, y0, y1, color):
    """A slab from a polygon in the XZ plane, pushed along Y from y0 to y1."""
    bm = bmesh.new()
    skin(bm, [[Vector((x, y, z)) for x, z in pts] for y in (y0, y1)])
    return obj(name, bm, color)


def reuv(ob, fns):
    """After T.apply: faces of the textured material fns[name] get planar UVs fn(point, face normal), so the skin runs on across faces."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        fn = fns.get(mesh.materials[f.material_index].name)
        if fn:
            for i in f.loop_indices:
                uv[i].uv = fn(mesh.vertices[mesh.loops[i].vertex_index].co, f.normal)


def girder(name, c, d, L, zlo, zhi, color, w=.1, t=.014):
    """An L-profile steel angle w x w, thickness t, along d through c, 1.2 long on the axis; both ends are cut flat in the planes
    z = zlo (the foot, resting on the ground) and z = zhi. The apex of the L points down and out."""
    d = Vector(d).normalized()
    u = Vector((-d.y, d.x, 0)).normalized()
    v = d.cross(u)
    la, lb = (u + v).normalized(), (v - u).normalized()
    prof = [(0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w)]
    rings = []
    for s, zt in ((-1, zlo), (1, zhi)):
        ring = []
        for a, b in prof:
            p = Vector(c) + d * (s * L / 2) + la * (a - w * .3) + lb * (b - w * .3)
            ring.append(p + d * ((zt - p.z) / d.z))
        rings.append(ring)
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


# ---------------------------------------------------------------- 1 wire coil

def wire_coil():
    """Barbed concertina coil lying on the ground along X, about 3.0 m long and 0.9 m across: a loose, springy helix of twelve
    loops (uneven spacing, radius and centre, flattened a little and sagging toward the ground in the middle) wound from a rusted
    strand (two crossed flat bands, about 3 cm across), a chunky steel cross-spike barb (0.18 m, two crossed double spikes) about every
    0.6 turn, and a short steel pin driven in at each end."""
    rnd = random.Random(11)
    turns, per, R = 12, 10, .43
    pitch = [rnd.uniform(.18, .32) for _ in range(turns)]
    k = 2.86 / sum(pitch)
    pitch = [p * k for p in pitch]
    wob = [rnd.uniform(-1, 1) for _ in range(turns + 2)]
    wy = [rnd.uniform(-.03, .03) for _ in range(turns + 2)]
    wz = [rnd.uniform(-.025, .025) for _ in range(turns + 2)]
    pts = []                                                        # (position, radial direction) along the strand
    x0 = -1.43
    for t_i in range(turns):
        for j in range(per + (1 if t_i == turns - 1 else 0)):
            f = j / per
            x = x0 + pitch[t_i] * f
            a = 2 * math.pi * f + .6 * t_i
            L = lambda arr: arr[t_i] + (arr[t_i + 1] - arr[t_i]) * f
            r = R * (1 + .07 * L(wob)) * rnd.uniform(.985, 1.015)
            sag = .04 * (x / 1.43) ** 2 - .04                  # the middle rests lower than the ends
            c = Vector((x, L(wy), R + sag + L(wz)))
            n = Vector((0, math.cos(a), .93 * math.sin(a))).normalized()
            pts.append((c + Vector((0, r * math.cos(a), r * .93 * math.sin(a))), n))
        x0 += pitch[t_i]
    w = .032
    bm = bmesh.new()
    skin(bm, [[p + Vector((-w / 2, 0, 0)), p + Vector((w / 2, 0, 0))] for p, n in pts], closed=False, caps=False)   # the axial band
    skin(bm, [[p + n * (w / 2), p - n * (w / 2)] for p, n in pts], closed=False, caps=False)                    # the radial band
    parts = [obj("strand", bm, RUST_P)]
    bm = bmesh.new()                                                                   # barbs: two crossed double spikes
    for i in range(4, len(pts) - 2, 6):
        p, n = pts[i]
        tg = (pts[i + 1][0] - pts[i - 1][0]).normalized()
        for ax in (Vector((1, 0, 0)), n):
            side = ax.cross(tg).normalized()
            ring = [bm.verts.new(p + (side * math.cos(th) + tg * math.sin(th)) * .015) for th in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
            tips = [bm.verts.new(p + ax * .09), bm.verts.new(p - ax * .09)]
            for j in range(3):
                bm.faces.new((ring[j], ring[(j + 1) % 3], tips[0]))
                bm.faces.new((ring[(j + 1) % 3], ring[j], tips[1]))
    parts.append(obj("barbs", bm, STEEL))
    ob = C.join_all("coil", parts)
    ground(ob)
    pins = [ob]
    for s in (-1, 1):
        x = s * 1.5
        pins.append(tube_path(f"pin{s}", [(x, 0, 0), (x + s * .06, .02, .27)], .012, STEEL, 4))
        pins.append(C.drum(f"pin_head{s}", (x + s * .06, .02, .26), (x + s * .062, .02, .295), .03, STEEL, 5))
    return C.join_all("wire_coil", pins)


# ---------------------------------------------------------------- 2 + 3 tank traps

COS_T = 1 / 1.2                                                    # 1.2 m girders standing 1.0 m tall: cos(tilt) = 1 / 1.2
SIN_T = math.sqrt(1 - COS_T ** 2)


def mound(name, c, r, h, seed):
    """A low heap of earth round the foot of a sunk trap."""
    rnd = random.Random(seed)
    rings = []
    for k, (rf, z) in enumerate(((1.0, 0.0), (.8, h * .65), (.45, h))):
        rings.append([Vector((c[0] + math.cos(a) * r * rf * rnd.uniform(.85, 1.1), c[1] + math.sin(a) * r * rf * rnd.uniform(.85, 1.1), z))
                      for a in (2 * math.pi * (i + .5) / 8 for i in range(8))])
    return ring_loft(name, rings, EARTH)


def trap_parts(tag, yaw, sink=0.0):
    """Three 1.2 m steel angles crossed at the centre, 1.0 m tall (less `sink`, the part of it under the ground, which is simply
    clipped: the girders end in the plane z = 0), welded under a hexagon plate. Centre on the axis x = y = 0."""
    parts = []
    zc = .5 - sink
    for i in range(3):
        a = math.radians(yaw + 120 * i)
        d = (SIN_T * math.cos(a), SIN_T * math.sin(a), COS_T)
        parts.append(girder(f"girder{tag}{i}", (0, 0, zc), d, 1.2, 0.0, 1.0 - sink, RUST_P))
    parts.append(C.drum(f"weld{tag}", (0, 0, zc - .045), (0, 0, zc + .045), .07, RUST_N, 6))
    return parts


def tank_trap():
    """Single anti-vehicle hedgehog: three steel angles (L profile 0.1 m) 1.2 m long crossed at the centre and welded under a hex
    plate, standing 1.0 m tall on three flat-cut points; rusted brown-red."""
    return C.join_all("tank_trap", trap_parts("", 20))


def tank_trap_row():
    """Three hedgehogs side by side along X (centres 0.9 m apart, about 0.3 m between the feet): the left one stands, the middle
    one is tipped 14 degrees, the right one is sunk 0.15 m into a little heap of earth (only the visible part exists)."""
    out = []
    for k, (x, yaw, tip, sink) in enumerate(((-.9, 20, 0, 0), (0, 70, 14, 0), (.9, 5, 0, .15))):
        ob = group(trap_parts(str(k), yaw, sink), f"trap{k}", pos=(x, 0, 0), rot=(0, tip, 0))
        if tip:
            lo, _ = bounds(ob)
            ob.data.transform(Matrix.Translation((0, 0, -lo.z)))
        out.append(ob)
    out.append(mound("heap", (.9, 0, 0), .42, .1, 5))
    for i, (x, y, s) in enumerate(((.62, -.28, .1), (1.2, .24, .12), (.98, .42, .08))):
        out.append(C.stone(f"clod{i}", (x, y, s * .3 - .01), s, EARTH, 30 + i))
    return C.join_all("tank_trap_row", out)


# ---------------------------------------------------------------- 4 patrol slab

def slab_piece(name, pts, y_o, ang, color, z1=.12):
    """A precast piece from an XY polygon, 0 to z1 thick, turned `ang` about the X axis through (y_o, z = 0) so the cracked
    edge rises a little out of the ground."""
    ca, sa = math.cos(ang), math.sin(ang)
    rings = []
    for z in (0.0, z1):
        ring = []
        for x, y in pts:
            r = y - y_o
            ring.append(Vector((x, y_o + r * ca - z * sa, r * sa + z * ca)))
        rings.append(ring)
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def lift_loop(name, x, y):
    return tube_path(name, [(x - .09, y, .1), (x - .09, y, .17), (x - .05, y, .225), (x + .05, y, .225), (x + .09, y, .17), (x + .09, y, .1)],
                     .014, RUST_P, 4)


def tuft(name, x, y, z, rnd, h=.16, blades=4):
    parts = []
    for b in range(blades):
        a = rnd.uniform(0, 2 * math.pi)
        parts.append(C.cone(f"{name}_{b}", (x + math.cos(a) * .015, y + math.sin(a) * .015, z), h * rnd.uniform(.7, 1.15), .016,
                            TUFT[b % 3], 3, (math.cos(a) * .05, math.sin(a) * .05)))
    return parts


def patrol_slab():
    """Pair of precast concrete lane slabs 3.0 x 1.0 x 0.12 running along Y at x = -1 and +1 with a 1.0 m gap of earth and
    grass between them. Their tops carry a 0.25 m grid of round 0.08 m holes (drawn in the texture), two rusty lifting loops per slab
    at opposite corners, a crack across each (the halves a little out of line, one slightly tipped), a corner broken off the east
    slab (the chunk lies beside it) and grass tufts in the gap and along the cracks."""
    rnd = random.Random(3)
    parts = []
    loops = []
    tufts = []

    def piece_pair(tag, cx, y0, color, sgn, broken=False):
        x0, x1 = cx - .5, cx + .5
        z = [(cx - .5, 0), (cx - .15, .07), (cx + .15, -.05), (cx + .5, .03)]
        lo = [(x0, -1.5), (x1, -1.5)] + [(x, y0 + dy - .008) for x, dy in reversed(z)]
        up = [(x, y0 + dy + .008) for x, dy in z] + ([(x1, 1.5 - .3), (x1 - .4, 1.5), (x0, 1.5)] if broken else [(x1, 1.5), (x0, 1.5)])
        parts.append(slab_piece(f"slab{tag}_lo", lo, -1.5, math.radians(1.1 * sgn), color))
        parts.append(slab_piece(f"slab{tag}_up", up, 1.5, -math.radians(1.7 * sgn), color))
        for j, (x, dy) in enumerate(z[1:3]):                                              # grass pushing up through the crack
            tufts.extend(tuft(f"ct{tag}{j}", x, y0 + dy, .12, rnd, .11, 3))
        loops.append(lift_loop(f"loop{tag}0", cx - .32, 1.36))
        loops.append(lift_loop(f"loop{tag}1", cx + .32, -1.36))
        if broken:                                                                        # the chunk that fell off, lying beside the slab
            c = [(x1, 1.5 - .3), (x1 - .4, 1.5), (x1, 1.5)]
            mx, my = sum(p[0] for p in c) / 3, sum(p[1] for p in c) / 3
            a = math.radians(28)
            moved = [(mx + (x - mx) * math.cos(a) - (y - my) * math.sin(a) + .09, my + (x - mx) * math.sin(a) + (y - my) * math.cos(a) + .03)
                     for x, y in c]
            parts.append(slab_piece(f"chunk{tag}", moved, my, math.radians(4), color, z1=.11))

    piece_pair("a", -1.0, .35, C.CONCRETE_L, 1)
    piece_pair("b", 1.0, -.45, C.CONCRETE, -1, broken=True)
    parts.append(C.block("gap", (0, 0, .015), (.98, 3.0, .03), GRASS))
    for i, (x, y) in enumerate(((-.3, -1.0), (.22, -.45), (-.18, .5), (.3, 1.1), (.05, -1.38), (-.2, 1.4))):
        tufts.extend(tuft(f"gt{i}", x, y, .025, rnd, rnd.uniform(.14, .22)))
    ob = C.join_all("patrol_slab", parts + loops + tufts)
    return ob


def slab_uv(p, n):
    """Top of a slab piece: the planar grid of the holes, centred on the slab (x = -1 and +1)."""
    cx = -1.0 if p.x < 0 else 1.0
    return (p.y + 1.5, p.x - cx + .5)


# ---------------------------------------------------------------- 5 trench lip

def trench_lip():
    """4.0 m module (Y) of an anti-vehicle trench: a V-shaped ditch 3.0 m wide and 1.5 m deep with lumpy dark earth walls, a
    gentle earth bank (the ramp) on the west, a steeper wall faced with concrete plates on the east that ends in a 0.4 m wide, 0.25 m
    tall concrete lip capped by a steel angle edge, and a few earth clods on the floor. Ground surface z = 0, floor z = -1.5, lip
    up to z = +0.25; the ends of the earth match so modules tile."""
    rnd = random.Random(21)
    P = [(-1.5, 0), (-1.2, -.22), (-.85, -.55), (-.5, -.92), (-.15, -1.3), (.15, -1.5), (.55, -1.5), (1.05, -.7), (1.5, 0),
         (1.62, 0), (1.62, -1.6), (-1.5, -1.6)]
    free = (1, 2, 3, 4, 7)                                                              # the points on the walls
    sections = []
    for y in (-2.0, -1.0, 0.0, 1.0, 2.0):
        if y == 2.0:
            sections.append(sections[0])
            continue
        sections.append([(x + (rnd.uniform(-.06, .06) if i in free else 0), z + (rnd.uniform(-.05, .05) if i in free else 0))
                         for i, (x, z) in enumerate(P)])
    rings = [[Vector((x, y, z)) for x, z in pts] for y, pts in zip((-2.0, -1.0, 0.0, 1.0, 2.0), sections)]
    parts = [ring_loft("earth", rings, EARTH)]
    nx, nz = -.845 * .12, .535 * .12                                                    # the facing plates stand 0.12 proud of the wall
    face = [(.55 + nx, -1.5 + nz), (1.5 + nx, nz), (1.5, 0), (.55, -1.5)]
    parts.append(prism_xz("face_a", face, -2.0, -.015, C.CONCRETE_L))
    parts.append(prism_xz("face_b", [(x, z + .008) for x, z in face], .015, 2.0, C.CONCRETE))
    lip = [(1.40, -.06), (1.40, .25), (1.80, .25), (1.80, -.06)]
    parts.append(prism_xz("lip_a", lip, -2.0, -.015, C.CONCRETE))
    parts.append(prism_xz("lip_b", [(x, z + .012) for x, z in lip], .015, 2.0, C.CONCRETE_L))
    for k, (y0, y1) in enumerate(((-2.0, -.01), (.01, 2.0))):                           # the steel angle capping the lip
        parts.append(C.block(f"angle_top{k}", (1.44, (y0 + y1) / 2, .258), (.15, y1 - y0, .016), STEEL))
        parts.append(C.block(f"angle_side{k}", (1.385, (y0 + y1) / 2, .2), (.03, y1 - y0, .12), STEEL))
    for i, (x, y, s) in enumerate(((.3, -1.2, .2), (.45, .5, .17), (.2, 1.4, .15), (.05, -.2, .13))):   # clods on the floor
        parts.append(C.stone(f"clod{i}", (x, y, -1.5 + s * .3 - .02), s, EARTH, 40 + i))
    return C.join_all("trench_lip", parts)


def earth_uv(p, n):
    return (p.x, p.z) if abs(n.y) > .7 else (p.y, p.x - .5 * p.z)


# ---------------------------------------------------------------- build

MODELS = {"wire_coil": wire_coil, "tank_trap": tank_trap, "tank_trap_row": tank_trap_row, "patrol_slab": patrol_slab,
          "trench_lip": trench_lip}
HERO = {"trench_lip": (-1.0, -1.2, .9)}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    if short in ("wire_coil", "tank_trap", "tank_trap_row", "patrol_slab"):
        lo, _ = bounds(ob)
        ob.data.transform(Matrix.Translation((0, 0, -lo.z)))
        ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    if short == "patrol_slab":
        slot = len(ob.data.materials)
        ob.data.materials.append(T.skin("tex_bo_slab", WORK))
        uv = ob.data.uv_layers["UVMap"].data
        for f in ob.data.polygons:
            if f.normal.z > .7 and ob.data.materials[f.material_index].name == "tex_bo_concrete":   # the tops, not the grass or the loops
                f.material_index = slot
                for i in f.loop_indices:
                    uv[i].uv = slab_uv(ob.data.vertices[ob.data.loops[i].vertex_index].co, f.normal)
    if short == "trench_lip":
        reuv(ob, {"tex_bo_earth": earth_uv})
    tris, lo, hi = C.stats()
    hero = HERO.get(short, (-1.0, -1.3, .7))
    C.finish(out_id, "props/common", hero=hero)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", hero), ("hero2", (-hero[0], -hero[1], hero[2]))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
