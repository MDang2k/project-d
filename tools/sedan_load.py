"""Roof rack and luggage of the loaded sedan (build_sedan.py, variant "loaded"), from its four-view sheet. Static
pieces: the export joins them into the car."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from sedan_trim import built, piece

RAIL_X, RAIL_Y = 0.50, (-0.83, 0.42)
BARS = (0.20, -0.60)                    # cross bars that carry the feet
DECK = 1.573                            # top of the rack: the luggage stands on it
# pinches of a strapped roll: share of the length, share of the radius
ROLL = [(0.0, 0.84), (0.04, 1.0), (0.21, 1.0), (0.25, 0.90), (0.29, 1.0), (0.71, 1.0), (0.75, 0.90), (0.79, 1.0),
        (0.96, 1.0), (1.0, 0.84)]


def roof_under(x, y):
    """Where a rack foot lands: the roof below (x, y), stepping inwards while the ray still passes beside it."""
    dg = bpy.context.evaluated_depsgraph_get()
    while abs(x) > 0.2:
        hit, at, _, _, ob, _ = bpy.context.scene.ray_cast(dg, (x, y, 1.53), (0, 0, -1))
        if hit and at.z > 1.36 and "Door" not in ob.name:
            return Vector((x, y, at.z))
        x -= 0.01 if x > 0 else -0.01
    raise RuntimeError("no roof under the rack at y %.2f" % y)


def rack(B):
    w, name = piece(B, "RoofRack", ("Metal", "Chrome"))
    feet = [roof_under(s * 0.58, y) for y in BARS for s in (-1, 1)]
    for s in (-1, 1):
        w.bar((s * RAIL_X, RAIL_Y[0], DECK - 0.016), (s * RAIL_X, RAIL_Y[1], DECK - 0.016), (0.032, 0.032), "Metal",
              chamfer=0.006)
    for y in (-0.80, -0.20, 0.38):
        w.bar((-RAIL_X, y, DECK - 0.013), (RAIL_X, y, DECK - 0.013), (0.030, 0.022), "Metal", chamfer=0.0)
    for y in BARS:
        w.bar((-0.56, y, DECK - 0.018), (0.56, y, DECK - 0.018), (0.045, 0.032), "Metal", chamfer=0.006)
    for foot in feet:
        s = 1 if foot.x > 0 else -1
        w.bar((s * 0.545, foot.y, DECK - 0.022), foot, (0.036, 0.052), "Metal", chamfer=0.006)
        w.box((foot.x + s * 0.006, foot.y, foot.z + 0.012), (0.050, 0.085, 0.040), "Chrome", chamfer=0.008)
    return built(B, w, name)


def roll(w, x, y0, y1, radius, mat, line, z0=DECK, squash=1.0, sides=12):
    """A strapped bedroll or duffel along y, resting on z0; the rings on its ends read as the rolled cloth."""
    zc, length = z0 + radius * squash, y1 - y0
    vs = list(w.lathe([(t * length, k * radius) for t, k in ROLL], mat, sides, rot=(-90, 0, 0), pos=(x, y0, zc)))
    for t in (0.25, 0.75):
        vs += w.cylinder((x, y0 + t * length, zc), radius * 0.93, 0.030, line, sides=sides, rot=(90, 0, 0))
    for end, s in ((y0, -1), (y1, 1)):
        for k, (share, colour) in enumerate(((0.62, line), (0.42, mat), (0.20, line))):
            vs += w.cylinder((x, end + s * (0.003 + 0.003 * k), zc), radius * share, 0.006, colour, sides=sides,
                             rot=(90, 0, 0))
    for v in set(vs):
        v.co.z = zc + (v.co.z - zc) * squash


def case(w, x, y, z, mat, face=None):
    """Suitcase filling the box x, y, z (each a (low, high) pair); face "+y" or "-x" gets the latches and handle."""
    lo = Vector((x[0], y[0], z[0]))
    size = Vector((x[1], y[1], z[1])) - lo
    mid = lo + size / 2
    seam = z[0] + size.z * 0.68
    w.box(mid, size, mat, chamfer=0.022)
    w.box((mid.x, mid.y, seam), (size.x + 0.008, size.y + 0.008, 0.014), "Strap", chamfer=0.022)
    for cx in (x[0] + 0.022, x[1] - 0.022):
        for cy in (y[0] + 0.022, y[1] - 0.022):
            for cz in (z[0] + 0.024, z[1] - 0.022):
                w.box((cx, cy, cz), (0.050, 0.050, 0.048), "Cap")
    if not face:
        return
    if face == "+y":
        along, out, front, width = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((mid.x, y[1], seam)), size.x
        latch = (0.036, 0.016, 0.060)
    else:
        along, out, front, width = Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((x[0], mid.y, seam)), size.y
        latch = (0.016, 0.036, 0.060)
    for s in (-1, 1):
        w.box(front + along * s * width * 0.30 + out * 0.006, latch, "Chrome", chamfer=0.005)
    grip = [front + along * a + out * b + Vector((0, 0, c)) for a, b, c in
            ((-0.07, 0.0, -0.035), (-0.055, 0.035, -0.055), (0.055, 0.035, -0.055), (0.07, 0.0, -0.035))]
    w.tube(grip, 0.011, "Strap", sides=5)


def drape(tree, a, b, steps=28):
    """A rope from a to b (plan view straight) pulled tight over whatever lies under it."""
    pts = [(0.0, a.z)]
    for i in range(1, steps):
        p = a.lerp(b, i / steps)
        at = tree.ray_cast((p.x, p.y, 3.0), (0, 0, -1))[0]
        if at:
            pts.append((i / steps, at.z + 0.012))
    pts.append((1.0, b.z))
    hull = []
    for p in pts:                                                  # upper hull in (share of the way, height)
        while len(hull) > 1 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                 >= (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])):
            hull.pop()
        hull.append(p)
    return [Vector((a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, z)) for t, z in hull]


def luggage(B):
    w, name = piece(B, "Luggage", ("CaseTan", "CaseBrown", "CaseBlue", "Roll", "RollLine", "Duffel", "Strap", "Cap",
                                   "Chrome"))
    roll(w, 0.315, -0.83, 0.41, 0.162, "Roll", "RollLine")                              # bedroll, right side
    case(w, (-0.38, 0.12), (0.165, 0.345), (DECK, DECK + 0.355), "CaseTan", "+y")       # two upright cases in front
    case(w, (-0.38, 0.12), (-0.035, 0.150), (DECK, DECK + 0.378), "CaseBrown")
    roll(w, -0.250, -0.80, -0.065, 0.152, "Duffel", "Strap", squash=0.66, sides=10)     # duffel, left side
    case(w, (-0.090, 0.135), (-0.74, -0.095), (DECK, DECK + 0.200), "CaseBrown")        # flat case beside it
    case(w, (-0.31, 0.135), (-0.74, -0.095), (DECK + 0.201, DECK + 0.380), "CaseBlue", "-x")
    w.bm.normal_update()
    tree = BVHTree.FromBMesh(w.bm)
    for start in (1, -1):                                          # two zigzag ropes, crossing
        zig = [Vector((start * s * RAIL_X, y, DECK - 0.016)) for s, y in ((1, 0.20), (-1, -0.20), (1, -0.60))]
        for a, b in zip(zig, zig[1:]):
            w.tube(drape(tree, a, b), 0.011, "Strap", sides=5)
    for y in (0.20, -0.60):                                        # and two straight across
        w.tube(drape(tree, Vector((-RAIL_X, y, DECK - 0.016)), Vector((RAIL_X, y, DECK - 0.016))), 0.011, "Strap", sides=5)
    return built(B, w, name)


def build(B):
    return [rack(B), luggage(B)]
