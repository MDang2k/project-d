"""Builds the border-strip fences and the floodlight mast (docs/superpowers/specs/art/props-common-set-design.md) from the
designer's sheets: fence_border, fence_border_post, fence_border_broken, fence_signal, dog_run, floodlight_pole.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_border_fences.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, origin at the floor centre, lowest point z = 0. Long modules run along X (posts at x = -1.5 and +1.5).
Strip convention for every fence piece: the strip side is +Y; the posts bend at the top toward -Y (the arm with the barbed
wire), the wire mesh and its clamps sit on the -Y face of the posts (the arm side), the concrete brace strut stands on +Y.
The signal fence carries its wires and its junction box on +Y. The floodlight mast throws its light toward +Y.

The chain-link is ONE thin double-sided polygon with a generated diamond-mesh texture and an alpha cutout (glTF alphaMode
MASK, doubleSided; Godot imports it as alpha scissor). Barbed wire is thin triangular tubes with a few chunky spikes.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# skins registered here (tools/prop_textures.py is not edited): name -> (base rgb, ((stain rgb, share, cells u, cells v, rise), ...))
T.SKINS["tex_bf_conc"] = ((150, 148, 140), (
    ((136, 134, 126), 0.30, 3, 3, -0.25), ((164, 162, 154), 0.22, 4, 4, 0.15), ((122, 114, 102), 0.06, 2, 12, -0.35),
    ((130, 140, 114), 0.012, 5, 5, 0.0)))
T.SKINS["tex_bf_steel"] = ((120, 124, 126), (
    ((134, 138, 140), 0.30, 3, 3, 0.20), ((104, 106, 106), 0.22, 4, 6, -0.20), ((136, 104, 80), 0.05, 6, 16, -0.40)))
T.SKINS["tex_bf_rust"] = ((128, 120, 112), (
    ((98, 96, 94), 0.30, 3, 4, -0.20), ((138, 98, 70), 0.12, 5, 14, -0.40), ((126, 116, 106), 0.20, 3, 3, 0.20)))

CONC = {C.CONCRETE: "tex_bf_conc", C.CONCRETE_D: "tex_bf_conc", C.CONCRETE_L: "tex_bf_conc"}
SKIN_OF = {
    "fence_border": CONC, "fence_border_post": CONC, "fence_border_broken": CONC,
    "fence_signal": {C.STEEL: "tex_bf_steel"},
    "dog_run": {C.STEEL_D: "tex_bf_rust"},
    "floodlight_pole": {**CONC, C.STEEL: "tex_bf_steel", C.STEEL_D: "tex_bf_steel"},
}
WIRE = C.STEEL_D            # barbed wire and tension wire
SPIKE = C.STEEL_L


# ---------------------------------------------------------------- shapes

def xf(ob, m):
    """Moves a part's vertices by the matrix m (parts are built round a local origin and placed afterwards)."""
    ob.data.transform(m)
    return ob


