"""Body of the panel van (tools/build_van.py): one lofted hollow shell, cab doors, sliding doors, rear doors, wheel
openings and the inner walls and floors. `B` is what build_van shares."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, flat, sloped, plate, finish, Cutters
import sedan_trim as T           # face_y: u = x, v = z, d = y
import small_body as small       # jambs, drop_slivers

WALL, GAP = 0.035, 0.010
HALF, BELT, TUMBLE = 0.920, 1.25, 0.127

# stations, rear to front: y, roof height, width factor, bottom z
BODY = [(-2.240, 0.98, 0.945, 0.45), (-2.190, 1.30, 0.960, 0.40), (-2.090, 1.82, 0.975, 0.38), (-1.880, 1.975, 0.990, 0.37),
        (-0.500, 1.985, 1.0, 0.37), (1.450, 1.975, 1.0, 0.37), (1.700, 1.84, 0.995, 0.37), (2.030, 1.31, 0.975, 0.38),
        (2.170, 1.16, 0.955, 0.40), (2.240, 1.05, 0.930, 0.45)]

# openings, left and right mirrored: outlines (y, z)
DOOR = [(1.900, 0.50), (1.900, 1.24), (1.620, 1.775), (0.930, 1.775), (0.930, 0.78), (1.500, 0.78), (1.680, 0.50)]
WIN = [(1.745, 1.31), (1.555, 1.70), (1.520, 1.72), (1.000, 1.72), (0.980, 1.70), (0.980, 1.31)]
QUARTER = [(0.850, 1.34), (0.850, 1.69), (0.820, 1.72), (0.650, 1.72), (0.620, 1.69), (0.620, 1.34), (0.650, 1.31),
           (0.820, 1.31)]
SLIDE = [(0.545, 0.43), (0.545, 1.765), (-0.590, 1.765), (-0.590, 0.43)]
# rear doors and their windows, left one (x, z) seen from behind; the right one is mirrored
REAR_DOOR = [(-0.660, 0.550), (-0.006, 0.550), (-0.006, 1.810), (-0.660, 1.810)]
REAR_WIN = [(-0.545, 1.310), (-0.105, 1.310), (-0.075, 1.340), (-0.075, 1.700), (-0.105, 1.730), (-0.545, 1.730),
            (-0.575, 1.700), (-0.575, 1.340)]
REAR_Y = (-2.60, -1.80)
# windscreen panes (x, z) on the sloped front
SCREEN = [(-0.760, 1.345), (-0.028, 1.345), (-0.028, 1.775), (-0.690, 1.775)]
HINGE_DOOR = (0.915, 1.900, 0.90)
HINGE_SLIDE = (0.915, 0.545, 1.00)
HINGE_REAR = (0.665, -2.185, 1.15)


def mirrored(outline):
    return [(-x, z) for x, z in reversed(outline)]


def side_x(z):
    return HALF - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Side wall: u = y, v = z."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


FRONT_PLANE = S.sloped((2.030, 1.31), (1.700, 1.84), 1)
REAR_PLANE = S.sloped((-2.190, 1.30), (-2.090, 1.82), -1)


def arch_line(c):
    """Wheel opening around the axle at y = c, front to back."""
    return [(c + 0.410, 0.37), (c + 0.390, 0.52), (c + 0.285, 0.665), (c + 0.120, 0.725), (c - 0.120, 0.725),
            (c - 0.285, 0.665), (c - 0.390, 0.52), (c - 0.410, 0.37)]


def section(roof, k, zb):
    low = min(BELT, roof - 0.14)
    high = max(low + 0.02, min(1.82, roof - 0.14))
    x = side_x(high) * k
    return [(0, zb), ((HALF - 0.07) * k, zb), (HALF * k, zb + 0.09), (HALF * k, low), (x, high),
            (x - 0.045, (high + roof) / 2), (x - 0.155, roof - 0.025), (0, roof)]


def solid(B):
    """The whole body lofted (not yet hollow)."""
    w = W.Workshop(B.mats("Paint"), 7)
    V.loft(w.bm, [(y, section(roof, k, zb)) for y, roof, k, zb in BODY])
    ob, _ = w.build(B.PREFIX + "Tmp_Solid", B.COLLECTION)
    return ob


def open_bottom(B, ob, cut):
    V.boolean(ob, cut.box((-0.835, 0.835), (-2.13, 2.15), (-0.20, 0.43)), "DIFFERENCE")     # floors are inner pieces
    for c in (B.AXLE_F, B.AXLE_R):
        outline = arch_line(c) + [(c - 0.410, 0.0), (c + 0.410, 0.0)]
        for s in (-1, 1):
            V.boolean(ob, cut.prism(outline, S.flat(s), 0.45, 1.10), "DIFFERENCE")


def walls(B, whole):
    w = W.Workshop(B.mats("Floor", "Paint"), 10)
    # posts behind the shut lines of the side doors (none in the front wheel's room)
    small.jambs(w, whole, DOOR, 0.078, lambda a, b: not (min(a[2], b[2]) < 0.77 and 0.7 < a[1] < 1.7))
    small.jambs(w, whole, SLIDE, 0.078)
    tree = BVHTree.FromPolygons([v.co for v in whole.data.vertices], [list(f.vertices) for f in whole.data.polygons])
    inside = lambda x, z: tree.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)))[0] + Vector((0, 0.078, 0))
    ring = [(-0.680, 0.560), (-0.680, 0.95), (-0.680, 1.30), (-0.680, 1.835), (0.680, 1.835), (0.680, 1.30),
            (0.680, 0.95), (0.680, 0.560)]
    for (x0, z0), (x1, z1) in zip(ring, ring[1:]):                                          # around the rear doors
        w.bar(inside(x0, z0), inside(x1, z1), (0.028, 0.022), "Paint", chamfer=0.0, extra=0.012)
    # load floor with a box over each rear wheel
    out = [(0.815, -2.180), (0.850, -1.715), (0.590, -1.715), (0.590, -0.845), (0.884, -0.845), (0.884, 0.540)]
    S.plate(w, out, 0.530, 0.550)
    for s in (-1, 1):
        w.box((s * 0.599, B.AXLE_R, 0.668), (0.016, 0.870, 0.235), "Floor")
        w.box((s * 0.737, B.AXLE_R, 0.774), (0.294, 0.870, 0.016), "Floor")
        for y in (B.AXLE_R - 0.427, B.AXLE_R + 0.427):
            w.box((s * 0.737, y, 0.664), (0.294, 0.016, 0.225), "Floor")
    # bulkhead behind the seats, cab floor around the engine and the front wheel boxes
    w.box((0, 0.553, 0.800), (1.766, 0.022, 0.720), "Floor")
    for s in (-1, 1):
        w.box((s * 0.2985, 1.370, 0.450), (0.273, 1.610, 0.018), "Floor")                     # beside the engine
        w.box((s * 0.662, 0.690, 0.450), (0.450, 0.250, 0.018), "Floor")                     # behind the wheel
        w.box((s * 0.650, 1.906, 0.450), (0.426, 0.524, 0.018), "Floor")                     # door step
        w.box((s * 0.447, B.AXLE_F, 0.607), (0.016, 0.830, 0.328), "Floor")                  # wheel box
        w.box((s * 0.654, B.AXLE_F, 0.762), (0.434, 0.830, 0.016), "Floor")
        for y in (B.AXLE_F - 0.408, B.AXLE_F + 0.408):
            w.box((s * 0.654, y, 0.605), (0.418, 0.016, 0.300), "Floor")
    w.box((0, 0.832, 0.449), (0.336, 0.536, 0.018), "Floor")                                 # behind the engine
    w.box((0, 1.862, 0.449), (0.336, 0.618, 0.018), "Floor")                                 # ahead of it
    w.box((0, 2.140, 0.760), (1.640, 0.016, 0.600), "Floor")                                  # inner nose panel, hides the lamps
    return w.build(B.PREFIX + "Structure", B.COLLECTION)


def build(B):
    cut = S.Cutters(B)
    whole = solid(B)
    rear = lambda outline, short=0.0: cut.prism(outline, T.face_y, REAR_Y[0], REAR_Y[1] - short)

    body = V.copy(whole, B.COLLECTION)
    body.name = body.data.name = B.PREFIX + "Body"
    V.hollow(body, WALL)
    open_bottom(B, body, cut)
    for s in (-1, 1):
        for outline in (DOOR, SLIDE):
            V.boolean(body, cut.prism(outline, S.flat(s), 0.55, 1.10), "DIFFERENCE")
        V.boolean(body, cut.prism(QUARTER, side(s), -0.25, 0.15), "DIFFERENCE")
    for outline, screen in ((REAR_DOOR, SCREEN), (mirrored(REAR_DOOR), mirrored(SCREEN))):
        V.boolean(body, rear(outline), "DIFFERENCE")
        V.boolean(body, cut.prism(screen, FRONT_PLANE, -0.16, 0.12), "DIFFERENCE")
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    V.single_material(body, paint)

    # opening panels from the same shell
    shell = V.copy(whole, B.COLLECTION)
    V.hollow(shell, WALL)
    open_bottom(B, shell, cut)
    pieces = []
    for s, lr in ((-1, "L"), (1, "R")):
        pieces.append(V.opening_panel(shell, cut.prism(V.inset(DOOR, GAP), S.flat(s), 0.55, 1.10), B.PREFIX + "Door_" + lr,
                                      (s * HINGE_DOOR[0], HINGE_DOOR[1], HINGE_DOOR[2]), B.COLLECTION,
                                      window=cut.prism(WIN, side(s), -0.25, 0.15), mat=paint))
        pieces.append(V.opening_panel(shell, cut.prism(V.inset(SLIDE, GAP), S.flat(s), 0.55, 1.10),
                                      B.PREFIX + "Door_Slide" + lr,
                                      (s * HINGE_SLIDE[0], HINGE_SLIDE[1], HINGE_SLIDE[2]), B.COLLECTION, mat=paint))
        outline, window = (REAR_DOOR, REAR_WIN) if s < 0 else (mirrored(REAR_DOOR), mirrored(REAR_WIN))
        pieces.append(V.opening_panel(shell, rear(V.inset(outline, GAP / 2), GAP), B.PREFIX + "Door_Rear" + lr,
                                      (s * HINGE_REAR[0], HINGE_REAR[1], HINGE_REAR[2]), B.COLLECTION,
                                      window=cut.prism(window, REAR_PLANE, -0.20, 0.16), mat=paint))
    V.remove(shell)

    small.drop_slivers(body)
    for p in pieces:
        small.drop_slivers(p)
    result = [S.finish(body), walls(B, whole)]
    result += [S.finish(p) for p in pieces]
    B.whole = whole                      # the trim pass removes it
    return result
