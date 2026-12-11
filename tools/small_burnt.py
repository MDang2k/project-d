"""Burnt-out small car (build_small.py, variant "burnt"), from its four-view sheet: no glass, seats burnt down to their
frames and springs, holes through the roof, the left door and the left rear quarter, empty lamp sockets, rusty rims.
Rust textures as on the burnt sedan (sedan_burnt.py). The car is built as usual and wrecked here."""
import math

import bpy
from mathutils import Vector

import sedan_body as S
import sedan_burnt as wreck
import sedan_trim as T
import small_body as body
import small_trim
import vehicle as V
import workshop as W

CELLS = dict(wreck.CELLS)
# holes, ragged outlines. Roof: seen from above (x, y). Left side: (y, z)
ROOF = [(0.34, 0.30), (0.42, 0.18), (0.43, 0.01), (0.34, -0.12), (0.30, -0.23), (0.26, -0.30), (0.19, -0.40),
        (0.09, -0.34), (-0.01, -0.28), (-0.12, -0.31), (-0.26, -0.25), (-0.30, -0.12), (-0.35, 0.03), (-0.35, 0.18),
        (-0.30, 0.27), (-0.24, 0.35), (-0.13, 0.33), (0.00, 0.37), (0.09, 0.34), (0.23, 0.35)]
DOOR_HOLE = [(-0.20, 0.83), (-0.04, 0.835), (0.03, 0.91), (0.11, 0.89), (0.19, 0.84), (0.23, 0.77), (0.33, 0.75), (0.44, 0.74),
             (0.51, 0.69), (0.58, 0.65), (0.67, 0.63), (0.69, 0.57), (0.68, 0.42), (0.64, 0.37), (-0.19, 0.37),
             (-0.20, 0.55)]
QUARTER_HOLE = [(-0.27, 0.74), (-0.35, 0.83), (-0.44, 0.87), (-0.53, 0.86), (-0.62, 0.915), (-0.75, 0.90),
                (-0.78, 0.84), (-0.70, 0.77), (-0.61, 0.69), (-0.54, 0.60), (-0.48, 0.55), (-0.39, 0.47), (-0.28, 0.46)]


def burn(B, cut, shell, left_door):
    """The holes, cut while the shell and the doors are still single solids (before the fenders are joined)."""
    wreck.burn(B, shell, cut.prism(ROOF, body.plan, 1.25, 1.70))
    wreck.burn(B, shell, cut.prism(QUARTER_HOLE, S.flat(-1), 0.44, 1.00))
    wreck.burn(B, left_door, cut.prism(DOOR_HOLE, S.flat(-1), 0.44, 1.00))


def wheel(B, w, pos, turn, s):
    """Tyre on a rusty steel rim: slotted disc and bolted hub, the hubcap long gone."""
    w.lathe(B.TYRE, "Tyre", sides=B.SIDES, rot=turn, pos=pos)
    w.lathe(B.RIM, "Rim", sides=B.SIDES, rot=turn, pos=pos)
    w.lathe([(0.066, 0.145), (0.080, 0.100), (0.078, 0.072), (0.096, 0.055), (0.100, 0.0)], "Rim", sides=B.SIDES,
            rot=turn, pos=pos)
    x, y, z = pos
    for count, radius, at, size, mat in ((8, 0.117, 0.076, 0.015, "Slot"), (4, 0.036, 0.102, 0.009, "Slot")):
        for n in range(count):
            a = 2 * math.pi * n / count
            w.cylinder((x + s * at, y + radius * math.cos(a), z + radius * math.sin(a)), size, 0.012, mat, sides=6,
                       rot=(0, 90, 0))