def wire(name, pts, r, color, sides=3, caps=True):
    """A thin round bar through the points, with a twist-free frame along the path (wires, cables, thin struts)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings, u = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if u is None:
            u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0)))
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        rings.append([p + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * (k + .5) / sides for k in range(sides))])
    bm = bmesh.new()
    skin(bm, rings, caps=caps)
    return obj(name, bm, color)


def spike(name, p, d, length, r, color):
    """One barb: an open three-sided cone from p along d."""
    d = Vector(d).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    p = Vector(p)
    bm = bmesh.new()
    ring = [bm.verts.new(p + (u * math.cos(t) + v * math.sin(t)) * r) for t in (0, 2.094, 4.189)]
    tip = bm.verts.new(p + d * length)
    for i in range(3):
        bm.faces.new((ring[i], ring[(i + 1) % 3], tip))
    return obj(name, bm, color)


def along(pts, spacing, start):
    """(point, unit tangent) every `spacing` metres along a polyline, the first `start` metres in."""
    pts = [Vector(p) for p in pts]
    out, left = [], start
    for a, b in zip(pts, pts[1:]):
        seg = b - a
        ln = seg.length
        if ln < 1e-6:
            continue
        t = left
        while t < ln:
            out.append((a + seg * (t / ln), seg / ln))
            t += spacing
        left = t - ln
    return out


def barbed(name, pts, spacing=.5, start=.25, r=.007, length=.09):
    """A strand of barbed wire: a thin triangular tube with a cross of two chunky spikes every `spacing` metres."""
    parts = [wire(name, pts, r, WIRE, 3)]
    for k, (p, t) in enumerate(along(pts, spacing, start)):
        a = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        b = t.cross(a).normalized()
        d = b if k % 2 == 0 else a
        parts.append(spike(f"{name}_b{k}a", p, d, length, .014, SPIKE))
        parts.append(spike(f"{name}_b{k}b", p, -d, length, .014, SPIKE))
    return parts


def bent_post(name, pts, w, color):
    """A square post of side w following a polyline of (y, z) points in the YZ plane, mitred at the bends, built at x = 0."""
    n = len(pts)
    ds = [Vector((pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])).normalized() for i in range(n - 1)]
    ns = [Vector((d.y, -d.x)) for d in ds]
    rings = []
    for i, (py, pz) in enumerate(pts):
        if i == 0:
            off = ns[0]
        elif i == n - 1:
            off = ns[-1]
        else:
            off = (ns[i - 1] + ns[i]) / (1 + ns[i - 1].dot(ns[i]))
        rings.append([Vector((sx * w / 2, py + sn * off.x * w / 2, pz + sn * off.y * w / 2)) for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def merge(parts, name):
    return C.join_all(name, parts)


# ---------------------------------------------------------------- the chain-link mesh (alpha cutout)

MESH_PX = 4.0                 # wire width in texture pixels (256 px = 0.5 m, 8 diamonds across)


def mesh_material():
    """Diamond chain-link on a transparent ground: base colour from the texture, alpha rounded to 0/1 so the glTF exporter
    writes alphaMode MASK (Godot: alpha scissor). Double sided."""
    name = "tex_bf_mesh"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    S, p = 256, 32
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    d1 = (xx + yy) % p
    d2 = (xx - yy) % p
    dist = np.minimum(np.minimum(d1, p - d1), np.minimum(d2, p - d2)) / math.sqrt(2)
    alpha = np.clip(MESH_PX / 2 + .5 - dist, 0, 1)
    rng = np.random.default_rng(11)
    rgb = np.ones((S, S, 3)) * np.array((126, 126, 120))
    for colour, share, cu, cv in (((104, 104, 100), .30, 4, 4), ((146, 112, 88), .10, 5, 14), ((142, 142, 134), .25, 3, 3)):
        n = T.noise(rng, cu, cv)
        a = np.clip((n - np.quantile(n, 1 - share)) / .14 + .5, 0, 1)[..., None] * .6
        rgb = rgb * (1 - a) + np.array(colour) * a
    rgb += (T.noise(rng, S // 4, S // 4) - .5)[..., None] * 18
    rgba = np.ones((S, S, 4), np.float32)
    rgba[..., :3] = np.clip(rgb / 255, 0, 1)
    rgba[..., 3] = alpha
    img = bpy.data.images.new(name, S, S, alpha=True)
    img.pixels.foreach_set(rgba[::-1].ravel())          # Blender images start at the bottom row
    img.alpha_mode = "STRAIGHT"
    os.makedirs(WORK, exist_ok=True)
    img.filepath_raw = os.path.join(WORK, name + ".png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    img.use_fake_user = True
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    sh = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    sh.inputs["Roughness"].default_value = .85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    rnd = nodes.new("ShaderNodeMath")
    rnd.operation = "ROUND"
    links.new(tex.outputs["Color"], sh.inputs["Base Color"])
    links.new(tex.outputs["Alpha"], rnd.inputs[0])
    links.new(rnd.outputs["Value"], sh.inputs["Alpha"])
    nodes.active = tex
    m.use_backface_culling = False
    return m


def mesh_sheet(name, pts, uv_of):
    """A flat (or slightly warped) n-gon of chain-link through the 3D points; uv_of(point) gives metres along the texture."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    uv = bm.loops.layers.uv.new("UVMap")
    for lp in f.loops:
        u, v = uv_of(lp.vert.co)
        lp[uv].uv = (u / .5, v / .5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mesh_material())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o["group"] = "body"
    return o


XZ = lambda p: (p.x, p.z)

# ---------------------------------------------------------------- the barbed-wire fence post

POST_W = .12
ARM = [(0.0, 0.0), (0.0, 2.0), (-.31, 2.39)]          # the post axis in (y, z): up, then the 0.5 m arm toward -Y
MESH_Y = -.075
STRANDS = (.3, .65, 1.0)                              # where the three barbed strands sit along the arm


