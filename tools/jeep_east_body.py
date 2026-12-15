"""Body of the eastern off-road utility jeep (tools/build_jeep_east.py): hollow shell (lower body, hood zone, cabin) cut by
boolean cutters, the four doors and the hood cut from a second shell, wheel-arch lips and the inner walls and floors.
`B` is what build_jeep_east shares (numbers, palette, collection)."""
import math

from mathutils import Vector

import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, band, flat, sloped, finish, Cutters, plate
import small_body as small       # drop_slivers, jambs

WALL, GAP, CROWN = 0.032, 0.010, 0.012
ROOF_Z, ROOF_CHAMFER = 1.80, 0.04

# lower body stations (rear to front): y, bottom z, half width, shoulder z, mid (x, z), top flat (half width, z)
LOWER = [(-1.90, 0.52, 0.735, 1.00, (0.725, 1.12), (0.670, 1.170)),
         (-1.84, 0.48, 0.815, 1.06, (0.808, 1.140), (0.750, 1.175)),
         (-1.70, 0.45, 0.855, 1.10, (0.850, 1.150), (0.790, 1.180)),
         (0.40, 0.43, 0.855, 1.12, (0.850, 1.155), (0.790, 1.180)),
         (0.69, 0.43, 0.845, 1.05, (0.845, 1.130), (0.720, 1.225)),
         (0.95, 0.43, 0.835, 1.00, (0.810, 1.070), (0.640, 1.255)),
         (1.50, 0.46, 0.790, 0.99, (0.765, 1.045), (0.600, 1.205)),
         (1.80, 0.56, 0.765, 0.98, (0.740, 1.030), (0.575, 1.155)),
         (1.87, 0.62, 0.735, 0.95, (0.710, 1.000), (0.550, 1.130))]
BELT, CABIN_BASE = 1.17, 1.05
SIDE_X, TUMBLE = 0.81, 0.07
CABIN = [(0.69, 1.23), (0.41, ROOF_Z), (0.15, ROOF_Z + 0.005), (-0.60, ROOF_Z + 0.005), (-1.06, ROOF_Z)]

# openings (y, z), mirrored left / right. Both doors are hinged at the front; the lower shut line leans forward.
DOOR_F = [(0.634, 0.46), (0.634, 1.25), (0.395, 1.76), (-0.178, 1.76), (-0.178, 1.14), (0.188, 0.46)]
DOOR_R = [(0.188, 0.46), (-0.178, 1.14), (-0.178, 1.76), (-0.990, 1.76), (-0.990, 1.17), (-0.660, 0.46)]
WIN_F = [(0.255, 1.32), (0.255, 1.715), (-0.115, 1.715), (-0.115, 1.32)]
VENT_F = [(0.550, 1.32), (0.295, 1.32), (0.295, 1.700), (0.350, 1.700)]
WIN_R = [(-0.245, 1.32), (-0.245, 1.715), (-0.625, 1.715), (-0.625, 1.32)]
QUARTER_R = [(-0.665, 1.32), (-0.890, 1.32), (-0.805, 1.715), (-0.665, 1.715)]
# windscreen: two panes (x, z) on the sloped plane, a post between them
SCREEN_L = [(-0.700, 1.34), (-0.026, 1.34), (-0.026, 1.765), (-0.700, 1.765)]
SCREEN_R = [(0.026, 1.34), (0.700, 1.34), (0.700, 1.765), (0.026, 1.765)]
HOOD = ((-0.755, 0.755), (0.945, 1.855), (1.045, 1.45))     # x, y, z ranges
HINGE_DOOR_F, HINGE_DOOR_R = (0.845, 0.634, 1.0), (0.850, -0.178, 1.0)
HINGE_HOOD = (0.0, 0.945, 1.255)
AXLE_R_ARCH, AXLE_F_ARCH = 0.46, 0.46


def side_x(z):
    return SIDE_X - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Greenhouse side wall: u = y, v = z, d outwards."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


FRONT_PLANE = S.sloped((0.69, 1.23), (0.41, ROOF_Z), 1)


def arch_line(c, r=AXLE_F_ARCH, zc=0.37):
    """Wheel opening around the axle at y = c, front to back (angle from the forward axis, over the top)."""
    return [(c + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a)))
            for a in (-12, 14, 38, 64, 90, 116, 142, 166, 192)]


