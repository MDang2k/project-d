"""Heavy tank (vehicle_tank_c), built from the designer's four-view sheet: a long slab-sided hull with a real interior and
engine bay, an angular turret with a long gun, a rounded mantlet and a muzzle brake, the commander's cupola on the left,
a loader's hatch on the right, driver's and radio operator's hatches, a
hinged engine lid, two upright exhausts, and the running gear (tracks as separate links, interleaved road wheels, the drive
sprocket in FRONT and the idler behind). The paint is a three-tone camouflage texture.

Run from the repo root:   blender -b --factory-startup -P tools/build_tank_c.py [-- <stage>]
Writes the work .blend and review renders to .superpowers/vehicle-work/tank_c/ (not committed). Stage 8 also writes the
game files (sedan_export.py).

Reuses the glass and review renders of build_tank.py, pointed at this vehicle's prefix and sizes. Metres,
Z up, +Y forward (Godot -Z), origin on the ground at the middle of the hull (the gun overhangs the front).
"""
import math
import os
import sys
import types

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tank as T  # noqa: E402  (shared tank pieces; puts vehicle_lib on the path)
import sedan_burnt as paint  # noqa: E402  (the texture maker)

A, V, S, W = T.A, T.V, T.S, T.W
ngon, ring, prism, rect = T.ngon, T.ring, T.prism, T.rect
along_x, along_z = T.along_x, T.along_z
shop, built = T.shop, T.built
PIECES = A.PIECES

STAGE = A.STAGE
OUT = os.path.join(A.ROOT, ".superpowers", "vehicle-work", "tank_c")
PREFIX, COLLECTION = "TNC_", "Vehicle Tank C"
CELLS = {"Paint": (2, 2), "Inner": (10, 0), "Under": (0, 1), "Rubber": (11, 0), "Track": (5, 2), "Pad": (5, 0),
         "Metal": (6, 0), "Gun": (5, 1), "Engine": (6, 1), "Seat": (13, 1), "Red": (12, 0), "Lens": (10, 2),
         "Black": (15, 1), "Brass": (2, 2)}
# the camouflage: sand base with olive and red-brown patches (colour, share of the surface, feature size in cells)
paint.SKINS["tex_camo"] = ((196, 176, 124), (((120, 128, 84), 0.32, 5), ((142, 102, 76), 0.13, 6),
                                                ((218, 200, 150), 0.14, 7)))
paint.RISE["tex_camo"] = (0.0, 0.0, 0.0)
paint.ROUGH["tex_camo"] = 0.12

TRACK_X, TRACK_W = 1.45, 0.80
DECK = 2.15                                  # top of the hull
SPONSON = 1.16                               # underside of the side boxes, just over the tracks
ROAD_Z, BIG_R, SMALL_R = 0.49, 0.43, 0.36
BIG_X, SMALL_X, WHEEL_W = 1.68, 1.22, 0.25
# road wheels front to back: (y, big?)
WHEELS = ((2.06, True), (1.40, False), (0.75, True), (0.09, False), (-0.54, True), (-1.19, False), (-1.82, True))
SPROCKET, IDLER = (2.95, 0.88), (-2.74, 0.76)             # (y, z): the drive wheel is at the front
TURRET = (0.0, -0.20)                        # ring centre
ROOF = 3.11
GUN_Z, TRUNNION, MUZZLE = 2.57, 1.30, 5.23
CUPOLA = (-0.35, -0.26)
LOADER = (0.56, -0.17)
DRIVER, RADIO = (-0.60, 1.91), (0.67, 1.91)
HULL_X = ((-0.95, 0.52), (0.95, 0.52), (0.98, SPONSON), (1.60, SPONSON), (1.60, 1.62), (1.30, DECK), (-1.30, DECK),
          (-1.60, 1.62), (-1.60, SPONSON), (-0.98, SPONSON))                    # cross-section (x, z)
HULL_Y = ((-3.30, 0.52), (3.30, 0.52), (3.04, 1.63), (2.33, DECK), (-3.58, DECK), (-3.35, 1.06))   # side outline (y, z)
ARCHES = ((SPROCKET[0], SPROCKET[1], 0.62), (IDLER[0], IDLER[1], 0.52))
FAN_Y = -2.45
FENDER = ((3.61, 1.33), (3.48, 1.53), (3.30, 1.64), (-3.35, 1.64), (-3.50, 1.58))
# turret outline, right half first: (x, y) at the ring and on the roof
FOOT = ((0.67, 1.345), (1.28, 0.22), (1.28, -0.59), (0.88, -1.70), (-0.88, -1.70), (-1.28, -0.59), (-1.28, 0.22),
        (-0.67, 1.345))
TOP = ((0.58, 0.92), (0.83, 0.18), (0.83, -0.56), (0.49, -1.34), (-0.49, -1.34), (-0.83, -0.56), (-0.83, 0.18),
       (-0.58, 0.92))
LID = (-0.35, 0.42, -2.70, -1.82)            # the engine lid on the deck (x0, x1, y0, y1)

MOVING = ("Turret", "Gun", "Cupola", "CupolaHatch", "LoaderHatch", "DriverHatch", "RadioHatch", "EngineLid", "Track_L",
          "Track_R", "Sprocket_L", "Sprocket_R", "Idler_L", "Idler_R",
          *(f"Wheel_{s}{i}" for s in "LR" for i in range(1, len(WHEELS) + 1)))
