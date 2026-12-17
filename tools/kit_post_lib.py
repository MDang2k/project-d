"""Shared helpers of build_kit_post.py (the kiosk and the command post of the Border Strip kit).

State: S holds the visual parts in three groups ("body", "front" = front wall + its fittings, "roof" = roof, awning, roof gear) and the
collision boxes. Groups are kept apart until the review renders are done (plan = roof hidden, inside = roof + front hidden), then joined
into ONE visual mesh. All coordinates are absolute: origin = min-X, min-Y corner of the footprint at floor level, +Y = front.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import kit_decals as DC  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin as lofts  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "kit")
S = {"body": [], "front": [], "roof": [], "cols": []}
SPECIAL = {}                      # skin name -> fn(rng) -> (rgb 0..255, height); drawn here instead of by prop_textures
GLASS, BLACK = (14, 1), (15, 0)


def reset():
    for k in S:
        S[k] = []


# ---------------------------------------------------------------- parts

def colbox(name, lo, hi):
    lo, hi = Vector(lo), Vector(hi)
    if min(hi - lo) > 1e-4:
        S["cols"].append(C.block_col(name, (lo + hi) / 2, hi - lo))


def box(name, lo, hi, cell, grp="body", col=False):
    """Axis-aligned box from corner lo to corner hi."""
    lo, hi = Vector(lo), Vector(hi)
    if min(hi - lo) <= 1e-4:
        return None
    o = C.block(name, (lo + hi) / 2, hi - lo, cell)
    S[grp].append(o)
    if col:
        colbox(name, lo, hi)
    return o


def add(o, grp="body"):
    S[grp].append(o)
    return o


def loft(name, rings, cell, grp="body"):
    bm = bmesh.new()
    lofts(bm, [[Vector(p) for p in r] for r in rings])
    return add(obj(name, bm, cell), grp)


def beam(name, a, b, w, t, cell, up=(0, 0, 1), grp="body"):
    return add(C.beam(name, a, b, w, t, cell, up=up), grp)


def drum(name, a, b, r, cell, sides=6, grp="body"):
    return add(C.drum(name, a, b, r, cell, sides), grp)


def pipe(name, pts, r, cell, sides=4, grp="body"):
    """A round bar through the points (down-pipes, wires, guy wires)."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u)
        rings.append([p + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * (k + .5) / sides for k in range(sides))])
    return loft(name, rings, cell, grp)