def strand_at(s):
    """(y, z) of the barbed strand attached at fraction s of the arm, under the arm on its -Y side."""
    d = Vector((ARM[2][0] - ARM[1][0], ARM[2][1] - ARM[1][1])).normalized()
    n = Vector((d.y, -d.x))                           # points to +Y / up
    return Vector((ARM[1][0] + (ARM[2][0] - ARM[1][0]) * s, ARM[1][1] + (ARM[2][1] - ARM[1][1]) * s)) - n * .075


def post_unit(name, brackets=(.4, 1.0, 1.6), base=False):
    """One concrete post at the origin with its mesh clamps on the -Y face."""
    pts = ARM if not base else [(0.0, .3)] + ARM[1:]
    parts = [bent_post(name, pts, POST_W, C.CONCRETE)]
    if base:
        parts.append(C.block(name + "_base", (0, 0, .15), (.2, .2, .3), C.CONCRETE_D))
    for z in brackets:
        parts.append(C.block(f"{name}_clamp{z}", (0, MESH_Y, z), (.14, .03, .04), C.STEEL_D))
    return parts


def straight_strands(x0, x1, sag=.025):
    parts = []
    for k, s in enumerate(STRANDS):
        y, z = strand_at(s)
        pts = [(x0 + (x1 - x0) * t, y, z - sag * 4 * t * (1 - t)) for t in (0, .25, .5, .75, 1)]
        parts += barbed(f"barb{k}", pts)
    return parts


def border_fence():
    """Fence module 3.0 m: two concrete posts at x = -1.5 and +1.5, each bent at the top into a 0.5 m arm toward -Y carrying
    three strands of barbed wire, diamond wire mesh 0.09..1.95 m on their -Y face held by clamps, a tension wire at the foot
    and one along the top edge of the mesh."""
    parts = []
    for i, x in enumerate((-1.5, 1.5)):
        parts += [xf(p, Matrix.Translation((x, 0, 0))) for p in post_unit(f"post{i}")]
    parts += straight_strands(-1.5, 1.5)
    parts.append(wire("tension_bottom", [(-1.5, MESH_Y, .07), (1.5, MESH_Y, .07)], .008, WIRE, 3))
    parts.append(wire("tension_top", [(-1.5, MESH_Y, 1.95), (1.5, MESH_Y, 1.95)], .008, WIRE, 3))
    ob = merge(parts, "fence_border")
    return ob, [mesh_sheet("mesh", [(-1.45, MESH_Y, .09), (1.45, MESH_Y, .09), (1.45, MESH_Y, 1.95), (-1.45, MESH_Y, 1.95)], XZ)]


def fence_post():
    """One standalone post 0.2 m concrete base block, the 2.4 m bent arm with its three barbed strands (short stubs), three
    mesh clamps on the -Y face and a diagonal concrete brace strut on +Y."""
    parts = post_unit("post", base=True)
    for k, s in enumerate(STRANDS):
        y, z = strand_at(s)
        parts += barbed(f"stub{k}", [(-.4, y, z - .01), (-.15, y, z - .02), (.15, y, z - .02), (.4, y, z - .01)], spacing=.28, start=.1)
    parts.append(C.beam("brace", (0, .06, 1.55), (0, .95, .026), .1, .12, C.CONCRETE, up=(1, 0, 0)))
    parts.append(C.block("brace_foot", (0, .95, .02), (.18, .18, .04), C.CONCRETE_D))
    return merge(parts, "fence_border_post"), []