PARENTS = {"Gun": "Turret", "Cupola": "Turret", "LoaderHatch": "Turret", "CupolaHatch": "Cupola",
           **{f"Slot_Crew_{i}": "Turret" for i in (1, 2, 3)}}


def along_y(u, v, d):
    """An outline (x, z), pushed along the vehicle."""
    return (u, d, v)


# ---- hull -----------------------------------------------------------------------------------------------------------
def solid(name, mat, outline, to3d, d0, d1):
    w = shop("Paint", "Inner")
    prism(w, mat, list(outline), to3d, d0, d1)
    return w.build(PREFIX + name, COLLECTION)[0]


def shell_solid(name, mat, xs, sp, grow):
    """Cross-section crossed with side outline, minus an arch round each end wheel (`grow` widens the arches)."""
    body = solid(name, mat, xs, along_y, -4.0, 4.0)
    V.boolean(body, solid("Tmp_" + name, mat, sp, along_x, -2.2, 2.2), "INTERSECT")
    cut = S.Cutters(A.ME)
    for y, z, r in ARCHES:
        for s in (-1, 1):
            x0, x1 = sorted((s * (0.99 - grow), s * 1.75))
            V.boolean(body, cut.prism(ngon(y, z, r + grow, 20), along_x, x0, x1), "DIFFERENCE")
    return body


def hull():
    body = shell_solid("Body", "Paint", HULL_X, HULL_Y, 0.0)
    V.boolean(body, shell_solid("Tmp_Inner", "Inner", V.inset(list(HULL_X), 0.06), V.inset(list(HULL_Y), 0.06), 0.06),
              "DIFFERENCE")
    cut = S.Cutters(A.ME)
    holes = [ngon(*TURRET, 1.02, 24)]
    holes += [rect(x - 0.31, x + 0.31, y - 0.21, y + 0.21, 0.06) for x, y in (DRIVER, RADIO)]
    holes += [rect(LID[0], LID[1], LID[2], LID[3], 0.05)]
    for outline in holes:
        V.boolean(body, cut.prism(outline, along_z, 1.90, 2.40), "DIFFERENCE")
    A.repaint_cuts(body)
    V.dissolve_extra(body)
    PIECES.append((body, V.check_object(body)))


# ---- exterior fittings ----------------------------------------------------------------------------------------------
def fenders(t, s):
    def bent(drop, x0, x1, inset=0.0):
        outline = [*((y, z - inset) for y, z in FENDER), *((y, z - drop) for y, z in FENDER[::-1])]
        prism(t, "Paint", outline, along_x, *sorted((s * x0, s * x1)))
    bent(0.06, 1.585, 1.93)
    bent(0.12, 1.90, 1.93, 0.02)                                                 # turned-down outer edge
    for y in (2.80, 1.70, 0.60, -0.55, -1.65, -2.75):                       # stiffeners
        t.box((s * 1.76, y, 1.668), (0.33, 0.04, 0.022), "Paint")
    for y in (2.40, 0.80, -0.80, -2.40):                                    # brackets under the fender
        t.bar((s * 1.60, y, 1.585), (s * 1.90, y, 1.575), (0.035, 0.035), "Under", chamfer=0.0)
    for y in (1.77, 0.50, -0.73, -1.96):                                    # the plate joints on the side wall
        t.box((s * 1.615, y, (SPONSON + 1.62) / 2), (0.03, 0.07, 1.62 - SPONSON - 0.04), "Paint")


def cables(t, s):
    """The tow cable laid along the side of the upper hull, with its eyes."""
    z, x = 1.90, 1.44
    t.tube([(s * x, 2.05, z), (s * x, 0.0, z), (s * x, -2.0, z), (s * (x - 0.02), -2.45, z + 0.02)], 0.022, "Under", sides=4)
    t.tube([(s * (x + 0.02), 2.05, z - 0.03), (s * (x + 0.02), -1.0, z - 0.03)], 0.018, "Under", sides=4)
    for y in (2.05, -2.45):
        t.tube([(s * x, y, z), (s * (x - 0.01), y - 0.10, z + 0.03), (s * (x - 0.05), y - 0.16, z + 0.05),
                (s * (x - 0.09), y - 0.10, z + 0.06), (s * (x - 0.05), y, z + 0.03)], 0.016, "Metal", sides=4)