# ==== seats ===========================================================================================================
def sprung(w, a, b, c, d, springs, waves=4):
    """Seat or backrest without upholstery: frame a-b-c-d with zig-zag springs running from edge ab to edge dc."""
    a, b, c, d = (Vector(p) for p in (a, b, c, d))
    for p, q in ((a, b), (b, c), (c, d), (d, a)):
        w.bar(p, q, (0.028, 0.028), "Seat", chamfer=0.005, extra=0.018)
    side = (b - a).normalized()
    for k in range(1, springs + 1):
        t = (k - 0.5) / springs
        p, q = a.lerp(b, t), d.lerp(c, t)
        steps = waves * 2
        pts = [p] + [p.lerp(q, (i + 0.5) / steps) + side * (0.024 if i % 2 else -0.024) for i in range(steps)] + [q]
        w.tube(pts, 0.007, "Seat", sides=4)


def seats(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.29
        w.box((x, 0.00, 0.312), (0.32, 0.34, 0.096), "Dash")                                          # runners
        sprung(w, (x - 0.20, -0.12, 0.42), (x + 0.20, -0.12, 0.42), (x + 0.20, 0.30, 0.45), (x - 0.20, 0.30, 0.45), 3)
        sprung(w, (x - 0.20, -0.11, 0.45), (x + 0.20, -0.11, 0.45), (x + 0.17, -0.21, 0.91), (x - 0.17, -0.21, 0.91), 3)
        for dx in (-0.15, 0.15):
            for y in (-0.07, 0.23):
                w.bar((x + dx, y, 0.35), (x + dx, y, 0.43), (0.022, 0.022), "Seat", chamfer=0.0)       # legs
    w.box((0, -0.50, 0.36), (0.96, 0.08, 0.19), "Dash")                                               # rear bench
    sprung(w, (-0.48, -0.79, 0.52), (0.48, -0.79, 0.52), (0.48, -0.46, 0.55), (-0.48, -0.46, 0.55), 6, waves=3)
    sprung(w, (-0.48, -0.81, 0.56), (0.48, -0.81, 0.56), (0.46, -0.89, 0.93), (-0.46, -0.89, 0.93), 6, waves=3)
    return w.build(B.PREFIX + "Seats", B.COLLECTION)


# ==== the wreck =======================================================================================================
def finish(B, checks):
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in checks}
    for name in [n for n in pieces if n.startswith("Glass") or n == "Seats"]:
        V.remove(pieces.pop(name))
    pieces["Seats"] = seats(B)[0]
    wreck.drop_parts(pieces["Door_L"], lambda lo, hi: 0.50 < lo.y and hi.y < 0.62 and lo.z > 0.90 and lo.x < -0.60)  # mirror

    w = W.Workshop(B.mats("Headlight", "Trim"), 64)
    for s, lr in ((-1, "L"), (1, "R")):
        lamp = pieces["Headlight_" + lr]
        y = lamp.matrix_world.translation.y
        wreck.drop_parts(lamp, lambda lo, hi: lo.y > y + 0.02)                                          # the lens
        w.cylinder((s * 0.535, y + 0.044, 0.650), 0.070, 0.008, "Headlight", sides=12, rot=(90, 0, 0))
    w.bar((-body.side_x(1.29) + 0.02, -0.33, 1.292), (-body.side_x(1.19) + 0.02, -0.36, 1.19), (0.012, 0.016), "Trim",
          chamfer=0.0)                                                                                  # torn seal
    pieces["Sockets"] = w.build(B.PREFIX + "Sockets", B.COLLECTION)[0]

    w, name = T.piece(B, "Louvres", ("Trim",))                                                          # engine lid
    for s in (-1, 1):
        for k in range(5):                                                # between the plate lamp and the chrome tabs
            z = 0.745 + k * 0.022
            at = small_trim.rear_plane(B, "EngineLid", s * 0.21, z, z + 0.010)
            S.prism_on(w, "Trim", T.rect(*sorted((s * 0.09, s * 0.33)), z, z + 0.010), at, -0.008, 0.006)
    T.join_into(B, "EngineLid", w, name)

    return wreck.textured(B, pieces)
