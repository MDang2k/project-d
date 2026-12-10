"""Body of the six-wheel cargo truck (tools/build_truck.py): hollow cab shell and doors, hood and nose from a second
shell, front fenders, inner walls and floors, the wooden cargo bed with its tailgate and the canvas cover with its rear
flap. `B` is what build_truck shares."""
import math

from mathutils import Matrix, Vector

import rings as R
import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, band, flat, sloped, finish, Cutters
import sedan_trim as T           # face_y: u = x, v = z, d = y
import small_body as small       # jambs, drop_slivers

HALF, BELT, TUMBLE = 0.980, 2.00, 0.12

# cab stations, rear to front: y, roof height, width factor
CAB = [(0.690, 2.56, 0.965), (0.780, 2.685, 0.990), (1.000, 2.700, 1.0), (1.620, 2.690, 1.0), (1.755, 2.575, 0.990),
       (1.960, 2.040, 0.950), (2.060, 1.960, 0.920)]
# hood and nose stations: y, top height, half width
HOOD = [(2.070, 2.020, 0.880), (2.550, 1.925, 0.750), (3.040, 1.845, 0.625), (3.180, 1.815, 0.590), (3.270, 1.725, 0.555)]

# openings: outlines (y, z)
DOOR = [(0.895, 1.165), (0.895, 2.505), (1.625, 2.505), (1.830, 1.975), (1.830, 1.470), (1.600, 1.165)]
WIN = [(0.965, 1.995), (0.965, 2.420), (1.000, 2.450), (1.545, 2.450), (1.720, 1.995)]
REAR_WIN = [(-0.380, 2.190), (0.380, 2.190), (0.410, 2.220), (0.410, 2.420), (0.380, 2.450), (-0.380, 2.450),
            (-0.410, 2.420), (-0.410, 2.220)]
# windscreen pane (x, z) on the sloped front, left one
SCREEN = [(-0.800, 2.080), (-0.030, 2.080), (-0.030, 2.515), (-0.745, 2.515)]
HINGE_DOOR = (0.975, 1.830, 1.80)
HINGE_HOOD = (0.0, 2.075, 2.000)
HINGE_GATE = (0.0, -3.500, 1.345)
HINGE_FLAP = (0.0, -3.485, 3.130)

BOWS = (0.17, -0.76, -1.65, -2.53, -3.51)
TARP = [(1.235, 1.765), (1.215, 2.200), (1.180, 2.760), (1.050, 2.980), (0.800, 3.095), (0.0, 3.185)]


def mirrored(outline):
    return [(-x, z) for x, z in reversed(outline)]


def side_x(z):
    return HALF - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Cab side wall: u = y, v = z."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


FRONT_PLANE = S.sloped((1.960, 2.040), (1.755, 2.575), 1)


def cab_section(roof, k):
    low = min(BELT, roof - 0.12)
    high = max(low + 0.02, roof - 0.14)
    x = side_x(high) * k
    return [(0, 1.05), ((HALF - 0.06) * k, 1.05), (HALF * k, 1.12), (HALF * k, low), (x, high),
            (x - 0.04, (high + roof) / 2 + 0.01), (x - 0.13, roof - 0.025), (0, roof)]


def hood_section(top, h):
    return [(0, 1.0), (h - 0.03, 1.0), (h, 1.05), (h, top - 0.230), (h - 0.120, top - 0.045), (h * 0.36, top), (0, top)]


def solid(B, stations, name):
    w = W.Workshop(B.mats("Paint"), 7)
    V.loft(w.bm, stations)
    ob, _ = w.build(B.PREFIX + name, B.COLLECTION)
    return ob


