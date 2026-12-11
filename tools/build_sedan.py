"""Four-door sedan (vehicle_car_sedan), built stage by stage from the designer's four-view reference sheet with the
vehicle-modeling method (docs/superpowers/specs/art/props-common-set-design.md, "Vehicle rebuild").

Stages: 0 gauge, 1 platform, 2 axles, 3 suspension, 4 wheels, 5 body shell and opening panels, 6 finish, 7 interior, 8 export.

Run from the repo root:   blender -b --factory-startup -P tools/build_sedan.py [-- <stage> [<variant>]]
Writes the work .blend and review renders to .superpowers/vehicle-work/sedan/ (sedan_<variant>/ for the others).
Stage 8 also writes the game files of vehicle_car_sedan_<variant> (sedan_export.py). Variants: a sage green (default),
b khaki, loaded (grey khaki with a roof rack full of luggage, sedan_load.py, from its own sheet), burnt (the wreck,
sedan_burnt.py, from its own sheet).

Project conventions: metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the
middle of the length. Colors are palette cells; materials are named after the part so the export can map them.
"""
import importlib
import math
import os
import sys
import types

import bpy
import numpy as np
from mathutils import Vector

# modelling library copied from the vehicle-modeling skill of blender-object-bundle 1.1.0 (MIT, vehicle_lib/LICENSE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vehicle_lib"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rings as R  # noqa: E402
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402
import sedan_body  # noqa: E402
import sedan_trim  # noqa: E402
import sedan_interior  # noqa: E402
import sedan_load  # noqa: E402
import sedan_burnt  # noqa: E402

for _m in (R, W, V, sedan_body, sedan_trim, sedan_interior, sedan_load, sedan_burnt):
    importlib.reload(_m)

ROOT = os.getcwd()
PREFIX = "SDN_"
COLLECTION = "Vehicle Sedan"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = int(ARGS[0]) if ARGS else 1
PAINT = {"a": (3, 2), "b": (2, 0), "loaded": (13, 0), "burnt": (7, 0)}      # palette cell of each variant
VARIANT = ARGS[1] if len(ARGS) > 1 else "a"
OUT = os.path.join(ROOT, ".superpowers", "vehicle-work", "sedan" if VARIANT == "a" else "sedan_" + VARIANT)
REF = os.path.join(ROOT, ".superpowers", "vehicle-ref", f"sedan_{VARIANT}.png" if VARIANT in ("loaded", "burnt") else "sedan.png")
TOP = (84, 450) if VARIANT == "loaded" else (150, 520)    # sheet rows where the side and rear crops start

# ==== numbers (metres), measured from the reference sheet (142.4 sheet px per metre) =================================
LENGTH, WIDTH, HEIGHT = 4.50, 1.78, 1.50
Y_NOSE, Y_TAIL = LENGTH / 2, -LENGTH / 2
AXLE_F, AXLE_R = 1.50, -1.15            # wheelbase 2.65
WHEEL_D, WHEEL_W = 0.61, 0.21
TRACK = 1.50                            # between wheel centres
ARCH_R = 0.39                           # wheel opening radius
WHEEL_Z = WHEEL_D / 2

# ---- stage 1: platform -------------------------------------------------------------------------------------------
FLOOR_Z, FLOOR_T = 0.30, 0.04           # underside and thickness of the cabin floor
FLOOR_Y = (-0.76, 1.08)                 # between the wheel openings
FLOOR_HALF = 0.76
SILL = (0.81, 0.10, 0.24, 0.37)         # x of the centre, width, bottom z, top z
TUNNEL = (0.24, 0.11)                   # width, height
RAIL_X, RAIL_W, RAIL_H = 0.46, 0.09, 0.10
# rail centre line (y, z) front to rear: over the front axle, flat under the cabin, kicked up over the rear axle
RAIL_LINE = [(2.08, 0.40), (1.22, 0.40), (1.02, 0.27), (-0.70, 0.27), (-0.90, 0.46), (-1.42, 0.46), (-1.62, 0.36),
             (-2.10, 0.36)]
CROSS = [(2.05, 0.40, 0.99), (1.08, 0.29, 0.99), (0.20, 0.27, 0.99), (-0.68, 0.27, 0.99), (-2.07, 0.36, 0.99)]  # y, z, width
CRADLE = (1.20, 1.82, 0.34, 0.34)       # engine cradle: y rear, y front, half width, z
REAR_FLOOR = (-1.46, -0.80, 0.50, 0.60)  # raised floor over the rear axle: y0, y1, z, half width

