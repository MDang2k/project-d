"""Stage 5 of the sedan (tools/build_sedan.py): the hollow body shell, its openings, the opening panels (doors, hood,
trunk), the inner walls and the wheel-arch lips. `B` is the build_sedan module (shared numbers, palette, collection).
Also the small shape helpers the finish stages use: prisms and bands laid on a body surface.
"""
import bmesh
from mathutils import Vector

import rings as R
import vehicle as V
import workshop as W

WALL = 0.035                            # sheet thickness
GAP = 0.011                             # gap between a panel and its opening
CROWN = 0.015                           # how much hood, trunk and roof rise at the centre line

# lower body stations (rear to front): y, belt height, half width, bottom z
LOWER = [(-2.17, 0.82, 0.790, 0.36), (-2.07, 0.915, 0.820, 0.31), (-1.75, 0.975, 0.850, 0.27), (-1.45, 1.015, 0.862, 0.25),
         (1.05, 1.015, 0.865, 0.25), (1.55, 0.975, 0.860, 0.26),
         (2.00, 0.915, 0.840, 0.29), (2.13, 0.890, 0.815, 0.31), (2.19, 0.835, 0.790, 0.40)]

# greenhouse: y, roof height. Its side is one plane, x = SIDE_X - (z - BELT) * TUMBLE
CABIN = [(-1.40, 1.045), (-0.98, 1.455), (-0.80, 1.485), (0.00, 1.50), (0.53, 1.44), (1.00, 1.025)]
BELT, CABIN_BASE, ROOF_CHAMFER = 1.00, 0.88, 0.045
SIDE_X, TUMBLE = 0.80, 0.364

# openings, left/right mirrored: outlines (y, z)
DOOR_F = [(0.86, 0.36), (0.87, 0.80), (0.82, 1.02), (0.45, 1.43), (-0.09, 1.43), (-0.09, 0.36)]
DOOR_R = [(-0.11, 0.36), (-0.11, 1.43), (-0.70, 1.43), (-1.04, 1.02), (-1.02, 0.82), (-0.86, 0.68), (-0.73, 0.50),
          (-0.70, 0.36)]
WIN_F = [(0.745, 1.04), (0.425, 1.385), (-0.045, 1.385), (-0.045, 1.04)]
WIN_R = [(-0.145, 1.04), (-0.155, 1.385), (-0.66, 1.385), (-0.96, 1.04)]
# windscreen and rear window: outlines (x, z) on their sloped planes
SCREEN = [(-0.735, 1.05), (0.735, 1.05), (0.605, 1.39), (-0.605, 1.39)]
REAR = [(-0.70, 1.06), (0.70, 1.06), (0.60, 1.40), (-0.60, 1.40)]
HOOD = ((-0.68, 0.68), (1.07, 2.15), (0.86, 1.20))      # x, y, z ranges
TRUNK = ((-0.70, 0.70), (-2.40, -1.45), (0.755, 1.20))
HINGE_DOOR_F, HINGE_DOOR_R = (0.845, 0.855, 0.75), (0.845, -0.105, 0.75)     # x mirrored per side
HINGE_HOOD, HINGE_TRUNK = (0.0, 1.07, 1.005), (0.0, -1.45, 1.015)


# ---- surfaces: (u, v, d) -> point, d measured outwards -------------------------------------------------------------
def side_x(z):
    return SIDE_X - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Greenhouse side wall: u = y, v = z."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


def flat(s):
    """Plain extrusion along x: u = y, v = z, d = distance from the centre plane."""
    return lambda u, v, d: Vector((s * d, u, v))


def sloped(p0, p1, out):
    """Windscreen (out=+1) or rear window (out=-1) plane through the (y, z) points p0 and p1: u = x, v = z."""
    k = (p1[0] - p0[0]) / (p1[1] - p0[1])
    n = Vector((0, out, -out * k)).normalized()
    return lambda u, v, d: Vector((u, p0[0] + (v - p0[1]) * k, v)) + n * d