def border_fence_broken():
    """The fence module with the left post leaning 20 degrees into the gap (and a little toward -Y): a notch of mesh missing at
    the foot, the mesh torn off along a ragged edge, a flap torn from the right sheet hanging forward from the top wire, the
    top two barbed strands cut with both halves dangling, the bottom strand sagging, a bracket gone from the right post."""
    lean = Matrix.Rotation(math.radians(20), 4, "Y") @ Matrix.Rotation(math.radians(5), 4, "X")
    lift = -min((lean @ Vector((sx * POST_W / 2, sy * POST_W / 2, 0))).z for sx in (-1, 1) for sy in (-1, 1))
    ML = Matrix.Translation((-1.5, 0, lift)) @ lean
    MR = Matrix.Translation((1.5, 0, 0))
    parts = [xf(p, ML) for p in post_unit("postL")] + [xf(p, MR) for p in post_unit("postR", brackets=(.4, 1.6))]
    L = lambda y, z: ML @ Vector((0, y, z))
    R = lambda y, z: MR @ Vector((0, y, z))
    anchors = [(L(*strand_at(s)[:]), R(*strand_at(s)[:])) for s in STRANDS]
    # bottom strand, sagging
    a, b = anchors[0]
    parts += barbed("barb0", [a + (b - a) * t + Vector((0, 0, -.2 * 4 * t * (1 - t))) for t in (0, .25, .5, .75, 1)])
    # middle strand cut: the left half droops over the gap, the right half hangs near the right post
    a, b = anchors[1]
    parts += barbed("barb1L", [a, a + Vector((.3, .01, -.04)), a + Vector((.6, .03, -.12)), Vector((-.2, a.y + .05, a.z - .35)),
                               Vector((-.17, a.y + .07, a.z - .75)), Vector((-.24, a.y + .05, a.z - 1.0))], spacing=.35, start=.15)
    parts += barbed("barb1R", [b, b + Vector((-.25, .01, -.04)), Vector((1.05, b.y + .04, b.z - .15)), Vector((1.0, b.y + .06, b.z - .5)),
                               Vector((1.05, b.y + .04, b.z - .8))], spacing=.35, start=.15)
    # top strand cut: both halves dangle, one curling toward the ground
    a, b = anchors[2]
    parts += barbed("barb2L", [a, a + Vector((.3, .0, -.03)), a + Vector((.62, .02, -.14)), Vector((-.02, a.y + .1, a.z - .55)),
                               Vector((.0, a.y + .14, a.z - .95)), Vector((-.1, a.y + .12, a.z - 1.2))], spacing=.35, start=.15)
    parts += barbed("barb2R", [b, b + Vector((-.35, .0, -.05)), Vector((.8, b.y + .02, b.z - .2)), Vector((.6, b.y + .06, b.z - .55)),
                               Vector((.62, b.y + .05, b.z - .9))], spacing=.35, start=.15)
    parts.append(wire("tension_bottom", [ML @ Vector((POST_W / 2, MESH_Y, .07)), Vector((1.5, MESH_Y, .07))], .008, WIRE, 3))
    parts.append(wire("tension_top_R", [(.38, MESH_Y, 1.95), (1.5, MESH_Y, 1.95)], .008, WIRE, 3))
    ob = merge(parts, "fence_border_broken")
    edge = lambda z: ML @ Vector((POST_W / 2, MESH_Y, z))
    left = [edge(.09)] + [Vector((x, MESH_Y, z)) for x, z in ((-.95, .09), (-.9, .36), (-.72, .55), (-.55, .38), (-.48, .09), (-.2, .09),
                                                              (-.1, .5), (-.3, .9), (-.15, 1.15), (-.5, 1.3), (-.55, 1.6), (-.3, 1.95))] + [edge(1.95)]
    right = [Vector((x, MESH_Y, z)) for x, z in ((1.45, .09), (1.45, 1.95), (.9, 1.95), (.84, 1.6), (.9, 1.3), (.7, 1.1), (.35, 1.05),
                                                 (.2, .8), (.38, .55), (.3, .3), (.52, .09))]
    sw = math.radians(35)
    flap_uv = [(.38, 0), (.9, 0), (.95, .3), (.86, .6), (.7, .82), (.55, .7), (.45, .85), (.36, .5), (.42, .25)]
    flap = [Vector((x, MESH_Y - v * math.sin(sw), 1.95 - v * math.cos(sw))) for x, v in flap_uv]
    sheets = [mesh_sheet("mesh_left", left, XZ), mesh_sheet("mesh_right", right, XZ),
              mesh_sheet("mesh_flap", flap, lambda p: (p.x, (1.95 - p.z) / math.cos(sw)))]
    return ob, sheets


# ---------------------------------------------------------------- signal fence, dog run

