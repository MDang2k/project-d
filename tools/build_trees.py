"""Builds the deciduous trees of the terrain and vegetation spec (docs/superpowers/specs/maps/terrain-vegetation-design.md s7)
the same way the beech and Scots pine were made: a detailed leaf clump is rendered to a 3 x 3 leaf atlas (3 clump variants
in columns; front, side and top views in rows), and the game tree is a low-poly trunk plus one 3-plane star card per clump.
Trees with a "limb_arc" (the birches) use the newer method of tools/tree_cards.py instead: one closed bark mesh and bent branch cards.

Run headless from the repo root:
  blender -b --factory-startup -P tools/build_trees.py -- birch_01 [more ids | all] [--no-atlas] [--preview-only]

Writes per family: assets/textures/vegetation/<atlas>_{summer,autumn}_albedo.png, <atlas>_normal.png, <bark>_bark_{albedo,normal}.png;
per tree: assets/models/props/vegetation/<id>.glb (and <id>_autumn.glb where the tree has an autumn version);
assets/source/props/vegetation/<id>_preview.png and the family .blend. Reference sheets: .superpowers/vehicle-ref/vegetation/.
"""
import bpy, bmesh, math, os, sys, random, zlib
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.setdefault("build_trees", sys.modules[__name__])  # run as a script, this module is __main__; tree_cards.py imports it by name

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX = os.path.join(ROOT, "assets", "textures", "vegetation")
OUT = os.path.join(ROOT, "assets", "models", "props", "vegetation")
SRC = os.path.join(ROOT, "assets", "source", "props", "vegetation")
TMP = os.path.join(ROOT, ".superpowers", "tree-build")
ATLAS, CELL = 2048, 682
EXTRA_PLANES = 3  # randomly turned planes per clump on top of front, side and top (front or side view picture)
EXTRA_TILT = 35  # degrees: the extra planes tip at most this far from upright
BASE_JITTER = 30  # degrees: front, side and top each turn up to this far about a random axis
CLUMP_NORMAL_BIAS = 0.8  # how far clump normals lean out of the crown, in half card sizes (0 = pure radial)
# LODs 0-2: (share of the clumps, card size, base planes front/side/top used, extra random planes). LOD 3 is an
# impostor: two crossed quads showing the whole tree rendered from the front and the side.
LOD_CANOPY = {0: (1.0, 1.0, 3, EXTRA_PLANES), 1: (0.5, 1.3, 3, 0), 2: (0.25, 1.6, 2, 0)}
# Wind data for leaf_cards.gdshader rides in a second UV map ("Wind", TEXCOORD_1): u = the clump's random phase (0-1),
# v = its height as a share of the tree (0 ground, 1 top). glTF flips v, so Godot reads 1 - share; meshes without
# the map (bark) read 1 there, which the shader also takes as "ground, no sway".
IMPOSTOR_RES = 1024  # pixels per view; the texture is two views side by side
FADE_START, FADE_END = 0.15, 0.6  # Blender preview of leaf_cards.gdshader's fade_start / fade_end (keep them equal)


def stable(name):
    return zlib.crc32(name.encode()) % 100000


