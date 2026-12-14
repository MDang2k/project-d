"""Builds the field-camp and border-post gear of the Border Strip map (docs/superpowers/specs/art/props-common-set-design.md)
from the designer's sheets: tent_military, kennel, fuel_tank, fuel_pump.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_border_camp.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre, Z up. +Y is the front (the kennel mouth, the pump dial, the tank's plate side); the tent's long
axis runs along X and its door gable is at +X (as on the sheet: the window is on the +Y wall). Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# private palette cells (rows 6 and below repeat the row 0 colours of their column): each is claimed by one skin of this script
K_CANVAS, K_PAINT, K_TAR, K_STEEL, K_PUMP, K_CONC = (0, 9), (3, 9), (11, 9), (5, 9), (1, 9), (8, 9)
DARK = C.RUBBER

# skins (names prefixed tex_bc_), low contrast stains, rust as thin streaks (many cells along u, few along v)
T.SKINS["tex_bc_canvas"] = ((150, 156, 116), (
    ((162, 168, 128), 0.30, 3, 3, 0.15), ((134, 140, 102), 0.20, 4, 4, -0.15), ((150, 138, 102), 0.08, 3, 6, -0.2)))
T.SKINS["tex_bc_paint"] = ((104, 138, 94), (
    ((88, 120, 80), 0.26, 3, 3, -0.2), ((120, 152, 108), 0.24, 4, 4, 0.15), ((150, 142, 114), 0.10, 5, 4, -0.45),
    ((118, 92, 66), 0.04, 6, 6, -0.4)))
T.SKINS["tex_bc_tar"] = ((76, 74, 70), (
    ((90, 88, 82), 0.28, 3, 4, 0.15), ((56, 56, 54), 0.20, 4, 4, -0.2), ((94, 88, 76), 0.06, 3, 3, 0.0)))
T.SKINS["tex_bc_steel"] = ((92, 100, 76), (
    ((100, 110, 82), 0.26, 4, 3, 0.2), ((76, 84, 62), 0.20, 3, 3, -0.2), ((136, 86, 54), 0.07, 18, 2, -0.5),
    ((116, 78, 52), 0.04, 10, 2, -0.3), ((118, 114, 90), 0.04, 5, 5, 0.0)))
T.SKINS["tex_bc_pump"] = ((98, 114, 94), (
    ((110, 126, 104), 0.28, 3, 3, 0.2), ((82, 96, 78), 0.20, 4, 4, -0.2), ((140, 86, 54), 0.07, 16, 2, -0.5),
    ((120, 76, 50), 0.04, 8, 2, -0.3)))
T.SKINS["tex_bc_concrete"] = ((146, 144, 136), (
    ((120, 118, 110), 0.30, 3, 3, -0.3), ((172, 170, 162), 0.22, 4, 4, 0.2), ((98, 96, 88), 0.06, 2, 10, -0.4),
    ((110, 124, 96), 0.02, 5, 5, 0.0)))

SKIN_OF = {
    "tent_military": {K_CANVAS: "tex_bc_canvas"},
    "kennel": {K_PAINT: "tex_bc_paint", K_TAR: "tex_bc_tar", C.WOOD_L: "tex_wood_grey", C.WOOD_D: "tex_wood_grey"},
    "fuel_tank": {K_STEEL: "tex_bc_steel"},
    "fuel_pump": {K_PUMP: "tex_bc_pump", K_CONC: "tex_bc_concrete"},
}


# ---------------------------------------------------------------- skin touch-ups (seams, patches, planks drawn into the colour map)

def _draw_canvas(a, S):
    """Seams every metre (tile = 2 m) with a dashed stitch line beside each, and three sewn patches."""
    for c in (0, S // 2):
        for d in (-1, 0):
            a[:, (c + d) % S, :3] *= .80
        a[::8, (c + 4) % S, :3] *= .6
        a[1::8, (c + 4) % S, :3] *= .6
        a[::8, (c - 4) % S, :3] *= .6
        a[1::8, (c - 4) % S, :3] *= .6
    for u0, v0, w, h, col in ((.12, .22, .15, .17, (.62, .64, .50)), (.58, .60, .16, .14, (.56, .60, .44))):
        x0, y0, x1, y1 = int(u0 * S), int(v0 * S), int((u0 + w) * S), int((v0 + h) * S)
        a[y0:y1, x0:x1, :3] = col
        for x in range(x0, x1, 7):
            a[y0:y0 + 2, x:x + 3, :3] *= .55
            a[y1 - 2:y1, x:x + 3, :3] *= .55
        for y in range(y0, y1, 7):
            a[y:y + 3, x0:x0 + 2, :3] *= .55
            a[y:y + 3, x1 - 2:x1, :3] *= .55


def _draw_planks(a, S):
    """Ten horizontal planks to the tile (0.1 m), each slightly different in tone, dark gaps between them."""
    rnd = random.Random(4)
    n = 10
    for k in range(n):
        y0, y1 = int(round(k * S / n)), int(round((k + 1) * S / n))
        a[y0:y1, :, :3] *= 1 + rnd.uniform(-.07, .07)
        a[y0:y0 + 2, :, :3] *= .5
        for _ in range(2):                                                   # a nail head or two
            x = rnd.randrange(8, S - 8)
            a[y0 + 4:y0 + 7, x:x + 3, :3] *= .45


DRAW = {"tex_bc_canvas": _draw_canvas, "tex_bc_paint": _draw_planks}
_skin_orig = T.skin


def _skin(name, folder):
    fresh = name not in bpy.data.materials
    m = _skin_orig(name, folder)
    if fresh and name in DRAW:
        img = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image.colorspace_settings.name != "Non-Color")
        S = img.size[0]
        a = np.empty(S * S * 4, np.float32)
        img.pixels.foreach_get(a)
        a = a.reshape(S, S, 4)
        DRAW[name](a, S)
        img.pixels.foreach_set(a.ravel())
        img.save()
        img.pack()
    return m


T.skin = _skin                                  # T.apply looks `skin` up in its module at call time


def reuv(ob, skin_name, fn):
    """Re-maps the faces of one skin: fn(face normal, point, point of the face's first corner) -> (u, v)."""
    mesh = ob.data
    idx = next((i for i, m in enumerate(mesh.materials) if m and m.name == skin_name), None)
    if idx is None:
        return
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if f.material_index != idx:
            continue
        first = mesh.vertices[mesh.loops[f.loop_start].vertex_index].co
        for i in f.loop_indices:
            uv[i].uv = fn(f.normal, mesh.vertices[mesh.loops[i].vertex_index].co, first)


# ---------------------------------------------------------------- helpers

def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def pole(name, a, b, r0, r1, sides, color, seed=0, wob=0.0, n=4):
    """A tapering round pole from a to b with a slight crook."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    rnd = random.Random(seed)
    rings = []
    for k in range(n + 1):
        t = k / n
        c = a + (b - a) * t
        if 0 < k < n and wob:
            c += u * rnd.uniform(-wob, wob) + v * rnd.uniform(-wob, wob)
        r = r0 + (r1 - r0) * t
        rings.append([c + (u * math.cos(th) + v * math.sin(th)) * r for th in (2 * math.pi * (i + .5) / sides for i in range(sides))])
    return ring_loft(name, rings, color)


def lathe(name, prof, sides, color, c=(0, 0, 0), dent=0.0):
    """A solid of revolution round a vertical axis through c: prof is [(radius, height)] from the bottom up; `dent` presses the
    rim in on one side."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    top = max(z for _, z in prof)
    rings = []
    for r, z in prof:
        k = dent * (z / top) ** 2 if dent else 0.0
        rings.append([Vector((c[0] + math.cos(a) * r * (1 - k * max(0, math.cos(a - 1.0)) ** 2), c[1] + math.sin(a) * r * (1 - k * max(0, math.cos(a - 1.0)) ** 2), c[2] + z))
                      for a in ang])
    return ring_loft(name, rings, color)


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


def orient(ob, centre):
    """Flips the faces of an open sheet so that they face away from `centre`."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bad = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - Vector(centre)) < 0]
    bmesh.ops.reverse_faces(bm, faces=bad)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def cloth(name, f, nu, nv, color, t=0.0, out=None):
    """A sheet from the grid f(u, v) -> point, u and v in 0..1; t gives it a thickness, `out` is a point it should face away from."""
    bm = bmesh.new()
    vs = [[bm.verts.new(f(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    ob = obj(name, bm, color, solidify=t)
    if out is not None and not t:
        orient(ob, out)
    return ob


def x_band(name, x0, x1, r_in, r_out, a0, a1, n, zc, color):
    """A curved plate hugging a barrel whose axis is the line (x, 0, zc): from angle a0 to a1 (degrees, 0 = +Y, 90 = up)."""
    angs = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    ring = lambda x: ([Vector((x, r_in * math.cos(a), zc + r_in * math.sin(a))) for a in angs]
                      + [Vector((x, r_out * math.cos(a), zc + r_out * math.sin(a))) for a in reversed(angs)])
    return ring_loft(name, [ring(x0), ring(x1)], color)


def x_ring(name, x0, x1, r, sides, zc, color):
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    return ring_loft(name, [[Vector((x, r * math.cos(a), zc + r * math.sin(a))) for a in ang] for x in (x0, x1)], color)


def recentre_axis(ob, axis, lo, hi):
    """Shifts a mesh along one axis (0, 1, 2) so that its extent there is lo..hi."""
    vs = [v.co[axis] for v in ob.data.vertices]
    d = (lo + hi) / 2 - (min(vs) + max(vs)) / 2
    for v in ob.data.vertices:
        v.co[axis] += d
    ob.data.update()


# ---------------------------------------------------------------- tent

def tent_military():
    """Ridge tent 5.0 x 3.0 m (side walls 1.8 m, ridge 2.4 m), faded olive canvas with seams and sewn patches: a ridge pole on two
    upright end poles, a roof that sags between ridge and eaves, a skirt that flares out on the ground, the door gable at +X with
    its flap rolled up and tied (dark inside) and a window flap on the +Y wall, six guy ropes (two from the ridge ends, four from
    the eaves) to chunky wooden pegs."""
    L, W, ZW, ZR = 2.5, 1.5, 1.8, 2.4
    VF = (0, .07, .5, 1.0)                                   # rows of the walls: the hem, the flare's top, the middle, the top
    top = lambda y: ZR - (ZR - ZW) * abs(y) / W              # the gable's top edge
    centre = (0, 0, 1.0)
    flare = lambda z: .13 * max(0.0, 1 - z / .13)
    parts = []

    for s in (-1, 1):                                        # side walls
        def wall(u, v, s=s):
            j = round(v * 3)
            z = VF[j] * ZW
            x = (u - .5) * 2 * L
            bulge = .025 * math.sin(math.pi * u) * math.sin(math.pi * z / ZW) + .008 * math.sin(7 * u + 2 * s)
            hem = .006 * (1 + math.sin(u * 23 + s)) if j == 0 else 0
            return Vector((x, s * (W + flare(z) + bulge), z + hem))
        parts.append(cloth(f"wall{s}", wall, 5, 3, K_CANVAS, 0, out=centre))

        def roof(u, v, s=s):                                  # ridge (v = 0), middle, eave (v = 1)
            t = v
            x = (u - .5) * 2 * (L + .05)
            y = s * (W + .08) * t
            z = ZR - (ZR - 1.77) * t - .075 * 4 * t * (1 - t) - .03 * (1 - (x / (L + .05)) ** 2) * t
            return Vector((x, y, z))
        parts.append(cloth(f"roof{s}", roof, 4, 2, K_CANVAS, .016))

    def gable(name, sign, ya, yb, nu, z0=None):
        """A gable panel at x = sign * L between y = ya and yb: from the ground (z0 = None) or from the lintel up to the top edge."""
        def f(u, v):
            y = ya + (yb - ya) * u
            if z0 is None:
                z = VF[round(v * 3)] * top(y)
            else:
                z = z0 + (top(y) - z0) * v
            bulge = .02 * math.sin(math.pi * u) * math.sin(math.pi * min(1, z / ZW))
            return Vector((sign * (L + (flare(z) if z0 is None else 0) + bulge), y, z))
        return cloth(name, f, nu, 3 if z0 is None else 1, K_CANVAS, 0, out=centre)

    parts.append(gable("gable_door_l", 1, -W, -.55, 3))
    parts.append(gable("gable_door_r", 1, .55, W, 3))
    parts.append(gable("gable_door_top", 1, -.55, .55, 4, z0=1.75))
    parts.append(gable("gable_rear", -1, -W, W, 4))
    parts.append(C.block("inside", (L - .62, 0, .95), (1.2, 1.24, 1.9), C.BLACK))          # the dark inside, seen through the door
    # the door flap rolled up and tied at the top of the opening
    parts.append(C.drum("roll", (L + .1, -.66, 1.82), (L + .1, .66, 1.82), .09, K_CANVAS, 8))
    for y in (-.4, .4):
        parts.append(C.drum(f"tie{y}", (L + .1, y - .02, 1.82), (L + .1, y + .02, 1.82), .105, C.CANVAS, 8))
    # the window on the +Y wall with its flap rolled up above it
    parts.append(C.block("window", (-1.0, W + .035, 1.2), (.5, .03, .38), DARK))
    parts.append(C.drum("window_roll", (-1.3, W + .05, 1.52), (-.7, W + .05, 1.52), .05, K_CANVAS, 6))
    for x in (-1.2, -.8):
        parts.append(C.drum(f"window_tie{x}", (x - .015, W + .05, 1.52), (x + .015, W + .05, 1.52), .06, C.CANVAS, 6))
    # ridge pole on two end poles
    parts.append(pole("ridge", (-L - .22, 0, ZR + .03), (L + .22, 0, ZR + .03), .036, .036, 6, C.TIMBER, 3, .006, 6))
    for s in (-1, 1):
        parts.append(pole(f"upright{s}", (s * (L + .08), 0, 0), (s * (L + .08), 0, ZR - .02), .04, .034, 6, C.TIMBER, 5 + s, .006, 4))
        parts.append(C.block(f"fork{s}", (s * (L + .08), 0, ZR + .0), (.1, .1, .07), C.TIMBER_D))

    # guy ropes: thin tubes, chunky pegs
    def guy(name, top_pt, foot, sag=.05):
        foot = Vector(foot)
        top_pt = Vector(top_pt)
        out = Vector((foot.x - top_pt.x, foot.y - top_pt.y, 0)).normalized()
        peg_top = foot + out * -.1 + Vector((0, 0, .21))                  # the peg leans back towards the tent
        parts.append(pole(f"peg_{name}", foot + out * .06 + Vector((0, 0, .035)), peg_top, .042, .036, 5, C.WOOD, sum(map(ord, name)) % 50, 0, 1))
        mid = (top_pt + peg_top) / 2 + Vector((0, 0, -sag))
        parts.append(tube_path(f"rope_{name}", [top_pt, mid, peg_top], .014, C.CANVAS, 4))
    for s in (-1, 1):
        for sx in (-1, 1):
            guy(f"side{s}{sx}", (sx * 1.55, s * (W + .07), 1.74), (sx * 1.9, s * 2.5, 0))
        guy(f"end{s}", (s * (L + .26), 0, ZR + .02), (s * 3.55, 0, 0), .08)
    return C.join_all("tent_military", parts)


def tent_uv(n, p, first):
    if abs(n.x) > .7:
        return (p.y / 2, p.z / 2)
    if abs(n.y) > .8:
        return (p.x / 2, p.z / 2)
    return (p.x / 2, (abs(p.y) * .92 - p.z * .39) / 2)


# ---------------------------------------------------------------- kennel

def kennel():
    """Wooden kennel 1.1 x 0.9 x 1.0: a framed hut of chipped green planks with an arched mouth (0.4 x 0.55) in the +Y gable, a
    pitched tar-paper roof with a small overhang and a ridge board, raised on two bearers; beside it a 1.4 m chain staked to the
    ground and a dented tin bowl."""
    parts = []
    for s in (-1, 1):
        parts.append(C.block(f"bearer{s}", (0, s * .28, .05), (1.12, .1, .1), C.WOOD_D))
    parts.append(C.block("deck", (0, 0, .12), (1.04, .84, .04), C.WOOD_L))
    # walls: sides and back; the front is one panel with the mouth cut out
    for s in (-1, 1):
        parts.append(C.block(f"wall{s}", (s * .485, 0, .38), (.03, .8, .48), K_PAINT))
        for sy in (-1, 1):
            parts.append(C.block(f"post{s}{sy}", (s * .495, sy * .395, .39), (.05, .05, .5), C.WOOD_L))
    gz = lambda x: .93 - .62 * abs(x)                          # the gable's top edge
    arch = [(.2 * math.cos(math.radians(a)), .49 + .2 * math.sin(math.radians(a))) for a in range(180, -1, -30)]   # the mouth's arch, left to right

    def panel(name, hole):
        bm = bmesh.new()
        V = lambda x, z: bm.verts.new((x, 0, z))
        if hole:                                              # the jambs either side of the mouth and a strip of quads over the arch
            for s in (-1, 1):
                bm.faces.new([V(s * .5, .14), V(s * .2, .14), V(s * .2, gz(.2)), V(s * .5, .62)][::s])
            up = [V(x, gz(x)) for x, z in arch]
            low = [V(x, z) for x, z in arch]
            for k in range(len(arch) - 1):
                bm.faces.new((low[k], low[k + 1], up[k + 1], up[k]))
        else:
            bm.faces.new([V(-.5, .14), V(.5, .14), V(.5, .62), V(0, .93), V(-.5, .62)])
        ob = obj(name, bm, K_PAINT, solidify=.03)
        recentre_axis(ob, 1, .37 if hole else -.4, .4 if hole else -.37)
        return ob

    parts.append(panel("wall_front", True))
    parts.append(panel("wall_back", False))
    parts.append(C.block("inside", (0, .17, .43), (.48, .4, .58), C.BLACK))
    # roof: two tar-paper slabs from the ridge (x = 0, 0.98 high) over the eaves, 0.9 deep, and a ridge board
    for s in (-1, 1):
        parts.append(ring_loft(f"roof{s}", [[Vector((s * px, y, pz)) for px, pz in ((0, .98), (.55, .639), (.55, .589), (0, .93))] for y in (-.45, .45)], K_TAR))
    parts.append(C.block("ridge", (0, 0, .98), (.12, .92, .04), C.WOOD_D))
    # the chain from the front corner post, slack on the ground, to a stake with a ring; the bowl
    pts = [(.52, .43, .34), (.56, .5, .15), (.62, .6, .03), (.7, .76, .025), (.82, .9, .025), (.98, .82, .025), (1.02, .64, .03), (1.0, .5, .2)]
    parts.append(tube_path("chain", pts, .014, C.RUST_D, 5))
    parts.append(C.block("chain_eye", (.52, .43, .34), (.05, .03, .05), C.METAL_D))
    parts.append(pole("stake", (1.0, .5, .0), (1.0, .5, .27), .028, .022, 5, C.TIMBER, 3, 0, 1))
    parts.append(tube_path("stake_ring", [(1.0, .5, .27), (1.0, .53, .23), (1.0, .5, .19), (1.0, .47, .23), (1.0, .5, .27)], .01, C.METAL_D, 4))
    parts.append(lathe("bowl", [(.06, 0), (.15, .06), (.155, .075), (.14, .078), (.075, .03), (.07, .028)], 9, C.STEEL_L, c=(-.3, .66, 0), dent=.25))
    return C.join_all("kennel", parts)


def kennel_uv(n, p, first):
    if abs(n.z) > .7:
        return (p.x, p.y)
    if abs(n.y) > .5:
        return (p.x, p.z)
    return (p.y, p.z)


# ---------------------------------------------------------------- fuel tank

ZC, RB, NB = 1.0, .6, 14                                  # the barrel's axis height, radius and sides


def fuel_tank():
    """Horizontal fuel tank 2.4 m long (X) x 1.2 m across (a 14-sided barrel with flat-ish dished ends and two weld bands) on two
    steel saddles 0.4 m high with a step bracket, 1.7 m to the top of the lid: round filler hatch with a lid, hinge, clamp bolt and
    lever, a lifting eye, a gauge on a stem, a blank pale data plate and a grab handle on the +Y side; at the +X end a vent pipe and
    a drain valve with a spigot. Rusted dark olive steel, rust running down in streaks."""
    parts = []
    ang = [2 * math.pi * (i + .5) / NB for i in range(NB)]
    prof = [(-1.2, .46), (-1.16, .56), (-1.08, RB), (1.08, RB), (1.16, .56), (1.2, .46)]
    parts.append(ring_loft("barrel", [[Vector((x, r * math.cos(a), ZC + r * math.sin(a))) for a in ang] for x, r in prof], K_STEEL))
    for x in (-.62, .62):
        parts.append(x_ring(f"weld{x}", x - .03, x + .03, RB + .012, NB, ZC, K_STEEL))
    # saddles
    for cx in (-.8, .8):
        parts.append(x_band(f"cradle{cx}", cx - .11, cx + .11, RB - .015, RB + .04, 232, 308, 4, ZC, K_STEEL))
        for sy in (-1, 1):
            parts.append(C.block(f"leg{cx}{sy}", (cx, sy * .4, .27), (.2, .1, .54), K_STEEL))
            parts.append(C.block(f"foot{cx}{sy}", (cx, sy * .43, .015), (.3, .2, .03), K_STEEL))
        parts.append(C.block(f"tie{cx}", (cx, 0, .1), (.12, .8, .06), K_STEEL))
    # the step bracket on the front leg of the left saddle
    parts.append(C.block("step", (-.8, .58, .27), (.3, .2, .03), K_STEEL))
    parts.append(C.beam("step_brace", (-.8, .47, .1), (-.8, .66, .26), .05, .03, K_STEEL, up=(1, 0, 0)))
    # filler hatch at x = -0.7: flange, lid, hinge, clamp bolt and lever
    hx = -.7
    parts.append(lathe("flange", [(.3, 1.56), (.3, 1.6), (.26, 1.62)], 10, K_STEEL, c=(hx, 0, 0)))
    parts.append(lathe("lid", [(.27, 1.62), (.27, 1.65), (.22, 1.67), (.12, 1.68)], 10, K_STEEL, c=(hx, 0, 0)))
    parts.append(C.block("hinge", (hx - .31, 0, 1.64), (.1, .12, .07), C.METAL_D))
    parts.append(C.drum("bolt", (hx + .3, 0, 1.6), (hx + .3, 0, 1.7), .022, C.METAL_D, 5))
    parts.append(C.block("lever", (hx + .05, 0, 1.69), (.5, .05, .025), C.METAL_D))
    # lifting eye, gauge on a stem, a grab handle
    parts.append(tube_path("eye", [(-.05 - .08, 0, 1.6), (-.05 - .08, 0, 1.66), (-.05, 0, 1.7), (-.05 + .08, 0, 1.66), (-.05 + .08, 0, 1.6)], .016, C.METAL_D, 5))
    parts.append(tube_path("stem", [(.5, 0, 1.58), (.5, 0, 1.63)], .02, C.METAL_D, 6))
    dial = [lathe("gauge_rim", [(.075, 0), (.075, .03), (.065, .035), (.065, .012)], 10, C.METAL_D),
            lathe("gauge_face", [(.065, .008), (.065, .02)], 10, C.WHITE_L)]
    parts.append(group(dial, "gauge", pos=(.5, .0 - .02, 1.68), rot=(-90, 0, 0)))
    for sx in (-.4, -.05):
        parts.append(C.block(f"handle_mount{sx}", (sx, .59, 1.06), (.04, .05, .04), C.METAL_D))
    parts.append(tube_path("handle", [(-.4, .6, 1.06), (-.4, .68, 1.06), (-.05, .68, 1.06), (-.05, .6, 1.06)], .016, C.METAL_D, 5))
    # the blank plate, hugging the barrel on the +Y side
    parts.append(x_band("plate", .1, .75, RB + .01, RB + .024, 8, 44, 3, ZC, C.WHITE))
    # +X end: vent pipe from the head, drain valve low down
    parts.append(tube_path("vent", [(1.12, 0, 1.4), (1.28, 0, 1.4), (1.34, 0, 1.33), (1.34, 0, 1.16)], .025, C.METAL_D, 5))
    parts.append(tube_path("drain_pipe", [(1.1, 0, .62), (1.34, 0, .62)], .035, C.METAL_D, 6))
    parts.append(C.drum("valve", (1.3, 0, .62), (1.42, 0, .62), .055, C.METAL_D, 8))
    parts.append(tube_path("valve_stem", [(1.36, 0, .66), (1.36, 0, .76)], .014, C.METAL_D, 4))
    parts.append(C.block("valve_handle", (1.36, 0, .78), (.03, .14, .025), C.RUST_D))
    parts.append(tube_path("spigot", [(1.4, 0, .6), (1.46, 0, .53), (1.48, 0, .44)], .03, C.METAL_D, 6))
    return C.join_all("fuel_tank", parts)


def tank_uv(n, p, first):
    if abs(n.x) > .6:
        return (p.y, p.z)
    a = math.atan2(p.z - ZC, p.y)
    fa = math.atan2(first.z - ZC, first.y)
    while a - fa > math.pi:
        a -= 2 * math.pi
    while a - fa < -math.pi:
        a += 2 * math.pi
    return (p.x, a * RB)


# ---------------------------------------------------------------- fuel pump

def fuel_pump():
    """Hand-operated fuel pump 0.5 x 0.4 x 1.65: a steel cabinet on a concrete base and a plinth, a capped top, a square-framed round
    gauge dial (blank face) on the +Y front, a hinged lower door with a handle and vent slots; on -X a hand crank with a knob, on +X a
    hook with the nozzle in its holster and the rubber hose coiled in three loops. Grey-green paint with rust streaks."""
    parts = []
    parts.append(solid("base", (0, 0, .056), (.84, .74, .1), K_CONC, jit=.005, seed=3, taper=.94))
    parts.append(C.block("plinth", (0, 0, .13), (.56, .46, .06), K_PUMP))
    parts.append(C.block("body", (0, 0, .85), (.5, .4, 1.44), K_PUMP))
    parts.append(C.block("cap", (0, 0, 1.58), (.56, .46, .08), K_PUMP))
    parts.append(C.block("crown", (0, 0, 1.63), (.44, .34, .04), K_PUMP))
    # gauge
    parts.append(C.block("gauge_plate", (0, .22, 1.3), (.38, .04, .38), C.STEEL))
    dial = [lathe("dial_rim", [(.15, 0), (.15, .03), (.135, .04), (.135, .015)], 12, C.STEEL),
            lathe("dial_face", [(.125, .008), (.125, .024)], 12, C.WHITE_L),
            tube_path("needle", [(0, 0, .03), (.04, -.05, .03)], .006, C.BLACK, 4),
            lathe("hub", [(.016, .024), (.016, .036)], 6, C.BLACK)]
    parts.append(group(dial, "dial", pos=(0, .24, 1.3), rot=(-90, 0, 0)))
    # lower door, handle, hinges, vent slots
    parts.append(C.block("door", (0, .205, .7), (.36, .014, .64), K_PUMP))
    parts.append(C.block("door_handle", (.1, .222, .85), (.03, .03, .1), C.STEEL_D))
    for z in (.45, .9):
        parts.append(C.block(f"hinge{z}", (-.17, .215, z), (.03, .03, .07), C.STEEL_D))
    for k, z in enumerate((.3, .34, .38)):
        parts.append(C.block(f"slot{k}", (0, .205, z - .05), (.2, .012, .018), C.BLACK))
    # hand crank on the -X side
    parts.append(C.drum("boss", (-.25, 0, 1.1), (-.31, 0, 1.1), .05, C.STEEL_D, 8))
    parts.append(C.drum("axle", (-.3, 0, 1.1), (-.37, 0, 1.1), .022, C.STEEL, 6))
    parts.append(C.beam("crank_arm", (-.37, 0, 1.13), (-.37, 0, .94), .05, .035, C.STEEL, up=(0, 1, 0)))
    parts.append(tube_path("crank_handle", [(-.37, 0, .94), (-.6, 0, .94)], .02, C.STEEL, 6))
    parts.append(C.drum("knob", (-.6, -.045, .94), (-.6, .06, .94), .03, C.BLACK, 6))
    parts.append(C.block("bell", (-.28, 0, 1.36), (.06, .06, .14), C.STEEL_D))
    # +X side: hose hook, nozzle in its holster, the hose in three loops
    parts.append(tube_path("hook", [(.25, 0, 1.38), (.33, 0, 1.38), (.35, 0, 1.33)], .02, C.STEEL_D, 6))
    parts.append(C.drum("holster", (.31, 0, 1.3), (.31, 0, 1.4), .042, C.STEEL_D, 6))
    parts.append(C.block("nozzle", (.31, 0, 1.17), (.05, .07, .14), C.BLACK))
    parts.append(tube_path("spout", [(.31, 0, 1.22), (.31, 0, 1.44)], .018, C.STEEL, 5))
    parts.append(C.block("trigger", (.31, 0, 1.09), (.03, .08, .02), C.STEEL_D))
    for k, (x, a, b, z) in enumerate(((.32, .17, .27, .8), (.37, .15, .25, .86), (.42, .13, .22, .91))):
        pts = [(x + a * math.cos(t) * .57, a * math.cos(t) * .82, z + b * math.sin(t)) for t in (2 * math.pi * i / 8 for i in range(9))]   # loops turned 35 degrees so both side and front read
        parts.append(tube_path(f"loop{k}", pts, .018, DARK, 4))
    parts.append(tube_path("hose_in", [(.25, 0, .55), (.31, .03, .5), (.37, .0, .56)], .022, DARK, 4))
    return C.join_all("fuel_pump", parts)


def pump_uv(n, p, first):
    if abs(n.x) > .7:
        return (p.y, p.z)
    if abs(n.y) > .7:
        return (p.x, p.z)
    return (p.x, p.y)


# ---------------------------------------------------------------- build

MODELS = {"tent_military": tent_military, "kennel": kennel, "fuel_tank": fuel_tank, "fuel_pump": fuel_pump}
REUV = {"tent_military": (("tex_bc_canvas", tent_uv),), "kennel": (("tex_bc_paint", kennel_uv),),
        "fuel_tank": (("tex_bc_steel", tank_uv),), "fuel_pump": (("tex_bc_pump", pump_uv),)}
HERO = {"tent_military": (-1.0, -1.3, .6), "kennel": (-1.0, 1.3, .7), "fuel_tank": (-1.0, 1.3, .6), "fuel_pump": (-1.0, 1.3, .6)}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    for name, fn in REUV[short]:
        reuv(ob, name, fn)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=HERO[short])
    os.makedirs(WORK, exist_ok=True)
    hero2 = (-HERO[short][0], -HERO[short][1], HERO[short][2])
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", HERO[short]), ("hero2", hero2)):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