def fence_signal():
    """Signal fence 3.0 x 2.0 m: two thin steel posts (0.06 square) at x = -1.5 and +1.5, six taut horizontal wires on +Y, each
    held off the post by a small white ceramic insulator, a grey junction box 0.25 x 0.2 x 0.15 on a bracket at the foot of the
    +X post with a cable running down and into the ground."""
    parts = []
    zs = [.4 + k * .3 for k in range(6)]
    for i, x in enumerate((-1.5, 1.5)):
        parts.append(C.block(f"post{i}", (x, 0, 1.0), (.06, .06, 2.0), C.STEEL))
        parts.append(C.block(f"foot{i}", (x, 0, .03), (.12, .12, .06), C.CONCRETE_D))
        for k, z in enumerate(zs):
            parts.append(C.block(f"ins{i}_{k}", (x, .075, z), (.05, .06, .05), C.WHITE_L))
    for k, z in enumerate(zs):
        parts.append(wire(f"wire{k}", [(-1.5, .108, z), (1.5, .108, z)], .007, C.STEEL_L, 3))
    bx, by, bz = 1.26, .09, .24                                     # box centre: it hangs 0.5 m inside the post
    parts.append(C.block("box", (bx, by, bz), (.25, .15, .2), C.STEEL))     # 0.25 wide (x), 0.15 deep (y), 0.2 high
    parts.append(C.block("lid", (bx, by, bz + .105), (.27, .17, .02), C.STEEL_D))
    parts.append(C.block("bracket", (1.4, by, bz), (.2, .04, .04), C.STEEL_D))
    parts.append(C.block("stand", (bx, by, .07), (.06, .06, .14), C.STEEL_D))
    parts.append(wire("cable", [(bx, by + .02, bz - .1), (bx - .02, by + .1, .08), (bx - .1, by + .22, .02), (bx - .2, by + .36, .014), (bx - .3, by + .45, .013)],
                      .012, C.RUBBER, 4, caps=True))
    return merge(parts, "fence_signal"), []


def dog_run():
    """Dog run 3.0 m: two round steel posts 2.0 m tall on square base plates, an overhead taut wire between brackets at the
    tops, a small pulley trolley on the wire (two wheels, two side plates) and a 1.5 m chain of alternating links with a hook."""
    parts = []
    for i, x in enumerate((-1.5, 1.5)):
        parts.append(C.block(f"plate{i}", (x, 0, .0075), (.2, .2, .015), C.STEEL_D))
        parts.append(C.drum(f"post{i}", (x, 0, .015), (x, 0, 2.0), .04, C.STEEL_D, 8))
        parts.append(C.drum(f"cap{i}", (x, 0, 1.96), (x, 0, 2.0), .052, C.RUST_D, 8))
        parts.append(C.block(f"eye{i}", (x - math.copysign(.05, x), 0, 1.92), (.08, .04, .04), C.METAL_D))
    sag = lambda x: 1.92 - .06 * (1 - (x / 1.46) ** 2)
    parts.append(wire("wire", [(x, 0, sag(x)) for x in (-1.46, -.73, 0, .73, 1.46)], .01, C.METAL_D, 4))
    tx, zw = .42, sag(.42)
    for sx in (-1, 1):
        parts.append(C.drum(f"wheel{sx}", (tx + sx * .04, -.01, zw + .03), (tx + sx * .04, .01, zw + .03), .04, C.STEEL_L, 6))
    for sy in (-1, 1):
        parts.append(C.block(f"side{sy}", (tx, sy * .026, zw - .015), (.15, .012, .15), C.STEEL_D))
    parts.append(C.block("hanger", (tx, 0, zw - .1), (.07, .07, .04), C.STEEL_D))
    z = zw - .12
    for k in range(10):                                              # chain: alternating links, 1.5 m
        size = (.036, .018, .15) if k % 2 == 0 else (.018, .036, .15)
        parts.append(C.block(f"link{k}", (tx, 0, z - .075), size, C.METAL_D))
        z -= .15
    parts.append(wire("hook", [(tx, 0, z + .01), (tx, 0, z - .05), (tx + .025, 0, z - .1), (tx + .05, 0, z - .08), (tx + .045, 0, z - .045)], .01, C.RUST_D, 4))
    return merge(parts, "dog_run"), []


# ---------------------------------------------------------------- floodlight mast