def lathe(name, prof, sides, cell, c, grp="body"):
    """Solid of revolution round a vertical axis through c (x, y): prof = [(radius, z)] bottom up."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    return loft(name, [[(c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z) for a in ang] for r, z in prof], cell, grp)


def turn(parts, pivot, deg):
    """Turns already-built parts about the vertical axis through pivot (x, y) by deg (door leaves ajar)."""
    m = Matrix.Translation((pivot[0], pivot[1], 0)) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Translation((-pivot[0], -pivot[1], 0))
    for o in parts:
        o.data.transform(m)


# ---------------------------------------------------------------- walls

def wall(name, axis, c, t, a0, a1, z0, z1, cell, ops=(), grp="body", col=True):
    """A wall volume along `axis` ('x': at y = c, from x = a0 to a1; 'y': at x = c) of thickness t, z0..z1, with openings
    ops = [(o0, o1, zsill, zhead)] cut through: piers, a box under every sill and one over every head (all collision boxes too)."""
    def seg(tag, p0, p1, q0, q1):
        if p1 - p0 < 1e-3 or q1 - q0 < 1e-3:
            return
        lo, hi = ((p0, c - t / 2, q0), (p1, c + t / 2, q1)) if axis == "x" else ((c - t / 2, p0, q0), (c + t / 2, p1, q1))
        box(f"{name}_{tag}", lo, hi, cell, grp, col)
    cur = a0
    for i, (o0, o1, zs, zt) in enumerate(sorted(ops)):
        seg(f"p{i}", cur, o0, z0, z1)
        seg(f"s{i}", o0, o1, z0, zs)
        seg(f"h{i}", o0, o1, zt, z1)
        cur = o1
    seg("pe", cur, a1, z0, z1)


def frame(name, axis, c, t, o0, o1, zs, zt, cell, ft=.08, pr=.03, bottom=True, grp="body"):
    """A frame lining an opening, proud of the wall by pr on both faces."""
    d = t / 2 + pr

    def b(tag, p0, p1, q0, q1):
        lo, hi = ((p0, c - d, q0), (p1, c + d, q1)) if axis == "x" else ((c - d, p0, q0), (c + d, p1, q1))
        box(f"{name}_{tag}", lo, hi, cell, grp)
    b("l", o0, o0 + ft, zs, zt)
    b("r", o1 - ft, o1, zs, zt)
    b("t", o0 + ft, o1 - ft, zt - ft, zt)
    if bottom:
        b("b", o0 + ft, o1 - ft, zs, zs + ft)


def bars(name, axis, c, o0, o1, zs, zt, n, cell, grp="body", w=.035):
    """Window bars: n verticals and three horizontals set in the opening."""
    for i in range(n):
        p = o0 + (o1 - o0) * (i + .5) / n
        lo, hi = ((p - w / 2, c - w / 2, zs), (p + w / 2, c + w / 2, zt)) if axis == "x" else ((c - w / 2, p - w / 2, zs), (c + w / 2, p + w / 2, zt))
        box(f"{name}_v{i}", lo, hi, cell, grp)
    for k in range(3):
        z = zs + (zt - zs) * (k + .5) / 3
        lo, hi = ((o0, c - w / 2, z - w / 2), (o1, c + w / 2, z + w / 2)) if axis == "x" else ((c - w / 2, o0, z - w / 2), (c + w / 2, o1, z + w / 2))
        box(f"{name}_h{k}", lo, hi, cell, grp)


def crate(name, x0, y0, z0, sx, sy, sz, cell, brace_cell, face="+y"):
    """A slatted wooden crate: a body and an X of battens on its +/-Y and +/-X faces' main side."""
    box(name, (x0, y0, z0), (x0 + sx, y0 + sy, z0 + sz), cell, "body", True)
    for sgn, yy in ((1, y0 + sy + .01), (-1, y0 - .01)):
        beam(f"{name}_xa{sgn}", (x0 + .05, yy, z0 + .05), (x0 + sx - .05, yy, z0 + sz - .05), .07, .03, brace_cell, up=(0, 1, 0))
        beam(f"{name}_xb{sgn}", (x0 + .05, yy, z0 + sz - .05), (x0 + sx - .05, yy, z0 + .05), .07, .03, brace_cell, up=(0, 1, 0))
    for sgn, xx in ((1, x0 + sx + .01), (-1, x0 - .01)):
        for z in (z0 + .06, z0 + sz - .06):
            box(f"{name}_sl{sgn}{z:.2f}", (xx - .01, y0 + .03, z - .035), (xx + .01, y0 + sy - .03, z + .035), brace_cell)


# ---------------------------------------------------------------- skins