FRONT_PLANE = sloped((1.00, 1.025), (0.53, 1.44), 1)
REAR_PLANE = sloped((-1.40, 1.045), (-0.98, 1.455), -1)


# ---- shapes laid on a surface --------------------------------------------------------------------------------------
def prism_on(w, mat, outline, to3d, d0, d1):
    """Solid with the outline [(u, v)] on a surface, from depth d0 to d1."""
    m = w.mark()
    a = [w.bm.verts.new(to3d(u, v, d0)) for u, v in outline]
    b = [w.bm.verts.new(to3d(u, v, d1)) for u, v in outline]
    R.bridge(w.bm, a, b)
    w.bm.faces.new(a[::-1])
    w.bm.faces.new(b)
    _, fs = w.since(m)
    bmesh.ops.recalc_face_normals(w.bm, faces=list(fs))
    w.paint(fs, mat)


def band(w, mat, outer, inner, to3d, d0, d1, closed=True):
    """Strip between two outlines with the same number of points (window frame, bezel, arch lip, bumper)."""
    m = w.mark()
    O0, O1 = ([w.bm.verts.new(to3d(u, v, d)) for u, v in outer] for d in (d0, d1))
    I0, I1 = ([w.bm.verts.new(to3d(u, v, d)) for u, v in inner] for d in (d0, d1))
    n = len(outer)
    face = w.bm.faces.new
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        face((O1[i], O1[j], I1[j], I1[i]))
        face((I0[i], I0[j], O0[j], O0[i]))
        face((O0[i], O0[j], O1[j], O1[i]))
        face((I1[i], I1[j], I0[j], I0[i]))
    if not closed:
        for i in (0, n - 1):
            face((O0[i], O1[i], I1[i], I0[i]))
    _, fs = w.since(m)
    bmesh.ops.recalc_face_normals(w.bm, faces=list(fs))
    w.paint(fs, mat)


# ---- shell ---------------------------------------------------------------------------------------------------------
def lower_section(zt, w, zb):
    return [(0, zb), (w - 0.07, zb), (w - 0.012, zb + 0.06), (w, 0.55), (w, min(0.78, zt - 0.07)), (w - 0.022, zt - 0.05),
            (w - 0.062, zt), (0, zt + CROWN)]


def cabin_section(roof):
    ch = min(ROOF_CHAMFER, (roof - BELT) * 0.4)
    return [(0, CABIN_BASE), (SIDE_X - 0.01, CABIN_BASE), (SIDE_X, BELT), (side_x(roof - ch), roof - ch),
            (side_x(roof) - ch, roof), (0, roof + CROWN)]


def whole_shell(B, name):
    """Lower body and greenhouse lofted, united and hollowed."""
    low = W.Workshop(B.mats("Paint"), 7)
    V.loft(low.bm, [(y, lower_section(zt, w, zb)) for y, zt, w, zb in LOWER])
    ob, _ = low.build(name, B.COLLECTION)
    top = W.Workshop(B.mats("Paint"), 8)
    V.loft(top.bm, [(y, cabin_section(roof)) for y, roof in CABIN])
    cabin, _ = top.build(B.PREFIX + "Tmp_Cabin", B.COLLECTION)
    V.boolean(ob, cabin, "UNION")
    return V.hollow(ob, WALL)


def arch_line(c):
    """Wheel opening around the axle at y = c, front to back."""
    return [(c + 0.375, 0.30), (c + 0.37, 0.42), (c + 0.27, 0.60), (c + 0.11, 0.68), (c - 0.11, 0.68),
            (c - 0.27, 0.60), (c - 0.37, 0.42), (c - 0.375, 0.30)]


