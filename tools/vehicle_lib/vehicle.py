"""Generic helpers for toy low-poly vehicles (on top of workshop.py and rings.py): body lofted from cross-sections, a
hollow shell cut by hidden boolean "cutters", opening panels (doors, hood, hatch) with their origin at the hinge, face
painting by rules, empties for cameras and cargo slots, and an FBX export that keeps every piece in place.

Conventions: meters, base on the ground (z = 0), front toward -Y, driver side (L) = +X. Each piece is its own object
with its pivot where it turns (knuckle at the kingpin, spring at its top, door at its hinge), so an engine can animate
it. Parts are found by name suffix (`_Body`, `_Wheel_FL/FR/RL/RR`, `_Glass`, `_Headlight`, ...).

Usage:  import vehicle as V
        shell = V.hollow(body, 0.035);  door = V.opening_panel(shell, cutter, "Car_Door_FL", hinge, "My Car")
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rings as R  # noqa: E402
import workshop as W  # noqa: E402

CUTTER_MAT = ("Cutter", "#FF00FF")


# ---- scene ---------------------------------------------------------------------------------------------------------
def collection(name):
    """The collection `name`, created and linked to the scene if needed."""
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    return col


def remove(ob):
    """Deletes an object and its mesh (when nothing else uses it)."""
    me = ob.data if ob.type == "MESH" else None
    bpy.data.objects.remove(ob, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def clean(collection_name, prefixes, local_prefixes=()):
    """Removes this vehicle's objects so a re-run starts from scratch: every object whose name starts with one of
    `prefixes`, plus, only inside `collection_name`, objects starting with `local_prefixes` (generic names such as a
    camera or slot empties that other vehicles may also use)."""
    col = bpy.data.collections.get(collection_name)
    ours = set(col.objects) if col else set()
    for o in [o for o in bpy.data.objects if o.name.startswith(tuple(prefixes)) or
              (o in ours and o.name.startswith(tuple(local_prefixes)))]:
        remove(o)


# ---- shapes --------------------------------------------------------------------------------------------------------
def interp(points, x):
    """Piecewise-linear value at x on [(x, v)] (clamped at both ends)."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, v0), (x1, v1) in zip(points, points[1:]):
        if x <= x1:
            return v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def full_ring(half):
    """Mirrors a half section [(x, z)] (bottom center -> +X side -> top center) into a closed ring."""
    return half + [(-x, z) for (x, z) in reversed(half[1:-1])]


def loft(bm, stations, mat=0):
    """Closed solid through cross-sections along Y. stations = [(y, [(x, z) half section from the bottom center to the
    top center on +X])], every section with the same count. Returns (rings, rows of side faces, (cap0, cap1))."""
    rings = [[bm.verts.new((x, y, z)) for (x, z) in full_ring(half)] for y, half in stations]
    n = len(rings[0])
    rows = []
    for a, b in zip(rings[:-1], rings[1:]):
        row = []
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = mat
            row.append(f)
        rows.append(row)
    c0 = bm.faces.new(list(reversed(rings[0])))
    c1 = bm.faces.new(rings[-1])
    c0.material_index = c1.material_index = mat
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return rings, rows, (c0, c1)


