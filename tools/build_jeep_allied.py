"""Open 1/4-ton allied utility jeep (vehicle_jeep_allied), built from the designer's four-view sheet with the vehicle method
(docs/superpowers/specs/art/props-common-set-design.md, "Vehicles"). The frame, running gear, tub, fenders, hood and wheels
are in jeep_allied_body.py; windscreen, dash, seats, cans, lamps and markers in jeep_allied_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_jeep_allied.py -- <stage>
Stages: 1 frame, running gear and wheels, 2 body, 3 windscreen, dash, seats and steering, 4 trim (everything), 8 = 4 plus the
game files. Writes the work .blend and review renders to .superpowers/vehicle-work/jeep_allied/ (not committed); stage 8
also writes the game files of vehicle_jeep_allied (sedan_export.py).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sedan as base  # noqa: E402  (puts vehicle_lib on the path; palette, camera and render helpers)
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402
import jeep_allied_body as body  # noqa: E402
import jeep_allied_trim as trim  # noqa: E402
import jeep_allied_skins as skins  # noqa: E402

STAGE = base.STAGE
ROOT = os.getcwd()
REF = os.path.join(ROOT, ".superpowers", "vehicle-ref", "vehicle_jeep_allied.webp")
OUT = os.path.join(ROOT, ".superpowers", "vehicle-work", "jeep_allied")
PREFIX, COLLECTION = "JPA_", "Vehicle Jeep Allied"
base.VARIANT = "burnt"                      # the review renders show textures (the tyres have one)

# ==== numbers (metres), measured from the sheet: side view 190 px/m, front and rear 1.57 m wide =======================
PX = 190.0
PIECES = []
CELLS = dict(base.CELLS, Paint=(0, 0), PaintDark=(0, 1), Fade=(0, 2), Rust=(4, 0), RustDark=(7, 1), Dirt=(13, 1),
             Can=(3, 0), Wood=(7, 0), Seat=(2, 0), SeatDark=(13, 1), Floor=(0, 1), Rim=(0, 0), Hubcap=(6, 1),
             Gauge=(10, 2))
AXLE_F, AXLE_R = 1.147, -0.95               # wheelbase 2.10
HUB_Z, TRACK_X = 0.34, 0.68                 # wheel radius, wheel centre from the middle
ARCH_R = 0.385
NOSE, HOOD_Y0 = 1.465, 0.59                # grille face, hood hinge
DIFF_F, DIFF_R = -0.12, 0.11
SIDES = 14                                  # 14: a corner of the tyre is at the bottom, on the ground
TYRE = ((-0.075, 0.215), (-0.106, 0.285), (-0.062, HUB_Z), (0.062, HUB_Z), (0.106, 0.285), (0.075, 0.215))
TYRE_V = (0.0, 0.16, 0.32, 0.68, 0.84, 1.0)
RIM = ((0.070, 0.212), (0.092, 0.205), (0.066, 0.120), (0.088, 0.0))
SPARE = (0.25, -1.595, 0.90)
WHEEL_C, WHEEL_TILT = (-0.36, 0.02, 1.13), 46.0
RAKE, SCREEN_BASE, SCREEN_TOP = 15.5, (0.30, 1.025), 1.56
MOVING = ("Hood", "Windscreen", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR", "SteeringWheel")


def mats(*names):
    return [(n, base.pal(*CELLS[n])) for n in names]


def shop(*names):
    return W.Workshop(mats(*names), 31)


def piece(w, name, origin=None):
    ob, r = w.build(PREFIX + name, COLLECTION)
    if origin:
        V.set_origin(ob, origin)
    PIECES.append((ob, r))
    return ob


# ==== the sheet as image empties in real scale (local only) ==========================================================
XK = 190.0 / 171.0                          # the front, rear and top views are drawn wider than the side view: 1.57 m
# view: name, sheet x of the middle line, sheet y of the ground (or middle line), rotation, fixed axis, its value, sign
SHEET = (("Side", 396.0, 432.5, (90, 0, -90), 0, 2.5, -1), ("Front", 941.7, 432.3, (90, 0, 180), 1, -2.8, -1),
         ("Rear", 942.3, 790.0, (90, 0, 0), 1, 2.8, 1))


def gauge():
    if not os.path.exists(REF):
        return
    img = bpy.data.images.load(REF)
    w, h = img.size
    col = V.collection(COLLECTION)
    for name, px, ground, rot, axis, value, sign in SHEET:
        e = bpy.data.objects.new(PREFIX + "Gauge_" + name, None)
        e.empty_display_type, e.data = "IMAGE", img
        e.empty_display_size = max(w, h) / PX
        loc = [0.0, 0.0, -(h / 2 - ground) / PX]
        loc[axis], loc[1 - axis] = value, -sign * (px - w / 2) / PX
        e.location, e.rotation_euler = loc, [math.radians(a) for a in rot]
        if name != "Side":
            e.scale = (XK, 1, 1)
        e.hide_render = True
        col.objects.link(e)


# ==== overlays: the model drawn half transparent over a crop of the sheet ===========================================
K = 3                                       # render pixels per sheet pixel
# name, crop box (sheet px x, y, w, h), horizontal stretch of the crop, camera view
OVERLAYS = (("over_side", (60, 120, 680, 320), 1.0, "side"), ("over_front", (790, 120, 310, 320), XK, "front"),
            ("over_rear", (780, 495, 320, 305), XK, "rear"), ("over_top", (60, 495, 680, 305), 1.0, "top"))
CENTRE = {"front": 941.7, "rear": 942.3, "top": 654.0}


def camera_for(view, box, kx):
    x0, y0, w, h = box
    sx, sy = x0 + w / 2, y0 + h / 2
    if view == "side":
        return base.camera("cam", (-10, (396 - sx) / PX, (432.5 - sy) / PX), (90, 0, -90), w * K / (PX * K), (w * K, h * K))
    if view == "front":
        return base.camera("cam", (-(sx - CENTRE["front"]) / PX * kx, 10, (432.3 - sy) / PX), (90, 0, 180),
                           max(w * kx, h) / PX, (round(w * kx * K), h * K))
    if view == "rear":
        return base.camera("cam", ((sx - CENTRE["rear"]) / PX * kx, -10, (790 - sy) / PX), (90, 0, 0),
                           max(w * kx, h) / PX, (round(w * kx * K), h * K))
    return base.camera("cam", ((CENTRE["top"] - sy) / PX * XK, (396 - sx) / PX, 10), (0, 0, -90), w / PX,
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


def review():
    shot = lambda n: os.path.join(OUT, f"s{min(STAGE, 4)}_{n}.png")
    centre = Vector((0, 0, 0.7))
    base.view(centre, -35, 22, 4.0, (1400, 900), shot("front34"))
    base.view(centre, 145, 22, 4.0, (1400, 900), shot("rear34"))
    base.view(centre, -90, 2, 3.9, (1400, 760), shot("side"))
    base.view(centre, 0, 2, 2.2, (900, 800), shot("front"))
    base.view(centre, 180, 2, 2.2, (900, 800), shot("rear"))
    base.view(Vector((0, 0, 0.3)), -35, -50, 4.0, (1400, 900), shot("under"))
    base.view(Vector((0, 0, 0.6)), 0, 89, 3.9, (800, 1400), shot("top"))
    for name, box, kx, view in OVERLAYS:
        overlay(name, box, kx, view, shot(name))
    parts = [bpy.data.objects[PREFIX + p] for p in ("Hood", "Windscreen") if PREFIX + p in bpy.data.objects]
    for o, deg in zip(parts, (55, -80)):                                       # open: hood up, windscreen folded forward
        o.rotation_euler.x = math.radians(deg)
    base.view(Vector((0, 0.6, 0.8)), -50, 30, 3.0, (1400, 900), shot("open"))
    for o in parts:
        o.rotation_euler.x = 0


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


def clipping():
    """Moving parts that cut through the fixed parts, and loose solids that touch nothing."""
    bpy.context.view_layer.update()
    names = [o.name for o, _ in PIECES if o.type == "MESH" and "Glass" not in o.name]
    solids = [(n, co, t) for n in names for co, t in loose(bpy.data.objects[n])]
    moving = tuple(PREFIX + m for m in MOVING)
    fixed = [s for s in solids if s[0] not in moving]
    for n in moving:
        for nn, co, t in solids:
            if nn != n:
                continue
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
    for c in ("FL", "FR", "RL", "RR"):
        o = bpy.data.objects[PREFIX + "Wheel_" + c]
        low = min((o.matrix_world @ v.co).z for v in o.data.vertices)
        print("WHEEL", c, "pivot", [round(x, 3) for x in o.location], "lowest z %.4f" % low)


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    gauge()
    me = types.SimpleNamespace(**{**vars(base), **globals()})                 # what the other two modules share
    me.PREFIX, me.CELLS, me.os, me.ROOT = PREFIX, CELLS, os, ROOT
    skins.dusty_tyre(OUT)
    body.chassis(me)
    body.running_gear(me)
    body.wheels(me)
    if STAGE >= 2:
        body.tub(me)
        body.fenders(me)
        body.grille(me)
        body.engine(me)
        body.hood(me)
    if STAGE >= 3:
        trim.windscreen(me)
        trim.dash(me)
        trim.steering(me)
        trim.seats(me)
        trim.markers(me)
    if STAGE >= 4:
        trim.cans(me)
        trim.tools(me)
        trim.lamps(me)
        trim.bumpers(me)
    skins.apply([o for o in {o.name: o for o, _ in PIECES}.values()], OUT)
    checks = list({o.name: (o, r) for o, r in PIECES}.values())
    checks = [(o, V.check_object(o)) for o, _ in checks]
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    stats(checks)
    if STAGE >= 3:
        clipping()
    review()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "jeep_allied_work.blend"))
    if STAGE >= 8:
        import sedan_export                                                   # changes the scene: last
        sedan_export.run(me, "vehicle_jeep_allied", MOVING, "jeep_allied")
    print("DONE", OUT)


if __name__ == "__main__":
    main()