def cab(B, cut, paint, whole):
    body = V.copy(whole, B.COLLECTION)
    body.name = body.data.name = B.PREFIX + "Body"
    V.hollow(body, 0.04)
    floor = lambda: cut.box((-0.90, 0.90), (0.76, 2.00), (0.80, 1.14))
    V.boolean(body, floor(), "DIFFERENCE")                                                    # the floor is an inner piece
    for s in (-1, 1):
        V.boolean(body, cut.prism(DOOR, S.flat(s), 0.60, 1.15), "DIFFERENCE")
    for screen in (SCREEN, mirrored(SCREEN)):
        V.boolean(body, cut.prism(screen, FRONT_PLANE, -0.18, 0.14), "DIFFERENCE")
    V.boolean(body, cut.prism(REAR_WIN, T.face_y, 0.55, 0.90), "DIFFERENCE")
    V.single_material(body, paint)

    shell = V.copy(whole, B.COLLECTION)
    V.hollow(shell, 0.04)
    V.boolean(shell, floor(), "DIFFERENCE")
    doors = []
    for s, lr in ((-1, "L"), (1, "R")):
        doors.append(V.opening_panel(shell, cut.prism(V.inset(DOOR, 0.010), S.flat(s), 0.60, 1.15), B.PREFIX + "Door_" + lr,
                                     (s * HINGE_DOOR[0], HINGE_DOOR[1], HINGE_DOOR[2]), B.COLLECTION,
                                     window=cut.prism(WIN, side(s), -0.25, 0.15), mat=paint))
    V.remove(shell)
    return body, doors


def hood(B, cut, paint):
    """The hood lifts, the nose with the grille stays: both come from one shell."""
    shell = solid(B, [(y, hood_section(top, h)) for y, top, h in HOOD], "Tmp_Nose")
    V.hollow(shell, 0.03)
    V.boolean(shell, cut.box((-1.0, 1.0), (1.90, 3.055), (0.70, 1.440)), "DIFFERENCE")        # no walls over the wheels
    lid = V.opening_panel(shell, cut.box((-1.0, 1.0), (2.085, 3.048), (1.30, 2.40)), B.PREFIX + "Hood", HINGE_HOOD,
                          B.COLLECTION, mat=paint)
    V.boolean(shell, cut.box((-1.0, 1.0), (1.90, 3.060), (0.70, 2.40)), "DIFFERENCE")
    V.single_material(shell, paint)
    return shell, lid


def fenders(B):
    w = W.Workshop(B.mats("Paint", "Chassis", "Trim"), 8)
    front = ([(3.150, 1.000), (2.850, 1.435), (2.055, 1.435)], [(3.065, 0.985), (2.810, 1.365), (2.055, 1.365)])
    back = ([(2.075, 1.434), (2.020, 1.434), (1.700, 1.045), (1.700, 0.700)],           # outside the cab only
            [(2.075, 1.366), (2.050, 1.366), (1.775, 1.020), (1.775, 0.700)])
    for s in (-1, 1):
        S.band(w, "Paint", *front, S.flat(s), 0.52, 1.22, closed=False)
        S.band(w, "Paint", *back, S.flat(s), 0.955, 1.218, closed=False)
        w.box((s * 0.915, 3.040, 1.222), (0.585, 0.170, 0.345), "Paint", chamfer=0.035)       # lamp pod
        w.box((s * 0.860, 1.240, 0.900), (0.520, 0.760, 0.320), "Paint", chamfer=0.020)       # box under the door
        for k in range(3):                                                                    # tread plate
            w.box((s * 1.060, 1.240, 1.066 + 0.0), (0.030, 0.70, 0.012), "Chassis") if k == 0 else \
                w.box((s * (1.060 - k * 0.085), 1.240, 1.066), (0.030, 0.70, 0.012), "Chassis")
        for y in (1.00, 1.28):                                                                # step ladder
            w.bar((s * 1.04, y, 0.76), (s * 1.04, y, 0.52), (0.022, 0.030), "Trim", chamfer=0.0)
        w.box((s * 1.04, 1.14, 0.515), (0.17, 0.32, 0.030), "Trim")
    w.box((0, 1.22, 2.712), (0.68, 0.52, 0.050), "Paint", chamfer=0.050)                      # roof hatch
    w.box((0, 1.22, 2.750), (0.56, 0.40, 0.034), "Paint", chamfer=0.050)
    ob, _ = w.build(B.PREFIX + "Tmp_Fenders", B.COLLECTION)
    return ob