class Cutters:
    def __init__(self, B):
        self.B, self.n = B, 0

    def prism(self, outline, to3d, d0, d1):
        self.n += 1
        w = V.cutter_workshop()
        prism_on(w, V.CUTTER_MAT[0], outline, to3d, d0, d1)
        return V.finish_cutter(w, f"{self.B.PREFIX}Cutter_{self.n}", self.B.COLLECTION)

    def box(self, x, y, z, shrink=0.0):
        self.n += 1
        lo, hi = Vector((x[0], y[0], z[0])), Vector((x[1], y[1], z[1]))
        size = hi - lo - Vector((2, 2, 2)) * shrink
        return V.box_cutter(f"{self.B.PREFIX}Cutter_{self.n}", (lo + hi) / 2, size, self.B.COLLECTION)


def open_bottom(B, ob, cut):
    """Takes away the floor of the shell (the platform is the floor) and the wheel openings."""
    V.boolean(ob, cut.box((-0.80, 0.80), (-2.08, 2.10), (-0.20, 0.36)), "DIFFERENCE")
    for c in (B.AXLE_F, B.AXLE_R):
        outline = arch_line(c) + [(c - 0.375, 0.0), (c + 0.375, 0.0)]
        for s in (-1, 1):
            V.boolean(ob, cut.prism(outline, flat(s), 0.55, 1.20), "DIFFERENCE")


def jambs(w):
    """Dark posts just inside the wall along every door outline: the shut lines show a jamb, not daylight."""
    def centre(y, z):                                  # x of the post: inside the lower wall, or inside the greenhouse
        return 0.805 if z <= 0.93 else side_x(z) - 0.07
    for outline in (DOOR_F, DOOR_R):
        for (y0, z0), (y1, z1) in zip(outline, outline[1:] + outline[:1]):
            cuts = sorted((z - z0) / (z1 - z0) for z in (0.93, BELT) if min(z0, z1) < z < max(z0, z1))
            pts = [(y0 + (y1 - y0) * k, min(z0 + (z1 - z0) * k, 1.41)) for k in [0.0] + cuts + [1.0]]   # under the roof
            for p, q in zip(pts, pts[1:]):
                for s in (-1, 1):
                    w.bar((s * centre(*p), *p), (s * centre(*q), *q), (0.04, 0.04), "Trim", chamfer=0.0, extra=0.015)


def plate(w, half, z0, z1, mat="Floor"):
    """Horizontal plate from its right-hand outline [(x, y)] (rear to front or front to rear), mirrored to the left."""
    prism_on(w, mat, half + [(-x, y) for x, y in reversed(half)], lambda u, v, d: Vector((u, v, d)), z0, z1)


def bays(B, w):
    """Floors of the engine bay and the boot, so an open hood or trunk never shows the ground through the car."""
    # engine bay: low floor between the rails, inner wheel tubs, and a shelf over each front wheel (clear of the
    # tyre at any steering angle). Outline follows the body width.
    plate(w, [(0.46, 1.07), (0.46, 2.165)], 0.482, 0.50)                # just above the rails and upper arms
    for s in (-1, 1):
        w.box((s * 0.455, 1.617, 0.586), (0.016, 1.095, 0.208), "Floor")
        outline = [(0.45, 1.07), (0.840, 1.07), (0.835, 1.55), (0.815, 2.00), (0.790, 2.13), (0.775, 2.165), (0.45, 2.165)]
        prism_on(w, "Floor", [(s * x, y) for x, y in outline], lambda u, v, d: Vector((u, v, d)), 0.67, 0.69)
    # boot: one flat floor from the bulkhead to the tail, narrow between the wheel houses and wide behind them
    plate(w, [(0.636, -1.17), (0.636, -1.52), (0.835, -1.53), (0.828, -1.75), (0.795, -2.07), (0.775, -2.155)], 0.52, 0.55)
    for s in (-1, 1):                                                       # rear end of each wheel house
        w.box((s * 0.73, B.AXLE_R - 0.375, 0.62), (0.215, 0.018, 0.19), "Floor")


