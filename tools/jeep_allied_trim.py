"""Windscreen, interior, bumpers, lamps, cans, tools and markers of the allied jeep (tools/build_jeep_allied.py).
`B` is the namespace build_jeep_allied.py shares. Metres, +Y forward, driver at -X."""
import math

import bpy
from mathutils import Vector

import vehicle as V
import workshop as W
import sedan_body as S
import sedan_interior as I
import sedan_trim as T


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


# ==== folding windscreen =============================================================================================
def windscreen(B):
    r = math.radians(B.RAKE)
    y0, z0 = B.SCREEN_BASE

    def plane(u, v, d):                          # u across, v up the leaning plane, d out of the front face
        return (u, y0 - v * math.sin(r) + d * math.cos(r), z0 + v * math.cos(r) + d * math.sin(r))

    top = (B.SCREEN_TOP - z0) / math.cos(r)
    w = B.shop("Paint", "Metal", "Trim", "Mirror")
    S.band(w, "Paint", rect(-0.675, 0.675, 0.17, top), rect(-0.625, 0.625, 0.22, top - 0.05), plane, -0.016, 0.016)
    S.prism_on(w, "Paint", rect(-0.675, 0.675, 0.0, 0.18), plane, -0.016, 0.016)                         # lower panel
    S.prism_on(w, "Paint", rect(-0.018, 0.018, 0.2, top - 0.03), plane, -0.016, 0.016)                   # centre bar
    for s in (-1, 1):
        w.box((s * 0.64, y0, z0 + 0.009), (0.07, 0.05, 0.05), "Metal")                                     # hinges
        w.box((s * 0.40, y0, z0 + 0.009), (0.06, 0.05, 0.05), "Metal")
    for (ua, va), (ub, vb) in (((0.56, 0.35), (0.30, top - 0.03)), ((-0.08, 0.35), (-0.34, top - 0.03))):  # wipers
        w.bar(plane(ua, va, 0.02), plane(ub, vb, 0.02), (0.012, 0.012), "Trim", chamfer=0.0, extra=0.01)
    ob = B.piece(w, "Windscreen", origin=(0, y0, z0))
    for name, (xa, xb) in (("L", (-0.64, -0.012)), ("R", (0.012, 0.64))):
        g = W.Workshop([("glass", "#9EC7DB")], 62)
        S.prism_on(g, "glass", rect(xa, xb, 0.21, top - 0.04), plane, -0.004, 0.004)
        gl, gr = g.build(B.PREFIX + "Glass_Windscreen_" + name, B.COLLECTION)
        gl.data.materials[0] = T.glass_material()
        V.parent_keep(gl, ob)
        B.PIECES.append((gl, gr))
    return [ob]


# ==== dash, steering, levers =========================================================================================
def dash(B):
    c = Vector(B.WHEEL_C)
    t = math.radians(B.WHEEL_TILT)
    n = Vector((0, -math.cos(t), math.sin(t)))
    w = B.shop("Trim", "Metal", "Gauge", "Chassis")
    foot = c - n * ((0.285 - c.y) / -n.y)
    w.tube([foot, c - n * 0.012], 0.02, "Metal", sides=6)                                                            # column
    for x in (-0.14, 0.20):
        w.cylinder((x, 0.268, 0.90), 0.055, 0.02, "Gauge", sides=8, rot=(90, 0, 0))                      # dials
    w.box((0.30, 0.268, 0.80), (0.14, 0.016, 0.09), "Chassis")                                           # glove box lid
    w.bar((0.18, 0.266, 0.97), (0.46, 0.266, 0.97), (0.02, 0.02), "Metal", chamfer=0.0)                  # grab handle
    for (x0, y0, x1, y1, z1) in ((-0.03, 0.20, -0.045, 0.10, 0.93), (0.05, 0.20, 0.06, 0.15, 0.82)):    # levers
        w.tube([(x0, y0, 0.58), (x1, y1, z1)], 0.009, "Metal", sides=4)
        w.lathe([(-0.022, 0.0), (0.0, 0.026), (0.022, 0.0)], "Trim", sides=5, pos=(x1, y1, z1 + 0.01))
    for x in (-0.46, -0.34):                                                                             # pedals
        w.box((x, 0.19, 0.47), (0.06, 0.03, 0.07), "Chassis")
        w.bar((x, 0.19, 0.50), (x, 0.285, 0.60), (0.02, 0.02), "Metal", chamfer=0.0)
    return [B.piece(w, "Dash")]


