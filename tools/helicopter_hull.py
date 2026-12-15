"""Cabin of the allied helicopter (tools/build_helicopter.py): the hollow fuselage shell with cut windscreen, side windows and
door openings, the glass panes with their frames, the sliding doors, the cabin floor, seats, instrument panel and bench."""
import math

from mathutils import Vector

import helicopter_common as H
import sedan_body as S
import vehicle as V
from helicopter_common import Y, Z

# (sheet px of the side view, half width, floor of the section, roof of the section, superellipse exponent)
HULL = [(119, 0.12, 1.00, 1.32, .6), (122, 0.36, 0.90, 1.52, .5), (130, 0.66, 0.79, 1.72, .42), (145, 0.88, 0.72, 2.05, .36),
        (165, 1.02, 0.70, 2.38, .34), (190, 1.12, 0.68, 2.50, .34), (240, 1.18, 0.66, 2.50, .35), (290, 1.20, 0.62, 2.50, .35),
        (340, 1.20, 0.58, 2.50, .35), (380, 1.17, 0.58, 2.50, .35), (420, 1.03, 0.67, 2.42, .38), (450, 0.78, 0.80, 2.30, .42),
        (478, 0.52, 0.97, 2.14, .5)]
WALL = 0.04
FLOOR_Z = 0.78
# side windows: name, Y of the middle, z of the middle, length, height, yaw of the skin (degrees, + = the skin faces aft)
SIDE = (("Pilot", 4.50, 1.77, 0.46, 0.79, -7), ("Panel", 3.71, 1.75, 0.28, 0.62, 0), ("Rear1", 1.26, 1.71, 0.52, 0.60, 12),
        ("Rear2", 0.55, 1.71, 0.52, 0.60, 27))
DOOR = (3.46, 1.75, 0.92, 2.18)                        # sliding door: front edge, rear edge, bottom, top
DOOR_GLASS = (3.30, 1.95, 1.40, 2.05)


def outline(y0, y1, z0, z1, c):
    """Rectangle (u = Y, v = Z) with its four corners cut straight: 8 points."""
    return [(y0 + c, z0), (y1 - c, z0), (y1, z0 + c), (y1, z1 - c), (y1 - c, z1), (y0 + c, z1), (y0, z1 - c), (y0, z0 + c)]


def hit(ob, start, direction):
    ok, loc, _, _ = ob.ray_cast(Vector(start), Vector(direction))
    if not ok:
        raise RuntimeError(f"no skin at {tuple(start)}")
    return loc


def fuselage():
    """The hollow shell, windows and door openings cut. Returns the hull object."""
    w = H.shop("Paint", "PaintDark")
    rings, _, _ = V.loft(w.bm, [(Y(px), H.half(hw, zb, zt, e)) for px, hw, zb, zt, e in HULL])
    ob = H.piece(w, "Body")
    H.PIECES.pop()
    m = ob.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset, m.material_offset = WALL, -1.0, True, 1
    V.apply_modifiers(ob)
    cut = V.cutter_workshop()
    trim = H.shop("Black", "Metal")
    glass = []
    for k, x in enumerate((0.45, -0.45)):                           # the two windscreen panes, slanted 45 degrees, wrapped round
        n = (-0.10 if x < 0 else 0.10, 0.70, 0.70)
        p = hit(ob, Vector((x, 5.50, 1.85)) + Vector(n) * 3, -Vector(n))
        window(cut, trim, glass, ob, f"Windscreen_{k}", H.frame(n), p, (0.68, 0.96), True)
    for x in (0.44, -0.44):                                         # the chin windows, dark glass on the skin
        n = (0.12 if x < 0 else -0.12, 0.96, -0.22)
        p = hit(ob, Vector((x, 6.5, 0.95)), -Vector(n))
        window(cut, trim, glass, ob, f"Chin_{'L' if x < 0 else 'R'}", H.frame(n), p, (0.40, 0.34), True, cuts=False)
    for s in (-1, 1):
        for name, y, z, ln, ht, yaw in SIDE:
            a = math.radians(yaw)
            n = (s * math.cos(a), -math.sin(a), 0)
            p = hit(ob, Vector((s * 3, y, z)), Vector((-s, 0, 0)))
            window(cut, trim, glass, ob, f"{name}_{'L' if s < 0 else 'R'}", H.frame(n), p, (ln, ht), name != "Rear2")
        y0, y1, z0, z1 = DOOR
        H.place(cut.box((0, 0, 0), (0.5, y0 - y1 + 0.02, z1 - z0 + 0.02), V.CUTTER_MAT[0]), H.frame((s, 0, 0)),
                (s * 1.15, (y0 + y1) / 2, (z0 + z1) / 2))
    co, _ = cut.build(H.PREFIX + "Cutter_All", H.COLLECTION)
    co.hide_set(True)
    co.hide_render = True
    V.boolean(ob, co, "DIFFERENCE")
    V.dissolve_extra(ob)
    V.paint_faces(ob, ob.data.materials[1], lambda c, n: c.y > 5.30 and c.z < 1.5 and n.y > 0.2)             # dark chin panel
    H.PIECES.append((ob, V.check_object(ob)))
    H.piece(trim, "WindowFrames")
    for g in glass:
        H.pane(*g)
    return ob