def fittings():
    t = shop("Paint", "Under", "Metal", "Black", "Red", "Lens", "Gun")
    for s in (-1, 1):
        fenders(t, s)
        cables(t, s)
        # headlamp on the front corner
        t.cylinder((s * 1.46, 2.90, 1.78), 0.085, 0.13, "Under", sides=8, rot=(90, 0, 0))
        t.cylinder((s * 1.46, 2.97, 1.78), 0.058, 0.02, "Lens", sides=8, rot=(90, 0, 0))
        t.box((s * 1.46, 2.86, 1.69), (0.05, 0.08, 0.14), "Under")
        # tow lugs on the nose, beside the tracks
        prism(t, "Paint", [(3.261, 0.548), (3.358, 0.548), (3.083, 1.613), (2.986, 1.613)], along_x,
              *sorted((s * 0.895, s * 0.965)))                                        # leans with the nose plate
        t.tube([(s * 0.93, 3.237, 0.874), (s * 0.93, 3.338, 0.886), (s * 0.93, 3.423, 0.725), (s * 0.93, 3.394, 0.652),
                (s * 0.93, 3.299, 0.621)], 0.030, "Metal", sides=6)
        # tools on the front deck
        t.bar((s * 1.17, 1.60, DECK + 0.025), (s * 1.17, 2.02, DECK + 0.025), (0.035, 0.035), "Under", chamfer=0.0)
        t.bar((s * 1.17, 0.95, DECK + 0.025), (s * 1.17, 1.20, DECK + 0.025), (0.035, 0.035), "Metal", chamfer=0.0)
        # the fan grilles and their louvre blocks on the engine deck
        fx = 0.85 if s > 0 else -0.80
        ring(t, "Paint", [(0.30, DECK - 0.01), (0.36, DECK - 0.01), (0.36, DECK + 0.045), (0.30, DECK + 0.045)],
             (fx, FAN_Y), 16)
        t.cylinder((fx, FAN_Y, DECK + 0.01), 0.31, 0.03, "Black", sides=16)
        for k in range(3):
            a = math.radians(40 + 120 * k)
            t.bar((fx, FAN_Y, DECK + 0.034), (fx + 0.29 * math.cos(a), FAN_Y + 0.29 * math.sin(a), DECK + 0.034),
                  (0.04, 0.012), "Metal", chamfer=0.0)
        for y0, y1 in ((-1.76, -2.06), (-2.92, -3.27)):
            x0, x1 = sorted((s * 0.74, s * 1.27))
            t.box(((x0 + x1) / 2, (y0 + y1) / 2, DECK + 0.01), (x1 - x0, y0 - y1, 0.03), "Black")
            for k in range(1, 6):
                t.box(((x0 + x1) / 2, y0 - (y0 - y1) * k / 6, DECK + 0.034), (x1 - x0 - 0.04, 0.020, 0.025), "Paint")
            t.box((x0 + 0.01 if s > 0 else x1 - 0.01, (y0 + y1) / 2, DECK + 0.02), (0.02, y0 - y1, 0.04), "Paint")
        # exhausts: an armoured guard, the pipe up and its bent tip
        x = s * 0.41
        t.box((x, -3.52, 1.35), (0.50, 0.30, 0.50), "Paint", chamfer=0.03)
        for dx in (-0.20, 0.20):
            for dz in (-0.18, 0.18):
                t.cylinder((x + dx, -3.675, 1.35 + dz), 0.022, 0.02, "Metal", sides=6, rot=(90, 0, 0))
        t.tube([(x, -3.66, 1.55), (x, -3.66, 2.05), (x, -3.70, 2.13), (x, -3.78, 2.12), (x, -3.82, 2.02)], 0.055, "Under",
               sides=8)
        t.cylinder((x, -3.66, 1.62), 0.075, 0.12, "Paint", sides=8)
        t.cylinder((x, -3.50, 0.98), 0.045, 0.14, "Black", sides=6, rot=(90, 0, 0))
        # tool bars and a box on the rear plate
        t.tube([(s * 0.97 - 0.27, -3.565, 1.87), (s * 0.97 + 0.27, -3.565, 1.87)], 0.022, "Under", sides=6)
        t.tube([(s * 0.97 - 0.27, -3.545, 1.63), (s * 0.97 + 0.27, -3.545, 1.63)], 0.022, "Under", sides=6)
        t.box((s * 0.85, -3.31, 0.85), (0.22, 0.03, 0.22), "Paint", chamfer=0.01)
    t.box((-0.97, -3.57, 1.75), (0.40, 0.06, 0.36), "Gun", chamfer=0.01)
    t.cylinder((0.0, -3.30, 0.93), 0.24, 0.05, "Paint", sides=14, rot=(90, 0, 0))                  # round access plate
    t.cylinder((0.0, -3.33, 0.93), 0.09, 0.03, "Metal", sides=10, rot=(90, 0, 0))
    # the bow gun's ball dome and barrel
    t.lathe([(0.0, 0.20), (0.07, 0.19), (0.13, 0.14), (0.16, 0.06), (0.165, 0.0)], "Paint", sides=12, rot=(-37, 0, 0),
            pos=(0.60, 2.685, 1.819))                                                 # the dome sits square on the glacis
    t.cylinder((0.60, 2.999, 1.908), 0.022, 0.50, "Gun", sides=6, rot=(90, 0, 0))
    t.cylinder((0.60, 2.809, 1.908), 0.05, 0.10, "Paint", sides=6, rot=(90, 0, 0))
    # the driver's vision port with its visor
    t.cylinder((0.0, 2.779, 1.93), 0.075, 0.05, "Paint", sides=10, rot=(90, 0, 0))
    t.box((0.0, 2.799, 1.89), (0.06, 0.03, 0.025), "Black")
    t.box((0.0, 2.789, 1.80), (0.02, 0.02, 0.14), "Under")
    # the turret ring collar and belly plates
    ring(t, "Under", [(1.02, DECK - 0.01), (1.10, DECK - 0.01), (1.10, DECK + 0.034), (1.02, DECK + 0.034)], TURRET, 24)
    for x, y, wide, long in ((0.0, 1.20, 0.80, 0.60), (0.0, -0.40, 1.00, 0.70), (0.0, -2.50, 0.90, 0.70)):
        t.box((x, y, 0.532), (wide, long, 0.024), "Under", chamfer=0.05)
    built(t, "Trim")

    g = W.Workshop([("glass", "#9EC7DB")], 62)
    g.box((0.0, 2.804, 1.885), (0.05, 0.012, 0.018), "glass")
    T.glass(g, "DriverGlass")


