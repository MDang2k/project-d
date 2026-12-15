"""Review renders and checks of the allied helicopter builds (tools/build_helicopter.py): the model drawn half transparent over
a crop of the designer's sheet (local only), views from every side, the rotor turned 45 degrees, the door slid back, and the
checks (bounds, closed meshes, parts that cut through each other, parts that float)."""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import helicopter_common as H
from helicopter_common import PX, PREFIX, base

STAGE = min(H.STAGE, 4)
K = 3                                       # render pixels per sheet pixel
XK = PX / 57.2                              # the front, rear and top views are drawn narrower: 3.2 m over the skids = 183 px
if H.WRECK:
    REF = os.path.join(H.ROOT, ".superpowers", "vehicle-ref", "vehicle_helicopter_wreck.webp")
    GROUND, FRONT_G, REAR_G, CENTRE_X, TOP_Y = 383.0, 383.0, 741.5, {"front": 973.0, "rear": 973.0}, 629.0
    SIDE_X = 298.0                           # sheet x of the model's middle (the middle of the fuselage)
else:
    REF = os.path.join(H.ROOT, ".superpowers", "vehicle-ref", "vehicle_helicopter_allied.webp")
    GROUND, FRONT_G, REAR_G, CENTRE_X, TOP_Y = 392.0, 393.0, 757.5, {"front": 980.0, "rear": 980.0}, 640.0
    SIDE_X = H.X0
CENTRE_X["top"] = SIDE_X
# name, crop box (sheet px x, y, w, h), horizontal stretch of the crop, camera view
OVERLAYS = (("over_side", (30, 110, 830, 300), 1.0, "side"), ("over_front", (840, 110, 280, 300), XK, "front"),
            ("over_rear", (840, 480, 280, 300), XK, "rear"), ("over_top", (30, 470, 830, 310), 1.0, "top"))
if H.WRECK:
    OVERLAYS = (("over_side", (30, 100, 830, 310), 1.0, "side"), ("over_front", (830, 100, 300, 310), XK, "front"),
                ("over_rear", (830, 470, 300, 310), XK, "rear"), ("over_top", (30, 470, 830, 310), 1.0, "top"))


def camera_for(view, box, kx):
    x0, y0, w, h = box
    sx, sy = x0 + w / 2, y0 + h / 2
    if view == "side":
        return base.camera("cam", (-14, (SIDE_X - sx) / PX, (GROUND - sy) / PX), (90, 0, -90), w / PX, (w * K, h * K))
    if view == "front":
        return base.camera("cam", (-(sx - CENTRE_X["front"]) / PX * kx, 14, (FRONT_G - sy) / PX), (90, 0, 180),
                           max(w * kx, h) / PX, (round(w * kx * K), h * K))
    if view == "rear":
        return base.camera("cam", ((sx - CENTRE_X["rear"]) / PX * kx, -14, (REAR_G - sy) / PX), (90, 0, 0),
                           max(w * kx, h) / PX, (round(w * kx * K), h * K))
    return base.camera("cam", ((TOP_Y - sy) / PX * XK, (SIDE_X - sx) / PX, 14), (0, 0, -90), w / PX,
                       (w * K, round(h * XK * K)))


def overlay(name, box, kx, view, path):
    if not os.path.exists(REF):
        return
    x0, y0, w, h = box
    cam = camera_for(view, box, kx)
    res = (bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y)
    base.shoot(path, transparent=True)
    bpy.data.objects.remove(cam)
    sheet = bpy.data.images.load(REF)
    sw, sh = sheet.size
    a = np.array(sheet.pixels[:], dtype=np.float32).reshape(sh, sw, 4)[::-1]
    crop = a[y0:y0 + h, x0:x0 + w]
    ow, oh = res
    ix = np.minimum((np.arange(ow) / (K * (kx if view in ("front", "rear") else 1.0))).astype(int), w - 1)
    iy = np.minimum((np.arange(oh) / (K * (XK if view == "top" else 1.0))).astype(int), h - 1)
    crop = crop[iy][:, ix]
    model = bpy.data.images.load(path)
    m = np.array(model.pixels[:], dtype=np.float32).reshape(oh, ow, 4)[::-1]
    alpha = m[..., 3:4] * 0.6
    out = crop.copy()
    out[..., :3] = crop[..., :3] * (1 - alpha) + m[..., :3] * alpha
    img = bpy.data.images.new("overlay", ow, oh, alpha=True)
    img.pixels[:] = out[::-1].ravel()
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)
    bpy.data.images.remove(model)


