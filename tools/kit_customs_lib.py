"""Shared helpers for the two Border Strip customs halls (tools/build_kit_customs.py).

A Kit collects every box of a building into ONE bmesh (visual) and one bmesh (collision). Geometry is authored in "plan
coordinates" (p, q) = the sheet's floor plan: p runs left to right along the long axis as the FRONT VIEW shows it, q runs
from the back wall (0) to the front wall (D). They map to Blender X = L - p, Y = q (front facade on +Y, origin on the
footprint corner, a 180 degree turn of the sheet plan so handedness stays correct). Boxes may carry a tag ("roof",
"upper", "front") so the review renders can leave a part out.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import kit_decals as DC  # noqa: E402
import kit_vcol as VC  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, material, skin as _skin  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "kit")
EPS = 1e-4
BLACK = (15, 0)


def cell_uv(c):
    return (c[0] * 16 + 8) / 256, 1 - (c[1] * 16 + 8) / 256


def _bar_rings(a, b, w, t, up):
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(Vector(up))
    if side.length < 1e-4:
        side = axis.cross(Vector((0, 1, 0)))
    side.normalize()
    deep = axis.cross(side).normalized()
    ring = lambda p: [p + side * sx * w / 2 + deep * sy * t / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return [ring(a), ring(b)], deep


class Kit:
    def __init__(self, L, D, hidden=(), floors=(), ceils=()):
        self.L, self.D = L, D
        self.floors, self.ceils = tuple(floors), tuple(ceils)    # z of floor tops / ceiling undersides: boxes resting on them lose that face
        self.hidden = set(hidden)
        self.caps = "plan" in self.hidden                         # review plan: dark caps on wall tops
        self.tag = None
        self.bm = bmesh.new()
        self.bm.loops.layers.uv.new("UVMap")
        self.cm = bmesh.new()
        self.cm.loops.layers.uv.new("UVMap")
        self.ncol = 0

    # ---------------------------------------------------------------- mapping
    def xy(self, p, q):
        return self.L - p, q

    def w(self, p, q, z):
        return Vector((self.L - p, q, z))

    def off(self):
        return self.tag in self.hidden

    # ---------------------------------------------------------------- raw boxes
    @staticmethod
    def _quad(bm, pts, outward, color):
        a, b, c = (Vector(p) for p in pts[:3])
        if (b - a).cross(c - a).dot(Vector(outward)) < 0:
            pts = pts[::-1]
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        uvl = bm.loops.layers.uv["UVMap"]
        u, v = cell_uv(color)
        for lp in f.loops:
            lp[uvl].uv = (u, v)
        return f

    def _box(self, bm, x0, x1, y0, y1, z0, z1, color, skip=()):
        if x1 - x0 < 1e-5 or y1 - y0 < 1e-5 or z1 - z0 < 1e-5:
            return
        fs = {
            "x-": ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
            "x+": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
            "y-": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
            "y+": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
            "z-": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
            "z+": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        }
        for name, (pts, out) in fs.items():
            if name not in skip:
                self._quad(bm, pts, out, color)

    # ---------------------------------------------------------------- plan boxes
    def box(self, p0, p1, q0, q1, z0, z1, color, skip=(), tag=None):
        """A visual box in plan coordinates. skip: world faces ("z-", "x+" ...) left out because they are hidden."""
        if (tag or self.tag) in self.hidden:
            return
        xa, ya = self.xy(p0, q0)
        xb, yb = self.xy(p1, q1)
        skip = set(skip)
        if any(abs(z0 - f) < EPS for f in self.floors):
            skip.add("z-")
        if any(abs(z1 - c) < EPS for c in self.ceils):
            skip.add("z+")
        self._box(self.bm, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1, color, skip)

    def cbox(self, p0, p1, q0, q1, z0, z1):
        """A collision box in plan coordinates."""
        xa, ya = self.xy(p0, q0)
        xb, yb = self.xy(p1, q1)
        if abs(xb - xa) < 1e-5 or abs(yb - ya) < 1e-5 or z1 - z0 < 1e-5:
            return
        if "colupper" in self.hidden and z0 > 2.9:                  # review: collision of the ground floor only
            return
        self._box(self.cm, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1, BLACK)
        self.ncol += 1

    def both(self, p0, p1, q0, q1, z0, z1, color, skip=(), tag=None, col=True):
        self.box(p0, p1, q0, q1, z0, z1, color, skip, tag)
        if col:
            self.cbox(p0, p1, q0, q1, z0, z1)

    # ---------------------------------------------------------------- lofts and bars (plan points (p, q, z))
    def loft(self, rings, color, tag=None):
        """A closed loft through rings of plan points (p, q, z)."""
        if (tag or self.tag) in self.hidden:
            return
        bm = self.bm
        n0 = len(bm.faces)
        _skin(bm, [[self.w(*pt) for pt in ring] for ring in rings])
        fs = list(bm.faces)[n0:]
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        uvl = bm.loops.layers.uv["UVMap"]
        u, v = cell_uv(color)
        for f in fs:
            for lp in f.loops:
                lp[uvl].uv = (u, v)

    def bar(self, a, b, wd, t, color, up=(0, 0, 1), tag=None):
        """A tilted bar between plan points a and b, section wd x t (wd along up x axis)."""
        rings, _ = _bar_rings(self.w(*a), self.w(*b), wd, t, up)
        self.loft_world(rings, color, tag)

    def loft_world(self, rings, color, tag=None, bm=None):
        if (tag or self.tag) in self.hidden:
            return
        bm = bm or self.bm
        n0 = len(bm.faces)
        _skin(bm, rings)
        fs = list(bm.faces)[n0:]
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        uvl = bm.loops.layers.uv["UVMap"]
        u, v = cell_uv(color)
        for f in fs:
            for lp in f.loops:
                lp[uvl].uv = (u, v)

    def ramp(self, a, b, wd, t=0.2):
        """A sloped collision slab whose TOP surface runs from plan point a to b (width wd across the slope)."""
        rings, deep = _bar_rings(self.w(*a), self.w(*b), wd, t, (0, 0, 1))
        if deep.z < 0:
            deep = -deep
        rings = [[p - deep * t for p in ring] for ring in rings]    # the bar was centred on the line: drop it so its top is the line
        self.loft_world(rings, BLACK, bm=self.cm, tag="_never")
        self.ncol += 1

    def tube(self, a, b, r, color, sides=6, tag=None):
        a, b = self.w(*a), self.w(*b)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
        self.loft_world([[p + (u * math.cos(t) + v * math.sin(t)) * r for t in ang] for p in (a, b)], color, tag)

    def leaf(self, hp, hq, length, ang, z0, z1, thick, color, tag=None):
        """A door leaf (thin slab) hinged at plan point (hp, hq), swung ang degrees from the +p direction."""
        if (tag or self.tag) in self.hidden:
            return
        a = math.radians(ang)
        d = (math.cos(a), math.sin(a))
        n = (-math.sin(a) * thick, math.cos(a) * thick)
        pts = [(hp, hq), (hp + d[0] * length, hq + d[1] * length),
               (hp + d[0] * length + n[0], hq + d[1] * length + n[1]), (hp + n[0], hq + n[1])]
        self.loft([[(p, q, z0) for p, q in pts], [(p, q, z1) for p, q in pts]], color)

    # ---------------------------------------------------------------- walls
    def wall(self, axis, a0, a1, c0, c1, z0, z1, openings, color, breaks=(), colorfn=None, tag=None, vis=True, col=False,
             skip=()):
        """A wall run: axis "p" runs along p between a0 and a1 and spans q c0..c1 (axis "q" the other way round).
        openings: (o0, o1, zb, zt) along the run. Built in horizontal slices so every slice is as few boxes as possible."""
        zs = {z0, z1} | {z for o in openings for z in (o[2], o[3]) if z0 < z < z1}
        if vis:
            zs |= {b for b in breaks if z0 < b < z1}
        levels = sorted(zs)
        slices = []
        for za, zb in zip(levels, levels[1:]):
            cuts = sorted((max(o[0], a0), min(o[1], a1)) for o in openings
                          if o[2] <= za + EPS and o[3] >= zb - EPS and o[1] > a0 and o[0] < a1)
            pos, solids = a0, []
            for s, e in cuts:
                if s > pos + EPS:
                    solids.append((pos, s))
                pos = max(pos, e)
            if a1 > pos + EPS:
                solids.append((pos, a1))
            slices.append((za, zb, solids))
        covers = lambda sl, s, e: any(s2 <= s + EPS and e2 >= e - EPS for s2, e2 in sl)
        for i, (za, zb, solids) in enumerate(slices):
            colr = colorfn(za, zb) if colorfn else color
            for s, e in solids:
                args = (s, e, c0, c1) if axis == "p" else (c0, c1, s, e)
                if vis:
                    sk = set(skip) if za <= z0 + EPS else set()
                    if i > 0 and covers(slices[i - 1][2], s, e):
                        sk.add("z-")
                    if i + 1 < len(slices) and covers(slices[i + 1][2], s, e):
                        sk.add("z+")
                    self.box(*args, za, zb, colr, tuple(sk), tag)
                    if self.caps and i == len(slices) - 1:
                        self.box(*args, zb, zb + .03, BLACK_C, tag=tag)
                if col:
                    self.cbox(*args, za, zb)

    # ---------------------------------------------------------------- windows
    def pane(self, axis, a0, a1, cm, zb, zt, color, th=0.03, tag=None):
        args = (a0, a1, cm - th / 2, cm + th / 2) if axis == "p" else (cm - th / 2, cm + th / 2, a0, a1)
        self.box(*args, zb, zt, color, ("z-", "z+", "x-", "x+") if axis == "p" else ("z-", "z+", "y-", "y+"), tag)

    def window(self, axis, a0, a1, cm, zb, zt, n, glass, frame, tag=None, missing=(), cracked=(), cracked_color=None,
               transom=None):
        """Glass in the wall plane cm with n panes: n-1 mullions (frame colour), optional transom height. Panes listed in
        `missing` are left out, `cracked` get cracked_color; either one makes the glass per pane instead of one sheet."""
        w = (a1 - a0) / n
        if not missing and not cracked:
            self.pane(axis, a0, a1, cm, zb, zt, glass, tag=tag)
        else:
            for k in range(n):
                if k in missing:
                    continue
                self.pane(axis, a0 + w * k, a0 + w * (k + 1), cm, zb, zt, cracked_color if k in cracked else glass, tag=tag)
        for k in range(1, n):
            a = a0 + w * k
            args = (a - .035, a + .035, cm - .07, cm + .07) if axis == "p" else (cm - .07, cm + .07, a - .035, a + .035)
            self.box(*args, zb, zt, frame, ("z-", "z+"), tag)
        if transom:
            args = (a0, a1, cm - .07, cm + .07) if axis == "p" else (cm - .07, cm + .07, a0, a1)
            self.box(*args, transom - .035, transom + .035, frame, tag=tag)

    # ---------------------------------------------------------------- finish
    def objects(self, name):
        """Turns the collected geometry into the visual object and the one collision object."""
        out = []
        for bm, nm in ((self.bm, name), (self.cm, name + "-colonly")):
            mesh = bpy.data.meshes.new(nm)
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(material())
            ob = bpy.data.objects.new(nm, mesh)
            bpy.context.scene.collection.objects.link(ob)
            out.append(ob)
        return out


# ---------------------------------------------------------------- build / export / review

def reuv_top(ob, prefix):
    """After T.apply: world-planar UVs (x, y) on the upward faces of every skin starting with prefix (roof seams run along Y)."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if f.normal.z > .5 and mesh.materials[f.material_index].name.startswith(prefix):
            for i in f.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv[i].uv = (p.x / T.TILE, p.y / T.TILE)


