"""Burnt-out estate car (build_east.py, variant "burnt"), from its four-view sheet: no glass, seats burnt down to their
frames and springs, holes through the roof and the left door, empty lamp sockets, rusty rims (small_burnt.wheel).
Rust textures as on the other wrecks (sedan_burnt.py). The car is built as usual and wrecked here."""
import bpy

import sedan_body as S
import sedan_burnt as wreck
import sedan_trim as T
import small_body as small
import small_burnt
import vehicle as V
import workshop as W

CELLS = dict(small_burnt.CELLS, Red=(9, 0), Plate=(8, 1))
# holes, ragged outlines. Roof: seen from above (x, y). Left door: (y, z), its top kept clear of the handle
ROOF = [(0.36, 0.34), (0.45, 0.18), (0.45, -0.28), (0.44, -0.80), (0.38, -0.98), (0.23, -1.06), (0.14, -0.98),
        (0.01, -0.94), (-0.18, -1.00), (-0.31, -0.98), (-0.37, -0.89), (-0.39, -0.66), (-0.39, -0.28), (-0.42, 0.00),
        (-0.40, 0.22), (-0.33, 0.33), (-0.16, 0.37), (0.20, 0.39)]
DOOR_HOLE = [(0.62, 0.71), (0.56, 0.79), (0.50, 0.80), (0.43, 0.77), (0.36, 0.80), (0.17, 0.79), (0.07, 0.77),
             (-0.07, 0.77), (-0.19, 0.74), (-0.23, 0.69), (-0.22, 0.63), (-0.23, 0.36), (-0.18, 0.34), (0.60, 0.34),
             (0.64, 0.37), (0.63, 0.62)]


def burn(B, cut, shell, left_door):
    """The holes, cut while the shell and the doors are still single solids (before the arch lips are joined)."""
    wreck.burn(B, shell, cut.prism(ROOF, small.plan, 1.30, 1.65))
    wreck.burn(B, left_door, cut.prism(DOOR_HOLE, S.flat(-1), 0.48, 1.00))


def seats(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.31
        w.box((x, 0.12, 0.312), (0.32, 0.34, 0.096), "Dash")                                          # runners
        wreck.frame(w, (x - 0.22, -0.08, 0.40), (x + 0.22, -0.08, 0.40), (x + 0.22, 0.36, 0.43), (x - 0.22, 0.36, 0.43),
                    1, 4)
        wreck.frame(w, (x - 0.21, -0.07, 0.44), (x + 0.21, -0.07, 0.44), (x + 0.20, -0.16, 0.92), (x - 0.20, -0.16, 0.92),
                    4, 1)
        for dx in (-0.16, 0.16):
            for y in (-0.03, 0.30):
                w.bar((x + dx, y, 0.34), (x + dx, y, 0.41), (0.022, 0.022), "Seat", chamfer=0.0)       # legs
        w.tube([(x - 0.10, -0.158, 0.915), (x - 0.10, -0.180, 1.095), (x - 0.07, -0.184, 1.130),
                (x + 0.07, -0.184, 1.130), (x + 0.10, -0.180, 1.095), (x + 0.10, -0.158, 0.915)], 0.016, "Seat",
               sides=6)                                                                               # head restraint hoop
    w.box((0, -0.33, 0.355), (1.12, 0.28, 0.17), "Dash")                                              # rear bench
    wreck.frame(w, (-0.56, -0.51, 0.465), (0.56, -0.51, 0.465), (0.56, -0.19, 0.490), (-0.56, -0.19, 0.490), 0, 1)
    for x0, x1 in ((-0.50, -0.10), (0.10, 0.50)):
        small_burnt.sprung(w, (x0, -0.48, 0.490), (x1, -0.48, 0.490), (x1, -0.22, 0.510), (x0, -0.22, 0.510), 3, waves=3)
    wreck.frame(w, (-0.56, -0.47, 0.54), (0.56, -0.47, 0.54), (0.54, -0.55, 0.98), (-0.54, -0.55, 0.98), 3, 5)
    return w.build(B.PREFIX + "Seats", B.COLLECTION)


def finish(B, checks):
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in checks}
    for name in [n for n in pieces if n.startswith("Glass") or n == "Seats"]:
        V.remove(pieces.pop(name))
    pieces["Seats"] = seats(B)[0]

    w = W.Workshop(B.mats("Headlight"), 64)
    for s, lr in ((-1, "L"), (1, "R")):
        lamp = pieces["Headlight_" + lr]
        y = lamp.matrix_world.translation.y
        wreck.drop_parts(lamp, lambda lo, hi: lo.y > y + 0.032)                                         # the lens
        w.cylinder((s * 0.580, y + 0.050, 0.716), 0.072, 0.008, "Headlight", sides=12, rot=(90, 0, 0))
        wreck.drop_parts(pieces["Taillight_" + lr],                                                     # upper lenses
                         lambda lo, hi: lo.z > 0.55 and hi.z < 0.83 and hi.x - lo.x < 0.07)
        for z, r in ((0.665, 0.028), (0.765, 0.021)):                                                   # bulb holes
            w.cylinder((s * 0.627, -1.656, z), r, 0.012, "Headlight", sides=10, rot=(90, 0, 0))
    pieces["Sockets"] = w.build(B.PREFIX + "Sockets", B.COLLECTION)[0]
    return wreck.textured(B, pieces)