def window(cut, trim, glass, ob, name, M, p, size, framed, cuts=True):
    """One window on the hull skin at p (frame M, out = M's y): a cutter box, a dark frame band and a pane inside the wall.
    cuts=False: no hole, the pane lies on the skin."""
    ln, ht = size
    if cuts:
        H.place(cut.box((0, 0, 0), (ln, 0.5, ht), V.CUTTER_MAT[0]), M, p)
    if framed:
        f = 0.045
        rect = lambda a, b: [(-a, -b), (a, -b), (a, b), (-a, b)]
        S.band(trim, "Black", rect(ln / 2 + f, ht / 2 + f), rect(ln / 2 - 0.005, ht / 2 - 0.005),
               lambda u, v, d: tuple(M @ Vector((u, d, v)) + p), -0.035, 0.014)
    glass.append((name, M, p - M.col[1].to_3d() * (0.025 if cuts else -0.006), (ln + 0.03, 0.010, ht + 0.03)))


# ==== sliding doors ==================================================================================================
def doors():
    out = []
    y0, y1, z0, z1 = DOOR
    for s, name in ((-1, "Door_L"), (1, "Door_R")):
        x = s * 1.205
        a, b = sorted((x - 0.026, x + 0.026))
        w = H.shop("Paint", "Metal", "Black")
        gy0, gy1, gz0, gz1 = DOOR_GLASS
        S.band(w, "Paint", outline(y0, y1, z0, z1, 0.07), outline(gy0, gy1, gz0, gz1, 0.04), lambda u, v, d: (d, u, v), a, b)
        S.band(w, "Black", outline(gy0 - 0.005, gy1 + 0.005, gz0 - 0.005, gz1 + 0.005, 0.04),
               outline(gy0 + 0.035, gy1 - 0.035, gz0 + 0.035, gz1 - 0.035, 0.025), lambda u, v, d: (d, u, v),
               a - 0.004, b + 0.004)
        w.box((x + s * 0.045, y0 - 0.10, 1.55), (0.03, 0.05, 0.22), "Metal")                         # handle
        w.box((x + s * 0.025, (y0 + y1) / 2, z0 + 0.012), (0.07, y0 - y1 - 0.1, 0.024), "Metal")      # lower roller bar
        ob = H.piece(w, name, origin=(x, y0, (z0 + z1) / 2))
        g = H.W.Workshop([("glass", "#9EC7DB")], 62)
        S.prism_on(g, "glass", outline(gy0 + 0.01, gy1 - 0.01, gz0 + 0.01, gz1 - 0.01, 0.03), lambda u, v, d: (d, u, v),
                   x - 0.005, x + 0.005)
        gl, gr = g.build(H.PREFIX + "Glass_" + name, H.COLLECTION)
        gl.data.materials[0] = H.T.glass_material()
        V.parent_keep(gl, ob)
        H.PIECES.append((gl, gr))
        out.append(ob)
    return out


