"""Six-wheel cargo truck with a canvas back (vehicle_truck_cargo), built from the designer's four-view sheet. Same method
as build_small.py, whose checks and review renders it reuses with its own numbers; frame, axles, wheels and what hangs on
the frame are here, the body in truck_body.py, glass, lamps, trim and interior in truck_trim.py.

Run from the repo root:   blender -b --factory-startup -P tools/build_truck.py [-- <stage> [<variant>]]
Writes the work .blend and review renders to .superpowers/vehicle-work/truck_<variant>/ (not committed). Stage 8 also
writes the game files of vehicle_truck_cargo_<variant> (sedan_export.py). Variants: a closed (default), b canvas back
rolled up and tailboard down, burnt the wreck (truck_burnt.py), exported as _wreck.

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
import truck_body  # noqa: E402
import truck_trim  # noqa: E402
import truck_burnt  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402

base = C.base
mats, piece = C.mats, C.piece

# ==== numbers (metres), measured from the sheet: 7.0 long, 2.55 wide, 3.2 high ======================================
# written over build_small's, which its shared functions read
C.REF = os.path.join(C.ROOT, ".superpowers", "vehicle-ref", "truck.png")
VARIANT = base.ARGS[1] if len(base.ARGS) > 1 else "a"
if VARIANT == "burnt":
    C.REF = C.REF.replace("truck.png", "truck_burnt.png")
OPEN = VARIANT == "b"
C.OUT = os.path.join(C.ROOT, ".superpowers", "vehicle-work", "truck_" + VARIANT)
C.PREFIX, C.COLLECTION, C.PX = "TRK_", "Vehicle Truck", 93.0
C.CELLS = dict(base.CELLS, Paint=(3, 0), Wood=(13, 1), WoodD=(7, 0), Canvas=(2, 2))
if VARIANT == "burnt":
    C.CELLS.update(truck_burnt.CELLS)
AXLE_F, AXLE_M, AXLE_R = 2.42, -1.05, -2.27
WHEEL_R, WHEEL_W, TRACK = 0.54, 0.34, 2.04
C.AXLE_F, C.AXLE_R, C.WHEEL_R, C.WHEEL_W, C.TRACK = AXLE_F, AXLE_R, WHEEL_R, WHEEL_W, TRACK
C.HUB_X = HUB_X = TRACK / 2 - WHEEL_W / 2
C.KINGPIN_X = KINGPIN_X = HUB_X - 0.050
DUAL = (0.775, 1.085)                                                        # rear tyre centres

# tyre, rim and hub by (along the axle, radius)
TYRE = [(-0.170, 0.420), (-0.115, WHEEL_R), (0.115, WHEEL_R), (0.170, 0.420), (0.125, 0.335)]
RIM = [(0.105, 0.325), (0.180, 0.335), (0.145, 0.280)]
HUB = [(0.140, 0.265), (0.170, 0.190), (0.150, 0.115), (0.225, 0.090), (0.232, 0.0)]

SHEET = (("Side", 396, 397, (90, 0, -90), 0, 3.6, -1), ("Front", 944, 397, (90, 0, 180), 1, -4.6, -1),
         ("Rear", 944, 781, (90, 0, 0), 1, 4.6, 1))
OVERLAYS = (("over_side", (60, 85, 670, 320), (-12, 1.0 / 93, 152.0 / 93), (90, 0, -90)),
            ("over_front", (800, 85, 290, 320), (-1.0 / 93, 12, 152.0 / 93), (90, 0, 180)),
            ("over_rear", (800, 470, 290, 320), (1.0 / 93, -12, 151.0 / 93), (90, 0, 0)),
            ("over_top", (65, 512, 670, 260), (0.0, 2.0 / 93, 12), (0, 0, -90)))
POSES = (("Door_L", "z", -65), ("Door_R", "z", 65), ("Hood", "x", 68), ("Tailgate", "x", 100),
         ("TarpFlap", "slide", (0, 0, 60)))                                  # canvas does not swing: hidden when open
CLOSEUPS = (("bay", (0, 2.6, 1.4), -48, 46, 3.0), ("cab", (0, 1.3, 1.8), -68, 18, 3.0),
            ("bed", (0, -2.0, 1.9), 163, 20, 4.4))
AREAS = (("bay", 0.48, (2.14, 3.02), 0.80), ("cab", 0.85, (0.80, 1.90), 1.05), ("bed", 1.12, (-3.42, 0.08), 1.28))
WHEELS = ("FL", "FR", "ML", "MR", "RL", "RR")
MOVING = ("Door_L", "Door_R", "Hood", "Tailgate", "TarpFlap", "SteeringWheel", *("Wheel_" + c for c in WHEELS))


# ==== frame and what hangs on it =====================================================================================
def platform():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):
        c.box((s * 0.450, 0.020, 1.000), (0.100, 6.660, 0.200), "Chassis")                    # rails
    for y, width in ((3.28, 0.86), (1.95, 0.80), (0.72, 0.80), (-0.42, 0.80), (-1.66, 0.80), (-3.28, 0.92)):
        c.box((0, y, 1.000), (width, 0.110, 0.140), "Chassis")
    p = W.Workshop(mats("Tank", "Chassis", "Trim", "Metal"), 12)
    p.box((-0.955, 0.170, 0.800), (0.520, 0.900, 0.420), "Tank", chamfer=0.080)               # fuel tank
    for y in (-0.10, 0.44):
        p.box((-0.955, y, 0.800), (0.540, 0.050, 0.440), "Chassis", chamfer=0.080)
    p.cylinder((-0.955, 0.30, 1.025), 0.065, 0.050, "Metal", sides=8)
    p.box((0.920, 0.100, 0.820), (0.480, 0.500, 0.330), "Chassis", chamfer=0.030)             # battery box
    for s in (-1, 1):
        p.bar((s * 0.520, AXLE_F - 0.30, 0.975), (s * 0.60, AXLE_F - 0.30, 0.975), (0.050, 0.040), "Chassis", chamfer=0.0)
        for y in (-0.05, 0.40):                                                               # tank and battery brackets
            p.bar((s * 0.49, y, 0.960), (s * 0.74, y, 0.900), (0.050, 0.050), "Chassis", chamfer=0.0)
    p.box((-0.925, 0.410, 1.455), (0.590, 0.350, 0.550), "Tank", chamfer=0.030)               # locker behind the cab
    p.box((-0.925, 0.410, 1.455), (0.600, 0.050, 0.450), "Chassis")
    p.box((0.890, 0.350, 1.215), (0.500, 0.240, 0.230), "Chassis", chamfer=0.012)             # box under the stack
    for s in (-1, 1):
        p.bar((s * 0.49, 0.41, 1.150), (s * 1.10, 0.41, 1.150), (0.060, 0.060), "Chassis", chamfer=0.0)
        p.box((s * 0.910, -2.930, 0.600), (0.540, 0.030, 0.500), "Trim", chamfer=0.006)       # rear mud flaps
        p.box((s * 0.910, -2.930, 0.975), (0.540, 0.040, 0.270), "Chassis")
        p.bar((s * 0.49, -2.93, 1.040), (s * 0.70, -2.93, 1.040), (0.050, 0.050), "Chassis", chamfer=0.0)
        p.box((s * 0.330, -3.395, 0.935), (0.200, 0.080, 0.190), "Chassis", chamfer=0.016)    # bumper blocks
    p.box((0, -3.370, 0.930), (0.440, 0.060, 0.180), "Chassis")
    p.box((0, -3.440, 0.930), (0.090, 0.100, 0.090), "Metal", chamfer=0.016)                  # tow hitch
    for dx, dz in ((-0.060, 0.0), (0.060, 0.0)):
        p.box((dx, -3.500, 0.930), (0.036, 0.060, 0.140), "Metal", chamfer=0.008)
    p.box((0, -3.525, 0.995), (0.150, 0.045, 0.036), "Metal")
    p.box((0, -3.525, 0.865), (0.150, 0.045, 0.036), "Metal")
    return [piece(c, "Chassis"), piece(p, "Platform")]


# ==== front axle and leaf springs, two driven rear axles on a bogie, engine and exhaust =============================
def running_gear():
    out = []
    y = AXLE_F
    f = W.Workshop(mats("Axle", "Metal"), 21)
    f.cylinder((0, y, WHEEL_R), 0.062, 1.50, "Axle", sides=8, rot=(0, 90, 0))
    f.box((-0.13, y, WHEEL_R), (0.300, 0.300, 0.300), "Axle", chamfer=0.080)                  # differential
    f.cylinder((0, y - 0.23, 0.500), 0.025, 1.38, "Metal", sides=6, rot=(0, 90, 0))           # tie rod
    for s in (-1, 1):
        f.box((s * 0.500, y, 0.600), (0.130, 0.180, 0.050), "Axle")
    out.append(piece(f, "FrontAxle"))

    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal"), 22)
        k.bar((s * KINGPIN_X, y, 0.400), (s * KINGPIN_X, y, 0.690), (0.080, 0.100), "Axle", chamfer=0.0, extra=0.01)
        k.cylinder((s * (KINGPIN_X + 0.020), y, WHEEL_R), 0.060, 0.080, "Metal", sides=6, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, y, 0.500), (s * (KINGPIN_X - 0.090), y - 0.23, 0.500), (0.045, 0.040), "Axle", chamfer=0.0)
        k.cylinder((s * (HUB_X - 0.010), y, WHEEL_R), 0.200, 0.070, "Axle", sides=10, rot=(0, 90, 0))
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, y, WHEEL_R)))

    for side, s in (("FL", -1), ("FR", 1)):
        a = W.Workshop(mats("Spring", "Metal", "Chassis"), 26)
        for k, half in enumerate((0.340, 0.500, 0.660)):                                      # leaves, long one on top
            a.box((s * 0.490, y, 0.642 + k * 0.026), (0.090, half * 2, 0.022), "Metal")
        for dy in (-0.640, 0.640):
            a.bar((s * 0.480, y + dy, 0.690), (s * 0.450, y + dy, 0.930), (0.050, 0.050), "Chassis", chamfer=0.0)
        out.append(piece(a, "Spring_" + side, origin=(s * 0.45, y, 0.93)))
        d = W.Workshop(mats("Damper", "Metal"), 27)
        base.damper(d, (s * 0.585, y - 0.26, 0.560), (s * 0.585, y - 0.30, 0.960))
        out.append(piece(d, "Damper_" + side, origin=(s * 0.585, y - 0.30, 0.96)))

    for name, r in (("Axle_M", AXLE_M), ("Axle_R", AXLE_R)):
        a = W.Workshop(mats("Axle", "Metal"), 23)
        a.cylinder((0, r, WHEEL_R), 0.075, 1.26, "Axle", sides=8, rot=(0, 90, 0))
        a.box((0, r, WHEEL_R), (0.360, 0.340, 0.320), "Axle", chamfer=0.100)
        for s in (-1, 1):
            a.cylinder((s * 0.640, r, WHEEL_R), 0.180, 0.060, "Axle", sides=10, rot=(0, 90, 0))
        out.append(piece(a, name, origin=(0, r, WHEEL_R)))

    mid = (AXLE_M + AXLE_R) / 2
    g = W.Workshop(mats("Metal", "Axle", "Chassis"), 28)
    g.cylinder((0, mid, 0.775), 0.065, 1.20, "Axle", sides=8, rot=(0, 90, 0))
    for s in (-1, 1):
        for k, half in enumerate((0.660, 0.470, 0.280)):                                      # inverted leaves
            g.box((s * 0.575, mid, 0.655 + k * 0.032), (0.090, half * 2, 0.027), "Metal")
        g.box((s * 0.545, mid, 0.810), (0.150, 0.200, 0.200), "Chassis", chamfer=0.030)
    out.append(piece(g, "Bogie"))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis"), 24)
    d.box((0, 2.440, 1.200), (0.420, 0.720, 0.420), "Engine", chamfer=0.050)                  # block
    d.box((0, 2.440, 1.465), (0.260, 0.680, 0.120), "Chassis", chamfer=0.030)                 # rocker cover
    d.box((0, 2.440, 0.955), (0.300, 0.520, 0.080), "Axle", chamfer=0.020)                    # sump
    d.cylinder((0, 2.865, 1.290), 0.230, 0.040, "Metal", sides=10, rot=(90, 0, 0))            # fan
    d.cylinder((0, 2.830, 1.290), 0.060, 0.100, "Chassis", sides=8, rot=(90, 0, 0))
    d.box((0, 3.000, 1.350), (0.860, 0.080, 0.620), "Chassis")                                # radiator
    for s in (-1, 1):
        d.bar((s * 0.43, 3.00, 1.05), (s * 0.43, 3.00, 0.90), (0.050, 0.050), "Chassis", chamfer=0.0)
    d.cylinder((0.300, 2.250, 1.620), 0.115, 0.260, "Metal", sides=10, rot=(90, 0, 0))        # air filter
    d.bar((0.30, 2.25, 1.55), (0.10, 2.30, 1.48), (0.075, 0.075), "Chassis", chamfer=0.0)
    d.box((0, 1.780, 0.940), (0.360, 0.380, 0.200), "Axle", chamfer=0.050)                    # clutch and gearbox
    d.cylinder((0, 2.030, 0.940), 0.055, 0.140, "Axle", sides=8, rot=(90, 0, 0))
    d.box((0, 1.500, 0.940), (0.300, 0.320, 0.240), "Axle", chamfer=0.040)
    d.box((0, 0.340, 0.830), (0.480, 0.340, 0.300), "Axle", chamfer=0.060)                    # transfer case
    for p0, p1 in (((0, 1.34, 0.93), (0, 0.50, 0.88)), ((-0.13, 0.30, 0.72), (-0.13, AXLE_F - 0.12, 0.56)),
                   ((0, 0.20, 0.76), (0, AXLE_M + 0.15, 0.57)), ((0, AXLE_M - 0.15, 0.55), (0, AXLE_R + 0.15, 0.55))):
        d.bar(p0, p1, (0.075, 0.075), "Metal", chamfer=0.012)                                 # propeller shafts
    out.append(piece(d, "Drivetrain"))

    e = W.Workshop(mats("Exhaust", "Metal", "Chassis"), 25)
    run = ((0.20, 2.300, 1.060), (0.320, 2.060, 0.985), (0.300, 1.900, 0.820), (0.300, 1.100, 0.800), (0.600, 0.760, 0.820),
           (1.020, 0.590, 1.000), (1.020, 0.590, 1.460))
    for p0, p1 in zip(run, run[1:]):
        e.bar(p0, p1, (0.095, 0.095), "Exhaust", chamfer=0.020, extra=0.040)
    e.cylinder((1.020, 0.590, 1.940), 0.095, 1.000, "Metal", sides=10)                        # silencer with its guard
    for z in (1.50, 2.38):
        e.cylinder((1.020, 0.590, z), 0.108, 0.060, "Chassis", sides=10)
    e.cylinder((1.020, 0.590, 2.800), 0.062, 0.740, "Metal", sides=8)                         # stack
    e.bar((1.020, 0.590, 3.150), (1.100, 0.550, 3.270), (0.110, 0.110), "Metal", chamfer=0.030, extra=0.040)
    out.append(piece(e, "Exhaust"))
    return out


def wheels():
    """Single tyres in front, twin tyres on each rear axle; one object per corner."""
    out = []
    for corner, s, y, host in (("FL", -1, AXLE_F, "Knuckle_FL"), ("FR", 1, AXLE_F, "Knuckle_FR"),
                               ("ML", -1, AXLE_M, "Axle_M"), ("MR", 1, AXLE_M, "Axle_M"),
                               ("RL", -1, AXLE_R, "Axle_R"), ("RR", 1, AXLE_R, "Axle_R")):
        front = corner[0] == "F"
        w = W.Workshop(mats("Tyre", "Rim", "Hubcap", "Chassis"), 51)
        turn = (0, 90 * s, 0)                                               # lathe axis (local z) points outwards
        flat = 1.0 if front else 0.84                                       # twin tyres are narrower
        for k, x in enumerate((TRACK / 2,) if front else DUAL[::-1]):
            pos = (s * x, y, WHEEL_R)
            w.lathe([(a * flat, r) for a, r in TYRE], "Tyre", sides=14, rot=turn, pos=pos)
            if k == 0:
                w.lathe([(a * flat, r) for a, r in RIM], "Rim", sides=14, rot=turn, pos=pos)
                w.lathe([(a * flat, r) for a, r in HUB], "Hubcap", sides=14, rot=turn, pos=pos)
                for n in range(6):                                          # holes in the disc
                    a = math.radians(60 * n + 30)
                    w.box((s * (x + 0.158 * flat), y + 0.215 * math.cos(a), WHEEL_R + 0.215 * math.sin(a)),
                          (0.030, 0.062, 0.062), "Chassis", chamfer=0.012)
        centre = (s * (TRACK / 2 if front else sum(DUAL) / 2), y, WHEEL_R)
        ob, r = piece(w, "Wheel_" + corner, origin=centre)
        V.parent_keep(ob, bpy.data.objects[C.PREFIX + host])
        out.append((ob, r))
    return out


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(C.OUT, exist_ok=True)
    V.collection(C.COLLECTION)
    C.gauge(SHEET)
    checks = platform() + running_gear() + wheels()
    me = types.SimpleNamespace(**{**vars(C), **globals()})               # what the body and trim modules share
    checks += truck_body.build(me)
    checks += truck_trim.build(me)
    checks = list({o.name: (o, r) for o, r in checks}.values())
    burnt = VARIANT == "burnt"
    if burnt:
        checks = truck_burnt.finish(me, checks)
    checks = [(o, V.check_object(o)) for o, _ in checks]                  # joins happen after the first check
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    walls = ("Body", "Structure", "Bed") + (("Tailgate",) if OPEN else ())    # hanging, it must clear the frame
    C.clipping(("Hood", "Axle_M", "Axle_R", "Bogie", "Platform", "Spare"), walls=walls,
               corners=["Spring_FL", "Spring_FR", "Damper_FL", "Damper_FR"] + ["Wheel_" + c for c in WHEELS])
    C.lock()
    C.see_through(("Hood",), AREAS[:2] if burnt else AREAS, top=2.4)         # the burnt bed has holes
    if burnt:
        truck_burnt.settle()
    C.review(POSES[:3] if OPEN else POSES[:4] if burnt else POSES, CLOSEUPS, OVERLAYS, zoom=1.75, height=1.55)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.OUT, "truck_work.blend"))
    if base.STAGE >= 8:
        import sedan_export                                               # changes the scene: last
        me.PREFIX, me.CELLS = C.PREFIX, C.CELLS
        moving = tuple(n for n in MOVING if not (burnt and n == "TarpFlap"))
        car_id = "vehicle_truck_cargo_" + ("wreck" if burnt else VARIANT)          # the props spec calls it _wreck
        sedan_export.run(me, car_id, moving, "truck_cargo", flat=("Canvas",))
    print("DONE", C.OUT)


if __name__ == "__main__":
    main()
