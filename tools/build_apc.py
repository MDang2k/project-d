"""Tracked armoured carrier (vehicle_apc_tracked_a), built from the designer's four-view sheet: welded box hull with a
real interior and engine bay, rear ramp with a door in it, roof hatches, a turning cupola with its machine gun, and the
running gear (tracks as separate links, road wheels, sprockets and idlers, each with its own pivot).

Run from the repo root:   blender -b --factory-startup -P tools/build_apc.py [-- <stage> [<variant>]]
Writes the work .blend and review renders to .superpowers/vehicle-work/apc/ (apc_burnt/ for the wreck, not committed).
Stage 8 also writes the game files (sedan_export.py). Variants: a (default), burnt (the wreck, apc_burnt.py, from its
own sheet, exported as vehicle_apc_tracked_wreck).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sedan as base  # noqa: E402  (puts vehicle_lib on the path; camera and view helpers)
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402
import sedan_body as S  # noqa: E402
import sedan_trim  # noqa: E402
import apc_burnt  # noqa: E402

STAGE = int(base.ARGS[0]) if base.ARGS else 7
VARIANT = base.ARGS[1] if len(base.ARGS) > 1 else "a"
BURNT = VARIANT == "burnt"
ROOT = os.getcwd()
OUT = os.path.join(ROOT, ".superpowers", "vehicle-work", "apc_burnt" if BURNT else "apc")
PREFIX = "APC_"
COLLECTION = "Vehicle Carrier"
PX = 115.3                                   # sheet pixels per metre (hull 2.70 m wide, 4.90 m long)

CELLS = {"Paint": (0, 2), "Inner": (10, 0), "Rubber": (15, 0), "Track": (5, 1), "Pad": (5, 0), "Metal": (6, 0),
         "Gun": (5, 1), "Engine": (6, 1), "Seat": (2, 0), "Red": (12, 0), "Lens": (10, 2), "Black": (15, 1)}
if BURNT:
    CELLS.update(apc_burnt.CELLS)

HALF = 1.34                                  # hull side plates
LOWER = 0.88                                 # lower hull between the tracks
ROOF = 1.96
TRACK_X = 1.12                               # middle of each track
TRACK_W = 0.40
PITCH = 0.16
ROAD_R, ROAD_Z = 0.30, 0.36
ROAD_Y = (1.41, 0.73, 0.05, -0.64, -1.32)
SPROCKET = (2.08, 0.59)                      # (y, z)
IDLER = (-1.97, 0.56)
CUPOLA = (0.0, 0.05)
DRIVER = (-0.75, 0.98)

MOVING = ("Ramp", "RampDoor", "TrimVane", "DriverHatch", "EngineGrille", "EngineLid", "CargoHatch", "Cupola",
          "CupolaHatch", "MG", "Track_L", "Track_R", "Sprocket_L", "Sprocket_R", "Idler_L", "Idler_R",
          *(f"Wheel_{s}{i}" for s in "LR" for i in range(1, 6)))
PARENTS = {"RampDoor": "Ramp", "CupolaHatch": "Cupola", "MG": "Cupola"}


def rear_y(z):                               # the rear plate leans: its y at height z
    return -2.265 + (ROOF - z) * 0.1306


def glacis_y(z):                             # the front plate: 45 degrees
    return 2.447 - (z - 0.94) / 0.993


def mats(*names):
    return [(n, base.pal(*CELLS[n])) for n in names]


def shop(*names):
    return W.Workshop(mats(*names), 31)


def built(w, name, origin=None, parent=None):
    ob, r = w.build(PREFIX + name, COLLECTION)
    if origin:
        V.set_origin(ob, origin)
    if parent:
        V.parent_keep(ob, bpy.data.objects[PREFIX + parent])
    PIECES.append((ob, r))
    return ob


PIECES = []
ME = types.SimpleNamespace(PREFIX=PREFIX, COLLECTION=COLLECTION)


# ---- shape helpers -------------------------------------------------------------------------------------------------
def along_z(u, v, d):
    return (u, v, d)


def along_x(u, v, d):                        # outline in (y, z), thickness in x
    return (d, u, v)


def rear(u, v, d):                           # outline in (x, z) on the rear plate, d outwards
    return (u, rear_y(v) - d, v)


def glacis(u, v, d):                         # outline in (x, z) on the front plate, d outwards
    return (u, glacis_y(v) + d * 0.705, v + d * 0.709)


def ngon(cx, cy, r, n, turn=0.0):
    return [(cx + r * math.cos(turn + 2 * math.pi * k / n), cy + r * math.sin(turn + 2 * math.pi * k / n)) for k in range(n)]


def ring(w, mat, profile, centre, n=10, turn=0.0):
    """Closed loop of (radius, z) turned round a vertical axis: coamings, the cupola wall."""
    m = w.mark()
    rows = [[w.bm.verts.new((x, y, z)) for x, y in ngon(*centre, r, n, turn)] for r, z in profile]
    for i, a in enumerate(rows):
        b = rows[(i + 1) % len(rows)]
        for k in range(n):
            w.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    _, fs = w.since(m)
    bmesh.ops.recalc_face_normals(w.bm, faces=list(fs))
    w.paint(fs, mat)


def repaint_cuts(ob):
    """Faces left by a cutter take the paint: the cutter's own material is dropped."""
    names = [m.name.split(".")[0] for m in ob.data.materials]
    if V.CUTTER_MAT[0] in names:
        i = names.index(V.CUTTER_MAT[0])
        for f in ob.data.polygons:
            if f.material_index == i:
                f.material_index = names.index("Paint")
        ob.data.materials.pop(index=i)


