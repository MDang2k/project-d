"""Builds the camp props (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
lean_to, laundry_line, junk_pile, pot_tripod.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_camp.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre, +Y is the front (the open, high side of the lean-to, the broad side of the laundry line, the
low side of the junk pile), Z up. Collision comes from the layout box.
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
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# palette cells (column, row). Rows 3 and below repeat the rows 0 colours of the same column, so they serve as private keys that
# a skin can claim without touching other props.
TARP = (3, 0)                           # olive green: the patched tarp skin
TIN, TIN_RUST = (6, 3), (9, 3)          # corrugated sheet: grey galvanised and rusty
BLUEGREY, YELLOW, REDFADE, OLIVEC = (14, 1), (0, 3), (9, 0), (0, 0)
GRASS_GREY = (3, 3)
DARK = C.RUBBER

# skins of this script (names prefixed tex_ca_), low contrast stains
T.SKINS["tex_ca_tin"] = ((168, 172, 170), (
    ((190, 194, 192), 0.26, 3, 5, 0.2), ((136, 142, 140), 0.20, 4, 4, -0.2), ((158, 116, 90), 0.08, 3, 3, -0.3)))
T.SKINS["tex_ca_tin_rust"] = ((156, 130, 112), (
    ((176, 108, 74), 0.22, 3, 3, 0.2), ((120, 84, 66), 0.16, 4, 5, -0.4), ((170, 172, 168), 0.20, 2, 6, 0.2)))
T.SKINS["tex_ca_tarp"] = ((104, 112, 78), ())      # drawn by tarp_material(): olive canvas with stitched patches

SKIN_OF = {
    "lean_to": {TARP: "tex_ca_tarp", C.TIMBER: "tex_pole", C.TIMBER_D: "tex_pole", C.WOOD_L: "tex_wood", C.CONCRETE_L: "tex_concrete"},
    "laundry_line": {C.WOOD_L: "tex_wood_grey", C.WOOD_D: "tex_wood", C.WOOD: "tex_wood"},
    "junk_pile": {TIN: "tex_ca_tin", TIN_RUST: "tex_ca_tin_rust", C.WOOD_L: "tex_wood_grey", C.WOOD_D: "tex_wood", REDFADE: "tex_rust_red"},
    "pot_tripod": {C.TIMBER: "tex_pole", C.CONCRETE_L: "tex_concrete", C.CONCRETE: "tex_concrete"},
}


# ---------------------------------------------------------------- the tarp skin

def tarp_material(folder):
    """Olive canvas 3.4 x 2.8 m on one 512 px tile: low contrast mottling, seam lines and stitched patches in muted colours."""
    name = "tex_ca_tarp"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    S = 512
    rng = np.random.default_rng(11)
    rgb = np.ones((S, S, 3)) * np.array((150, 158, 114.))
    height = np.zeros((S, S))
    for colour, share, cu, cv, rise in (((132, 142, 100), .30, 3, 3, -.15), ((166, 172, 128), .25, 4, 4, .15), ((140, 132, 94), .12, 3, 6, -.2)):
        n = sum(w * T.noise(rng, cu * k, cv * k, S) for k, w in ((1, 1.0), (2, .5), (4, .22)))
        past = n - np.quantile(n, 1 - share)
        a = np.clip(past / .14 + .5, 0, 1)[..., None] * .8
        rgb = rgb * (1 - a) + np.array(colour) * a
        height += rise * np.clip(past / .05 + .5, 0, 1)
    rgb[:, S // 2 - 1:S // 2 + 1] *= .8                        # the seams of the sheet
    rgb[S // 2 - 1:S // 2 + 1, :] *= .8
    # (u0, v0, width, height, colour): patches, sewn on with a dark dashed border
    for u0, v0, w, h, col in ((.18, .20, .17, .15, (172, 172, 140)), (.58, .12, .16, .13, (156, 138, 100)), (.72, .48, .18, .16, (122, 136, 100)),
                              (.12, .58, .15, .16, (164, 150, 114)), (.42, .66, .13, .14, (140, 148, 120)), (.80, .78, .12, .13, (160, 162, 130))):
        x0, y0, x1, y1 = int(u0 * S), int(v0 * S), int((u0 + w) * S), int((v0 + h) * S)
        rgb[y0:y1, x0:x1] = col
        height[y0:y1, x0:x1] += .5
        for x in range(x0, x1, 8):
            rgb[y0:y0 + 3, x:x + 4] = (52, 52, 40)
            rgb[y1 - 3:y1, x:x + 4] = (52, 52, 40)
        for y in range(y0, y1, 8):
            rgb[y:y + 4, x0:x0 + 3] = (52, 52, 40)
            rgb[y:y + 4, x1 - 3:x1] = (52, 52, 40)
    rgb[int(S * .8):, :] = rgb[int(S * .8):, :] * .9 + np.array((110, 92, 64)) * .1       # mud along the low edge
    grain = T.noise(rng, S // 4, S // 4, S) - .5
    rgb += grain[..., None] * 12
    height += grain * .2
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * T.RELIEF for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    old = T.SIZE
    T.SIZE = S
    try:
        colour_img = T.image(name, rgb / 255, folder)
        normal_img = T.image(name + "_normal", normal * .5 + .5, folder, data=True)
    finally:
        T.SIZE = old
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = .9
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = colour_img
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = normal_img
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m


_skin_orig = T.skin


def _skin(name, folder):
    return tarp_material(folder) if name == "tex_ca_tarp" else _skin_orig(name, folder)


T.skin = _skin                                  # T.apply looks `skin` up in its module at call time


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


def ring_loft(name, rings, color, closed_loop=False):
    bm = bmesh.new()
    if closed_loop:
        skin(bm, rings + [rings[0]], caps=False)
    else:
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


def lathe(name, prof, sides, color, c=(0, 0, 0)):
    """A solid of revolution round a vertical axis through c: prof is [(radius, height)] from the bottom up."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    return ring_loft(name, [[Vector((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + z)) for a in ang] for r, z in prof], color)


