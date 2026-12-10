"""Stage 7 of the sedan: seats, dash, steering wheel and its axis, gear lever, driver camera and cargo slots.
Left-hand drive: the driver sits at -X. `B` is the build_sedan module."""
import math

import bmesh
from mathutils import Vector

import rings as R
import vehicle as V
import workshop as W

DRIVER_X = -0.38
FRONT_SEAT_Y = 0.20
WHEEL_C = (DRIVER_X, 0.62, 0.98)        # steering wheel centre
WHEEL_R, WHEEL_T, TILT = 0.19, 0.017, 25.0      # radius, rim thickness, degrees from vertical
EYE = (DRIVER_X, 0.14, 1.24)
SLOTS = {"Glovebox": [(0.38, 0.80, 0.86)], "FrontSeat": [(0.38, 0.25, 0.62)],
         "BackSeat": [(-0.36, -0.78, 0.76), (0.36, -0.78, 0.76)], "Trunk": [(-0.25, -1.45, 0.58), (0.25, -1.75, 0.58)]}


def seats(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.38
        w.box((x, FRONT_SEAT_Y, 0.385), (0.40, 0.36, 0.10), "Dash")                                   # runners
        w.box((x, FRONT_SEAT_Y + 0.02, 0.49), (0.50, 0.50, 0.13), "Seat", chamfer=0.05)
        w.box((x, FRONT_SEAT_Y - 0.27, 0.80), (0.48, 0.12, 0.58), "Seat", chamfer=0.045, rot=(12, 0, 0))
        w.box((x, FRONT_SEAT_Y - 0.35, 1.17), (0.23, 0.08, 0.13), "Seat", chamfer=0.03, rot=(8, 0, 0))
        for dx in (-0.06, 0.06):
            w.bar((x + dx, FRONT_SEAT_Y - 0.32, 1.04), (x + dx, FRONT_SEAT_Y - 0.345, 1.12), (0.018, 0.018), "Dash")
    w.box((0, -0.80, 0.45), (1.22, 0.40, 0.22), "Dash")                                                # rear riser
    w.box((0, -0.80, 0.62), (1.40, 0.50, 0.15), "Seat", chamfer=0.05)
    w.box((0, -1.07, 0.86), (1.40, 0.13, 0.48), "Seat", chamfer=0.045, rot=(14, 0, 0))
    return w.build(B.PREFIX + "Seats", B.COLLECTION)


def dash(B):
    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome"), 72)
    w.box((0, 0.86, 0.90), (1.56, 0.18, 0.18), "Dash", chamfer=0.05)
    w.box((0, 0.96, 0.99), (1.50, 0.10, 0.03), "Trim")
    w.box((DRIVER_X, 0.765, 0.935), (0.34, 0.03, 0.11), "Trim", chamfer=0.012)                        # cluster
    for dx in (-0.075, 0.075):
        w.cylinder((DRIVER_X + dx, 0.748, 0.935), 0.042, 0.012, "Gauge", sides=8, rot=(90, 0, 0))
        w.bar((DRIVER_X + dx, 0.739, 0.935), (DRIVER_X + dx + 0.022, 0.739, 0.952), (0.006, 0.004), "Trim")
    w.box((0.38, 0.765, 0.875), (0.34, 0.012, 0.09), "Trim", chamfer=0.01)                             # glovebox lid
    w.box((0.38, 0.757, 0.905), (0.06, 0.012, 0.014), "Chrome")
    w.box((0, 0.765, 0.90), (0.20, 0.02, 0.09), "Chrome", chamfer=0.012)                               # radio
    c = Vector(WHEEL_C)
    w.tube([c, (DRIVER_X, 0.84, 0.88)], 0.028, "Trim", sides=6)                                        # column
    w.tube([(0, 0.55, 0.43), (0, 0.50, 0.66)], 0.012, "Chrome", sides=6)                               # gear lever
    w.lathe([(-0.025, 0.0), (0.0, 0.032), (0.025, 0.0)], "Trim", sides=8, pos=(0, 0.498, 0.68))
    return w.build(B.PREFIX + "Dash", B.COLLECTION)


def steering(B):
    """Ring with a square section, 12 sides, in the tilted plane; origin at the hub, empty on the axis."""
    t = math.radians(TILT)
    n = Vector((0, -math.cos(t), math.sin(t)))                    # axis, towards the driver
    u, v = Vector((1, 0, 0)), n.cross(Vector((1, 0, 0))).normalized()
    c = Vector(WHEEL_C)
    w = W.Workshop(B.mats("Trim", "Chrome"), 73)
    mark = w.mark()
    loops = []
    for k in range(12):
        a = 2 * math.pi * k / 12
        radial = u * math.cos(a) + v * math.sin(a)
        loops.append([w.bm.verts.new(c + radial * (WHEEL_R + dr) + n * dn)
                      for dr, dn in ((-WHEEL_T, 0), (0, WHEEL_T), (WHEEL_T, 0), (0, -WHEEL_T))])
    for k in range(12):
        R.bridge(w.bm, loops[k], loops[(k + 1) % 12])
    _, fs = w.since(mark)
    bmesh.ops.recalc_face_normals(w.bm, faces=list(fs))
    w.paint(fs, "Trim")
    for a in (math.radians(-5), math.radians(185), math.radians(270)):
        w.bar(c, c + (u * math.cos(a) + v * math.sin(a)) * WHEEL_R, (0.028, 0.016), "Trim", chamfer=0.004)
    w.tube([c - n * 0.015, c + n * 0.03], 0.05, "Chrome", sides=8)
    ob, r = w.build(B.PREFIX + "SteeringWheel", B.COLLECTION)
    V.set_origin(ob, c)
    axis = V.empty(B.PREFIX + "SteeringAxis", c, collection_name=B.COLLECTION, size=0.2, kind="SINGLE_ARROW")
    axis.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    return ob, r


def build(B):
    pieces = [seats(B), dash(B), steering(B)]
    V.empty("Cam_Driver", EYE, collection_name=B.COLLECTION)
    for area, places in SLOTS.items():
        for k, pos in enumerate(places, 1):
            V.empty(f"Slot_{area}_{k}", pos, collection_name=B.COLLECTION, kind="CUBE", size=0.07)
    return pieces