# ==== interior =======================================================================================================
def seat(w, x, y, z0):
    w.box((x, y, z0 + 0.38), (0.50, 0.48, 0.12), "Seat", chamfer=0.04)
    w.box((x, y - 0.24, z0 + 0.74), (0.50, 0.10, 0.70), "Seat", chamfer=0.04, rot=(8, 0, 0))
    w.box((x, y - 0.28, z0 + 1.15), (0.30, 0.10, 0.16), "SeatDark", chamfer=0.03, rot=(8, 0, 0))
    for sx in (-0.20, 0.20):
        w.box((x + sx, y - 0.05, z0 + 0.17), (0.05, 0.40, 0.38), "Metal")


def interior():
    """Floor, pilot seats, pedestal, cyclic sticks and collective, instrument panel and the cabin bench."""
    w = H.shop("Floor", "Seat", "SeatDark", "Metal", "Black", "Gauge", "PaintDark")
    plan = [(0.42, 5.50), (0.78, 5.20), (1.02, 4.70), (1.03, 3.0), (1.03, 0.9), (0.62, 0.16)]
    plan = [(-x, y) for x, y in plan] + [(x, y) for x, y in reversed(plan)]
    S.prism_on(w, "Floor", plan, lambda u, v, d: (u, v, d), FLOOR_Z - 0.05, FLOOR_Z)
    for x in (-0.46, 0.46):                                                                             # pilot seats
        seat(w, x, 4.42, FLOOR_Z)
        w.tube([(x, 4.92, FLOOR_Z), (x, 4.90, FLOOR_Z + 0.35), (x, 4.84, FLOOR_Z + 0.62)], 0.018, "Metal", sides=4)   # cyclic
        w.box((x, 4.83, FLOOR_Z + 0.66), (0.05, 0.05, 0.10), "Black")
        for dx in (-0.09, 0.09):                                                                        # pedals
            w.box((x + dx, 5.08, FLOOR_Z + 0.06), (0.09, 0.03, 0.12), "Metal", rot=(-20, 0, 0))
    w.box((0, 4.62, FLOOR_Z + 0.18), (0.34, 0.80, 0.40), "PaintDark", chamfer=0.03)                    # pedestal
    for k in range(3):
        w.box((0, 4.40 + 0.2 * k, FLOOR_Z + 0.385), (0.26, 0.06, 0.03), "Black")
    w.tube([(-0.88, 4.30, FLOOR_Z - 0.01), (-0.88, 4.30, FLOOR_Z + 0.30), (-0.88, 4.62, FLOOR_Z + 0.34),
            (-0.88, 4.92, FLOOR_Z + 0.30)], 0.016, "Metal", sides=4)                                    # collective
    w.box((0, 5.10, 1.05), (0.50, 0.26, 0.60), "PaintDark", chamfer=0.03)                              # dash support
    w.box((0, 5.10, 1.46), (1.50, 0.30, 0.30), "PaintDark", chamfer=0.05)                              # instrument panel
    w.box((0, 5.17, 1.62), (1.60, 0.34, 0.05), "Black")                                                 # glare shield
    for x in (-0.50, -0.30, 0.30, 0.50):
        w.cylinder((x, 4.955, 1.47), 0.05, 0.02, "Gauge", sides=8, rot=(90, 0, 0))
        w.cylinder((x, 4.955, 1.33), 0.035, 0.02, "Gauge", sides=6, rot=(90, 0, 0))
    w.box((0, 4.62, 2.42), (0.46, 0.55, 0.12), "PaintDark", chamfer=0.02)                              # overhead console
    w.box((0, 1.82, 1.60), (1.90, 0.12, 0.74), "Seat", chamfer=0.03)                                   # bench back
    w.box((0, 2.12, 1.20), (1.90, 0.52, 0.10), "Seat", chamfer=0.03)                                   # bench cushion
    for x in (-0.80, 0.80):
        w.box((x, 2.12, 0.97), (0.05, 0.50, 0.42), "Metal")
    w.bar((-0.80, 2.36, 0.80), (0.80, 1.90, 1.18), (0.03, 0.03), "Metal", chamfer=0.0)                 # X brace
    w.bar((0.80, 2.36, 0.80), (-0.80, 1.90, 1.18), (0.03, 0.03), "Metal", chamfer=0.0)
    return H.piece(w, "Interior")