def inset(pts, d):
    """Closed polygon [(u, v)] offset d inward (each edge shifted, neighbors intersected); negative d grows it.
    Works for concave outlines (an L-shaped door) too."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sign = 1 if area > 0 else -1                             # counter-clockwise: inside is on the left

    def line(i):
        (u0, v0), (u1, v1) = pts[i], pts[(i + 1) % n]
        tu, tv = u1 - u0, v1 - v0
        L = math.hypot(tu, tv)
        nu, nv = -tv / L * sign, tu / L * sign
        return (u0 + nu * d, v0 + nv * d), (tu, tv)

    return [_cross(line(i - 1), line(i)) for i in range(n)]


def offset_open(pts, d, z_foot):
    """Open polyline [(y, z)] offset d to its left (outward for a wheel arch drawn front to back), with both ends cut
    at the ground line z = z_foot."""
    lines = []
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        ty, tz = y1 - y0, z1 - z0
        L = math.hypot(ty, tz)
        lines.append(((y0 - tz / L * d, z0 + ty / L * d), (ty, tz)))
    foot = ((0.0, z_foot), (1.0, 0.0))
    return [_cross(lines[0], foot)] + [_cross(a, b) for a, b in zip(lines, lines[1:])] + [_cross(lines[-1], foot)]


def _cross(l1, l2):
    (p1, t1), (p2, t2) = l1, l2
    den = t1[0] * t2[1] - t1[1] * t2[0]
    k = ((p2[0] - p1[0]) * t2[1] - (p2[1] - p1[1]) * t2[0]) / den
    return (p1[0] + t1[0] * k, p1[1] + t1[1] * k)


# ---- modifiers, booleans and the hollow shell ------------------------------------------------------------------------
def apply_modifiers(ob):
    """Applies all modifiers by taking the evaluated mesh (works live and in background, no operator context)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def boolean(target, cutter, op, keep_cutter=False):
    """Applies a boolean (UNION / DIFFERENCE / INTERSECT) of `cutter` on `target`, then deletes the cutter.
    MANIFOLD solver: the EXACT solver gets lost where the walls of a hollow shell cross each other (the thin tips of
    a lofted cabin, two solidified lofts united) and leaves holes or keeps the wrong side."""
    m = target.modifiers.new("cutter", "BOOLEAN")
    m.operation, m.object, m.solver = op, cutter, "MANIFOLD"
    apply_modifiers(target)
    if not keep_cutter:
        remove(cutter)
    return target


def hollow(ob, thickness):
    """Turns a closed solid into a shell: SOLIDIFY inward (offset -1, even thickness), applied."""
    m = ob.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset = thickness, -1.0, True
    apply_modifiers(ob)
    return ob


def copy(ob, collection_name):
    """A copy of a mesh object with its own mesh, linked to the collection (each piece cut from a shared shell)."""
    c = ob.copy()
    c.data = ob.data.copy()
    collection(collection_name).objects.link(c)
    return c


def single_material(ob, mat):
    """Every face gets `mat` (faces made by a boolean inherit the cutter's material)."""
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = 0
    return ob


# ---- cutters (hidden objects that shape booleans) --------------------------------------------------------------------
def cutter_workshop():
    """A Workshop with only the cutter material: add boxes / prisms, then finish_cutter()."""
    return W.Workshop([CUTTER_MAT], 1)


def finish_cutter(w, name, collection_name):
    """Builds the cutter workshop into a hidden, non-rendered object."""
    ob, _ = w.build(name, collection_name)
    ob.hide_set(True)
    ob.hide_render = True
    return ob


def box_cutter(name, center, size, collection_name):
    """A plain box cutter (the floor, the core of a wheel arch). For prisms or mirrored pairs use cutter_workshop()."""
    w = cutter_workshop()
    w.box(center, size, CUTTER_MAT[0])
    return finish_cutter(w, name, collection_name)


# ---- opening panels ---------------------------------------------------------------------------------------------------
def set_origin(ob, point):
    """Moves the object's origin to `point` (world) without moving the mesh. The object must sit at the identity."""
    p = Vector(point)
    ob.data.transform(Matrix.Translation(-p))
    ob.location = p
    return ob


def opening_panel(shell, cutter, name, hinge, collection_name, window=None, mat=None):
    """A door / hood / hatch = the hollow shell INTERSECT the opening's cutter (shrunk by the gap), minus the window
    cutter, painted one material, with the origin at the hinge (doors turn on z, hood and hatch on x). The cutters are
    deleted; the shell is kept (several panels come from the same one)."""
    ob = copy(shell, collection_name)
    boolean(ob, cutter, "INTERSECT")
    if window is not None:
        boolean(ob, window, "DIFFERENCE")
    if mat is not None:
        single_material(ob, mat)
    set_origin(ob, hinge)
    ob.name = ob.data.name = name
    return ob