def build(out_id, make, skin_of, hero, views, pre=(), post=(), damage=None, decals=None):
    """Runs make(hidden) -> Kit, textures it, exports (C.finish) and renders the review views."""
    C.clear()
    T.TILE = 2.0
    kit = make(())
    vis, _col = kit.objects(out_id)
    for f in pre:
        f()
    T.apply(vis, skin_of, WORK)
    for f in post:
        f(vis)
    os.makedirs(WORK, exist_ok=True)
    tris, lo, hi = C.stats()
    bounds = (lo, hi)
    for tag, d in views:
        for o in bpy.data.objects:
            if o.name.endswith("-colonly"):
                o.hide_render = True
        render_view(os.path.join(WORK, f"{out_id}_{tag}.png"), d, bounds, res=1100)
    ncol = kit.ncol
    if damage:                                  # damage decals instead of the streak columns
        DC.apply(vis, out_id, WORK, damage, extra=decals)
    else:
        VC.apply(vis, out_id)
    C.finish(out_id, "kit", hero=hero)
    print("COLLISION boxes", ncol)
    gd = os.path.join(ROOT, "assets", "source", "kit", ".gdignore")
    if not os.path.exists(gd):
        open(gd, "w").close()
    return bounds


def render_view(path, direction, bounds, roll=0, res=1400, single=False):
    """C.render with a roll about the view axis (180 puts the front at the bottom like the sheet's floor plan)."""
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .5)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.location = centre + d * (size * 2 + 3)
    cam.data.clip_end = size * 6 + 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(roll))
    m = cam.rotation_euler.to_matrix()
    right, up = m @ Vector((1, 0, 0)), m @ Vector((0, 1, 0))
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    ext = lambda ax: max((c - centre).dot(ax) for c in corners) * 2
    cam.data.ortho_scale = max(ext(right), ext(up)) * 1.06
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "SINGLE" if single else "TEXTURE"
    scene.display.shading.single_color = (0.75, 0.75, 0.72)
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.55, 0.6, 0.66)
    scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def review_cut(out_id, make, skin_of, tag, hidden, direction, bounds, roll=0, pre=(), post=()):
    """Rebuilds the kit without the parts tagged in `hidden` and renders one review image (not exported)."""
    C.clear()
    T.TILE = 2.0
    kit = make(hidden)
    vis, col = kit.objects(out_id)
    for f in pre:
        f()
    T.apply(vis, skin_of, WORK)
    for f in post:
        f(vis)
    col.hide_render = True
    render_view(os.path.join(WORK, f"{out_id}_{tag}.png"), direction, bounds, roll)


