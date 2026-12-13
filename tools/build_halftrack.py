"""Open-topped half-track carrier (vehicle_halftrack_a), built from the designer's four-view sheet: faceted armour hull
with an open crew compartment, rear double doors, engine hatches over a modelled engine, shielded machine gun, stowage
bins, steering front wheels and tracks with interleaved road wheels, each moving part with its own pivot.

Run from the repo root:   blender -b --factory-startup -P tools/build_halftrack.py [-- <stage> [old]]
Writes the work .blend and review renders to .superpowers/vehicle-work/halftrack/ (not committed). Stage 8 also writes
the game files (sedan_export.py). Variant old is the long-abandoned one (halftrack_old.py: textures only, exported as
vehicle_halftrack_old; work files in halftrack_old/).

Shares the shape helpers and track links of build_apc.py, pointed at this vehicle's prefix, colours and track size.
Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apc as A  # noqa: E402  (shape helpers; puts vehicle_lib on the path)
import halftrack_old  # noqa: E402
import tyre_tread  # noqa: E402

base, V, S = A.base, A.V, A.S
ngon, ring, prism, rect = A.ngon, A.ring, A.prism, A.base_rect
along_x, along_z = A.along_x, A.along_z
shop, built = A.shop, A.built

STAGE = A.STAGE
OLD = A.VARIANT == "old"
OUT = os.path.join(A.ROOT, ".superpowers", "vehicle-work", "halftrack_old" if OLD else "halftrack")
PREFIX, COLLECTION = "HT_", "Vehicle Half Track"
PX = 116.0                                   # sheet pixels per metre (about 5.8 m long, 2.25 m wide)
CELLS = {"Paint": (2, 2), "Inner": (2, 1), "Rubber": (15, 0), "Track": (5, 1), "Pad": (5, 0), "Metal": (6, 0),
         "Gun": (5, 1), "Engine": (6, 1), "Seat": (13, 1), "Red": (12, 0), "Lens": (10, 2), "Black": (15, 1),
         "Wood": (4, 0), "Under": (2, 0)}
if OLD:
    CELLS.update(halftrack_old.CELLS)
A.PREFIX, A.COLLECTION, A.CELLS, A.OUT = PREFIX, COLLECTION, CELLS, OUT
A.ME = types.SimpleNamespace(PREFIX=PREFIX, COLLECTION=COLLECTION)
A.TRACK_W, A.PITCH = 0.34, 0.14
PIECES = A.PIECES
base.VARIANT = "burnt"                      # review renders show textures (the tyres have one)

TRACK_X = 0.89
ROAD_R, ROAD_Z = 0.295, 0.365
ROAD_Y = (0.37, -0.02, -0.40, -0.76, -1.135, -1.51)       # inner and outer wheels alternate, overlapping
SPROCKET = (0.97, 0.535)                    # (y, z)
IDLER = (-1.98, 0.485)
WHEEL_R, WHEEL_X, WHEEL_Y = 0.46, 0.91, 2.25
DRIVER = (-0.37, -0.22)
SHIELD, GUN_Z = (0.0, 0.27), 2.25

# hull cross-sections, tail to nose: (x, y, z) of the belly corner, the lower side, the belt line and the top corner
HULL = (((0.50, -2.35, 0.40), (0.55, -2.48, 0.62), (0.69, -2.90, 1.455), (0.72, -2.50, 1.98)),
        ((0.52, -2.22, 0.42), (0.66, -2.28, 0.80), (1.02, -2.52, 1.455), (0.74, -2.43, 1.98)),
        ((0.54, 0.85, 0.45), (0.66, 0.85, 0.92), (1.02, 0.85, 1.455), (0.75, 0.55, 1.98)),
        ((0.54, 0.92, 0.45), (0.66, 0.92, 0.92), (0.98, 0.92, 1.44), (0.78, 0.73, 1.67)),
        ((0.50, 1.50, 0.47), (0.60, 1.50, 0.88), (0.85, 1.50, 1.34), (0.66, 1.50, 1.54)),
        ((0.47, 2.12, 0.50), (0.54, 2.12, 0.84), (0.70, 2.12, 1.20), (0.52, 2.12, 1.44)),
        ((0.44, 2.64, 0.44), (0.49, 2.78, 0.64), (0.59, 2.72, 1.03), (0.40, 2.55, 1.37)))
# fender and track guard, one bent plate per side [(y, z)] nose to tail
GUARD = ((2.66, 0.97), (2.52, 1.11), (1.92, 1.11), (1.72, 0.72), (1.40, 0.72), (1.23, 1.09), (1.08, 1.09),
         (0.02, 0.995), (-2.31, 0.995), (-2.50, 0.74))
BINS = ((0.0, -0.77), (-0.81, -1.43), (-1.47, -2.09))

MOVING = ("Door_RL", "Door_RR", "EngineHatch_L", "EngineHatch_R", "Visor_L", "Visor_R", "Shield", "MG", "SteeringWheel",
          "Wheel_FL", "Wheel_FR", "Track_L", "Track_R", "Sprocket_L", "Sprocket_R", "Idler_L", "Idler_R",
          *(f"Road_{s}{i}" for s in "LR" for i in range(1, 7)), *(f"Bin_{s}{i}" for s in "LR" for i in range(1, 4)))
PARENTS = {"MG": "Shield"}


# ---- surfaces (outline coordinates -> 3D, d = outwards) -------------------------------------------------------------
def front(x, z, d):                          # the crew compartment's front face, outline in (x, z)
    return (x, 0.55 + (1.98 - z) * 0.581 + 0.864 * d, z + 0.503 * d)


def side(s):                                 # the upper side plate of the crew compartment, outline in (y, z)
    return lambda y, z, d: (s * (1.02 - (z - 1.455) * 0.52 + 0.889 * d), y, z + 0.457 * d)


def solid(mat, outline, to3d, d0, d1, *more):
    w = shop(mat, *more)
    prism(w, mat, outline, to3d, d0, d1)
    return w


# ---- hull -----------------------------------------------------------------------------------------------------------
def loft(w, stations):
    """Closed hull through cross-sections whose points have their own y (leaning front and rear plates); each station
    is the +X half, mirrored. The two ends are closed band by band, so their folds stay where the sheet has them."""
    rings = []
    for half in stations:
        right = [w.bm.verts.new(p) for p in half]
        left = [w.bm.verts.new((-x, y, z)) for x, y, z in half]
        rings.append(right + left[::-1])
    m = w.mark()
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            w.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for r in (rings[0], rings[-1]):
        for i in range(n // 2 - 1):
            w.bm.faces.new((r[i], r[i + 1], r[n - 2 - i], r[n - 1 - i]))
    bmesh.ops.recalc_face_normals(w.bm, faces=w.bm.faces[:])


def hull():
    w = shop("Paint", "Inner")
    loft(w, HULL)
    body, _ = w.build(PREFIX + "Body", COLLECTION)
    m = body.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset, m.material_offset = 0.035, -1.0, True, 1
    V.apply_modifiers(body)
    cut = S.Cutters(A.ME)

    for s, name in ((-1, "L"), (1, "R")):                                    # rear double doors, from the shell
        x = sorted((s * 0.008, s * 0.52))
        door = V.opening_panel(body, cut.box(x, (-3.2, -2.2), (0.66, 1.88)), PREFIX + "Door_R" + name,
                               (s * 0.52, -2.72, 1.25), COLLECTION)
        h = shop("Paint", "Metal")
        for y, z in ((-2.585, 1.74), (-2.67, 0.95)):                         # hinges
            h.box((s * 0.52, y, z), (0.13, 0.05, 0.10), "Paint", chamfer=0.012)
        if s > 0:
            h.tube([(0.07, -2.83, 1.30), (0.07, -2.93, 1.31), (0.19, -2.93, 1.31)], 0.018, "Metal", sides=6)
        V.join(door, [h.build(PREFIX + "Door_Add", COLLECTION)[0]])
        PIECES.append((door, V.check_object(door)))
        # engine hatches on the hood, hinged at the sides
        x = sorted((s * 0.006, s * 0.46))
        lid = V.opening_panel(body, cut.box(x, (1.20, 2.03), (1.32, 1.80)), PREFIX + "EngineHatch_" + name,
                              (s * 0.47, 1.60, 1.56), COLLECTION)
        h = shop("Metal")
        for y in (1.32, 1.90):
            h.box((s * 0.44, y, 1.668 - (y - 0.73) * 0.166), (0.11, 0.07, 0.025), "Metal")
        V.join(lid, [h.build(PREFIX + "Hatch_Add", COLLECTION)[0]])
        PIECES.append((lid, V.check_object(lid)))

    V.boolean(body, cut.box((-0.53, 0.53), (-3.2, -2.2), (0.65, 1.89)), "DIFFERENCE")
    V.boolean(body, cut.box((-0.47, 0.47), (1.19, 2.04), (1.32, 1.80)), "DIFFERENCE")
    opening = [(-0.56, 0.22), (0.56, 0.22), (0.66, 0.10), (0.66, -2.18), (0.54, -2.34), (-0.54, -2.34),
               (-0.66, -2.18), (-0.66, 0.10)]
    V.boolean(body, cut.prism(opening, along_z, 1.80, 2.20), "DIFFERENCE")
    for s in (-1, 1):
        V.boolean(body, cut.prism(rect(*sorted((s * 0.25, s * 0.57)), 1.775, 1.83), front, -0.12, 0.08), "DIFFERENCE")
        for outline in (rect(0.25, 0.46, 1.765, 1.81), rect(-0.14, -0.04, 1.78, 1.815)):
            V.boolean(body, cut.prism(outline, side(s), -0.12, 0.08), "DIFFERENCE")
    A.repaint_cuts(body)
    V.dissolve_extra(body)
    PIECES.append((body, V.check_object(body)))


# ---- exterior fittings ----------------------------------------------------------------------------------------------
def guards(t, s):
    """Fender over the front wheel, step, and the long guard over the track: one bent plate with a rolled outer edge."""
    def bent(points, drop, x0, x1):
        outline = [*points, *((y, z - drop) for y, z in points[::-1])]
        prism(t, "Paint", outline, along_x, *sorted((s * x0, s * x1)))
    bent(GUARD, 0.045, 0.62, 1.125)
    bent(GUARD[:3], 0.045, 0.54, 0.627)                            # the front fender reaches in to the narrow nose
    bent(GUARD, 0.085, 1.10, 1.132)


def fittings():
    t = shop("Paint", "Metal", "Black", "Red", "Lens", "Wood", "Under")
    for s in (-1, 1):
        guards(t, s)
        # armoured air intakes on the hood sides
        prism(t, "Paint", [(2.04, 1.20), (2.04, 1.44), (1.93, 1.51), (1.22, 1.58), (1.22, 1.26)], along_x,
              *sorted((s * 0.56, s * 0.93)))
        # headlamps on the fenders
        t.cylinder((s * 0.70, 2.60, 1.24), 0.115, 0.15, "Paint", sides=10, rot=(90, 0, 0))
        t.cylinder((s * 0.70, 2.68, 1.24), 0.090, 0.025, "Lens", sides=10, rot=(90, 0, 0))
        t.bar((s * 0.70, 2.56, 1.06), (s * 0.70, 2.58, 1.16), (0.05, 0.06), "Paint", chamfer=0.0)
        # visor frames and side ports
        S.band(t, "Paint", rect(*sorted((s * 0.17, s * 0.65)), 1.70, 1.91, 0.03),
               rect(*sorted((s * 0.21, s * 0.61)), 1.725, 1.885, 0.02), front, -0.004, 0.012)
        S.band(t, "Paint", rect(0.19, 0.52, 1.73, 1.89, 0.04), rect(0.24, 0.47, 1.76, 1.815, 0.012), side(s), -0.004, 0.035)
        # tail lamps on the rear flaps
        t.box((s * 0.98, -2.43, 0.91), (0.17, 0.06, 0.08), "Paint", chamfer=0.012)
        t.box((s * 0.95, -2.462, 0.91), (0.07, 0.012, 0.05), "Red")
        t.box((s * 1.02, -2.462, 0.91), (0.045, 0.012, 0.05), "Lens")
        # towing hooks at the nose
        t.tube([(s * 0.47, 2.70, 0.80), (s * 0.47, 2.86, 0.80), (s * 0.47, 2.90, 0.72), (s * 0.47, 2.83, 0.69)],
               0.028, "Metal", sides=6)
        # shovel and pick along the track guard, and a bar on the front fender
        t.tube([(s * 1.02, 1.00, 1.115), (s * 1.02, 0.16, 1.045)], 0.022, "Wood", sides=6)
        t.box((s * 1.02, 1.07, 1.12), (0.09, 0.16, 0.05), "Metal", chamfer=0.01)
        t.box((s * 1.02, 0.12, 1.045), (0.055, 0.08, 0.05), "Metal")
        for y in (0.70, 0.35):
            t.box((s * 1.02, y, 1.03 + (y - 0.35) * 0.085), (0.075, 0.035, 0.07), "Paint")
        t.tube([(s * 0.99, 2.34, 1.15), (s * 0.99, 1.95, 1.15)], 0.020, "Wood", sides=6)
        t.box((s * 0.99, 2.36, 1.15), (0.07, 0.07, 0.06), "Metal")
    # mirror (driver's side), width indicator and blackout lamp
    t.tube([(-1.04, 2.40, 1.11), (-1.10, 2.38, 1.46)], 0.016, "Metal", sides=4)
    t.cylinder((-1.11, 2.38, 1.50), 0.065, 0.025, "Paint", sides=10, rot=(90, 0, 0))
    t.tube([(1.04, 2.42, 1.11), (1.11, 2.40, 1.47)], 0.012, "Metal", sides=4)
    t.box((1.112, 2.40, 1.48), (0.035, 0.035, 0.035), "Metal")
    t.cylinder((-0.92, 2.55, 1.13), 0.065, 0.05, "Paint", sides=8)
    t.cylinder((-0.92, 2.55, 1.17), 0.045, 0.035, "Paint", sides=8)
    # hood cap, front plug, and the curved rail ahead of the opening
    t.cylinder((0.0, 2.27, 1.425), 0.09, 0.03, "Paint", sides=10)
    t.cylinder((0.0, 2.775, 0.92), 0.05, 0.05, "Paint", sides=8, rot=(80, 0, 0))
    rail = [(-0.64, 0.24, 2.02), (-0.38, 0.40, 2.025), (0.0, 0.47, 2.025), (0.38, 0.40, 2.025), (0.64, 0.24, 2.02)]
    t.tube(rail, 0.02, "Paint", sides=4)
    for x, y, _ in (rail[0], rail[2], rail[4]):
        t.box((x, y, 1.995), (0.05, 0.05, 0.05), "Paint")
    # gun pintle and the rear machine gun post
    t.cylinder((SHIELD[0], SHIELD[1], 2.00), 0.075, 0.06, "Paint", sides=10)
    t.cylinder((0.0, -2.40, 2.11), 0.032, 0.28, "Paint", sides=8)
    t.tube([(0.0, -2.40, 2.22), (0.0, -1.98, 2.32)], 0.018, "Paint", sides=6)
    t.tube([(0.0, -2.40, 2.12), (0.0, -2.10, 2.27)], 0.014, "Paint", sides=4)
    t.cylinder((0.0, -1.98, 2.33), 0.028, 0.07, "Metal", sides=6)
    # exhaust muffler in the step, driver's side
    t.cylinder((-0.78, 1.56, 0.68), 0.12, 0.42, "Under", sides=10)
    t.cylinder((-0.78, 1.56, 0.96), 0.035, 0.18, "Under", sides=6)
    t.cylinder((-0.78, 1.56, 0.68), 0.128, 0.045, "Paint", sides=10)
    t.tube([(-0.78, 1.56, 0.48), (-0.70, 1.52, 0.38), (-0.30, 1.45, 0.37)], 0.035, "Under", sides=6)
    # towing coupling
    t.box((0.0, -2.60, 0.66), (0.24, 0.20, 0.14), "Paint", chamfer=0.025)
    t.cylinder((0.0, -2.74, 0.66), 0.035, 0.20, "Metal", sides=8)
    t.box((0.0, -2.74, 0.66), (0.11, 0.08, 0.05), "Metal")
    built(t, "Trim")


def bins():
    """Stowage bins on the track guards: a tray against the hull and a lid hinged along its top."""
    for s, letter in ((-1, "L"), (1, "R")):
        for i, (y0, y1) in enumerate(BINS, 1):
            w = shop("Paint", "Inner")
            end = [(s * 0.76, 1.02), (s * 1.115, 1.02), (s * 1.115, 1.36), (s * 0.96, 1.36)]
            for y in (y0, y1 + 0.025):
                prism(w, "Paint", end, lambda x, z, d: (x, d, z), y - 0.025, y)
            prism(w, "Paint", [(s * 0.95, 1.335), (s * 1.115, 1.335), (s * 1.115, 1.36), (s * 0.95, 1.36)],
                  lambda x, z, d: (x, d, z), y1 + 0.02, y0 - 0.02)
            prism(w, "Inner", [(s * 0.75, 1.02), (s * 1.115, 1.02), (s * 1.115, 1.045), (s * 0.75, 1.045)],
                  lambda x, z, d: (x, d, z), y1 + 0.02, y0 - 0.02)
            built(w, f"BinBox_{letter}{i}")
            lid = shop("Paint", "Metal")
            lid.box((s * 1.128, (y0 + y1) / 2, 1.19), (0.022, y0 - y1 - 0.012, 0.345), "Paint", chamfer=0.006)
            for y in (y0 - 0.09, y1 + 0.09):                       # latches over the hinge
                lid.box((s * 1.143, y, 1.325), (0.018, 0.04, 0.09), "Metal")
            if i == 1:
                lid.tube([(s * 1.15, y0 - 0.08, 1.09), (s * 1.15, y1 + 0.08, 1.09)], 0.012, "Paint", sides=4)
            built(lid, f"Bin_{letter}{i}", (s * 1.12, (y0 + y1) / 2, 1.36))


def visors():
    for s, name in ((-1, "L"), (1, "R")):
        w = shop("Paint", "Metal")
        S.band(w, "Paint", rect(*sorted((s * 0.22, s * 0.60)), 1.735, 1.875, 0.02),
               rect(*sorted((s * 0.26, s * 0.56)), 1.778, 1.828, 0.008),
               front, 0.008, 0.048)
        for x in (s * 0.25, s * 0.57):
            prism(w, "Metal", rect(x - 0.025, x + 0.025, 1.845, 1.878), front, 0.046, 0.066)
        built(w, "Visor_" + name, front(s * 0.41, 1.88, 0.03))


def gun():
    cx, cy = SHIELD
    sh = shop("Paint", "Metal")
    for s in (-1, 1):                                              # two plates in a shallow vee, the gun between them
        inner_low, outer_low = (s * 0.05, cy + 0.05, 2.04), (s * 0.41, cy - 0.12, 2.04)
        inner_high, outer_high = (s * 0.05, cy - 0.12, 2.44), (s * 0.34, cy - 0.27, 2.39)
        corners = [Vector(p) for p in (inner_low, outer_low, outer_high, inner_high)]
        normal = (corners[1] - corners[0]).cross(corners[3] - corners[0]).normalized() * 0.026
        if normal.y < 0:
            normal = -normal
        m = sh.mark()
        a = [sh.bm.verts.new(p) for p in corners]
        b = [sh.bm.verts.new(p + normal) for p in corners]
        for i in range(4):
            sh.bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
        sh.bm.faces.new(a[::-1])
        sh.bm.faces.new(b)
        _, fs = sh.since(m)
        bmesh.ops.recalc_face_normals(sh.bm, faces=list(fs))
        sh.paint(fs, "Paint")
        sh.tube([(s * 0.03, cy, 2.07), (s * 0.12, cy - 0.01, 2.10)], 0.018, "Metal", sides=4)
    sh.cylinder((cx, cy, 2.14), 0.028, 0.21, "Metal", sides=8)
    sh.box((cx, cy, 2.195), (0.07, 0.07, 0.03), "Metal")
    built(sh, "Shield", (cx, cy, 2.02))

    g = shop("Gun", "Metal", "Wood")
    z = GUN_Z
    g.cylinder((0, cy + 0.36, z), 0.026, 0.52, "Gun", sides=8, rot=(90, 0, 0))                  # barrel jacket
    g.cylinder((0, cy + 0.65, z), 0.016, 0.09, "Gun", sides=6, rot=(90, 0, 0))
    g.box((0, cy + 0.57, z + 0.035), (0.012, 0.018, 0.05), "Gun")                              # front sight
    g.box((0, cy - 0.06, z), (0.062, 0.34, 0.095), "Gun", chamfer=0.012)                        # receiver
    g.box((0, cy - 0.02, z + 0.058), (0.022, 0.16, 0.022), "Metal")
    g.cylinder((0, cy - 0.01, z - 0.05), 0.022, 0.07, "Metal", sides=6)                         # pintle
    g.box((0, cy - 0.18, z - 0.085), (0.035, 0.05, 0.10), "Wood", rot=(-20, 0, 0))              # grip
    prism(g, "Wood", [(cy - 0.23, z + 0.045), (cy - 0.44, z + 0.035), (cy - 0.56, z + 0.01), (cy - 0.55, z - 0.085),
                      (cy - 0.40, z - 0.035), (cy - 0.23, z - 0.045)], along_x, -0.024, 0.024)   # stock
    built(g, "MG", (0, cy, z - 0.05), parent="Shield")


# ---- running gear ---------------------------------------------------------------------------------------------------
def track_path():
    """Closed centre line of a track: round the end wheels, flat on the ground, sagging on top."""
    pts = []
    for (y, z), r in (((ROAD_Y[0], ROAD_Z), 0.33), ((ROAD_Y[-1], ROAD_Z), 0.33), (SPROCKET, 0.30), (IDLER, 0.285)):
        pts += ngon(y, z, r, 48)
    outline = A.hull_2d(pts)
    path = []
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        path.append(a)
        if math.dist(a, b) > 1.5 and (a[1] + b[1]) / 2 > 0.5:
            for k in range(1, 12):
                t = k / 12
                path.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 0.075 * math.sin(math.pi * t)))
    return A.resample(path)


def road_wheel(s, name, y, outer):
    """A pair of discs with the guide horns running between them; the outer pairs overlap the inner ones."""
    w = shop("Rubber", "Paint", "Metal", "Black", "Under")
    turn = (0, 90 * s, 0)                                          # lathe axis pointing out of the vehicle
    off = 0.115 if outer else 0.055
    for sign in (-1, 1):
        x = s * (TRACK_X + sign * off)
        w.cylinder((x, y, ROAD_Z), ROAD_R, 0.044, "Rubber", sides=12, rot=turn)
        if sign < 0:
            w.cylinder((x, y, ROAD_Z), 0.23, 0.054, "Under", sides=10, rot=turn)
            continue
        w.lathe([(-0.01, 0.245), (0.03, 0.235), (0.03, 0.07), (0.045, 0.0)], "Paint", sides=12, rot=turn, pos=(x, y, ROAD_Z))
        for k in range(8):                                         # lightening holes
            a = 2 * math.pi * k / 8
            w.cylinder((x + s * 0.031, y + 0.15 * math.cos(a), ROAD_Z + 0.15 * math.sin(a)), 0.035, 0.005, "Black",
                       sides=5, rot=turn)
    w.cylinder((s * TRACK_X, y, ROAD_Z), 0.058, off * 2, "Metal", sides=8, rot=turn)
    built(w, name, (s * TRACK_X, y, ROAD_Z))


def spoked(s, name, centre, outline, inner_r, spokes):
    """Sprocket or idler: two plates (the guide horns run between them), spokes and a hub."""
    y, z = centre
    w = shop("Paint", "Metal")
    inner = ngon(0, 0, inner_r, len(outline))

    def to3d(u, v, d):
        return (d, y + u, z + v)
    for off in (-0.05, 0.05):
        x = s * (TRACK_X + off)
        S.band(w, "Paint", outline, inner, to3d, x - 0.016, x + 0.016)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            w.bar((x, y + 0.05 * math.cos(a), z + 0.05 * math.sin(a)),
                  (x, y + (inner_r + 0.012) * math.cos(a), z + (inner_r + 0.012) * math.sin(a)), (0.028, 0.036), "Paint",
                  chamfer=0.0)
    w.cylinder((s * TRACK_X, y, z), 0.07, 0.15, "Paint", sides=8, rot=(0, 90, 0))
    w.cylinder((s * (TRACK_X + 0.085), y, z), 0.045, 0.03, "Metal", sides=6, rot=(0, 90, 0))
    built(w, name, (s * TRACK_X, y, z))


def front_wheel(s, name):
    tyre = ((-0.11, 0.29), (-0.13, 0.36), (-0.12, 0.425), (-0.08, WHEEL_R), (0.08, WHEEL_R), (0.12, 0.425), (0.13, 0.36),
            (0.04, 0.28))
    w = shop("Rubber", "Paint", "Metal")
    turn = (0, 90 * s, 0)
    pos = (s * WHEEL_X, WHEEL_Y, WHEEL_R)
    w.lathe(list(tyre), "Rubber", sides=16, rot=turn, pos=pos)
    w.lathe([(0.03, 0.29), (0.12, 0.28), (0.09, 0.245), (0.06, 0.17), (0.11, 0.135), (0.11, 0.07), (0.15, 0.06),
             (0.155, 0.0)], "Paint", sides=14, rot=turn, pos=pos)
    for k in range(6):
        a = 2 * math.pi * k / 6
        w.cylinder((s * (WHEEL_X + 0.115), WHEEL_Y + 0.10 * math.sin(a), WHEEL_R + 0.10 * math.cos(a)), 0.016, 0.03,
                   "Metal", sides=5, rot=turn)
    ob = built(w, name, pos)
    ob.data.transform(Matrix.Rotation(math.pi / 16, 4, "X"))      # a corner of the section at the bottom, on the ground
    tyre_tread.wrap(ob, s, tyre, (0.0, 0.10, 0.22, 0.32, 0.68, 0.78, 0.90, 1.0), 16, OUT)


def running_gear():
    teeth = []
    for k in range(11):                                            # sprocket outline: flat teeth
        for da, r in ((0.0, 0.238), (0.30, 0.272), (0.62, 0.272)):
            a = 2 * math.pi * (k + da) / 11
            teeth.append((r * math.cos(a), r * math.sin(a)))
    c = shop("Under", "Metal", "Black")
    for s, letter in ((-1, "L"), (1, "R")):
        w = shop("Track", "Pad")
        A.links(w, s * TRACK_X, *track_path())
        built(w, "Track_" + letter, (s * TRACK_X, 0.0, 0.5))
        for i, y in enumerate(ROAD_Y, 1):
            road_wheel(s, f"Road_{letter}{i}", y, outer=i % 2 == 0)
            c.cylinder((s * 0.63, y + 0.22, 0.52), 0.055, 0.10, "Under", sides=8, rot=(0, 90, 0))      # torsion boss
            c.bar((s * 0.66, y + 0.22, 0.52), (s * 0.66, y, ROAD_Z), (0.05, 0.07), "Metal", chamfer=0.0)
            c.cylinder((s * 0.74, y, ROAD_Z), 0.036, 0.20, "Metal", sides=6, rot=(0, 90, 0))
        for y, z in (SPROCKET, IDLER):
            c.cylinder((s * 0.70, y, z), 0.085, 0.22, "Under", sides=8, rot=(0, 90, 0))
        spoked(s, "Sprocket_" + letter, SPROCKET, teeth, 0.19, 6)
        spoked(s, "Idler_" + letter, IDLER, ngon(0, 0, 0.25, 12), 0.19, 6)
        front_wheel(s, "Wheel_F" + letter)
        # front suspension: leaf spring, shackles and stub axle
        for k, long in enumerate((0.78, 0.60, 0.42)):
            c.box((s * 0.53, WHEEL_Y, 0.44 - k * 0.028), (0.09, long, 0.026), "Black")
        for dy in (-0.37, 0.37):
            c.bar((s * 0.53, WHEEL_Y + dy, 0.44), (s * 0.45, WHEEL_Y + dy, 0.55), (0.04, 0.05), "Metal", chamfer=0.0)
        c.box((s * 0.74, WHEEL_Y, 0.42), (0.09, 0.14, 0.17), "Under", chamfer=0.025)
        c.cylinder((s * 0.82, WHEEL_Y, WHEEL_R), 0.055, 0.13, "Metal", sides=8, rot=(0, 90, 0))
        # frame rails under the belly
        c.box((s * 0.30, 0.05, 0.37), (0.10, 4.20, 0.09), "Under")
    c.cylinder((0, WHEEL_Y, 0.37), 0.045, 1.46, "Under", sides=8, rot=(0, 90, 0))                       # front axle
    c.cylinder((0, WHEEL_Y, 0.37), 0.11, 0.16, "Under", sides=8, rot=(0, 90, 0))
    c.box((0, SPROCKET[0], 0.40), (0.78, 0.34, 0.20), "Under", chamfer=0.05)                            # final drive
    c.cylinder((0, 1.60, 0.36), 0.035, 1.20, "Black", sides=6, rot=(90, 0, 0))                          # drive shaft
    for y in (0.20, -1.00, -2.05):
        c.box((0, y, 0.37), (0.70, 0.07, 0.07), "Under")
    built(c, "Suspension")


# ---- interior -------------------------------------------------------------------------------------------------------
def interior():
    p = shop("Inner", "Metal", "Black", "Paint", "Red")
    p.box((0, -0.69, 0.62), (1.00, 3.08, 0.02), "Inner")                                                # floor
    prism(p, "Inner", [(-0.48, 0.50), (0.48, 0.50), (0.58, 0.92), (0.88, 1.43), (0.70, 1.60), (-0.70, 1.60),
                       (-0.88, 1.43), (-0.58, 0.92)], lambda x, z, d: (x, d, z), 0.875, 0.90)           # firewall
    p.box((-0.37, 0.855, 1.40), (0.52, 0.06, 0.22), "Black", rot=(-20, 0, 0))                           # instruments
    p.box((0.34, 0.80, 1.38), (0.36, 0.16, 0.20), "Paint", chamfer=0.015)                               # radio
    p.tube([(-0.37, 0.86, 0.80), (-0.37, 0.16, 1.28)], 0.030, "Metal", sides=6)                         # column
    for x in (-0.50, -0.37, -0.24):
        p.box((x, 0.72, 0.74), (0.08, 0.14, 0.03), "Metal", rot=(40, 0, 0))                             # pedals
    p.tube([(-0.05, 0.15, 0.63), (-0.05, 0.22, 1.12)], 0.017, "Metal")                                  # gear levers
    p.tube([(0.07, 0.10, 0.63), (0.07, 0.14, 1.00)], 0.015, "Metal")
    p.box((0, 0.30, 0.78), (0.22, 0.70, 0.30), "Inner", chamfer=0.04)                                   # gearbox cover
    for s in (-1, 1):
        p.box((s * 0.40, -2.18, 0.77), (0.24, 0.20, 0.26), "Paint", chamfer=0.012)                      # ammunition boxes
    p.cylinder((0.58, 0.55, 0.92), 0.07, 0.40, "Red", sides=8)
    built(p, "Interior")

    s = shop("Seat", "Metal", "Paint")
    for x in (-0.37, 0.37):                                                                             # crew seats
        s.box((x, -0.28, 0.765), (0.20, 0.22, 0.26), "Metal")
        s.box((x, -0.27, 0.935), (0.40, 0.40, 0.09), "Seat", chamfer=0.025)
        s.box((x, -0.50, 1.23), (0.38, 0.09, 0.50), "Seat", chamfer=0.02, rot=(8, 0, 0))
    for x in (-1, 1):                                                                                   # benches
        s.box((x * 0.46, -1.37, 0.965), (0.36, 1.62, 0.10), "Seat", chamfer=0.02)
        s.box((x * 0.715, -1.37, 1.36), (0.055, 1.62, 0.32), "Seat", chamfer=0.012)
        for y in (-1.94, -1.37, -0.66):
            s.box((x * 0.42, y, 0.785), (0.05, 0.06, 0.30), "Metal")
    built(s, "Seats")

    e = shop("Engine", "Metal", "Black", "Red")
    e.box((0, 1.52, 0.86), (0.46, 0.70, 0.50), "Engine", chamfer=0.06)
    for x in (-0.12, 0.12):
        e.box((x, 1.52, 1.16), (0.17, 0.62, 0.12), "Metal", chamfer=0.025)
        for y in (1.32, 1.52, 1.72):
            e.cylinder((x, y, 1.24), 0.03, 0.045, "Black", sides=6)
    e.box((0, 2.36, 0.93), (0.52, 0.10, 0.58), "Black")                                                  # radiator
    for k in range(6):
        e.box((-0.20 + k * 0.08, 2.42, 0.93), (0.025, 0.03, 0.54), "Metal")
    e.cylinder((0, 2.18, 0.90), 0.19, 0.05, "Black", sides=10, rot=(90, 0, 0))                           # fan
    e.cylinder((0, 2.08, 0.90), 0.045, 0.24, "Metal", sides=8, rot=(90, 0, 0))
    e.cylinder((0.33, 1.30, 1.12), 0.09, 0.30, "Engine", sides=10, rot=(90, 0, 0))                       # air cleaner
    e.tube([(-0.10, 1.86, 1.12), (-0.14, 2.10, 1.18), (-0.14, 2.32, 1.14)], 0.045, "Red", sides=6)
    e.box((0, 1.08, 0.74), (0.28, 0.22, 0.30), "Engine", chamfer=0.03)                                   # clutch housing
    built(e, "Engine")

    steer = shop("Black", "Metal")
    centre = Vector((-0.37, 0.14, 1.30))
    up = Vector((0, 0.55, 0.835))
    loop = [centre + Vector((1, 0, 0)) * 0.19 * math.cos(a) + up * 0.19 * math.sin(a)
            for a in (2 * math.pi * k / 12 for k in range(13))]
    steer.tube(loop, 0.020, "Black", sides=4)
    for k in (0, 4, 8):
        steer.tube([centre, loop[k]], 0.013, "Metal", sides=4)
    built(steer, "SteeringWheel", tuple(centre))
    V.empty("SteeringAxis", tuple(centre), None, COLLECTION)

    V.empty("Cam_Driver", (DRIVER[0], DRIVER[1], 1.80), None, COLLECTION)
    for i, pos in enumerate(((-0.46, -0.95, 1.02), (0.46, -0.95, 1.02), (-0.46, -1.80, 1.02), (0.46, -1.80, 1.02)), 1):
        V.empty(f"Slot_Troop_{i}", pos, None, COLLECTION)


# ---- checks and renders ---------------------------------------------------------------------------------------------
def clipping():
    trees = {o.name.removeprefix(PREFIX): A.tree(o) for o, _ in PIECES}
    roads = [n for n in trees if n.startswith("Road_")]
    gear = roads + [n for n in trees if n.startswith(("Sprocket_", "Idler_"))]
    pairs = [(g, other) for g in gear for other in ("Body", "Trim", "Track_L", "Track_R")]
    pairs += [(a, b) for i, a in enumerate(gear) for b in gear[i + 1:]]
    pairs += [(t, other) for t in ("Track_L", "Track_R") for other in ("Body", "Trim", "Suspension")]
    pairs += [(w, other) for w in ("Wheel_FL", "Wheel_FR") for other in ("Body", "Trim", "Track_L", "Track_R")]
    pairs += [("Engine", other) for other in ("Body", "Interior", "Seats", "EngineHatch_L", "EngineHatch_R")]
    pairs += [("Seats", "Body"), ("Seats", "Interior"), ("SteeringWheel", "Body"), ("SteeringWheel", "Seats"),
              ("Shield", "Body"), ("Shield", "Trim"), ("MG", "Trim"), ("MG", "Body")]
    pairs += [(d, "Trim") for d in ("Visor_L", "Visor_R")]
    pairs += [(f"Bin_{s}{i}", "Trim") for s in "LR" for i in range(1, 4)]
    bad = []
    for a, b in pairs:
        if a in trees and b in trees:
            n = len(trees[a].overlap(trees[b]))
            if n:
                bad.append((a, b, n))
    print("CLIP", bad)


def see_through():
    """Into the open top and under the engine hatches there is a floor or machinery, never the ground."""
    lids = [bpy.data.objects[PREFIX + n] for n in ("EngineHatch_L", "EngineHatch_R", "Shield", "MG")]
    for o in lids:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, (x, y), reach in (("front", (0.0, -0.20), 0.45), ("rear", (0.0, -1.60), 0.55), ("engine", (0.0, 1.62), 0.32)):
        bad = 0
        for i in range(11):
            for j in range(11):
                at = (x + (i / 5 - 1) * reach, y + (j / 5 - 1) * reach, 3.0)
                hit, where, *_ = bpy.context.scene.ray_cast(dg, at, (0, 0, -1))
                bad += not hit or where.z < 0.35
        print("SEE-THROUGH", name, bad)
    for o in lids:
        o.hide_set(False)


POSES = (("Door_RL", (0, 0, 1), -105), ("Door_RR", (0, 0, 1), 105), ("EngineHatch_L", (0, 1, 0), -80),
         ("EngineHatch_R", (0, 1, 0), 80), ("Visor_L", (1, 0, 0), 60), ("Visor_R", (1, 0, 0), 60),
         ("Shield", (0, 0, 1), 30), ("MG", (1, 0, 0), 14), ("Wheel_FL", (0, 0, 1), 28), ("Wheel_FR", (0, 0, 1), 28),
         *((f"Bin_L{i}", (0, 1, 0), 105) for i in range(1, 4)), *((f"Bin_R{i}", (0, 1, 0), -105) for i in range(1, 4)),
         ("SteeringWheel", (0, -0.835, 0.55), 60))
# the sheet's views (x, y, width, height in sheet pixels) and the camera that frames the model the same way
OVERLAYS = (("side", (50, 100, 700, 300), (-12, (405.7 - 400) / PX, (393.7 - 250) / PX), (90, 0, -90)),
            ("front", (810, 100, 290, 300), (-0.043, 12, (393.7 - 250) / PX), (90, 0, 180)),
            ("rear", (810, 490, 290, 295), (0.043, -12, (778.7 - 637.5) / PX), (90, 0, 0)),
            ("top", (60, 490, 690, 290), (0.015, 0.006, 12), (0, 0, -90)))


def review():
    centre = Vector((0, 0, 1.20))

    def shot(name, target, az, el, size, res=(1400, 900)):
        base.view(Vector(target), az, el, size, res, os.path.join(OUT, f"stage{STAGE}_{name}.png"))
    shot("front34", centre, -35, 22, 7.0)
    shot("rear34", centre, 145, 24, 7.0)
    shot("side", centre, -90, 0, 6.4)
    shot("front", centre, 0, 2, 3.0, (1000, 900))
    shot("rear", centre, 180, 2, 3.0, (1000, 900))
    shot("under", (0, 0, 0.7), -50, -40, 6.6)
    for name, box, loc, rot in OVERLAYS:                           # transparent renders at the sheet's framing
        x, y, w, h = box
        cam = base.camera("cam", loc, rot, max(w, h) / PX, (w * 3, h * 3))
        base.shoot(os.path.join(OUT, f"over_{name}.png"), transparent=True)
        bpy.data.objects.remove(cam)
    moved = []
    for part, axis, deg in POSES:
        o = bpy.data.objects[PREFIX + part]
        o.rotation_mode = "AXIS_ANGLE"
        o.rotation_axis_angle = (math.radians(deg), *axis)
        moved.append(o)
    shot("open_front", centre, -40, 40, 7.4)
    shot("open_rear", centre, 142, 30, 7.4)
    for o in moved:
        o.rotation_axis_angle = (0, 0, 0, 1)
        o.rotation_mode = "XYZ"
    hidden = [o for o, _ in PIECES if o.name.removeprefix(PREFIX) in ("Body", "Trim", "EngineHatch_L", "EngineHatch_R",
              "Shield", "MG", "Door_RL", "Door_RR", "Visor_L", "Visor_R")]
    for o in hidden:
        o.hide_render = True
    shot("inside", (0, 0, 0.9), -70, 55, 6.2)
    for o in hidden:
        o.hide_render = False


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    hull()
    fittings()
    bins()
    visors()
    gun()
    running_gear()
    interior()
    if OLD:
        PIECES[:] = halftrack_old.finish(types.SimpleNamespace(**{**vars(A), **globals()}))
    for ob, result in PIECES:
        print("PIECE", ob.name, "check", result, "tris", V.tris([ob]))
    print("TOTAL tris", V.tris([o for o, _ in PIECES]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o, _ in PIECES for v in o.data.vertices]
    print("BUILT", *(round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3)),
          "ZMIN", round(min(p.z for p in pts), 3))
    clipping()
    see_through()
    review()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "halftrack_work.blend"))
    if STAGE >= 8:
        import sedan_export                                        # changes the scene: last
        me = types.SimpleNamespace(**{**vars(A), **globals()})
        sedan_export.run(me, "vehicle_halftrack_" + ("old" if OLD else "a"), MOVING, root="halftrack", parents=PARENTS)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":
    main()