# ---- stage 2: axles, knuckles, drivetrain (left = -X: the driver side) ----------------------------------------------
HUB_X = TRACK / 2 - WHEEL_W / 2         # inner face of the wheel
KINGPIN_X = HUB_X - 0.055               # steering axis, just inboard of the wheel
LOWER_BALL_Z, UPPER_BALL_Z = 0.22, 0.43
LOWER_PIVOT = (0.28, 0.25)              # x, z of the lower arm on the subframe
UPPER_PIVOT = (0.42, 0.45)              # x, z of the upper arm under the rail
RACK = (AXLE_F - 0.19, 0.35, 0.36)      # y, z, half width of the steering rack
REAR_TUBE = 0.045                       # radius of the live rear axle
# exhaust centre line, engine to tail pipe (the tip sits on the right side, as in the sheet)
EXHAUST = [(0.22, 1.38, 0.36), (0.22, 1.05, 0.255), (0.22, -0.70, 0.255), (0.22, -0.95, 0.44), (0.22, -1.36, 0.44),
           (0.36, -1.58, 0.34), (0.42, -1.95, 0.32), (0.44, -2.14, 0.31)]

# ---- stage 3: springs and dampers (bottom point, top point; left side, mirrored) -----------------------------------
SPRING_F = ((0.37, AXLE_F, 0.512), (0.37, AXLE_F, 0.74))              # inboard of the bay walls, floor to tower
SPRING_R = ((0.33, AXLE_R - 0.11, 0.285), (0.33, AXLE_R - 0.11, 0.49))  # behind the axle, up to the floor
DAMPER_R = ((0.385, AXLE_R + 0.09, 0.265), (0.37, AXLE_R + 0.16, 0.495))
COIL_R, WIRE_R, COILS = 0.052, 0.012, 3

# ---- stage 4: wheels (axial position measured outwards from the wheel centre, radius) ------------------------------
SIDES = 16                              # 16 so every second face of one rim band is one of the 8 slots
TYRE = [(-0.105, 0.265), (-0.070, WHEEL_D / 2), (0.070, WHEEL_D / 2), (0.105, 0.265), (0.075, 0.195)]
RIM = [(0.060, 0.190), (0.108, 0.198), (0.090, 0.170), (0.090, 0.158), (0.090, 0.136)]
HUBCAP = [(0.086, 0.117), (0.106, 0.108), (0.122, 0.0)]


# ---- palette (assets/textures/palette.png cells) -------------------------------------------------------------------
def pal(col, row):
    img = bpy.data.images.get("palette.png") or bpy.data.images.load(os.path.join(ROOT, "assets", "textures", "palette.png"))
    w, h = img.size
    i = ((h - 1 - (row * 16 + 8)) * w + col * 16 + 8) * 4
    return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in img.pixels[i:i + 3])


CELLS = {"Paint": PAINT.get(VARIANT, PAINT["a"]), "Chassis": (5, 1), "Floor": (1, 0), "Axle": (6, 1), "Metal": (6, 0), "Rubber": (15, 0),
         "Engine": (1, 2), "Exhaust": (9, 1), "Tank": (5, 0),
         "Spring": (6, 2), "Damper": (3, 1),
         "Tyre": (15, 0), "Rim": (6, 0), "Hubcap": (6, 2), "Slot": (11, 0),
         "Chrome": (6, 2), "Trim": (11, 0), "Mirror": (14, 1), "Headlight": (14, 2), "Amber": (0, 3), "Red": (12, 0),
         "Reverse": (10, 2), "Plate": (10, 0), "Seat": (8, 1), "Dash": (5, 0), "Gauge": (10, 2),
         "CaseTan": (4, 2), "CaseBrown": (7, 0), "CaseBlue": (1, 0), "Roll": (10, 0), "RollLine": (10, 1),
         "Duffel": (2, 2), "Strap": (13, 1), "Cap": (13, 2)}
if VARIANT == "burnt":
    CELLS.update(sedan_burnt.CELLS)


def mats(*names):
    return [(n, pal(*CELLS[n])) for n in names]


# ==== stage 0: gauge (reference sheet as image empties in real scale, local only) ====================================
PX = 142.4                              # sheet pixels per metre
# view: (sheet x of the model's centre, sheet y of the ground, rotation, fixed axis, its value, sign of sheet right)
VIEWS = {"Side": (393.7, 375.3, (90, 0, -90), 0, 3.0, -1), "Front": (930.0, 375.3, (90, 0, 180), 1, -3.5, -1),
         "Rear": (930.0, 742.0, (90, 0, 0), 1, 3.5, 1)}


def gauge():
    if not os.path.exists(REF):
        return
    img = bpy.data.images.load(REF)
    w, h = img.size
    col = V.collection(COLLECTION)
    for name, (px, ground, rot, axis, value, sign) in VIEWS.items():
        e = bpy.data.objects.new(PREFIX + "Gauge_" + name, None)
        e.empty_display_type = "IMAGE"
        e.data = img
        e.empty_display_size = max(w, h) / PX
        u, v = (px - w / 2) / PX, (h / 2 - ground) / PX
        loc = [0.0, 0.0, -v]
        loc[axis] = value
        loc[1 - axis] = -sign * u
        e.location = loc
        e.rotation_euler = [math.radians(a) for a in rot]
        e.hide_render = True
        col.objects.link(e)