def steering(B):
    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = B.WHEEL_C, 0.195, 0.017, B.WHEEL_TILT
    ob, r = I.steering(B)
    B.PIECES.append((ob, r))
    return [ob]


# ==== seats ==========================================================================================================
def seats(B):
    w = B.shop("Seat", "SeatDark")
    for x in (-0.37, 0.37):
        w.box((x, -0.205, 0.70), (0.42, 0.37, 0.12), "Seat", chamfer=0.045)                              # cushion
        w.box((x, -0.20, 0.545), (0.30, 0.28, 0.21), "SeatDark")                                         # base
        w.box((x, -0.44, 0.92), (0.42, 0.09, 0.40), "Seat", chamfer=0.04, rot=(13, 0, 0))                # back
    w.box((0, -1.13, 0.69), (0.80, 0.30, 0.12), "Seat", chamfer=0.05)                                    # rear bench
    w.box((0, -1.13, 0.545), (0.74, 0.26, 0.21), "SeatDark")
    w.box((0, -1.325, 0.92), (0.80, 0.09, 0.40), "Seat", chamfer=0.04, rot=(11, 0, 0))
    return [B.piece(w, "Seats")]


# ==== cans, tools, lamps, bumpers, mirror ===========================================================================
def cans(B):
    w = B.shop("Can", "Metal", "Chassis", "PaintDark")
    # on the left side of the cowl
    cx, cy, cz = -0.755, 0.375, 0.615
    w.box((cx, cy, cz), (0.17, 0.27, 0.31), "Can", chamfer=0.02)
    w.cylinder((cx, cy - 0.06, cz + 0.175), 0.026, 0.06, "Metal", sides=6)
    w.bar((cx, cy - 0.08, cz + 0.165), (cx, cy + 0.08, cz + 0.165), (0.03, 0.03), "Can", chamfer=0.0)
    for k in (-1, 1):                                                                                    # pressed X
        w.bar((cx - 0.088, cy - 0.07, cz - 0.07 * k), (cx - 0.088, cy + 0.07, cz + 0.07 * k), (0.012, 0.012), "PaintDark",
              chamfer=0.0)
    w.box((cx + 0.04, cy, cz - 0.06), (0.10, 0.26, 0.02), "Chassis")                                     # straps to the cowl
    w.box((cx + 0.04, cy, cz + 0.06), (0.10, 0.26, 0.02), "Chassis")
    # on the rear panel, left
    px, py, pz = -0.42, -1.605, 0.78
    w.box((px, py, pz), (0.30, 0.17, 0.34), "Can", chamfer=0.022)
    w.cylinder((px + 0.07, py, pz + 0.19), 0.026, 0.06, "Metal", sides=6)
    w.bar((px - 0.06, py, pz + 0.175), (px + 0.06, py, pz + 0.175), (0.04, 0.03), "Can", chamfer=0.0)
    for k in (-1, 1):
        w.bar((px - 0.09 * k, py - 0.088, pz - 0.09), (px + 0.09 * k, py - 0.088, pz + 0.09), (0.012, 0.012), "PaintDark",
              chamfer=0.0)
    for z in (0.60, 0.94):                                                                               # cradle
        w.box((px, -1.60, z), (0.34, 0.20, 0.03), "Chassis")
    return [B.piece(w, "Cans")]


