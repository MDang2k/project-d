"""Frame, running gear, tub, cowl, fenders, engine bay, hood and wheels of the allied jeep (tools/build_jeep_allied.py).
`B` is the namespace build_jeep_allied.py shares (numbers, shop(), piece()). Metres, +Y forward, driver at -X."""
import math

import bpy
from mathutils import Matrix

import vehicle as V
import sedan_body as S
import tyre_tread


def arc(yc, zc, r, a0, a1, n):
    """Points (y, z) of a circle round (yc, zc) from angle a0 to a1 (degrees from +Y, counter-clockwise)."""
    return [(yc + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), zc + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


def along_x(u, v, d):
    return (d, u, v)


def side(w, mat, outline, s, x0, x1):
    """Plate with the side outline [(y, z)] between x0 and x1 (mirrored for s = -1)."""
    a, b = sorted((s * x0, s * x1))
    S.prism_on(w, mat, outline, along_x, a, b)


def rear_arch(B):
    za, zb, r = 0.46, 0.41, B.ARCH_R
    return arc(B.AXLE_R, B.HUB_Z, r, 180 - math.degrees(math.asin((za - B.HUB_Z) / r)),
               math.degrees(math.asin((zb - B.HUB_Z) / r)), 9)


def front_arch(B):
    r = B.ARCH_R
    return arc(B.AXLE_F, B.HUB_Z, r, 180 - math.degrees(math.asin((0.41 - B.HUB_Z) / r)),
               math.degrees(math.acos((B.NOSE - B.AXLE_F) / r)), 9)


# ==== frame, axles, springs, drivetrain ==============================================================================
def chassis(B):
    w = B.shop("Chassis")
    for s in (-1, 1):
        w.bar((s * 0.33, 1.50, 0.375), (s * 0.33, -1.56, 0.375), (0.06, 0.10), "Chassis", chamfer=0.0)
    for y, width, z in ((1.40, 0.68, 0.375), (0.62, 0.68, 0.375), (-0.12, 0.68, 0.375), (-0.60, 0.68, 0.375),
                        (-1.40, 0.68, 0.375)):
        w.box((0, y, z), (width, 0.06, 0.07), "Chassis")
    return [B.piece(w, "Chassis")]


def leaf(w, x, y, half, mat="Axle"):
    """Leaf spring under a rail: two arms from the centre up to the shackles."""
    for e in (-1, 1):
        w.bar((x, y, 0.268), (x, y + e * half, 0.315), (0.05, 0.024), mat, chamfer=0.0, extra=0.004)


def running_gear(B):
    out = []
    for name, y, diff_x, front in (("AxleFront", B.AXLE_F, -0.12, True), ("AxleRear", B.AXLE_R, 0.11, False)):
        w = B.shop("Axle", "Metal", "Chassis")
        w.bar((-0.64, y, B.HUB_Z), (0.64, y, B.HUB_Z), (0.075, 0.075), "Axle", chamfer=0.0)
        w.lathe([(-0.10, 0.05), (-0.055, 0.105), (0.055, 0.105), (0.10, 0.05)], "Axle", sides=8, rot=(90, 0, 0),
                pos=(diff_x, y, 0.315))
        w.cylinder((diff_x, y + (0.12 if front else -0.12), 0.315), 0.034, 0.08, "Metal", sides=6, rot=(90, 0, 0))
        for s in (-1, 1):
            w.box((s * 0.33, y, 0.292), (0.09, 0.15, 0.04), "Chassis")                                  # spring seat
            leaf(w, s * 0.33, y, 0.47)
            for e in (-1, 1):
                w.bar((s * 0.33, y + e * 0.465, 0.31), (s * 0.33, y + e * 0.53, 0.34), (0.04, 0.03), "Chassis",
                      chamfer=0.0)                                                                       # shackle
            w.box((s * 0.375, y + 0.045, 0.375), (0.05, 0.05, 0.15), "Metal")                           # shock absorber
        if front:
            w.bar((-0.55, y + 0.16, 0.30), (0.55, y + 0.16, 0.30), (0.026, 0.026), "Metal", chamfer=0.0)   # tie rod
            for s in (-1, 1):
                w.bar((s * 0.55, y + 0.16, 0.30), (s * 0.59, y + 0.04, 0.33), (0.026, 0.026), "Metal", chamfer=0.0)
        out.append(B.piece(w, name))

    d = B.shop("Axle", "Metal", "Exhaust", "Chassis")
    d.box((0, 0.42, 0.32), (0.30, 0.50, 0.22), "Axle", chamfer=0.04)                                    # gearbox
    d.box((0, -0.10, 0.31), (0.26, 0.34, 0.20), "Axle", chamfer=0.04)                                   # transfer case
    d.bar((0.0, -0.20, 0.32), (B.DIFF_R, B.AXLE_R + 0.12, 0.32), (0.04, 0.04), "Metal", chamfer=0.0)      # propeller shafts
    d.bar((0.0, 0.10, 0.32), (B.DIFF_F, B.AXLE_F - 0.12, 0.31), (0.04, 0.04), "Metal", chamfer=0.0)
    for p0, p1 in (((-0.22, 0.95, 0.30), (-0.20, 0.40, 0.255)), ((-0.20, 0.40, 0.255), (-0.20, -0.62, 0.255))):
        d.bar(p0, p1, (0.045, 0.045), "Exhaust", chamfer=0.0, extra=0.012)                              # exhaust pipe
    d.cylinder((-0.20, -0.86, 0.255), 0.062, 0.46, "Exhaust", sides=8, rot=(90, 0, 0))                  # muffler
    d.bar((-0.20, -1.08, 0.255), (-0.20, -1.60, 0.285), (0.04, 0.04), "Exhaust", chamfer=0.0, extra=0.01)
    for y in (0.20, -0.45, -1.10):                                                                       # hangers
        d.bar((-0.20, y, 0.27), (-0.32, y, 0.34), (0.025, 0.025), "Chassis", chamfer=0.0)
    out.append(B.piece(d, "Drivetrain"))
    return out


# ==== wheels =========================================================================================================
def wheel_parts(B, w, turn, pos):
    w.lathe(list(B.TYRE), "Rubber", sides=B.SIDES, rot=turn, pos=pos)
    w.lathe(list(B.RIM), "Rim", sides=B.SIDES, rot=turn, pos=pos)
    out = 0.086 if turn[1] > 0 else -0.086
    for k in range(5):
        a = 2 * math.pi * k / 5
        w.cylinder((pos[0] + out, pos[1] + 0.085 * math.sin(a), pos[2] + 0.085 * math.cos(a)), 0.014, 0.022, "Hubcap",
                   sides=3, rot=turn)


def wheels(B):
    out = []
    for corner, s, y in (("FL", -1, B.AXLE_F), ("FR", 1, B.AXLE_F), ("RL", -1, B.AXLE_R), ("RR", 1, B.AXLE_R)):
        w = B.shop("Rubber", "Rim", "Hubcap")
        pos = (s * B.TRACK_X, y, B.HUB_Z)
        wheel_parts(B, w, (0, 90 * s, 0), pos)
        ob = B.piece(w, "Wheel_" + corner, origin=pos)
        tyre_tread.wrap(ob, s, B.TYRE, B.TYRE_V, B.SIDES, B.OUT)
        out.append(ob)
    # the spare on the rear panel: built like a wheel with its axis along x, then turned to point backwards
    w = B.shop("Rubber", "Rim", "Hubcap")
    wheel_parts(B, w, (0, -90, 0), (0, 0, 0))
    ob = B.piece(w, "Spare")
    tyre_tread.wrap(ob, -1, B.TYRE, B.TYRE_V, B.SIDES, B.OUT)
    ob.data.transform(Matrix.Translation(B.SPARE) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    out.append(ob)
    return out


# ==== tub, cab sides, cowl ===========================================================================================
def side_outline(B):
    top = [(0.275, 0.71), (-0.30, 0.71), (-0.36, 0.72), (-0.42, 0.78), (-0.47, 0.865), (-0.52, 0.955), (-1.508, 0.955),
           (-1.508, 0.46)]
    return top + rear_arch(B) + [(0.275, 0.41)]


def tub(B):
    w = B.shop("Paint", "PaintDark", "Floor", "Fade", "Trim", "Chassis", "Metal")
    for s in (-1, 1):
        side(w, "Paint", side_outline(B), s, 0.675, 0.725)
        w.box((s * 0.475, -0.945, 0.62), (0.03, 0.80, 0.34), "PaintDark")                                # wheel house wall
        w.box((s * 0.585, -0.945, 0.76), (0.26, 0.80, 0.07), "Fade", chamfer=0.02)                       # wheel house top
    w.box((0, -1.505, 0.705), (1.46, 0.03, 0.50), "Paint")                                               # rear panel
    w.box((0, -1.505, 0.44), (0.72, 0.03, 0.06), "PaintDark")                                            # tail pan
    w.box((0, -0.1375, 0.435), (1.40, 0.825, 0.03), "Floor")                                             # floor, cab
    w.box((0, -1.005, 0.435), (0.98, 0.97, 0.03), "Floor")                                               # floor, tub
    w.box((0, 0.075, 0.515), (0.22, 0.45, 0.15), "Floor", chamfer=0.03)                                  # gearbox tunnel
    w.box((0, -1.08, 0.46), (0.66, 0.50, 0.04), "PaintDark")                                             # rear floor panel
    # cowl: loft from the hood to the windscreen
    half = lambda wd: [(0, 0.42), (wd - 0.03, 0.42), (wd, 0.45), (wd, 0.94), (wd - 0.05, 1.01), (0, 1.01)]
    V.loft(w.bm, [(0.275, half(0.69)), (0.585, half(0.60))], mat=w.index["Paint"])
    for s in (-1, 1):                                                                                    # rails on the tub
        for z in (1.04, 0.985):
            w.bar((s * 0.715, -0.52, z), (s * 0.715, -1.50, z), (0.026, 0.026), "Metal", chamfer=0.0, extra=0.012)
            w.bar((s * 0.715, -1.50, z), (s * 0.50, -1.545, z), (0.026, 0.026), "Metal", chamfer=0.0, extra=0.012)
        w.bar((s * 0.715, -0.52, 0.90), (s * 0.715, -0.52, 1.04), (0.034, 0.034), "Metal", chamfer=0.0, extra=0.01)
        w.bar((s * 0.715, -1.40, 0.90), (s * 0.715, -1.40, 1.04), (0.034, 0.034), "Metal", chamfer=0.0, extra=0.01)
    return [B.piece(w, "Body")]


# ==== fenders, grille, engine bay =====================================================================================
def fenders(B):
    w = B.shop("Paint", "PaintDark", "Fade", "Chassis")
    wall = [(B.NOSE, 0.82), (0.847, 0.82), (0.50, 0.41)] + front_arch(B)
    for s in (-1, 1):
        side(w, "Paint", wall, s, 0.755, 0.785)
        w.box((s * 0.6425, 1.1575, 0.8125), (0.285, 0.615, 0.025), "Fade", chamfer=0.03)                 # shelf
        w.box((s * 0.595, 0.71, 0.8125), (0.19, 0.32, 0.025), "Fade", chamfer=0.01)                      # shelf, to the cowl
        w.box((s * 0.5125, 1.0, 0.60), (0.025, 0.80, 0.42), "PaintDark")                                 # bay wall
        w.box((s * 0.65, B.NOSE - 0.015, 0.69), (0.26, 0.03, 0.26), "Paint", chamfer=0.02)               # fender nose
    w.box((0, 1.0, 0.392), (1.02, 0.80, 0.025), "Chassis")                                              # skid plate
    return [B.piece(w, "Fenders")]


def grille(B):
    w = B.shop("Paint", "Trim", "PaintDark", "Headlight")
    w.box((0, 1.43, 0.7475), (1.04, 0.07, 0.455), "Paint", chamfer=0.04)
    for k in range(9):
        w.box(((k - 4) * 0.078, B.NOSE + 0.001, 0.745), (0.048, 0.014, 0.34), "Trim")
    for s in (-1, 1):
        at = (s * 0.42, B.NOSE, 0.86)
        w.lathe([(-0.06, 0.085), (0.0, 0.095), (0.03, 0.09)], "PaintDark", sides=10, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.026, 0.078), (0.046, 0.0)], "Headlight", sides=10, rot=(-90, 0, 0), pos=at)
    return [B.piece(w, "Grille")]