# ==== stage 1: platform and chassis ===================================================================================
def platform():
    c = W.Workshop(mats("Chassis"), 11)
    for s in (-1, 1):                                                                      # rails
        for (y0, z0), (y1, z1) in zip(RAIL_LINE, RAIL_LINE[1:]):
            c.bar((s * RAIL_X, y0, z0), (s * RAIL_X, y1, z1), (RAIL_W, RAIL_H), "Chassis", chamfer=0.0, extra=0.03)
    for y, z, width in CROSS:
        c.box((0, y, z), (width, 0.08, 0.07), "Chassis", chamfer=0.0)
    y0, y1, half, z = CRADLE
    for s in (-1, 1):
        c.box((s * half, (y0 + y1) / 2, z), (0.07, y1 - y0, 0.08), "Chassis", chamfer=0.0)
        for y in (y0 + 0.05, y1 - 0.05):                                                   # cradle feet to the rails
            c.box((s * (half + RAIL_X) / 2, y, z + 0.02), (RAIL_X - half + 0.06, 0.07, 0.05), "Chassis", chamfer=0.0)
    for y in (y0 + 0.04, y1 - 0.04):
        c.box((0, y, z - 0.01), (2 * half + 0.07, 0.08, 0.08), "Chassis", chamfer=0.0)
    chassis, r1 = c.build(PREFIX + "Chassis", COLLECTION)

    p = W.Workshop(mats("Floor", "Paint"), 12)
    fy0, fy1 = FLOOR_Y
    tw, th = TUNNEL                                            # floor in two halves: the tunnel is open underneath
    for s in (-1, 1):
        p.box((s * (FLOOR_HALF + tw / 2) / 2, (fy0 + fy1) / 2, FLOOR_Z + FLOOR_T / 2),
              (FLOOR_HALF - tw / 2, fy1 - fy0, FLOOR_T), "Floor", chamfer=0.0)
        p.box((s * (tw / 2 - 0.012), (fy0 + fy1) / 2, FLOOR_Z + th / 2 + 0.01), (0.025, fy1 - fy0, th + 0.01), "Floor")
    p.box((0, (fy0 + fy1) / 2, FLOOR_Z + th + 0.015), (tw, fy1 - fy0, 0.025), "Floor")
    ry0, ry1, rz, rh = REAR_FLOOR                              # the boot floor itself is built with the body (stage 5)
    p.box((0, (ry0 + ry1) / 2, rz + FLOOR_T / 2), (2 * rh, ry1 - ry0, FLOOR_T), "Floor", chamfer=0.0)
    p.bar((0, FLOOR_Y[0] + 0.01, FLOOR_Z + 0.02), (0, ry1 - 0.01, rz + 0.02), (2 * rh, FLOOR_T), "Floor", chamfer=0.0, extra=0.02)
    xs, ws, zb, zt = SILL
    for s in (-1, 1):
        p.box((s * xs, (fy0 + fy1) / 2, (zb + zt) / 2), (ws, fy1 - fy0 + 0.02, zt - zb), "Paint", chamfer=0.0)
    plat, r2 = p.build(PREFIX + "Platform", COLLECTION)
    return (chassis, r1), (plat, r2)


# ==== stage 2: axles, knuckles and drivetrain ========================================================================
def hub(w, s, y, z):
    """Brake drum and wheel flange facing out."""
    w.cylinder((s * (HUB_X - 0.035), y, z), 0.12, 0.05, "Axle", sides=8, rot=(0, 90, 0))
    w.cylinder((s * (HUB_X - 0.002), y, z), 0.065, 0.025, "Metal", sides=6, rot=(0, 90, 0))