def walls(B, whole):
    w = W.Workshop(B.mats("Floor", "Paint"), 10)
    small.jambs(w, whole, DOOR, 0.062)
    w.box((0, 1.380, 1.136), (1.880, 1.300, 0.022), "Floor")                                  # cab floor
    w.box((0, 2.597, 0.868), (0.800, 0.956, 0.018), "Floor")                                  # tray under the engine
    for s in (-1, 1):
        w.box((s * 0.508, 2.545, 1.130), (0.018, 1.060, 0.540), "Floor")                      # inner fenders
    return w.build(B.PREFIX + "Structure", B.COLLECTION)


def bed(B):
    """Plank floor on cross beams, side and front boards, stakes, lacing; the tailboard is its own piece."""
    w = W.Workshop(B.mats("Wood", "WoodD", "Chassis", "Canvas"), 14)
    w.box((0, -1.665, 1.330), (2.380, 3.690, 0.060), "Wood")
    for y in (-0.08, -0.90, -1.68, -2.50, -3.28):
        w.box((0, y, 1.215), (2.300, 0.110, 0.180), "WoodD")
    w.box((0, 0.150, 1.580), (2.420, 0.060, 0.450), "Wood", chamfer=0.010)
    for s in (-1, 1):
        w.box((s * 1.205, -1.665, 1.575), (0.045, 3.690, 0.445), "Wood", chamfer=0.008)
        for z in (1.500, 1.645):                                                              # plank joints
            w.box((s * 1.229, -1.665, z), (0.008, 3.660, 0.012), "WoodD")
        for y in (0.06, -0.77, -1.66, -2.53, -3.40):
            w.box((s * 1.242, y, 1.525), (0.036, 0.080, 0.560), "WoodD", chamfer=0.006)
        for a, b in zip((0.06, -0.77, -1.66, -2.53), (-0.77, -1.66, -2.53, -3.40)):           # lacing
            y0, ym, y1 = a - 0.10, (a + b) / 2, b + 0.10
            for p, q in (((y0, 1.815), (ym, 1.655)), ((ym, 1.655), (y1, 1.815))):
                w.bar((s * 1.262, p[0], p[1]), (s * 1.262, q[0], q[1]), (0.016, 0.016), "Canvas", chamfer=0.0, extra=0.012)
    bed_ob = w.build(B.PREFIX + "Bed", B.COLLECTION)

    w = W.Workshop(B.mats("Wood", "WoodD", "Chassis", "Canvas"), 15)
    w.box((0, -3.500, 1.575), (2.350, 0.048, 0.440), "Wood", chamfer=0.008)
    for z in (1.500, 1.645):
        w.box((0, -3.527, z), (2.310, 0.008, 0.012), "WoodD")
        w.box((0, -3.473, z), (2.310, 0.008, 0.012), "WoodD")                                # inner face too
    for x in (-0.78, 0.0, 0.78):
        w.box((x, -3.540, 1.575), (0.075, 0.034, 0.455), "WoodD", chamfer=0.006)
    for s in (-1, 1):
        w.box((s * 1.05, -3.532, 1.745), (0.200, 0.026, 0.045), "Chassis")                    # latches
        lacing = (((0.84, 1.815), (0.60, 1.665)), ((0.60, 1.665), (0.36, 1.815)))
        for p, q in () if B.OPEN else lacing:
            w.bar((s * p[0], -3.562, p[1]), (s * q[0], -3.562, q[1]), (0.016, 0.016), "Canvas", chamfer=0.0, extra=0.012)
    gate, r = w.build(B.PREFIX + "Tailgate", B.COLLECTION)
    V.set_origin(gate, HINGE_GATE)
    if B.OPEN:                                  # down, resting clear of the tow hitch; the pivot stays on the hinge
        gate.data.transform(Matrix.Rotation(math.radians(160), 4, "X"))
    return [bed_ob, (gate, r)]


