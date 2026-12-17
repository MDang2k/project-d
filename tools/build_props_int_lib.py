"""Shared helpers and skins for the interior props of catalogs E7 and E8 (workshop and stores, shop and station):
build_props_int_workshop.py (E7), build_props_int_shop.py (E8, also the entry point).

Metres, Z up, +Y front. The sheets' first view is the FRONT seen from +Y, so image-left is +X (handles, hinges and the
engine mount that sit on the left of that view are at +X here).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import lathe, plate, solid, tube_path  # noqa: E402,F401

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# new skins: low contrast, name prefix tex_ip_ (u runs along the longest face edge)
T.SKINS["tex_ip_chest"] = ((98, 108, 94), (
    ((106, 116, 102), 0.30, 3, 3, 0.20), ((88, 98, 84), 0.20, 4, 4, -0.20), ((128, 96, 70), 0.025, 12, 3, -0.40),
    ((118, 122, 108), 0.03, 5, 7, 0.0)))
T.SKINS["tex_ip_steel"] = ((116, 120, 122), (
    ((128, 132, 134), 0.30, 3, 3, 0.20), ((98, 102, 104), 0.20, 4, 4, -0.20), ((130, 98, 72), 0.025, 12, 3, -0.40)))
T.SKINS["tex_ip_card"] = ((172, 140, 100), (
    ((186, 154, 112), 0.30, 3, 12, 0.15), ((150, 120, 84), 0.22, 4, 14, -0.20), ((126, 100, 70), 0.04, 6, 8, -0.30)))
T.SKINS["tex_ip_pine"] = ((170, 138, 98), (
    ((184, 152, 110), 0.30, 2, 50, 0.30), ((130, 100, 68), 0.24, 3, 40, -0.40), ((108, 84, 58), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ip_plank"] = ((120, 86, 58), (
    ((136, 100, 68), 0.30, 2, 50, 0.30), ((88, 62, 42), 0.24, 3, 40, -0.40), ((142, 134, 112), 0.05, 3, 8, 0.0)))
T.SKINS["tex_ip_cyl"] = ((72, 100, 86), (
    ((84, 112, 98), 0.30, 3, 8, 0.20), ((56, 82, 68), 0.20, 4, 8, -0.20), ((136, 92, 62), 0.07, 8, 4, -0.50)))
T.SKINS["tex_ip_red"] = ((164, 62, 50), (
    ((180, 74, 60), 0.30, 3, 3, 0.20), ((130, 48, 40), 0.20, 4, 4, -0.20), ((150, 110, 84), 0.04, 10, 4, -0.50)))
T.SKINS["tex_ip_cream"] = ((222, 212, 182), (
    ((232, 224, 196), 0.30, 3, 3, 0.20), ((208, 196, 166), 0.15, 4, 6, -0.30), ((190, 156, 124), 0.025, 10, 5, -0.40)))
T.SKINS["tex_ip_white"] = ((214, 216, 212), (
    ((224, 226, 222), 0.30, 3, 3, 0.20), ((194, 196, 192), 0.15, 4, 6, -0.30), ((178, 138, 110), 0.025, 10, 5, -0.40)))
T.SKINS["tex_ip_shelf_pale"] = ((212, 204, 176), (
    ((222, 214, 186), 0.30, 3, 3, 0.20), ((196, 186, 158), 0.15, 4, 6, -0.30), ((178, 142, 112), 0.02, 10, 5, -0.40)))
T.SKINS["tex_ip_shelf_green"] = ((176, 194, 168), (
    ((186, 202, 178), 0.30, 3, 3, 0.20), ((160, 178, 154), 0.18, 4, 6, -0.25), ((176, 150, 120), 0.02, 10, 5, -0.40)))
T.SKINS["tex_ip_counter_wood"] = ((148, 108, 68), (
    ((166, 124, 82), 0.30, 2, 50, 0.30), ((110, 78, 48), 0.24, 3, 40, -0.40), ((176, 160, 130), 0.06, 3, 8, 0.0)))
T.SKINS["tex_ip_panel"] = ((184, 168, 138), (
    ((194, 178, 148), 0.30, 3, 3, 0.20), ((166, 150, 122), 0.18, 4, 6, -0.25), ((166, 128, 98), 0.025, 8, 6, -0.40)))
T.SKINS["tex_ip_beige"] = ((142, 130, 108), (
    ((150, 138, 116), 0.30, 3, 3, 0.20), ((128, 118, 98), 0.20, 4, 4, -0.20), ((140, 104, 78), 0.02, 10, 4, -0.35)))
T.SKINS["tex_ip_zinc"] = ((166, 170, 166), (
    ((182, 186, 182), 0.30, 3, 10, 0.20), ((140, 144, 140), 0.20, 4, 10, -0.20), ((144, 100, 72), 0.06, 5, 8, -0.50)))
T.SKINS["tex_ip_engine"] = ((108, 90, 76), (
    ((122, 102, 86), 0.30, 3, 3, 0.20), ((84, 70, 58), 0.22, 4, 4, -0.25), ((140, 96, 66), 0.05, 6, 6, -0.40)))

RUBBER_L = (11, 2)
CARD = (13, 2)


# ---------------------------------------------------------------- shapes

def bx(name, xs, ys, zs, color, bevel=0.0):
    """A box from its extents (x0, x1), (y0, y1), (z0, z1)."""
    return C.block(name, ((xs[0] + xs[1]) / 2, (ys[0] + ys[1]) / 2, (zs[0] + zs[1]) / 2),
                   (xs[1] - xs[0], ys[1] - ys[0], zs[1] - zs[0]), color, bevel)


def group(parts, name, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Joins parts built round a local origin (a hinge, a pivot), then turns the lot (Euler degrees) and moves it to pos."""
    ob = C.join_all(name, parts)
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.location = pos
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return ob


