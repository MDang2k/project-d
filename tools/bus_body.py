"""Body of the evacuation bus (tools/build_bus.py): one lofted hollow shell with the red band, windows, driver door,
double passenger door, luggage lockers, engine lid and the inner floors and walls. `B` is what build_bus shares."""
import bmesh
import bpy
from mathutils import Vector

import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, flat, sloped, finish, Cutters
import sedan_trim as T           # rect, face_y: u = x, v = z, d = y
import small_body as small       # jambs, drop_slivers

WALL, GAP = 0.035, 0.012
HALF, BELT, TUMBLE = 1.250, 1.74, 0.040
FLOOR = 0.92                     # top of the passenger floor

# stations, rear to front: y, roof height, width factor, bottom z
BODY = [(-4.480, 1.80, 0.935, 0.51), (-4.320, 2.74, 0.965, 0.48), (-4.220, 2.99, 0.975, 0.46), (-4.000, 3.065, 0.990, 0.43),
        (-3.450, 3.120, 1.0, 0.39), (3.000, 3.120, 1.0, 0.38), (3.840, 3.095, 1.0, 0.38), (4.100, 3.050, 0.995, 0.39),
        (4.220, 2.980, 0.975, 0.40), (4.270, 2.740, 0.965, 0.41), (4.430, 1.800, 0.935, 0.43)]

# red band: lower on the face than along the sides
BAND, NOSE_BAND, NOSE_Y = (1.52, 1.69), (1.45, 1.57), 3.98

# side openings: outlines (y, z)
Z0, Z1 = 1.80, 2.62
WINDOWS = {"1": T.rect(1.70, 2.95, Z0, Z1, 0.08), "2": T.rect(0.34, 1.60, Z0, Z1, 0.08),
           "3": T.rect(-1.03, 0.22, Z0, Z1, 0.08), "4": T.rect(-2.39, -1.13, Z0, Z1, 0.08),
           "6": [(-3.93, 1.80), (-3.49, 1.80), (-3.49, 2.62), (-3.80, 2.62), (-3.90, 2.55)],
           "Front": [(4.03, 1.80), (4.33, 1.80), (4.32, 1.88), (4.20, 2.55), (4.16, 2.60), (4.03, 2.60)],
           "Tail": [(-4.36, 1.80), (-4.04, 1.80), (-4.04, 2.62), (-4.19, 2.62), (-4.24, 2.55)]}
LEFT_ONLY = {"5": T.rect(-3.38, -2.50, Z0, Z1, 0.08)}
RIGHT_ONLY = {"Cab": T.rect(3.10, 3.90, Z0, Z1, 0.08)}
DOOR = T.rect(3.07, 3.95, 1.05, 2.62, 0.05)                                 # driver, left side only
DOOR_WIN = T.rect(3.15, 3.87, 1.82, 2.53, 0.07)
REAR_DOOR = T.rect(-3.40, -2.50, 0.45, 2.62, 0.04)                          # passengers, right side only
LEAVES = (("R", -2.95, -2.50, -2.500), ("R2", -3.40, -2.95, -3.400))        # name, y0, y1, hinge y
LOCKERS = (("1", 0.36, 1.60), ("2", -1.03, 0.20))                           # name, y0, y1
LOCKER_Z = (0.43, 0.87)
# engine lid (x, z) seen from behind
LID = T.rect(-0.80, 0.80, 0.77, 1.62, 0.04)
# windscreen and rear window panes (x, z), left ones; the right ones are mirrored
SCREEN = [(-1.080, 1.800), (-0.075, 1.800), (-0.045, 1.830), (-0.045, 2.570), (-0.075, 2.600), (-0.990, 2.600),
          (-1.040, 2.550), (-1.095, 1.850)]
FRONT_PLANE = S.sloped((4.430, 1.76), (4.270, 2.70), 1)
REAR_PLANE = S.sloped((-4.480, 1.76), (-4.320, 2.70), -1)


def mirrored(outline):
    return [(-x, z) for x, z in reversed(outline)]


def side_x(z):
    return HALF - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Side wall: u = y, v = z."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


def windows(s):
    return {**WINDOWS, **(LEFT_ONLY if s < 0 else RIGHT_ONLY)}


def arch_line(c):
    """Wheel opening around the axle at y = c, front to back."""
    return [(c + 0.600, 0.36), (c + 0.585, 0.70), (c + 0.470, 0.92), (c + 0.240, 1.11), (c - 0.240, 1.11),
            (c - 0.470, 0.92), (c - 0.585, 0.70), (c - 0.600, 0.36)]