# ---- hatches and the engine lid ---------------------------------------------------------------------------------------
def hatches():
    for name, (x, y), side in (("DriverHatch", DRIVER, -1), ("RadioHatch", RADIO, 1)):
        w = shop("Paint", "Metal")
        prism(w, "Paint", rect(x - 0.33, x + 0.33, y - 0.23, y + 0.23, 0.08), along_z, DECK + 0.020, DECK + 0.060)
        w.tube([(x - 0.08, y, DECK + 0.07), (x - 0.08, y, DECK + 0.12), (x + 0.08, y, DECK + 0.12), (x + 0.08, y, DECK + 0.07)],
               0.014, "Metal", sides=4)
        built(w, name, (x + side * 0.33, y, DECK + 0.04))

    x0, x1, y0, y1 = LID
    w = shop("Paint", "Metal")
    prism(w, "Paint", rect(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, 0.06), along_z, DECK + 0.020, DECK + 0.055)
    for y in (-2.03, -2.44):                                                # the two big round caps
        w.cylinder((0.07, y, DECK + 0.075), 0.20, 0.045, "Paint", sides=14)
        w.cylinder((0.07, y, DECK + 0.10), 0.08, 0.02, "Metal", sides=8)
    for y in (y0 + 0.30, y1 - 0.30):
        w.box((x1 + 0.01, y, DECK + 0.07), (0.04, 0.12, 0.03), "Metal")
    built(w, "EngineLid", (x1 + 0.02, (y0 + y1) / 2, DECK + 0.04))

    w = shop("Paint", "Metal")                                              # caps behind the lid
    for x, y, r in ((0.32, -3.06, 0.16), (-0.25, -3.06, 0.14)):
        w.cylinder((x, y, DECK + 0.03), r, 0.06, "Paint", sides=12)
        w.cylinder((x, y, DECK + 0.07), r * 0.5, 0.03, "Metal", sides=8)
    built(w, "Caps")


# ---- turret ---------------------------------------------------------------------------------------------------------
def turret_shell():
    w = shop("Paint", "Inner")
    z0 = DECK + 0.04
    low = [w.bm.verts.new((x, y, z0)) for x, y in FOOT]
    high = [w.bm.verts.new((x, y, ROOF)) for x, y in TOP]
    n = len(FOOT)
    for k in range(n):
        w.bm.faces.new((low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]))
    w.bm.faces.new(high[::-1])
    bmesh.ops.recalc_face_normals(w.bm, faces=w.bm.faces[:])
    ob, _ = w.build(PREFIX + "Turret", COLLECTION)
    m = ob.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset, m.material_offset = 0.06, -1.0, True, 1
    V.apply_modifiers(ob)
    cut = S.Cutters(A.ME)
    V.boolean(ob, cut.prism(ngon(*CUPOLA, 0.33, 12), along_z, ROOF - 0.3, ROOF + 0.3), "DIFFERENCE")
    V.boolean(ob, cut.prism(rect(LOADER[0] - 0.23, LOADER[0] + 0.23, LOADER[1] - 0.21, LOADER[1] + 0.21, 0.05), along_z,
                            ROOF - 0.3, ROOF + 0.3), "DIFFERENCE")
    V.boolean(ob, cut.box((-0.32, 0.32), (0.80, 1.60), (2.25, 2.90)), "DIFFERENCE")           # the gun's slot
    A.repaint_cuts(ob)
    V.dissolve_extra(ob)
    return ob


def face_point(s, u, v, out=0.0):
    """A point on the turret's rear-side face (s = 1 right, -1 left): u along it from the front, v up it (0 = ring)."""
    (fx0, fy0), (fx1, fy1) = FOOT[2], FOOT[3]
    (tx0, ty0), (tx1, ty1) = TOP[2], TOP[3]
    foot = (fx0 + (fx1 - fx0) * u, fy0 + (fy1 - fy0) * u)
    top = (tx0 + (tx1 - tx0) * u, ty0 + (ty1 - ty0) * u)
    z0 = DECK + 0.04
    x, y, z = foot[0] + (top[0] - foot[0]) * v, foot[1] + (top[1] - foot[1]) * v, z0 + (ROOF - z0) * v
    return (s * x, y, z)