def _image(name, pixels, folder, data=False):
    """T.image for any square size (the command post camo is drawn at 512 px so one tile can span 14 m)."""
    n = len(pixels)
    rgba = np.ones((n, n, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1)
    img = bpy.data.images.new(name, n, n, alpha=False)
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw, img.file_format = os.path.join(folder, name + ".png"), "PNG"
    img.save()
    img.pack()
    img.use_fake_user = True
    return img


def _material(name, folder, rgb, height):
    n = len(rgb)
    rgb = rgb + (T.noise(np.random.default_rng(sum(map(ord, name))), n // 3, n // 3, n) - .5)[..., None] * 14
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * T.RELIEF for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = .85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = _image(name, rgb / 255, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    nm = nodes.new("ShaderNodeTexImage")
    nm.image = _image(name + "_normal", normal * .5 + .5, folder, data=True)
    to_n = nodes.new("ShaderNodeNormalMap")
    links.new(nm.outputs["Color"], to_n.inputs["Color"])
    links.new(to_n.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m


_orig_skin = T.skin


def _skin(name, folder):
    if name in SPECIAL and name not in bpy.data.materials:
        os.makedirs(folder, exist_ok=True)
        rgb, height = SPECIAL[name](np.random.default_rng(sum(map(ord, name))))
        return _material(name, folder, rgb, height)
    return _orig_skin(name, folder)


T.skin = _skin


def blotches(rng, rgb, layers, sharp=.03):
    """Hard-edged soft-shaped blotches: layers = [(rgb, share, cells)]; returns rgb (in place) and a height map."""
    size = len(rgb)
    height = np.zeros((size, size))
    for colour, share, cu in layers:
        n = sum(w * T.noise(rng, c, c, size) for c, w in ((cu, 1.0), (cu * 2 + 1, .55), (cu * 4 + 1, .25)))
        past = n - np.quantile(n, 1 - share)
        a = np.clip(past / sharp + .5, 0, 1)[..., None]
        rgb[:] = rgb * (1 - a) + np.array(colour) * a
        height += a[..., 0] * .15
    return height


# ---------------------------------------------------------------- UVs after T.apply

def reuv_planar(prefixes):
    """prefixes = {skin prefix: repeats per metre}: world-space planar UVs by each face's main axis (continuous across wall pieces)."""
    def run(ob):
        mesh = ob.data
        uv = mesh.uv_layers["UVMap"].data
        for f in mesh.polygons:
            name = mesh.materials[f.material_index].name
            k = next((v for p, v in prefixes.items() if name.startswith(p)), None)
            if k is None:
                continue
            ax = max(range(3), key=lambda a: abs(f.normal[a]))
            for i in f.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                a, b = (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
                uv[i].uv = (a * k, b * k)
    return run


def reuv_stripe(name_prefix, period=.5):
    """Awning cloth: vertical stripes, u follows X (the texture holds two stripe pairs per tile), v follows the slope."""
    def run(ob):
        mesh = ob.data
        uv = mesh.uv_layers["UVMap"].data
        for f in mesh.polygons:
            if mesh.materials[f.material_index].name.startswith(name_prefix):
                for i in f.loop_indices:
                    p = mesh.vertices[mesh.loops[i].vertex_index].co
                    uv[i].uv = (p.x / (2 * period), p.y * .5 + p.z * .5)
    return run


# ---------------------------------------------------------------- finish

def assemble(out_id, skin_of, reuv, hero, inside_dir, plan_bounds, damage, decals, left=(-1, 0, 0)):
    """Skins the three groups, joins the collision boxes, renders the review set, then joins everything into ONE visual mesh
    and lets C.finish save, export and render the previews."""
    os.makedirs(WORK, exist_ok=True)
    objs = {}
    for g in ("body", "front", "roof"):
        if not S[g]:
            continue
        ob = C.join_all(f"{out_id}_{g}", S[g])
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        ob.data.set_sharp_from_angle(angle=math.radians(30))
        T.apply(ob, skin_of, WORK)
        for rule in reuv:
            rule(ob)
        objs[g] = ob
    cols = C.join_all(out_id + "-colonly", S["cols"])
    cols.hide_render = True
    tris, lo, hi = C.stats()
    def flat(axis, b=None):
        a, c = (b or (lo, hi))
        a, c = Vector(a), Vector(c)
        c[axis] = a[axis]                       # a flat box: the ortho scale follows the view's own extent, not the depth
        return a, c
    for tag, d, ax in (("left", left, 0), ("front", (0, 1, 0), 1), ("rear", (0, -1, 0), 1), ("top", (0, .001, 1), 2),
                       ("hero", hero, None), ("hero2", (-hero[0], -hero[1], hero[2]), None)):
        C.render(os.path.join(WORK, f"{out_id}_{tag}.png"), d, (lo, hi) if ax is None else flat(ax))
    objs["roof"].hide_render = True
    C.render(os.path.join(WORK, f"{out_id}_plan.png"), (0, .001, 1), plan_bounds)
    objs["front"].hide_render = True
    C.render(os.path.join(WORK, f"{out_id}_inside.png"), inside_dir, plan_bounds)
    for ob in objs.values():
        ob.hide_render = False
    vis = C.join_all(out_id, list(objs.values()))
    vis.data.set_sharp_from_angle(angle=math.radians(30))
    cols.hide_render = False
    n_cols = len(cols.data.polygons) // 6
    os.makedirs(os.path.join(ROOT, "assets", "source", "kit"), exist_ok=True)
    open(os.path.join(ROOT, "assets", "source", "kit", ".gdignore"), "a").close()
    DC.apply(vis, out_id, WORK, damage, extra=decals)
    C.finish(out_id, "kit", hero=hero)
    print("COLLISION boxes", n_cols, "materials", [m.name for m in vis.data.materials])


def reassign(ob, from_prefix, to_name, test):
    """Moves the faces of material `from_prefix*` to material `to_name` when test(face centroid, normal) is true (wall faces that are not outside)."""
    mesh = ob.data
    names = [m.name for m in mesh.materials]
    if to_name not in names:
        return
    to = names.index(to_name)
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name.startswith(from_prefix) and test(f.center, f.normal):
            f.material_index = to