def prism(w, mat, outline, to3d, d0, d1):
    S.prism_on(w, mat, outline, to3d, d0, d1)


# ---- hull ----------------------------------------------------------------------------------------------------------
def solid(name, mat, upper, lower, upper_x, lower_x):
    """Sponson box united with the lower hull, both as side outlines [(y, z)]."""
    a = shop("Paint", "Inner")
    prism(a, mat, upper, along_x, -upper_x, upper_x)
    ob, _ = a.build(PREFIX + name, COLLECTION)
    b = shop("Paint", "Inner")
    prism(b, mat, lower, along_x, -lower_x, lower_x)
    other, _ = b.build(PREFIX + "Tmp_" + name, COLLECTION)
    V.boolean(ob, other, "UNION")
    return ob


def hull():
    body = solid("Body", "Paint",
                 [(rear_y(0.97), 0.97), (glacis_y(0.97), 0.97), (glacis_y(ROOF), ROOF), (rear_y(ROOF), ROOF)],
                 [(rear_y(0.40), 0.40), (2.12, 0.40), (2.40, 0.99), (rear_y(0.99), 0.99)], HALF, LOWER)
    inner = solid("Tmp_Inner", "Inner",
                  [(rear_y(1.02) + 0.05, 1.02), (2.29, 1.02), (1.40, 1.91), (rear_y(1.91) + 0.05, 1.91)],
                  [(rear_y(0.45) + 0.05, 0.45), (2.09, 0.45), (2.30, 0.93), (2.20, 1.10), (rear_y(1.10) + 0.05, 1.10)],
                  HALF - 0.05, LOWER - 0.05)
    V.boolean(body, inner, "DIFFERENCE")

    cut = S.Cutters(ME)
    V.boolean(body, cut.box((-0.76, 0.76), (-2.50, -1.92), (0.52, 1.80)), "DIFFERENCE")                  # ramp
    holes = ([(0.58, 0.70), (1.22, 0.70), (1.22, 1.34), (0.58, 1.34)],                                   # engine grille
             [(-0.24, 0.78), (0.38, 0.78), (0.38, 1.30), (-0.24, 1.30)],                                 # engine lid
             ngon(*DRIVER, 0.25, 8, math.pi / 8),
             ngon(*CUPOLA, 0.38, 10),
             base_rect(-0.62, 0.62, -1.60, -0.72, 0.08))                                                 # cargo hatch
    for outline in holes:
        V.boolean(body, cut.prism(outline, along_z, 1.82, 2.10), "DIFFERENCE")
    repaint_cuts(body)
    V.dissolve_extra(body)
    PIECES.append((body, V.check_object(body)))


def base_rect(x0, x1, y0, y1, c=0.0):
    return sedan_trim.rect(x0, x1, y0, y1, c)