def turret():
    ob = turret_shell()
    d = shop("Paint", "Under", "Metal", "Black", "Inner")
    ring(d, "Paint", [(0.30, ROOF - 0.01), (0.34, ROOF - 0.01), (0.34, ROOF + 0.025), (0.30, ROOF + 0.025)], CUPOLA, 12)
    lx, ly = LOADER
    for dx, dy, hx, hy in ((-0.25, 0, 0.03, 0.46), (0.25, 0, 0.03, 0.46), (0, -0.23, 0.50, 0.03), (0, 0.23, 0.50, 0.03)):
        d.box((lx + dx, ly + dy, ROOF + 0.012), (hx, hy, 0.034), "Paint")      # the loader's coaming
    for dx in (-0.14, 0.14):
        d.box((lx + dx, ly + 0.27, ROOF + 0.02), (0.05, 0.05, 0.05), "Metal")
    d.box((0.49, 0.43, ROOF + 0.05), (0.14, 0.14, 0.10), "Paint", chamfer=0.01)               # periscope blocks
    d.box((-0.60, 0.50, ROOF + 0.04), (0.12, 0.12, 0.08), "Paint", chamfer=0.01)
    d.cylinder((-0.32, 0.50, ROOF + 0.03), 0.10, 0.06, "Paint", sides=10)
    d.cylinder((0.67, -0.77, ROOF + 0.03), 0.11, 0.06, "Paint", sides=10)
    d.cylinder((-0.05, -1.00, ROOF + 0.02), 0.09, 0.04, "Paint", sides=10)
    for s in (-1, 1):                                                       # lifting eyes at the front corners
        x, y = s * 0.72, 0.62
        d.tube([(x, y - 0.05, ROOF - 0.04), (x, y - 0.05, ROOF + 0.05), (x, y + 0.05, ROOF + 0.05), (x, y + 0.05, ROOF - 0.04)],
               0.018, "Metal", sides=4)
    # the rear plate with its handle and the two bars beside it
    d.box((0.0, -1.555, 2.63), (0.62, 0.04, 0.56), "Paint", chamfer=0.04, rot=(-21.4, 0, 0))
    d.box((0.0, -1.585, 2.84), (0.18, 0.03, 0.03), "Metal", rot=(-21.4, 0, 0))
    for s in (-1, 1):
        d.box((s * 0.50, -1.50, 2.40), (0.28, 0.05, 0.07), "Paint", chamfer=0.01, rot=(-21.4, 0, 0))
    # turret basket, hung from the ring
    d.cylinder((TURRET[0], TURRET[1], 1.05), 0.80, 0.04, "Under", sides=16)
    for deg in (20, 160, 275):
        a = math.radians(deg)
        post = (TURRET[0] + 0.76 * math.cos(a), TURRET[1] + 0.76 * math.sin(a))
        d.bar((*post, 1.06), (*post, 2.15), (0.05, 0.05), "Under", chamfer=0.0)
    d.box((0.0, -1.05, 1.62), (0.70, 0.30, 0.40), "Under", chamfer=0.012)                     # radio in the bustle
    d.box((-0.55, 0.30, 2.18), (0.14, 0.30, 0.14), "Black", chamfer=0.012)                    # gunner's sight
    V.join(ob, [d.build(PREFIX + "Turret_Add", COLLECTION)[0]])
    V.set_origin(ob, (*TURRET, DECK))
    PIECES.append((ob, V.check_object(ob)))

    s = shop("Seat", "Metal")
    for x, y in ((-0.60, 0.35), (-0.35, -0.55), (0.56, -0.25)):             # gunner, commander, loader
        s.cylinder((x, y, 1.27), 0.035, 0.44, "Metal", sides=6)
        s.cylinder((x, y, 1.50), 0.16, 0.07, "Seat", sides=10)
        s.box((x, y - 0.19, 1.73), (0.26, 0.06, 0.20), "Seat", chamfer=0.015)
        s.bar((x, y - 0.12, 1.49), (x, y - 0.19, 1.65), (0.03, 0.03), "Metal", chamfer=0.0)
    built(s, "CrewSeats", parent="Turret")


def cupola():
    x, y = CUPOLA
    z = ROOF
    c = shop("Paint", "Under", "Black")
    ring(c, "Paint", [(0.30, z - 0.005), (0.47, z - 0.005), (0.47, z + 0.18), (0.40, z + 0.29), (0.32, z + 0.29),
                      (0.32, z + 0.22), (0.30, z + 0.16)], CUPOLA, 14)
    for k in range(8):                                      # frames of the vision slits
        a = 2 * math.pi * (k + 0.5) / 8
        c.box((x + 0.468 * math.cos(a), y + 0.468 * math.sin(a), z + 0.16), (0.17, 0.035, 0.07), "Black",
              rot=(0, 0, math.degrees(a) - 90))
    built(c, "Cupola", (x, y, z), parent="Turret")

    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        g.box((x + 0.484 * math.cos(a), y + 0.484 * math.sin(a), z + 0.16), (0.14, 0.012, 0.045), "glass",
              rot=(0, 0, math.degrees(a) - 90))
    T.glass(g, "CupolaGlass", parent="Cupola")

    h = shop("Paint", "Metal")
    prism(h, "Paint", ngon(x, y, 0.33, 14), along_z, z + 0.295, z + 0.335)
    prism(h, "Paint", ngon(x, y, 0.20, 12), along_z, z + 0.332, z + 0.362)
    h.tube([(x - 0.12, y - 0.30, z + 0.33), (x + 0.12, y - 0.30, z + 0.33)], 0.026, "Metal", sides=6)
    h.box((x, y + 0.10, z + 0.40), (0.20, 0.13, 0.08), "Paint", chamfer=0.015)              # its periscope
    built(h, "CupolaHatch", (x, y - 0.30, z + 0.315), parent="Cupola")

    lid = shop("Paint", "Metal")
    lx, ly = LOADER
    prism(lid, "Paint", rect(lx - 0.265, lx + 0.265, ly - 0.235, ly + 0.235, 0.06), along_z, ROOF + 0.030, ROOF + 0.065)
    lid.tube([(lx - 0.09, ly, ROOF + 0.07), (lx - 0.09, ly, ROOF + 0.115), (lx + 0.09, ly, ROOF + 0.115),
              (lx + 0.09, ly, ROOF + 0.07)], 0.014, "Metal", sides=4)
    built(lid, "LoaderHatch", (lx, ly - 0.25, ROOF + 0.05), parent="Turret")


