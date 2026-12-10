"""Forward-control panel van (vehicle_van_box), built from the designer's four-view sheet. Same method as
build_small.py, whose corner parts, checks and review renders it reuses with its own numbers; the body is in
van_body.py, glass, lamps, trim and interior in van_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_van.py [-- <stage>]
Writes the work .blend and review renders to .superpowers/vehicle-work/van/ (not committed). Stage 8 also writes the
game files of vehicle_van_box_a (sedan_export.py).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import os
import sys
import types

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_small as C  # noqa: E402  (shared corner parts, checks and renders)
import van_body  # noqa: E402
import van_trim  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402

base = C.base
mats, piece = C.mats, C.piece

# ==== numbers (metres), measured from the sheet: 4.60 long, 1.90 wide, 2.00 high =====================================
# written over build_small's, which its shared functions read
C.REF = os.path.join(C.ROOT, ".superpowers", "vehicle-ref", "van.png")
C.OUT = os.path.join(C.ROOT, ".superpowers", "vehicle-work", "van")
C.PREFIX, C.COLLECTION, C.PX = "VAN_", "Vehicle Van", 139.0
C.CELLS = dict(base.CELLS, Paint=(3, 0))
C.AXLE_F, C.AXLE_R = AXLE_F, AXLE_R = 1.23, -1.28                       # wheelbase 2.51, as drawn
C.WHEEL_R, C.WHEEL_W, C.TRACK = WHEEL_R, WHEEL_W, TRACK = 0.322, 0.21, 1.50
C.HUB_X = HUB_X = TRACK / 2 - WHEEL_W / 2
C.KINGPIN_X = KINGPIN_X = HUB_X - 0.045
C.SPRING_F = ((0.34, AXLE_F, 0.285), (0.34, AXLE_F, 0.425))              # under the cab floor
C.SPRING_R = ((0.45, AXLE_R, 0.350), (0.45, AXLE_R, 0.510))              # under the load floor
C.DAMPER_R = ((0.53, AXLE_R - 0.12, 0.290), (0.50, AXLE_R - 0.14, 0.510))
C.TYRE = [(-0.105, 0.255), (-0.070, WHEEL_R), (0.070, WHEEL_R), (0.105, 0.255), (0.076, 0.195)]
C.RIM = [(0.060, 0.188), (0.108, 0.198), (0.090, 0.166)]
C.HUBCAP = [(0.088, 0.150), (0.115, 0.118), (0.122, 0.064), (0.145, 0.048), (0.148, 0.0)]

SHEET = (("Side", 391.5, 380.5, (90, 0, -90), 0, 2.8, -1), ("Front", 934, 380.5, (90, 0, 180), 1, -3.2, -1),
         ("Rear", 934, 777.5, (90, 0, 0), 1, 3.2, 1))
OVERLAYS = (("over_side", (60, 90, 660, 310), (-10, 1.5 / 139, 135.5 / 139), (90, 0, -90)),
            ("over_front", (790, 90, 300, 310), (-6 / 139, 10, 135.5 / 139), (90, 0, 180)),
            ("over_rear", (790, 490, 300, 310), (6 / 139, -10, 132.5 / 139), (90, 0, 0)),
            ("over_top", (65, 485, 660, 310), (-1.5 / 139, -5.5 / 139, 10), (0, 0, -90)))
POSES = (("Door_L", "z", -60), ("Door_R", "z", 60), ("Door_SlideL", "slide", (-0.13, -0.98, 0)),
         ("Door_SlideR", "slide", (0.13, -0.98, 0)), ("Door_RearL", "z", -105), ("Door_RearR", "z", 105),
         ("EngineCover", "x", 68))
CLOSEUPS = (("cargo", (0, -1.3, 1.0), 158, 24, 2.7), ("cab", (0, 1.3, 1.0), -62, 38, 2.4))
AREAS = (("cargo", 0.80, (-2.02, 0.45), 0.50), ("cab", 0.80, (0.66, 1.95), 0.20))
MOVING = ("Door_L", "Door_R", "Door_SlideL", "Door_SlideR", "Door_RearL", "Door_RearR", "EngineCover", "Wheel_FL",
          "Wheel_FR", "Wheel_RL", "Wheel_RR", "SteeringWheel")


# ==== platform =======================================================================================================
def platform():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):
        c.bar((s * 0.40, -2.12, 0.385), (s * 0.40, 0.60, 0.385), (0.075, 0.075), "Chassis", chamfer=0.0)
        c.bar((s * 0.40, 0.60, 0.385), (s * 0.40, 0.86, 0.360), (0.075, 0.075), "Chassis", chamfer=0.0, extra=0.01)
        c.bar((s * 0.40, 1.60, 0.360), (s * 0.40, 2.12, 0.385), (0.075, 0.075), "Chassis", chamfer=0.0, extra=0.01)
        c.bar((s * 0.40, 0.86, 0.360), (s * 0.40, 1.60, 0.360), (0.060, 0.055), "Chassis", chamfer=0.0)
    for y, width in ((2.09, 0.88), (0.62, 1.10), (-0.55, 1.10), (-2.09, 0.88)):
        c.box((0, y, 0.385), (width, 0.07, 0.06), "Chassis")
    p = W.Workshop(mats("Tank", "Chassis", "Trim"), 12)
    p.box((0.62, 0.12, 0.335), (0.40, 0.62, 0.15), "Tank", chamfer=0.035)                     # fuel tank
    p.box((-0.66, 0.05, 0.350), (0.28, 0.40, 0.12), "Chassis", chamfer=0.02)                  # battery box
    for s in (-1, 1):
        for y in (AXLE_F - 0.45, AXLE_R - 0.45):                                              # mud flaps
            p.box((s * 0.72, y, 0.310), (0.18, 0.018, 0.20), "Trim")
            p.bar((s * 0.72, y, 0.402), (s * 0.44, y, 0.402), (0.014, 0.014), "Trim", chamfer=0.0)
    return [piece(c, "Chassis"), piece(p, "Platform")]


# ==== front wishbones, live rear axle, engine between the seats and exhaust =========================================
def running_gear():
    out = []
    y = AXLE_F
    f = W.Workshop(mats("Axle", "Metal", "Rubber"), 21)
    f.box((0, y, 0.335), (0.72, 0.13, 0.065), "Axle")                                         # cross member
    for s in (-1, 1):
        for dy in (-0.13, 0.13):                                                              # lower wishbone
            f.bar((s * 0.30, y + dy, 0.275), (s * (KINGPIN_X - 0.01), y, 0.235), (0.040, 0.032), "Axle", chamfer=0.0)
        f.box((s * 0.34, y, 0.270), (0.13, 0.19, 0.026), "Axle")                              # spring seat
        f.bar((s * 0.30, y, 0.265), (s * 0.30, y, 0.33), (0.05, 0.08), "Axle", chamfer=0.0)
        f.bar((s * 0.40, y - 0.11, 0.405), (s * (KINGPIN_X - 0.01), y - 0.03, 0.410), (0.034, 0.028), "Axle", chamfer=0.0)
        f.cylinder((s * 0.30, y - 0.21, 0.36), 0.036, 0.07, "Rubber", sides=8, rot=(0, 90, 0))
        f.bar((s * 0.31, y - 0.21, 0.36), (s * (KINGPIN_X - 0.06), y - 0.16, 0.33), (0.02, 0.02), "Metal", chamfer=0.0)
    f.cylinder((0, y - 0.21, 0.36), 0.027, 0.64, "Metal", sides=8, rot=(0, 90, 0))            # steering rod
    out.append(piece(f, "FrontAxle"))

    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal"), 22)
        k.bar((s * KINGPIN_X, y, 0.22), (s * KINGPIN_X, y, 0.43), (0.05, 0.055), "Axle", chamfer=0.0, extra=0.01)
        k.cylinder((s * (KINGPIN_X + 0.012), y, WHEEL_R), 0.03, 0.06, "Metal", sides=6, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, y, 0.33), (s * (KINGPIN_X - 0.06), y - 0.16, 0.33), (0.03, 0.028), "Axle", chamfer=0.0)
        C.hub(k, s, y)
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, y, WHEEL_R)))

    r = AXLE_R
    for side, s in (("RL", -1), ("RR", 1)):                                                   # half an axle each
        a = W.Workshop(mats("Axle", "Metal"), 23)
        a.bar((s * 0.11, r, WHEEL_R), (s * (HUB_X - 0.04), r, WHEEL_R), (0.075, 0.075), "Axle", chamfer=0.012)
        for k, half in enumerate((0.46, 0.34, 0.22)):                                         # leaf spring
            a.box((s * 0.45, r, 0.275 - k * 0.020), (0.065, half * 2, 0.017), "Metal")
        for dy in (-0.45, 0.45):
            a.bar((s * 0.45, r + dy, 0.27), (s * 0.45, r + dy * 1.06, 0.36), (0.03, 0.03), "Axle", chamfer=0.0)
        a.box((s * 0.45, r, 0.325), (0.12, 0.14, 0.04), "Axle")                               # spring seat
        a.box((s * 0.53, r - 0.10, 0.285), (0.06, 0.07, 0.024), "Axle")                       # damper foot
        C.hub(a, s, r)
        out.append(piece(a, "Arm_" + side, origin=(s * 0.45, r + 0.46, 0.33)))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis"), 24)
    d.box((0, 1.33, 0.575), (0.32, 0.44, 0.27), "Engine", chamfer=0.04)                       # block
    d.box((0, 1.33, 0.745), (0.24, 0.40, 0.08), "Chassis", chamfer=0.02)                      # rocker cover
    d.cylinder((0, 1.60, 0.575), 0.085, 0.05, "Metal", sides=10, rot=(90, 0, 0))              # fan
    d.box((0, 1.675, 0.600), (0.40, 0.045, 0.27), "Chassis")                                  # radiator
    d.cylinder((-0.19, 1.28, 0.775), 0.072, 0.09, "Metal", sides=10)                          # air filter
    d.box((0, 1.05, 0.385), (0.24, 0.30, 0.09), "Axle", chamfer=0.025)                        # gearbox
    d.bar((0, 0.92, 0.385), (0, r + 0.12, WHEEL_R), (0.05, 0.05), "Metal", chamfer=0.0)       # propeller shaft
    d.box((0, r, WHEEL_R), (0.24, 0.24, 0.20), "Axle", chamfer=0.06)                          # differential
    out.append(piece(d, "Drivetrain"))

    e = W.Workshop(mats("Exhaust", "Metal"), 25)
    run = ((-0.20, 1.18, 0.405), (-0.24, 0.80, 0.320), (-0.24, -0.75, 0.320), (-0.26, -1.05, 0.465),
           (-0.26, -1.52, 0.465), (-0.55, -1.74, 0.345))
    for p0, p1 in zip(run, run[1:]):
        e.bar(p0, p1, (0.048, 0.048), "Exhaust", chamfer=0.0, extra=0.014)
    e.cylinder((-0.55, -1.92, 0.335), 0.075, 0.36, "Exhaust", sides=8, rot=(90, 0, 0))        # muffler
    e.bar((-0.55, -2.09, 0.325), (-0.57, -2.27, 0.290), (0.045, 0.045), "Exhaust", chamfer=0.0, extra=0.012)
    e.cylinder((-0.572, -2.295, 0.286), 0.032, 0.06, "Metal", sides=8, rot=(90, 0, 0))        # tip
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
    checks += van_body.build(me)
    checks += van_trim.build(me)
    checks = list({o.name: (o, r) for o, r in checks}.values())
    checks = [(o, V.check_object(o)) for o, _ in checks]                  # joins happen after the first check
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    C.clipping(("EngineCover", "Door_SlideL", "Door_SlideR", "Door_RearL", "Door_RearR", "Arm_RL", "Arm_RR", "Platform"))
    C.lock()
    C.see_through(("EngineCover",), AREAS, top=1.6)
    C.review(POSES, CLOSEUPS, OVERLAYS, zoom=1.3, height=0.95)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.OUT, "van_work.blend"))
    if base.STAGE >= 8:
        import sedan_export                                               # changes the scene: last
        me.PREFIX, me.CELLS = C.PREFIX, C.CELLS
        sedan_export.run(me, "vehicle_van_box_a", MOVING, "van_box")
    print("DONE", C.OUT)


if __name__ == "__main__":
    main()
