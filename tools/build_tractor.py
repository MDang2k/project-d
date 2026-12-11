"""Old single-cylinder farm tractor (vehicle_tractor), built from the designer's four-view sheet. No shell to cut: the
engine, gearbox and axles are the body. Shares build_small.py's review renders and sedan_export.py with the other
vehicles.

Run from the repo root:   blender -b --factory-startup -P tools/build_tractor.py [-- <stage>]
Writes the work .blend and review renders to .superpowers/vehicle-work/tractor/ (not committed). Stage 8 also writes the
game files of vehicle_tractor_a.

Metres, Z up, +Y forward (Godot -Z), the driver faces +Y, origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_small as C  # noqa: E402  (shared review renders)
import sedan_body as S  # noqa: E402
import sedan_interior as I  # noqa: E402
import sedan_trim as T  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402

base = C.base
mats, piece = C.mats, C.piece

# ==== numbers (metres), measured from the sheet: 3.05 long, 1.82 wide, 2.0 to the exhaust top =======================
# written over build_small's, which its shared functions read
C.REF = os.path.join(C.ROOT, ".superpowers", "vehicle-ref", "tractor.png")
C.OUT = os.path.join(C.ROOT, ".superpowers", "vehicle-work", "tractor")
C.PREFIX, C.COLLECTION, C.PX = "TRC_", "Vehicle Tractor", 160.0
C.CELLS = dict(base.CELLS, Paint=(3, 0), Rim=(9, 0), Cast=(8, 1))
AXLE_F, AXLE_R = 1.175, -0.750
FRONT_R, REAR_R = 0.365, 0.600
FRONT_X, REAR_X = 0.690, 0.730                       # tyre centres from the middle
KINGPIN_X = 0.550
FLY_Y, FLY_Z = 0.310, 0.720
WHEELS = ("FL", "FR", "RL", "RR")
MOVING = ("Flywheel_L", "Flywheel_R", "SteeringWheel", *("Wheel_" + c for c in WHEELS))

SHEET = (("Side", 356, 392.7, (90, 0, -90), 0, 1.6, -1), ("Front", 889, 392.7, (90, 0, 180), 1, -2.4, -1),
         ("Rear", 889, 789, (90, 0, 0), 1, 2.4, 1))
OVERLAYS = (("over_side", (95, 60, 520, 345), (-6, 1.0 / 160, 160.2 / 160), (90, 0, -90)),
            ("over_front", (735, 60, 310, 345), (-1.0 / 160, 6, 160.2 / 160), (90, 0, 180)),
            ("over_rear", (735, 455, 310, 345), (1.0 / 160, -6, 161.5 / 160), (90, 0, 0)),
            ("over_top", (95, 505, 520, 295), (0.0, 1.0 / 160, 6), (0, 0, -90)))
POSES = (("Wheel_FL", "z", 32), ("Wheel_FR", "z", 32))
CLOSEUPS = (("engine", (0, 0.5, 0.85), -68, 16, 2.1), ("tail", (0, -1.0, 0.8), 148, 22, 2.1),
            ("nose", (0, 1.2, 0.75), 32, 14, 1.8), ("right", (0, 0, 1.0), 90, 3, 3.5))


def new(name, seed, *names):
    return W.Workshop(mats(*names), seed)


# ==== bonnet, tank and radiator ======================================================================================
def section(w, top, zb, vee=0.0):
    return [(0, zb - vee), (w - 0.07, zb), (w, zb + 0.07), (w, top - 0.10), (w - 0.035, top - 0.032),
            (w - 0.11, top - 0.006), (0, top)]


# rear to front: y, half width, top, bottom, V under the radiator
HOOD = [(-0.095, 0.150, 1.315, 1.215, 0.0), (0.010, 0.265, 1.375, 1.100, 0.0), (0.470, 0.265, 1.380, 1.100, 0.0),
        (0.500, 0.265, 1.380, 1.170, 0.0), (1.105, 0.265, 1.380, 1.170, 0.0), (1.125, 0.258, 1.380, 0.640, 0.080),
        (1.365, 0.255, 1.372, 0.630, 0.085), (1.405, 0.220, 1.335, 0.660, 0.085)]


def bonnet():
    w = new("Body", 11, "Paint", "Trim", "Metal", "Cast", "Chassis")
    V.loft(w.bm, [(y, section(hw, top, zb, vee)) for y, hw, top, zb, vee in HOOD])
    for y, zb in ((0.445, 1.100), (1.100, 1.170)):                                            # straps over the tank
        V.loft(w.bm, [(y + d, section(0.275, 1.390, zb - 0.008)) for d in (0.0, 0.030)])
    w.bar((0, 0.470, 1.383), (0, 1.100, 1.383), (0.024, 0.012), "Paint", chamfer=0.0)        # ridge
    for y in (1.215, 0.320):                                                                  # filler caps
        w.cylinder((0, y, 1.395), 0.052, 0.034, "Cast", sides=10)
        w.cylinder((0, y, 1.420), 0.030, 0.020, "Metal", sides=8)
    nose = 1.405
    for k in range(10):                                                                       # grille slots
        for s in (-1, 1):
            w.box((s * 0.112, nose, 0.760 + k * 0.046), (0.160, 0.012, 0.020), "Trim", chamfer=0.004)
    w.box((0, nose + 0.002, 0.968), (0.024, 0.018, 0.500), "Paint", chamfer=0.006)           # centre rib
    w.box((0, nose, 1.232), (0.420, 0.016, 0.020), "Paint")
    w.box((0, nose + 0.008, 0.645), (0.160, 0.028, 0.095), "Paint", chamfer=0.012)           # tow slot
    w.box((0, nose + 0.024, 0.645), (0.096, 0.008, 0.036), "Trim")
    w.bar((0, 1.370, 0.600), (0, 1.520, 0.600), (0.070, 0.050), "Paint", chamfer=0.012)       # front hitch
    for z in (0.560, 0.665):
        w.box((0, 1.520, z), (0.075, 0.062, 0.020), "Paint", chamfer=0.008)
    w.cylinder((0, 1.525, 0.612), 0.018, 0.150, "Metal", sides=8)
    return [piece(w, "Body")]


# ==== engine, flywheels, gearbox ====================================================================================
def drivetrain():
    e = new("Engine", 12, "Paint", "Cast", "Metal", "Chassis", "Trim")
    e.box((0, 0.500, 0.655), (0.400, 0.880, 0.420), "Paint", chamfer=0.055)                   # crankcase
    e.box((0, 0.520, 0.440), (0.260, 0.520, 0.075), "Paint", chamfer=0.030)                   # sump
    e.box((0, 0.730, 0.975), (0.360, 0.420, 0.240), "Paint", chamfer=0.040)                   # water jacket
    e.box((0, 0.730, 1.115), (0.300, 0.360, 0.070), "Cast", chamfer=0.050)                    # head
    for y in (0.620, 0.840):
        e.tube([(0.10, y, 1.130), (0.17, y, 1.130), (0.19, y, 1.060)], 0.022, "Cast", sides=6)
    e.box((0, 1.040, 0.940), (0.220, 0.220, 0.260), "Chassis", chamfer=0.030)                 # neck to the radiator
    e.box((0, 1.070, 0.660), (0.300, 0.220, 0.200), "Paint", chamfer=0.030)
    e.cylinder((-0.250, 0.915, 0.870), 0.072, 0.170, "Cast", sides=10, rot=(0, 90, 0))        # injection pump
    e.cylinder((-0.180, 0.915, 0.870), 0.092, 0.040, "Cast", sides=10, rot=(0, 90, 0))
    e.cylinder((-0.340, 0.915, 0.870), 0.045, 0.030, "Metal", sides=8, rot=(0, 90, 0))
    e.box((-0.204, 0.560, 0.700), (0.014, 0.120, 0.100), "Cast", chamfer=0.003)               # cover plate
    e.cylinder((0, FLY_Y, FLY_Z), 0.052, 0.600, "Metal", sides=8, rot=(0, 90, 0))             # crankshaft

    g = new("Gearbox", 13, "Paint", "Cast", "Metal", "Trim", "Chassis")
    g.box((0, -0.080, 0.655), (0.340, 0.380, 0.400), "Paint", chamfer=0.060)
    g.box((0, -0.620, 0.655), (0.360, 0.720, 0.480), "Paint", chamfer=0.080)                  # differential case
    g.box((0, -0.560, 0.920), (0.240, 0.320, 0.075), "Paint", chamfer=0.025)
    g.box((0, 0.115, 0.975), (0.130, 0.140, 0.150), "Paint", chamfer=0.025)                   # steering box
    g.tube([(0, 0.100, 1.030), (0, -0.235, 1.475)], 0.022, "Cast", sides=8)                   # column
    g.tube([(0.095, -0.055, 0.840), (0.105, -0.095, 1.000), (0.120, -0.180, 1.195)], 0.012, "Metal", sides=6)   # levers
    g.lathe([(-0.030, 0.0), (0.0, 0.032), (0.030, 0.0)], "Trim", sides=8, pos=(0.121, -0.183, 1.210))
    g.tube([(0.070, -0.170, 0.840), (0.075, -0.185, 1.010)], 0.010, "Metal", sides=6)
    g.lathe([(-0.022, 0.0), (0.0, 0.024), (0.022, 0.0)], "Trim", sides=8, pos=(0.076, -0.187, 1.022))
    for s in (-1, 1):
        g.bar((s * 0.150, -0.090, 0.500), (s * 0.320, -0.090, 0.500), (0.030, 0.030), "Chassis", chamfer=0.0)   # pedals
        g.bar((s * 0.310, -0.090, 0.500), (s * 0.310, -0.040, 0.585), (0.030, 0.020), "Chassis", chamfer=0.0)
        g.box((s * 0.310, -0.035, 0.600), (0.090, 0.040, 0.075), "Cast", chamfer=0.008)
        g.box((s * 0.320, -0.450, 0.455), (0.250, 0.110, 0.024), "Chassis", chamfer=0.012)    # foot plates
        g.bar((s * 0.150, -0.450, 0.455), (s * 0.220, -0.450, 0.445), (0.050, 0.030), "Chassis", chamfer=0.0)
    g.tube([(-0.480, 1.005, 0.360), (-0.200, 0.050, 0.470)], 0.014, "Chassis", sides=6)       # drag link, under the flywheel
    out = [piece(e, "Engine"), piece(g, "Gearbox")]

    for lr, s in (("L", -1), ("R", 1)):
        f = new("Flywheel", 14, "Cast", "Metal", "Trim")
        f.lathe([(-0.045, 0.252), (-0.028, 0.265), (0.030, 0.265), (0.047, 0.250), (0.047, 0.218), (0.016, 0.205),
                 (0.016, 0.085), (0.052, 0.070), (0.062, 0.0)], "Cast", sides=18, rot=(0, 90 * s, 0),
                pos=(s * 0.325, FLY_Y, FLY_Z))
        for n in range(6):
            a = math.radians(60 * n + 90)
            f.cylinder((s * 0.343, FLY_Y + 0.140 * math.cos(a), FLY_Z + 0.140 * math.sin(a)), 0.038, 0.012, "Trim",
                       sides=10, rot=(0, 90, 0))
        f.cylinder((s * 0.390, FLY_Y, FLY_Z), 0.030, 0.020, "Metal", sides=8, rot=(0, 90, 0))
        out.append(piece(f, "Flywheel_" + lr, origin=(s * 0.325, FLY_Y, FLY_Z)))

    x = new("Exhaust", 15, "Cast", "Chassis")
    x.tube([(0.170, 0.735, 0.975), (0.300, 0.735, 0.975), (0.352, 0.735, 1.040), (0.352, 0.735, 1.270)], 0.032, "Cast",
           sides=8)
    x.cylinder((0.352, 0.735, 1.150), 0.044, 0.035, "Chassis", sides=8)
    x.lathe([(1.250, 0.032), (1.285, 0.064), (1.630, 0.064), (1.680, 0.034)], "Cast", sides=10, pos=(0.352, 0.735, 0))
    x.cylinder((0.352, 0.735, 1.850), 0.029, 0.380, "Cast", sides=8)
    out.append(piece(x, "Exhaust"))
    return out


# ==== axles, hitch ===================================================================================================
def axles():
    f = new("FrontAxle", 21, "Paint", "Metal", "Chassis")
    for s in (-1, 1):
        f.bar((0, AXLE_F, 0.440), (s * (KINGPIN_X - 0.01), AXLE_F, 0.400), (0.085, 0.080), "Paint", chamfer=0.020)
    S.prism_on(f, "Paint", [(-0.110, 0.455), (0.110, 0.455), (0.045, 0.570), (-0.045, 0.570)], T.face_y,
               AXLE_F - 0.045, AXLE_F + 0.050)                                                # pivot bracket
    f.cylinder((0, AXLE_F + 0.055, 0.465), 0.030, 0.024, "Metal", sides=8, rot=(90, 0, 0))
    f.cylinder((0, AXLE_F - 0.170, 0.360), 0.014, 0.960, "Chassis", sides=6, rot=(0, 90, 0))  # tie rod
    out = [piece(f, "FrontAxle")]
    for side, s in (("FL", -1), ("FR", 1)):
        k = new("Knuckle", 22, "Paint", "Metal", "Chassis")
        k.cylinder((s * KINGPIN_X, AXLE_F, 0.410), 0.038, 0.220, "Paint", sides=8)
        k.cylinder((s * KINGPIN_X, AXLE_F, 0.530), 0.024, 0.030, "Metal", sides=8)
        k.cylinder((s * (KINGPIN_X + 0.045), AXLE_F, FRONT_R), 0.040, 0.100, "Metal", sides=8, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, AXLE_F, 0.360), (s * 0.480, AXLE_F - 0.170, 0.360), (0.040, 0.035), "Chassis", chamfer=0.0)
        out.append(piece(k, "Knuckle_" + side, origin=(s * KINGPIN_X, AXLE_F, FRONT_R)))

    a = new("Axle_R", 23, "Paint", "Metal")
    a.cylinder((0, AXLE_R, REAR_R), 0.088, 1.120, "Paint", sides=10, rot=(0, 90, 0))
    for s in (-1, 1):
        a.cylinder((s * 0.215, AXLE_R, REAR_R), 0.145, 0.075, "Paint", sides=12, rot=(0, 90, 0))
        a.cylinder((s * 0.500, AXLE_R, REAR_R), 0.125, 0.060, "Paint", sides=10, rot=(0, 90, 0))
    out.append(piece(a, "Axle_R", origin=(0, AXLE_R, REAR_R)))

    h = new("Hitch", 24, "Cast", "Metal", "Paint")
    h.bar((0, -0.950, 0.420), (0, -1.500, 0.365), (0.090, 0.045), "Cast", chamfer=0.012)      # draw bar
    for z in (0.335, 0.400):
        h.box((0, -1.505, z), (0.100, 0.075, 0.016), "Cast", chamfer=0.020)
    h.cylinder((0, -1.510, 0.375), 0.017, 0.140, "Metal", sides=8)
    h.cylinder((0, -1.350, 0.360), 0.022, 0.840, "Cast", sides=8, rot=(0, 90, 0))             # cross bar
    h.cylinder((0, -1.000, 0.850), 0.032, 0.540, "Metal", sides=8, rot=(0, 90, 0))            # lift shaft
    h.box((0, -0.985, 0.850), (0.200, 0.070, 0.110), "Paint", chamfer=0.020)
    for s in (-1, 1):
        h.bar((s * 0.170, -0.920, 0.520), (s * 0.390, -1.350, 0.360), (0.045, 0.035), "Cast", chamfer=0.008)
        h.bar((s * 0.250, -1.000, 0.850), (s * 0.325, -1.350, 0.365), (0.028, 0.028), "Metal", chamfer=0.006)
        h.cylinder((s * 0.425, -1.350, 0.360), 0.034, 0.030, "Metal", sides=8, rot=(0, 90, 0))
    h.box((0, -0.990, 0.560), (0.220, 0.040, 0.140), "Paint", chamfer=0.020)                  # power take-off cover
    h.cylinder((0, -1.025, 0.560), 0.035, 0.040, "Metal", sides=8, rot=(90, 0, 0))
    out.append(piece(h, "Hitch"))
    return out


# ==== fenders, seat, lamps ===========================================================================================
def fenders():
    w = new("Fenders", 31, "Paint", "Chassis")
    top = [(-0.185, 1.055), (-0.450, 1.315), (-1.050, 1.315), (-1.335, 1.045)]
    under = [(-0.215, 1.025), (-0.462, 1.268), (-1.038, 1.268), (-1.305, 1.015)]
    skirt = [(-0.235, 0.995), (-0.470, 1.228), (-1.030, 1.228), (-1.285, 0.985)]
    for s in (-1, 1):
        for x0, x1, low in ((0.480, 0.815, under), (0.812, 0.850, skirt)):
            a, b = sorted((s * x0, s * x1))
            w.prism(top + low[::-1], a, b, "Paint")
        a, b = sorted((s * 0.470, s * 0.505))                                                 # stay down to the axle
        w.prism([(-0.640, 1.270), (-0.860, 1.270), (-0.820, 0.640), (-0.680, 0.640)], a, b, "Paint")
    return [piece(w, "Fenders")]


def wall(w, mat, top, centre, z0, thick):
    """Closed upright wall under the open line `top`, from height z0 up to it, `thick` towards `centre`."""
    rows = []
    for x, y, z in top:
        d = Vector((centre[0] - x, centre[1] - y)).normalized() * thick
        rows.append([w.bm.verts.new(c) for c in ((x, y, z0), (x, y, z), (x + d.x, y + d.y, z), (x + d.x, y + d.y, z0))])
    m = w.mark()
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            w.bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    w.bm.faces.new(rows[0][::-1])
    w.bm.faces.new(rows[-1])
    w.paint([f for f in w.bm.faces if all(any(v in r for r in rows) for v in f.verts)], mat)
    return m


def seat():
    w = new("Seat", 32, "Seat", "Chassis", "Metal")
    pan = [(-0.150, -0.560), (0.150, -0.560), (0.215, -0.660), (0.215, -0.870), (0.120, -0.975), (-0.120, -0.975),
           (-0.215, -0.870), (-0.215, -0.660)]
    S.prism_on(w, "Seat", pan, lambda u, v, d: Vector((u, v, d)), 1.245, 1.285)
    rim = [(-0.205, -0.620, 1.300), (-0.215, -0.860, 1.335), (-0.125, -0.970, 1.385), (0.125, -0.970, 1.385),
           (0.215, -0.860, 1.335), (0.205, -0.620, 1.300)]
    wall(w, "Seat", rim, (0.0, -0.760), 1.262, 0.032)
    w.bar((0, -0.690, 0.950), (0, -0.790, 1.245), (0.070, 0.030), "Chassis", chamfer=0.006)   # spring leaf
    for k in range(5):
        t = 0.25 + k * 0.13
        w.cylinder((0, -0.690 - 0.100 * t, 0.950 + 0.295 * t), 0.052, 0.018, "Metal", sides=8, rot=(18, 0, 0))
    return [piece(w, "Seat")]


def lamps():
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        w = new("Headlight", 41, "Paint", "Headlight", "Chrome")
        at = (s * 0.372, 1.215, 1.090)
        w.lathe([(-0.075, 0.032), (-0.040, 0.076), (0.040, 0.088), (0.060, 0.082)], "Paint", sides=12, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.057, 0.082), (0.070, 0.070)], "Chrome", sides=12, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.068, 0.068), (0.080, 0.048), (0.088, 0.0)], "Headlight", sides=12, rot=(-90, 0, 0), pos=at)
        w.tube([(s * 0.245, 1.210, 1.000), (s * 0.370, 1.210, 1.000), (s * 0.372, 1.210, 1.020)], 0.016, "Paint", sides=6)
        out.append(piece(w, "Headlight_" + lr, origin=at))
        w = new("Taillight", 42, "Paint", "Amber", "Red", "Trim")
        x, y, z = s * 0.670, -1.335, 1.170
        w.cylinder((x, y, z), 0.056, 0.055, "Trim", sides=10, rot=(90, 0, 0))
        for mat, a0 in (("Amber", 0), ("Red", 180)):
            half = [(x + 0.046 * math.cos(math.radians(a0 + k * 36)),
                     z + 0.046 * math.sin(math.radians(a0 + k * 36)) + (0.0015 if a0 == 0 else -0.0015))
                    for k in range(6)]
            S.prism_on(w, mat, half, T.face_y, y - 0.030, y - 0.045)
        w.bar((x, -1.290, 1.045), (x, -1.325, 1.130), (0.040, 0.020), "Paint", chamfer=0.004)
        out.append(piece(w, "Taillight_" + lr, origin=(x, y, z)))
    return out


# ==== wheels =========================================================================================================
# profiles by (along the axle outwards, radius)
FRONT_TYRE = [(-0.092, 0.270), (-0.078, 0.348), (-0.052, 0.365), (-0.032, 0.365), (-0.026, 0.345), (-0.012, 0.345),
              (-0.006, 0.365), (0.014, 0.365), (0.020, 0.345), (0.034, 0.345), (0.040, 0.365), (0.058, 0.363),
              (0.080, 0.346), (0.095, 0.285), (0.070, 0.240)]
FRONT_RIM = [(0.060, 0.250), (0.096, 0.252), (0.084, 0.218), (0.076, 0.170), (0.090, 0.115), (0.104, 0.098),
             (0.106, 0.045), (0.124, 0.036), (0.126, 0.0)]
REAR_TYRE = [(-0.168, 0.450), (-0.150, 0.550), (-0.100, 0.574), (0.100, 0.574), (0.150, 0.550), (0.168, 0.460),
             (0.120, 0.395)]
REAR_RIM = [(0.112, 0.405), (0.166, 0.398), (0.138, 0.355), (0.130, 0.300), (0.148, 0.185), (0.172, 0.160),
            (0.178, 0.065), (0.200, 0.055), (0.202, 0.0)]


def wheels():
    out = []
    for corner, s, x, y, r, host in (("FL", -1, FRONT_X, AXLE_F, FRONT_R, "Knuckle_FL"),
                                     ("FR", 1, FRONT_X, AXLE_F, FRONT_R, "Knuckle_FR"),
                                     ("RL", -1, REAR_X, AXLE_R, REAR_R, "Axle_R"),
                                     ("RR", 1, REAR_X, AXLE_R, REAR_R, "Axle_R")):
        front = corner[0] == "F"
        w = new("Wheel", 51, "Tyre", "Rim", "Metal", "Chassis", "Paint")
        turn, pos = (0, 90 * s, 0), (s * x, y, r)                          # lathe axis (local z) points outwards

        def at(out_by, radius, deg):
            a = math.radians(deg)
            return (s * (x + out_by), y + radius * math.cos(a), r + radius * math.sin(a))

        w.lathe(FRONT_TYRE if front else REAR_TYRE, "Tyre", sides=20, rot=turn, pos=pos)
        w.lathe(FRONT_RIM if front else REAR_RIM, "Rim", sides=16, rot=turn, pos=pos)
        if front:
            for n in range(4):                                             # openings in the disc
                w.cylinder(at(0.083, 0.160, 90 * n + 45), 0.034, 0.016, "Chassis", sides=3, rot=(0, 90, 0))
            for n in range(6):
                w.cylinder(at(0.106, 0.072, 60 * n), 0.011, 0.012, "Metal", sides=6, rot=(0, 90, 0))
            w.cylinder(at(0.128, 0.0, 0), 0.026, 0.020, "Paint", sides=8, rot=(0, 90, 0))
        else:
            for n in range(18):                                            # chevron lugs, one pair per step
                deg = 20 * n
                for side in (-1, 1):
                    p0 = (s * x + side * 0.008, *at(0, 0.568, deg + (4 if side > 0 else 14))[1:])
                    p1 = (s * x + side * 0.150, *at(0, 0.563, deg + (-9 if side > 0 else 1))[1:])
                    w.bar(p0, p1, (0.048, 0.048), "Tyre", chamfer=0.0)
            for n in range(6):                                             # openings in the dish
                w.cylinder(at(0.137, 0.270, 60 * n + 30), 0.056, 0.018, "Paint", sides=10, rot=(0, 90, 0))
            for n in range(8):
                w.cylinder(at(0.180, 0.112, 45 * n), 0.015, 0.016, "Metal", sides=6, rot=(0, 90, 0))
            w.cylinder(at(0.206, 0.0, 0), 0.038, 0.024, "Paint", sides=8, rot=(0, 90, 0))
            w.cylinder(at(-0.170, 0.0, 0), 0.260, 0.040, "Rim", sides=12, rot=(0, 90, 0))     # inner hub
        ob, res = piece(w, "Wheel_" + corner, origin=pos)
        V.parent_keep(ob, bpy.data.objects[C.PREFIX + host])
        out.append((ob, res))
    return out


# ==== steering wheel, markers, checks ================================================================================
def controls(B):
    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (0.0, -0.240, 1.482), 0.205, 0.019, 57.0
    out = [I.steering(B)]
    V.empty("Cam_Driver", (0, -0.760, 1.900), collection_name=C.COLLECTION)
    for k, x in enumerate((-0.32, 0.32), 1):
        V.empty(f"Slot_Cargo_{k}", (x, -0.450, 0.480), collection_name=C.COLLECTION, kind="CUBE", size=0.07)
    return out


def overlaps(a, b, matrix=None):
    """Loose parts of object a (optionally moved by matrix) that cut loose parts of object b."""
    bpy.context.view_layer.update()
    found = []
    for co, tree in C.loose(bpy.data.objects[C.PREFIX + a]):
        if matrix:
            ob = bpy.data.objects[C.PREFIX + a]
            pts = [matrix @ ob.matrix_world @ v.co for v in ob.data.vertices]
            tree = BVHTree.FromPolygons(pts, [list(p.vertices) for p in ob.data.polygons])
        for bco, other in C.loose(bpy.data.objects[C.PREFIX + b]):
            if tree.overlap(other):
                found.append((C.box(co), C.box(bco)))
        if matrix:
            break
    return found


def checks_clip():
    wheels_ = ["Wheel_" + c for c in WHEELS]
    pairs = [(n, m) for n in wheels_ for m in ("Body", "Engine", "Gearbox", "Fenders", "Hitch", "Exhaust")]
    pairs += [(n, m) for n in ("Flywheel_L", "Flywheel_R") for m in ("Body", "Gearbox", "Exhaust", "FrontAxle")]
    pairs += [("Exhaust", "Body"), ("Exhaust", "Fenders"), ("SteeringWheel", "Body"), ("SteeringWheel", "Fenders"),
              ("SteeringWheel", "Seat"), ("Seat", "Fenders"), ("Seat", "Hitch"), ("Fenders", "Gearbox"), ("Hitch", "Fenders")]
    for a, b in pairs:
        for pa, pb in overlaps(a, b)[:2]:
            print("CLIP", a, pa, "in", b, pb)
    for side, s in (("FL", -1), ("FR", 1)):                               # how far the front wheels can turn
        pivot = Vector((s * KINGPIN_X, AXLE_F, 0))
        for deg in range(2, 41, 2):
            hit = []
            for a in (deg, -deg):
                m = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation(-pivot)
                hit += [(n, h[1]) for n in ("Body", "Engine", "Gearbox", "Exhaust", "Flywheel_" + side[1],
                                            "Headlight_" + side[1]) for h in overlaps("Wheel_" + side, n, m)[:1]]
            if hit:
                print("LOCK", side, "touches at", deg, "degrees", hit[:2])
                break
        else:
            print("LOCK", side, "clear to 40 degrees")


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(C.OUT, exist_ok=True)
    V.collection(C.COLLECTION)
    C.gauge(SHEET)
    me = types.SimpleNamespace(**{**vars(C), **globals()})
    me.PREFIX, me.CELLS = C.PREFIX, C.CELLS
    made = bonnet() + drivetrain() + axles() + fenders() + seat() + lamps() + wheels() + controls(me)
    for ob, _ in made:
        r = V.check_object(ob)
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in made]))
    checks_clip()
    C.review(POSES, CLOSEUPS, OVERLAYS, zoom=1.2, height=1.0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.OUT, "tractor_work.blend"))
    if base.STAGE >= 8:
        import sedan_export                                               # changes the scene: last
        sedan_export.run(me, "vehicle_tractor_a", MOVING, "tractor")
    print("DONE", C.OUT)


if __name__ == "__main__":
    main()