# ---- exterior fittings ---------------------------------------------------------------------------------------------
def fittings():
    t = shop("Paint", "Metal", "Black", "Red", "Lens")
    for s in (-1, 1):
        # front mud guards under the nose
        prism(t, "Paint", [(2.447, 0.968), (2.447, 0.84), (2.40, 0.78), (2.19, 0.968)], along_x, *sorted((s * 0.885, s * 1.338)))
        # rear mud guards: a bent plate over the idler, with a reflector
        flap = [(rear_y(1.09) - 0.01, 1.09), (-2.25, 1.075), (-2.45, 0.82), (-2.45, 0.66), (-2.42, 0.66), (-2.42, 0.81),
                (-2.235, 1.045), (rear_y(1.06) - 0.01, 1.06)]
        prism(t, "Paint", flap, along_x, *sorted((s * 0.885, s * 1.34)))
        t.box((s * 1.11, -2.456, 0.74), (0.20, 0.012, 0.07), "Black")
        # tail lamp, grab handle over it and the brace next to it
        t.cylinder((s * 1.17, rear_y(1.73) - 0.025, 1.73), 0.065, 0.05, "Paint", sides=10, rot=(90, 0, 0))
        t.cylinder((s * 1.17, rear_y(1.73) - 0.056, 1.73), 0.045, 0.016, "Red", sides=10, rot=(90, 0, 0))
        t.tube([(s * 1.25, rear_y(1.85) - 0.04, 1.85), (s * 1.09, rear_y(1.85) - 0.04, 1.85)], 0.014, "Paint")
        t.tube([(s * 1.08, rear_y(1.66) - 0.03, 1.66), (s * 0.90, rear_y(1.60) - 0.03, 1.60)], 0.014, "Paint")
        # lifting eyes
        for y in (-2.12, 1.34):
            t.tube([(s * 1.22, y - 0.07, 1.95), (s * 1.22, y - 0.04, 2.04), (s * 1.22, y + 0.03, 2.04),
                    (s * 1.22, y + 0.06, 1.95)], 0.018, "Paint", sides=4)
        # tow shackles on the lower front plate
        t.box((s * 0.62, 2.235, 0.66), (0.11, 0.07, 0.10), "Paint", rot=(-25, 0, 0))
        t.tube([(s * 0.58, 2.26, 0.63), (s * 0.58, 2.28, 0.53), (s * 0.62, 2.285, 0.50), (s * 0.66, 2.28, 0.53),
                (s * 0.66, 2.26, 0.63)], 0.016, "Metal", sides=4)
        # final drive housings
        t.box((s * 0.79, 2.23, 0.56), (0.17, 0.12, 0.38), "Paint", chamfer=0.04, rot=(-25, 0, 0))
        # trim vane hinge brackets
        t.box((s * 0.70, glacis_y(1.76) + 0.03, 1.79), (0.07, 0.07, 0.09), "Paint", rot=(45, 0, 0))
    # lamps: pairs on the front plate under a guard bar
    for xs, kinds in (((1.19, 1.00), ("Lens", "Black")), ((-1.18, -0.99, -0.81), ("Lens", "Black", "Black"))):
        for x, kind in zip(xs, kinds):
            y = glacis_y(1.81) + 0.06
            t.cylinder((x, y, 1.81), 0.065, 0.13, "Paint", sides=8, rot=(90, 0, 0))
            t.cylinder((x, y + 0.07, 1.81), 0.046, 0.018, kind, sides=8, rot=(90, 0, 0))
        lo, hi = min(xs) - 0.095, max(xs) + 0.095
        t.tube([(lo, glacis_y(1.69), 1.69), (lo, glacis_y(1.81) + 0.15, 1.86), (lo, glacis_y(1.90) + 0.13, 1.91),
                (hi, glacis_y(1.90) + 0.13, 1.91), (hi, glacis_y(1.81) + 0.15, 1.86), (hi, glacis_y(1.69), 1.69)], 0.014, "Paint", sides=4)
    # roof: hand rails, caps, filler box, exhaust
    for x, y0, y1 in ((1.20, -0.31, -1.02), (-1.18, -0.31, -1.02), (1.20, 0.62, 0.28), (-1.18, 0.66, 0.26)):
        t.tube([(x, y0, 1.955), (x, y0 - 0.08, 2.055), (x, y1 + 0.08, 2.055), (x, y1, 1.955)], 0.016, "Paint", sides=4)
    t.cylinder((0.72, 0.31, 1.985), 0.09, 0.055, "Paint", sides=6)
    t.cylinder((0.0, -1.93, 1.99), 0.13, 0.065, "Paint", sides=8)
    t.box((1.07, -1.67, 1.985), (0.20, 0.20, 0.055), "Paint", chamfer=0.02)
    t.tube([(1.18, 0.50, 1.95), (1.18, 0.50, 2.09), (1.18, 0.43, 2.14), (1.18, 0.34, 2.14)], 0.052, "Metal", sides=8)
    # hatch coamings
    ring(t, "Paint", [(0.25, 1.955), (0.31, 1.955), (0.30, 2.04), (0.25, 2.04)], DRIVER, 8, math.pi / 8)
    S.band(t, "Paint", base_rect(-0.665, 0.665, -1.645, -0.675, 0.10), base_rect(-0.62, 0.62, -1.60, -0.72, 0.08),
           along_z, 1.955, 1.985)
    # belly: access plates and drain plugs
    for x, y, wide, long in ((0.30, 1.35, 0.60, 0.55), (-0.35, 0.10, 0.45, 0.45), (0.25, -1.30, 0.55, 0.40)):
        t.box((x, y, 0.39), (wide, long, 0.024), "Paint", chamfer=0.05)
    for x, y in ((-0.60, 1.60), (0.55, -0.45), (-0.55, -1.75)):
        t.cylinder((x, y, 0.388), 0.055, 0.028, "Metal", sides=6)
    built(t, "Trim")
    # driver's vision blocks
    g = W.Workshop([("glass", "#9EC7DB")], 62)
    p = shop("Paint")
    for x, y in ((-0.47, 1.28), (-0.76, 1.37), (-1.05, 1.28), (-1.16, 0.99)):
        d = Vector((x - DRIVER[0], y - DRIVER[1])).normalized()
        turn = math.degrees(math.atan2(-d.x, d.y))
        p.box((x, y, 2.01), (0.14, 0.06, 0.11), "Paint", rot=(0, 0, turn))
        g.box((x + d.x * 0.037, y + d.y * 0.037, 2.02), (0.11, 0.012, 0.055), "glass", rot=(0, 0, turn))
    built(p, "Periscopes")
    built(g, "DriverGlass").data.materials[0] = sedan_trim.glass_material()