def muzzle_brake():
    """Bell-shaped block (octagonal section): a short collar, a taper up to the full size, a blunt front. A square window
    goes through side to side, a trapezoid one through side to side and top to bottom."""
    z, k = GUN_Z, 1 / math.cos(math.radians(22.5))                  # k: flat half-size -> corner radius of the octagon
    m = MUZZLE
    w = shop("Gun", "Black")
    w.lathe([(m - 0.77, 0.13 * k), (m - 0.77, 0.15 * k), (m - 0.70, 0.15 * k), (m - 0.70, 0.17 * k), (m - 0.60, 0.17 * k),
             (m - 0.36, 0.235 * k), (m - 0.08, 0.235 * k), (m - 0.03, 0.215 * k), (m, 0.19 * k)], "Gun", sides=8,
            rot=(-90, 0, 0), pos=(0, 0, z))
    ob = w.build(PREFIX + "Brake", COLLECTION)[0]
    cut = S.Cutters(A.ME)
    wide = (-0.6, 0.6)
    square = [(m - 0.254, z - 0.082), (m - 0.095, z - 0.082), (m - 0.095, z + 0.082), (m - 0.254, z + 0.082)]
    trap = [(m - 0.51, z - 0.06), (m - 0.37, z - 0.097), (m - 0.37, z + 0.097), (m - 0.51, z + 0.06)]
    top = [(0.06, m - 0.51), (0.097, m - 0.37), (-0.097, m - 0.37), (-0.06, m - 0.51)]            # plan outline (x, y)
    V.boolean(ob, cut.prism(square, along_x, *wide), "DIFFERENCE")
    V.boolean(ob, cut.prism(trap, along_x, *wide), "DIFFERENCE")
    V.boolean(ob, cut.prism(top, along_z, z - 0.6, z + 0.6), "DIFFERENCE")
    names = [mt.name.split(".")[0] for mt in ob.data.materials]
    if V.CUTTER_MAT[0] in names:                                    # the walls of the windows are the brake's steel
        i = names.index(V.CUTTER_MAT[0])
        for f in ob.data.polygons:
            if f.material_index == i:
                f.material_index = names.index("Gun")
        ob.data.materials.pop(index=i)
    V.dissolve_extra(ob)
    return ob


def gun():
    z = GUN_Z
    g = shop("Paint", "Metal", "Black", "Under", "Gun")
    g.lathe([(0.95, 0.40), (1.40, 0.40), (1.50, 0.31), (2.07, 0.17), (2.10, 0.178), (2.76, 0.178), (2.78, 0.125),
             (4.48, 0.125)], "Paint", sides=12, rot=(-90, 0, 0), pos=(0, 0, z))
    g.cylinder((0, MUZZLE + 0.002, z), 0.085, 0.008, "Black", sides=8, rot=(90, 0, 0))               # the bore
    for x in (-0.20, 0.20):                                                                 # the mantlet's sighting ports
        g.cylinder((x, 1.405, z + 0.09), 0.022, 0.012, "Black", sides=6, rot=(90, 0, 0))
    g.box((0, 0.55, z), (0.34, 0.90, 0.30), "Metal", chamfer=0.03)                           # breech
    g.box((0, 0.05, z), (0.22, 0.12, 0.22), "Under")
    for x in (-0.22, 0.22):                                                                 # recoil guard
        g.bar((x, 0.90, z - 0.07), (x, 0.0, z - 0.07), (0.03, 0.04), "Under", chamfer=0.0)
    brake = muzzle_brake()
    built(g, "Gun", (0, TRUNNION, z), parent="Turret")
    V.join(PIECES[-1][0], [brake])
    PIECES[-1] = (PIECES[-1][0], V.check_object(PIECES[-1][0]))


# ---- running gear ---------------------------------------------------------------------------------------------------
def track_path():
    """Closed centre line of a track: round the sprocket and idler, flat on the ground, resting on the road wheels."""
    pts = []
    for (y, z), r in (((WHEELS[0][0], ROAD_Z), ROAD_Z - 0.032), ((WHEELS[-1][0], ROAD_Z), ROAD_Z - 0.032),
                      (SPROCKET, 0.425), (IDLER, 0.40)):
        pts += ngon(y, z, r, 48)
    outline = A.hull_2d(pts)
    top = ROAD_Z + BIG_R + 0.050
    rest = []
    for i, (y, _) in enumerate(WHEELS):
        rest.append((y, top))
        if i + 1 < len(WHEELS):
            rest.append(((y + WHEELS[i + 1][0]) / 2, top - 0.012))
    path = []
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        path.append(a)
        if math.dist(a, b) > 3.0 and (a[1] + b[1]) / 2 > 0.8:
            path += rest
    return A.resample(path)


def road_wheel(s, name, y, big):
    """A steel wheel with its rubber tyre and a bolt ring; the big ones run on the outer half of the track."""
    r = BIG_R if big else SMALL_R
    x = BIG_X if big else SMALL_X
    w = shop("Rubber", "Paint", "Metal")
    turn = (0, 90 * s, 0)                                          # lathe axis pointing out of the vehicle
    pos = (s * x, y, ROAD_Z)
    hw = WHEEL_W / 2
    w.lathe([(-hw, r - 0.05), (-hw + 0.02, r), (hw - 0.02, r), (hw, r - 0.05)], "Rubber", sides=14, rot=turn, pos=pos)
    w.lathe([(-hw + 0.01, r - 0.04), (hw - 0.01, r - 0.04), (hw - 0.03, r * 0.55), (hw + 0.02, r * 0.30), (hw + 0.04, 0.0)],
            "Paint", sides=14, rot=turn, pos=pos)
    for k in range(8):
        a = 2 * math.pi * k / 8
        w.cylinder((s * (x + hw + 0.03 + (0.0 if s > 0 else 0.0)), y + 0.52 * r * math.cos(a), ROAD_Z + 0.52 * r * math.sin(a)),
                   0.024, 0.014, "Metal", sides=4, rot=turn)
    built(w, name, (s * x, y, ROAD_Z))