def vcol(hexstr):
    """Vertex colour value: byte colour layers store sRGB, so they take the hex as is (lin() here darkened twice)."""
    return [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def lin(hexstr):
    c = [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]


# ---------------------------------------------------------------- species and trees

# Clump styles: round (outward and up), droop (birch: twigs hang at the ends), hang (willow curtains), column (poplar).
ATLASES = {
    # style "branch" (tree_cards.py): pictures of whole small branches, for bent cards
    "birch_branch": dict(style="branch", kinds=("fan", "fan", "hang", "arch"), summer=["8DB446", "7BA03A", "A3C655", "6C9036", "97BC4C"], odd_leaf="B79A48",
                         autumn=["E8C040", "F2D054", "D8A830", "C8962E"], autumn_keep=0.75, twig="4E4036", twig_young="7A6248"),
    "apple_leaves": dict(style="round", S=3.0, strands=14, leaves=2600, leaf=(0.11, 0.07), attach=-0.25,
                         summer=["4E6B2E", "3F5A26", "5C7A35", "36502A"], autumn=["8A5A2A", "A36A2C", "7A4E26", "B07A38"],
                         autumn_keep=0.5, twig="3E342C", fruit=["8FA23A", "B5452E", "9C6A2E"], fruit_n=10, fruit_r=0.045),
    "pear_leaves": dict(style="round", S=2.8, strands=14, leaves=2400, leaf=(0.10, 0.06), attach=-0.25,
                        summer=["3F5E2A", "35512A", "4C6C30", "2E4724"], autumn=["8E3A24", "A8522A", "B86A30", "7A3424"],
                        autumn_keep=0.5, twig="3A3029", fruit=["A8A23E", "8E9A36"], fruit_n=6, fruit_r=0.045),
    "poplar_leaves": dict(style="column", S=3.2, strands=12, leaves=2200, leaf=(0.09, 0.08), attach=-0.35,
                          summer=["3F5C2E", "4A6A33", "35502A", "567838"], autumn=["D8B43C", "E2C24E", "C89E30", "B48A2E"],
                          autumn_keep=0.7, twig="4A4038"),
    "willow_leaves": dict(style="hang", S=5.0, strands=34, leaves=3600, leaf=(0.13, 0.025), attach=0.42,
                          summer=["A2BC6E", "B0C87E", "94AE62", "BCD08E"], autumn=["C8B040", "D4BC52", "B89E36", "A88E34"],
                          autumn_keep=0.7, twig="5A4E3E"),
    "dying_beech_leaves": dict(style="round", S=3.4, strands=14, leaves=900, leaf=(0.13, 0.08), attach=-0.25,
                               summer=["C2762E", "A85E2A", "D08A3A", "8E4E26"], autumn=None, bare=(1, 2), twig="8E8B84"),
    "dying_oak_leaves": dict(style="round", S=3.6, strands=16, leaves=260, leaf=(0.12, 0.08), attach=-0.25,
                             summer=["8A5A30", "7A4E2A", "9C6A3A", "6A4426"], autumn=None, bare=(1, 2), twig="5E544A"),
}

# Bark kinds: birch (non-tiling: white with black marks, dark base), furrowed (tiling), dead (pale grey wood), or an existing texture.
BARKS = {
    "birch": dict(kind="birch"),
    "fruit": dict(kind="furrowed", dark="3A322B", light="6A5E52", cells=(14, 3), tile=1.6),
    "poplar": dict(kind="furrowed", dark="4A453E", light="7E776C", cells=(18, 4), tile=2.0),
    "willow": dict(kind="furrowed", dark="3E372F", light="72685A", cells=(12, 3), tile=2.0),
    "deadwood": dict(kind="dead", tile=2.5),
    "beech": dict(kind="existing", tile=2.0),
    "grey_beech": dict(kind="furrowed", dark="7A7770", light="A8A59C", cells=(5, 2), tile=2.5),  # smooth, pale, dying
    "oak": dict(kind="existing", tile=2.0),
}

# Trees. Lengths in metres. trunk: (height or fork height, base radius); limbs: whorl (fork) or along (monopodial).
TREES = {
    # profile: (share of the height, trunk radius in metres) measured on the reference sheet, scaled by thickness; the trunk's r is
    # only the collision's. limb_len: shortest, and what the lowest limb adds; limb_arc: elevation at the trunk and at the tip.
    "birch_01": dict(family="birches", atlas="birch_branch", bark="birch", seed=11, crown_seed=77, autumn=True,
                     trunks=[dict(h=15.5, r=0.33, lean=(0.02, 0.0), flare=1.4)], mode="along",
                     profile=[(0, .60), (.016, .53), (.047, .43), (.094, .36), (.14, .33), (.28, .30), (.37, .27), (.49, .21),
                              (.57, .18), (.66, .14), (.76, .11), (.85, .06), (1, .02)], thickness=0.9,
                     crown_base=0.27, limbs=14, limb_len=(1.4, 3.9), limb_arc=(50, -48)),
    # stems: (height, sideways, radius) up each trunk, in an upright plane turned by "turn" degrees so front and side both show the V
    "birch_02": dict(family="birches", atlas="birch_branch", bark="birch", seed=23, crown_seed=41, autumn=True,
                     trunks=[dict(h=13.3, r=0.36)], turn=40,
                     stems=[[(0, 0, .68), (.2, 0, .59), (.4, 0, .54), (.86, 0, .47), (1.76, 0, .40), (2.45, 0, .38), (3.05, -.22, .23),
                             (3.56, -.40, .21), (4.46, -.74, .21), (5.8, -.96, .19), (7.6, -1.16, .155), (8.96, -1.20, .12),
                             (10.8, -1.20, .08), (12.1, -1.24, .05), (13.3, -1.44, .02)],
                            [(2.45, 0, .38), (3.05, .45, .22), (3.56, .59, .20), (4.46, .84, .20), (5.8, .96, .17), (7.16, 1.22, .14),
                             (8.96, 1.49, .09), (10.8, 1.69, .06), (12.3, 1.88, .02)]], thickness=0.9,
                     dead=[(0, 4.1, 10, 1.8), (0, 4.95, 165, 1.3), (1, 3.8, -15, 1.3), (1, 4.55, 170, .9)],
                     crown_base=0.43, limbs=10, limb_len=(1.1, 1.9), limb_arc=(52, -12), card=1.9, droop=2),
    "fruit_tree_01": dict(family="fruit_trees", atlas="apple_leaves", bark="fruit", seed=31, autumn=True,
                          trunks=[dict(h=1.8, r=0.26, lean=(0.06, 0.02), flare=1.5)], mode="whorl", limbs=6, limb_len=3.8,
                          limb_angle=42, limb_up=0.12, shape="round", twigs=7, twig_len=1.6, twig_droop=0.0, clumps=80,
                          clump_gap=1.0, water_shoots=14),
    "fruit_tree_02": dict(family="fruit_trees", atlas="pear_leaves", bark="fruit", seed=37, autumn=True,
                          trunks=[dict(h=8.2, r=0.2, lean=(0.0, 0.01), flare=1.4)], mode="along", crown_base=0.27, limbs=16,
                          limb_len=3.2, limb_angle=36, limb_up=0.08, shape="pyramid", twigs=5, twig_len=1.3, twig_droop=0.0,
                          clumps=80, clump_gap=0.95, broken_limb=True),
    "poplar_01": dict(family="poplars", atlas="poplar_leaves", bark="poplar", seed=41, autumn=True,
                      trunks=[dict(h=23.0, r=0.32, lean=(0.0, 0.0), flare=1.3)], mode="along", crown_base=0.08, limbs=36,
                      limb_len=4.6, limb_angle=28, extra_planes=2, limb_up=0.14, shape="column", twigs=3, twig_len=1.2, twig_droop=0.0,
                      clumps=95, clump_gap=1.25, top_variant=2),
    "willow_01": dict(family="willows", atlas="willow_leaves", bark="willow", seed=53, autumn=True,
                      trunks=[dict(h=3.0, r=0.45, lean=(0.10, 0.0), flare=1.5)], mode="whorl", limbs=7, limb_len=7.5,
                      limb_angle=36, limb_up=0.08, shape="round", twigs=5, twig_len=2.6, twig_droop=0.0, clumps=62,
                      clump_gap=2.0),
    "snag_01": dict(family="dead_trees", atlas=None, bark="deadwood", seed=61, autumn=False,
                    trunks=[dict(h=8.5, r=0.75, tip_r=0.55, lean=(0.03, 0.02), broken=True, flare=1.5)], mode="along",
                    crown_base=0.38, limbs=8, limb_len=3.6, limb_angle=55, limb_up=0.06, shape="round", twigs=3, twig_len=1.4,
                    twig_droop=0.02, mesh_twigs=True, fungi=6, limb_r=0.35),
    "tree_dying_01": dict(family="dead_trees", atlas="dying_beech_leaves", bark="grey_beech", seed=71, autumn=False,
                          trunks=[dict(h=7.0, r=0.42, lean=(0.02, 0.0), flare=1.4)], mode="whorl", limbs=6, limb_len=6.5,
                          limb_angle=34, limb_up=0.06, shape="round", twigs=6, twig_len=2.4, twig_droop=0.0, clumps=70,
                          clump_gap=1.3, leafy_side=Vector((1, 0.2, 0)), mesh_twigs=True),
    "tree_dying_02": dict(family="dead_trees", atlas=None, bark="oak", seed=83, autumn=False,
                          trunks=[dict(h=3.4, r=0.75, lean=(0.03, 0.02), flare=1.5)], mode="whorl", limbs=8, limb_len=7.0,
                          limb_angle=52, limb_up=0.07, shape="round", twigs=7, twig_len=3.0, twig_droop=0.02, clumps=80,
                          clump_gap=1.2, mesh_twigs=True, limb_wiggle=0.3, limb_segs=6, twig_wiggle=0.5, twig_segs=4,
                          single_leaves=dict(n=30, size=0.55, colors=["8A5A30", "6E4628", "A06A38"])),
}


# ---------------------------------------------------------------- scene helpers

def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for b in list(block):
            block.remove(b)


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def emission_mat(name, normal=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    if not normal:
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
    else:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        vt = nt.nodes.new("ShaderNodeVectorTransform")
        vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
        nt.links.new(geo.outputs["Normal"], vt.inputs[0])  # Cycles already turns it toward the camera on back faces
        sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"
        sc.inputs[1].default_value = (1.0, 1.0, -1.0)  # Cycles camera space looks down +Z; tangent maps want +Z toward the viewer
        nt.links.new(vt.outputs[0], sc.inputs[0])
        ma = nt.nodes.new("ShaderNodeVectorMath"); ma.operation = "MULTIPLY_ADD"
        ma.inputs[1].default_value = (0.5, 0.5, 0.5); ma.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(sc.outputs[0], ma.inputs[0])
        nt.links.new(ma.outputs[0], em.inputs["Color"])
    return m


# ---------------------------------------------------------------- leaf clumps (high poly, rendered to the atlas)

def leaf_poly(bm, p, n, up, L, W, col_layer, color):
    side = n.cross(up).normalized()
    up = side.cross(n).normalized()
    shape = [(0, 0), (0.35, 0.18), (0.5, 0.55), (0, 1.0), (-0.5, 0.55), (-0.35, 0.18)]
    vs = [bm.verts.new(p + side * (x * W) + up * (y * L)) for x, y in shape]
    f = bm.faces.new(vs)
    for loop in f.loops:
        loop[col_layer] = (*color, 1.0)
    return f


def tube(bm, pts, radii, sides, col_layer=None, color=None, uv_layer=None, v_of=None, cap=True, cap_out=1.5):
    """Ring per point, flat sides. v_of(i) gives the bark v of ring i; u runs 0..1 around. Returns the rings."""
    rings, prev = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev is None:
            ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
            prev = d.cross(ref).normalized()
        s1 = (prev - d * prev.dot(d)).normalized()
        prev = s1
        s2 = d.cross(s1)
        rings.append([bm.verts.new(p + (s1 * math.cos(2 * math.pi * k / sides) + s2 * math.sin(2 * math.pi * k / sides)) * radii[i])
                      for k in range(sides)])
    faces = []
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            uvs = [(k / sides, i), ((k + 1) / sides, i), ((k + 1) / sides, i + 1), (k / sides, i + 1)]
            faces.append((f, uvs))
    if cap:
        last = len(rings) - 1
        tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * cap_out)
        for k in range(sides):
            f = bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
            faces.append((f, [(k / sides, last), ((k + 1) / sides, last), ((k + 0.5) / sides, last + 0.3)]))
    for f, uvs in faces:
        for loop, (u, ri) in zip(f.loops, uvs):
            if col_layer is not None:
                loop[col_layer] = (*color, 1.0)
            if uv_layer is not None:
                lo = int(ri)
                v = v_of(min(lo, len(rings) - 1)) + (ri - lo) * 0.05
                loop[uv_layer].uv = (u, v)
    return rings


def build_clump(spec, variant, season, seed):
    """One leaf clump around the origin, inside a box of size S. Returns (object, attach point)."""
    rng = random.Random(seed * 101 + variant)
    S = spec["S"]
    bm = bmesh.new()
    col = bm.loops.layers.color.new("Col")
    style = spec["style"]
    bare = spec.get("bare", ()) and variant in spec.get("bare", ())
    A = Vector((0, 0, spec["attach"] * S))
    strands = []
    n_str = spec["strands"] * (2 if bare else 1)
    for s in range(n_str):
        az = rng.uniform(0, 2 * math.pi)
        if style == "hang":
            out = Vector((math.cos(az), math.sin(az), 0)) * rng.uniform(0.15, 0.45) * S
            pts = [A + Vector((rng.uniform(-.2, .2), rng.uniform(-.2, .2), 0)) * S * 0.3]
            for t in np.linspace(0.1, 1, 9):
                pts.append(pts[0] + out * min(1, t * 2.5) + Vector((0, 0, -(t ** 1.3) * rng.uniform(0.7, 0.92) * S)))
        else:
            el = {"round": rng.uniform(0.0, 1.1), "droop": rng.uniform(-0.1, 0.9), "column": rng.uniform(0.9, 1.4)}[style]
            d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).normalized()
            L = rng.uniform(0.35, 0.55) * S
            pts = [A]
            p, dd = A.copy(), d.copy()
            for t in range(8):
                droop = 0.12 * t if style == "droop" else 0.0
                dd = (dd + Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), rng.uniform(-.1, .2) - droop))).normalized()
                p = p + dd * (L / 8)
                pts.append(p.copy())
        strands.append(pts)
        # side twigs for bare clumps
        if bare:
            for j in range(3):
                i0 = rng.randrange(2, len(pts) - 2)
                d = (pts[i0 + 1] - pts[i0]).normalized()
                d = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 0.8)))).normalized()
                strands.append([pts[i0] + d * (S * 0.05 * k) for k in range(5)])
    twig = vcol(spec["twig"])
    for pts in strands:
        tube(bm, pts, [0.018 * (1 - 0.6 * i / len(pts)) * S / 3 for i in range(len(pts))], 4, col, twig, cap=False)
    if not bare:
        palette = [vcol(h) for h in (spec["summer"] if season == "summer" or spec.get("autumn") is None else spec["autumn"])]
        keep = 1.0 if season == "summer" else spec.get("autumn_keep", 1.0)
        if season == "autumn" and variant == 2:
            keep *= 0.45  # the third variant is the thin one (bare tops)
        n_leaves = spec["leaves"]
        L, W = spec["leaf"]
        sun = Vector((0.35, -0.45, 0.82)).normalized()
        zs = [p.z for pts in strands for p in pts]
        z0, z1 = min(zs), max(zs)
        for i in range(n_leaves):
            lrng = random.Random(seed * 7919 + variant * 104729 + i)  # per leaf: the autumn clump is the summer one thinned
            pts = lrng.choice(strands)
            t = lrng.uniform(0.25 if style != "hang" else 0.1, 1.0)
            fi = t * (len(pts) - 1)
            a, b = int(fi), min(int(fi) + 1, len(pts) - 1)
            p = pts[a].lerp(pts[b], fi - a)
            jitter = Vector((lrng.gauss(0, 1), lrng.gauss(0, 1), lrng.gauss(0, 1))) * (0.035 if style == "hang" else 0.07) * S
            p = p + jitter
            outward = (p - Vector((0, 0, (z0 + z1) / 2))).normalized()
            n = (outward * 0.7 + Vector((lrng.uniform(-1, 1), lrng.uniform(-1, 1), lrng.uniform(-0.3, 1))) * 0.6).normalized()
            up = (pts[b] - pts[a]).normalized() if style == "hang" else Vector((lrng.uniform(-1, 1), lrng.uniform(-1, 1), lrng.uniform(0.2, 1)))
            drop, pick, dry = lrng.random(), lrng.random(), lrng.random()
            if drop > keep:
                continue
            base = palette[int(pick * len(palette))]
            if season == "summer" and dry < 0.03:
                base = vcol("A88A40")  # a few dry leaves
            hz = (p.z - z0) / max(z1 - z0, 1e-3)
            shade = 0.8 + 0.15 * hz + 0.15 * max(0.0, n.dot(sun))
            c = [min(1.0, ch * shade * lrng.uniform(0.9, 1.1)) for ch in base]
            s = lrng.uniform(0.8, 1.2)
            leaf_poly(bm, p, n, up, L * s, W * s, col, c)
        frng = random.Random(seed + variant)
        for k in range(spec.get("fruit_n", 0)):
            lrng = frng
            pts = lrng.choice(strands)
            p = pts[-1] + Vector((lrng.gauss(0, 1), lrng.gauss(0, 1), -abs(lrng.gauss(0, 1)))) * 0.08 * S
            r = spec["fruit_r"] * S / 3 * 2.2
            fc = vcol(lrng.choice(spec["fruit"]))
            geom = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            for v in geom["verts"]:
                v.co += p
            for f in {f for v in geom["verts"] for f in v.link_faces}:
                for loop in f.loops:
                    loop[col] = (*fc, 1.0)
    me = mesh_from_bm(f"clump_{variant}", bm)
    obj = link(bpy.data.objects.new(f"clump_{variant}", me))
    # fit into the box: uniform scale down if needed, centre on the bounding box
    vs = [v.co for v in me.vertices]
    mn = Vector([min(v[i] for v in vs) for i in range(3)])
    mx = Vector([max(v[i] for v in vs) for i in range(3)])
    centre = (mn + mx) / 2
    k = min(1.0, 0.96 * S / max(mx - mn))
    for v in me.vertices:
        v.co = (v.co - centre) * k
    return obj, (A - centre) * k