# ---- opening parts -------------------------------------------------------------------------------------------------
def ramp():
    door = [(-0.61, 0.80), (-0.52, 0.71), (-0.06, 0.71), (0.065, 0.84), (0.065, 1.70), (-0.02, 1.79), (-0.52, 1.79),
            (-0.61, 1.70)]
    slit = base_rect(0.31, 0.56, 1.50, 1.60)
    r = shop("Paint", "Metal", "Black")
    prism(r, "Paint", base_rect(-0.84, 0.84, 0.44, 1.93, 0.04), rear, 0.006, 0.065)
    ob, _ = r.build(PREFIX + "Ramp", COLLECTION)
    cut = S.Cutters(ME)
    for outline in (door, slit):
        V.boolean(ob, cut.prism(outline, rear, -0.05, 0.12), "DIFFERENCE")
    repaint_cuts(ob)
    V.dissolve_extra(ob)
    d = shop("Paint", "Metal", "Black")                            # hinges, bars and towing eye on the ramp
    for x in (-0.70, 0.70):
        prism(d, "Paint", base_rect(x - 0.055, x + 0.055, 1.62, 1.92), rear, 0.063, 0.085)
        prism(d, "Paint", base_rect(x - 0.065, x + 0.065, 0.60, 0.78, 0.03), rear, 0.063, 0.11)
        prism(d, "Metal", base_rect(x * 0.65 - 0.045, x * 0.65 + 0.045, 0.40, 0.52), rear, 0.02, 0.09)
    prism(d, "Paint", base_rect(-0.075, 0.075, 0.52, 0.66, 0.02), rear, 0.063, 0.09)
    d.tube([rear(0.0, 0.62, 0.09), rear(0.0, 0.62, 0.17), rear(0.0, 0.52, 0.17), rear(0.0, 0.52, 0.09)], 0.022, "Metal")
    d.tube([rear(-0.70, 1.12, 0.085), rear(-0.70, 1.36, 0.085)], 0.016, "Paint")
    S.band(d, "Paint", V.inset(slit, -0.025), slit, rear, 0.063, 0.08)
    V.join(ob, [d.build(PREFIX + "Ramp_Add", COLLECTION)[0]])
    V.set_origin(ob, (0, rear_y(0.44) - 0.035, 0.44))
    PIECES.append((ob, V.check_object(ob)))
    g = W.Workshop([("glass", "#9EC7DB")], 62)
    prism(g, "glass", V.inset(slit, -0.012), rear, 0.022, 0.03)
    built(g, "RampGlass", parent="Ramp").data.materials[0] = sedan_trim.glass_material()

    r = shop("Paint", "Metal", "Black")
    prism(r, "Paint", V.inset(door, 0.01), rear, 0.015, 0.068)
    for z in (1.00, 1.58):                                         # hinges
        prism(r, "Paint", base_rect(-0.09, 0.062, z - 0.04, z + 0.04), rear, 0.066, 0.092)
    r.tube([rear(-0.50, 1.30, 0.07), rear(-0.50, 1.30, 0.11), rear(-0.40, 1.24, 0.11)], 0.018, "Metal")
    prism(r, "Metal", base_rect(-0.52, -0.46, 1.52, 1.60), rear, 0.066, 0.085)
    built(r, "RampDoor", (0.065, rear_y(1.25) - 0.07, 1.25), parent="Ramp")


def trim_vane():
    v = shop("Paint", "Metal", "Black")
    outline = [(-0.87, 1.03), (0.62, 1.03), (0.88, 1.24), (0.88, 1.71), (-0.87, 1.71)]
    prism(v, "Paint", outline, glacis, 0.008, 0.05)
    for x in (-0.55, 0.55):
        prism(v, "Paint", base_rect(x - 0.035, x + 0.035, 1.56, 1.73), glacis, 0.046, 0.085)
    v.tube([glacis(-0.66, 1.73, 0.075), glacis(0.66, 1.73, 0.075)], 0.024, "Paint")
    prism(v, "Paint", base_rect(-0.56, -0.44, 1.38, 1.52, 0.02), glacis, 0.048, 0.085)
    prism(v, "Metal", base_rect(0.19, 0.23, 1.14, 1.34), glacis, 0.048, 0.08)
    built(v, "TrimVane", glacis(0.0, 1.73, 0.075))


def hatches():
    h = shop("Paint", "Metal")                                     # driver
    prism(h, "Paint", ngon(*DRIVER, 0.285, 8, math.pi / 8), along_z, 2.042, 2.088)
    h.box((DRIVER[0], DRIVER[1] + 0.12, 2.10), (0.16, 0.05, 0.035), "Paint")
    h.tube([(DRIVER[0] - 0.17, DRIVER[1] - 0.27, 2.075), (DRIVER[0] + 0.17, DRIVER[1] - 0.27, 2.075)], 0.028, "Metal")
    built(h, "DriverHatch", (DRIVER[0], DRIVER[1] - 0.27, 2.065))

    e = shop("Paint", "Black")                                     # engine grille: slats on a lid
    prism(e, "Paint", base_rect(0.55, 1.25, 0.67, 1.37, 0.02), along_z, 1.962, 1.99)
    prism(e, "Black", base_rect(0.59, 1.09, 0.71, 1.33), along_z, 1.988, 1.994)
    for k in range(8):
        x = 0.615 + k * 0.064
        e.box((x, 1.02, 2.000), (0.032, 0.62, 0.018), "Paint")
    e.cylinder((1.165, 1.27, 2.015), 0.07, 0.06, "Paint", sides=8)
    built(e, "EngineGrille", (0.55, 1.02, 1.98))

    e = shop("Paint", "Metal")
    prism(e, "Paint", base_rect(-0.28, 0.42, 0.74, 1.34, 0.05), along_z, 1.962, 2.002)
    for y in (0.86, 1.20):
        e.box((0.385, y, 2.012), (0.10, 0.045, 0.028), "Metal")
    built(e, "EngineLid", (0.42, 1.04, 1.99))

    c = shop("Paint", "Metal")                                     # rear roof hatch
    prism(c, "Paint", base_rect(-0.64, 0.64, -1.65, -0.70, 0.08), along_z, 1.987, 2.03)
    for x in (-0.46, 0.46):
        c.box((x, -1.64, 2.042), (0.07, 0.13, 0.035), "Metal")
        c.box((x, -0.73, 2.040), (0.07, 0.10, 0.025), "Paint")
    for s in (-1, 1):
        for y in (-0.92, -1.45):
            c.box((s * 0.61, y, 2.040), (0.13, 0.06, 0.025), "Paint")
    built(c, "CargoHatch", (0.0, -1.66, 2.02))