def cover(B):
    """Canvas over five bows, sagging between them; closed at the front, with a flap at the back."""
    full = TARP + [(-x, z) for x, z in reversed(TARP[:-1])]
    at_floor = lambda pts: [(x, TARP[0][1] if z < 1.9 else z) for x, z in pts]
    inner = at_floor(V.inset(full, 0.035))
    w = W.Workshop(B.mats("Canvas", "Chassis"), 16)
    stations = []
    for k, y in enumerate(BOWS):
        if k:
            mid = (BOWS[k - 1] + y) / 2
            stations.append((mid, 0.030, 0.050))
        stations.append((y, 0.0, 0.0))
    rings = []
    for y, dx, dz in stations:
        shrink = lambda pts: [(x - dx * (x > 0) + dx * (x < 0), z - dz if z > 2.5 else z) for x, z in pts]
        rings.append([w.bm.verts.new((x, y, z)) for x, z in shrink(full) + shrink(inner)[::-1]])
    for a, b in zip(rings, rings[1:]):
        R.bridge(w.bm, a, b)
    w.bm.faces.new(rings[0])
    w.bm.faces.new(rings[-1][::-1])
    S.prism_on(w, "Canvas", at_floor(V.inset(full, 0.020)), T.face_y, 0.120, 0.150)          # front wall
    hoop = at_floor(V.inset(full, 0.085))
    for y in (0.07, -0.76, -1.65, -2.53, -3.39):                                              # bows, seen inside
        for (x0, z0), (x1, z1) in zip(hoop, hoop[1:]):
            w.bar((x0, y, z0), (x1, y, z1), (0.030, 0.024), "Chassis", chamfer=0.0, extra=0.01)
    tarp = w.build(B.PREFIX + "Tarp", B.COLLECTION)

    w = W.Workshop(B.mats("Canvas", "WoodD"), 17)
    if B.OPEN:
        valance = [(1.030, 2.960), (0.790, 3.065), (0.0, 3.155), (-0.790, 3.065), (-1.030, 2.960)]
        S.prism_on(w, "Canvas", valance, T.face_y, -3.495, -3.470)
        w.cylinder((0, -3.500, 2.890), 0.095, 2.040, "Canvas", sides=10, rot=(0, 90, 0))     # the roll
        for x in (-0.55, 0.55):                                                               # straps round it
            w.box((x, -3.500, 2.890), (0.060, 0.206, 0.206), "WoodD", chamfer=0.020)
            w.box((x, -3.505, 3.030), (0.060, 0.014, 0.110), "WoodD")
    else:
        flap = [(x, 1.80 if z < 1.9 else z) for x, z in V.inset(full, 0.030)]
        S.prism_on(w, "Canvas", flap, T.face_y, -3.495, -3.470)
        for x in (-0.55, 0.55):                                                               # hanging straps
            w.box((x, -3.503, 2.860), (0.060, 0.014, 0.300), "WoodD")
    ob, r = w.build(B.PREFIX + "TarpFlap", B.COLLECTION)
    V.set_origin(ob, HINGE_FLAP)
    return [tarp, (ob, r)]


def build(B):
    cut = S.Cutters(B)
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    whole = solid(B, [(y, cab_section(roof, k)) for y, roof, k in CAB], "Tmp_Solid")
    body, doors = cab(B, cut, paint, whole)
    nose, lid = hood(B, cut, paint)
    for ob in (body, nose, lid, *doors):
        small.drop_slivers(ob)
        S.finish(ob)
    V.join(body, [nose, fenders(B)])
    result = [(body, None), walls(B, whole), (lid, None)] + [(d, None) for d in doors] + bed(B) + cover(B)
    V.remove(whole)
    return result
