"""Body of the small car (tools/build_small.py): rounded hollow shell, fender pods, doors, front lid, engine lid and the
inner walls. `B` is the build_small module (shared numbers, palette, collection)."""
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, band, sloped, finish

WALL, GAP = 0.030, 0.010

# lower body stations (rear to front): y, shoulder height, half width, bottom z
LOWER = [(-1.56, 0.58, 0.500, 0.34), (-1.50, 0.72, 0.600, 0.29), (-1.38, 0.86, 0.665, 0.26), (-1.20, 0.94, 0.685, 0.24),
         (-0.60, 0.93, 0.675, 0.23), (0.45, 0.93, 0.665, 0.23), (0.76, 0.955, 0.665, 0.23), (1.02, 0.920, 0.675, 0.24),
         (1.28, 0.875, 0.680, 0.25), (1.46, 0.800, 0.655, 0.27), (1.56, 0.705, 0.600, 0.29), (1.62, 0.570, 0.500, 0.33)]
# greenhouse: y, roof height, width factor
CABIN = [(-1.24, 0.98, 0.88), (-1.17, 1.105, 0.92), (-0.90, 1.340, 1.0), (-0.60, 1.450, 1.0), (-0.19, 1.485, 1.0),
         (0.22, 1.450, 1.0), (0.49, 1.360, 1.0), (0.77, 0.938, 0.92)]
BELT, SIDE_X, TUMBLE = 0.93, 0.645, 0.213

# openings, left and right mirrored: outlines (y, z)
DOOR = [(0.74, 0.33), (0.73, 0.80), (0.69, 0.93), (0.64, 1.02), (0.44, 1.315), (0.37, 1.350), (-0.23, 1.350),
        (-0.23, 0.33)]
WIN = [(0.575, 0.975), (0.38, 1.270), (0.31, 1.295), (-0.15, 1.295), (-0.185, 1.265), (-0.185, 0.975)]
QUARTER = [(-0.30, 0.975), (-0.30, 1.265), (-0.34, 1.295), (-0.60, 1.295), (-0.76, 1.262), (-0.87, 1.180),
           (-0.93, 1.045), (-0.90, 0.975)]
# windscreen and rear window: outlines (x, z) on their sloped planes
SCREEN = [(-0.47, 1.035), (0.47, 1.035), (0.50, 1.065), (0.44, 1.300), (0.41, 1.325), (-0.41, 1.325), (-0.44, 1.300),
          (-0.50, 1.065)]
REAR = [(-0.38, 1.100), (0.38, 1.100), (0.42, 1.130), (0.375, 1.295), (0.34, 1.320), (-0.34, 1.320), (-0.375, 1.295),
        (-0.42, 1.130)]
# lids: plan outlines (x, y) with a z range
HOOD = ([(-0.48, 0.80), (0.48, 0.80), (0.42, 1.30), (0.33, 1.56), (-0.33, 1.56), (-0.42, 1.30)], 0.62, 1.20)
LID = ([(-0.44, -1.75), (0.44, -1.75), (0.44, -1.23), (-0.44, -1.23)], 0.47, 1.10)
HINGE_DOOR = (0.665, 0.73, 0.70)
HINGE_HOOD, HINGE_LID = (0.0, 0.80, 0.995), (0.0, -1.23, 1.00)
# fender crests (y, z), front to back, matching arch_line point for point
POD_F = [(1.600, 0.30), (1.620, 0.56), (1.550, 0.73), (1.360, 0.775), (1.060, 0.725), (0.880, 0.63), (0.790, 0.46),
         (0.765, 0.26)]
POD_R = [(-0.510, 0.26), (-0.540, 0.52), (-0.670, 0.73), (-0.940, 0.80), (-1.180, 0.77), (-1.370, 0.66),
         (-1.490, 0.50), (-1.520, 0.32)]


def side_x(z):
    return SIDE_X - max(0.0, z - BELT) * TUMBLE


def side(s):
    """Greenhouse side wall: u = y, v = z."""
    return lambda u, v, d: Vector((s * (side_x(v) + d), u, v))


def plan(u, v, d):
    """Seen from above: u = x, v = y, d = z."""
    return Vector((u, v, d))


FRONT_PLANE = S.sloped((0.77, 0.975), (0.49, 1.375), 1)
REAR_PLANE = S.sloped((-1.17, 1.120), (-0.90, 1.355), -1)


def arch_line(c):
    """Wheel opening around the axle at y = c, front to back."""
    return [(c + 0.355, 0.26), (c + 0.345, 0.40), (c + 0.25, 0.545), (c + 0.10, 0.615), (c - 0.10, 0.615),
            (c - 0.25, 0.545), (c - 0.345, 0.40), (c - 0.355, 0.26)]


