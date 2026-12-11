"""Burnt-out cargo truck (build_truck.py, variant "burnt"), from its four-view sheet: no canvas and no glass, the bare
rack of bows over a charred plank bed with holes burnt through it, seats down to their frames, empty lamp sockets and
sagging tyres. The truck is built as usual and wrecked here. Rust and charred wood are painted textures
(sedan_burnt.py)."""
import math
import random

import bpy
from mathutils import Matrix, Vector

import sedan_body as S
import sedan_burnt as wreck
import sedan_trim as T
import small_body as small
import truck_body as body
import vehicle as V
import workshop as W

CELLS = dict(wreck.CELLS, Paint=(7, 0), Wood=(7, 0), WoodD=(5, 1), Tyre=(5, 1), Mirror=(14, 1), Red=(9, 0),
             Plate=(8, 1))
SKIN_OF = dict(wreck.SKIN_OF, Wood="wreck_wood", WoodD="wreck_wood", Tank="wreck_rust", Exhaust="wreck_rust",
               Metal="wreck_rust")
SAG = 0.06                              # the burnt tyres are flat at the bottom: the truck sits this much lower
# bows of the rack, half outline (x, z): the posts stand outside the bed boards; the end bows have a second tube inside
HOOP = [(1.245, 1.250), (1.240, 2.620), (1.185, 2.860), (1.040, 3.020), (0.780, 3.090), (0.0, 3.130)]
INNER = [(1.100, 1.800), (1.100, 2.600), (1.050, 2.800), (0.930, 2.920), (0.720, 2.980), (0.0, 3.010)]
# burnt out of both side boards (y, z), under their top rail
NOTCHES = [[(-0.92, 1.755), (-1.10, 1.775), (-1.30, 1.750), (-1.46, 1.765), (-1.38, 1.680), (-1.28, 1.665),
            (-1.18, 1.545), (-1.10, 1.600), (-1.01, 1.670)],
           [(-1.78, 1.690), (-1.92, 1.765), (-2.20, 1.750), (-2.43, 1.765), (-2.31, 1.660), (-2.18, 1.620),
            (-2.08, 1.495), (-1.97, 1.585), (-1.87, 1.600)]]
# the V burnt into the tailboard (x, z)
TAILBOARD = [(-1.175, 1.355), (1.175, 1.355), (1.175, 1.795), (0.65, 1.795), (0.55, 1.730), (0.30, 1.665),
             (0.18, 1.560), (-0.05, 1.470), (-0.20, 1.550), (-0.45, 1.585), (-0.55, 1.720), (-0.75, 1.795),
             (-1.175, 1.795)]
# burnt through the bed floor: x range, y range
HOLES = [(0.26, 0.54, -0.65, -0.15), (-0.40, -0.22, -0.68, -0.06), (0.34, 0.56, -3.12, -2.52),
         (-0.54, -0.36, -2.62, -2.02), (-0.28, -0.14, -1.74, -1.36), (-0.58, -0.26, -3.16, -2.76)]


def planks(w):
    """Lengthwise floor planks, broken off raggedly round the holes."""
    rng = random.Random(5)
    width = 2.34 / 14
    for k in range(14):
        x0 = -1.17 + k * width + 0.004
        x1 = x0 + width - 0.008
        gaps = sorted((y0, y1) for a, b, y0, y1 in HOLES if min(x1, b) - max(x0, a) > width * 0.3)
        ends = [-3.47] + [y for gap in gaps for y in gap] + [0.12]
        for n in range(0, len(ends), 2):
            back, front = ends[n], ends[n + 1]
            ragged = lambda y, torn: y + (rng.uniform(-0.11, 0.11) if torn else 0.0)
            outline = [(x0, ragged(back, n > 0)), (x1, ragged(back, n > 0)),
                       (x1, ragged(front, n + 2 < len(ends))), (x0, ragged(front, n + 2 < len(ends)))]
            S.prism_on(w, "Wood", outline, small.plan, 1.300, 1.360)


