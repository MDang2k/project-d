"""Burnt-out eight-wheeled carrier (build_apc_wheeled.py, variant "burnt"), from its four-view sheet: flat tyres on the
first and third axles, bare rims on the second and fourth, side doors and windscreen shutters hanging open, front roof
hatches gone, seats burnt to their frames, a hole through the left plate, rust all over. The carrier is built as usual
and then wrecked here."""
import math

import bpy
from mathutils import Matrix, Vector

import apc_burnt  # noqa: F401  (registers the charred skin)
import sedan_burnt as wreck
import vehicle as V

CELLS = {"Lens": (15, 1), "Red": (9, 0)}                      # over build_apc_wheeled's
RIM_R = 0.42                                                  # bare rim: the carrier settles onto these
BARE = ("L2", "R2", "L4", "R4")
FLAT = ("L1", "R1", "L3", "R3")
# shell holes and scorched bullet holes, outlines (y, z) on a side plate
HOLE = [(-1.55, 1.99), (-1.49, 2.07), (-1.43, 2.03), (-1.36, 2.09), (-1.37, 1.98), (-1.32, 1.94), (-1.43, 1.91),
        (-1.50, 1.93)]
SCORCH = ((-1, 2.08, 1.62, 0.055), (-1, 0.90, 1.84, 0.04), (1, 0.98, 1.60, 0.05), (1, -1.30, 1.86, 0.065))


def ragged(y, z, r):
    return [(y + r * k * math.cos(a), z + r * k * math.sin(a))
            for a, k in zip((0.0, 0.9, 1.8, 2.7, 3.7, 4.6, 5.5), (1.0, 0.65, 1.15, 0.7, 1.0, 0.6, 0.9))]


def swing(ob, axis, degrees, pivot=(0.0, 0.0, 0.0)):
    """Bakes an opening into the mesh, about a hinge through `pivot` (from the object's origin): the node stays unturned,
    so the game can still move it from there."""
    p = Vector(pivot)
    ob.data.transform(Matrix.Translation(p) @ Matrix.Rotation(math.radians(degrees), 4, Vector(axis))
                      @ Matrix.Translation(-p))


def seats(B):
    w = B.shop("Seat", "Metal", "Red")
    for x in (-B.HATCH_X, B.HATCH_X):                                           # driver and commander
        w.box((x, 1.72, 0.848), (0.20, 0.20, 0.34), "Metal")
        wreck.frame(w, (x - 0.21, 1.51, 1.08), (x + 0.21, 1.51, 1.08), (x + 0.21, 1.93, 1.08), (x - 0.21, 1.93, 1.08), 2, 2)
        wreck.frame(w, (x - 0.20, 1.52, 1.12), (x + 0.20, 1.52, 1.12), (x + 0.20, 1.44, 1.66), (x - 0.20, 1.44, 1.66), 3, 2)
        w.bar((x, 1.72, 1.00), (x, 1.72, 1.09), (0.07, 0.07), "Metal", chamfer=0.0)
    for x in (-0.55, 0.55):                                                     # bench frames
        wreck.frame(w, (x - 0.19, -1.30, 1.01), (x + 0.19, -1.30, 1.01), (x + 0.19, -0.02, 1.01), (x - 0.19, -0.02, 1.01), 4, 1)
        wreck.frame(w, (x * 0.60, -1.30, 1.12), (x * 0.60, -0.02, 1.12), (x * 0.60, -0.02, 1.48), (x * 0.60, -1.30, 1.48), 1, 3)
        for y in (-1.22, -0.10):
            w.box((x, y, 0.84), (0.05, 0.06, 0.32), "Metal")
    w.box((0, -0.12, 1.32), (0.22, 0.52, 1.28), "Seat", chamfer=0.03)           # charred rack between the side doors
    for z in (1.18, 1.52, 1.84):
        w.box((0, -0.12, z), (0.34, 0.62, 0.04), "Metal")
    w.cylinder((0.77, -1.22, 0.93), 0.075, 0.44, "Red", sides=8)
    B.built(w, "Seats")