def finish(ob):
    bm = bmesh.new()                       # merge the flat faces the loft stations and booleans leave split
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.004, verts=bm.verts[:], edges=bm.edges[:], delimit={"MATERIAL"})
    bm.to_mesh(ob.data)
    bm.free()
    V.dissolve_extra(ob)
    return ob, V.check_object(ob)


def build(B):
    cut = Cutters(B)
    body = whole_shell(B, B.PREFIX + "Body")
    open_bottom(B, body, cut)
    for s in (-1, 1):
        for outline in (DOOR_F, DOOR_R):
            V.boolean(body, cut.prism(outline, flat(s), 0.55, 1.10), "DIFFERENCE")
    V.boolean(body, cut.box(*HOOD), "DIFFERENCE")
    V.boolean(body, cut.box(*TRUNK), "DIFFERENCE")
    V.boolean(body, cut.prism(SCREEN, FRONT_PLANE, -0.16, 0.12), "DIFFERENCE")
    V.boolean(body, cut.prism(REAR, REAR_PLANE, -0.16, 0.12), "DIFFERENCE")
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    V.single_material(body, paint)                       # cut faces inherit the cutter's material

    # opening panels from the same shell
    base = whole_shell(B, B.PREFIX + "Tmp_Shell")
    open_bottom(B, base, cut)
    pieces = []
    for s, lr in ((-1, "L"), (1, "R")):
        for tag, outline, window, hinge in (("F", DOOR_F, WIN_F, HINGE_DOOR_F), ("R", DOOR_R, WIN_R, HINGE_DOOR_R)):
            pieces.append(V.opening_panel(base, cut.prism(V.inset(outline, GAP), flat(s), 0.55, 1.10),
                                          f"{B.PREFIX}Door_{tag}{lr}", (s * hinge[0], hinge[1], hinge[2]), B.COLLECTION,
                                          window=cut.prism(window, side(s), -0.25, 0.15), mat=paint))
    for name, box, hinge in (("Hood", HOOD, HINGE_HOOD), ("Trunk", TRUNK, HINGE_TRUNK)):
        pieces.append(V.opening_panel(base, cut.box(*box, shrink=GAP), B.PREFIX + name, hinge, B.COLLECTION, mat=paint))
    V.remove(base)

    # arch lips, part of the body
    lips = W.Workshop(B.mats("Paint"), 9)
    for c in (B.AXLE_F, B.AXLE_R):
        line = arch_line(c)
        for s in (-1, 1):
            band(lips, "Paint", V.offset_open(line, 0.045, 0.30), line, flat(s), 0.845, 0.885, closed=False)
    lip, _ = lips.build(B.PREFIX + "Lips", B.COLLECTION)
    result = [finish(body)]
    V.join(body, [lip])
    result[0] = (body, V.check_object(body))

    # inner walls: firewall, parcel shelf, bulkhead behind the rear seat, wheel houses (above the tyres)
    w = W.Workshop(B.mats("Floor", "Trim"), 10)
    jambs(w)
    w.box((0, 1.07, 0.67), (1.66, 0.03, 0.66), "Floor")                    # firewall (gearbox and exhaust go through)
    for s in (-1, 1):
        w.box((s * 0.628, B.AXLE_R, 0.585), (0.016, 0.76, 0.27), "Floor")
        w.box((s * 0.73, B.AXLE_R, 0.712), (0.21, 0.76, 0.016), "Floor")
    w.box((0, -1.17, 0.74), (1.65, 0.025, 0.42), "Floor")
    bays(B, w)
    w.box((0, -1.27, 0.945), (1.56, 0.22, 0.025), "Floor")
    walls, _ = w.build(B.PREFIX + "Structure", B.COLLECTION)
    result.append((walls, V.check_object(walls)))
    result += [finish(p) for p in pieces]
    return result