def running_gear():
    teeth = []
    for k in range(12):                                            # sprocket outline: flat teeth
        for da, r in ((0.0, 0.385), (0.30, 0.425), (0.62, 0.425)):
            a = 2 * math.pi * (k + da) / 12
            teeth.append((r * math.cos(a), r * math.sin(a)))
    arms = shop("Under", "Metal", "Paint", "Rubber")
    for s, letter in ((-1, "L"), (1, "R")):
        w = shop("Track", "Pad")
        A.links(w, s * TRACK_X, *track_path())
        built(w, "Track_" + letter, (s * TRACK_X, 0.0, 0.7))
        for i, (y, big) in enumerate(WHEELS, 1):
            road_wheel(s, f"Wheel_{letter}{i}", y, big)
            x = BIG_X if big else SMALL_X
            arms.cylinder((s * (0.98 + (x - 0.125 - 0.98) / 2), y, ROAD_Z), 0.07, x - 0.125 - 0.98, "Metal", sides=8,
                          rot=(0, 90, 0))                                                    # axle from the hull
            arms.cylinder((s * 1.01, y, ROAD_Z), 0.11, 0.07, "Under", sides=10, rot=(0, 90, 0))
        for y, z in (SPROCKET, IDLER):
            arms.cylinder((s * 1.13, y, z), 0.12, 0.28, "Under", sides=8, rot=(0, 90, 0))
        A.spoked(s, "Sprocket_" + letter, SPROCKET, teeth)
        A.spoked(s, "Idler_" + letter, IDLER, ngon(0, 0, 0.37, 16))
    built(arms, "Suspension")


# ---- hull interior --------------------------------------------------------------------------------------------------
def interior():
    p = shop("Inner", "Metal", "Black", "Under", "Brass", "Red")
    p.box((0, -1.40, 1.215), (2.60, 0.05, 1.27), "Inner")                                    # engine bulkhead
    p.box((-0.60, 2.72, 1.15), (0.50, 0.07, 0.24), "Black", rot=(-40, 0, 0))                  # instruments
    for dx in (-0.85, -0.35):                                                               # steering levers
        p.tube([(dx, 2.38, 0.60), (dx, 2.22, 1.10), (dx, 2.10, 1.24)], 0.020, "Metal")
    for dx in (-0.72, -0.48):
        p.box((dx, 2.50, 0.66), (0.10, 0.18, 0.03), "Metal", rot=(35, 0, 0))                 # pedals
    for sx in (-1, 1):                                                                      # shell racks along the sides
        p.box((sx * 1.18, 0.20, 0.78), (0.42, 1.30, 0.05), "Under")
        for i in range(2):
            for j in range(6):
                x, y = sx * (1.08 + i * 0.16), -0.35 + j * 0.19
                p.cylinder((x, y, 1.05), 0.062, 0.56, "Brass", sides=6)
                p.cylinder((x, y, 1.38), 0.040, 0.12, "Under", sides=4)
    p.cylinder((0.20, 0.30, 0.78), 0.07, 0.40, "Red", sides=8)                              # extinguisher
    built(p, "Interior")

    s = shop("Seat", "Metal")
    for x in (-0.60, 0.67):                                                                 # driver and radio operator
        s.box((x, 1.76, 0.78), (0.20, 0.22, 0.32), "Metal")
        s.box((x, 1.78, 1.00), (0.40, 0.40, 0.09), "Seat", chamfer=0.025)
        s.box((x, 1.56, 1.28), (0.38, 0.09, 0.46), "Seat", chamfer=0.02, rot=(8, 0, 0))
    built(s, "Seats")

    e = shop("Engine", "Metal", "Black", "Red")                    # engine, gearbox and the fans' radiators
    e.box((0, -2.25, 1.05), (1.60, 1.40, 0.80), "Engine", chamfer=0.08)
    for x in (-0.36, 0.36):
        e.box((x, -2.25, 1.55), (0.36, 1.30, 0.18), "Metal", chamfer=0.04)
        for k in range(6):
            e.cylinder((x, -2.80 + k * 0.22, 1.67), 0.036, 0.07, "Black", sides=6)
    e.box((0, -3.00, 1.00), (1.30, 0.40, 0.50), "Engine", chamfer=0.09)                      # gearbox / final drive
    for s_, fx in ((1, 0.85), (-1, -0.80)):                                                 # radiators under the fans
        e.box((fx, FAN_Y, 1.90), (0.74, 0.74, 0.14), "Black")
        e.cylinder((fx, FAN_Y, 1.82), 0.26, 0.08, "Metal", sides=12)
    e.tube([(0.5, -2.85, 1.40), (0.62, -3.10, 1.40), (0.45, -3.28, 1.50)], 0.045, "Red", sides=6)
    e.tube([(-0.5, -2.85, 1.40), (-0.62, -3.10, 1.40), (-0.45, -3.28, 1.50)], 0.045, "Red", sides=6)
    built(e, "Engine")

    V.empty("Cam_Driver", (DRIVER[0], DRIVER[1] - 0.10, 1.70), None, COLLECTION)
    for i, pos in enumerate(((-0.60, 0.35, 1.48), (-0.35, -0.55, 1.48), (0.56, -0.25, 1.48)), 1):
        V.empty(f"Slot_Crew_{i}", pos, None, COLLECTION)