def loft(name, rings, color, caps=True):
    bm = bmesh.new()
    skin(bm, rings, caps=caps)
    return obj(name, bm, color)


def rr(hx, hy, ch, c=(0.0, 0.0)):
    """A rectangle (half sizes hx, hy) with chamfered corners, 8 points, as 2D."""
    return [(c[0] + a, c[1] + b) for a, b in ((-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
                                              (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch))]


def shell(name, outer, inner, t0, t1, ti0, mapf, color):
    """A hollow tub open at t1: the outer outline from t0 to t1, the rim, the inner outline down to its floor at ti0.
    outline = 2D points, mapf(a, b, t) places one in 3D (so the tub can open along any axis)."""
    bm = bmesh.new()
    ring = lambda pts, t: [bm.verts.new(mapf(a, b, t)) for a, b in pts]
    o0, o1, i1, i0 = ring(outer, t0), ring(outer, t1), ring(inner, t1), ring(inner, ti0)
    n = len(outer)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((o0[k], o0[j], o1[j], o1[k]))
        bm.faces.new((o1[k], o1[j], i1[j], i1[k]))
        bm.faces.new((i1[k], i1[j], i0[j], i0[k]))
    bm.faces.new(o0)
    bm.faces.new(i0)
    return obj(name, bm, color)


def paint(ob, pick):
    """Re-colours faces: pick(face) returns a palette cell or None."""
    uv = ob.data.uv_layers["UVMap"].data
    for f in ob.data.polygons:
        c = pick(f)
        if c:
            u, v = (c[0] * 16 + 8) / 256, 1 - (c[1] * 16 + 8) / 256
            for i in f.loop_indices:
                uv[i].uv = (u, v)


def carton(name, x, y, z0, w, d, h, yaw=0.0, open_=False):
    """A cardboard box standing on z0; open: two flaps lifted at the long sides."""
    parts = [solid(name, (x, y, z0 + h / 2), (w, d, h), CARD, rot=(0, 0, yaw))]
    if open_:                                                           # (an open box is built with yaw = 0)
        for s in (-1, 1):
            parts.append(C.beam(f"{name}_flap{s}", (x, y + s * d / 2, z0 + h), (x, y + s * (d / 2 + .06), z0 + h + .1), w, .004,
                                CARD, up=(0, 1, 0)))
    return parts


# ---------------------------------------------------------------- build driver

def recentre_z(ob):
    """Lowest point on z = 0 (x and y stay where the model put them: the body footprint is centred by construction)."""
    lo = min(v.co.z for v in ob.data.vertices)
    ob.data.transform(Matrix.Translation((0, 0, -lo)))
    ob.data.update()


def recentre_xy(ob):
    """Footprint centred on x and y by the bounds of the whole mesh (for props whose handle or arm is part of the footprint)."""
    vs = [v.co for v in ob.data.vertices]
    cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2
    cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
    ob.data.transform(Matrix.Translation((-cx, -cy, 0)))
    ob.data.update()


def build(short, builder, skin_of, hero=(1.0, 1.3, .7), lift=True, centre=False):
    """lift: lowest point on z = 0 (off for wall-mounted pieces); centre: also centre x and y on the bounds."""
    out_id = "prop_common_" + short
    C.clear()
    ob = builder()
    ob.name = ob.data.name = out_id
    if lift:
        recentre_z(ob)
    if centre:
        recentre_xy(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    if skin_of:
        T.apply(ob, skin_of, WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=hero)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", hero),
                   ("hero2", (-hero[0], -hero[1], hero[2]))):
        small_render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def small_render(path, direction, bounds):
    """C.render with a smaller minimum frame so small props fill the picture."""
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .15)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size * 1.05
    cam.location = centre + d * (size * 2 + 3)
    cam.data.clip_end = size * 6 + 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.55, 0.6, 0.66)
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


C.render = small_render                                                                         # C.finish renders through this too
