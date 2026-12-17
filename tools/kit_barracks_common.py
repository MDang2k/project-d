"""Shared building helpers of the two Border Strip barracks (tools/build_kit_barracks.py).

Everything is built in metres, Z up, front facade at +Y, long axis along X, origin = the min-X/min-Y corner at ground level.
Visual parts are collected per group ("roof", "proof" = porch roof, "front", "body"), collision boxes in COLS. Walls are made of
box spans around their openings (real thickness, door/window gaps), so the same spans give the collision with open gaps.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import kit_barracks_skins  # noqa: E402,F401  (registers the tex_kb_* skins)
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "kit")

# palette cells that trigger skins (rows 6+ of palette.png repeat the base colours)
SIDING, GABLE, TRIM, FLOOR, DECK, SHUT, DOOR, BOARD = (4, 6), (4, 7), (4, 8), (4, 9), (4, 10), (4, 11), (4, 12), (4, 13)
ROOF, ROOF_D, INNER, CONC, BRICK = (5, 6), (5, 7), (3, 6), (8, 6), (9, 6)
PLAST, PLAST_IN, DADO = (10, 6), (10, 7), (10, 8)
GLASS, INTERIOR, METAL_D, RUST = (14, 1), (15, 1), C.METAL_D, C.RUST
BLACK = C.BLACK

GROUPS = {}
COLS = []


def reset():
    GROUPS.clear()
    COLS.clear()


def uv_of(cell):
    return ((cell[0] * 16 + 8) / 256, 1 - (cell[1] * 16 + 8) / 256)


def box(g, x0, x1, y0, y1, z0, z1, color, faces=None, collide=False):
    """A box in group g; faces maps '+x','-x','+y','-y','+z','-z' to other palette cells for single faces."""
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
        return None
    ctr, size = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0)
    o = C.block("b", ctr, size, color)
    if faces:
        uv = o.data.uv_layers["UVMap"].data
        for p in o.data.polygons:
            a = max(range(3), key=lambda i: abs(p.normal[i]))
            k = ("+" if p.normal[a] > 0 else "-") + "xyz"[a]
            if k in faces:
                for i in p.loop_indices:
                    uv[i].uv = uv_of(faces[k])
    GROUPS.setdefault(g, []).append(o)
    if collide:
        col(x0, x1, y0, y1, z0, z1)
    return o


def col(x0, x1, y0, y1, z0, z1):
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
        return
    COLS.append(C.block_col("c", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0)))


def boxu(g, ax, u0, u1, d0, d1, z0, z1, color, faces=None, collide=False):
    """box with the span u along the wall axis ('x' or 'y') and the depth d across it."""
    if ax == "x":
        return box(g, u0, u1, d0, d1, z0, z1, color, faces, collide)
    return box(g, d0, d1, u0, u1, z0, z1, color, faces, collide)


def prism_x(g, pts_yz, x0, x1, color, collide=False):
    bm = bmesh.new()
    skin(bm, [[Vector((x, y, z)) for y, z in pts_yz] for x in (x0, x1)])
    o = obj("p", bm, color)
    GROUPS.setdefault(g, []).append(o)
    if collide:
        bm = bmesh.new()
        skin(bm, [[Vector((x, y, z)) for y, z in pts_yz] for x in (x0, x1)])
        c = obj("c-colonly", bm, BLACK)
        COLS.append(c)
    return o


def prism_z(g, pts_xy, z0, z1, color):
    bm = bmesh.new()
    skin(bm, [[Vector((x, y, z)) for x, y in pts_xy] for z in (z0, z1)])
    o = obj("pz", bm, color)
    GROUPS.setdefault(g, []).append(o)
    return o


def beam(g, a, b, w, t, color, up=(0, 0, 1)):
    o = C.beam("bm", a, b, w, t, color, up=up)
    GROUPS.setdefault(g, []).append(o)
    return o


def drum(g, a, b, r, color, sides=6):
    o = C.drum("dr", a, b, r, color, sides)
    GROUPS.setdefault(g, []).append(o)
    return o


def pipe(g, pts, r, color, sides=4):
    o = tube_path("pp", pts, r, color, sides)
    GROUPS.setdefault(g, []).append(o)
    return o


# ---------------------------------------------------------------- walls, windows, doors

def wall(g, ax, a0, a1, p0, p1, z0, z1, opens, color, faces=None):
    """A wall along `ax` from a0..a1, thickness p0..p1, z0..z1, with openings [(centre, width, sill z, head z)] cut through it.
    Box spans between and around the openings; the collision boxes are the same spans (gaps stay open)."""
    def span(u0, u1, za, zb):
        boxu(g, ax, u0, u1, p0, p1, za, zb, color, faces, collide=True)
    cur = a0
    for c, w, zs, zh in sorted(opens):
        u0, u1 = c - w / 2, c + w / 2
        span(cur, u0, z0, z1)
        if zs > z0 + 1e-3:
            span(u0, u1, z0, zs)
        if zh < z1 - 1e-3:
            span(u0, u1, zh, z1)
        cur = u1
    span(cur, a1, z0, z1)


def frame_ring(g, ax, u0, u1, z0, z1, d0, d1, t, color):
    """A rectangular frame (outer u0..u1 x z0..z1, member width t) from depth d0 to d1: 16 quads."""
    bm = bmesh.new()

    def V(u, z, d):
        return bm.verts.new(Vector((u, d, z)) if ax == "x" else Vector((d, u, z)))
    O = [[V(u, z, d) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))] for d in (d0, d1)]
    I = [[V(u, z, d) for u, z in ((u0 + t, z0 + t), (u1 - t, z0 + t), (u1 - t, z1 - t), (u0 + t, z1 - t))] for d in (d0, d1)]
    for i in range(4):
        j = (i + 1) % 4
        for k in (0, 1):
            bm.faces.new((O[k][i], O[k][j], I[k][j], I[k][i]))
        bm.faces.new((O[0][i], O[0][j], O[1][j], O[1][i]))
        bm.faces.new((I[0][i], I[0][j], I[1][j], I[1][i]))
    o = obj("fr", bm, color)
    GROUPS.setdefault(g, []).append(o)


def win(g, ax, c, w, zs, h, d0, d1, out, fcol, cross=True, sill=True, glass=GLASS, ft=.07):
    """A window in the wall opening (c, w, zs, h): frame ring flush with the outer face, a glass pane mid wall (None: glass-less,
    the dark inside shows), a cross of mullions, an outside sill. out = +1 if the outer face is at d1, -1 if at d0."""
    do, di = (d1, d0) if out > 0 else (d0, d1)
    a, b = sorted((do - out * .1, do))
    frame_ring(g, ax, c - w / 2, c + w / 2, zs, zs + h, a, b, ft, fcol)
    mid = (do + di) / 2
    if glass is not None:
        boxu(g, ax, c - w / 2 + ft, c + w / 2 - ft, mid - .01, mid + .01, zs + ft, zs + h - ft, glass)
    if cross:
        boxu(g, ax, c - .02, c + .02, mid - .025, mid + .025, zs + ft, zs + h - ft, fcol)
        boxu(g, ax, c - w / 2 + ft, c + w / 2 - ft, mid - .025, mid + .025, zs + h / 2 - .02, zs + h / 2 + .02, fcol)
    if sill:
        a, b = sorted((do, do + out * .1))
        boxu(g, ax, c - w / 2 - .06, c + w / 2 + .06, a, b, zs - .05, zs + .02, fcol)


def door_trim(g, ax, c, w, zs, zh, d0, d1, out, color):
    """Architrave on the outer face: two jamb boards and a head board, 4 cm proud."""
    do = d1 if out > 0 else d0
    a, b = sorted((do, do + out * .04))
    boxu(g, ax, c - w / 2 - .09, c - w / 2, a, b, zs, zh + .1, color)
    boxu(g, ax, c + w / 2, c + w / 2 + .09, a, b, zs, zh + .1, color)
    boxu(g, ax, c - w / 2 - .09, c + w / 2 + .09, a, b, zh, zh + .1, color)


def leaf(g, ax, hinge_u, hinge_d, length, ang, into, z0, z1, color, t=.05, sgn=1):
    """A door/shutter leaf hinged at (hinge_u, hinge_d) swung `ang` degrees from closed (lying along sgn * u) toward the side `into` (+1/-1 along d)."""
    a = math.radians(ang)
    du, dd = sgn * math.cos(a), into * math.sin(a)
    pu, pd = -dd, du                                   # perpendicular in the (u, d) plane
    pts = []
    for s, f in ((0, -1), (length, -1), (length, 1), (0, 1)):
        u, d = hinge_u + du * s + pu * f * t / 2, hinge_d + dd * s + pd * f * t / 2
        pts.append((u, d) if ax == "x" else (d, u))
    prism_z(g, pts, z0, z1, color)


def door(g, ax, c, w, zs, zh, d0, d1, out, trim_col, leaf_col, ajar=60, hinge_left=True, exterior=True):
    """Door in the opening: architrave on the outer face (exterior doors), a leaf ajar toward the inside (None: no leaf)."""
    if exterior:
        door_trim(g, ax, c, w, zs, zh, d0, d1, out, trim_col)
    if ajar is not None:
        hu = c - w / 2 + .03 if hinge_left else c + w / 2 - .03
        leaf(g, ax, hu, (d0 + d1) / 2, w - .08, ajar, -out, zs + .02, zh - .02, leaf_col, sgn=1 if hinge_left else -1)


# ---------------------------------------------------------------- finishing

def reuv_planar(ob, names, k=1.0):
    """World-space planar UVs (u along the wall/floor, v up or along Y) on the faces of the skins in dict `names` {name: repeats per m}."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        nm = mesh.materials[f.material_index].name
        if nm not in names:
            continue
        kk = names[nm]
        ax = max(range(3), key=lambda a: abs(f.normal[a]))
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            u, v = (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
            uv[i].uv = (u * kk, v * kk)


def reuv_vertical(ob, names):
    """Boards that run up and down: u follows Z on the wall faces of the skins in `names`."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name not in names:
            continue
        n = f.normal
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = (p.z, p.x if abs(n.y) > abs(n.x) else p.y)


def seal(skin_of, planar, vertical):
    """Joins every group to one mesh, paints it with the skins and returns {group: object}."""
    out = {}
    for g, parts in GROUPS.items():
        o = C.join_all("kb_" + g, parts)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(30))
        T.apply(o, skin_of, WORK)
        reuv_planar(o, planar)
        reuv_vertical(o, vertical)
        out[g] = o
    return out


def collision(out_id):
    o = C.join_all(out_id + "-colonly", COLS)
    return o


def shot(path, direction, bounds, size_xy=(1200, 900), scale=None, plan=False):
    """Orthographic workbench render. plan: straight down with Y pointing to the bottom of the image (the sheets' plan orientation)."""
    scene = bpy.context.scene
    lo, hi = bounds
    centre = (lo + hi) / 2
    diag = max((hi - lo).length, .5)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale or diag * 1.02
    cam.location = centre + d * (diag * 2 + 3)
    cam.data.clip_end = diag * 6 + 20
    if plan:
        cam.rotation_euler = (0, 0, math.pi)
    else:
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.color_type, sh.light, sh.show_cavity, sh.cavity_type = "TEXTURE", "STUDIO", True, "WORLD"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.55, 0.6, 0.66)
    scene.render.resolution_x, scene.render.resolution_y = size_xy
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def review(out_id, objs, short, bounds, hero):
    """The review renders of the brief into .superpowers/vehicle-work/kit/: plan, inside (roof, porch roof, front wall hidden)
    and the exterior views (left, front, rear, top, hero, hero2)."""
    os.makedirs(WORK, exist_ok=True)
    lo, hi = bounds
    ext = hi - lo

    def hide(*gs):
        for g, o in objs.items():
            o.hide_render = g in gs
    p = lambda tag: os.path.join(WORK, f"{short}_{tag}.png")
    hide("roof", "proof")
    shot(p("plan"), (0, 0, 1), bounds, (1500, int(1500 * ext.y / ext.x) + 40), scale=ext.x * 1.04, plan=True)
    hide("roof", "proof", "front")
    shot(p("inside"), (-.35, 1.0, 1.15), bounds, (1500, 900), scale=ext.x * 1.08)
    hide()
    for tag, dvec in (("front", (0, 1, 0)), ("rear", (0, -1, 0)), ("top", (0, -.001, 1))):
        shot(p(tag), dvec, bounds, (1500, int(1500 * (ext.z if tag != "top" else ext.y) / ext.x) + 60), scale=ext.x * 1.04)
    shot(p("left"), (-1, 0, 0), bounds, (1000, 700), scale=ext.y * 1.05)
    shot(p("hero"), hero, bounds)
    shot(p("hero2"), (-hero[0], -hero[1], hero[2]), bounds)