def render_cell(obj, view, S, path, normal_pass):
    scn = bpy.context.scene
    cam = bpy.data.objects.get("AtlasCam") or link(bpy.data.objects.new("AtlasCam", bpy.data.cameras.new("AtlasCam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = S
    cam.data.clip_end = 100
    D = 20
    cam.location, cam.rotation_euler = {
        "front": ((0, -D, 0), (math.pi / 2, 0, 0)),
        "side": ((D, 0, 0), (math.pi / 2, 0, math.pi / 2)),
        "top": ((0, 0, D), (0, 0, 0)),
    }[view]
    scn.camera = cam
    try:
        scn.view_settings.view_transform = "Raw" if normal_pass else "Standard"
    except TypeError:
        print("VIEWS", [i.identifier for i in scn.view_settings.bl_rna.properties["view_transform"].enum_items])
        raise
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


def setup_render(res):
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.samples = 16
    scn.cycles.use_denoising = False
    scn.cycles.max_bounces = 0
    scn.render.film_transparent = True
    scn.render.resolution_x = scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGBA"
    scn.view_settings.look = "None"
    scn.view_settings.exposure = 0
    scn.view_settings.gamma = 1
    if scn.world is None:
        scn.world = bpy.data.worlds.new("World")
    scn.world.color = (0, 0, 0)


def load_px(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def save_px(arr, path):
    h, w, _ = arr.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def make_atlas(name):
    """Renders the 3 x 3 atlas (variants in columns; front, side, top in rows from the top) for summer, autumn and normals."""
    spec = ATLASES[name]
    os.makedirs(TMP, exist_ok=True)
    setup_render(CELL)
    seasons = ["summer"] + (["autumn"] if spec.get("autumn") else [])
    attach = {}
    out = {s: np.zeros((ATLAS, ATLAS, 4), np.float32) for s in seasons + ["normal"]}
    out["normal"][..., :] = (0.5, 0.5, 1.0, 1.0)
    for season in seasons:
        for v in range(3):
            obj, A = build_clump(spec, v, season, seed=stable(name))
            attach[v] = A
            for pas in ([False, True] if season == "summer" else [False]):
                obj.data.materials.clear()
                obj.data.materials.append(emission_mat("n" if pas else "c", normal=pas))
                for r, view in enumerate(["front", "side", "top"]):
                    p = os.path.join(TMP, f"{name}_{season}_{v}_{view}_{'n' if pas else 'c'}.png")
                    render_cell(obj, view, spec["S"], p, pas)
                    px = load_px(p)
                    y0 = (2 - r) * CELL  # numpy rows run bottom-up like Blender pixels
                    x0 = v * CELL
                    if pas:
                        m = px[..., 3:4]
                        cell = px[..., :3] * m + np.array([0.5, 0.5, 1.0]) * (1 - m)
                        out["normal"][y0:y0 + CELL, x0:x0 + CELL, :3] = cell
                    else:
                        m = px[..., 3] > 0.5
                        mean = px[m][:, :3].mean(axis=0) if m.any() else np.array([0.3, 0.3, 0.2])
                        cell = px.copy()
                        cell[~m, :3] = mean  # no dark fringes when the texture is filtered
                        out[season][y0:y0 + CELL, x0:x0 + CELL] = cell
            bpy.data.objects.remove(obj, do_unlink=True)
    for season in seasons:
        save_px(out[season], os.path.join(TEX, f"{name}_{season}_albedo.png"))
    save_px(out["normal"], os.path.join(TEX, f"{name}_normal.png"))
    return attach


# ---------------------------------------------------------------- bark textures (numpy, tileable)

def value_noise(h, w, cy, cx, rng):
    g = rng.random((cy, cx))
    ys = np.arange(h) * cy / h
    xs = np.arange(w) * cx / w
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cy; x1 = (x0 + 1) % cx
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(h, w, cy, cx, rng, octaves=4):
    s, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        s += value_noise(h, w, cy * 2 ** o, cx * 2 ** o, rng) * amp
        tot += amp; amp *= 0.5
    return s / tot


def normal_from_height(hgt, strength):
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(hgt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def srgb(hexstr):
    return np.array([int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def make_bark(name):
    spec = BARKS[name]
    if spec["kind"] == "existing":
        return
    rng = np.random.default_rng(stable(name))
    if spec["kind"] == "birch":
        h, w = 2048, 512  # non-tiling along the trunk: v 0 at the ground, 1 at the top
        base = fbm(h, w, 64, 8, rng, 3)
        col = np.ones((h, w, 3)) * srgb("E4E0D6") * (0.9 + 0.1 * base[..., None])
        hgt = 0.6 + 0.1 * base
        for _ in range(420):  # black horizontal lenticels, denser low on the trunk
            y, x = int(h * rng.random() ** 1.4), rng.integers(0, w)
            lw, lh = int(rng.choice([10, 20, 40, 90]) * rng.uniform(0.6, 1.4)), rng.integers(2, 8)
            ys, xs = slice(y, min(h, y + lh)), np.arange(x, x + lw) % w
            col[ys, xs] = srgb("2A2622") * rng.uniform(0.8, 1.2)
            hgt[ys, xs] = 0.3
        for _ in range(40):  # darker rough patches
            y, x = rng.integers(0, h), rng.integers(0, w)
            lw, lh = rng.integers(40, 160), rng.integers(10, 30)
            ys, xs = slice(y, min(h, y + lh)), np.arange(x, x + lw) % w
            col[ys, xs] = col[ys, xs] * 0.55 + srgb("3A342E") * 0.45
        # dark furrowed base: spikes of old bark reach up between 7 and 14 % of the trunk, white slivers stay between them
        fis = fbm(h, w, 14, 26, rng, 4)
        yy = np.arange(h)[:, None] / h
        wobble = (fbm(h, w, 40, 6, rng, 3) - 0.5) * 60  # pixels the spikes wander sideways on their way up
        xx = np.arange(w)[None] + wobble
        edge = 0.055 + 0.03 * fbm(h, w, 20, 14, rng, 3)
        spikes = 8
        for k in range(spikes):
            at, tip, half = (k + rng.uniform(-0.3, 0.3)) * w / spikes, rng.uniform(0.085, 0.145), rng.uniform(0.45, 0.8) * w / spikes
            d = np.abs((xx - at + w / 2) % w - w / 2) / half
            edge = np.maximum(edge, 0.05 + (tip - 0.05) * np.clip(1 - d, 0, 1) ** 0.8)
        sliver = (fbm(h, w, 30, 22, rng, 2) > 0.66 + 0.5 * np.clip(0.05 - yy, 0, 1) / 0.05)
        m = ((yy < edge) & ~sliver).astype(float)
        t = np.clip((fis - 0.3) * 2.2, 0, 1)[..., None]
        dark = srgb("2C2723") * (1 - t) + srgb("6B5E51") * t
        col = col * (1 - m[..., None]) + dark * m[..., None]
        hgt = hgt * (1 - m) + fis * m
        nrm = normal_from_height(hgt, 2.0)
    else:
        h = w = 1024
        if spec["kind"] == "furrowed":
            cx, cy = spec["cells"]
            ridges = fbm(h, w, cy, cx, rng, 4)
            ridges = np.clip((ridges - 0.35) * 2.2, 0, 1)
            fine = fbm(h, w, cy * 4, cx * 2, rng, 3)
            t = (ridges * 0.8 + fine * 0.2)[..., None]
            col = srgb(spec["dark"]) * (1 - t) + srgb(spec["light"]) * t
            hgt = ridges * 0.8 + fine * 0.2
            nrm = normal_from_height(hgt, 6.0)
        else:  # dead wood: pale grey grain, cracks, a few patches of old bark
            grain = fbm(h, w, 3, 60, rng, 4)
            cracks = (fbm(h, w, 2, 40, rng, 3) < 0.2).astype(float)  # thin cracks along the grain
            t = grain[..., None]
            col = srgb("8E8A82") * (1 - t) + srgb("B8B2A6") * t
            col = col * (1 - 0.5 * cracks[..., None])
            pf = fbm(h, w, 6, 4, rng, 3)
            patch = np.clip((pf - 0.72) * 12, 0, 1)[..., None]  # a few soft-edged patches of old bark
            col = col * (1 - 0.6 * patch) + srgb("6A6258") * 0.6 * patch * (0.85 + 0.3 * fine_noise(h, w, rng)[..., None])
            hgt = grain * 0.6 - cracks * 0.5 + patch[..., 0] * 0.3
            nrm = normal_from_height(hgt, 5.0)
    a = np.ones(col.shape[:2] + (1,))
    save_px(np.dstack([col, a]), os.path.join(TEX, f"{name}_bark_albedo.png"))  # row 0 is v 0 (Blender pixels run bottom-up)
    save_px(np.dstack([nrm, a]), os.path.join(TEX, f"{name}_bark_normal.png"))


def fine_noise(h, w, rng):
    return fbm(h, w, 32, 32, rng, 2)


# ---------------------------------------------------------------- materials for the game tree

def image(path, non_color=False):
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def tex_mat(name, albedo, normal, alpha_clip):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = image(albedo)
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = image(normal, True)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if alpha_clip:
        # step(0.5, alpha) * smoothstep(FADE_START, FADE_END, |true normal . view|), dithered: same as leaf_cards.gdshader
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
        nt.links.new(geo.outputs["True Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
        ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
        nt.links.new(dot.outputs["Value"], ab.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = FADE_START, FADE_END
        nt.links.new(ab.outputs[0], mr.inputs["Value"])
        rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
        nt.links.new(ti.outputs["Alpha"], rd.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        nt.links.new(rd.outputs[0], mul.inputs[0]); nt.links.new(mr.outputs["Result"], mul.inputs[1])
        nt.links.new(mul.outputs[0], bsdf.inputs["Alpha"])
        # back faces: Blender flips the shading normal; flip it back so both sides of a card light the same
        sg = nt.nodes.new("ShaderNodeMath"); sg.operation = "MULTIPLY_ADD"
        sg.inputs[1].default_value, sg.inputs[2].default_value = -2.0, 1.0
        nt.links.new(geo.outputs["Backfacing"], sg.inputs[0])
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "SCALE"
        nt.links.new(nm.outputs["Normal"], fl.inputs[0]); nt.links.new(sg.outputs[0], fl.inputs["Scale"])
        nt.links.new(fl.outputs[0], bsdf.inputs["Normal"])
        m.use_backface_culling = False
    else:
        m.use_backface_culling = True
    m.surface_render_method = "DITHERED"
    return m


def palette_mat(name, hexstr):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(hexstr), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    return m


# ---------------------------------------------------------------- skeleton

class Branch:
    def __init__(self, pts, radii, depth):
        self.pts, self.radii, self.depth = pts, radii, depth


def interp(pts, t):
    fi = t * (len(pts) - 1)
    a = int(fi); b = min(a + 1, len(pts) - 1)
    return pts[a].lerp(pts[b], fi - a), (pts[b] - pts[a]).normalized() if b != a else (pts[a] - pts[a - 1]).normalized()


def rotate_out(d, angle, az):
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    s1 = d.cross(ref).normalized()
    s2 = d.cross(s1)
    perp = s1 * math.cos(az) + s2 * math.sin(az)
    return (d * math.cos(angle) + perp * math.sin(angle)).normalized()


def grow(p0, d, L, r0, r1, depth, up, rng, wiggle=0.12, droop=0.0, segs=None):
    segs = segs or max(3, min(8, int(L / 0.8) + 2))
    pts, rad = [p0.copy()], [r0]
    p = p0.copy()
    for i in range(1, segs + 1):
        t = i / segs
        d = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * wiggle
             + Vector((0, 0, up - droop * t))).normalized()
        p = p + d * (L / segs)
        pts.append(p.copy())
        rad.append(r0 + (r1 - r0) * t)
    return Branch(pts, rad, depth)


def crown_shape(shape, t):
    return {"oval": math.sin(math.pi * min(1, t * 0.9 + 0.08)) ** 0.7, "column": 0.65 + 0.35 * math.sin(math.pi * t),
            "pyramid": max(0.2, (1 - t) ** 0.8), "round": 1.0}[shape]


def skeleton(tree):
    rng = random.Random(tree["seed"])
    branches = []
    for tr in tree["trunks"]:
        base = Vector((0, 0, tr.get("base", 0)))
        d = Vector((tr["lean"][0], tr["lean"][1], 1)).normalized()
        tip = tr.get("tip_r", tr["r"] * (0.12 if tree["mode"] == "along" else 0.75))  # tip_r: a snapped trunk stays thick
        trunk = grow(base, d, tr["h"], tr["r"], tip, 0, 0.0, rng, wiggle=0.03,
                     segs=8 if tree["mode"] == "along" else 3)
        if tr.get("flare", 1.0) > 1.0:  # root flare: a wide foot, back to the trunk within the first ~0.6 m
            f = tr["flare"]
            up = min(0.6, tr["h"] * 0.08)
            trunk.pts.insert(1, trunk.pts[0] + d * up)
            trunk.radii.insert(1, tr["r"] * (1 + (f - 1) * 0.25))
            trunk.radii[0] = tr["r"] * f
        if tree.get("stump"):
            st = tree["stump"]
            branches.append(Branch([Vector((0, 0, 0)), Vector((0, 0, st["h"]))], [st["r"], st["r"] * 0.9], 0))
        branches.append(trunk)
        n = tree["limbs"]
        for k in range(n):
            if tree["mode"] == "along":
                t = tree["crown_base"] + (0.97 - tree["crown_base"]) * (k + rng.uniform(0, 0.8)) / n
            else:
                t = rng.uniform(0.9, 1.0)
            p, pd = interp(trunk.pts, t)
            az = k * 2.39996 + rng.uniform(-0.3, 0.3)
            ang = math.radians(tree["limb_angle"] + rng.uniform(-8, 8))
            ld = rotate_out(pd, ang, az)
            tt = (t - tree.get("crown_base", 0)) / max(1e-3, 1 - tree.get("crown_base", 0))
            L = tree["limb_len"] * crown_shape(tree["shape"], tt) * rng.uniform(0.8, 1.15)
            ri = trunk.radii[0] + (trunk.radii[-1] - trunk.radii[0]) * t
            limb = grow(p, ld, L, ri * tree.get("limb_r", 0.45 if tree["mode"] == "along" else 0.7), 0.025, 1, tree["limb_up"], rng,
                        wiggle=tree.get("limb_wiggle", 0.15), droop=tree.get("twig_droop", 0) * 2,
                        segs=tree.get("limb_segs", max(3, min(5, round(L / 1.5) + 2))))
            branches.append(limb)
            for j in range(tree["twigs"]):
                tj = rng.uniform(0.35, 1.0)
                q, qd = interp(limb.pts, tj)
                td = rotate_out(qd, math.radians(rng.uniform(25, 55)), rng.uniform(0, 2 * math.pi))
                rq = limb.radii[0] + (limb.radii[-1] - limb.radii[0]) * tj
                branches.append(grow(q, td, tree["twig_len"] * rng.uniform(0.6, 1.1), max(0.03, rq * 0.55), 0.012, 2, 0.04, rng, wiggle=tree.get("twig_wiggle", 0.25), segs=tree.get("twig_segs", 3),
                                     droop=tree["twig_droop"] * 8))
    return branches


# ---------------------------------------------------------------- the game tree

def bark_material(tree):
    b = tree["bark"]
    return tex_mat(f"{b}_bark", os.path.join(TEX, f"{b}_bark_albedo.png"), os.path.join(TEX, f"{b}_bark_normal.png"), False)


def build_trunk(tree, branches, name, lod=0):
    """LOD 0: trunk 7 sides, limbs 6, twigs 5 (snags only); LOD 1: trunk 6, limbs 4 with half the rings, no twigs;
    LOD 2: the trunk alone, 5 sides."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    birch = tree["bark"] == "birch"
    tile = BARKS[tree["bark"]].get("tile", 2.0)
    top = max(p.z for b in branches for p in b.pts)
    for b in branches:
        if b.depth == 2 and not tree.get("mesh_twigs"):
            continue
        if b.depth == 2 and (b.radii[0] < 0.012 or lod > 0):
            continue
        if b.depth > 0 and lod > 1:
            continue
        sides = {0: 7, 1: 6, 2: 4}[b.depth] - min(lod, 2 if b.depth == 0 else 1)
        lens = [0.0]
        for i in range(1, len(b.pts)):
            lens.append(lens[-1] + (b.pts[i] - b.pts[i - 1]).length)
        if birch:
            if b.depth == 0:
                v_of = lambda i, lens=lens, b=b: b.pts[i].z / max(top, 1)
            else:
                v_of = lambda i, lens=lens: 0.3 + 0.6 * lens[i] / max(lens[-1], 1e-3)
        else:
            v_of = lambda i, lens=lens: lens[i] / tile
        pts, radii = list(b.pts), list(b.radii)
        if lod > 0 and b.depth > 0 and len(pts) > 3:  # LOD 1 limbs: every other ring, 4 sides
            keep = list(range(0, len(pts) - 1, 2)) + [len(pts) - 1]
            pts, radii = [pts[i] for i in keep], [radii[i] for i in keep]
            v_all = v_of
            v_of = lambda i, keep=keep, v_all=v_all: v_all(keep[i])
            sides = 4
        broken = b.depth == 0 and any(t.get("broken") for t in tree["trunks"])
        rings = tube(bm, pts, radii, sides, uv_layer=uv, v_of=v_of, cap=not broken)
        if broken:
            hollow_top(bm, uv, rings[-1], pts, radii[-1], v_of(len(pts) - 1), random.Random(tree["seed"]))
    # broken top for snags: jagged ring
    me = mesh_from_bm(f"Trunk.{name}", bm)
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(f"Trunk.{name}", me)
    me.materials.append(bark_material(tree))
    if any(t.get("broken") for t in tree["trunks"]):
        me.materials.append(tex_mat("inner_wood", os.path.join(TEX, "inner_wood_albedo.png"),
                                    os.path.join(TEX, "inner_wood_normal.png"), False))
    return obj


def hollow_top(bm, uv, top, pts, r, v0, rng, wall=0.14, depth=1.4):
    """Snapped trunk top: jagged splinters, a rim of wall thickness, a hollow going down inside."""
    d = (pts[-1] - pts[-2]).normalized()
    c = pts[-1]
    for v in top:
        v.co += d * rng.choice((-1, 1)) * rng.uniform(0.2, 0.7)  # splinters up and down
    inner = []
    for v in top:
        off = v.co - c
        rad = (off - d * off.dot(d)).normalized()
        inner.append(bm.verts.new(v.co - rad * min(wall, r * 0.4) - d * 0.05))
    bottom = [bm.verts.new(v.co - d * depth) for v in inner]
    floor = bm.verts.new(c - d * depth)
    n = len(top)
    # inner wood UV: v 1 at the outer rim edge, 0.9 at the inner rim edge, down the wall to 0.15, floor 0.1..0
    vmap = {**{v: 1.0 for v in top}, **{v: 0.9 for v in inner}, **{v: 0.15 for v in bottom}, floor: 0.0}
    for k in range(n):
        k2 = (k + 1) % n
        rim = bm.faces.new((top[k], top[k2], inner[k2], inner[k]))
        wall_f = bm.faces.new((inner[k], inner[k2], bottom[k2], bottom[k]))
        flo = bm.faces.new((bottom[k], bottom[k2], floor))
        for f, want in ((rim, d), (flo, d)):
            f.normal_update()
            if f.normal.dot(want) < 0:
                f.normal_flip()
        wall_f.normal_update()
        if wall_f.normal.dot(wall_f.calc_center_median() - c) > 0:  # faces the hollow
            wall_f.normal_flip()
        first = {top[k], inner[k], bottom[k]}
        for f in (rim, wall_f, flo):
            f.material_index = 1  # inner wood
            for loop in f.loops:
                u = k / n if loop.vert in first else (k + 0.5) / n if loop.vert is floor else (k + 1) / n
                loop[uv].uv = (u * 2, vmap[loop.vert])


def make_inner_wood():
    """Inside of a snapped trunk: pale fresh wood at the rim, darker and rotten down the hollow (v 1 top, 0 bottom)."""
    rng = np.random.default_rng(stable("inner_wood"))
    h = w = 512
    grain = fbm(h, w, 3, 48, rng, 4)  # streaks along v
    v = np.linspace(0, 1, h)[:, None, None]  # row 0 is v 0
    deep, mid, rim = srgb("3E3024"), srgb("8E7252"), srgb("CDB48C")
    col = np.where(v > 0.88, rim, mid * np.clip((v - 0.1) / 0.78, 0, 1) + deep * (1 - np.clip((v - 0.1) / 0.78, 0, 1)))
    col = col * (0.8 + 0.35 * grain[..., None])
    rings = 0.5 + 0.5 * np.sin(np.linspace(0, 1, w)[None, :] * 0 + v[..., 0] * 260)  # end-grain bands on the rim
    col = col * np.where(v > 0.88, 0.9 + 0.1 * rings[..., None], 1.0)
    hgt = grain * 0.7 + 0.3 * fine_noise(h, w, rng)
    a = np.ones((h, w, 1))
    save_px(np.dstack([col, a]), os.path.join(TEX, "inner_wood_albedo.png"))
    save_px(np.dstack([normal_from_height(hgt, 4.0), a]), os.path.join(TEX, "inner_wood_normal.png"))


def clump_points(tree, branches, rng):
    cand = []
    for b in branches:
        if b.depth < 1:
            continue
        for t in np.linspace(0.4 if b.depth == 1 else 0.3, 1.0, 5 if b.depth == 1 else 4):
            cand.append(interp(b.pts, t)[0])
    rng.shuffle(cand)
    chosen = []
    gap = tree["clump_gap"]
    for p in cand:
        if all((p - q).length > gap for q in chosen):
            chosen.append(p)
        if len(chosen) >= tree["clumps"]:
            break
    return chosen


def build_canopy(tree, branches, attach, name, mat, lod=0, wind_top=1.0):
    spec = ATLASES[tree["atlas"]]
    share, grow_by, base_planes, extra_planes = LOD_CANOPY[lod]
    S = spec["S"] * grow_by  # fewer, bigger clumps keep the crown's outline
    rng = random.Random(tree["seed"] + 5)
    S *= tree.get("clump_scale", 1.0)
    n = min(tree["clumps"], tree.get("clumps_max", 10 ** 6))
    thinned = dict(tree, clumps=max(1, round(n * share)), clump_gap=tree["clump_gap"] / math.sqrt(share))
    pts = clump_points(thinned, branches, rng)
    centre = sum(pts, Vector()) / len(pts)
    top = max(p.z for p in pts)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    wind = bm.loops.layers.uv.new("Wind")
    cn = []  # one custom normal per vertex, in creation order
    inset = 2 / ATLAS
    for p in pts:
        v = rng.randrange(3)
        if tree.get("top_variant") is not None and p.z > top * 0.8:
            v = tree["top_variant"]
        if tree.get("leafy_side") is not None:
            v = 0 if (p - centre).dot(tree["leafy_side"]) > 0 else rng.choice((1, 2))
        if tree.get("leafy_frac") is not None:
            v = 0 if rng.random() < tree["leafy_frac"] else rng.choice((1, 2))
        if v in spec.get("bare", ()):
            continue  # bare part of a dying crown: the mesh limbs and twigs show it (bare twig cards read as brushes)
        yaw = rng.uniform(0, 2 * math.pi)
        R = Matrix.Rotation(yaw, 3, "Z")
        c = p - R @ attach[v] * grow_by * tree.get("clump_scale", 1.0)
        h = S / 2
        planes = {
            "front": [(-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h)],
            "side": [(0, -h, -h), (0, h, -h), (0, h, h), (0, -h, h)],
            "top": [(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)],
        }
        # clump normals point away from the clump centre, nudged out of the crown: on a card with only its four
        # corners, pure radial normals cancel to zero at the card centre (opposite corners point opposite ways)
        wind_uv = (rng.random(), min(1.0, max(0.0, p.z / wind_top)))
        out = (c - centre) * Vector((1, 1, 0.7))
        out = (out.normalized() * 0.75 + Vector((0, 0, 0.25))).normalized() * (CLUMP_NORMAL_BIAS * h)
        cards = []
        for r, view in enumerate(["front", "side", "top"][:base_planes]):
            axis = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            cards.append((r, R @ Matrix.Rotation(math.radians(rng.uniform(0, BASE_JITTER)), 3, axis), planes[view]))
        for _ in range(tree.get("extra_planes", extra_planes) if lod == 0 else extra_planes):
            Rx = (Matrix.Rotation(rng.uniform(0, 2 * math.pi), 3, "Z")
                  @ Matrix.Rotation(math.radians(rng.uniform(-EXTRA_TILT, EXTRA_TILT)), 3, "X"))
            cards.append((rng.choice((0, 1)), R @ Rx, planes["front"]))
        for r, Rc, quad in cards:
            vs = [bm.verts.new(c + Rc @ Vector(q)) for q in quad]
            cn += [((vv.co - c) + out).normalized() for vv in vs]
            f = bm.faces.new(vs)
            u0, u1 = v * CELL / ATLAS + inset, (v + 1) * CELL / ATLAS - inset
            v0, v1 = (2 - r) * CELL / ATLAS + inset, (3 - r) * CELL / ATLAS - inset
            for loop, (uu, vv) in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv].uv = (uu, vv)
                loop[wind].uv = wind_uv
            # front face looks out of the crown: renderers flip the normal on back faces, which would turn the
            # outward crown normal inward and darken the card
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - centre) < 0:
                f.normal_flip()
    me = mesh_from_bm(f"Canopy.{name}", bm)
    me.normals_split_custom_set_from_vertices(cn)  # the leaf shader takes the card face from screen derivatives
    me.materials.append(mat)
    return bpy.data.objects.new(f"Canopy.{name}", me)


def build_extras(tree, branches, name):
    """Water shoots, broken limbs, bracket fungi: small extra meshes on the bark or palette materials."""
    rng = random.Random(tree["seed"] + 9)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    made = False
    limbs = [b for b in branches if b.depth == 1]
    for _ in range(tree.get("water_shoots", 0)):
        b = rng.choice(limbs)
        p, _ = interp(b.pts, rng.uniform(0.3, 0.8))
        L = rng.uniform(0.9, 1.6)
        d = Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1)).normalized()
        tube(bm, [p, p + d * L * 0.5, p + d * L], [0.025, 0.018, 0.01], 5, uv_layer=uv, v_of=lambda i: i * 0.3)
        made = True
    if tree.get("broken_limb"):
        trunk = branches[0]
        p, pd = interp(trunk.pts, 0.33)
        out = Vector((0.9, -0.3, 0)).normalized()
        a = p + out * 1.0 + Vector((0, 0, 0.3))
        tube(bm, [p, a, a + Vector((0.2, -0.05, -0.9)), a + Vector((0.3, -0.1, -1.8))], [0.07, 0.05, 0.035, 0.02], 5,
             uv_layer=uv, v_of=lambda i: i * 0.4)
        made = True
    sl = tree.get("single_leaves")
    if sl:  # last leaves on a dying tree: single leaves at twig tips, palette colours, no wind
        lb = bmesh.new()
        col = lb.loops.layers.color.new("Col")
        tips = [b.pts[-1] for b in branches if b.depth == 2]
        rng.shuffle(tips)
        for k, q in enumerate(tips[:sl["n"]]):
            nrm = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.6))).normalized()
            up = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), -0.6)).normalized()  # hanging off the twig
            leaf_poly(lb, q, nrm, up, sl["size"], sl["size"] * 0.6, col, vcol(sl["colors"][k % len(sl["colors"])]))
        me = mesh_from_bm(f"Leaves.{name}", lb)
        me.materials.append(palette_mat("dying_leaf", sl["colors"][0]))
        extra_leaves = bpy.data.objects.new(f"Leaves.{name}", me)
    else:
        extra_leaves = None
    obj = None
    if made:
        me = mesh_from_bm(f"Extras.{name}", bm)
        me.materials.append(bark_material(tree))
        obj = bpy.data.objects.new(f"Extras.{name}", me)
    else:
        bm.free()
    if tree.get("fungi"):
        fb = bmesh.new()
        trunk = branches[0]
        for k in range(tree["fungi"]):
            t = rng.uniform(0.3, 0.4) if k % 2 else rng.uniform(0.42, 0.52)  # two groups
            p, _ = interp(trunk.pts, t)
            fi = t * (len(trunk.radii) - 1)
            i0 = int(fi)
            r = trunk.radii[i0] + (trunk.radii[min(i0 + 1, len(trunk.radii) - 1)] - trunk.radii[i0]) * (fi - i0)
            az = rng.uniform(-0.4, 0.4) + (0 if k % 2 else -1.57)  # one group to the side (+X), one to the front (-Y)
            out = Vector((math.cos(az), math.sin(az), 0))
            side = Vector((-out.y, out.x, 0))
            fr = rng.uniform(0.28, 0.42)  # shelf radius
            geom = bmesh.ops.create_cone(fb, cap_ends=True, segments=8, radius1=fr, radius2=fr * 0.6, depth=0.09)
            for vv in geom["verts"]:  # squashed along the trunk surface, its back half inside the trunk
                lx, ly, lz = vv.co
                vv.co = p + out * (r + fr * 0.3 + lx * 0.75) + side * ly + Vector((0, 0, lz))
        me = mesh_from_bm(f"Fungi.{name}", fb)
        me.materials.append(palette_mat("fungus", "9A7448"))
        fo = bpy.data.objects.new(f"Fungi.{name}", me)
        return [o for o in (obj, fo, extra_leaves) if o]
    return [o for o in (obj, extra_leaves) if o]


def build_collision(tree, branches, name):
    bm = bmesh.new()
    r = max(t["r"] for t in tree["trunks"]) * 1.1
    if tree.get("stump") or len(tree["trunks"]) > 1:
        r = max(r, 0.3)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r * 0.9, depth=3.0)
    for v in bm.verts:
        v.co.z += 1.5
    me = mesh_from_bm(f"{name}_col-convcolonly", bm)
    obj = bpy.data.objects.new(f"{name}_col-convcolonly", me)
    obj.display_type = "WIRE"  # Godot turns it into collision only; in Blender it should not hide the trunk
    return obj


def join(objs, name, coll):
    """One mesh per LOD (Terrain3D takes one mesh per LOD, found by its LOD# suffix); materials become surfaces."""
    for o in objs:
        link(o, coll)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = objs[0]
    o.name = o.data.name = name
    return o


def bake_material(src, mode):
    """Unlit stand-in of a tree material for the impostor render: its albedo, or its normal (camera space, +Z toward
    the camera, back faces un-flipped as in leaf_cards.gdshader), cut out by its alpha like the game."""
    m = bpy.data.materials.new(f"{src.name}_{mode}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    imgs = [n for n in src.node_tree.nodes if n.type == "TEX_IMAGE"]
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    if not imgs:  # flat colour (fungi): its colour, or a flat normal
        col = src.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        em.inputs["Color"].default_value = col if mode == "albedo" else (0.5, 0.5, 1.0, 1.0)
        return m
    alb = next(n.image for n in imgs if n.image.colorspace_settings.name != "Non-Color")
    nrm = next(n.image for n in imgs if n.image.colorspace_settings.name == "Non-Color")
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = alb
    if mode == "albedo":
        nt.links.new(ta.outputs["Color"], em.inputs["Color"])
    else:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nrm
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sg = nt.nodes.new("ShaderNodeMath"); sg.operation = "MULTIPLY_ADD"
        sg.inputs[1].default_value, sg.inputs[2].default_value = -2.0, 1.0
        nt.links.new(geo.outputs["Backfacing"], sg.inputs[0])
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "SCALE"
        nt.links.new(nm.outputs["Normal"], fl.inputs[0]); nt.links.new(sg.outputs[0], fl.inputs["Scale"])
        vt = nt.nodes.new("ShaderNodeVectorTransform")
        vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
        nt.links.new(fl.outputs[0], vt.inputs[0])
        zf = nt.nodes.new("ShaderNodeVectorMath"); zf.operation = "MULTIPLY"
        zf.inputs[1].default_value = (1.0, 1.0, -1.0)
        nt.links.new(vt.outputs[0], zf.inputs[0])
        enc = nt.nodes.new("ShaderNodeVectorMath"); enc.operation = "MULTIPLY_ADD"
        enc.inputs[1].default_value = (0.5, 0.5, 0.5); enc.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(zf.outputs[0], enc.inputs[0])
        nt.links.new(enc.outputs[0], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
    nt.links.new(ta.outputs["Alpha"], rd.inputs[0])
    if src.use_backface_culling:  # bark: opaque
        rd.inputs[0].default_value = 1.0
        nt.links.remove(rd.inputs[0].links[0])
    nt.links.new(rd.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def build_impostor(lod0, name, coll, wind_top=1.0):
    """LOD 3: the LOD 0 tree rendered unlit from the front and the side onto two crossed quads standing on the trunk."""
    xs = [abs((lod0.matrix_world @ v.co).x) for v in lod0.data.vertices]
    ys = [abs((lod0.matrix_world @ v.co).y) for v in lod0.data.vertices]
    top = max((lod0.matrix_world @ v.co).z for v in lod0.data.vertices)
    L = 1.02 * max(top, 2 * max(xs), 2 * max(ys))  # square views; the quads run from the ground up
    scn = bpy.context.scene
    setup_render(IMPOSTOR_RES)
    scn.cycles.transparent_max_bounces = 128
    hidden = [o for o in scn.objects if o is not lod0 and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    originals = list(lod0.data.materials)
    out = {k: np.zeros((IMPOSTOR_RES, 2 * IMPOSTOR_RES, 4), np.float32) for k in ("albedo", "normal")}
    cam = bpy.data.objects.get("AtlasCam") or link(bpy.data.objects.new("AtlasCam", bpy.data.cameras.new("AtlasCam")))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", L, 200
    scn.camera = cam
    for mode in ("albedo", "normal"):
        for i, m in enumerate(originals):
            lod0.data.materials[i] = bake_material(m, mode)
        scn.view_settings.view_transform = "Raw" if mode == "normal" else "Standard"
        for k, (loc, rot) in enumerate([((0, -60, L / 2), (math.pi / 2, 0, 0)), ((60, 0, L / 2), (math.pi / 2, 0, math.pi / 2))]):
            cam.location, cam.rotation_euler = loc, rot
            path = os.path.join(TMP, f"{name}_impostor_{mode}_{k}.png")
            scn.render.filepath = path
            bpy.ops.render.render(write_still=True)
            px = load_px(path)
            m_ = px[..., 3:4] > 0.5
            if mode == "normal":
                px[..., :3] = np.where(m_, px[..., :3], (0.5, 0.5, 1.0))
            else:
                mean = px[m_[..., 0]][:, :3].mean(axis=0)
                px[..., :3] = np.where(m_, px[..., :3], mean)  # no dark fringes when filtered
            px[..., 3] = m_[..., 0] if mode == "albedo" else 1.0
            out[mode][:, k * IMPOSTOR_RES:(k + 1) * IMPOSTOR_RES] = px
    for i, m in enumerate(originals):
        lod0.data.materials[i] = m
    for o in hidden:
        o.hide_render = False
    paths = {k: os.path.join(TEX, f"{name}_impostor_{k}.png") for k in out}
    for k in out:
        save_px(out[k], paths[k])
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    wind = bm.loops.layers.uv.new("Wind")
    h, e = L / 2, 2 / (2 * IMPOSTOR_RES)
    cn = []
    for k, quad in enumerate([[(-h, 0, 0), (h, 0, 0), (h, 0, L), (-h, 0, L)], [(0, -h, 0), (0, h, 0), (0, h, L), (0, -h, L)]]):
        vs = [bm.verts.new(q) for q in quad]
        f = bm.faces.new(vs)
        for loop, (uu, vv) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop[uv].uv = ((k + uu) / 2 + (e if uu == 0 else -e), vv)
            loop[wind].uv = (0.5, min(1.0, loop.vert.co.z / wind_top))  # sways with the crown; u 0 + top would read as "no data"
        # mostly up, a little outward: the quads stand on the tree's axis, so there is no "out of the clump" here
        cn += [(Vector((q[0], q[1], 0)) / h * 0.5 + Vector((0, 0, 1))).normalized() for q in quad]
    me = mesh_from_bm(f"{name}_LOD3", bm)
    me.normals_split_custom_set_from_vertices(cn)
    me.materials.append(tex_mat(f"{name}_impostor", paths["albedo"], paths["normal"], True))
    write_godot_material(f"{name}_impostor", f"{name}_impostor_albedo.png", f"{name}_impostor_normal.png")
    return link(bpy.data.objects.new(f"{name}_LOD3", me), coll)


def build_tree(tid, season, attach, coll):
    """Empty <name> with <name>_LOD0..LOD3 (one mesh each) and <name>_col-convcolonly. Returns (root, tris per LOD)."""
    tree = TREES[tid]
    name = tid if season == "summer" else f"{tid}_autumn"
    root = link(bpy.data.objects.new(name, None), coll)
    mat = None
    if tree["atlas"]:
        a = tree["atlas"]
        s = season if ATLASES[a].get("autumn") else "summer"
        mat = tex_mat(f"{a}_{s}", os.path.join(TEX, f"{a}_{s}_albedo.png"), os.path.join(TEX, f"{a}_normal.png"), True)
    if "limb_arc" in tree:
        import tree_cards
        card_tree = tree_cards.CardTree(tree)
        branches, wind_top = card_tree.all, card_tree.top + tree_cards.CROWN_OVER
        lods = card_tree.build_lods(name, mat, coll)
    else:
        branches = skeleton(tree)
        wind_top = max(p.z for b in branches for p in b.pts) + (ATLASES[tree["atlas"]]["S"] / 2 if tree["atlas"] else 0)
        lods = []
        for lod in range(3):
            parts = [build_trunk(tree, branches, name, lod)]
            if mat:
                parts.append(build_canopy(tree, branches, attach, name, mat, lod, wind_top))
            if lod < 2:
                parts += build_extras(tree, branches, name)
            lods.append(join(parts, f"{name}_LOD{lod}", coll))
    lods.append(build_impostor(lods[0], name, coll, wind_top))
    col = link(build_collision(tree, branches, name), coll)
    for o in lods + [col]:
        o.parent = root
    tris = [sum(len(f.vertices) - 2 for f in o.data.polygons) for o in lods]
    return root, tris


def export(root, path):
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for c in root.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                              export_image_format="AUTO", export_keep_originals=True)  # textures stay external, as the beech


GODOT_MAT = """[gd_resource type="ShaderMaterial" load_steps=4 format=3]

[ext_resource type="Shader" path="res://assets/shaders/leaf_cards.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/vegetation/{albedo}" id="2"]
[ext_resource type="Texture2D" path="res://assets/textures/vegetation/{normal}" id="3"]

[resource]
shader = ExtResource("1")
shader_parameter/albedo_tex = ExtResource("2")
shader_parameter/normal_tex = ExtResource("3")
"""


def write_godot_material(mat_name, albedo, normal):
    d = os.path.join(ROOT, "assets", "materials", "vegetation")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"{mat_name}.tres"), "w", newline="\n") as f:
        f.write(GODOT_MAT.format(albedo=albedo, normal=normal))


def write_godot_materials(atlas):
    """assets/materials/vegetation/<atlas>_<season>.tres on leaf_cards.gdshader, like the beech and oak ones."""
    d = os.path.join(ROOT, "assets", "materials", "vegetation")
    os.makedirs(d, exist_ok=True)
    for season in ["summer"] + (["autumn"] if ATLASES[atlas].get("autumn") else []):
        with open(os.path.join(d, f"{atlas}_{season}.tres"), "w", newline="\n") as f:
            f.write(GODOT_MAT.format(albedo=f"{atlas}_{season}_albedo.png", normal=f"{atlas}_normal.png"))


def view_renders(lod0, name):
    """Front, side and top of LOD 0, same scale, transparent background: for the comparison with the reference
    sheet (tools/compare_trees.py lays them out)."""
    scn = bpy.context.scene
    preview_light()
    scn.render.film_transparent = True
    scn.render.resolution_x = scn.render.resolution_y = 700
    hidden = [o for o in scn.objects if o.type == "MESH" and o is not lod0 and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    vs = [lod0.matrix_world @ v.co for v in lod0.data.vertices]
    top = max(v.z for v in vs)
    reach = max(max(abs(v.x), abs(v.y)) for v in vs)
    L = 1.05 * max(top, 2 * reach)
    cam = bpy.data.objects.get("PreviewCam") or link(bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", L, 300
    scn.camera = cam
    for view, loc, rot in [("front", (0, -100, L / 2), (math.pi / 2, 0, 0)),
                           ("side", (100, 0, L / 2), (math.pi / 2, 0, math.pi / 2)),
                           ("top", (0, 0, 100), (0, 0, 0))]:
        cam.location, cam.rotation_euler = loc, rot
        scn.render.filepath = os.path.join(TMP, f"{name}_view_{view}.png")
        bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    with open(os.path.join(TMP, f"{name}_view_scale.txt"), "w") as f:
        f.write(f"{L:.3f} {top:.3f}\n")  # metres across each view, tree height


def preview_light():
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.samples = 48
    scn.cycles.max_bounces = 4
    scn.cycles.transparent_max_bounces = 128  # stacked leaf cards go black past the default 8
    scn.view_settings.view_transform = "Standard"
    w = scn.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.6, 0.6, 0.57, 1)  # sky light standing in for Godot's ambient
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.get("PreviewSun") or link(bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN")))
    sun.data.energy = 5.0
    sun.data.angle = 0.25  # soft shadows; card edges otherwise print hard lines
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))


def preview(columns, path):
    """Renders lists of objects side by side (each list moved together), collision meshes left out."""
    scn = bpy.context.scene
    preview_light()
    scn.render.film_transparent = False
    scn.render.resolution_x, scn.render.resolution_y = 700 * len(columns), 1000
    shown = {o for col in columns for o in col}
    hidden = [o for o in scn.objects if o.type == "MESH" and o not in shown and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    gap = 18
    hmax = 0
    for i, col in enumerate(columns):
        for o in col:
            o.location.x += i * gap
            hmax = max(hmax, max(v.co.z for v in o.data.vertices))
    cam = bpy.data.objects.get("PreviewCam") or link(bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(gap * len(columns), hmax * 1.1 * 0.7 * len(columns))  # width; image is 0.7 * n wide per height
    cam.location = ((len(columns) - 1) * gap / 2, -60, hmax * 0.5)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scn.camera = cam
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for i, col in enumerate(columns):
        for o in col:
            o.location.x -= i * gap
    for o in hidden:
        o.hide_render = False


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = [a for a in argv if not a.startswith("--")]
    if not ids or ids == ["all"]:
        ids = list(TREES)
    no_atlas = "--no-atlas" in argv
    os.makedirs(TEX, exist_ok=True); os.makedirs(SRC, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    clear_scene()
    attach_cache = {}
    for b in sorted({TREES[t]["bark"] for t in ids}):
        make_bark(b)
    if any(tr.get("broken") for t in ids for tr in TREES[t]["trunks"]):
        make_inner_wood()
    for a in sorted({TREES[t]["atlas"] for t in ids if TREES[t]["atlas"]}):
        have = no_atlas and os.path.exists(os.path.join(TEX, f"{a}_summer_albedo.png"))
        if ATLASES[a]["style"] == "branch":
            if not have:
                import tree_cards
                tree_cards.make_branch_atlas(a)
        elif have:
            attach_cache[a] = {v: atlas_attach(a, v) for v in range(3)}
        else:
            attach_cache[a] = make_atlas(a)
        write_godot_materials(a)
    for fam in sorted({TREES[t]["family"] for t in ids}):
        clear_scene()
        coll = bpy.data.collections.new("Game"); bpy.context.scene.collection.children.link(coll)
        roots = []
        for tid in [t for t in ids if TREES[t]["family"] == fam]:
            tree = TREES[tid]
            att = attach_cache.get(tree["atlas"], {0: Vector(), 1: Vector(), 2: Vector()})
            for season in (["summer", "autumn"] if tree["autumn"] else ["summer"]):
                root, tris = build_tree(tid, season, att, coll)
                export(root, os.path.join(OUT, f"{root.name}.glb"))
                print(f"TREE {root.name}: LOD0-3 {tris} tris")
                roots.append(root)
        if "--no-preview" not in argv:
            lod = lambda r, i: [c for c in r.children if c.name.endswith(f"_LOD{i}")]
            preview([lod(r, 0) for r in roots], os.path.join(SRC, f"{fam}_contact_sheet.png"))
            for r in roots:
                preview([lod(r, i) for i in range(4)], os.path.join(SRC, f"{r.name}_lods.png"))
                view_renders(lod(r, 0)[0], r.name)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, f"{fam}.blend"))


def atlas_attach(a, v):
    """The attach point of a clump variant without rendering (same geometry as make_atlas)."""
    obj, A = build_clump(ATLASES[a], v, "summer", seed=stable(a))
    bpy.data.objects.remove(obj, do_unlink=True)
    return A


if __name__ == "__main__":
    main()