def cloth(name, f, nu, nv, color, t=.012):
    """A thin sheet from the grid f(u, v) -> point, u and v in 0..1, given a thickness so it shows from both sides."""
    bm = bmesh.new()
    vs = [[bm.verts.new(f(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    return obj(name, bm, color, solidify=t)


def hang(name, top, w, h, color, nu=3, nv=3, rip=.02, ph=0.0, yaw=0.0, roll=0.0, ax=.5, taper=1.0, t=.012):
    """A cloth panel hanging from the point `top`: w wide (the anchor sits at fraction ax of the width), h long, rippling by `rip`
    in Y; `roll` tilts it about Y (a sleeve), `yaw` turns it about Z."""
    m = Euler((0, math.radians(roll), math.radians(yaw)), "XYZ").to_matrix()

    def f(u, v):
        loc = Vector(((u - ax) * w * (1 - (1 - taper) * v), rip * math.sin(u * 2 * math.pi * 1.5 + ph) * (.3 + .7 * v), -v * h))
        return Vector(top) + m @ loc

    return cloth(name, f, nu, nv, color, t)


def lying(name, c, w, d, color, yaw, seed, t=.01):
    """A crumpled garment on the ground: a small grid with a rumpled surface."""
    rnd = random.Random(seed)
    m = Euler((0, 0, math.radians(yaw)), "XYZ").to_matrix()
    nu = nv = 4
    z = [[.014 + rnd.uniform(0, .035) + .02 * math.sin((i + j) * 1.3) ** 2 for i in range(nu + 1)] for j in range(nv + 1)]
    jit = [[(rnd.uniform(-.03, .03), rnd.uniform(-.03, .03)) for i in range(nu + 1)] for j in range(nv + 1)]
    idx = lambda u, v: (int(round(u * nu)), int(round(v * nv)))

    def f(u, v):
        i, j = idx(u, v)
        return Vector(c) + m @ Vector(((u - .5) * w + jit[j][i][0], (v - .5) * d + jit[j][i][1], z[j][i]))

    return cloth(name, f, nu, nv, color, t)


# ---------------------------------------------------------------- lean-to

def lean_to():
    """Tarp lean-to about 3.7 x 2.9 x 2.1: two forked poles at the open front (+Y) carry a ridge pole, a patched olive tarp
    drapes over it, sags down the slope (about 45 degrees) and lies on the ground at the back weighted with a row of stones;
    guy ropes run from the low corners and from the ends of the ridge pole to stakes; under it a bedroll, a flat sack and
    a few split logs on a patch of flattened ground."""
    R, ZR = .62, 1.97                         # ridge pole: y and z
    YB, ZB = -1.32, .07                       # the tarp's back edge, on the ground
    parts = []
    parts.append(C.drum("flat_ground", (0, -.15, 0), (0, -.15, .014), 1.2, (2, 1), 10))
    for s in (-1, 1):
        x = s * 1.38
        parts.append(pole(f"post{s}", (x, R + .12, .02), (x, R, 2.0), .05, .038, 5, C.TIMBER, 5 + s, .012, 5))
        parts.append(pole(f"fork{s}", (x, R, 1.76), (x + s * .15, R, 2.1), .032, .024, 5, C.TIMBER, 9 + s))
        parts.append(C.block(f"lash{s}", (x, R, 1.94), (.08, .09, .06), C.CANVAS))
        parts.append(pole(f"stake_b{s}", (s * 1.92, YB - .3, .02), (s * 1.95, YB - .33, .34), .04, .034, 5, C.TIMBER, 20 + s))
        parts.append(pole(f"stake_f{s}", (s * 1.9, R + .75, .02), (s * 1.93, R + .78, .34), .04, .034, 5, C.TIMBER, 22 + s))
        parts.append(tube_path(f"rope_f{s}", [(s * 1.62, R, ZR + .0), (s * 1.78, R + .38, 1.0), (s * 1.9, R + .74, .3)], .016, C.CANVAS, 4))
        parts.append(tube_path(f"rope_b{s}", [(s * 1.5, YB + .04, .1), (s * 1.74, YB - .14, .18), (s * 1.93, YB - .31, .3)], .016, C.CANVAS, 4))
        parts.append(C.block(f"knot_f{s}", (s * 1.91, R + .76, .3), (.07, .07, .05), C.CANVAS))
        parts.append(C.block(f"knot_b{s}", (s * 1.935, YB - .32, .3), (.07, .07, .05), C.CANVAS))
    parts.append(pole("ridge", (-1.66, R, ZR + .02), (1.66, R, ZR), .046, .038, 5, C.TIMBER, 3, .008, 6))

    rows = [(R + .17, 1.80), (R + .09, 2.0), (R + .01, 2.045)]                    # the flap hanging over the front, the ridge
    for s in (.2, .4, .6, .8, 1.0):
        rows.append((R + .01 - s * (R + .01 - YB), 2.045 - s * (2.045 - ZB) - .2 * 4 * s * (1 - s)))
    rows.append((YB - .2, .03))                                                  # the hem lying on the ground
    NU = 9
    rnd = random.Random(8)
    rip = [[rnd.uniform(-1, 1) for i in range(NU + 1)] for j in range(len(rows))]

    def tarp_pt(u, v):
        j = int(round(v * (len(rows) - 1)))
        i = int(round(u * NU))
        y, z = rows[j]
        s = max(0.0, (R - y) / (R - YB))
        half = 1.5 + .1 * s
        x = (u - .5) * 2 * half
        ripple = .05 * math.sin(u * 2 * math.pi * 3 + s * 4) * math.sin(math.pi * min(1, s)) + .012 * rip[j][i]
        edge = -.05 * math.sin(math.pi * u) ** 2 * (1 if j < 3 else 0)
        return Vector((x, y + ripple * .6 + edge * 0, z + ripple + (.05 * (1 - (2 * u - 1) ** 2) if j == len(rows) - 1 else 0)))

    parts.append(cloth("tarp", tarp_pt, NU, len(rows) - 1, TARP, .014))
    # the stones on the back edge and by the corner ropes
    for i, x in enumerate((-1.52, -1.2, -.88, -.55, -.2, .15, .5, .85, 1.18, 1.5)):
        size = .2 + .05 * ((i * 5) % 3) / 2
        parts.append(C.stone(f"stone{i}", (x, YB - .08 + .05 * ((i * 3) % 2), size * .26 + .02), size, C.CONCRETE_L, 40 + i))
    for i, (x, y) in enumerate(((-1.78, YB + .22), (1.74, YB + .1))):
        parts.append(C.stone(f"stone_s{i}", (x, y, .08), .22, C.CONCRETE_L, 60 + i))
    # under the tarp: a bedroll, a flat sack, split logs
    parts.append(C.drum("bedroll", (-1.05, -.2, .13), (-.3, -.2, .13), .115, C.KHAKI, 8))
    for x in (-.95, -.4):
        parts.append(C.drum(f"strap{x}", (x, -.2, .13), (x + .05, -.2, .13), .125, C.CANVAS, 8))
    parts.append(C.block("sack", (-.1, .12, .02), (.8, .6, .03), C.OLIVE))
    for k, (x, y, z, yaw) in enumerate(((.85, .0, .06, 15), (1.0, .12, .06, -10), (.9, .06, .14, 80), (.7, -.15, .06, 100), (1.15, -.1, .06, 55))):
        a = math.radians(yaw)
        d = Vector((math.cos(a), math.sin(a), 0)) * .24
        parts.append(C.drum(f"log{k}", Vector((x, y, z)) - d, Vector((x, y, z)) + d, .055, C.WOOD_L, 5))
    return C.join_all("lean_to", parts)


def lean_to_uv(ob):
    """One tile of the tarp texture over the whole sheet (the shared face-by-face mapping would break the patches)."""
    mesh = ob.data
    idx = next((i for i, m in enumerate(mesh.materials) if m and m.name == "tex_ca_tarp"), None)
    if idx is None:
        return
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if f.material_index != idx:
            continue
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = ((p.x + 1.7) / 3.4, (.9 - p.y) / 2.8)


# ---------------------------------------------------------------- laundry line

def laundry_line():
    """Laundry line 4.2 x 2.0 x 2.1: two grey timber posts 2 m tall, 4 m apart, each braced by two diagonals front and back, a
    rope sagging 0.2 m between them with six garments pegged on (a sheet, a tee, a jumper, trousers, underwear, a sheet) in
    faded colours and three more crumpled on the ground."""
    parts = []
    X = 2.0
    zr = lambda x: 1.86 - .21 * (1 - (x / X) ** 2)
    for s in (-1, 1):
        parts.append(solid(f"post{s}", (s * X, 0, 1.03), (.13, .12, 2.06), C.WOOD_L, rot=(0, -2.5 * s, 0), jit=.006, seed=3 + s))
        for sy in (-1, 1):
            parts.append(C.beam(f"brace{s}{sy}", (s * (X + .04), sy * 1.0, .035), (s * (X + .01), sy * .08, 1.12), .1, .075, C.WOOD_D, up=(1, 0, 0)))
        parts.append(C.block(f"band{s}", (s * (X - .02 * s), 0, 1.86), (.17, .17, .05), C.CANVAS))
    xs = [-X + .06 + k * (2 * X - .12) / 14 for k in range(15)]
    parts.append(tube_path("rope", [(x, 0, zr(x) + .0) for x in xs], .017, C.CANVAS, 4))
    # garments: (centre x, builder)
    top = lambda x: (x, 0, zr(x) - .02)
    parts.append(hang("sheet_a", top(-1.52), .82, .98, C.WHITE, 6, 4, .06, .3, yaw=2))
    # tee
    x = -.8
    parts.append(hang("tee", top(x), .42, .56, BLUEGREY, 3, 3, .02, 1.0))
    parts.append(hang("tee_sl_r", (x + .21, 0, zr(x) - .04), .2, .16, BLUEGREY, 2, 2, .01, roll=34, ax=0))
    parts.append(hang("tee_sl_l", (x - .21, 0, zr(x) - .04), .2, .16, BLUEGREY, 2, 2, .01, roll=-34, ax=1))
    # jumper
    x = -.15
    parts.append(hang("jumper", top(x), .44, .5, YELLOW, 3, 3, .02, 2.0))
    for sg in (-1, 1):
        parts.append(hang(f"jumper_sl{sg}", (x + sg * .225, 0, zr(x) - .04), .13, .5, YELLOW, 1, 3, .012, roll=sg * 7, ax=.5 - sg * .5 * 0))
    # trousers
    x = .55
    parts.append(hang("trouser_waist", top(x), .38, .16, OLIVEC, 3, 1, .015, .4))
    for sg in (-1, 1):
        parts.append(hang(f"trouser_leg{sg}", (x + sg * .095, 0, zr(x) - .16), .17, .62, OLIVEC, 2, 4, .015, sg, roll=sg * 3))
    # underwear
    x = 1.0
    parts.append(hang("shorts", top(x), .32, .22, REDFADE, 3, 2, .015, 2.2, taper=.72))
    # sheet
    parts.append(hang("sheet_b", top(1.55), .78, .96, C.CANVAS, 6, 4, .06, 2.0, yaw=-2))
    for x in (-1.78, -1.28, -.95, -.65, -.3, .0, .38, .72, .85, 1.17, 1.3, 1.8):
        parts.append(C.block(f"peg{x}", (x, 0, zr(x) - .005), (.03, .045, .09), C.WOOD))
    # on the ground
    parts.append(lying("fallen_a", (-.35, .62, 0), .6, .5, C.WHITE_D, 25, 1))
    parts.append(lying("fallen_b", (1.0, -.55, 0), .55, .45, C.CANVAS, -30, 2))
    parts.append(lying("fallen_c", (-1.45, -.4, 0), .5, .42, REDFADE, 70, 3))
    return C.join_all("laundry_line", parts)


# ---------------------------------------------------------------- junk pile

def corrugated(name, L, W, waves, amp, color, bends=(0, 0, 0), seed=0, t=.014, per=4):
    """A corrugated sheet L long (X) and W wide (Y): a zigzag section lofted along its length, bent up by `bends` at the
    three stations, with a rough edge."""
    rnd = random.Random(seed)
    m = waves * per
    prof = [((k / m - .5) * W, amp * [0, 1, 0, -1][k % 4]) for k in range(m + 1)]
    rings = []
    for xi, b in zip((-.5, 0, .5), bends):
        x = xi * L
        top = [Vector((x + rnd.uniform(-.015, .015), y, z + b)) for y, z in prof]
        bot = [Vector((x, y, z + b - t)) for y, z in prof]
        rings.append(top + bot[::-1])
    if not any(bends):
        rings = [rings[0], rings[2]]
    return ring_loft(name, rings, color)


def bed_frame():
    """An iron bed frame 1.5 x 0.8 x 0.8: a tall headboard (-X) and a low footboard (+X) of rails and spindles, side rails, a
    spring lattice; the footboard is bent."""
    iron = C.RUST_D
    parts = []
    r = .02
    for x, h, k in ((-.75, .66, 5), (.75, .44, 3)):
        end = []
        for sy in (-1, 1):
            end.append(tube_path(f"post{x}{sy}", [(x, sy * .4, 0), (x, sy * .4, h)], r + .004, iron, 4))
            end.append(C.drum(f"ball{x}{sy}", (x, sy * .4, h), (x, sy * .4, h + .05), .033, iron, 5))
        for z in (h, h * .55):
            end.append(tube_path(f"rail{x}{z}", [(x, -.4, z), (x, .4, z)], r, iron, 4))
        for j in range(k):
            end.append(tube_path(f"sp{x}{j}", [(x, -.3 + .6 * j / (k - 1), h * .55), (x, -.3 + .6 * j / (k - 1), h)], .014, iron, 4))
        if x > 0:                                                                       # the footboard is bent back
            fb = C.join_all("footboard", end)
            fb.data.transform(Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(14), 4, "Y") @ Matrix.Translation((-x, 0, 0)))
            fb.data.update()
            parts.append(fb)
        else:
            parts.extend(end)
    for sy in (-1, 1):
        parts.append(tube_path(f"side{sy}", [(-.75, sy * .4, .27), (0, sy * .4, .25), (.75, sy * .4, .22)], .024, iron, 4))
    for k in range(4):
        parts.append(C.block(f"wire_y{k}", (-.5 + k * .34, 0, .26), (.02, .8, .02), C.METAL_D))
    for k in range(3):
        parts.append(C.block(f"wire_x{k}", (0, -.25 + k * .25, .275), (1.5, .02, .02), C.METAL_D))
    return C.join_all("bed", parts)


def wheel():
    """A car wheel 0.67 across (axle along Z): a dished steel rim with five holes' worth of bumps, a worn tyre."""
    tyre = []
    sec = [(.19, -.075), (.28, -.1), (.335, -.045), (.335, .045), (.28, .1), (.19, .075)]
    for k in range(14):
        a = 2 * math.pi * k / 14
        tyre.append([Vector((math.cos(a) * r, math.sin(a) * r, z)) for r, z in sec])
    parts = [ring_loft("tyre", tyre, C.RUBBER, closed_loop=True)]
    parts.append(lathe("rim", [(.04, -.07), (.08, -.085), (.12, -.05), (.19, -.07), (.19, .07), (.12, .05), (.08, .02), (.04, .02)], 10, C.RUST))
    parts.append(lathe("hub", [(.035, -.1), (.05, -.1), (.05, -.07), (.035, -.07)], 6, C.RUST_D))
    for i in range(5):
        a = 2 * math.pi * i / 5
        parts.append(C.drum(f"bolt{i}", (math.cos(a) * .1, math.sin(a) * .1, -.09), (math.cos(a) * .1, math.sin(a) * .1, -.115), .022, C.METAL_D, 5))
    return C.join_all("wheel", parts)


def coil(name, c, r, turns, color, seed, tilt=(0, 0, 0)):
    """A tangled coil of wire: a helix of 8 points a turn, a loose end trailing off."""
    rnd = random.Random(seed)
    n = int(turns * 8)
    pts = []
    for k in range(n + 1):
        a = k * 2 * math.pi / 8
        rr = r * (1 + .12 * math.sin(k * 1.9 + seed)) * (1 - .1 * k / n)
        pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, .03 + .03 * k / 8 + rnd.uniform(-.01, .01))))
    tail = pts[-1]
    pts += [tail + Vector((.1, .06, .0)), tail + Vector((.22, .1, .02)), tail + Vector((.3, .2, -.02))]
    return group([tube_path(name, pts, .022, color, 4)], "g" + name, pos=c, rot=tilt)