def section(roof, k, zb):
    """Half section: floor corner, wall, belt, gutter, three steps of the roof curve."""
    belt = min(BELT, roof - 0.08)
    gutter = max(belt + 0.010, min(2.68, roof - 0.060))
    r1 = max(gutter + 0.010, min(2.88, roof - 0.040))
    r2 = max(r1 + 0.008, min(3.03, roof - 0.020))
    r3 = max(r2 + 0.006, min(3.10, roof - 0.008))
    x = HALF - (gutter - belt) * TUMBLE
    return [(0, zb), ((HALF - 0.07) * k, zb), (HALF * k, zb + 0.08), (HALF * k, belt), (x * k, gutter),
            ((x - 0.07) * k, r1), ((x - 0.27) * k, r2), ((x - 0.66) * k, r3), (0, roof)]


def solid(B):
    """The whole body lofted (not yet hollow), with edges where the red band starts and stops."""
    w = W.Workshop(B.mats("Paint"), 7)
    V.loft(w.bm, [(y, section(roof, k, zb)) for y, roof, k, zb in BODY])
    ob, _ = w.build(B.PREFIX + "Tmp_Solid", B.COLLECTION)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for co, no in [((0, 0, z), (0, 0, 1)) for z in (*BAND, *NOSE_BAND)] + [((0, NOSE_Y, 0), (0, 1, 0))]:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def banded(c, n):
    """Faces of the outer skin inside the red band."""
    z0, z1 = NOSE_BAND if c.y > NOSE_Y else BAND
    outward = (abs(n.x) > 0.7 and c.x * n.x > 0) or (abs(c.y) > 4.0 and abs(n.y) > 0.6 and c.y * n.y > 0)
    return z0 < c.z < z1 and outward


def open_bottom(B, ob, cut):
    V.boolean(ob, cut.box((-1.17, 1.17), (-4.38, 4.34), (-0.20, 0.53)), "DIFFERENCE")      # floors are inner pieces
    for c in (B.AXLE_F, B.AXLE_R):
        outline = arch_line(c) + [(c - 0.600, 0.0), (c + 0.600, 0.0)]
        for s in (-1, 1):
            V.boolean(ob, cut.prism(outline, S.flat(s), 0.55, 1.40), "DIFFERENCE")


def side_cut(cut, outline, s):
    return cut.prism(outline, S.flat(s), 0.80, 1.40)


def walls(B, whole):
    w = W.Workshop(B.mats("Floor", "Paint"), 10)
    small.jambs(w, whole, DOOR, 0.082, sides=(-1,))
    small.jambs(w, whole, REAR_DOOR, 0.082, sides=(1,))

    def box(x0, x1, y0, y1, z0, z1, mat="Floor"):                          # a hair short, so neighbours never weld
        w.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0 - 0.002, y1 - y0 - 0.002, z1 - z0 - 0.002), mat)

    t = 0.020
    front, rear = (B.AXLE_F - 0.61, B.AXLE_F + 0.61), (B.AXLE_R - 0.64, B.AXLE_R + 0.64)
    # passenger floor: a middle strip and the sides between wheels and door
    box(-0.62, 0.62, -3.52, 4.15, FLOOR - t, FLOOR)
    box(-1.09, 1.09, 4.15, 4.36, FLOOR - t, FLOOR)
    for s in (-1, 1):
        spans = [(front[1], 4.15), (rear[1], front[0]), (-3.52, rear[0])]
        if s > 0:
            spans = [(front[1], 4.15), (rear[1], front[0]), (-3.52, -3.40)]
        for y0, y1 in spans:
            x0, x1 = sorted((s * 0.62, s * 1.222))
            if y1 - y0 > 0.05:
                box(x0, x1, y0, y1, FLOOR - t, FLOOR)
        for y0, y1 in (front, rear):                                                          # boxes over the wheels
            inner = 0.620
            box(*sorted((s * (inner - t), s * inner)), y0, y1, 0.78, 1.17)
            box(*sorted((s * inner, s * 1.222)), y0, y1, 1.15, 1.17)
            for y in (y0, y1 - t):
                box(*sorted((s * inner, s * 1.222)), y, y + t, FLOOR - t, 1.15)
    # step well inside the passenger door
    y0, y1 = -3.40, -2.50
    box(0.94, 1.170, y0, y1, 0.46, 0.48)
    box(0.92, 0.94, y0, y1, 0.46, 0.70)
    box(0.62, 0.94, y0, y1, 0.69, 0.71)
    box(0.60, 0.62, y0, y1, 0.69, FLOOR)
    for y in (y0 - t, y1):
        box(0.62, 1.20, y, y + t, 0.46, FLOOR - t)
    # engine bay: its own floor and walls, the rear bench sits on top
    box(-0.852, 0.852, -4.40, -3.52, 1.64, 1.66)
    box(-0.852, 0.852, -4.40, -3.52, 0.44, 0.46)
    box(-0.846, 0.846, -3.52, -3.50, 0.78, 1.654)
    for x0, x1, z1 in ((-0.846, -0.20, 0.776), (-0.20, 0.20, 0.515), (0.20, 0.46, 0.776), (0.46, 0.60, 0.48),
                       (0.60, 0.846, 0.776)):                       # below it, room for gearbox and exhaust
        box(x0, x1, -3.52, -3.50, 0.452, z1)
    for s in (-1, 1):
        box(*sorted((s * 0.84, s * 0.86)), -4.40, -3.52, 0.44, 1.66)
        box(*sorted((s * 0.86, s * 1.14)), -4.36, -3.52, FLOOR - t, FLOOR)
    # luggage lockers under the floor
    for s in (-1, 1):
        for _, a, b in LOCKERS:
            x0, x1 = sorted((s * 0.62, s * 1.200))
            box(x0, x1, a - 0.04, b + 0.04, 0.41, 0.43)
            box(*sorted((s * 0.60, s * 0.62)), a - 0.04, b + 0.04, 0.41, FLOOR - t)
            for y in (a - 0.04, b + 0.02):
                box(x0, x1, y, y + 0.02, 0.43, FLOOR - t)
    # driver's bulkhead and the panel behind the face
    box(-1.20, -0.30, 3.00, 3.03, 1.17, 1.75)
    box(-1.05, 1.05, 4.32, 4.34, 0.54, 1.41)   # hides the lamp backs
    return w.build(B.PREFIX + "Structure", B.COLLECTION)