def engine(B):
    w = B.shop("Engine", "Metal", "Chassis", "Exhaust", "Trim", "Axle")
    w.box((0, 0.98, 0.62), (0.34, 0.46, 0.30), "Engine", chamfer=0.03)
    w.box((0, 0.98, 0.455), (0.24, 0.34, 0.115), "Axle")                                               # sump, on the skid plate
    w.box((0, 0.98, 0.80), (0.30, 0.44, 0.07), "Chassis", chamfer=0.02)                                # head
    w.box((-0.12, 0.98, 0.855), (0.08, 0.40, 0.05), "Metal")                                           # manifold
    w.cylinder((-0.20, 0.76, 0.80), 0.07, 0.15, "Chassis", sides=8)                                    # air cleaner
    w.box((0.28, 0.84, 0.51), (0.19, 0.24, 0.21), "Chassis")                                           # battery, on the skid plate
    w.box((0, 1.37, 0.74), (0.62, 0.06, 0.46), "Metal")                                                # radiator
    w.lathe([(-0.012, 0.19), (0.012, 0.19)], "Metal", sides=8, rot=(-90, 0, 0), pos=(0, 1.30, 0.74))   # fan
    w.cylinder((0, 1.30, 0.74), 0.04, 0.09, "Chassis", sides=6, rot=(90, 0, 0))
    w.box((0, 0.69, 0.66), (0.28, 0.16, 0.22), "Axle", chamfer=0.03)                                   # bell housing
    return [B.piece(w, "Engine")]


def hood(B):
    w = B.shop("Paint", "PaintDark", "Trim")
    hw = 0.55
    u = [(-hw, 0.84), (-hw, 0.97), (-hw + 0.04, 1.01), (hw - 0.04, 1.01), (hw, 0.97), (hw, 0.84), (hw - 0.025, 0.84),
         (hw - 0.025, 0.965), (hw - 0.05, 0.985), (-hw + 0.05, 0.985), (-hw + 0.025, 0.965), (-hw + 0.025, 0.84)]
    S.prism_on(w, "Paint", u, lambda a, b, d: (a, d, b), B.HOOD_Y0, B.NOSE)
    w.box((0, 1.06, 1.011), (0.026, 0.60, 0.008), "PaintDark")                                         # centre ridge
    for s in (-1, 1):
        w.box((s * 0.552, 1.40, 0.90), (0.014, 0.05, 0.05), "Trim")                                     # latches
        w.box((s * 0.30, B.HOOD_Y0 + 0.02, 1.0), (0.10, 0.03, 0.02), "Trim")                           # hinges
    return [B.piece(w, "Hood", origin=(0, B.HOOD_Y0, 1.0))]