def lower_section(zt, w, zb):
    return [(0, zb), (w - 0.09, zb), (w - 0.025, zb + 0.07), (w, min(0.55, zt - 0.14)), (w - 0.012, min(0.74, zt - 0.10)),
            (w - 0.05, zt - 0.045), (w - 0.15, zt), (0, zt + 0.035)]


def cabin_section(roof, k):
    ch = min(0.12, (roof - BELT) * 0.5)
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


def outside_only(B, ob, whole):
    """Keeps only what sticks out of the body, so an add-on never shows inside the car or an open compartment."""
    V.boolean(ob, V.copy(whole, B.COLLECTION), "DIFFERENCE")
    return ob


def pod(B, w, s, outer, c):
    """Fender: a rounded band from the wheel opening up to the crest, standing out of the side of the body."""
    arch = arch_line(c)
    inner_lip = [(oy + (ay - oy) * 0.28, oz + (az - oz) * 0.28) for (oy, oz), (ay, az) in zip(outer, arch)]
    sections = [(0.50, outer), (0.700, outer), (0.745, inner_lip), (0.745, arch), (0.56, arch)]
    mark = w.mark()
    lines = [[w.bm.verts.new((s * x, y, z)) for y, z in line] for x, line in sections]
    for a, b in zip(lines, lines[1:] + lines[:1]):
        for i in range(len(arch) - 1):
            w.bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for i in (0, -1):
        w.bm.faces.new([line[i] for line in lines])
    _, fs = w.since(mark)
    bmesh.ops.recalc_face_normals(w.bm, faces=list(fs))
    w.paint(fs, "Paint")


def open_bottom(B, ob, cut):
    V.boolean(ob, cut.box((-0.60, 0.60), (-1.46, 1.50), (-0.20, 0.30)), "DIFFERENCE")      # the platform is the floor
    V.boolean(ob, cut.box((-0.40, 0.40), (-2.00, -1.36), (-0.20, 0.37)), "DIFFERENCE")    # muffler and tail pipe
    for c in (B.AXLE_F, B.AXLE_R):
        outline = arch_line(c) + [(c - 0.355, 0.0), (c + 0.355, 0.0)]
        for s in (-1, 1):
            V.boolean(ob, cut.prism(outline, S.flat(s), 0.40, 1.00), "DIFFERENCE")


def plate(w, outline, z0, z1, mat="Floor"):
    S.prism_on(w, mat, outline, plan, z0, z1)


def jambs(w, whole, door, inset=0.070, keep=lambda a, b: True, sides=(-1, 1)):
    """Posts behind the door's shut lines, set in from the surface along its normal (no daylight through the gap)."""
    pts = []
    tree = BVHTree.FromPolygons([v.co for v in whole.data.vertices], [list(f.vertices) for f in whole.data.polygons])
    for (y0, z0), (y1, z1) in zip(door, door[1:] + door[:1]):
        for k in range(4):
            y, z = y0 + (y1 - y0) * k / 4, z0 + (z1 - z0) * k / 4
            at, normal = tree.ray_cast(Vector((2.0, y, z)), Vector((-1, 0, 0)))[:2]
            pts.append(tuple(at - normal * inset))
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:] + pts[:1]):
        for s in sides if keep((x0, y0, z0), (x1, y1, z1)) else ():
            w.bar((s * x0, y0, z0), (s * x1, y1, z1), (0.022, 0.022), "Paint", chamfer=0.0, extra=0.01)


def walls(B, whole):
    w = W.Workshop(B.mats("Floor", "Paint"), 10)
    jambs(w, whole, DOOR)
    # front: firewall, boot floor (above the springs), its side walls, shelves over the wheels, nose end
    w.box((0, 0.785, 0.60), (1.18, 0.028, 0.70), "Floor")
    plate(w, [(-0.39, 0.79), (0.39, 0.79), (0.39, 1.52), (-0.39, 1.52)], 0.50, 0.52)
    w.box((0, 1.52, 0.60), (0.80, 0.018, 0.17), "Floor")
    for s in (-1, 1):
        w.box((s * 0.39, 1.157, 0.585), (0.016, 0.72, 0.14), "Floor")
        outline = [(0.385, 0.79), (0.610, 0.79), (0.610, 1.30), (0.575, 1.45), (0.385, 1.45)]
        plate(w, [(s * x, y) for x, y in outline], 0.64, 0.658)
    # rear: floor over the transaxle, wheel tubs, bulkhead, parcel shelf
    plate(w, [(-0.52, -1.09), (0.52, -1.09), (0.52, -0.57), (-0.52, -0.57)], 0.43, 0.448)
    w.box((0, -1.10, 0.675), (1.09, 0.024, 0.50), "Floor")
    w.box((0, -1.03, 0.932), (1.12, 0.17, 0.022), "Floor")
    for s in (-1, 1):                                       # under the bulkhead, either side of the transaxle
        w.box((s * 0.322, -1.10, 0.336), (0.445, 0.022, 0.19), "Floor")
    for s in (-1, 1):
        w.box((s * 0.525, -0.94, 0.53), (0.016, 0.71, 0.26), "Floor")
        w.box((s * 0.5775, -0.94, 0.662), (0.125, 0.71, 0.016), "Floor")
        w.box((s * 0.5775, -0.587, 0.50), (0.125, 0.016, 0.33), "Floor")
        w.box((s * 0.52, -1.30, 0.455), (0.016, 0.40, 0.43), "Floor")                       # engine bay side wall
    w.box((0, -1.31, 0.248), (1.05, 0.42, 0.014), "Floor")                                  # engine bay floor
    return w.build(B.PREFIX + "Structure", B.COLLECTION)