def tools(B):
    w = B.shop("Wood", "Metal", "Chassis")
    x = -0.738
    w.bar((x, 0.41, 0.487), (x, -0.41, 0.487), (0.03, 0.03), "Wood", chamfer=0.0)                         # axe
    w.box((x - 0.012, -0.455, 0.50), (0.04, 0.13, 0.11), "Metal")
    w.bar((x, 0.05, 0.60), (x, -0.30, 0.60), (0.026, 0.026), "Wood", chamfer=0.0)                         # shovel
    w.box((x - 0.002, 0.14, 0.60), (0.02, 0.19, 0.15), "Metal")
    w.box((x - 0.002, -0.34, 0.60), (0.03, 0.06, 0.08), "Wood")
    for y in (-0.33, 0.0):                                                                               # clamps
        w.box((x - 0.002, y, 0.543), (0.04, 0.05, 0.14), "Chassis")
    return [B.piece(w, "Tools")]


def lamps(B):
    w = B.shop("Red", "Amber", "Chassis", "Mirror", "Metal", "Chrome")
    for s in (-1, 1):
        w.cylinder((s * 0.62, -1.525, 0.53), 0.043, 0.032, "Red", sides=8, rot=(90, 0, 0))              # rear lamps
        w.cylinder((s * 0.50, -1.525, 0.53), 0.040, 0.032, "Amber", sides=8, rot=(90, 0, 0))
        w.cylinder((s * 0.7275, -1.376, 0.66), 0.026, 0.02, "Red", sides=6, rot=(0, 90, 0))              # side reflector
    # blackout lamp on the left fender and the left mirror
    w.lathe([(0.0, 0.05), (0.03, 0.04), (0.052, 0.0)], "Chassis", sides=8, pos=(-0.60, 1.21, 0.8225))
    w.bar((-0.59, 0.40, 1.00), (-0.80, 0.285, 1.07), (0.022, 0.022), "Chrome", chamfer=0.0, extra=0.01)
    w.cylinder((-0.80, 0.285, 1.10), 0.068, 0.026, "Chrome", sides=8, rot=(90, 0, 0))
    w.cylinder((-0.80, 0.270, 1.10), 0.056, 0.012, "Mirror", sides=8, rot=(90, 0, 0))
    return [B.piece(w, "Lamps")]


def bumpers(B):
    w = B.shop("Paint", "PaintDark", "Metal")
    w.box((0, 1.665, 0.445), (1.30, 0.05, 0.095), "Paint")                                               # front bumper
    for s in (-1, 1):
        w.bar((s * 0.33, 1.45, 0.43), (s * 0.33, 1.67, 0.445), (0.07, 0.07), "PaintDark", chamfer=0.0)
        w.box((s * 0.66, 1.64, 0.445), (0.06, 0.12, 0.095), "Paint")
        w.tube([(s * 0.38 - 0.034, 1.700, 0.47), (s * 0.38 - 0.034, 1.700, 0.41), (s * 0.38, 1.700, 0.365),
                (s * 0.38 + 0.034, 1.700, 0.41), (s * 0.38 + 0.034, 1.700, 0.47)], 0.011, "Metal", sides=4)  # tow shackles
        w.bar((s * 0.33, -1.50, 0.40), (s * 0.33, -1.585, 0.40), (0.07, 0.07), "PaintDark", chamfer=0.0)
        w.box((s * 0.66, -1.595, 0.40), (0.17, 0.06, 0.095), "Paint")                                    # rear bumper ends
    w.box((0, -1.595, 0.40), (1.30, 0.045, 0.07), "PaintDark")
    w.box((0, -1.66, 0.40), (0.10, 0.09, 0.07), "Metal")                                                 # pintle
    return [B.piece(w, "Bumpers")]


def markers(B):
    c = B.COLLECTION
    V.empty("Cam_Driver", (-0.36, -0.22, 1.42), collection_name=c)
    V.empty("Slot_Seat_Front", (0.37, -0.20, 0.82), collection_name=c, kind="CUBE", size=0.07)
    for k, x in enumerate((-0.22, 0.22), 1):
        V.empty(f"Slot_Rear_Bench_{k}", (x, -1.13, 0.82), collection_name=c, kind="CUBE", size=0.07)
    V.empty("Slot_Cargo_Rear", (0.0, -0.80, 0.60), collection_name=c, kind="CUBE", size=0.07)