def axles():
    pieces = []
    ry, rz, rh = RACK
    f = W.Workshop(mats("Axle", "Metal", "Rubber", "Chassis"), 21)
    f.box((0, AXLE_F, LOWER_PIVOT[1]), (2 * LOWER_PIVOT[0] + 0.1, 0.13, 0.08), "Axle", chamfer=0.0)   # subframe
    for s in (-1, 1):
        f.box((s * 0.30, AXLE_F, (LOWER_PIVOT[1] + 0.34) / 2), (0.07, 0.09, 0.34 - LOWER_PIVOT[1] + 0.02), "Axle")
        for pivot, ball_z in ((LOWER_PIVOT, LOWER_BALL_Z), (UPPER_PIVOT, UPPER_BALL_Z)):          # wishbones
            ball = (s * (KINGPIN_X - 0.012), AXLE_F, ball_z)
            for dy in (-0.14, 0.14):
                foot = (s * pivot[0], AXLE_F + dy, pivot[1])
                f.bar(foot, ball, (0.045, 0.035), "Axle", chamfer=0.0)
            f.lathe([(-0.022, 0.0), (0.0, 0.03), (0.022, 0.0)], "Metal", sides=6, pos=ball)
    f.cylinder((0, ry, rz), 0.032, 2 * rh, "Metal", sides=8, rot=(0, 90, 0))                       # steering rack
    for s in (-1, 1):
        f.cylinder((s * (rh - 0.02), ry, rz), 0.045, 0.08, "Rubber", sides=8, rot=(0, 90, 0))
        f.bar((s * rh, ry, rz), (s * (KINGPIN_X - 0.05), ry + 0.02, 0.31), (0.022, 0.022), "Metal", chamfer=0.0)
    ob, r = f.build(PREFIX + "FrontAxle", COLLECTION)
    pieces.append((ob, r))

    for side, s in (("FL", -1), ("FR", 1)):
        k = W.Workshop(mats("Axle", "Metal", "Chassis"), 22)
        k.bar((s * KINGPIN_X, AXLE_F, LOWER_BALL_Z), (s * KINGPIN_X, AXLE_F, UPPER_BALL_Z), (0.05, 0.06), "Axle",
              chamfer=0.0, extra=0.01)                                                            # upright
        k.cylinder((s * (KINGPIN_X + 0.01), AXLE_F, WHEEL_Z), 0.03, 0.07, "Metal", sides=8, rot=(0, 90, 0))
        k.bar((s * KINGPIN_X, AXLE_F, 0.31), (s * (KINGPIN_X - 0.05), ry + 0.02, 0.31), (0.035, 0.03), "Axle",
              chamfer=0.0)                                                                        # steering arm
        hub(k, s, AXLE_F, WHEEL_Z)
        ob, r = k.build(PREFIX + "Knuckle_" + side, COLLECTION)
        V.set_origin(ob, (s * KINGPIN_X, AXLE_F, WHEEL_Z))
        pieces.append((ob, r))

    a = W.Workshop(mats("Axle", "Metal", "Chassis"), 23)
    a.cylinder((0, AXLE_R, WHEEL_Z), REAR_TUBE, 2 * (HUB_X - 0.04), "Axle", sides=8, rot=(0, 90, 0))
    a.lathe([(-0.14, 0.05), (-0.09, 0.12), (0.0, 0.145), (0.09, 0.12), (0.14, 0.05)], "Axle", sides=10,
            rot=(0, 90, 0), pos=(0, AXLE_R, WHEEL_Z))                                             # differential
    a.cylinder((0, AXLE_R + 0.13, WHEEL_Z), 0.05, 0.07, "Metal", sides=8, rot=(90, 0, 0))          # pinion flange
    for s in (-1, 1):
        hub(a, s, AXLE_R, WHEEL_Z)
    ob, r = a.build(PREFIX + "RearAxle", COLLECTION)
    V.set_origin(ob, (0, AXLE_R, WHEEL_Z))
    pieces.append((ob, r))

    d = W.Workshop(mats("Engine", "Metal", "Axle", "Chassis", "Tank"), 24)
    d.box((0, 1.56, 0.52), (0.38, 0.56, 0.28), "Engine", chamfer=0.04)                             # engine block
    d.box((0, 1.56, 0.70), (0.24, 0.48, 0.09), "Chassis", chamfer=0.03)                            # valve cover
    d.cylinder((0, 1.50, 0.78), 0.15, 0.07, "Engine", sides=10)                                    # air filter
    d.box((0, 1.60, 0.34), (0.30, 0.42, 0.12), "Axle", chamfer=0.0)                               # sump
    d.cylinder((0, 1.86, 0.52), 0.09, 0.04, "Metal", sides=8, rot=(90, 0, 0))                      # pulley
    d.box((0, 2.00, 0.55), (0.62, 0.06, 0.34), "Metal", chamfer=0.0)                              # radiator
    d.lathe([(-0.24, 0.07), (-0.06, 0.09), (0.14, 0.13), (0.24, 0.16)], "Axle", sides=8, rot=(-90, 0, 0),
            pos=(0, 1.04, 0.38))                                                                   # gearbox
    d.bar((0, 0.82, 0.37), (0, AXLE_R + 0.15, WHEEL_Z), (0.06, 0.06), "Metal", chamfer=0.0)      # driveshaft
    for p0, p1 in (((0, 0.80, 0.37), (0, 0.72, 0.364)), ((0, AXLE_R + 0.27, 0.309), (0, AXLE_R + 0.18, 0.306))):
        d.bar(p0, p1, (0.09, 0.09), "Chassis", chamfer=0.0)                                      # joints
    d.box((-0.20, -1.82, 0.32), (0.54, 0.46, 0.16), "Tank", chamfer=0.0)                          # fuel tank
    for y in (-1.70, -1.94):
        d.box((-0.20, y, 0.32), (0.56, 0.035, 0.175), "Chassis")                                   # tank straps
    ob, r = d.build(PREFIX + "Drivetrain", COLLECTION)
    pieces.append((ob, r))

    e = W.Workshop(mats("Exhaust", "Metal"), 25)
    for p0, p1 in zip(EXHAUST, EXHAUST[1:]):
        e.bar(p0, p1, (0.045, 0.045), "Exhaust", chamfer=0.0, extra=0.012)
    e.cylinder((0.22, -0.30, 0.255), 0.05, 0.46, "Exhaust", sides=8, rot=(90, 0, 0))              # resonator
    e.cylinder((0.38, -1.75, 0.33), 0.08, 0.34, "Exhaust", sides=8, rot=(90, 0, 0))               # muffler
    e.cylinder((0.44, -2.16, 0.31), 0.03, 0.06, "Metal", sides=8, rot=(90, 0, 0))                  # tip
    ob, r = e.build(PREFIX + "Exhaust", COLLECTION)
    pieces.append((ob, r))
    return pieces