def drop_slivers(ob):
    """Removes the few-vertex scraps the booleans leave floating inside the shell."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, scraps = set(), []
    for v0 in bm.verts:
        if v0 in seen:
            continue
        part, stack = [], [v0]
        seen.add(v0)
        while stack:
            v = stack.pop()
            part.append(v)
            for e in v.link_edges:
                other = e.other_vert(v)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        if len(part) < 8:
            scraps += part
    bmesh.ops.delete(bm, geom=scraps, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def build(B):
    cut = S.Cutters(B)
    whole = solid(B)

    body = V.copy(whole, B.COLLECTION)
    body.name = body.data.name = B.PREFIX + "Body"
    V.hollow(body, WALL)
    open_bottom(B, body, cut)
    for s in (-1, 1):
        V.boolean(body, cut.prism(DOOR, S.flat(s), 0.44, 1.00), "DIFFERENCE")
        V.boolean(body, cut.prism(QUARTER, side(s), -0.25, 0.15), "DIFFERENCE")
    for outline, z0, z1 in (HOOD, LID):
        V.boolean(body, cut.prism(outline, plan, z0, z1), "DIFFERENCE")
    V.boolean(body, cut.prism(SCREEN, FRONT_PLANE, -0.14, 0.12), "DIFFERENCE")
    V.boolean(body, cut.prism(REAR, REAR_PLANE, -0.14, 0.12), "DIFFERENCE")
    paint = W.material("Paint", B.pal(*B.CELLS["Paint"]))
    V.single_material(body, paint)

    # opening panels from the same shell
    shell = V.copy(whole, B.COLLECTION)
    V.hollow(shell, WALL)
    open_bottom(B, shell, cut)
    pieces = []
    for s, lr in ((-1, "L"), (1, "R")):
        pieces.append(V.opening_panel(shell, cut.prism(V.inset(DOOR, GAP), S.flat(s), 0.44, 1.00), B.PREFIX + "Door_" + lr,
                                      (s * HINGE_DOOR[0], HINGE_DOOR[1], HINGE_DOOR[2]), B.COLLECTION,
                                      window=cut.prism(WIN, side(s), -0.25, 0.15), mat=paint))
    for name, (outline, z0, z1), hinge in (("Hood", HOOD, HINGE_HOOD), ("EngineLid", LID, HINGE_LID)):
        pieces.append(V.opening_panel(shell, cut.prism(V.inset(outline, GAP), plan, z0, z1), B.PREFIX + name, hinge,
                                      B.COLLECTION, mat=paint))
    V.remove(shell)
    for p in pieces[:2]:                    # hollowing leaves flaps reaching in from the shoulder: shave the doors flat
        V.boolean(p, cut.box((-0.555, 0.555), (-0.40, 0.90), (0.28, 0.95)), "DIFFERENCE")
        V.single_material(p, paint)
    if B.VARIANT == "burnt":
        B.small_burnt.burn(B, cut, body, pieces[0])

    fenders = []
    for s in (-1, 1):
        for tag, outer, c in (("F", POD_F, B.AXLE_F), ("R", POD_R, B.AXLE_R)):
            w = W.Workshop(B.mats("Paint"), 9)
            pod(B, w, s, outer, c)
            ob, _ = w.build(f"{B.PREFIX}Tmp_Pod{tag}{s}", B.COLLECTION)
            fenders.append(outside_only(B, ob, whole))
    drop_slivers(body)
    for p in pieces:
        drop_slivers(p)
    result = [S.finish(body)]
    for f in fenders:
        V.dissolve_extra(f)
    V.join(body, fenders)
    result[0] = (body, V.check_object(body))
    result.append(walls(B, whole))
    result += [S.finish(p) for p in pieces]
    B.whole = whole                      # the trim pass needs it, then removes it
    return result


def hit(ob, origin, direction):
    """First point of an object's surface along a ray (trim is laid on the real surface, never buried in it)."""
    tree = BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [list(f.vertices) for f in ob.data.polygons])
    point = tree.ray_cast(Vector(origin), Vector(direction))[0]
    assert point is not None, f"no surface on {ob.name} from {origin}"
    return point
