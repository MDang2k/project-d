"""Eastern-bloc off-road utility jeep with a canvas top (vehicle_jeep_east), built from the designer's four-view sheet. Same
method as build_van.py, whose shared corner parts, checks and review renders it reuses with its own numbers: chassis,
solid axles with leaf springs and wheels here, the body in jeep_east_body.py, the canvas top and spare in
jeep_east_top.py, glass, lamps, trim and interior in jeep_east_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_jeep_east.py -- <stage>
Stages: 1 chassis, 2 running gear, 3 wheels, 4 body and doors, 5 canvas top and spare, 6 trim, 7 interior, 8 export.
Writes the work .blend and review renders to .superpowers/vehicle-work/jeep_east/ (not committed). Stage 8 also writes the
game files of vehicle_jeep_east (sedan_export.py).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_small as C  # noqa: E402  (shared checks and renders)
import jeep_east_body  # noqa: E402
import jeep_east_skins  # noqa: E402
import jeep_east_top  # noqa: E402
import jeep_east_trim  # noqa: E402
import tyre_tread  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402

base = C.base
mats, piece = C.mats, C.piece
STAGE = base.STAGE
NAME = "jeep_east"

# ==== numbers (metres), measured from the sheet: 4.0 long (spare +0.14), 1.71 wide body, 1.96 high ====================
C.REF = os.path.join(C.ROOT, ".superpowers", "vehicle-work", NAME, "ref.png")      # the sheet converted to png, local only
C.OUT = os.path.join(C.ROOT, ".superpowers", "vehicle-work", NAME)
C.PREFIX, C.COLLECTION, C.PX = "JPE_", "Vehicle Jeep East", 160.0
C.CELLS = dict(base.CELLS, Paint=(0, 2), Fade=(3, 0), Rust=(4, 0), RustD=(7, 0), Canvas=(13, 1), CanvasD=(2, 1), Strap=(0, 1),
               Rim=(0, 0), Hubcap=(5, 0), Wood=(4, 2), Mirror=(14, 1))
C.AXLE_F, C.AXLE_R = AXLE_F, AXLE_R = 1.31, -1.18                       # wheelbase 2.49
C.WHEEL_R, C.WHEEL_W, C.TRACK = WHEEL_R, WHEEL_W, TRACK = 0.37, 0.24, 1.41
C.HUB_X = HUB_X = TRACK / 2 - WHEEL_W / 2
C.KINGPIN_X = KINGPIN_X = HUB_X - 0.05
HUB_Z = WHEEL_R
TYRE = [(-0.115, 0.265), (-0.122, 0.330), (-0.104, 0.370), (0.104, 0.370), (0.122, 0.330), (0.115, 0.270), (0.085, 0.215)]
TYRE_V = (0.0, 0.07, 0.22, 0.78, 0.93, 1.0, 1.0)                       # where each profile point sits across the tread texture
RIM = [(0.060, 0.224), (0.098, 0.232), (0.094, 0.205), (0.076, 0.186), (0.086, 0.128), (0.104, 0.120), (0.104, 0.0)]
HUB = [(0.096, 0.088), (0.118, 0.080), (0.122, 0.0)]
SIDES = 12

SHEET = (("Side", 408.75, 432.0, (90, 0, -90), 0, 2.5, -1), ("Front", 949.0, 431.7, (90, 0, 180), 1, -2.8, -1),
         ("Rear", 949.0, 810.0, (90, 0, 0), 1, 2.8, 1))
OVERLAYS = (("over_side", (70, 100, 700, 335), (-10, (408.75 - 420) / 160, (432 - 267.5) / 160), (90, 0, -90)),
            ("over_front", (800, 100, 300, 340), (-(950 - 949) / 160, 10, (431.7 - 270) / 160), (90, 0, 180)),
            ("over_rear", (800, 495, 300, 330), ((950 - 949) / 160, -10, (810 - 660) / 160), (90, 0, 0)),
            ("over_top", (70, 495, 700, 320), ((658 - 655) / 160, (408.75 - 420) / 160, 10), (0, 0, -90)))
POSES = (("Door_FL", "z", -55), ("Door_FR", "z", 55), ("Door_RL", "z", -50), ("Door_RR", "z", 50), ("Hood", "x", 62))
CLOSEUPS = (("bay", (0, 1.2, 0.8), -55, 52, 2.0), ("cargo", (0, -1.2, 1.0), 160, 38, 2.6))
AREAS = (("bay", 0.50, (0.78, 1.80), 0.45), ("cargo", 0.45, (-1.80, -1.10), 0.40))
MOVING = ("Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR", "SteeringWheel")


# ==== chassis ========================================================================================================
def chassis():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):                                                                       # ladder rails
        c.bar((s * 0.40, 1.80, 0.37), (s * 0.40, -1.86, 0.37), (0.08, 0.12), "Chassis", chamfer=0.0)
    for y, width in ((1.84, 0.80), (1.00, 0.80), (0.10, 0.80), (-0.95, 0.80), (-1.82, 0.80)):
        c.box((0, y, 0.385), (width, 0.07, 0.08), "Chassis", chamfer=0.0)                   # cross members
    for s in (-1, 1):
        c.bar((s * 0.40, 1.84, 0.54), (s * 0.40, 1.84, 0.40), (0.08, 0.07), "Chassis", chamfer=0.0)   # bumper brackets
        c.bar((s * 0.40, -1.84, 0.50), (s * 0.40, -1.84, 0.40), (0.08, 0.07), "Chassis", chamfer=0.0)
    return [piece(c, "Chassis")]


# ==== solid axles with leaf springs, driveline, engine and exhaust ===================================================
def leaf(w, s, y, length, z):
    """Leaf pack on one side: three leaves, U-bolt plate, eyes."""
    for k, half in enumerate((length, length * 0.62)):
        w.box((s * 0.505, y, z - k * 0.017), (0.062, half, 0.015), "Metal", chamfer=0.0)
    w.box((s * 0.505, y, z - 0.07), (0.085, 0.13, 0.035), "Axle")
    for dy in (-length / 2, length / 2):
        w.cylinder((s * 0.505, y + dy, z + 0.008), 0.018, 0.062, "Axle", sides=6, rot=(0, 90, 0))


def axle_beam(w, y, z0):
    w.cylinder((0, y, z0), 0.040, 2 * (HUB_X - 0.07), "Axle", sides=8, rot=(0, 90, 0))
    for s in (-1, 1):
        leaf(w, s, y, 1.0, z0 + 0.075)
        w.bar((s * 0.50, y - 0.10, z0 - 0.02), (s * 0.47, y - 0.12, 0.395), (0.03, 0.03), "Damper", chamfer=0.0)   # damper


def running_gear():
    out = []
    y = AXLE_F
    f = W.Workshop(mats("Axle", "Metal", "Damper", "Rubber", "Chassis"), 21)
    axle_beam(f, y, 0.36)
    f.lathe([(-0.13, 0.05), (-0.085, 0.115), (0.0, 0.135), (0.085, 0.115), (0.13, 0.05)], "Axle", sides=8, rot=(0, 90, 0),
            pos=(0.19, y, 0.36))                                                           # front differential
    f.cylinder((0.19, y + 0.12, 0.40), 0.055, 0.12, "Axle", sides=8, rot=(90, 0, 0))
    f.cylinder((0, y - 0.20, 0.34), 0.016, 1.04, "Metal", sides=6, rot=(0, 90, 0))         # track rod
    f.bar((0.19, y - 0.04, 0.46), (0.18, y - 0.72, 0.52), (0.04, 0.04), "Metal", chamfer=0.0)   # front propeller shaft
    out.append(piece(f, "FrontAxle"))
    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal"), 22)
        k.bar((s * KINGPIN_X, y, 0.28), (s * KINGPIN_X, y, 0.46), (0.07, 0.08), "Axle", chamfer=0.0, extra=0.01)
        k.cylinder((s * (KINGPIN_X + 0.01), y, HUB_Z), 0.045, 0.09, "Metal", sides=8, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, y, 0.34), (s * (KINGPIN_X - 0.06), y - 0.20, 0.34), (0.03, 0.026), "Axle", chamfer=0.0)
        C.hub(k, s, y)
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, y, HUB_Z)))

    a = W.Workshop(mats("Axle", "Metal", "Damper"), 23)
    axle_beam(a, AXLE_R, 0.37)
    a.lathe([(-0.15, 0.05), (-0.10, 0.12), (0.0, 0.145), (0.10, 0.12), (0.15, 0.05)], "Axle", sides=8, rot=(0, 90, 0),
            pos=(0.0, AXLE_R, 0.37))                                                       # differential
    a.cylinder((0.0, AXLE_R + 0.14, 0.40), 0.055, 0.14, "Axle", sides=8, rot=(90, 0, 0))   # pinion
    for s in (-1, 1):
        C.hub(a, s, AXLE_R)
    out.append(piece(a, "RearAxle", origin=(0, AXLE_R, HUB_Z)))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis", "Tank", "Rubber"), 24)
    d.box((0, 1.18, 0.70), (0.50, 0.58, 0.36), "Engine", chamfer=0.04)                     # four-cylinder block
    d.box((0, 1.18, 0.93), (0.34, 0.50, 0.10), "Chassis", chamfer=0.03)                    # valve cover
    d.box((0, 1.52, 0.72), (0.20, 0.10, 0.26), "Metal", chamfer=0.02)                      # fan and pulley
    d.cylinder((0, 1.56, 0.74), 0.15, 0.04, "Metal", sides=8, rot=(90, 0, 0))
    d.box((0, 1.76, 0.82), (0.66, 0.07, 0.52), "Chassis", chamfer=0.01)                    # radiator
    d.cylinder((-0.20, 0.98, 1.02), 0.085, 0.10, "Metal", sides=10)                        # air cleaner
    d.box((0.46, 1.45, 0.62), (0.15, 0.22, 0.20), "Chassis")                               # battery
    d.box((0, 0.58, 0.60), (0.36, 0.36, 0.28), "Axle", chamfer=0.04)                       # gearbox
    d.box((0, 0.10, 0.48), (0.30, 0.42, 0.22), "Axle", chamfer=0.04)                       # transfer case
    d.bar((0.02, -0.12, 0.45), (0.0, AXLE_R + 0.12, 0.40), (0.06, 0.06), "Metal", chamfer=0.0)    # rear propeller shaft
    d.box((0.34, -0.45, 0.34), (0.50, 0.80, 0.13), "Tank", chamfer=0.02)                   # fuel tank
    for yy in (-0.12, -0.78):
        d.box((0.34, yy, 0.34), (0.52, 0.03, 0.15), "Chassis")
    out.append(piece(d, "Drivetrain"))
    e = W.Workshop(mats("Exhaust", "Metal"), 25)
    run = ((-0.28, 1.30, 0.60), (-0.30, 1.05, 0.34), (-0.30, -1.30, 0.30), (-0.30, -1.55, 0.34))
    for p0, p1 in zip(run, run[1:]):
        e.bar(p0, p1, (0.045, 0.045), "Exhaust", chamfer=0.0, extra=0.012)
    e.cylinder((-0.30, -1.50, 0.32), 0.08, 0.40, "Exhaust", sides=8, rot=(90, 0, 0))        # muffler
    e.cylinder((-0.30, -1.80, 0.33), 0.028, 0.14, "Metal", sides=8, rot=(90, 0, 0))         # tail pipe
    out.append(piece(e, "Exhaust"))
    return out


# ==== wheels =========================================================================================================
def wheel_parts(w, pos, turn):
    """Tyre, steel disc with dark slots, hub and nuts, axis along X (turn = (0, +-90, 0)) at pos."""
    w.lathe(TYRE, "Rubber", sides=SIDES, rot=turn, pos=pos)
    mark = w.mark()
    w.lathe(RIM, "Rim", sides=SIDES)                                           # built at the origin, painted, then moved
    verts, faces = w.since(mark)
    step = 2 * math.pi / SIDES
    for f in faces:
        c = f.calc_center_median()
        if RIM[3][1] < math.hypot(c.x, c.y) < RIM[2][1] + 0.01 and round(math.atan2(c.y, c.x) / step) % 2 == 0:
            w.paint([f], "Hubcap")
    w.move(verts, turn, pos)
    w.lathe(HUB, "Hubcap", sides=SIDES, rot=turn, pos=pos)


def wheels():
    out = []
    for side, s, y in (("FL", -1, AXLE_F), ("FR", 1, AXLE_F), ("RL", -1, AXLE_R), ("RR", 1, AXLE_R)):
        pos, turn = (s * TRACK / 2, y, HUB_Z), (0, 90 * s, 0)
        w = W.Workshop(mats("Rubber", "Rim", "Hubcap", "Metal"), 51)
        wheel_parts(w, pos, turn)
        ob, r = piece(w, "Wheel_" + side, origin=pos)
        ob.data.transform(Matrix.Rotation(math.pi / SIDES, 4, "X"))           # a corner of the tyre at the bottom, on the ground
        tyre_tread.wrap(ob, s, TYRE, TYRE_V, SIDES, C.OUT)
        V.parent_keep(ob, bpy.data.objects[C.PREFIX + ("Knuckle_" + side if side[0] == "F" else "RearAxle")])
        out.append((ob, r))
    tyre = bpy.data.materials.get("tex_tyre")
    if tyre:
        tyre.diffuse_color = (0.10, 0.10, 0.10, 1)
    return out


# ==== checks and review ==============================================================================================
def clipping(parts):
    """Mechanical parts and interior that cut through the shell or the inner walls (nothing should)."""
    bpy.context.view_layer.update()
    walls = [(n, co, t) for n in ("Body", "Structure") for co, t in C.loose(bpy.data.objects[C.PREFIX + n])]
    names = ["FrontAxle", "Knuckle_FL", "Knuckle_FR", "Drivetrain", "Exhaust", *parts]
    names += [n for n in ("Seats", "Dash", "SteeringWheel", "Door_FL", "Door_FR", "Door_RL", "Door_RR", "Spare")
              if bpy.data.objects.get(C.PREFIX + n)]
    names += [f"{k}_{c}" for k in ("Wheel",) for c in ("FL", "FR", "RL", "RR")]
    for n in names:
        for co, tree in C.loose(bpy.data.objects[C.PREFIX + n]):
            for wall, wco, wt in walls:
                pairs = tree.overlap(wt)
                if pairs:
                    print("CLIP", n, C.box(co), "in", wall, C.box(wco), len(pairs))


def lock():
    """The front wheel turned left and right against the body: how far before it touches."""
    from mathutils.bvhtree import BVHTree
    g = W.Workshop(mats("Chassis"), 45)
    g.cylinder((-TRACK / 2, AXLE_F, WHEEL_R), WHEEL_R, WHEEL_W, "Chassis", sides=16, rot=(0, 90, 0))
    one, _ = g.build(C.PREFIX + "Tmp_Lock", C.COLLECTION)
    fixed = [(n, co, t) for n in ("Body", "Structure", "Chassis") for co, t in C.loose(bpy.data.objects[C.PREFIX + n])]
    pivot = Vector((-KINGPIN_X, AXLE_F, 0))
    for deg in range(0, 41, 2):
        hit = []
        for a in (math.radians(deg), -math.radians(deg)):
            m = Matrix.Translation(pivot) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation(-pivot)
            tree = BVHTree.FromPolygons([m @ v.co for v in one.data.vertices], [list(f.vertices) for f in one.data.polygons])
            hit += [(n, C.box(co)) for n, co, f in fixed if tree.overlap(f)]
        if hit:
            print("LOCK front wheel touches the structure at", deg, "degrees", hit[:3])
            break
    else:
        print("LOCK clear to 40 degrees")
    V.remove(one)


def ground_check():
    low = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(C.PREFIX)
              and "Gauge" not in o.name and "glass" not in o.name.lower() for v in o.data.vertices)
    tyres = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.name.startswith(C.PREFIX + "Wheel_")
                for v in o.data.vertices)
    print("GROUND lowest point", round(low, 4), "lowest tyre point", round(tyres, 4))


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(C.OUT, exist_ok=True)
    V.collection(C.COLLECTION)
    C.gauge(SHEET)
    checks = chassis() if STAGE >= 1 else []
    if STAGE >= 2:
        checks += running_gear()
    if STAGE >= 3:
        checks += wheels()
    me = types.SimpleNamespace(**{**vars(C), **globals()})               # what the other modules share
    parts = ()
    if STAGE >= 4:
        checks += jeep_east_body.build(me)
        parts = ("Hood",)
    if STAGE >= 5:
        checks += jeep_east_top.build(me)
    if STAGE >= 6:
        checks += jeep_east_trim.build(me, interior_stage=STAGE >= 7)
    if STAGE >= 3:
        jeep_east_skins.apply(me, C.OUT)                                  # textures on the painted, canvas and steel faces
    checks = list({o.name: (o, r) for o, r in checks}.values())
    checks = [(o, V.check_object(o)) for o, _ in checks]                  # joins happen after the first check
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    if STAGE >= 4:
        clipping(parts)
        lock()
        C.see_through(("Hood",), AREAS, top=2.2) if STAGE >= 4 else None
    ground_check()
    review()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.OUT, "jeep_east_work.blend"))
    if STAGE >= 8:
        import sedan_export                                               # changes the scene: last
        me.PREFIX, me.CELLS = C.PREFIX, C.CELLS
        sedan_export.run(me, "vehicle_jeep_east", MOVING, "jeep_east")
    print("DONE", C.OUT)


def review():
    shot = lambda n: os.path.join(C.OUT, f"stage{STAGE}_{n}.png")
    centre = Vector((0, 0, 0.95))
    base.view(centre, -35, 22, 5.0, (1400, 900), shot("front34"))
    base.view(centre, 145, 22, 5.0, (1400, 900), shot("rear34"))
    base.view(centre, -90, 2, 4.6, (1400, 800), shot("side"))
    base.view(centre, 0, 2, 2.6, (900, 800), shot("front"))
    base.view(centre, 180, 2, 2.6, (900, 800), shot("rear"))
    base.view(Vector((0, 0, 0.3)), -35, -50, 5.0, (1400, 900), shot("under"))
    base.view(centre, -90, 89, 4.6, (1400, 700), shot("top"))
    for name, sheet_box, loc, rot in OVERLAYS:
        C.overlay(sheet_box, loc, rot, shot(name))
    if STAGE >= 4:
        moved = []
        for part, axis, deg in POSES:
            o = bpy.data.objects.get(C.PREFIX + part)
            if o:
                moved.append(o)
                setattr(o.rotation_euler, axis, math.radians(deg))
        base.view(centre, -45, 34, 5.6, (1400, 900), shot("open"))
        for name, target, az, el, size in CLOSEUPS:
            base.view(Vector(target), az, el, size, (1100, 800), shot(name))
        for o in moved:
            o.rotation_euler = (0, 0, 0)
    if bpy.data.objects.get("Cam_Driver"):
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        bpy.context.scene.collection.objects.link(cam)
        cam.data.lens, cam.data.clip_start = 16, 0.05
        cam.location = bpy.data.objects["Cam_Driver"].location
        cam.rotation_euler = (math.radians(80), 0, math.radians(-12))
        sc = bpy.context.scene
        sc.camera, sc.render.resolution_x, sc.render.resolution_y = cam, 1400, 900
        base.shoot(shot("driver"))
        bpy.data.objects.remove(cam)


def outlined(shoot_plain):
    def shoot(path, transparent=False):
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "SINGLE" if transparent else "TEXTURE"     # overlays: one loud colour over the sheet
        sc.display.shading.single_color = (1.0, 0.15, 0.75)
        sc.display.shading.show_cavity = True
        sc.display.shading.cavity_type = "BOTH"
        sc.display.shading.cavity_ridge_factor = 1.0
        sc.display.shading.cavity_valley_factor = 1.6
        sc.display.shading.show_object_outline = True
        sc.display.shading.show_shadows = not transparent
        sc.display.shading.shadow_intensity = 0.55
        sc.view_settings.view_transform = "Standard"
        sc.render.film_transparent = transparent
        if sc.world is None:
            sc.world = bpy.data.worlds.new("w")
        sc.world.color = (0.55, 0.6, 0.66)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
    return shoot


base.shoot_plain = base.shoot
base.shoot = outlined(base.shoot)


if __name__ == "__main__":
    main()