def finish(B):
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES}
    gone = ["Windscreen", "Hatch_Driver", "Hatch_Commander", "Seats"] + [f"Wheel_{n}" for n in BARE]
    for name in gone:
        V.remove(pieces.pop(name))
    B.PIECES.clear()                                                            # built() appends the replacements here

    seats(B)
    for name in BARE:
        s = -1 if name[0] == "L" else 1
        B.wheel(s, f"Wheel_{name}", B.WHEEL_Y[int(name[1]) - 1], bare=True)
    B.glass("Shards", ([(-0.68, 2.00), (-0.46, 2.00), (-0.66, 1.88)], [(-0.36, 2.00), (-0.24, 2.00), (-0.29, 1.94)],
                       [(0.15, 1.80), (0.44, 1.80), (0.19, 1.88)], [(0.68, 1.80), (0.52, 1.80), (0.66, 1.91)]),
            B.face, -0.032, -0.022)

    swing(pieces["Door_R"], B.UP_R, 145)
    swing(pieces["Door_L"], B.UP_L, -145)
    for name in ("Shutter_L", "Shutter_R"):
        swing(pieces[name], (1, 0, 0), 78)
    swing(pieces["Hatch_TroopL"], (1, 0, 0), 16, (0.0, -0.39, -0.03))           # sprung up, held by its rear edge

    trim = pieces["Trim"]
    wreck.drop_parts(trim, lambda lo, hi: hi.x < 0 and lo.z > 1.66 and hi.z < 1.90 and lo.y > -1.76 and hi.y < -0.78)  # shovel
    wreck.drop_parts(trim, lambda lo, hi: abs(hi.x - lo.x - 0.68) < 0.03                                # louvre slats
                     and (-3.35 < lo.y < -3.27 if lo.x < 0 else -3.23 < lo.y < -3.15))

    body = pieces["Body"]
    V.boolean(body, B.S.Cutters(B.A.ME).prism(HOLE, B.side(-1), -0.16, 0.12), "DIFFERENCE")
    B.repaint_cuts(body)
    V.dissolve_extra(body)
    w = B.shop("Black")                                                         # soot round the holes
    cy, cz = (sum(p[i] for p in HOLE) / len(HOLE) for i in range(2))
    B.S.band(w, "Black", [(cy + (y - cy) * 1.5, cz + (z - cz) * 1.4) for y, z in HOLE], HOLE, B.side(-1), -0.004, 0.005)
    for s, y, z, r in SCORCH:
        B.prism(w, "Black", ragged(y, z, r), B.side(s), -0.004, 0.006)
    B.built(w, "Scorch")

    bpy.context.view_layer.update()
    drop = B.WHEEL_R - RIM_R                                                    # down onto the rims
    for o in bpy.data.objects:
        if o.parent is None:
            o.location.z -= drop
    bpy.context.view_layer.update()
    for name in FLAT:                                                           # the burnt tyres give way and bulge
        ob = pieces[f"Wheel_{name}"]
        for v in ob.data.vertices:
            z = ob.location.z + v.co.z
            if z < 0:
                v.co.z -= z
                v.co.x *= 1.2

    w = B.shop("Rubber")                                                        # what is left of the rear tyres
    y = B.WHEEL_Y[3]
    for side in (-1, 1):
        x = side * (B.WHEEL_X - 0.03)
        w.tube([(x, y + 0.40 * math.cos(a), RIM_R + 0.40 * math.sin(a))                    # a strip still round the rim
                for a in (math.radians(d) for d in range(215, 326, 22))], 0.022, "Rubber", sides=4)
        for dx, dy, r in ((0.10, -0.26, 0.13), (-0.02, 0.24, 0.16), (0.17, 0.06, 0.09)):
            B.prism(w, "Rubber", ragged(x + side * dx, y + dy, r), B.along_z, 0.0, 0.03)
    B.built(w, "Shreds")

    return wreck.textured(B, {o.name.removeprefix(B.PREFIX): o for o in [*pieces.values(), *(o for o, _ in B.PIECES)]
                              if o.name.removeprefix(B.PREFIX) not in ("Shards",)}, apc_burnt.SKIN_OF) + [
        (bpy.data.objects[B.PREFIX + "Shards"], V.check_object(bpy.data.objects[B.PREFIX + "Shards"]))]