# ---------------------------------------------------------------- palette cells
# skin triggers (palette rows 6 and up are only markers; build() swaps them for the tex_kc_* skins)
PLASTER, CONC, BAND, ROOFM, INT = (10, 6), (8, 6), (3, 6), (6, 7), (10, 7)
WOODT, PLY, STEELP, RUSTP, GREENP = (4, 6), (4, 7), (5, 6), (9, 6), (3, 7)
# plain palette colours
GLASS, GLASS_CR, FRAME, DARK = (14, 1), (5, 0), (10, 1), (15, 1)
METAL_D, STEEL_D, WOOD, WOOD_D, WOOD_L = (5, 1), (6, 1), (4, 0), (4, 1), (4, 2)
WHITE_L, RED, BLACK_C, CONC_L, CONC_D = (10, 2), (12, 0), (15, 0), (8, 2), (8, 1)


def review_col(out_id, make, tag, direction, bounds, roll=0, hidden=()):
    """Renders only the collision boxes (flat grey)."""
    C.clear()
    kit = make(hidden)
    vis, col = kit.objects(out_id)
    vis.hide_render = True
    render_view(os.path.join(WORK, f"{out_id}_{tag}.png"), direction, bounds, roll, single=True)


def custom_skin(name, rgb, height, folder):
    """A textured material (colour + normal map from `height`) built like prop_textures.skin, from arrays drawn by the caller
    (rgb 0..255 x SIZE x SIZE x 3, height SIZE x SIZE). T.apply then finds it by name."""
    import numpy as np
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    os.makedirs(folder, exist_ok=True)
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * T.RELIEF for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = T.image(name, rgb / 255, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = T.image(name + "_normal", normal * 0.5 + 0.5, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m
