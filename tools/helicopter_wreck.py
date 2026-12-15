"""The crashed allied helicopter (vehicle_helicopter_wreck), derived from the intact build in build_helicopter.py (same parts, one
code path) and wrecked here, after its own sheet: the fuselage lies rolled onto its left side with the left skid crushed and the
right skid bent up and out, the nose glass is gone (frames only), the cabin doors are gone, the engine hump is split open on a
bare engine, the tail boom is snapped just behind the cabin and lies a metre behind it with its fin and tail rotor, the mast leans
with one blade stump on the hub and the other blade lies snapped on the ground; soot, rust and grass tufts growing in.

Everything is baked to world coordinates first, so the deformations work on the mesh data; the tail boom and the loose blade stay
separate nodes (TailBoom, BladeBroken) with their pivots at their own place.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

import helicopter_common as H
import helicopter_gear as gear
import sedan_body as S
import vehicle as V

ROLL = 24.0                                            # degrees onto the left side
SHIFT_Y = -2.8                                         # origin at the middle of the fuselage
GAP = 1.0                                              # metres between the snapped boom and its stump
LEAN_PIVOT = (H.MAST[0], H.MAST[1], H.HUMP_TOP)


def about(R, pivot):
    P = Vector(pivot)
    return Matrix.Translation(P) @ R.to_4x4() @ Matrix.Translation(-P)


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def alive(o):
    try:
        return o.name in bpy.data.objects
    except ReferenceError:
        return False


def prune():
    H.PIECES[:] = [(o, r) for o, r in H.PIECES if alive(o)]


def bake(ob):
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)


def move(ob, M):
    ob.data.transform(M)


def low(objs):
    return min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)


def paint(ob, name, cond):
    V.paint_faces(ob, H.W.material(name, H.base.pal(*H.CELLS[name])), cond)


def ragged(ob, y_cut, rng, lo, hi):
    """A torn end: the ring of vertices at y_cut is thrown back and forth along Y."""
    ring = [v for v in ob.data.vertices if abs(v.co.y - y_cut) < 1e-4]
    zc = sum(v.co.z for v in ring) / len(ring)
    for v in sorted(ring, key=lambda v: math.atan2(v.co.x, v.co.z - zc)):
        v.co.y += rng.uniform(lo, hi)
        v.co.x *= rng.uniform(0.9, 1.0)


# ==== the pieces =====================================================================================================
def open_hump(ob):
    """Tear a ragged pocket in the hump top (the engine sits in it)."""
    hole = [(-0.42, 1.95), (-0.20, 1.72), (-0.46, 1.30), (-0.36, 0.80), (-0.15, 0.45), (0.10, 0.34), (0.30, 0.58), (0.44, 0.90),
            (0.28, 1.20), (0.46, 1.62), (0.20, 1.92)]
    cut = V.cutter_workshop()
    S.prism_on(cut, V.CUTTER_MAT[0], hole, lambda u, v, d: (u, v, d), 2.55, 3.2)
    co, _ = cut.build(H.PREFIX + "Cutter_Hump", H.COLLECTION)
    co.hide_set(True)
    co.hide_render = True
    V.boolean(ob, co, "DIFFERENCE")
    V.dissolve_extra(ob)
    H.PIECES.append((ob, V.check_object(ob)))


def engine():
    """The bare engine and gearbox inside the torn hump."""
    w = H.shop("Engine", "Metal", "Rust", "Black")
    w.cylinder((0, 1.42, 2.66), 0.19, 1.0, "Engine", sides=8, rot=(90, 0, 0))
    w.cylinder((0, 0.62, 2.67), 0.23, 0.55, "Metal", sides=8, rot=(90, 0, 0))
    for y in (1.92, 0.98, 0.33):
        w.cylinder((0, y, 2.66), 0.235, 0.06, "Rust", sides=8, rot=(90, 0, 0))
    w.box((0, 2.05, 2.68), (0.50, 0.36, 0.32), "Metal", chamfer=0.03)
    w.tube([(0.12, 1.92, 2.80), (0.30, 1.4, 2.84), (0.34, 0.6, 2.78)], 0.022, "Rust", sides=4, smooth=2)
    w.tube([(-0.14, 1.9, 2.80), (-0.32, 1.2, 2.83), (-0.28, 0.5, 2.76)], 0.022, "Black", sides=4, smooth=2)
    w.cylinder((0, 1.45, 2.90), 0.05, 0.14, "Metal", sides=6)
    return H.piece(w, "Engine")


def tuft(w, x, y, z, rng, h=0.45, n=7, mat="Grass"):
    """A grass tuft: thin tapering blades (closed, opaque), each a four-sided spike leaning away."""
    for k in range(n):
        a = rng.uniform(0, math.tau)
        bx, by = x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05)
        hh = h * rng.uniform(0.55, 1.15)
        lean = hh * rng.uniform(0.15, 0.45)
        tip = (bx + lean * math.cos(a), by + lean * math.sin(a), z + hh)
        base = [(bx + 0.02 * math.cos(a + t), by + 0.02 * math.sin(a + t), z) for t in (0, 2.1, 4.2)]
        m = w.mark()
        vs = [w.bm.verts.new(p) for p in base] + [w.bm.verts.new(tip)]
        for f in ((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)):
            w.bm.faces.new([vs[i] for i in f])
        w.paint(w.since(m)[1], mat if k % 3 else "GrassDark")


def grass(name, spots, seed, h=0.45):
    w = H.shop("Grass", "GrassDark")
    rng = random.Random(seed)
    for x, y, z in spots:
        tuft(w, x, y, z, rng, h)
    return H.piece(w, name)


def blade_loose():
    """The other main rotor blade, snapped at both ends, lying on the ground (a static node)."""
    L = 3.4
    w = H.shop("Black", "Paint")
    ca, cb = 0.215, 0.20
    pts = [(-L / 2 + 0.03, -ca), (-L / 2 + 0.22, -0.12), (-L / 2 - 0.06, -0.05), (-L / 2 + 0.14, 0.04), (-L / 2 - 0.05, 0.11),
           (-L / 2 + 0.10, ca), (L / 2 - 0.3, cb * 0.85), (L / 2 - 0.3, -cb * 0.85), (L / 2 - 0.4, -cb)]
    S.prism_on(w, "Black", pts, lambda u, v, d: (u, v, d), -0.02, 0.02)
    S.prism_on(w, "Paint", [(L / 2 - 0.45, -cb), (L / 2, -cb * 0.7), (L / 2, cb * 0.7), (L / 2 - 0.45, cb)],
               lambda u, v, d: (u, v, d), -0.02, 0.02)
    ob = H.piece(w, "BladeBroken")
    M = Matrix.Translation((-1.7, 2.8 - 3.4, 0.0)) @ rot("Z", -59).to_4x4() @ rot("Y", 4).to_4x4()
    ob.matrix_world = M
    bpy.context.view_layer.update()
    ob.matrix_world = Matrix.Translation((0, 0, -low([ob]))) @ ob.matrix_world
    return ob


# ==== the wreck ======================================================================================================
def wreck():
    rng = random.Random(7)
    P = {o.name.removeprefix(H.PREFIX): o for o, _ in H.PIECES if alive(o)}
    for n in [n for n in P if n.startswith(("Glass_Windscreen", "Glass_Chin", "Glass_Pilot", "Glass_Panel"))]:     # nose glass smashed
        V.remove(P.pop(n))
    prune()
    for ob in P.values():
        bake(ob)

    open_hump(P["Hump"])
    P["Engine"] = engine()
    ragged(P["BoomFwd"], H.CUT_Y, rng, -0.20, 0.10)
    ragged(P["BoomAft"], H.CUT_Y, rng, -0.08, 0.22)
    for v in P["Body"].data.vertices:                                                                 # the nose crumpled
        if v.co.y > 5.5:
            v.co += Vector((rng.uniform(-0.05, 0.05), -rng.uniform(0.0, 0.14), rng.uniform(-0.05, 0.03)))
    paint(P["Hump"], "Soot", lambda c, n: n.z > 0.2)
    paint(P["Body"], "Soot", lambda c, n: (c.z > 2.4 and 0.0 < c.y < 2.4 and n.z > 0.4) or (c.y > 5.1 and c.z > 1.9 and n.z > 0.3))
    paint(P["BoomFwd"], "Soot", lambda c, n: c.y < -0.3)
    paint(P["BoomAft"], "Soot", lambda c, n: c.y < -0.45 and c.y > -0.9)
    P["Searchlight"].data.transform(about(rot("X", 38), (0, 5.78, 0.74)))                           # hanging askew

    # right skid bent up and out, with a kink; left skid crushed after the roll
    sr = P["Skid_R"]
    for v in sr.data.vertices:
        if v.co.x > 1.0:
            v.co.y += 0.12 * math.sin(2.2 * v.co.y)
            v.co.z += 0.05 * math.sin(3.1 * v.co.y)
    move(sr, about(rot("Y", -38), (0.35, 0.0, 0.70)))

    # the mast leans over to the left and aft, the head tilts nose up with its stump
    lean = about(rot("Y", -9) @ rot("X", 6), LEAN_PIVOT)
    for n in ("Mast", "RotorHead"):
        move(P[n], lean)
    top = lean @ Vector(H.MAST)
    move(P["RotorHead"], about(rot("X", -30) @ rot("Y", -8), top))

    grass_in = grass("GrassCabin", [(-0.55, 2.7, 0.78), (0.4, 3.0, 0.78), (-0.2, 1.4, 0.78), (0.6, 4.9, 0.78)], 11, 0.38)
    bake(grass_in)
    P["GrassCabin"] = grass_in

    # the tail boom: one node with fin, stabiliser and tail rotor
    tail = [P["BoomAft"], P["Fin"], P["TailRotor"]]
    V.join(tail[0], tail[1:])
    tail[0].name = tail[0].data.name = H.PREFIX + "TailBoom"
    for n in ("Fin", "TailRotor", "BoomAft"):
        P.pop(n)
    P["TailBoom"] = tb = tail[0]
    pivot = (0.0, H.CUT_Y, 1.95)
    V.set_origin(tb, pivot)
    prune()
    H.PIECES.append((tb, V.check_object(tb)))

    front = [o for n, o in P.items() if n != "TailBoom"]
    roll = about(rot("Y", -ROLL), (0.0, 0.0, 0.70))
    for o in front:
        move(o, roll)
    hull_low = min(v.co.z for v in P["Body"].data.vertices)                                          # left skid crushed
    zb = hull_low + 0.30
    sl = P["Skid_L"]
    for v in sl.data.vertices:
        if v.co.z < zb:
            k = (zb - v.co.z)
            v.co.z = zb - k * 0.30
            v.co.x += 0.10 * math.sin(2.0 * v.co.y) * min(1.0, k)
            v.co.y += 0.06 * math.sin(3.7 * v.co.y) * min(1.0, k)
    lift = -min(v.co.z for o in front for v in o.data.vertices)
    for o in front:
        move(o, Matrix.Translation((0, SHIFT_Y, lift)))

    # the tail lies behind: yawed, rolled onto its side, nose end down
    M = Matrix.Translation((0.0, -GAP, 0.0)) @ about(rot("Z", 9) @ rot("Y", -14) @ rot("X", -9), pivot)
    bpy.context.view_layer.update()
    tb.matrix_world = M @ tb.matrix_world
    tb.matrix_world = Matrix.Translation((0, SHIFT_Y, -low([tb]))) @ tb.matrix_world

    bl = blade_loose()
    bl.matrix_world = Matrix.Translation((0, SHIFT_Y, 0)) @ bl.matrix_world

    # grass tufts on the ground (bases at z = 0)
    spots = [(-1.9, 3.7, 0), (1.9, 1.9, 0), (-0.6, -0.4, 0), (2.4, -0.6, 0), (-2.2, -1.2, 0), (-4.2, 0.5, 0), (1.2, -3.6, 0),
             (-0.3, -6.6, 0), (1.8, -7.6, 0), (0.7, 3.9, 0), (-1.8, -3.4, 0)]
    grass("GrassGround", [(x, y, z) for x, y, z in spots], 5, 0.55)
    prune()
    print("WRECK lift %.3f hull low %.3f" % (lift, hull_low))