# ---- the camouflage ---------------------------------------------------------------------------------------------------
def camouflage():
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(PREFIX): o for o, _ in PIECES if not o.name.endswith("Glass")}
    done = paint.textured(types.SimpleNamespace(OUT=OUT), pieces, {"Paint": "tex_camo"})
    return done + [(o, r) for o, r in PIECES if o.name.endswith("Glass")]


# ---- checks ---------------------------------------------------------------------------------------------------------
def clipping():
    trees = {o.name.removeprefix(PREFIX): A.tree(o) for o, _ in PIECES}
    gear = [n for n in trees if n.startswith(("Wheel_", "Sprocket_", "Idler_"))]
    pairs = [(g, other) for g in gear for other in ("Body", "Trim")]
    pairs += [(g, other) for g in gear if g.startswith("Wheel_") for other in ("Track_L", "Track_R")]
    pairs += [(a, b) for i, a in enumerate(gear) for b in gear[i + 1:]]
    pairs += [(t, other) for t in ("Track_L", "Track_R") for other in ("Body", "Trim", "Suspension")]
    pairs += [("Engine", other) for other in ("Body", "Interior", "EngineLid")]
    pairs += [("Seats", "Body"), ("Seats", "Interior"), ("CrewSeats", "Interior"), ("CrewSeats", "Gun"),
              ("CrewSeats", "Engine"), ("Turret", "Body"), ("Turret", "Trim"), ("Turret", "Interior"),
              ("Gun", "Body"), ("Gun", "Trim"), ("DriverHatch", "Trim"), ("RadioHatch", "Trim"), ("EngineLid", "Trim"),
              ("EngineLid", "Caps"), ("Caps", "Trim"), ("Cupola", "LoaderHatch"), ("Suspension", "Interior")]
    bad = []
    for a, b in pairs:
        if a in trees and b in trees:
            n = len(trees[a].overlap(trees[b]))
            if n:
                bad.append((a, b, n))
    print("CLIP", bad)


def see_through():
    """Under every open hatch and deck grille there is a floor or machinery, never the ground."""
    open_ = [T.piece(n) for n in ("DriverHatch", "RadioHatch", "CupolaHatch", "LoaderHatch", "EngineLid")]
    for o in open_:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, (x, y), reach in (("driver", DRIVER, 0.20), ("radio", RADIO, 0.20), ("cupola", CUPOLA, 0.26),
                                ("loader", LOADER, 0.18), ("lid", (0.04, -2.26), 0.30)):
        bad = 0
        for i in range(11):
            for j in range(11):
                at = (x + (i / 5 - 1) * reach, y + (j / 5 - 1) * reach, 3.9)
                hit, where, *_ = bpy.context.scene.ray_cast(dg, at, (0, 0, -1))
                bad += not hit or where.z < 0.45
        print("SEE-THROUGH", name, bad)
    for o in open_:
        o.hide_set(False)


POSES = (("Turret", (0, 0, 1), 28), ("Gun", (1, 0, 0), 8), ("DriverHatch", (0, 1, 0), -100),
         ("RadioHatch", (0, 1, 0), 100), ("CupolaHatch", (1, 0, 0), 100), ("LoaderHatch", (1, 0, 0), 100),
         ("EngineLid", (0, 1, 0), 95))
# the sheet's views (x, y, width, height in sheet pixels) and the camera that frames the model the same way
PX = 71.0                                    # sheet pixels per metre
OVERLAYS = (("side", (30, 100, 680, 290), (-14, (415.5 - 370) / PX, (370 - 245) / PX), (90, 0, -90)),
            ("front", (740, 100, 360, 290), (0.0, 14, (369.3 - 245) / PX), (90, 0, 180)),
            ("rear", (740, 490, 360, 290), (0.0, -14, (749.3 - 635) / PX), (90, 0, 0)),
            ("top", (30, 470, 680, 300), (0.0, (415.5 - 370) / PX, 14), (0, 0, -90)))


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    # point the shared helpers at this vehicle
    A.PREFIX, A.COLLECTION, A.CELLS, A.OUT = PREFIX, COLLECTION, CELLS, OUT
    A.ME = types.SimpleNamespace(PREFIX=PREFIX, COLLECTION=COLLECTION)
    A.TRACK_X, A.TRACK_W, A.PITCH = TRACK_X, TRACK_W, 0.22
    T.PREFIX, T.OUT, T.PX, T.BURNT = PREFIX, OUT, PX, False
    T.POSES, T.OVERLAYS = POSES, OVERLAYS
    V.collection(COLLECTION)
    hull()
    fittings()
    hatches()
    turret()
    cupola()
    gun()
    running_gear()
    interior()
    PIECES[:] = camouflage()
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
    T.review()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "tank_work.blend"))
    if STAGE >= 8:
        import sedan_export                                        # changes the scene: last
        me = types.SimpleNamespace(**{**vars(A), **globals()})
        sedan_export.run(me, "vehicle_tank_c", MOVING, root="tank", parents=PARENTS)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":
    main()
