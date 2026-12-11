"""Body of the small estate car (tools/build_east.py): flat-sided hollow shell, doors, front lid, tailgate, wheel-arch
lips and the inner walls. `B` is what build_east shares."""
from mathutils import Vector

import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, band, sloped, flat, plate, finish, Cutters
import sedan_trim as T           # face_y: u = x, v = z, d = y
import small_body as small       # outside helpers: jambs, drop_slivers, hit, plan

WALL, GAP = 0.030, 0.010

# lower body stations (rear to front): y, shoulder height, half width, bottom z
LOWER = [(-1.65, 0.85, 0.700, 0.40), (-1.61, 0.93, 0.722, 0.30), (-1.45, 0.93, 0.732, 0.27), (-0.60, 0.93, 0.735, 0.26),
         (0.70, 0.93, 0.735, 0.26), (0.86, 0.93, 0.735, 0.26), (1.50, 0.87, 0.728, 0.27), (1.62, 0.85, 0.715, 0.29),
         (1.66, 0.80, 0.695, 0.36)]
# greenhouse: y, roof height, width factor
CABIN = [(-1.585, 0.936, 0.95), (-1.42, 1.330, 1.0), (-1.28, 1.405, 1.0), (-0.45, 1.425, 1.0), (0.28, 1.412, 1.0),
         (0.50, 1.370, 1.0), (0.80, 0.938, 0.92)]
BELT, SIDE_X, TUMBLE, ROOF_CHAMFER = 0.93, 0.650, 0.200, 0.085

# openings, left and right mirrored: outlines (y, z)
DOOR = [(0.66, 0.30), (0.665, 0.85), (0.63, 0.95), (0.41, 1.285), (0.33, 1.325), (-0.265, 1.325), (-0.265, 0.30)]
WIN = [(0.545, 0.965), (0.345, 1.260), (0.290, 1.285), (-0.190, 1.285), (-0.220, 1.260), (-0.220, 0.965)]
QUARTER = [(-0.340, 0.965), (-0.310, 0.995), (-0.310, 1.260), (-0.340, 1.290), (-0.750, 1.290), (-0.780, 1.265),
           (-0.825, 0.995), (-0.795, 0.965)]
REARSIDE = [(-0.885, 0.965), (-0.860, 0.995), (-0.860, 1.260), (-0.890, 1.290), (-1.220, 1.290), (-1.265, 1.265),
            (-1.375, 0.995), (-1.345, 0.965)]
# windscreen and rear window: outlines (x, z) on their sloped planes; tailgate outline (x, z) seen from behind
SCREEN = [(-0.540, 0.995), (0.540, 0.995), (0.565, 1.025), (0.500, 1.285), (0.465, 1.312), (-0.465, 1.312),
          (-0.500, 1.285), (-0.565, 1.025)]
REAR = [(-0.455, 0.975), (0.455, 0.975), (0.485, 1.005), (0.455, 1.235), (0.420, 1.262), (-0.420, 1.262),
        (-0.455, 1.235), (-0.485, 1.005)]
TAILGATE = [(-0.545, 0.600), (0.545, 0.600), (0.560, 0.920), (0.510, 1.315), (-0.510, 1.315), (-0.560, 0.920)]
TAILGATE_Y = (-2.10, -1.37)
HOOD = ([(-0.50, 0.87), (0.50, 0.87), (0.48, 1.30), (0.43, 1.72), (-0.43, 1.72), (-0.48, 1.30)], 0.745, 1.20)
HINGE_DOOR = (0.735, 0.655, 0.60)
HINGE_HOOD, HINGE_HATCH = (0.0, 0.87, 0.955), (0.0, -1.405, 1.330)


def side_x(z):
    return SIDE_X - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Greenhouse side wall: u = y, v = z."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


FRONT_PLANE = S.sloped((0.80, 0.955), (0.50, 1.368), 1)
REAR_PLANE = S.sloped((-1.585, 0.945), (-1.42, 1.335), -1)