def cupola():
    cx, cy = CUPOLA
    c = shop("Paint", "Metal", "Black")
    ring(c, "Paint", [(0.37, 1.963), (0.49, 1.963), (0.49, 2.02), (0.455, 2.035), (0.455, 2.13), (0.31, 2.28),
                      (0.25, 2.28), (0.37, 2.12)], CUPOLA, 10)
    for x in (-0.15, 0.15):                                        # hatch hinge posts
        c.box((x, cy - 0.31, 2.24), (0.06, 0.09, 0.13), "Paint")
    c.bar((0, cy + 0.33, 2.17), (0, cy + 0.58, 2.37), (0.07, 0.07), "Paint", chamfer=0.0)   # gun mount
    for s in (-1, 1):
        c.bar((s * 0.13, cy + 0.36, 2.13), (s * 0.012, cy + 0.56, 2.33), (0.035, 0.035), "Paint", chamfer=0.0)
    c.cylinder((0, cy + 0.59, 2.385), 0.035, 0.09, "Metal", sides=8)
    built(c, "Cupola", (cx, cy, 1.96))
    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for angle in (22, 66, 114, 158, 202, 338):                     # vision blocks round the slope
        a = math.radians(angle)
        if angle in (66, 114):
            continue
        d = (math.cos(a), math.sin(a))
        g.box((cx + d[0] * 0.384, cy + d[1] * 0.384, 2.208), (0.13, 0.02, 0.065), "glass",
              rot=(43, 0, math.degrees(math.atan2(-d[0], d[1]))))
    built(g, "CupolaGlass", parent="Cupola").data.materials[0] = sedan_trim.glass_material()

    h = shop("Paint", "Metal")
    prism(h, "Paint", ngon(cx, cy, 0.275, 10), along_z, 2.284, 2.318)
    h.tube([(-0.18, cy - 0.30, 2.31), (0.18, cy - 0.30, 2.31)], 0.026, "Metal")
    built(h, "CupolaHatch", (0, cy - 0.30, 2.30), parent="Cupola")

    m = shop("Gun", "Paint", "Metal", "Red")                       # heavy machine gun
    m.box((0, 0.42, 2.50), (0.11, 0.56, 0.13), "Gun", chamfer=0.015)
    m.box((0, 0.30, 2.575), (0.07, 0.22, 0.02), "Gun")
    m.cylinder((0, 0.82, 2.515), 0.037, 0.26, "Gun", sides=8, rot=(90, 0, 0))
    m.cylinder((0, 1.23, 2.515), 0.021, 0.58, "Gun", sides=6, rot=(90, 0, 0))
    m.cylinder((0, 1.54, 2.515), 0.031, 0.06, "Gun", sides=6, rot=(90, 0, 0))
    for x in (-0.035, 0.035):
        m.box((x, 0.115, 2.49), (0.025, 0.08, 0.10), "Gun")
        m.box((x, 0.07, 2.49), (0.027, 0.012, 0.045), "Red")
    m.box((-0.185, 0.56, 2.455), (0.19, 0.20, 0.17), "Paint", chamfer=0.012)               # ammunition box
    m.box((-0.085, 0.56, 2.46), (0.05, 0.12, 0.04), "Metal")
    built(m, "MG", (0, 0.59, 2.43), parent="Cupola")


# ---- running gear --------------------------------------------------------------------------------------------------
def hull_2d(points):
    """Convex hull (monotone chain), counter-clockwise."""
    pts = sorted(set(points))
    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) <= (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]):
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def resample(path, closed=True):
    """The polyline [(y, z)] as points one link pitch apart, and that pitch."""
    segments = len(path) if closed else len(path) - 1
    lengths = [math.dist(path[i], path[(i + 1) % len(path)]) for i in range(segments)]
    total = sum(lengths)
    count = round(total / PITCH)
    out, i, run = [], 0, 0.0
    for k in range(count if closed else count + 1):
        s = min(k * total / count, total - 1e-6)
        while run + lengths[i] < s:
            run += lengths[i]
            i += 1
        a, b = path[i], path[(i + 1) % len(path)]
        t = (s - run) / lengths[i]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out, total / count


def track_path():
    """Closed centre line of a track [(y, z)] resampled at the link pitch: round the end wheels, flat on the ground,
    sagging on top."""
    pts = []
    for (y, z), r in (((ROAD_Y[0], ROAD_Z), 0.326), ((ROAD_Y[-1], ROAD_Z), 0.326), (SPROCKET, 0.275), (IDLER, 0.26)):
        pts += ngon(y, z, r, 48)
    outline = hull_2d(pts)
    path = []
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        path.append(a)
        if math.dist(a, b) > 1.5 and (a[1] + b[1]) / 2 > 0.5:       # the long top run hangs between the end wheels
            for k in range(1, 12):
                t = k / 12
                path.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 0.11 * math.sin(math.pi * t)))
    return resample(path)