# ==== stage 3: springs and dampers ===================================================================================
def coil(w, p0, p1, steps=5):
    """Few fat coils from p0 to p1 (5 points per turn, square wire: cheap)."""
    a, b = Vector(p0), Vector(p1)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    n = COILS * steps
    pts = [a.lerp(b, k / n) + COIL_R * (math.cos(2 * math.pi * k / steps) * u + math.sin(2 * math.pi * k / steps) * v)
           for k in range(n + 1)]
    w.tube(pts, WIRE_R, "Spring", sides=4)


def damper(w, p0, p1):
    a, b = Vector(p0), Vector(p1)
    w.tube([a, a.lerp(b, 0.62)], 0.026, "Damper", sides=6)
    w.tube([a.lerp(b, 0.55), b], 0.012, "Metal", sides=6)


def suspension():
    pieces = []
    for side, s, y in (("FL", -1, "F"), ("FR", 1, "F"), ("RL", -1, "R"), ("RR", 1, "R")):
        spring = SPRING_F if y == "F" else SPRING_R
        shock = SPRING_F if y == "F" else DAMPER_R                  # front: damper inside the coil
        for kind, pts in (("Spring", spring), ("Damper", shock)):
            p0, p1 = (Vector((s * q[0], q[1], q[2])) for q in pts)
            w = W.Workshop(mats("Spring", "Damper", "Metal"), 41)
            (coil if kind == "Spring" else damper)(w, p0, p1)
            ob, r = w.build(f"{PREFIX}{kind}_{side}", COLLECTION)
            V.set_origin(ob, p1)                                    # pivot at the top mount
            pieces.append((ob, r))

    # seats and mounts, joined into the part they belong to
    top = W.Workshop(mats("Chassis"), 42)
    beam = W.Workshop(mats("Axle"), 44)
    (fx0, fy, fz0), (fx1, _, fz1) = SPRING_F
    (rx, ry, rz0), (_, _, rz1) = SPRING_R
    for s in (-1, 1):
        top.box((s * fx1, fy, fz1 + 0.022), (0.12, 0.17, 0.025), "Chassis", chamfer=0.0)            # tower cap
        for dy in (-0.09, 0.09):                                                                    # tower legs
            top.bar((s * 0.415, fy + dy, 0.495), (s * 0.405, fy + dy * 0.97, fz1 + 0.02), (0.03, 0.025), "Chassis",
                    chamfer=0.0)
        top.box((s * fx0, fy, fz0 - 0.008), (0.12, 0.14, 0.016), "Chassis", chamfer=0.0)            # seat on the floor
        beam.cylinder((s * rx, ry, rz0 - 0.012), 0.07, 0.022, "Axle", sides=8)                      # seat behind axle
        beam.bar((s * rx, AXLE_R, WHEEL_Z - 0.04), (s * rx, ry, rz0 - 0.02), (0.07, 0.03), "Axle", chamfer=0.0)
        (dx, dy_, dz), (tx, ty, tz) = DAMPER_R
        beam.bar((s * dx, AXLE_R, WHEEL_Z - 0.03), (s * dx, dy_, dz), (0.04, 0.025), "Axle", chamfer=0.0)
        top.box((s * tx, ty, tz + 0.012), (0.06, 0.06, 0.02), "Chassis")
        top.cylinder((s * rx, ry, rz1 + 0.01), 0.065, 0.02, "Chassis", sides=8)
    for w, name, target in ((top, "Mounts", "Chassis"), (beam, "SeatR", "RearAxle")):
        ob, _ = w.build(PREFIX + name, COLLECTION)
        base = bpy.data.objects[PREFIX + target]
        origin = base.location.copy()
        V.join(base, [ob])
        pieces.append((base, V.check_object(base)))
        assert (base.location - origin).length < 1e-6, "join moved the pivot"
    return pieces