def arch_line(c):
    """Wheel opening around the axle at y = c, front to back."""
    return [(c + 0.340, 0.26), (c + 0.330, 0.40), (c + 0.240, 0.540), (c + 0.10, 0.610), (c - 0.10, 0.610),
            (c - 0.240, 0.540), (c - 0.330, 0.40), (c - 0.340, 0.26)]


def lower_section(zt, w, zb):
    return [(0, zb), (w - 0.06, zb), (w - 0.012, zb + 0.07), (w, 0.55), (w, zt - 0.09), (w - 0.02, zt - 0.035),
            (w - 0.055, zt), (0, zt + 0.025)]


def cabin_section(roof, k):
    ch = min(ROOF_CHAMFER, (roof - BELT) * 0.5)
    return [(0, 0.82), (side_x(BELT) * k - 0.01, 0.82), (side_x(BELT) * k, BELT), (side_x(roof - ch) * k, roof - ch),
            (side_x(roof) * k - ch * 0.42, roof - ch * 0.33), (side_x(roof) * k - ch * 1.25, roof - 0.004), (0, roof + 0.015)]


def solid(B):
    """Lower body and greenhouse lofted and united (not yet hollow)."""
    low = W.Workshop(B.mats("Paint"), 7)
    V.loft(low.bm, [(y, lower_section(zt, w, zb)) for y, zt, w, zb in LOWER])
    ob, _ = low.build(B.PREFIX + "Tmp_Solid", B.COLLECTION)
    top = W.Workshop(B.mats("Paint"), 8)
    V.loft(top.bm, [(y, cabin_section(roof, k)) for y, roof, k in CABIN])
    cabin, _ = top.build(B.PREFIX + "Tmp_Cabin", B.COLLECTION)
    V.boolean(ob, cabin, "UNION")
    return ob


def open_bottom(B, ob, cut):
    V.boolean(ob, cut.box((-0.80, 0.80), (-1.50, 1.55), (-0.20, 0.30)), "DIFFERENCE")      # the platform is the floor
    V.boolean(ob, cut.box((-0.62, -0.36), (-2.00, -1.10), (-0.20, 0.375)), "DIFFERENCE")    # tail pipe
    for c in (B.AXLE_F, B.AXLE_R):
        outline = arch_line(c) + [(c - 0.340, 0.0), (c + 0.340, 0.0)]
        for s in (-1, 1):
            V.boolean(ob, cut.prism(outline, S.flat(s), 0.40, 1.00), "DIFFERENCE")


def walls(B, whole):
    w = W.Workshop(B.mats("Floor", "Paint"), 10)
    # posts stop under the belt shoulder, which the door's inner skin crosses
    small.jambs(w, whole, DOOR, 0.070, lambda a, b: not (max(a[2], b[2]) > 0.87 and min(a[2], b[2]) < 0.96))
    for s in (-1, 1):                                # across the shoulder: set deeper, behind that skin
        for x, y in ((0.575, 0.645), (0.560, -0.265)):
            w.bar((s * x, y, 0.80), (s * x, y, 1.08), (0.022, 0.030), "Paint", chamfer=0.0)
    # engine bay: bulkhead, floor above the springs and gearbox, side walls, shelves over the wheels, nose wall
    w.box((0, 0.79, 0.60), (1.39, 0.026, 0.62), "Floor")
    S.plate(w, [(0.40, 0.80), (0.40, 1.615)], 0.478, 0.495)
    w.box((0, 1.607, 0.575), (0.82, 0.016, 0.17), "Floor")
    for s in (-1, 1):
        w.box((s * 0.40, 1.205, 0.57), (0.016, 0.81, 0.17), "Floor")
        outline = [(0.392, 0.80), (0.695, 0.80), (0.690, 1.50), (0.668, 1.60), (0.392, 1.60)]
        S.prism_on(w, "Floor", [(s * x, y) for x, y in outline], small.plan, 0.636, 0.652)
    # load area: step under the rear bench, floor, wheel tubs
    w.box((0, -0.560, 0.418), (1.39, 0.016, 0.252), "Floor")
    S.plate(w, [(0.43, -0.56), (0.43, -1.265), (0.695, -1.27), (0.690, -1.50), (0.668, -1.615)], 0.52, 0.54)
    for s in (-1, 1):
        w.box((s * 0.43, -0.905, 0.602), (0.016, 0.70, 0.135), "Floor")
        w.box((s * 0.565, -0.905, 0.672), (0.28, 0.70, 0.016), "Floor")
        for y in (-0.564, -1.256):
            w.box((s * 0.565, y, 0.602), (0.28, 0.016, 0.135), "Floor")
    return w.build(B.PREFIX + "Structure", B.COLLECTION)