def links(w, x, path, pitch, closed=True):
    """Track links along the path at sideways position x, guide horns towards the inside."""
    half = pitch / 2 - 0.007
    for i, p in enumerate(path):
        a = path[i - 1] if closed or i else p
        b = path[(i + 1) % len(path)] if closed or i + 1 < len(path) else p
        t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((t.y, -t.x))
        if closed and n.dot(Vector(p) - Vector((0.0, 0.5))) < 0:   # outwards; open strands run counter-clockwise
            n = -n

        def to3d(u, v, d, p=p, t=t, n=n):
            return (x + d, p[0] + t.x * u + n.x * v, p[1] + t.y * u + n.y * v)
        prism(w, "Track", [(-half, -0.022), (half, -0.022), (half, 0.012), (0.026, 0.032), (-0.026, 0.032), (-half, 0.012)],
              to3d, -TRACK_W / 2, TRACK_W / 2)
        prism(w, "Pad", [(-0.045, -0.020), (0.0, -0.072), (0.045, -0.020)], to3d, -0.017, 0.017)   # guide horn


def track(side, name):
    w = shop("Track", "Pad")
    links(w, side * TRACK_X, *track_path())
    built(w, name, (side * TRACK_X, 0.0, 0.5))


def road_wheel(side, name, y):
    w = shop("Rubber", "Paint", "Metal")
    turn = (0, 90 * side, 0)                                      # lathe axis pointing out of the vehicle
    for off in (-0.095, 0.095):
        pos = (side * (TRACK_X + off), y, ROAD_Z)
        w.lathe([(-0.045, 0.282), (-0.028, ROAD_R), (0.028, ROAD_R), (0.045, 0.282)], "Rubber", sides=12, rot=turn, pos=pos)
        if off > 0:                                               # dished face and hub on the outside
            w.lathe([(-0.055, 0.225), (0.062, 0.228), (0.054, 0.19), (0.054, 0.085), (0.076, 0.058), (0.078, 0.0)],
                    "Paint", sides=12, rot=turn, pos=pos)
        else:
            w.cylinder(pos, 0.225, 0.11, "Paint", sides=12, rot=turn)
    w.cylinder((side * TRACK_X, y, ROAD_Z), 0.075, 0.12, "Metal", sides=8, rot=turn)
    built(w, name, (side * TRACK_X, y, ROAD_Z))


def spoked(side, name, centre, outline):
    """Sprocket or idler: two plates (the guide horns run between them), six spokes and a hub."""
    y, z = centre
    w = shop("Paint", "Metal")
    n = len(outline)
    inner = ngon(0, 0, 0.165, n)

    def to3d(u, v, d):
        return (d, y + u, z + v)
    for off in (-0.07, 0.07):
        x = side * (TRACK_X + off)
        S.band(w, "Paint", outline, inner, to3d, x - 0.025, x + 0.025)
        for k in range(6):
            a = math.radians(60 * k)
            w.bar((x, y + 0.05 * math.cos(a), z + 0.05 * math.sin(a)), (x, y + 0.18 * math.cos(a), z + 0.18 * math.sin(a)),
                  (0.04, 0.04), "Paint", chamfer=0.0)
    w.cylinder((side * TRACK_X, y, z), 0.075, 0.22, "Paint", sides=8, rot=(0, 90, 0))
    w.cylinder((side * (TRACK_X + 0.125), y, z), 0.045, 0.04, "Metal", sides=6, rot=(0, 90, 0))
    built(w, name, (side * TRACK_X, y, z))


def running_gear():
    teeth = []
    for k in range(12):                                            # sprocket outline: 12 flat teeth
        for da, r in ((0.0, 0.208), (0.30, 0.249), (0.62, 0.249)):
            a = 2 * math.pi * (k + da) / 12
            teeth.append((r * math.cos(a), r * math.sin(a)))
    arms = shop("Metal", "Paint")
    for s, letter in ((-1, "L"), (1, "R")):
        track(s, "Track_" + letter)
        for i, y in enumerate(ROAD_Y, 1):
            road_wheel(s, f"Wheel_{letter}{i}", y)
            arms.cylinder((s * 0.915, y + 0.25, 0.50), 0.065, 0.09, "Paint", sides=8, rot=(0, 90, 0))      # pivot boss
            arms.bar((s * 0.915, y + 0.25, 0.50), (s * 0.915, y, ROAD_Z), (0.05, 0.08), "Metal", chamfer=0.0)
            arms.cylinder((s * 0.965, y, ROAD_Z), 0.042, 0.19, "Metal", sides=6, rot=(0, 90, 0))           # axle
        for y, z in (SPROCKET, IDLER):
            arms.cylinder((s * 0.945, y, z), 0.095 if y > 0 else 0.07, 0.16, "Paint", sides=8, rot=(0, 90, 0))
        spoked(s, "Sprocket_" + letter, SPROCKET, teeth)
        spoked(s, "Idler_" + letter, IDLER, ngon(0, 0, 0.232, 14))
    built(arms, "Suspension")