def floodlight_pole():
    """Floodlight mast ~5.0 m: a 0.6 m square concrete foot 0.25 high; four steel legs 0.3 m square at the foot tapering to 0.2 m at
    4.9 m, five bays of horizontal rings and X braces; a 0.6 m arm at the top toward +Y with a brace, an eight-sided dish lamp 0.45 m
    wide pointing 20 degrees down; climbing rungs on the (-X, -Y) leg; a cable down the (+X, +Y) leg into a junction box
    0.25 x 0.2 x 0.15 on the +X face with a conduit stub to the foot. The mast leans 2.5 degrees toward +X."""
    FZ, Z1, BAYS = .25, 4.9, 5
    hw = lambda z: .15 - .05 * (z - FZ) / (Z1 - FZ)
    zs = [FZ + (Z1 - FZ) * i / BAYS for i in range(BAYS + 1)]
    parts = [C.block("foot", (0, 0, FZ / 2), (.6, .6, FZ), C.CONCRETE)]
    mast = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            mast.append(wire(f"leg{sx}{sy}", [(sx * hw(FZ), sy * hw(FZ), FZ), (sx * hw(Z1), sy * hw(Z1), Z1)], .025, C.STEEL, 4, caps=False))
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, z in enumerate(zs):
        if i == 0:
            continue
        h = hw(z)
        for k in range(4):
            (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
            mast.append(wire(f"ring{i}_{k}", [(ax * h, ay * h, z), (bx * h, by * h, z)], .016, C.STEEL, 3, caps=False))
    for i in range(BAYS):
        z0, z1 = zs[i], zs[i + 1]
        h0, h1 = hw(z0), hw(z1)
        for k in range(4):
            (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
            mast.append(wire(f"dga{i}_{k}", [(ax * h0, ay * h0, z0), (bx * h1, by * h1, z1)], .014, C.STEEL_D, 3, caps=False))
            mast.append(wire(f"dgb{i}_{k}", [(bx * h0, by * h0, z0), (ax * h1, ay * h1, z1)], .014, C.STEEL_D, 3, caps=False))
    for k in range(8):                                               # climbing rungs on the (-X, -Y) leg
        z = .9 + k * .42
        h = hw(z)
        mast.append(wire(f"rung{k}", [(-h, -h, z), (-h - .15, -h, z)], .013, C.STEEL_D, 3, caps=False))
    mast.append(C.beam("arm", (0, -.05, 4.84), (0, .6, 4.84), .05, .05, C.STEEL, up=(0, 0, 1)))
    mast.append(C.beam("arm_brace", (0, .1, 4.4), (0, .45, 4.8), .04, .035, C.STEEL_D, up=(1, 0, 0)))
    mast.append(C.block("top_cap", (0, 0, Z1 + .02), (.22, .22, .04), C.STEEL_D))
    # the dish: a lathe round +Z (open toward +Z), turned to open toward +Y and 20 degrees down
    prof = [(.045, 0), (.15, .06), (.225, .14), (.205, .145), (.13, .07), (.045, .045)]
    ang = [2 * math.pi * (i + .5) / 8 for i in range(8)]
    bm = bmesh.new()
    skin(bm, [[Vector((math.cos(a) * r, math.sin(a) * r, z)) for a in ang] for r, z in prof])
    dish = obj("dish", bm, C.STEEL_L)
    bulb = C.drum("bulb", (0, 0, .03), (0, 0, .1), .04, C.WHITE_L, 6)
    d = Vector((0, math.cos(math.radians(20)), -math.sin(math.radians(20))))
    turn = Matrix.Translation((0, .6, 4.84)) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    mast += [xf(dish, turn), xf(bulb, turn)]
    mast.append(C.block("box", (.235, 0, .55), (.15, .25, .2), C.STEEL))             # width 0.25 (y), height 0.2, depth 0.15
    mast.append(C.block("box_lid", (.235, 0, .655), (.17, .27, .02), C.STEEL_D))
    mast.append(wire("conduit", [(.235, 0, .45), (.235, 0, FZ)], .015, C.STEEL_D, 4, caps=False))
    cab = [(.0, .5, 4.78), (.0, .13, 4.78), (hw(4.6) + .03, hw(4.6) + .03, 4.6), (hw(3.0) + .03, hw(3.0) + .03, 3.0), (hw(1.4) + .03, hw(1.4) + .03, 1.4),
           (hw(.8) + .03, hw(.8) + .03, .8), (.235, .1, .665)]
    mast.append(wire("cable", cab, .011, C.RUBBER, 4))
    lean = Matrix.Translation((0, 0, FZ)) @ Matrix.Rotation(math.radians(2.5), 4, "Y") @ Matrix.Translation((0, 0, -FZ))
    parts += [xf(p, lean) for p in mast]
    return merge(parts, "floodlight_pole"), []


MODELS = {"fence_border": border_fence, "fence_border_post": fence_post, "fence_border_broken": border_fence_broken,
          "fence_signal": fence_signal, "dog_run": dog_run, "floodlight_pole": floodlight_pole}


# ---------------------------------------------------------------- build

def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob, sheets = MODELS[short]()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    if sheets:                                              # the alpha mesh joins after the skins (its UVs are in metres)
        ob = C.join_all(short, [ob] + sheets)
    ob.name = ob.data.name = out_id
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