# ==== stage 4: wheels ================================================================================================
def wheel(w, s, y):
    if VARIANT == "burnt":
        return sedan_burnt.wheel(types.SimpleNamespace(**globals()), w, s, y)
    pos, turn = (s * TRACK / 2, y, WHEEL_Z), (0, 90 * s, 0)                    # lathe axis (local z) points outwards
    w.lathe(TYRE, "Tyre", sides=SIDES, rot=turn, pos=pos)
    mark = w.mark()
    w.lathe(RIM, "Rim", sides=SIDES)                                           # built at the origin, painted, moved
    verts, faces = w.since(mark)
    step = 2 * math.pi / SIDES
    for f in faces:
        c = f.calc_center_median()
        if RIM[-1][1] < math.hypot(c.x, c.y) < RIM[-2][1] and round(math.atan2(c.y, c.x) / step) % 2 == 0:
            w.paint([f], "Slot")
    w.move(verts, turn, pos)
    w.lathe(HUBCAP, "Hubcap", sides=SIDES, rot=turn, pos=pos)


def wheels():
    pieces = []
    for side, s, y in (("FL", -1, AXLE_F), ("FR", 1, AXLE_F), ("RL", -1, AXLE_R), ("RR", 1, AXLE_R)):
        w = W.Workshop(mats("Tyre", "Rim", "Hubcap", "Slot"), 51)
        wheel(w, s, y)
        ob, r = w.build(PREFIX + "Wheel_" + side, COLLECTION)
        V.set_origin(ob, (s * TRACK / 2, y, WHEEL_Z))
        parent = bpy.data.objects[PREFIX + ("Knuckle_" + side if side[0] == "F" else "RearAxle")]
        V.parent_keep(ob, parent)
        pieces.append((ob, r))
    return pieces


# ==== clearance check ================================================================================================
def bvh(ob, angle=0.0, pivot=(0, 0, 0)):
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    m = ob.matrix_world
    if angle:
        m = Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-Vector(pivot)) @ m
    return BVHTree.FromPolygons([m @ v.co for v in ob.data.vertices], [list(f.vertices) for f in ob.data.polygons])


def clearances(wheels):
    get = lambda n: bpy.data.objects[PREFIX + n]
    others = [get("Exhaust"), get("Drivetrain"), get("Platform")] + wheels
    for side in ("FL", "FR", "RL", "RR"):
        for kind in ("Spring", "Damper"):
            ob = get(f"{kind}_{side}")
            mine = bvh(ob)
            below = lambda i: (ob.matrix_world @ ob.data.polygons[i].center).z < ob.location.z - 0.04   # ignore the top seat
            hits = [o.name for o in others + [get("Chassis")] if any(below(i) for i, _ in mine.overlap(bvh(o)))]
            if hits:
                print("HIT", ob.name, hits)
    g = W.Workshop(mats("Chassis"), 45)
    g.cylinder((-TRACK / 2, AXLE_F, WHEEL_Z), WHEEL_D / 2, WHEEL_W, "Chassis", sides=16, rot=(0, 90, 0))
    one, _ = g.build(PREFIX + "Tmp_Lock", COLLECTION)
    fixed = [bvh(get("Chassis"))] + [bvh(get(n)) for n in ("Spring_FL", "Drivetrain")]
    for deg in range(0, 41, 2):
        if any(bvh(one, math.radians(a), (-KINGPIN_X, AXLE_F, 0)).overlap(f) for a in (deg, -deg) for f in fixed):
            print("LOCK front wheel touches the structure at", deg, "degrees")
            break
    else:
        print("LOCK clear to 40 degrees")
    V.remove(one)


# ==== review renders =================================================================================================
def ghost_wheels():
    """Wire stand-ins at the wheel positions, review only (removed again)."""
    g = W.Workshop(mats("Chassis"), 31)
    for s in (-1, 1):
        for y in (AXLE_F, AXLE_R):
            g.cylinder((s * TRACK / 2, y, WHEEL_Z), WHEEL_D / 2, WHEEL_W, "Chassis", sides=16, rot=(0, 90, 0))
    o, _ = g.build(PREFIX + "Tmp_Wheels", COLLECTION)
    return o


def camera(name, loc, rot, ortho, res):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.location = loc
    cam.rotation_euler = [math.radians(a) for a in rot]
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    return cam


