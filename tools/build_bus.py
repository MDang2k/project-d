"""Rear-engined evacuation bus (vehicle_bus_evac), built from the designer's four-view sheet. Same method as
build_small.py, whose checks and review renders it reuses with its own numbers; frame, axles, wheels and engine are here,
the body in bus_body.py, glass, lamps, trim and interior in bus_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_bus.py [-- <stage>]
Writes the work .blend and review renders to .superpowers/vehicle-work/bus/ (not committed). Stage 8 also writes the
game files of vehicle_bus_evac_a (sedan_export.py).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_small as C  # noqa: E402  (shared checks and renders)
import bus_body  # noqa: E402
import bus_trim  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402

base = C.base
mats, piece = C.mats, C.piece

# ==== numbers (metres), measured from the sheet: 9.1 long, 2.50 wide, 3.12 to the roof ===============================
# written over build_small's, which its shared functions read
C.REF = os.path.join(C.ROOT, ".superpowers", "vehicle-ref", "bus.png")
C.OUT = os.path.join(C.ROOT, ".superpowers", "vehicle-work", "bus")
C.PREFIX, C.COLLECTION, C.PX = "BUS_", "Vehicle Bus", 81.2
C.CELLS = dict(base.CELLS, Paint=(10, 0), Stripe=(9, 2), Plate=(10, 2), Bumper=(5, 0))
AXLE_F, AXLE_R = 2.43, -1.86
WHEEL_R, WHEEL_W, TRACK = 0.50, 0.29, 2.00
C.AXLE_F, C.AXLE_R, C.WHEEL_R, C.WHEEL_W, C.TRACK = AXLE_F, AXLE_R, WHEEL_R, WHEEL_W, TRACK
C.HUB_X = HUB_X = TRACK / 2 - WHEEL_W / 2
C.KINGPIN_X = KINGPIN_X = HUB_X - 0.050
DUAL = (0.780, 1.045)                                                        # rear tyre centres

# tyre, rim and hub by (along the axle, radius)
TYRE = [(-0.145, 0.390), (-0.100, WHEEL_R), (0.100, WHEEL_R), (0.145, 0.390), (0.106, 0.310)]
RIM = [(0.088, 0.300), (0.152, 0.310), (0.122, 0.262)]
HUB = [(0.118, 0.248), (0.140, 0.170), (0.126, 0.112), (0.188, 0.086), (0.194, 0.0)]

SHEET = (("Side", 431.5, 383.5, (90, 0, -90), 0, 3.6, -1), ("Front", 978.3, 383.6, (90, 0, 180), 1, -5.8, -1),
         ("Rear", 979.5, 757, (90, 0, 0), 1, 5.8, 1))
OVERLAYS = (("over_side", (45, 105, 775, 300), (-12, -1.0 / 81.2, 128.5 / 81.2), (90, 0, -90)),
            ("over_front", (845, 105, 270, 300), (-1.7 / 81.2, 12, 128.6 / 81.2), (90, 0, 180)),
            ("over_rear", (845, 480, 270, 300), (0.5 / 81.2, -12, 127.0 / 81.2), (90, 0, 0)),
            ("over_top", (55, 495, 760, 270), (0.0, -1.5 / 81.2, 12), (0, 0, -90)))
POSES = (("Door_L", "z", -65), ("Door_R", "z", 80), ("Door_R2", "z", -80), ("EngineLid", "x", -100),
         ("Locker_L1", "y", 95), ("Locker_L2", "y", 95), ("Locker_R1", "y", -95), ("Locker_R2", "y", -95))
CLOSEUPS = (("engine", (0, -4.2, 1.1), 158, 22, 3.2), ("cab", (-0.5, 3.4, 1.6), -62, 22, 3.4),
            ("door", (1.1, -2.9, 1.4), 72, 18, 3.6), ("right", (0, 0, 1.55), 90, 2, 9.8))
AREAS = (("cabin", 1.12, (-3.45, 4.05), 0.40),)
WHEELS = ("FL", "FR", "RL", "RR")
LIDS = ("EngineLid", "Locker_L1", "Locker_L2", "Locker_R1", "Locker_R2")
MOVING = ("Door_L", "Door_R", "Door_R2", *LIDS, "SteeringWheel", *("Wheel_" + c for c in WHEELS))


# ==== frame and what hangs on it =====================================================================================
def platform():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):
        c.box((s * 0.450, 0.400, 0.720), (0.100, 7.700, 0.140), "Chassis")                    # rails
    for y, width in ((4.10, 0.86), (3.00, 0.80), (1.40, 0.80), (0.00, 0.80), (-1.10, 0.80), (-2.70, 0.80), (-3.40, 0.90)):
        c.box((0, y, 0.720), (width, 0.110, 0.110), "Chassis")
    p = W.Workshop(mats("Tank", "Chassis", "Trim", "Metal"), 12)
    p.box((-0.250, 0.700, 0.500), (0.250, 1.100, 0.280), "Tank", chamfer=0.060)               # fuel tank
    for y in (0.35, 1.05):
        p.box((-0.250, y, 0.560), (0.280, 0.050, 0.320), "Chassis", chamfer=0.050)
    p.box((0.250, 0.900, 0.540), (0.240, 0.500, 0.220), "Chassis", chamfer=0.020)             # battery box
    for s in (-1, 1):
        for y in (1.23, 0.97):                                                                # boxes under the skirt
            p.box((s * 0.940, y, 0.374), (0.400, 0.240, 0.070), "Trim", chamfer=0.010)
        for y, x, width in ((AXLE_F - 0.64, 0.980, 0.360), (AXLE_R - 0.56, 0.910, 0.500)):    # mud flaps
            p.box((s * x, y, 0.440), (width, 0.025, 0.540), "Trim", chamfer=0.006)
            p.bar((s * 0.45, y, 0.700), (s * x, y, 0.700), (0.040, 0.040), "Chassis", chamfer=0.0)
    return [piece(c, "Chassis"), piece(p, "Platform")]


# ==== front axle, live rear axle, engine behind it and exhaust ======================================================
def running_gear():
    out = []
    y = AXLE_F
    f = W.Workshop(mats("Axle", "Metal"), 21)
    f.cylinder((0, y, WHEEL_R), 0.060, 1.52, "Axle", sides=8, rot=(0, 90, 0))
    f.cylinder((0, y - 0.22, 0.470), 0.025, 1.40, "Metal", sides=6, rot=(0, 90, 0))           # tie rod
    for s in (-1, 1):
        f.box((s * 0.500, y, 0.560), (0.120, 0.170, 0.040), "Axle")
    out.append(piece(f, "FrontAxle"))

    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal"), 22)
        k.bar((s * KINGPIN_X, y, 0.380), (s * KINGPIN_X, y, 0.640), (0.075, 0.090), "Axle", chamfer=0.0, extra=0.01)
        k.cylinder((s * (KINGPIN_X + 0.020), y, WHEEL_R), 0.055, 0.080, "Metal", sides=6, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, y, 0.470), (s * (KINGPIN_X - 0.085), y - 0.22, 0.470), (0.045, 0.040), "Axle", chamfer=0.0)
        k.cylinder((s * (HUB_X - 0.012), y, WHEEL_R), 0.190, 0.065, "Axle", sides=10, rot=(0, 90, 0))
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, y, WHEEL_R)))

    for end, y, x in (("F", AXLE_F, 0.500), ("R", AXLE_R, 0.555)):
        for side, s in (("L", -1), ("R", 1)):
            a = W.Workshop(mats("Spring", "Metal", "Chassis"), 26)
            for k, half in enumerate((0.330, 0.470, 0.620)):                                  # leaves, long one on top
                a.box((s * x, y, 0.590 + k * 0.024), (0.085, half * 2, 0.020), "Metal")
            for dy in (-0.600, 0.600):
                a.bar((s * x, y + dy, 0.640), (s * 0.470, y + dy, 0.700), (0.050, 0.050), "Chassis", chamfer=0.0)
            out.append(piece(a, "Spring_" + end + side, origin=(s * x, y, 0.70)))
            d = W.Workshop(mats("Damper", "Metal"), 27)
            base.damper(d, (s * 0.370, y - 0.20, 0.490), (s * 0.370, y - 0.26, 0.740))
            out.append(piece(d, "Damper_" + end + side, origin=(s * 0.37, y - 0.26, 0.74)))

    r = AXLE_R
    a = W.Workshop(mats("Axle", "Metal"), 23)
    a.cylinder((0, r, WHEEL_R), 0.072, 1.30, "Axle", sides=8, rot=(0, 90, 0))
    a.box((0, r, WHEEL_R), (0.360, 0.320, 0.300), "Axle", chamfer=0.095)
    for s in (-1, 1):
        a.cylinder((s * 0.665, r, WHEEL_R), 0.175, 0.055, "Axle", sides=10, rot=(0, 90, 0))
    out.append(piece(a, "Axle_R", origin=(0, r, WHEEL_R)))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis"), 24)                            # engine across the tail
    d.box((0, -4.000, 0.870), (0.760, 0.440, 0.460), "Engine", chamfer=0.050)                 # block
    d.box((0, -4.000, 1.150), (0.700, 0.260, 0.110), "Chassis", chamfer=0.030)                # rocker cover
    d.box((0, -4.000, 0.610), (0.520, 0.300, 0.080), "Axle", chamfer=0.020)                   # sump
    d.cylinder((-0.420, -4.000, 0.950), 0.190, 0.040, "Metal", sides=10, rot=(0, 90, 0))      # fan
    d.cylinder((-0.400, -4.000, 0.950), 0.055, 0.090, "Chassis", sides=8, rot=(0, 90, 0))
    d.box((-0.620, -4.000, 0.950), (0.090, 0.600, 0.620), "Chassis")                          # radiator
    d.cylinder((0.520, -4.050, 1.250), 0.120, 0.260, "Metal", sides=10)                       # air filter
    d.bar((0.52, -4.05, 1.12), (0.34, -4.02, 1.05), (0.070, 0.070), "Chassis", chamfer=0.0)
    for s in (-1, 1):                                                                         # engine mounts
        d.bar((s * 0.30, -4.00, 0.640), (s * 0.34, -4.00, 0.500), (0.080, 0.100), "Chassis", chamfer=0.0)
    d.box((0, -3.560, 0.640), (0.360, 0.440, 0.220), "Axle", chamfer=0.050)                   # clutch and gearbox
    d.box((0, -3.180, 0.610), (0.260, 0.340, 0.180), "Axle", chamfer=0.040)
    d.bar((0, -3.02, 0.600), (0, r - 0.15, 0.520), (0.085, 0.085), "Metal", chamfer=0.012)    # propeller shaft
    out.append(piece(d, "Drivetrain"))

    e = W.Workshop(mats("Exhaust", "Metal", "Chassis"), 25)
    run = ((0.300, -3.800, 0.640), (0.530, -3.600, 0.600), (0.530, -3.360, 0.440))          # down ahead of the bay
    for p0, p1 in zip(run, run[1:]):
        e.bar(p0, p1, (0.085, 0.085), "Exhaust", chamfer=0.018, extra=0.030)
    e.cylinder((0.530, -3.080, 0.420), 0.095, 0.560, "Metal", sides=10, rot=(90, 0, 0))       # silencer
    tail = ((0.530, -2.800, 0.420), (0.360, -2.620, 0.375), (0.360, -3.600, 0.370), (0.530, -4.420, 0.372))
    for p0, p1 in zip(tail, tail[1:]):                                                        # back under the bay floor
        e.bar(p0, p1, (0.072, 0.072), "Exhaust", chamfer=0.016, extra=0.026)
    e.cylinder((0.530, -4.490, 0.376), 0.052, 0.180, "Metal", sides=8, rot=(90, 0, 0))        # tip
    out.append(piece(e, "Exhaust"))
    return out


def wheels():
    """Single tyres in front, twin tyres at the back; one object per corner."""
    out = []
    for corner, s, y, host in (("FL", -1, AXLE_F, "Knuckle_FL"), ("FR", 1, AXLE_F, "Knuckle_FR"),
                               ("RL", -1, AXLE_R, "Axle_R"), ("RR", 1, AXLE_R, "Axle_R")):
        front = corner[0] == "F"
        w = W.Workshop(mats("Tyre", "Rim", "Hubcap", "Chassis"), 51)
        turn = (0, 90 * s, 0)                                               # lathe axis (local z) points outwards
        flat = 1.0 if front else 0.86                                       # twin tyres are narrower
        for k, x in enumerate((TRACK / 2,) if front else DUAL[::-1]):
            pos = (s * x, y, WHEEL_R)
            w.lathe([(a * flat, r) for a, r in TYRE], "Tyre", sides=14, rot=turn, pos=pos)
            if k == 0:
                w.lathe([(a * flat, r) for a, r in RIM], "Rim", sides=14, rot=turn, pos=pos)
                w.lathe([(a * flat, r) for a, r in HUB], "Hubcap", sides=14, rot=turn, pos=pos)
                for n in range(8):                                          # holes in the disc
                    a = math.radians(45 * n)
                    w.box((s * (x + 0.134 * flat), y + 0.206 * math.cos(a), WHEEL_R + 0.206 * math.sin(a)),
                          (0.020, 0.048, 0.048), "Chassis", chamfer=0.012)
        centre = (s * (TRACK / 2 if front else sum(DUAL) / 2), y, WHEEL_R)
        ob, r = piece(w, "Wheel_" + corner, origin=centre)
        V.parent_keep(ob, bpy.data.objects[C.PREFIX + host])
        out.append((ob, r))
    return out


def inside_view():
    """Down the aisle from behind the driver."""
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_start = 18, 0.05
    cam.location = (0.15, 3.25, 2.40)
    cam.rotation_euler = (Vector((0, -2.5, 1.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc = bpy.context.scene
    sc.camera, sc.render.resolution_x, sc.render.resolution_y = cam, 1400, 900
    base.shoot(os.path.join(C.OUT, "inside.png"))
    bpy.data.objects.remove(cam)


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(C.OUT, exist_ok=True)
    V.collection(C.COLLECTION)
    C.gauge(SHEET)
    checks = platform() + running_gear() + wheels()
    me = types.SimpleNamespace(**{**vars(C), **globals()})               # what the body and trim modules share
    checks += bus_body.build(me)
    checks += bus_trim.build(me)
    checks = list({o.name: (o, r) for o, r in checks}.values())
    checks = [(o, V.check_object(o)) for o, _ in checks]                  # joins happen after the first check
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    C.clipping((*LIDS, "Door_R2", "Axle_R", "Platform"),
               corners=[f"{k}_{c}" for k in ("Spring", "Damper", "Wheel") for c in WHEELS])
    C.lock()
    C.see_through(("EngineLid",), AREAS, top=2.4)
    C.review(POSES, CLOSEUPS, OVERLAYS, zoom=2.2, height=1.55)
    inside_view()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.OUT, "bus_work.blend"))
    if base.STAGE >= 8:
        import sedan_export                                               # changes the scene: last
        me.PREFIX, me.CELLS = C.PREFIX, C.CELLS
        sedan_export.run(me, "vehicle_bus_evac_a", MOVING, "bus_evac")
    print("DONE", C.OUT)


if __name__ == "__main__":
    main()