def junk_pile():
    """Scavenger's junk pile about 2.1 x 1.6 x 1.1, readable from all sides: a low mound of scrap under a bent iron bed frame lying
    across the top, a stove pipe with an elbow standing out of it, rusty corrugated sheets leaning on the front and sides, a car
    wheel standing at the front, two coils of wire, planks sticking out in every direction, a bucket and scrap plate."""
    parts = []
    rnd = random.Random(21)
    rings = []
    for zf, rf in ((0, .95), (.3, .85), (.65, .66), (.9, .4), (1.0, .22)):
        rings.append([Vector((math.cos(a) * .98 * rf * rnd.uniform(.9, 1.08), math.sin(a) * .72 * rf * rnd.uniform(.9, 1.08), zf * .36))
                      for a in (2 * math.pi * (i + .5) / 9 for i in range(9))])
    parts.append(ring_loft("mound", rings, C.METAL_D))
    cols = (C.RUST_D, C.WOOD_D, C.METAL_D, C.CONCRETE_D, C.RUST, C.WOOD_L)
    for i in range(14):                                                           # lumps of scrap breaking the dome
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(.25, .88)
        x, y = math.cos(a) * .95 * rr, math.sin(a) * .7 * rr
        sz = rnd.uniform(.2, .36)
        parts.append(solid(f"lump{i}", (x, y, .12 + (1 - rr) * .25), (sz, sz * rnd.uniform(.6, 1), sz * .6), cols[i % 6],
                           rot=(rnd.uniform(-35, 35), rnd.uniform(-35, 35), rnd.uniform(0, 360)), jit=.025, seed=50 + i))
    # the bed frame, lying across the top and tipped
    parts.append(group([bed_frame()], "grp_bed", pos=(-.12, -.02, .36), rot=(6, -9, 22)))
    # corrugated sheets leaning on the pile
    parts.append(group([corrugated("sheet_a", 1.15, .8, 6, .034, TIN_RUST, (.0, .03, .12), 1)], "grp_sa", pos=(-.5, .6, .34), rot=(-58, 4, 8)))
    parts.append(group([corrugated("sheet_b", 1.0, .72, 5, .034, TIN, (.0, .02, .1), 2)], "grp_sb", pos=(.98, -.08, .34), rot=(-56, 0, -90)))
    parts.append(group([corrugated("sheet_c", .95, .7, 5, .034, TIN_RUST, (.0, 0, .06), 3)], "grp_sc", pos=(.12, -.22, .6), rot=(-10, 12, -30)))
    parts.append(group([corrugated("sheet_d", .9, .66, 5, .034, TIN, (0, 0, .05), 4)], "grp_sd", pos=(-.22, -.6, .32), rot=(-55, 0, 180)))
    parts.append(solid("scrap_a", (.5, .1, .64), (.46, .4, .02), TIN_RUST, rot=(12, 26, 20), jit=.02, seed=9))
    parts.append(solid("scrap_b", (-.5, .35, .52), (.42, .3, .02), TIN, rot=(-30, 10, 70), jit=.02, seed=10))
    # stove pipe: stands out at the back left, an elbow at the top
    pts = [(-.62, -.28, .1), (-.6, -.3, .45), (-.58, -.31, .82), (-.56, -.31, 1.0), (-.47, -.31, 1.1), (-.37, -.31, 1.12)]
    parts.append(tube_path("pipe", pts, .07, C.RUST_D, 8))
    for z in (.35, .62):
        parts.append(C.drum(f"pipe_band{z}", (-.61 + z * .04, -.3, z), (-.61 + z * .04, -.3, z + .05), .082, C.METAL_D, 8))
    parts.append(C.drum("pipe_mouth", (-.4, -.31, 1.12), (-.34, -.31, 1.12), .082, C.METAL_D, 8))
    # the wheel, standing at the front right and leaning back on the pile
    parts.append(group([wheel()], "grp_wheel", pos=(.5, .55, .36), rot=(-62, 0, 12)))
    # wire coils
    parts.append(coil("coil_a", (.8, -.4, .3), .2, 2.4, C.RUST_D, 1, (10, -8, 0)))
    parts.append(coil("coil_b", (-.9, .36, .24), .18, 2.2, C.RUST_D, 2, (-15, 12, 40)))
    # bucket
    parts.append(group([lathe("bucket", [(.1, 0), (.14, .16), (.17, .3), (.18, .31)], 10, C.STEEL),
                        tube_path("bucket_handle", [(-.18, 0, .3), (-.13, 0, .42), (0, 0, .46), (.13, 0, .42), (.18, 0, .3)], .014, C.METAL_D, 4)],
                       "grp_bucket", pos=(.78, .2, .26), rot=(75, 10, 20)))
    # planks, in every direction
    planks = (((-1.05, -.1, .12), (.9, -.4, .45), .14, C.WOOD_L), ((-1.0, .42, .1), (.1, .72, .4), .13, C.WOOD_D),
              ((1.05, .5, .1), (.1, .4, .62), .12, C.WOOD_L), ((.35, -.72, .08), (-.35, .05, .62), .12, C.WOOD_D),
              ((1.08, .0, .12), (.55, -.58, .44), .13, C.WOOD_L), ((-1.1, .3, .12), (-.5, -.6, .36), .14, C.WOOD_L),
              ((.75, .78, .05), (-.55, .8, .1), .14, C.WOOD_D), ((-.75, -.75, .06), (.2, -.78, .32), .13, C.WOOD_L),
              ((.0, .78, .04), (.6, .2, .46), .1, C.WOOD_L))
    for i, (a, b, w, col) in enumerate(planks):
        parts.append(C.beam(f"plank{i}", a, b, w, .032, col, up=(0, 0, 1)))
    ob = C.join_all("junk_pile", parts)
    ob.data.transform(Matrix.Scale(.9, 4))                                        # laid out at 1.0, shrunk to the 2.1 x 1.6 footprint
    ob.data.update()
    return ob