# ---- interior ------------------------------------------------------------------------------------------------------
def interior():
    p = shop("Inner", "Metal", "Black", "Paint")
    wall = [(0.50, 0.452), (2.08, 0.452), (2.27, 1.0), (1.38, 1.90), (0.50, 1.90)]
    prism(p, "Inner", wall, along_x, -0.40, -0.37)                 # engine bay: side wall and bulkhead
    p.box((0.22, 0.515, 0.735), (1.17, 0.028, 0.56), "Inner")
    p.box((0.448, 0.515, 1.455), (1.63, 0.03, 0.88), "Inner")
    p.box((0.45, 0.495, 1.45), (0.50, 0.015, 0.45), "Black")       # access panel in the bulkhead
    # driver: instrument panel, two steering levers, pedals
    p.box((-0.80, 1.62, 1.22), (0.50, 0.07, 0.24), "Black", rot=(-30, 0, 0))
    for x in (-0.93, -0.64):
        p.tube([(x, 1.45, 0.46), (x, 1.36, 1.05), (x, 1.28, 1.20)], 0.020, "Metal")
        p.box((x, 1.27, 1.22), (0.05, 0.05, 0.09), "Black")
    for x in (-0.80, -0.62):
        p.box((x, 1.78, 0.55), (0.10, 0.18, 0.03), "Metal", rot=(30, 0, 0))
    # radio rack and extinguisher at the back
    for z in (1.32, 1.58):
        p.box((-1.14, -0.10, z), (0.28, 0.42, 0.20), "Paint", chamfer=0.01)
        for y in (-0.22, -0.02, 0.10):
            p.cylinder((-0.995, y, z), 0.026, 0.02, "Black", sides=6, rot=(0, 90, 0))
    built(p, "Interior")

    s = shop("Seat", "Metal", "Paint", "Red")
    x, y = DRIVER[0], DRIVER[1] - 0.12
    s.box((x, y, 0.62), (0.20, 0.22, 0.34), "Metal")
    s.box((x, y, 0.84), (0.42, 0.42, 0.10), "Seat", chamfer=0.03)
    s.box((x, y - 0.22, 1.16), (0.40, 0.09, 0.56), "Seat", chamfer=0.02, rot=(8, 0, 0))
    s.cylinder((CUPOLA[0], CUPOLA[1] - 0.05, 0.86), 0.04, 0.82, "Metal", sides=8)       # commander's stool
    s.cylinder((CUPOLA[0], CUPOLA[1] - 0.05, 1.30), 0.17, 0.08, "Seat", sides=10)
    for side in (-1, 1):                                           # troop benches along the sides
        s.box((side * 0.85, -1.22, 1.065), (0.42, 1.38, 0.085), "Seat", chamfer=0.02)
        s.box((side * 1.245, -1.22, 1.40), (0.07, 1.38, 0.46), "Seat", chamfer=0.02)
        for by in (-1.80, -0.64):
            s.box((side * 0.72, by, 0.735), (0.05, 0.06, 0.575), "Metal")
        s.box((side * 0.68, -1.55, 0.58), (0.24, 0.34, 0.25), "Paint", chamfer=0.012)     # ammunition boxes
    s.cylinder((0.74, -0.30, 0.68), 0.075, 0.44, "Red", sides=8)
    built(s, "Seats")

    e = shop("Engine", "Metal", "Black", "Red")                    # engine and radiator, front right
    e.box((0.30, 1.12, 0.82), (0.58, 0.72, 0.52), "Engine", chamfer=0.06)
    for x in (0.17, 0.43):
        e.box((x, 1.10, 1.145), (0.19, 0.64, 0.15), "Metal", chamfer=0.03)
        for y in (0.92, 1.12, 1.32):
            e.cylinder((x, y, 1.24), 0.035, 0.05, "Black", sides=6)
    e.cylinder((0.30, 1.52, 0.86), 0.17, 0.07, "Black", sides=10, rot=(90, 0, 0))                 # fan
    e.cylinder((0.30, 1.57, 0.86), 0.05, 0.06, "Metal", sides=8, rot=(90, 0, 0))
    e.box((0.30, 1.62, 0.70), (0.30, 0.20, 0.45), "Engine", chamfer=0.03)                         # gearbox
    e.box((0.93, 1.02, 1.42), (0.54, 0.54, 0.36), "Black")                                        # radiator
    for k in range(6):
        e.box((0.70 + k * 0.092, 1.02, 1.62), (0.03, 0.50, 0.05), "Metal")
    e.box((0.93, 1.02, 1.145), (0.12, 0.12, 0.22), "Metal")                                        # radiator bracket
    e.box((0.76, 1.02, 1.062), (0.46, 0.10, 0.06), "Metal")
    e.cylinder((-0.14, 1.05, 1.48), 0.14, 0.30, "Engine", sides=10, rot=(90, 0, 0))               # air cleaner
    e.tube([(-0.14, 1.05, 1.36), (-0.05, 1.05, 1.24), (0.14, 1.05, 1.20)], 0.05, "Black", sides=6)
    e.tube([(0.52, 0.85, 1.05), (0.70, 0.75, 1.15), (0.78, 0.70, 1.30)], 0.045, "Red", sides=6)
    built(e, "Engine")

    V.empty("Cam_Driver", (DRIVER[0], DRIVER[1], 1.80), None, COLLECTION)
    for i, pos in enumerate(((0.0, -0.75, 0.46), (0.0, -1.20, 0.46), (0.0, -1.65, 0.46)), 1):
        V.empty(f"Slot_Troop_{i}", pos, None, COLLECTION)


# ---- checks and renders --------------------------------------------------------------------------------------------
def tree(ob):
    bpy.context.view_layer.update()
    verts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return BVHTree.FromPolygons(verts, [list(f.vertices) for f in ob.data.polygons])