def build(B):
    cut = S.Cutters(B)
    whole = solid(B)

    body = V.copy(whole, B.COLLECTION)
    body.name = body.data.name = B.PREFIX + "Body"
    V.hollow(body, WALL)
    open_bottom(B, body, cut)
    for s in (-1, 1):
        for outline in windows(s).values():
            V.boolean(body, cut.prism(outline, side(s), -0.30, 0.15), "DIFFERENCE")
        for _, a, b in LOCKERS:
            V.boolean(body, side_cut(cut, T.rect(a, b, *LOCKER_Z, 0.02), s), "DIFFERENCE")
    V.boolean(body, side_cut(cut, DOOR, -1), "DIFFERENCE")
    V.boolean(body, side_cut(cut, REAR_DOOR, 1), "DIFFERENCE")
    for screen in (SCREEN, mirrored(SCREEN)):
        V.boolean(body, cut.prism(screen, FRONT_PLANE, -0.16, 0.14), "DIFFERENCE")
        V.boolean(body, cut.prism(screen, REAR_PLANE, -0.16, 0.14), "DIFFERENCE")
    V.boolean(body, cut.prism(LID, T.face_y, -4.80, -4.30), "DIFFERENCE")
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    red = W.material("Stripe", B.pal(*B.CELLS["Stripe"]))
    V.single_material(body, paint)

    # opening panels from the same shell
    shell = V.copy(whole, B.COLLECTION)
    V.hollow(shell, WALL)
    open_bottom(B, shell, cut)
    pieces = [V.opening_panel(shell, side_cut(cut, V.inset(DOOR, GAP), -1), B.PREFIX + "Door_L",
                              (-HALF, 3.95, 1.60), B.COLLECTION,
                              window=cut.prism(DOOR_WIN, side(-1), -0.30, 0.15), mat=paint)]
    for name, y0, y1, hinge in LEAVES:
        pieces.append(V.opening_panel(shell, side_cut(cut, T.rect(y0 + GAP, y1 - GAP, 0.45 + GAP, 2.62 - GAP, 0.03), 1),
                                      B.PREFIX + "Door_" + name, (HALF, hinge, 1.40), B.COLLECTION,
                                      window=cut.prism(T.rect(y0 + 0.07, y1 - 0.07, 1.14, 2.50, 0.06), side(1), -0.30, 0.15),
                                      mat=paint))
    for s, lr in ((-1, "L"), (1, "R")):
        for name, a, b in LOCKERS:
            pieces.append(V.opening_panel(shell, side_cut(cut, T.rect(a + GAP, b - GAP, LOCKER_Z[0] + GAP,
                                                                      LOCKER_Z[1] - GAP, 0.02), s),
                                          B.PREFIX + "Locker_" + lr + name, (s * HALF, (a + b) / 2, LOCKER_Z[1]),
                                          B.COLLECTION, mat=paint))
    pieces.append(V.opening_panel(shell, cut.prism(V.inset(LID, GAP), T.face_y, -4.80, -4.30), B.PREFIX + "EngineLid",
                                  (0, -4.48, 1.62), B.COLLECTION, mat=paint))
    V.remove(shell)

    bpy.context.view_layer.update()                      # the last panel's new origin
    for ob in (body, *pieces):
        small.drop_slivers(ob)
        V.paint_faces(ob, red, banded)
    result = [S.finish(body), walls(B, whole)]
    result += [S.finish(p) for p in pieces]
    B.whole = whole                      # the trim pass removes it
    return result
