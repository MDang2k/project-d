"""Small two-door car with the engine at the back (vehicle_car_small), built from the designer's four-view sheet with the
same method as the sedan (build_sedan.py, whose helpers it reuses): chassis, suspension and wheels here, the body in
small_body.py, glass, lamps, trim and interior in small_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_small.py [-- <stage> [<variant>]]
Writes the work .blend and review renders to .superpowers/vehicle-work/small_<variant>/ (not committed). Stage 8 also
writes the game files of vehicle_car_small_<variant> (sedan_export.py). Variants: a olive (default), b brick red, burnt
(the wreck, small_burnt.py, from its own sheet).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sedan as base  # noqa: E402  (puts vehicle_lib on the path; coil, damper, camera and view helpers)
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402
import small_body  # noqa: E402
import small_trim  # noqa: E402
import small_burnt  # noqa: E402

PAINT = {"a": (3, 0), "b": (9, 0), "burnt": (7, 0)}      # palette cell of each variant
VARIANT = base.ARGS[1] if len(base.ARGS) > 1 else "a"
ROOT = os.getcwd()
REF = os.path.join(ROOT, ".superpowers", "vehicle-ref", "small.png" if VARIANT == "a" else f"small_{VARIANT}.png")
OUT = os.path.join(ROOT, ".superpowers", "vehicle-work", "small_" + VARIANT)
PREFIX = "SML_"
COLLECTION = "Vehicle Small"
PX = 182.0                              # sheet pixels per metre: the sheet's roof is 1.50 m

# ==== numbers (metres), measured from the sheet ======================================================================
AXLE_F, AXLE_R = 1.14, -0.94            # wheelbase 2.08
WHEEL_R, WHEEL_W, TRACK = 0.275, 0.17, 1.29
HUB_X = TRACK / 2 - WHEEL_W / 2         # inner face of the wheel
KINGPIN_X = HUB_X - 0.045
SPRING_F = ((0.32, AXLE_F, 0.265), (0.32, AXLE_F, 0.47))                    # under the boot floor
SPRING_R = ((0.40, AXLE_R, 0.285), (0.40, AXLE_R, 0.405))                   # under the rear floor
DAMPER_R = ((0.455, AXLE_R - 0.09, 0.265), (0.44, AXLE_R - 0.10, 0.405))
SIDES = 14
TYRE = [(-0.085, 0.220), (-0.055, WHEEL_R), (0.055, WHEEL_R), (0.085, 0.220), (0.062, 0.168)]
RIM = [(0.048, 0.162), (0.088, 0.170), (0.072, 0.142)]
HUBCAP = [(0.070, 0.132), (0.098, 0.100), (0.106, 0.052), (0.124, 0.040), (0.126, 0.0)]

CELLS = dict(base.CELLS, Paint=PAINT[VARIANT])
if VARIANT == "burnt":
    CELLS.update(small_burnt.CELLS)
base.COILS, base.COIL_R = 3, 0.046


def pal(col, row):
    return base.pal(col, row)


def mats(*names):
    return [(n, base.pal(*CELLS[n])) for n in names]


def piece(w, name, origin=None):
    ob, r = w.build(PREFIX + name, COLLECTION)
    if origin:
        V.set_origin(ob, origin)
    return ob, r


# ==== platform =======================================================================================================
def platform():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):
        c.bar((s * 0.30, 0.76, 0.265), (s * 0.30, 1.50, 0.265), (0.07, 0.08), "Chassis", chamfer=0.0)
        c.bar((s * 0.30, -0.56, 0.26), (s * 0.30, -1.47, 0.26), (0.07, 0.08), "Chassis", chamfer=0.0)
    for y, width in ((1.47, 0.62), (0.76, 1.18), (-0.57, 1.18), (-1.45, 0.62)):
        c.box((0, y, 0.262), (width, 0.06, 0.06), "Chassis")
    p = W.Workshop(mats("Floor", "Paint"), 12)
    p.box((0, 0.09, 0.248), (1.22, 1.34, 0.036), "Floor")                                     # cabin floor
    p.box((0, 0.09, 0.292), (0.13, 1.28, 0.056), "Floor")                                     # tunnel
    for s in (-1, 1):
        p.box((s * 0.628, 0.09, 0.272), (0.066, 1.36, 0.10), "Paint")                         # sills
    return [piece(c, "Chassis"), piece(p, "Platform")]


# ==== front axle, rear trailing arms, engine and exhaust ============================================================
def hub(w, s, y):
    w.cylinder((s * (HUB_X - 0.03), y, WHEEL_R), 0.10, 0.045, "Axle", sides=8, rot=(0, 90, 0))
    w.cylinder((s * (HUB_X - 0.002), y, WHEEL_R), 0.055, 0.025, "Metal", sides=6, rot=(0, 90, 0))


def running_gear():
    out = []
    f = W.Workshop(mats("Axle", "Metal", "Rubber"), 21)
    f.box((0, AXLE_F, 0.235), (0.52, 0.12, 0.055), "Axle")                                    # subframe
    for s in (-1, 1):
        for dy in (-0.11, 0.11):                                                              # lower wishbone
            f.bar((s * 0.24, AXLE_F + dy, 0.235), (s * (KINGPIN_X - 0.01), AXLE_F, 0.195), (0.036, 0.028), "Axle",
                  chamfer=0.0)
        f.box((s * 0.32, AXLE_F, 0.250), (0.11, 0.17, 0.02), "Axle")                          # spring seat
        f.bar((s * 0.30, AXLE_F - 0.11, 0.395), (s * (KINGPIN_X - 0.01), AXLE_F - 0.03, 0.385), (0.034, 0.028), "Axle",
              chamfer=0.0)                                                                    # upper arm, behind the coil
        f.bar((s * 0.30, AXLE_F - 0.11, 0.24), (s * 0.30, AXLE_F - 0.11, 0.40), (0.04, 0.04), "Axle", chamfer=0.0)
        f.cylinder((s * 0.32, 0.98, 0.31), 0.034, 0.07, "Rubber", sides=8, rot=(0, 90, 0))
        f.bar((s * 0.33, 0.98, 0.31), (s * (KINGPIN_X - 0.05), 1.01, 0.28), (0.018, 0.018), "Metal", chamfer=0.0)
    f.cylinder((0, 0.98, 0.31), 0.025, 0.66, "Metal", sides=8, rot=(0, 90, 0))                # steering rack
    out.append(piece(f, "FrontAxle"))

    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal"), 22)
        k.bar((s * KINGPIN_X, AXLE_F, 0.19), (s * KINGPIN_X, AXLE_F, 0.39), (0.045, 0.05), "Axle", chamfer=0.0, extra=0.01)
        k.cylinder((s * (KINGPIN_X + 0.01), AXLE_F, WHEEL_R), 0.026, 0.055, "Metal", sides=6, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, AXLE_F, 0.28), (s * (KINGPIN_X - 0.05), 1.01, 0.28), (0.03, 0.026), "Axle", chamfer=0.0)
        hub(k, s, AXLE_F)
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, AXLE_F, WHEEL_R)))

    for side, s in (("RL", -1), ("RR", 1)):
        a = W.Workshop(mats("Axle", "Metal"), 23)
        for foot in ((s * 0.36, -0.57, 0.265), (s * 0.20, -0.60, 0.265)):                     # trailing arm
            a.bar(foot, (s * (HUB_X - 0.06), AXLE_R, 0.255), (0.05, 0.03), "Axle", chamfer=0.0)
        a.box((s * 0.40, AXLE_R, 0.262), (0.12, 0.12, 0.022), "Axle")                         # spring seat
        a.box((s * 0.455, AXLE_R - 0.07, 0.252), (0.05, 0.09, 0.024), "Axle")                 # damper foot
        hub(a, s, AXLE_R)
        a.bar((s * 0.13, AXLE_R + 0.02, 0.30), (s * (HUB_X - 0.04), AXLE_R, WHEEL_R), (0.034, 0.034), "Metal",
              chamfer=0.0)                                                                    # drive shaft
        out.append(piece(a, "Arm_" + side, origin=(s * 0.30, -0.58, 0.265)))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis", "Tank"), 24)
    d.lathe([(-0.13, 0.055), (-0.04, 0.085), (0.08, 0.088), (0.13, 0.06)], "Axle", sides=8, rot=(-90, 0, 0),
            pos=(0, -0.93, 0.30))                                                             # transaxle
    d.bar((0, -1.04, 0.35), (0, -1.15, 0.37), (0.09, 0.09), "Chassis", chamfer=0.0)
    d.box((0, -1.25, 0.44), (0.34, 0.22, 0.22), "Engine", chamfer=0.035)                      # block
    d.box((0, -1.25, 0.58), (0.20, 0.20, 0.065), "Chassis", chamfer=0.025)                    # valve cover
    d.cylinder((0, -1.23, 0.66), 0.10, 0.065, "Engine", sides=10)                             # air filter
    d.box((0, -1.25, 0.312), (0.22, 0.19, 0.045), "Axle")                                     # sump
    d.cylinder((0, -1.385, 0.46), 0.095, 0.045, "Metal", sides=8, rot=(90, 0, 0))             # fan housing
    d.box((0.31, -1.30, 0.46), (0.07, 0.18, 0.22), "Metal")                                   # radiator
    d.bar((0.17, -1.30, 0.50), (0.28, -1.30, 0.50), (0.045, 0.045), "Chassis", chamfer=0.0)   # hose
    d.box((0, 1.34, 0.405), (0.46, 0.22, 0.13), "Tank", chamfer=0.02)                         # fuel tank, in front
    for y in (1.28, 1.40):
        d.box((0, y, 0.405), (0.48, 0.03, 0.142), "Chassis")
    out.append(piece(d, "Drivetrain"))

    e = W.Workshop(mats("Exhaust", "Metal"), 25)
    for p0, p1 in (((-0.12, -1.28, 0.34), (-0.12, -1.44, 0.325)), ((0.10, -1.28, 0.34), (0.10, -1.44, 0.325)),
                   ((-0.24, -1.485, 0.30), (-0.26, -1.64, 0.26))):
        e.bar(p0, p1, (0.04, 0.04), "Exhaust", chamfer=0.0, extra=0.012)
    e.cylinder((0, -1.48, 0.31), 0.052, 0.55, "Exhaust", sides=8, rot=(0, 90, 0))             # muffler
    e.cylinder((-0.265, -1.65, 0.257), 0.028, 0.06, "Metal", sides=8, rot=(90, 0, 0))         # tip
    out.append(piece(e, "Exhaust"))
    return out


def corners():
    """Springs, dampers and wheels."""
    out = []
    for side, s, front in (("FL", -1, True), ("FR", 1, True), ("RL", -1, False), ("RR", 1, False)):
        for kind, pts in (("Spring", SPRING_F if front else SPRING_R), ("Damper", SPRING_F if front else DAMPER_R)):
            p0, p1 = (Vector((s * q[0], q[1], q[2])) for q in pts)
            w = W.Workshop(mats("Spring", "Damper", "Metal"), 41)
            (base.coil if kind == "Spring" else base.damper)(w, p0, p1)
            out.append(piece(w, f"{kind}_{side}", origin=p1))
        y = AXLE_F if front else AXLE_R
        pos, turn = (s * TRACK / 2, y, WHEEL_R), (0, 90 * s, 0)                 # lathe axis (local z) points outwards
        w = W.Workshop(mats("Tyre", "Rim", "Hubcap", "Slot"), 51)
        if VARIANT == "burnt":
            small_burnt.wheel(types.SimpleNamespace(**globals()), w, pos, turn, s)
        else:
            for profile, mat in ((TYRE, "Tyre"), (RIM, "Rim"), (HUBCAP, "Hubcap")):
                w.lathe(profile, mat, sides=SIDES, rot=turn, pos=pos)
        ob, r = piece(w, "Wheel_" + side, origin=pos)
        V.parent_keep(ob, bpy.data.objects[PREFIX + ("Knuckle_" if front else "Arm_") + side])
        out.append((ob, r))
    return out


# ==== checks =========================================================================================================
def loose(ob):
    """The separate solids of an object, each as a BVH tree in world space."""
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


CORNER_PARTS = tuple(f"{k}_{c}" for k in ("Spring", "Damper", "Wheel") for c in ("FL", "FR", "RL", "RR"))


def clipping(parts=("Hood", "EngineLid", "Arm_RL", "Arm_RR"), walls=("Body", "Structure"), corners=CORNER_PARTS):
    """Mechanical and interior parts that cut through the shell or the inner walls (nothing should)."""
    bpy.context.view_layer.update()
    walls = [(n, co, t) for n in walls for co, t in loose(bpy.data.objects[PREFIX + n])]
    names = ["FrontAxle", "Knuckle_FL", "Knuckle_FR", "Drivetrain", "Exhaust", "Seats", "Dash", "SteeringWheel", "Door_L",
             "Door_R", *parts]
    names += corners
    for n in names:
        for co, tree in loose(bpy.data.objects[PREFIX + n]):
            for wall, wco, w in walls:
                pairs = tree.overlap(w)
                if pairs:                          # where: the middle of the wall faces involved
                    print("CLIP", n, box(co), "in", wall, box(wco), len(pairs))


def lock():
    g = W.Workshop(mats("Chassis"), 45)
    g.cylinder((-TRACK / 2, AXLE_F, WHEEL_R), WHEEL_R, WHEEL_W, "Chassis", sides=16, rot=(0, 90, 0))
    one, _ = g.build(PREFIX + "Tmp_Lock", COLLECTION)
    fixed = [(n, co, t) for n in ("Body", "Structure", "Chassis", "Spring_FL", "Platform")
             for co, t in loose(bpy.data.objects[PREFIX + n])]
    pivot = Vector((-KINGPIN_X, AXLE_F, 0))
    for deg in range(0, 41, 2):
        hit = []
        for a in (math.radians(deg), -math.radians(deg)):
            m = Matrix.Translation(pivot) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation(-pivot)
            tree = BVHTree.FromPolygons([m @ v.co for v in one.data.vertices], [list(f.vertices) for f in one.data.polygons])
            hit += [(n, box(co)) for n, co, f in fixed if tree.overlap(f)]
        if hit:
            print("LOCK front wheel touches the structure at", deg, "degrees", hit[:3])
            break
    else:
        print("LOCK clear to 40 degrees")
    V.remove(one)


# name, half width, y range, lowest z a ray may land on
BAYS = (("boot", 0.42, (0.84, 1.48), 0.40), ("bay", 0.34, (-1.48, -1.13), 0.20))


def see_through(lid_names=("Hood", "EngineLid"), areas=BAYS, top=2.0):
    """Straight down into both open compartments: every ray has to land on the car, above the ground and not on a tyre."""
    lids = [bpy.data.objects[PREFIX + n] for n in lid_names]
    for o in lids:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, xs, ys, floor in areas:
        bad = 0
        for x in np.linspace(-xs, xs, 55):
            for y in np.linspace(*ys, 40):
                hit, at, _, _, ob, _ = bpy.context.scene.ray_cast(dg, (x, y, top), (0, 0, -1))
                bad += not hit or at.z < floor or "Wheel_" in ob.name
        print("SEE-THROUGH", name, bad)
    for o in lids:
        o.hide_set(False)


# ==== review renders =================================================================================================
# view: sheet x of the car's middle, sheet y of the ground, rotation, fixed axis, its value, sign of sheet right
SHEET = (("Side", 379.5, 383, (90, 0, -90), 0, 2.5, -1), ("Front", 924, 383, (90, 0, 180), 1, -2.8, -1),
         ("Rear", 924, 768, (90, 0, 0), 1, 2.8, 1))


def gauge(views=SHEET):
    """The sheet as image empties in real scale (local only)."""
    if not os.path.exists(REF):
        return
    img = bpy.data.images.load(REF)
    w, h = img.size
    col = V.collection(COLLECTION)
    for name, px, ground, rot, axis, value, sign in views:
        e = bpy.data.objects.new(PREFIX + "Gauge_" + name, None)
        e.empty_display_type, e.data = "IMAGE", img
        e.empty_display_size = max(w, h) / PX
        loc = [0.0, 0.0, -(h / 2 - ground) / PX]
        loc[axis], loc[1 - axis] = value, -sign * (px - w / 2) / PX
        e.location, e.rotation_euler = loc, [math.radians(a) for a in rot]
        e.hide_render = True
        col.objects.link(e)


def overlay(box, loc, rot, path):
    """The model drawn half transparent over the part `box` (sheet pixels x, y, w, h) of the reference."""
    if not os.path.exists(REF):
        return
    x0, y0, w, h = box
    cam = base.camera("cam", loc, rot, max(w, h) / PX, (w * 3, h * 3))
    base.shoot(path, transparent=True)
    bpy.data.objects.remove(cam)
    sheet = bpy.data.images.load(REF)
    sw, sh = sheet.size
    a = np.array(sheet.pixels[:], dtype=np.float32).reshape(sh, sw, 4)[::-1]
    crop = np.repeat(np.repeat(a[y0:y0 + h, x0:x0 + w], 3, axis=0), 3, axis=1)
    model = bpy.data.images.load(path)
    m = np.array(model.pixels[:], dtype=np.float32).reshape(h * 3, w * 3, 4)[::-1]
    alpha = m[..., 3:4] * 0.6
    out = crop.copy()
    out[..., :3] = crop[..., :3] * (1 - alpha) + m[..., :3] * alpha
    img = bpy.data.images.new("overlay", w * 3, h * 3, alpha=True)
    img.pixels[:] = out[::-1].ravel()
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()


POSES = (("Door_L", "z", -55), ("Door_R", "z", 55), ("Hood", "x", 75), ("EngineLid", "x", -100))
CLOSEUPS = (("boot", (0, 1.15, 0.65), -55, 55, 1.9), ("bay", (0, -1.3, 0.55), 165, 48, 1.9))     # name, target, az, el, size


def overlays():
    """The renders over the reference: name, sheet box, camera location, rotation."""
    return (("over_side", (40, 90, 690, 310), (-10, (379.5 - 385) / PX, (383 - 245) / PX), (90, 0, -90)),
            ("over_front", (770, 90, 310, 310), (-(925 - 924) / PX, 10, (383 - 245) / PX), (90, 0, 180)),
            ("over_rear", (770, 480, 310, 310), ((925 - 924) / PX, -10, (768 - 635) / PX), (90, 0, 0)),
            ("over_top", (60, 480, 650, 300), ((382 - 385) / PX, (631 - 630) / PX, 10), (0, 0, -90)))


def review(poses=POSES, closeups=CLOSEUPS, over=None, zoom=1.0, height=0.6):
    shot = lambda n: os.path.join(OUT, n + ".png")
    centre = Vector((0, 0, height))
    base.view(centre, -35, 22, 4.4 * zoom, (1400, 900), shot("front34"))
    base.view(centre, 145, 22, 4.4 * zoom, (1400, 900), shot("rear34"))
    base.view(centre, -90, 2, 3.9 * zoom, (1400, 800), shot("side"))
    base.view(centre, 0, 2, 2.1 * zoom, (900, 800), shot("front"))
    base.view(centre, 180, 2, 2.1 * zoom, (900, 800), shot("rear"))
    base.view(Vector((0, 0, 0.3)), -35, -50, 4.4 * zoom, (1400, 900), shot("under"))
    for name, sheet_box, loc, rot in over or overlays():
        overlay(sheet_box, loc, rot, shot(name))
    moved = []
    for part, axis, deg in poses:
        o = bpy.data.objects[PREFIX + part]
        moved.append((o, o.location.copy()))
        if axis == "slide":                                             # a sliding door: deg is the way it travels
            o.location += Vector(deg)
        else:
            setattr(o.rotation_euler, axis, math.radians(deg))
    base.view(centre, -45, 34, 5.0 * zoom, (1400, 900), shot("open"))
    for name, target, az, el, size in closeups:
        base.view(Vector(target), az, el, size, (1100, 800), shot(name))
    for o, at in moved:
        o.rotation_euler, o.location = (0, 0, 0), at
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_start = 16, 0.05
    cam.location = bpy.data.objects["Cam_Driver"].location
    cam.rotation_euler = (math.radians(80), 0, math.radians(-12))
    sc = bpy.context.scene
    sc.camera, sc.render.resolution_x, sc.render.resolution_y = cam, 1400, 900
    base.shoot(shot("driver"))
    bpy.data.objects.remove(cam)


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    gauge()
    checks = platform() + running_gear() + corners()
    me = types.SimpleNamespace(**globals())                                # what the other two modules share
    checks += small_body.build(me)
    checks += small_trim.build(me)
    checks = list({o.name: (o, r) for o, r in checks}.values())
    if VARIANT == "burnt":
        checks = small_burnt.finish(me, checks)
    checks = [(o, V.check_object(o)) for o, _ in checks]                   # joins happen after the first check
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    clipping()
    lock()
    see_through()
    review()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "small_work.blend"))
    if base.STAGE >= 8:
        import sedan_export                                                # changes the scene: last
        sedan_export.run(me, "vehicle_car_small_" + VARIANT,
                         ("Door_L", "Door_R", "Hood", "EngineLid", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR",
                          "SteeringWheel"), "car_small")
    print("DONE", OUT)


if __name__ == "__main__":
    main()