def clipping():
    trees = {o.name.removeprefix(PREFIX): tree(o) for o, _ in PIECES}
    gear = [n for n in trees if n.startswith(("Wheel_", "Sprocket_", "Idler_"))]
    pairs = [(g, other) for g in gear for other in ("Body", "Trim", "Track_L", "Track_R")]
    pairs += [(t, other) for t in ("Track_L", "Track_R") for other in ("Body", "Trim", "Suspension")]
    pairs += [("Engine", other) for other in ("Body", "Interior", "Seats")]
    pairs += [("Seats", "Interior"), ("Cupola", "Body"), ("MG", "Cupola"), ("Debris", "Track_L"), ("Ramp", "Track_L")]
    bad = []
    for a, b in pairs:
        if a in trees and b in trees:
            n = len(trees[a].overlap(trees[b]))
            if n:
                bad.append((a, b, n))
    print("CLIP", bad)


def see_through():
    """Under every open roof hatch there is a floor or machinery, never the ground."""
    lids = [bpy.data.objects[PREFIX + n] for n in ("DriverHatch", "EngineGrille", "EngineLid", "CargoHatch",
                                                    "CupolaHatch", "CupolaGlass", "MG") if PREFIX + n in bpy.data.objects]
    for o in lids:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, (x, y), reach in (("driver", DRIVER, 0.15), ("engine", (0.07, 1.04), 0.22), ("grille", (0.90, 1.02), 0.28),
                                ("cupola", CUPOLA, 0.20), ("cargo", (0.0, -1.16), 0.40)):
        bad = 0
        for i in range(11):
            for j in range(11):
                at = (x + (i / 5 - 1) * reach, y + (j / 5 - 1) * reach, 2.8)
                hit, where, *_ = bpy.context.scene.ray_cast(dg, at, (0, 0, -1))
                bad += not hit or where.z < 0.40
        print("SEE-THROUGH", name, bad)
    for o in lids:
        o.hide_set(False)


POSES = (("Ramp", "x", 96), ("RampDoor", "z", 95), ("TrimVane", "x", 55), ("DriverHatch", "x", 100),
         ("EngineGrille", "y", -75), ("EngineLid", "y", 80), ("CargoHatch", "x", 75), ("CupolaHatch", "x", 80))
OVERLAYS = (("side", (50, 80, 620, 310), (-10, (360.5 - 360) / PX, (385 - 235) / PX), (90, 0, -90)),
            ("front", (745, 80, 330, 310), (0, 10, (385 - 235) / PX), (90, 0, 180)),
            ("rear", (745, 475, 330, 310), (0, -10, (778 - 630) / PX), (90, 0, 0)),
            ("top", (70, 490, 580, 295), (0, (360.5 - 360) / PX, 10), (0, 0, -90)))


def review():
    centre = Vector((0, 0, 1.15))

    def shot(name, target, az, el, size, res=(1400, 900)):
        base.view(Vector(target), az, el, size, res, os.path.join(OUT, f"stage{STAGE}_{name}.png"))
    shot("front34", centre, -35, 24, 6.6)
    shot("rear34", centre, 145, 24, 6.6)
    shot("side", centre, -90, 0, 5.6)
    shot("front", centre, 0, 2, 3.4, (1000, 900))
    shot("rear", centre, 180, 2, 3.4, (1000, 900))
    shot("under", (0, 0, 0.7), -50, -40, 6.2)
    for name, box, loc, rot in OVERLAYS:                           # transparent renders at the sheet's framing
        x, y, w, h = box
        cam = base.camera("cam", loc, rot, max(w, h) / PX, (w * 3, h * 3))
        base.shoot(os.path.join(OUT, f"over_{name}.png"), transparent=True)
        bpy.data.objects.remove(cam)
    moved = []
    for part, axis, deg in POSES:
        o = bpy.data.objects.get(PREFIX + part)
        if o and not (BURNT and part in ("Ramp", "CupolaHatch", "CargoHatch")):       # the wreck holds these open
            moved.append((o, o.rotation_euler.copy()))
            setattr(o.rotation_euler, axis, math.radians(deg))
    shot("open_front", centre, -40, 38, 7.0)
    shot("open_rear", centre, 150, 26, 7.0)
    shot("open_roof", (0, 0, 1.6), -90, 70, 5.4)
    for o, was in moved:
        o.rotation_euler = was
    hidden = [o for o, _ in PIECES if o.name.removeprefix(PREFIX) in ("Body", "Trim", "TrimVane", "CargoHatch",
              "EngineGrille", "EngineLid", "DriverHatch", "Periscopes", "DriverGlass", "Cupola", "CupolaGlass",
              "CupolaHatch", "MG", "Ramp", "RampDoor", "RampGlass")]
    for o in hidden:
        o.hide_render = True
    shot("inside", (0, 0, 0.9), -70, 55, 5.6)
    for o in hidden:
        o.hide_render = False


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    hull()
    fittings()
    ramp()
    trim_vane()
    hatches()
    cupola()
    running_gear()
    interior()
    if BURNT:
        checks = apc_burnt.finish(types.SimpleNamespace(**globals()))
        PIECES[:] = checks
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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "apc_work.blend"))
    if STAGE >= 8:
        import sedan_export                                        # changes the scene: last
        me = types.SimpleNamespace(**globals())
        sedan_export.run(me, "vehicle_apc_tracked_" + ("wreck" if BURNT else "a"), MOVING, root="apc", parents=PARENTS)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":
    main()