# ---- paint, check, hierarchy --------------------------------------------------------------------------------------------
def paint_faces(ob, mat, cond):
    """Gives `mat` to the faces where cond(world_center, world_normal) is true (black window frames, trim bands)."""
    if mat.name not in [m.name for m in ob.data.materials]:
        ob.data.materials.append(mat)
    k = [m.name for m in ob.data.materials].index(mat.name)
    mw = ob.matrix_world
    rot = mw.to_3x3()
    for p in ob.data.polygons:
        if cond(mw @ p.center, (rot @ p.normal).normalized()):
            p.material_index = k


def dissolve_extra(ob):
    """Dissolves the vertices a boolean leaves in the middle of a straight edge (exactly two edges, in line: the
    'extra' of rings.check). Same shape, a few triangles less. Returns how many went away."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    count = 0
    while True:                               # dissolving one can leave its neighbor in line: repeat until none
        extra = []
        for v in bm.verts:
            if len(v.link_edges) == 2:
                a, b = (e.other_vert(v).co - v.co for e in v.link_edges)
                if a.length > 1e-6 and b.length > 1e-6 and a.normalized().dot(b.normalized()) < -0.999:
                    extra.append(v)
        if not extra:
            break
        bmesh.ops.dissolve_verts(bm, verts=extra)
        count += len(extra)
    if count:
        bm.to_mesh(ob.data)
        ob.data.update()
    bm.free()
    return count


def check_object(ob):
    """rings.check on an object's mesh: {'open', 'non_manifold', 'extra', ...}; the goal is all zero."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    r = R.check(bm)
    bm.free()
    return r


def join(target, others):
    """Joins `others` into `target` (one mesh: a wheel that spins whole with its hubcap and tire)."""
    objs = [target] + list(others)
    with bpy.context.temp_override(active_object=target, selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    return target


def parent_keep(ob, parent):
    """Parents `ob` to `parent` keeping its world position."""
    bpy.context.view_layer.update()
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def empty(name, pos, parent=None, collection_name=None, size=0.12, kind="PLAIN_AXES"):
    """An empty at `pos` (world): driver camera, cargo slot, steering axis. Parented keeping its place."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.empty_display_type = kind
    e.location = pos
    (collection(collection_name) if collection_name else bpy.context.scene.collection).objects.link(e)
    if parent:
        parent_keep(e, parent)
    return e


# ---- export ---------------------------------------------------------------------------------------------------------------
def flatten_for_export(root, objects):
    """Makes every object a direct child of `root` (an empty at the identity), keeping its world transform.
    Needed because the FBX exporter with bake_space_transform converts the axes twice on objects that have a
    grandparent: a door's glass or a knuckle's wheel would come out rotated. The engine can rebuild the hierarchy by
    name when the pieces become mechanics."""
    bpy.context.view_layer.update()
    world = {o: o.matrix_world.copy() for o in objects}
    for o in objects:
        o.parent = root
        o.matrix_parent_inverse.identity()
        o.matrix_basis = world[o]
    return [root] + list(objects)


def export_fbx(path, objects):
    """FBX for game engines: -Z forward, Y up, axes baked into the meshes, unit scale, no smoothing groups, no anim."""
    for o in bpy.context.view_layer.objects:
        if o is not None:                     # Blender 5 may list a None right after objects were deleted
            o.select_set(False)
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, mesh_smooth_type="OFF", use_mesh_modifiers=True,
                             add_leaf_bones=False, bake_anim=False)
    print(f"[vehicle] exported {path} ({len(objects)} objects)", flush=True)
    return path


def tris(objects):
    """Triangle count of the mesh objects."""
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects if o.type == "MESH")