def bed(B):
    cut = S.Cutters(B)
    w = W.Workshop(B.mats("Wood", "WoodD", "Paint", "Chassis"), 14)
    planks(w)
    for y in (-0.08, -0.90, -1.68, -2.50, -3.28):
        w.box((0, y, 1.215), (2.300, 0.110, 0.180), "WoodD")
    w.box((0, 0.150, 1.580), (2.420, 0.060, 0.450), "Wood", chamfer=0.010)
    for s in (-1, 1):
        for z in (1.500, 1.645):                                                      # plank joints, between the holes
            for y0, y1 in ((0.15, -0.88), (-1.50, -1.74), (-2.47, -3.48)):
                w.box((s * 1.229, (y0 + y1) / 2, z), (0.008, y0 - y1, 0.012), "WoodD")
        w.box((s * 1.205, -1.665, 1.825), (0.070, 3.720, 0.050), "WoodD", chamfer=0.006)     # top rail
        w.box((s * 0.910, -1.845, 1.470), (0.400, 1.150, 0.220), "Paint", chamfer=0.030)     # box over the wheels
    bed_ob, _ = w.build(B.PREFIX + "Bed", B.COLLECTION)

    boards = []
    for s, lr in ((-1, "L"), (1, "R")):
        w = W.Workshop(B.mats("Wood"), 16)
        w.box((s * 1.205, -1.665, 1.575), (0.045, 3.690, 0.450), "Wood", chamfer=0.008)
        board, _ = w.build(B.PREFIX + "Tmp_Board_" + lr, B.COLLECTION)
        for outline in NOTCHES:
            wreck.burn(B, board, cut.prism(outline, S.flat(s), 1.05, 1.35))
        boards.append(board)
    V.join(bed_ob, boards)

    w = W.Workshop(B.mats("Wood", "WoodD", "Chassis"), 15)
    S.prism_on(w, "Wood", TAILBOARD, T.face_y, -3.524, -3.476)
    for x, top in ((-0.78, 1.80), (0.0, 1.47), (0.78, 1.80)):
        w.box((x, -3.540, (1.348 + top) / 2), (0.075, 0.034, top - 1.348), "WoodD", chamfer=0.006)
    for s in (-1, 1):
        w.box((s * 1.05, -3.532, 1.745), (0.200, 0.026, 0.045), "Chassis")                    # latches
    gate, _ = w.build(B.PREFIX + "Tailgate", B.COLLECTION)
    V.set_origin(gate, body.HINGE_GATE)
    return bed_ob, gate


def rack(B):
    w = W.Workshop(B.mats("Paint", "Wood"), 18)
    full = lambda half: half + [(-x, z) for x, z in reversed(half[:-1])]

    def tube(outline, y):
        for (x0, z0), (x1, z1) in zip(outline, outline[1:]):
            w.bar((x0, y, z0), (x1, y, z1), (0.050, 0.045), "Paint", chamfer=0.0, extra=0.012)

    for y in body.BOWS:
        tube(full(HOOP), y)
    for y in (body.BOWS[0], body.BOWS[-1]):
        tube(full(INNER), y)
        for x, low, high in ((-0.74, 2.975, 3.085), (0.0, 3.010, 3.125), (0.74, 2.975, 3.085)):
            w.bar((x, y, low), (x, y, high), (0.030, 0.030), "Paint", chamfer=0.0)
    front, back = body.BOWS[0], body.BOWS[-1]
    for s in (-1, 1):
        w.bar((s * 0.780, front, 3.092), (s * 0.780, back, 3.092), (0.040, 0.040), "Paint", chamfer=0.0)
        rail = [(front, 2.17), (back, 2.17), (back, 2.31), (-2.25, 2.31), (-2.12, 2.265), (-1.96, 2.30), (-0.72, 2.31),
                (-0.56, 2.245), (-0.45, 2.30), (front, 2.31)]
        S.prism_on(w, "Wood", rail, S.flat(s), 1.185, 1.222)                                   # charred rail
    return w.build(B.PREFIX + "Rack", B.COLLECTION)[0]