def shoot(path, transparent=False):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE" if VARIANT == "burnt" else "MATERIAL"
    sc.display.shading.show_cavity = True
    sc.display.shading.cavity_type = "WORLD"
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = transparent
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.55, 0.6, 0.66)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def overlay(view, path):
    """The model drawn over the reference crop (same scale and place), half transparent."""
    if not os.path.exists(REF):
        return
    k = 427.1                                                  # crop pixels per metre (3 x sheet)
    if view == "side":
        x0, y0, w, h = 60, TOP[0], 1980, (385 - TOP[0]) * 3
        cam = camera("cam", (-10, (1001 - w / 2) / k, ((375.3 - y0) * 3 - h / 2) / k), (90, 0, -90), w / k, (w, h))
    elif view == "front":
        x0, y0, w, h = 780, TOP[0], 900, (385 - TOP[0]) * 3
        cam = camera("cam", (0, 10, ((375.3 - y0) * 3 - h / 2) / k), (90, 0, 180), max(w, h) / k, (w, h))
    elif view == "rear":
        x0, y0, w, h = 780, TOP[1], 900, (750 - TOP[1]) * 3
        cam = camera("cam", (0, -10, ((742 - y0) * 3 - h / 2) / k), (90, 0, 0), max(w, h) / k, (w, h))
    else:
        x0, y0, w, h = 60, 480, 1980, 840
        cam = camera("cam", ((437 - h / 2) / k, (1003 - w / 2) / k, 10), (0, 0, -90), w / k, (w, h))
    shoot(path, transparent=True)
    bpy.data.objects.remove(cam)
    sheet = bpy.data.images.load(REF)
    sw, sh = sheet.size
    a = np.array(sheet.pixels[:], dtype=np.float32).reshape(sh, sw, 4)[::-1]
    crop = np.repeat(np.repeat(a[y0:y0 + h // 3, x0:x0 + w // 3], 3, axis=0), 3, axis=1)
    model = bpy.data.images.load(path)
    m = np.array(model.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    alpha = m[..., 3:4] * 0.65
    out = crop.copy()
    out[..., :3] = crop[..., :3] * (1 - alpha) + m[..., :3] * alpha
    img = bpy.data.images.new("overlay", w, h, alpha=True)
    img.pixels[:] = out[::-1].ravel()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def view(target, az, el, ortho, res, path, fit=None):
    """Ortho render from azimuth (0 = from the front) and elevation, aimed at target."""
    a, e = math.radians(az), math.radians(el)
    loc = target + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * 12
    cam = camera("cam", loc, (0, 0, 0), fit or ortho, res)
    cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    shoot(path)
    bpy.data.objects.remove(cam)


def see_through():
    lids = [bpy.data.objects[PREFIX + n] for n in ("Hood", "Trunk")]
    for o in lids:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, xs, ys in (("bay", 0.66, (1.09, 2.12)), ("boot", 0.68, (-2.10, -1.20))):
        bad = 0
        for x in np.linspace(-xs, xs, 69):
            for y in np.linspace(*ys, 52):
                hit, at, _, _, ob, _ = bpy.context.scene.ray_cast(dg, (x, y, 1.6), (0, 0, -1))
                bad += not hit or at.z < 0.37 or "Wheel" in ob.name
        print("SEE-THROUGH", name, bad)
    for o in lids:
        o.hide_set(False)


def review():
    centre = Vector((0, 0, 0.35))
    for name, az, el in (("front34", -35, 28), ("rear34", 145, 28), ("under", -35, -55)):
        a, e = math.radians(az), math.radians(el)
        loc = centre + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * 12
        cam = camera("cam", loc, (0, 0, 0), 5.8, (1400, 900))
        cam.rotation_euler = (centre - loc).to_track_quat("-Z", "Y").to_euler()
        shoot(os.path.join(OUT, f"stage{STAGE}_{name}.png"))
        bpy.data.objects.remove(cam)
    cam = camera("cam", (0, 0, -10), (180, 0, 90), 5.0, (1400, 800))       # straight up from below
    shoot(os.path.join(OUT, f"stage{STAGE}_bottom.png"))
    bpy.data.objects.remove(cam)
    plat = bpy.data.objects.get(PREFIX + "Platform")
    if 2 <= STAGE < 5 and plat:                                                    # running gear without the floor
        plat.hide_render = True
        loc = centre + Vector((-0.55, 0.62, 0.56)) * 12
        cam = camera("cam", loc, (0, 0, 0), 5.2, (1400, 900))
        cam.rotation_euler = (centre - loc).to_track_quat("-Z", "Y").to_euler()
        shoot(os.path.join(OUT, f"stage{STAGE}_gear.png"))
        bpy.data.objects.remove(cam)
        plat.hide_render = False
    if STAGE == 4:                                                     # one wheel, almost straight on
        tgt = Vector((-TRACK / 2, AXLE_F, WHEEL_Z))
        loc = tgt + Vector((-1, 0.32, 0.16)).normalized() * 8
        cam = camera("cam", loc, (0, 0, 0), 0.9, (900, 800))
        cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        shoot(os.path.join(OUT, f"stage{STAGE}_wheel.png"))
        bpy.data.objects.remove(cam)
    if STAGE == 3:                                                     # close-ups of one front and one rear corner
        hidden = [o for o in bpy.data.objects if o.name in (PREFIX + "Platform", PREFIX + "Tmp_Wheels")]
        for o in hidden:
            o.hide_render = True
        for name, target, direction in (("front_corner", (-0.4, AXLE_F, 0.45), (-0.5, 0.75, 0.45)),
                                        ("rear_corner", (-0.3, AXLE_R, 0.38), (-0.55, -0.75, 0.30))):
            tgt = Vector(target)
            loc = tgt + Vector(direction).normalized() * 8
            cam = camera("cam", loc, (0, 0, 0), 1.5, (1100, 800))
            cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
            shoot(os.path.join(OUT, f"stage{STAGE}_{name}.png"))
            bpy.data.objects.remove(cam)
        for o in hidden:
            o.hide_render = False
    if STAGE >= 5:
        views = [("front", 0, 4), ("rear", 180, 4), ("side", -90, 4)]
        for name, az, el in views:
            view(centre + Vector((0, 0, 0.35 if VARIANT != "loaded" else 0.55)), az, el, 5.0,
                 (1400, 900) if name == "side" else (900, 800), os.path.join(OUT, f"stage{STAGE}_{name}.png"),
                 None if name == "side" else 2.4 if VARIANT != "loaded" else 2.7)
        pose = {"Door_FL": ("z", -50), "Door_RL": ("z", -45), "Door_FR": ("z", 50), "Door_RR": ("z", 45),
                "Hood": ("x", 48), "Trunk": ("x", -55)}
        moved = []
        for part, (axis, deg) in pose.items():
            o = bpy.data.objects.get(PREFIX + part)
            if not o:
                continue
            setattr(o.rotation_euler, axis, math.radians(deg))
            moved.append(o)
        view(centre + Vector((0, 0, 0.3)), -40, 32, 6.4, (1400, 900), os.path.join(OUT, f"stage{STAGE}_open.png"))
        bg = bpy.context.scene.world.color.copy() if bpy.context.scene.world else None
        for name, target, az in (("bay", (0, 1.55, 0.65), -65), ("boot", (0, -1.65, 0.65), 168)):
            view(Vector(target), az, 52, 2.5, (1100, 800), os.path.join(OUT, f"stage{STAGE}_{name}.png"))
        for o in moved:
            o.rotation_euler = (0, 0, 0)
    if STAGE >= 7:                                                     # what the driver sees
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        bpy.context.scene.collection.objects.link(cam)
        cam.data.lens, cam.data.clip_start = 16, 0.05
        cam.location = bpy.data.objects["Cam_Driver"].location
        cam.rotation_euler = (math.radians(80), 0, math.radians(-12))
        sc = bpy.context.scene
        sc.camera, sc.render.resolution_x, sc.render.resolution_y = cam, 1400, 900
        shoot(os.path.join(OUT, f"stage{STAGE}_driver.png"))
        bpy.data.objects.remove(cam)
    overlay("side", os.path.join(OUT, f"stage{STAGE}_side_over_ref.png"))
    overlay("top", os.path.join(OUT, f"stage{STAGE}_top_over_ref.png"))
    if STAGE >= 5:
        overlay("front", os.path.join(OUT, f"stage{STAGE}_front_over_ref.png"))
        overlay("rear", os.path.join(OUT, f"stage{STAGE}_rear_over_ref.png"))


# ==== main ===========================================================================================================
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    gauge()
    checks = []
    if STAGE >= 1:
        checks += platform()
    if STAGE >= 2:
        checks += axles()
    if STAGE >= 3:
        checks += suspension()
        checks = list({o.name: (o, r) for o, r in checks}.values())      # joined pieces: keep the last check
    if STAGE >= 4:
        checks += wheels()
    me = types.SimpleNamespace(**globals())                          # what the stage modules share
    if STAGE >= 5:
        checks += sedan_body.build(me)
    if STAGE >= 6:
        checks += sedan_trim.build(me)
    if STAGE >= 7:
        checks += sedan_interior.build(me)
    if STAGE >= 6 and VARIANT == "loaded":
        checks += sedan_load.build(me)
    if STAGE >= 6 and VARIANT == "burnt":
        checks = sedan_burnt.finish(me, checks)
    checks = list({o.name: (o, r) for o, r in checks}.values())
    for ob, result in checks:
        print("PIECE", ob.name, "check", result, "tris", V.tris([ob]))
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    left = [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name]
    print("LEFTOVER", left)
    ghosts = None if STAGE >= 4 else ghost_wheels()
    if STAGE >= 3:
        clearances([ghosts] if ghosts else [o for o, _ in checks if "_Wheel_" in o.name])
    if STAGE >= 5:
        see_through()
    if VARIANT == "burnt":
        sedan_burnt.settle(me)
    review()
    if ghosts:
        V.remove(ghosts)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "sedan_work.blend"))
    if STAGE >= 8:
        import sedan_export                                            # changes the scene: last
        sedan_export.run(me, "vehicle_car_sedan_" + VARIANT)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":      # build_small.py imports the shared helpers
    main()