def review(centre=Vector((0, 0.8, 1.9)), scale=1.0, overlays=True):
    shot = lambda n: os.path.join(H.OUT, f"s{STAGE}_{n}.png")
    big = 15.0 * scale
    base.view(centre, -35, 22, big * 0.8, (1400, 900), shot("front34"))
    base.view(centre, 145, 22, big * 0.8, (1400, 900), shot("rear34"))
    base.view(centre, -90, 2, big * 1.05, (1600, 700), shot("side"))
    base.view(centre, 0, 2, 6.0 * scale + 2, (900, 800), shot("front"))
    base.view(centre, 180, 2, 6.0 * scale + 2, (900, 800), shot("rear"))
    base.view(Vector((0, 0, 0.3)), -35, -50, big * 0.7, (1400, 900), shot("under"))
    base.view(centre, 0, 89, big * 1.0, (1600, 700), shot("top"))
    base.view(Vector((0, 4.2, 1.5)), -60, 18, 6.5, (1400, 900), shot("cabin"))
    if overlays:
        for name, box, kx, view in OVERLAYS:
            overlay(name, box, kx, view, shot(name))


def spin_test(node="MainRotor", axis="z", deg=45):
    ob = bpy.data.objects.get(PREFIX + node)
    if not ob:
        return
    ob.rotation_euler["xyz".index(axis)] = math.radians(deg)
    return ob


# ==== checks =========================================================================================================
def loose(ob):
    """The separate solids of an object, each as (vertex positions, BVH tree) in world space."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen = set()
    for f0 in bm.faces:
        if f0 in seen:
            continue
        stack, faces = [f0], []
        seen.add(f0)
        while stack:
            f = stack.pop()
            faces.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        stack.append(g)
        verts = list({v for f in faces for v in f.verts})
        ix = {v: i for i, v in enumerate(verts)}
        co = [ob.matrix_world @ v.co for v in verts]
        yield co, BVHTree.FromPolygons(co, [[ix[v] for v in f.verts] for f in faces])
    bm.free()


def box(co):
    return " ".join(f"{a}{min(v[i] for v in co):.2f}:{max(v[i] for v in co):.2f}" for i, a in enumerate("xyz"))


def clipping(moving=H.MOVING, loose_ok=()):
    """Moving parts that cut through the fixed parts, and loose solids that touch nothing."""
    bpy.context.view_layer.update()
    names = [o.name for o, _ in H.PIECES if o.type == "MESH" and "Glass" not in o.name and o.name in bpy.data.objects]
    names = list(dict.fromkeys(names))
    solids = [(n, co, t) for n in names for co, t in loose(bpy.data.objects[n])]
    mv = tuple(PREFIX + m for m in moving)
    fixed = [s for s in solids if s[0] not in mv]
    for n in mv:
        for nn, co, t in solids:
            if nn == n:
                for fn, fco, ft in fixed:
                    if t.overlap(ft):
                        print("CLIP", n.removeprefix(PREFIX), box(co), "in", fn.removeprefix(PREFIX), box(fco))
    parent = list(range(len(solids)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, (n, co, t) in enumerate(solids):
        for j in range(i + 1, len(solids)):
            if t.overlap(solids[j][2]):
                parent[find(i)] = find(j)
    groups = {}
    for i in range(len(solids)):
        groups.setdefault(find(i), []).append(i)
    big = max(groups.values(), key=len)
    for g in groups.values():
        if g is not big:
            print("FLOATING", [(solids[i][0].removeprefix(PREFIX), box(solids[i][1])) for i in g][:3])
    print("SOLIDS", len(solids), "connected groups", len(groups))


def stats(checks):
    bpy.context.view_layer.update()
    allv = [o.matrix_world @ v.co for o, _ in checks for v in o.data.vertices]
    lo = Vector((min(v[i] for v in allv) for i in range(3)))
    hi = Vector((max(v[i] for v in allv) for i in range(3)))
    print("BOUNDS", [round(c, 3) for c in lo], [round(c, 3) for c in hi], "size %.3f x %.3f x %.3f" % tuple(hi - lo))
    for n in H.MOVING:
        o = bpy.data.objects.get(PREFIX + n)
        if o:
            print("PIVOT", n, [round(x, 3) for x in o.location])