def seats(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for x in (-0.50, 0.46):
        w.box((x, 1.060, 1.278), (0.46, 0.46, 0.250), "Dash")                                    # seat base
        wreck.frame(w, (x - 0.27, 0.84, 1.43), (x + 0.27, 0.84, 1.43), (x + 0.27, 1.33, 1.46), (x - 0.27, 1.33, 1.46),
                    3, 3)
        wreck.frame(w, (x - 0.26, 0.88, 1.46), (x + 0.26, 0.88, 1.46), (x + 0.25, 0.83, 2.12), (x - 0.25, 0.83, 2.12),
                    4, 2)
    return w.build(B.PREFIX + "Seats", B.COLLECTION)[0]


def sag(ob, rear):
    """Burnt tyres: flat where they stand, bulging there; those on the last axle are warped all round."""
    mesh = ob.data
    tyre = {i for f in mesh.polygons if mesh.materials[f.material_index].name.startswith("Tyre") for i in f.vertices}
    to_world, to_local = ob.matrix_world, ob.matrix_world.inverted()
    centre = to_world.translation.copy()
    side = 1 if centre.x > 0 else -1
    for i in tyre:
        p = to_world @ mesh.vertices[i].co
        dy, dz = p.y - centre.y, p.z - centre.z
        if rear and math.hypot(dy, dz) > 0.45:
            a = math.atan2(dz, dy)
            k = 1 - 0.09 * max(0.0, math.sin(3 * a + 1.3)) - 0.05 * max(0.0, math.sin(5 * a))
            p.y, p.z = centre.y + dy * k, centre.z + dz * k
        if p.z < SAG:
            p.z = SAG
            p.x += side * 0.025
        mesh.vertices[i].co = to_local @ p


def finish(B, checks):
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in checks}
    gone = [n for n in pieces if n.startswith("Glass") or n in ("Seats", "Bed", "Tailgate", "Tarp", "TarpFlap")]
    for name in gone:
        V.remove(pieces.pop(name))
    pieces["Bed"], pieces["Tailgate"] = bed(B)
    pieces["Rack"] = rack(B)
    pieces["Seats"] = seats(B)

    wreck.drop_parts(pieces["Trim_Windows"],                                                    # one wiper is left
                     lambda lo, hi: lo.x > 0.15 and hi.x < 0.65 and lo.z > 2.15 and hi.z < 2.57)
    w = W.Workshop(B.mats("Headlight"), 64)
    for s, lr in ((-1, "L"), (1, "R")):
        wreck.drop_parts(pieces["Headlight_" + lr], lambda lo, hi: lo.y > 3.13)                 # the lens
        w.cylinder((s * 0.850, 3.168, 1.225), 0.096, 0.008, "Headlight", sides=12, rot=(90, 0, 0))
    pieces["Sockets"] = w.build(B.PREFIX + "Sockets", B.COLLECTION)[0]

    bumper = pieces["BumperFront"]
    for i, m in enumerate(bumper.data.materials):
        if m.name.startswith("Chassis"):
            bumper.data.materials[i] = W.material("Paint", B.pal(*B.CELLS["Paint"]))

    pieces["Shards_Front"] = wreck.shards(B, "Shards_Front", body.FRONT_PLANE, (
        [(-0.76, 2.505), (-0.50, 2.505), (-0.72, 2.34)], [(-0.045, 2.505), (-0.24, 2.505), (-0.045, 2.39)],
        [(-0.785, 2.09), (-0.58, 2.09), (-0.765, 2.22)], [(0.045, 2.09), (0.27, 2.09), (0.045, 2.20)],
        [(0.75, 2.505), (0.40, 2.505), (0.55, 2.44), (0.72, 2.36)]))[0]
    pieces["Shards_Rear"] = wreck.shards(B, "Shards_Rear", lambda u, v, d: (u, 0.690 - d, v), (
        [(-0.405, 2.445), (-0.27, 2.445), (-0.405, 2.35)], [(0.405, 2.445), (0.24, 2.445), (0.34, 2.38)],
        [(-0.405, 2.195), (-0.25, 2.195), (-0.35, 2.26)], [(0.405, 2.195), (0.31, 2.195), (0.405, 2.28)]))[0]

    bpy.context.view_layer.update()
    for corner in B.WHEELS:
        sag(pieces["Wheel_" + corner], corner[0] == "R")
    return wreck.textured(B, pieces, SKIN_OF)


def settle():
    """Lowers the finished truck until the flat tyres stand on the ground."""
    for o in bpy.data.objects:
        if o.parent is None and "Gauge" not in o.name:
            o.matrix_world = Matrix.Translation(Vector((0, 0, -SAG))) @ o.matrix_world
    bpy.context.view_layer.update()