def lip_line(c, r=AXLE_F_ARCH, zc=0.37):
    return [(c + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in (6, 28, 50, 70, 90, 110, 130, 152, 174)]


def lower_section(zb, w, zs, mid, top):
    return [(0, zb), (w - 0.07, zb), (w - 0.012, zb + 0.06), (w, zb + 0.15), (w, zs), mid, top, (0, top[1] + CROWN)]


def cabin_section(roof):
    ch = min(ROOF_CHAMFER, (roof - BELT) * 0.4)
    return [(0, CABIN_BASE), (SIDE_X - 0.01, CABIN_BASE), (SIDE_X, BELT), (side_x(roof - ch), roof - ch),
            (side_x(roof) - ch, roof), (0, roof + CROWN)]


def whole_shell(B, name):
    """Lower body and greenhouse lofted, united and hollowed."""
    low = W.Workshop(B.mats("Paint"), 7)
    V.loft(low.bm, [(y, lower_section(zb, w, zs, mid, top)) for y, zb, w, zs, mid, top in LOWER])
    ob, _ = low.build(name, B.COLLECTION)
    top = W.Workshop(B.mats("Paint"), 8)
    V.loft(top.bm, [(y, cabin_section(roof)) for y, roof in CABIN])
    cabin, _ = top.build(B.PREFIX + "Tmp_Cabin", B.COLLECTION)
    V.boolean(ob, cabin, "UNION")
    return V.hollow(ob, WALL)


def open_bottom(B, ob, cut):
    """The floor of the shell goes (the floor plate is the floor), and the wheel openings."""
    V.boolean(ob, cut.box((-0.785, 0.785), (-1.80, 1.78), (-0.20, 0.495)), "DIFFERENCE")
    V.boolean(ob, cut.box((-0.72, 0.72), (1.35, 1.79), (-0.20, 0.62)), "DIFFERENCE")      # under the bay: room for the steered wheels
    for c in (B.AXLE_F, B.AXLE_R):
        outline = arch_line(c) + [(c - 0.45, 0.0), (c + 0.45, 0.0)]
        for s in (-1, 1):
            V.boolean(ob, cut.prism(outline, S.flat(s), 0.55, 1.20), "DIFFERENCE")


def open_cargo(ob, cut):
    """Open load area behind the rear door: the top of the lower body and the back of the cabin are cut away."""
    V.boolean(ob, cut.box((-0.745, 0.745), (-1.84, -1.00), (0.95, 1.40)), "DIFFERENCE")
    V.boolean(ob, cut.box((-0.742, 0.742), (-1.12, -1.00), (1.10, 1.78)), "DIFFERENCE")


def mirrored_cut(body, cut, outline, to3d_for, d0, d1):
    for s in (-1, 1):
        V.boolean(body, cut.prism(outline, to3d_for(s), d0, d1), "DIFFERENCE")


def jambs(w):
    """Dark posts just inside the wall along every door outline: the shut lines show a jamb, not daylight."""
    def centre(z):
        return 0.80 if z <= 1.12 else side_x(z) - 0.06
    for outline in (DOOR_F, DOOR_R):
        for (y0, z0), (y1, z1) in zip(outline, outline[1:] + outline[:1]):
            if z0 == z1:
                continue                                  # no post along the sill and the roof rail
            cuts = sorted((z - z0) / (z1 - z0) for z in (1.12,) if min(z0, z1) < z < max(z0, z1))
            pts = [(y0 + (y1 - y0) * k, min(z0 + (z1 - z0) * k, 1.735)) for k in [0.0] + cuts + [1.0]]
            for p, q in zip(pts, pts[1:]):
                for s in (-1, 1):
                    w.bar((s * centre(p[1]), *p), (s * centre(q[1]), *q), (0.04, 0.04), "Trim", chamfer=0.0, extra=0.015)


def structure(B):
    """Inner walls and floors: firewall and dash panel, bay floor with wheel tubs, cabin and load floors, wheel houses."""
    w = W.Workshop(B.mats("Floor", "Trim", "Paint"), 10)
    jambs(w)
    w.box((0, 0.705, 0.86), (1.64, 0.03, 0.78), "Floor")                         # firewall, up to the cowl
    S.plate(w, [(0.76, 0.69), (0.76, -0.70)], 0.478, 0.502)                      # cabin floor
    S.plate(w, [(0.50, -0.69), (0.50, -1.84)], 0.478, 0.502)                     # load floor, narrowed between the rear wheel houses
    w.box((0, 0.20, 0.57), (0.30, 1.10, 0.20), "Floor", chamfer=0.03)            # gearbox tunnel
    # engine bay: low floor between the rails, tubs and shelves over the front wheels, nose wall
    S.plate(w, [(0.46, 0.70), (0.46, 1.86)], 0.50, 0.52)
    w.box((0, 1.838, 0.66), (1.06, 0.020, 0.34), "Floor")
    for s in (-1, 1):
        w.box((s * 0.45, B.AXLE_F, 0.675), (0.018, 0.93, 0.32), "Floor")
        outline = [(0.45, B.AXLE_F - 0.44), (0.835, B.AXLE_F - 0.44), (0.835, B.AXLE_F + 0.53), (0.45, B.AXLE_F + 0.53)]
        S.prism_on(w, "Floor", [(s * x, y) for x, y in outline], lambda u, v, d: Vector((u, v, d)), 0.86, 0.88)
    # load area: wheel houses over the rear tyres (inner wall, top, and the two faces across)
    for s in (-1, 1):
        y = B.AXLE_R
        w.box((s * 0.50, y, 0.665), (0.018, 0.94, 0.33), "Floor")
        S.prism_on(w, "Floor", [(s * x, v) for x, v in ((0.50, y - 0.47), (0.835, y - 0.47), (0.835, y + 0.47), (0.50, y + 0.47))],
                   lambda u, v, d: Vector((u, v, d)), 0.84, 0.858)
        for dy in (-0.47, 0.47):
            w.box((s * 0.66, y + dy, 0.67), (0.34, 0.018, 0.34), "Floor")
    w.box((0, -1.876, 0.80), (1.30, 0.020, 0.58), "Floor")                       # inside of the tailgate
    return w.build(B.PREFIX + "Structure", B.COLLECTION)


def build(B):
    cut = S.Cutters(B)
    whole = B.whole = whole_shell(B, B.PREFIX + "Tmp_Solid")

    body = V.copy(whole, B.COLLECTION)
    body.name = body.data.name = B.PREFIX + "Body"
    open_bottom(B, body, cut)
    open_cargo(body, cut)
    for s in (-1, 1):
        for outline in (DOOR_F, DOOR_R):
            V.boolean(body, cut.prism(outline, S.flat(s), 0.55, 1.10), "DIFFERENCE")
    V.boolean(body, cut.box(*HOOD), "DIFFERENCE")
    for outline in (SCREEN_L, SCREEN_R):
        V.boolean(body, cut.prism(outline, FRONT_PLANE, -0.16, 0.12), "DIFFERENCE")
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    V.single_material(body, paint)

    shell = V.copy(whole, B.COLLECTION)
    open_bottom(B, shell, cut)
    pieces = []
    for s, lr in ((-1, "L"), (1, "R")):
        for tag, outline, windows, hinge in (("F", DOOR_F, (WIN_F, VENT_F), HINGE_DOOR_F),
                                             ("R", DOOR_R, (WIN_R, QUARTER_R), HINGE_DOOR_R)):
            door = V.opening_panel(shell, cut.prism(V.inset(outline, GAP), S.flat(s), 0.55, 1.10),
                                   f"{B.PREFIX}Door_{tag}{lr}", (s * hinge[0], hinge[1], hinge[2]), B.COLLECTION,
                                   window=cut.prism(windows[0], side(s), -0.25, 0.15), mat=paint)
            V.boolean(door, cut.prism(windows[1], side(s), -0.25, 0.15), "DIFFERENCE")
            V.single_material(door, paint)
            pieces.append(door)
    pieces.append(V.opening_panel(shell, cut.box(*HOOD, shrink=GAP), B.PREFIX + "Hood", HINGE_HOOD, B.COLLECTION, mat=paint))
    V.remove(shell)

    lips = W.Workshop(B.mats("Paint"), 9)                                        # arch lips, part of the body
    for c in (B.AXLE_F, B.AXLE_R):
        line = lip_line(c)
        for s in (-1, 1):
            S.band(lips, "Paint", V.offset_open(line, 0.04, 0.45), line, S.flat(s), 0.846, 0.866, closed=False)
    lip, _ = lips.build(B.PREFIX + "Lips", B.COLLECTION)
    small.drop_slivers(body)
    for p in pieces:
        small.drop_slivers(p)
    result = [S.finish(body)]
    V.join(body, [lip])
    result[0] = (body, V.check_object(body))
    result.append(structure(B))
    result += [S.finish(p) for p in pieces]
    return result