# ---------------------------------------------------------------- pot on a tripod

def pot_tripod():
    """Cooking pot on a tripod 1.4 m tall: three lashed poles with stubs of branches, a chain of links ending in an iron hook, a
    blackened lidded cast-iron pot hanging with its bail over the hook, a ring of ash with burnt sticks and three stones."""
    parts = []
    A = Vector((0, 0, 1.3))
    for i, az in enumerate((270, 30, 150)):
        a = math.radians(az)
        out = Vector((math.cos(a), math.sin(a), 0))
        tan = Vector((-math.sin(a), math.cos(a), 0))
        foot = out * .74 + Vector((0, 0, .02))
        top = A + tan * .035 * (1 if i % 2 else -1) + Vector((0, 0, 0))
        end = foot + (top - foot) * 1.075
        parts.append(pole(f"leg{i}", foot, end, .042, .03, 5, C.TIMBER, 30 + i, .008, 5))
        mid = foot + (top - foot) * .38
        parts.append(pole(f"stub{i}", mid, mid + tan * .12 + Vector((0, 0, .07)) + out * .02, .022, .014, 4, C.TIMBER, 40 + i))
    parts.append(C.drum("lash", (0, 0, 1.22), (0, 0, 1.33), .072, C.CANVAS, 6))
    parts.append(C.drum("lash_top", (0, 0, 1.33), (0, 0, 1.36), .05, C.CANVAS, 6))
    # chain and hook
    z = 1.26
    for k in range(9):
        parts.append(C.block(f"link{k}", (0, 0, z - k * .036), (.036, .02, .052) if k % 2 else (.02, .036, .052), C.METAL_D))
    parts.append(tube_path("hook", [(0, 0, 1.0), (0, 0, .93), (0, .012, .88), (0, .04, .84), (0, .075, .84), (0, .095, .88)], .014, C.METAL_D, 4))
    # the pot
    K = 1.18
    pot = [(.11 * K, .3), (.17 * K, .31), (.22 * K, .38), (.24 * K, .46), (.23 * K, .54), (.215 * K, .6)]
    parts.append(lathe("pot", pot, 10, C.METAL))
    parts.append(lathe("pot_rim", [(.215 * K, .6), (.235 * K, .605), (.235 * K, .625), (.205 * K, .63)], 10, C.METAL_D))
    parts.append(lathe("lid", [(.2 * K, .63), (.17 * K, .665), (.11 * K, .69), (.05 * K, .7), (.035, .715), (.035, .745), (.01, .75)], 10, C.METAL))
    parts.append(tube_path("bail", [(-.235 * K, 0, .6), (-.245 * K, 0, .68), (-.19 * K, 0, .77), (-.1 * K, 0, .83), (0, 0, .85), (.1 * K, 0, .83), (.19 * K, 0, .77), (.245 * K, 0, .68), (.235 * K, 0, .6)],
                           .013, C.METAL_D, 4))
    for sg in (-1, 1):
        parts.append(C.block(f"ear{sg}", (sg * .236 * K, 0, .6), (.05, .06, .05), C.METAL_D))
    # ash ring, burnt sticks, stones
    parts.append(C.drum("ash", (0, 0, 0), (0, 0, .018), .42, C.CONCRETE_D, 9))
    parts.append(C.drum("char", (0, 0, .018), (0, 0, .028), .27, C.RUBBER, 8))
    for k, (dx, dy, deg, ln) in enumerate(((.05, .0, 10, .3), (-.06, .08, 75, .26), (.0, -.08, 140, .28), (.1, .1, 40, .2))):
        a = math.radians(deg)
        d = Vector((math.cos(a), math.sin(a), 0)) * ln / 2
        c = Vector((dx, dy, .05))
        parts.append(C.drum(f"burnt{k}", c - d, c + d, .028, C.BLACK, 5))
    for k, az in enumerate((90, 210, 330)):
        a = math.radians(az + 8)
        size = (.22, .19, .21)[k]
        parts.append(C.stone(f"stone{k}", (math.cos(a) * .5, math.sin(a) * .5, size * .3), size, C.CONCRETE_L, 70 + k))
    return C.join_all("pot_tripod", parts)


# ---------------------------------------------------------------- build

MODELS = {"lean_to": lean_to, "laundry_line": laundry_line, "junk_pile": junk_pile, "pot_tripod": pot_tripod}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    if SKIN_OF.get(short):
        T.apply(ob, SKIN_OF[short], WORK)
    if short == "lean_to":
        lean_to_uv(ob)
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
