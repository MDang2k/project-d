"""Shared geometry, build and review-render helpers for the yard kit buildings (motor pool, rail station).

Conventions: metres, Z up, long axis X, front (+Y), origin at the minimum-X, minimum-Y corner at ground level. A building is a
function build(kit) that adds parts to a Kit (visual parts by group, collision boxes); `run(...)` builds it, skins it, exports
it and renders the review images.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import kit_yard_skins as S  # noqa: E402
import kit_decals as DC  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import lathe, tube_path  # noqa: E402,F401

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "kit")
TEXDIR = os.path.join(WORK, "tex")
BLACK = C.BLACK


# ---------------------------------------------------------------- shapes

def loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def box(name, x0, x1, y0, y1, z0, z1, color):
    return C.block(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), color)


def seg_box(name, p0, p1, t, z0, z1, color):
    """A vertical slab along the plan line p0 -> p1, thickness t, from z0 to z1 (diagonal walls, ajar door leaves)."""
    a, b = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = (b - a).normalized()
    n = Vector((-d.y, d.x, 0)) * t / 2
    ring = lambda z: [a - n + Vector((0, 0, z)), b - n + Vector((0, 0, z)), b + n + Vector((0, 0, z)), a + n + Vector((0, 0, z))]
    return loft(name, [ring(z0), ring(z1)], color)


def slab(name, x0, x1, ya, za, yb, zb, t, color):
    """A sloped slab along Y: top surface from (ya, za) to (yb, zb), t thick (measured straight down), x0 to x1."""
    ring = lambda y, z: [Vector((x0, y, z - t)), Vector((x1, y, z - t)), Vector((x1, y, z)), Vector((x0, y, z))]
    return loft(name, [ring(ya, za), ring(yb, zb)], color)


def prism_x(name, x0, x1, pts_yz, color):
    return loft(name, [[Vector((x, y, z)) for y, z in pts_yz] for x in (x0, x1)], color)


def prism_y(name, y0, y1, pts_xz, color):
    return loft(name, [[Vector((x, y, z)) for x, z in pts_xz] for y in (y0, y1)], color)


def wall_boxes(axis, a0, a1, c0, c1, z0, z1, openings=()):
    """Box segments of a wall running along `axis` ('x' or 'y') from a0 to a1, across extent c0..c1, z0..z1, with openings
    [(s0, s1, sill z, top z)] cut through (a box below the sill and one above the lintel). Returns (x0, x1, y0, y1, z0, z1) tuples."""
    out, cur = [], a0

    def mk(s0, s1, za, zb):
        if s1 - s0 > 1e-6 and zb - za > 1e-6:
            out.append((s0, s1, c0, c1, za, zb) if axis == "x" else (c0, c1, s0, s1, za, zb))

    for s0, s1, zs, zt in sorted(openings):
        mk(cur, s0, z0, z1)
        mk(s0, s1, z0, zs)
        mk(s0, s1, zt, z1)
        cur = s1
    mk(cur, a1, z0, z1)
    return out


# ---------------------------------------------------------------- the kit being built

class Kit:
    """Parts of one building. `groups` hides parts for the review renders (e.g. 'roof', 'front')."""

    def __init__(self, hide=()):
        self.hide = set(hide)
        self.vis = []
        self.cols = []
        self.n = 0

    def add(self, o, group="main"):
        if group in self.hide:
            bpy.data.objects.remove(o)
            return o
        self.vis.append(o)
        return o

    def box(self, x0, x1, y0, y1, z0, z1, color, group="main", name="b"):
        self.n += 1
        return self.add(box(f"{name}{self.n}", x0, x1, y0, y1, z0, z1, color), group)

    def beam(self, a, b, w, t, color, up=(0, 0, 1), group="main", name="beam"):
        self.n += 1
        return self.add(C.beam(f"{name}{self.n}", a, b, w, t, color, up=up), group)

    def drum(self, a, b, r, color, sides=6, group="main", name="drum"):
        self.n += 1
        return self.add(C.drum(f"{name}{self.n}", a, b, r, color, sides), group)

    def put(self, o, group="main"):
        return self.add(o, group)

    def wall(self, axis, a0, a1, c0, c1, z0, z1, color, openings=(), group="main", col=True):
        """A holed wall as visual boxes (and the same boxes as collision)."""
        for b in wall_boxes(axis, a0, a1, c0, c1, z0, z1, openings):
            self.box(*b, color, group)
            if col:
                self.cbox(*b)

    def cbox(self, x0, x1, y0, y1, z0, z1):
        self.n += 1
        self.cols.append(box(f"c{self.n}-colonly", x0, x1, y0, y1, z0, z1, BLACK))

    def cobj(self, o):
        o.name = o.data.name = f"c{self.n}-colonly"
        self.n += 1
        self.cols.append(o)


def join(name, parts):
    if len(parts) == 1:
        parts[0].name = parts[0].data.name = name
        return parts[0]
    return C.join_all(name, parts)


def assemble(kit, out_id, skin_of, uv_rules):
    """Joins the visual parts (one mesh, skinned) and the collision boxes (one mesh named <id>-colonly)."""
    S.ensure(skin_of.values(), TEXDIR)
    ob = join(out_id, kit.vis)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, skin_of, TEXDIR)
    S.reuv(ob, uv_rules)
    cobj = join(out_id + "-colonly", kit.cols) if kit.cols else None
    return ob, cobj


# ---------------------------------------------------------------- review renders

def render(path, direction, bounds, plan=False, res=(900, 900), scale=1.05, hide_col=True, single=None):
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .5)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.clip_end = size * 6 + 40
    if plan:
        cam.location = centre + Vector((0, 0, size + 10))
        cam.rotation_euler = (0, 0, math.pi)        # looking down, image up = -Y (front at the bottom), image left = +X
        cam.data.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) * scale
    else:
        cam.location = centre + d * (size * 2 + 3)
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        m = cam.rotation_euler.to_matrix()
        right, up = m @ Vector((1, 0, 0)), m @ Vector((0, 1, 0))
        pts = [Vector((x, y, z)) - centre for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        cam.data.ortho_scale = 2 * max(max(abs(p.dot(right)) for p in pts), max(abs(p.dot(up)) for p in pts)) * scale
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.color_type, sh.light, sh.show_cavity, sh.cavity_type = "TEXTURE", "STUDIO", True, "WORLD"
    if single:
        sh.color_type, sh.single_color = "SINGLE", single
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.55, 0.6, 0.66)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    for o in bpy.data.objects:
        if o.name.endswith("-colonly"):
            o.hide_render = hide_col
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def bounds_of(ob):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return (Vector((min(v[i] for v in vs) for i in range(3))), Vector((max(v[i] for v in vs) for i in range(3))))


def review_views(short, bounds):
    """left (the +X wall, as on the sheet), front, rear, top, hero, hero2 renders into the kit work folder."""
    os.makedirs(WORK, exist_ok=True)
    lo, hi = bounds
    views = (("left", (1, 0, 0)), ("front", (0, 1, 0)), ("rear", (0, -1, 0)), ("hero", (-1.0, 1.35, .65)), ("hero2", (1.0, -1.35, .65)))
    for tag, d in views:
        render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))
    render(os.path.join(WORK, f"{short}_top.png"), (0, 0, 1), (lo, hi), plan=True, res=(1200, 800))


def collision_view(path, bounds, hero=(-1.0, 1.35, .9)):
    """Only the collision mesh, in one flat colour."""
    scene = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = not o.name.endswith("-colonly")
    render(path, hero, bounds, hide_col=False, single=(0.85, 0.55, 0.25))
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = o.name.endswith("-colonly")


def run(short, build, skin_of, uv_rules, damage, decals):
    """Full pipeline for one building id `short` (kit_border_<short>)."""
    out_id = "kit_border_" + short
    os.makedirs(os.path.join(ROOT, "assets", "source", "kit"), exist_ok=True)
    gd = os.path.join(ROOT, "assets", "source", "kit", ".gdignore")
    if not os.path.exists(gd):
        open(gd, "w").close()
    # ---- review variants first (plan: no roof; inside: no roof, no front), then the real build
    for tag, hide, view in (("plan", ("roof",), None), ("inside", ("roof", "front"), (-1.0, 1.0, 1.05))):
        C.clear()
        kit = Kit(hide)
        build(kit)
        ob, _ = assemble(kit, out_id, skin_of, uv_rules)
        for o in bpy.data.objects:
            if o.name.endswith("-colonly"):
                o.hide_render = True
        b = bounds_of(ob)
        if tag == "plan":
            render(os.path.join(WORK, f"{out_id}_plan.png"), (0, 0, 1), b, plan=True, res=(1200, 800))
        else:
            render(os.path.join(WORK, f"{out_id}_inside.png"), view, b)
    C.clear()
    kit = Kit()
    build(kit)
    ob, cobj = assemble(kit, out_id, skin_of, uv_rules)
    DC.apply(ob, out_id, WORK, damage, extra=decals)
    C.finish(out_id, "kit", hero=(-1.0, 1.35, .65))
    tris, lo, hi = C.stats()
    review_views(out_id, (lo, hi))
    collision_view(os.path.join(WORK, f"{out_id}_col.png"), (lo, hi))
    n_col = len(kit.cols)
    print("KIT", out_id, "tris", tris, "colboxes", n_col, "bounds", [round(c, 2) for c in lo], [round(c, 2) for c in hi])