def build(B):
    cut = S.Cutters(B)
    whole = solid(B)
    gate = lambda outline, short=0.0: cut.prism(outline, T.face_y, TAILGATE_Y[0], TAILGATE_Y[1] - short)

    body = V.copy(whole, B.COLLECTION)
    body.name = body.data.name = B.PREFIX + "Body"
    V.hollow(body, WALL)
    open_bottom(B, body, cut)
    for s in (-1, 1):
        V.boolean(body, cut.prism(DOOR, S.flat(s), 0.48, 1.00), "DIFFERENCE")
        for window in (QUARTER, REARSIDE):
            V.boolean(body, cut.prism(window, side(s), -0.25, 0.15), "DIFFERENCE")
    outline, z0, z1 = HOOD
    V.boolean(body, cut.prism(outline, small.plan, z0, z1), "DIFFERENCE")
    V.boolean(body, gate(TAILGATE), "DIFFERENCE")
    V.boolean(body, cut.prism(SCREEN, FRONT_PLANE, -0.14, 0.12), "DIFFERENCE")
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    V.single_material(body, paint)

    # opening panels from the same shell
    shell = V.copy(whole, B.COLLECTION)
    V.hollow(shell, WALL)
    open_bottom(B, shell, cut)
    pieces = []
    for s, lr in ((-1, "L"), (1, "R")):
        door = V.opening_panel(shell, cut.prism(V.inset(DOOR, GAP), S.flat(s), 0.48, 1.00), B.PREFIX + "Door_" + lr,
                               (s * HINGE_DOOR[0], HINGE_DOOR[1], HINGE_DOOR[2]), B.COLLECTION,
                               window=cut.prism(WIN, side(s), -0.25, 0.15), mat=paint)
        V.boolean(door, cut.box((-0.585, 0.585), (-0.40, 0.85), (0.28, 0.95)), "DIFFERENCE")   # flaps of the hollowing
        V.single_material(door, paint)
        pieces.append(door)
    pieces.append(V.opening_panel(shell, cut.prism(V.inset(outline, GAP), small.plan, z0, z1), B.PREFIX + "Hood",
                                  HINGE_HOOD, B.COLLECTION, mat=paint))
    pieces.append(V.opening_panel(shell, gate(V.inset(TAILGATE, GAP), GAP), B.PREFIX + "Hatch", HINGE_HATCH, B.COLLECTION,
                                  window=cut.prism(REAR, REAR_PLANE, -0.14, 0.12), mat=paint))
    V.remove(shell)
    if B.VARIANT == "burnt":
        B.east_burnt.burn(B, cut, body, pieces[0])

    # arch lips, part of the body
    lips = W.Workshop(B.mats("Paint"), 9)
    for c in (B.AXLE_F, B.AXLE_R):
        line = arch_line(c)
        for s in (-1, 1):
            S.band(lips, "Paint", V.offset_open(line, 0.048, 0.28), line, S.flat(s), 0.715, 0.752, closed=False)
    lip, _ = lips.build(B.PREFIX + "Lips", B.COLLECTION)
    small.drop_slivers(body)
    for p in pieces:
        small.drop_slivers(p)
    result = [S.finish(body)]
    V.join(body, [lip])
    result[0] = (body, V.check_object(body))
    result.append(walls(B, whole))
    result += [S.finish(p) for p in pieces]
    B.whole = whole                      # the trim pass removes it
    return result
