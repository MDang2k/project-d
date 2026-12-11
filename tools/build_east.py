"""Small two-door estate car with the engine at the front (vehicle_car_east), built from the designer's four-view sheet.
Same method as build_small.py, whose corner parts, checks and review renders it reuses with its own numbers; the body is
in east_body.py, glass, lamps, trim and interior in east_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_east.py [-- <stage> [burnt]]
Writes the work .blend and review renders to .superpowers/vehicle-work/east/ or east_burnt/ (not committed). Stage 8
also writes the game files of vehicle_car_east_a or _burnt (sedan_export.py); burnt is the wreck (east_burnt.py).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import os
import sys
import types

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_small as C  # noqa: E402  (shared corner parts, checks and renders)
import east_body  # noqa: E402
import east_trim  # noqa: E402
import east_burnt  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402

base = C.base
mats, piece = C.mats, C.piece
VARIANT = base.ARGS[1] if len(base.ARGS) > 1 else "a"
NAME = "east_burnt" if VARIANT == "burnt" else "east"

# ==== numbers (metres), measured from the sheet: 3.50 long, 1.50 wide, 1.44 high =====================================
# written over build_small's, which its shared functions read
C.REF = os.path.join(C.ROOT, ".superpowers", "vehicle-ref", NAME + ".png")
C.OUT = os.path.join(C.ROOT, ".superpowers", "vehicle-work", NAME)
C.PREFIX, C.COLLECTION, C.PX = "EST_", "Vehicle Estate", 178.0
C.CELLS = dict(base.CELLS, Paint=(8, 2))
if VARIANT == "burnt":
    C.CELLS.update(east_burnt.CELLS, Paint=(7, 0))
C.AXLE_F, C.AXLE_R = AXLE_F, AXLE_R = 1.163, -0.904                     # wheelbase 2.07
C.WHEEL_R, C.WHEEL_W, C.TRACK = WHEEL_R, WHEEL_W, TRACK = 0.272, 0.165, 1.22
C.HUB_X = HUB_X = TRACK / 2 - WHEEL_W / 2
C.KINGPIN_X = KINGPIN_X = HUB_X - 0.045
C.SPRING_F = ((0.32, AXLE_F, 0.265), (0.32, AXLE_F, 0.455))               # under the engine bay floor
C.SPRING_R = ((0.36, AXLE_R, 0.285), (0.36, AXLE_R, 0.50))               # under the load floor
C.DAMPER_R = ((0.43, AXLE_R - 0.09, 0.265), (0.40, AXLE_R - 0.10, 0.50))

SHEET = (("Side", 390.5, 389, (90, 0, -90), 0, 2.5, -1), ("Front", 927.5, 389, (90, 0, 180), 1, -2.8, -1),
         ("Rear", 927.5, 759, (90, 0, 0), 1, 2.8, 1))
OVERLAYS = (("over_side", (60, 120, 660, 280), (-10, 0.5 / 178, 129 / 178), (90, 0, -90)),
            ("over_front", (775, 120, 305, 280), (0, 10, 129 / 178), (90, 0, 180)),
            ("over_rear", (775, 500, 305, 270), (0, -10, 124 / 178), (90, 0, 0)),
            ("over_top", (65, 485, 650, 290), (0, 2.5 / 178, 10), (0, 0, -90)))
POSES = (("Door_L", "z", -55), ("Door_R", "z", 55), ("Hood", "x", 65), ("Hatch", "x", -85))
CLOSEUPS = (("bay", (0, 1.2, 0.7), -55, 52, 1.9), ("cargo", (0, -1.2, 0.75), 160, 35, 2.4))
AREAS = (("bay", 0.36, (0.90, 1.55), 0.40), ("cargo", 0.40, (-1.58, -0.75), 0.40))
MOVING = ("Door_L", "Door_R", "Hood", "Hatch", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR", "SteeringWheel")


# ==== platform =======================================================================================================
def platform():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):
        c.bar((s * 0.30, 0.80, 0.265), (s * 0.30, 1.52, 0.265), (0.07, 0.07), "Chassis", chamfer=0.0)
        c.bar((s * 0.30, -0.57, 0.26), (s * 0.30, -1.50, 0.26), (0.07, 0.07), "Chassis", chamfer=0.0)
    for y, width in ((1.50, 0.62), (0.80, 0.80), (-0.57, 1.34), (-1.48, 0.62)):
        c.box((0, y, 0.262), (width, 0.06, 0.055), "Chassis")
    p = W.Workshop(mats("Floor", "Trim"), 12)
    p.box((0, 0.12, 0.248), (1.38, 1.36, 0.036), "Floor")                                     # cabin floor
    for s in (-1, 1):
        p.box((s * 0.695, 0.12, 0.268), (0.05, 1.34, 0.072), "Trim")                          # black sill under the doors
    return [piece(c, "Chassis"), piece(p, "Platform")]


# ==== front-wheel drive, rear trailing arms, engine and exhaust =====================================================
def running_gear():
    out = []
    y = AXLE_F
    f = W.Workshop(mats("Axle", "Metal", "Rubber"), 21)
    f.box((0, y, 0.235), (0.50, 0.12, 0.055), "Axle")                                         # subframe
    for s in (-1, 1):
        for dy in (-0.11, 0.11):                                                              # lower wishbone
            f.bar((s * 0.22, y + dy, 0.235), (s * (KINGPIN_X - 0.01), y, 0.195), (0.036, 0.028), "Axle", chamfer=0.0)
        f.box((s * 0.32, y, 0.250), (0.11, 0.17, 0.02), "Axle")                               # spring seat
        f.bar((s * 0.26, y - 0.11, 0.395), (s * (KINGPIN_X - 0.01), y - 0.03, 0.385), (0.034, 0.028), "Axle", chamfer=0.0)
        f.bar((s * 0.26, y - 0.11, 0.24), (s * 0.26, y - 0.11, 0.40), (0.04, 0.04), "Axle", chamfer=0.0)
        f.cylinder((s * 0.28, y - 0.17, 0.31), 0.034, 0.07, "Rubber", sides=8, rot=(0, 90, 0))
        f.bar((s * 0.29, y - 0.17, 0.31), (s * (KINGPIN_X - 0.05), y - 0.13, 0.28), (0.018, 0.018), "Metal", chamfer=0.0)
    f.cylinder((0, y - 0.17, 0.31), 0.025, 0.58, "Metal", sides=8, rot=(0, 90, 0))            # steering rack
    out.append(piece(f, "FrontAxle"))

    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal"), 22)
        k.bar((s * KINGPIN_X, y, 0.19), (s * KINGPIN_X, y, 0.39), (0.045, 0.05), "Axle", chamfer=0.0, extra=0.01)
        k.cylinder((s * (KINGPIN_X + 0.01), y, WHEEL_R), 0.026, 0.055, "Metal", sides=6, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, y, 0.28), (s * (KINGPIN_X - 0.05), y - 0.13, 0.28), (0.03, 0.026), "Axle", chamfer=0.0)
        C.hub(k, s, y)
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, y, WHEEL_R)))

    for side, s in (("RL", -1), ("RR", 1)):
        a = W.Workshop(mats("Axle", "Metal"), 23)
        for foot in ((s * 0.34, -0.60, 0.262), (s * 0.18, -0.62, 0.262)):                     # trailing arm
            a.bar(foot, (s * (HUB_X - 0.06), AXLE_R, 0.255), (0.05, 0.03), "Axle", chamfer=0.0)
        a.box((s * 0.36, AXLE_R, 0.262), (0.12, 0.12, 0.022), "Axle")                         # spring seat
        a.box((s * 0.43, AXLE_R - 0.07, 0.252), (0.05, 0.09, 0.024), "Axle")                  # damper foot
        a.cylinder((s * (HUB_X - 0.06), AXLE_R, WHEEL_R), 0.035, 0.08, "Metal", sides=6, rot=(0, 90, 0))
        C.hub(a, s, AXLE_R)
        out.append(piece(a, "Arm_" + side, origin=(s * 0.28, -0.61, 0.262)))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis", "Tank"), 24)
    d.box((0, 1.20, 0.37), (0.28, 0.26, 0.19), "Axle", chamfer=0.04)                          # gearbox under the floor
    for s in (-1, 1):
        d.bar((s * 0.12, y, 0.32), (s * (HUB_X - 0.04), y, WHEEL_R), (0.034, 0.034), "Metal", chamfer=0.0)    # drive shafts
    d.box((0, 1.27, 0.60), (0.46, 0.26, 0.20), "Engine", chamfer=0.035)                       # two-stroke block
    for s in (-1, 1):
        d.cylinder((s * 0.12, 1.27, 0.715), 0.082, 0.06, "Chassis", sides=10)                 # cylinder heads
    d.cylinder((0, 1.43, 0.60), 0.095, 0.07, "Metal", sides=10, rot=(90, 0, 0))               # cooling fan housing
    d.box((-0.27, 1.06, 0.66), (0.15, 0.19, 0.10), "Metal", chamfer=0.02)                     # air filter
    d.box((0.28, 1.07, 0.59), (0.17, 0.22, 0.18), "Chassis")                                  # battery
    d.box((0, 0.93, 0.725), (0.74, 0.16, 0.13), "Tank", chamfer=0.025)                        # fuel tank on the bulkhead
    d.bar((-0.34, 0.93, 0.50), (-0.34, 0.93, 0.665), (0.03, 0.03), "Chassis", chamfer=0.0)    # tank legs
    d.bar((0.34, 0.93, 0.50), (0.34, 0.93, 0.665), (0.03, 0.03), "Chassis", chamfer=0.0)
    out.append(piece(d, "Drivetrain"))

    e = W.Workshop(mats("Exhaust", "Metal"), 25)
    run = ((-0.18, 1.14, 0.285), (-0.18, 0.86, 0.205), (-0.18, -0.46, 0.205), (-0.45, -0.72, 0.215), (-0.45, -1.17, 0.29))
    for p0, p1 in zip(run, run[1:]):
        e.bar(p0, p1, (0.04, 0.04), "Exhaust", chamfer=0.0, extra=0.012)
    e.cylinder((-0.45, -1.31, 0.30), 0.065, 0.28, "Exhaust", sides=8, rot=(90, 0, 0))         # muffler
    e.bar((-0.46, -1.44, 0.29), (-0.52, -1.64, 0.235), (0.038, 0.038), "Exhaust", chamfer=0.0, extra=0.012)
    e.cylinder((-0.524, -1.665, 0.231), 0.027, 0.06, "Metal", sides=8, rot=(90, 0, 0))        # tip
    out.append(piece(e, "Exhaust"))
    return out


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(C.OUT, exist_ok=True)
    V.collection(C.COLLECTION)
    C.gauge(SHEET)
    checks = platform() + running_gear() + C.corners()
    me = types.SimpleNamespace(**{**vars(C), **globals()})               # what the body and trim modules share
    checks += east_body.build(me)
    checks += east_trim.build(me)
    checks = list({o.name: (o, r) for o, r in checks}.values())
    if VARIANT == "burnt":
        checks = east_burnt.finish(me, checks)
    checks = [(o, V.check_object(o)) for o, _ in checks]                  # joins happen after the first check
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    C.clipping(("Hood", "Hatch", "Arm_RL", "Arm_RR"))
    C.lock()
    C.see_through(("Hood", "Hatch"), AREAS)
    C.review(POSES, CLOSEUPS, OVERLAYS)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.OUT, "east_work.blend"))
    if base.STAGE >= 8:
        import sedan_export                                               # changes the scene: last
        me.PREFIX, me.CELLS = C.PREFIX, C.CELLS
        sedan_export.run(me, "vehicle_car_east_" + VARIANT, MOVING, "car_east")
    print("DONE", C.OUT)


if __name__ == "__main__":
    main()
