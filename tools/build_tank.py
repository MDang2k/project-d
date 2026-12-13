"""Medium tank (vehicle_tank_a), built from the designer's four-view sheet: hollow hull with a driver's station and a
real engine bay, a turning turret with its basket and crew seats, an elevating gun, roof hatches, engine deck lids,
fender stowage boxes and the running gear (tracks as separate links, five road wheels a side, sprockets, idlers).

Run from the repo root:   blender -b --factory-startup -P tools/build_tank.py [-- <stage> [<variant>]]
Writes the work .blend and review renders to .superpowers/vehicle-work/tank/ (tank_burnt/ for the wreck, not
committed). Stage 8 also writes the game files (sedan_export.py). Variants: a (default), burnt (the wreck,
tank_burnt.py).

Shares the shape helpers, track links and spoked wheels of build_apc.py, pointed at this vehicle's prefix, colours and
sizes. Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the
hull (the gun overhangs the front).
"""
import math
import os
import sys
import types

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apc as A  # noqa: E402  (shape helpers; puts vehicle_lib on the path)
import sedan_trim  # noqa: E402
import tank_burnt  # noqa: E402

base, V, S, W = A.base, A.V, A.S, A.W
ngon, ring, prism, rect = A.ngon, A.ring, A.prism, A.base_rect
along_x, along_z = A.along_x, A.along_z
shop, built = A.shop, A.built

STAGE = A.STAGE
BURNT = len(base.ARGS) > 1 and base.ARGS[1] == "burnt"
OUT = os.path.join(A.ROOT, ".superpowers", "vehicle-work", "tank_burnt" if BURNT else "tank")
PREFIX, COLLECTION = "TNK_", "Vehicle Tank"
PX = 83.0                                    # sheet pixels per metre (hull 6.4 m, 3.3 m wide)
CELLS = {"Paint": (3, 0), "Inner": (10, 0), "Under": (3, 1), "Rubber": (11, 0), "Track": (5, 2), "Pad": (5, 0),
         "Metal": (6, 0), "Gun": (5, 1), "Engine": (6, 1), "Seat": (13, 1), "Red": (12, 0), "Lens": (10, 2),
         "Black": (15, 1), "Brass": (0, 3)}
if BURNT:
    CELLS.update(tank_burnt.CELLS)
A.PREFIX, A.COLLECTION, A.CELLS, A.OUT = PREFIX, COLLECTION, CELLS, OUT
A.ME = types.SimpleNamespace(PREFIX=PREFIX, COLLECTION=COLLECTION)
PIECES = A.PIECES

TRACK_X = 1.33
A.TRACK_X, A.TRACK_W, A.PITCH = TRACK_X, 0.56, 0.18
HALF, DECK = 1.00, 1.66                      # hull half width and deck height
ROAD_R, ROAD_Z = 0.405, 0.465
ROAD_Y = (1.90, 0.845, -0.05, -0.955, -1.84)
SPROCKET = (-2.64, 0.79)                     # (y, z): rear drive
IDLER = (2.72, 0.81)
TURRET = (0.0, 0.05)                         # ring centre
DRIVER = (-0.53, 1.59)
COMMANDER = (-0.39, -0.34)                   # turret hatch, driver's side
LOADER = (0.47, -0.34)                       # turret hatch with the machine gun
GUN_Z, TRUNNION = 2.04, 1.20
MUZZLE = 4.41

# turret cross-sections, bottom to top: (z, half width, front y, back y)
SECTIONS = ((1.68, 1.08, 1.18, -1.00), (1.82, 1.18, 1.33, -1.20), (2.08, 1.08, 1.27, -1.12),
            (2.28, 0.92, 1.10, -0.95), (2.39, 0.66, 0.78, -0.70), (2.44, 0.28, 0.35, -0.30))
FENDER = ((3.20, 0.99), (2.80, 1.34), (-2.72, 1.34), (-3.20, 0.99))
# stowage boxes on the fenders: name, side, front y, back y
BOXES = (("R1", 1, 1.77, 0.94), ("R2", 1, -0.67, -1.49), ("R3", 1, -1.61, -2.43),
         ("L1", -1, 1.79, 0.85), ("L2", -1, -1.71, -2.47))
HULL = ((-2.82, 0.45), (2.50, 0.45), (3.02, 1.02), (1.95, DECK), (-2.80, DECK), (-2.95, 1.15))
CAVITY = ((-2.74, 0.51), (2.46, 0.51), (2.90, 1.02), (1.92, DECK - 0.06), (-2.72, DECK - 0.06), (-2.86, 1.14))

MOVING = ("Turret", "Gun", "MG", "CommanderHatch", "LoaderHatch", "DriverHatch", "EnginePlate_L", "EnginePlate_C",
          "EnginePlate_R", "Grille_L", "Grille_R", "Track_L", "Track_R", "Sprocket_L", "Sprocket_R", "Idler_L", "Idler_R",
          *(f"Box_{b[0]}" for b in BOXES), *(f"Wheel_{s}{i}" for s in "LR" for i in range(1, 6)))
PARENTS = {"Gun": "Turret", "MG": "Turret", "CommanderHatch": "Turret", "LoaderHatch": "Turret",
           **{f"Slot_Crew_{i}": "Turret" for i in (1, 2, 3)}}


def piece(name):
    return bpy.data.objects[PREFIX + name]


def glass(w, name, parent=None):
    built(w, name, parent=parent).data.materials[0] = sedan_trim.glass_material()


# ---- hull -----------------------------------------------------------------------------------------------------------
def hull():
    a = shop("Paint", "Inner")
    prism(a, "Paint", list(HULL), along_x, -HALF, HALF)
    body, _ = a.build(PREFIX + "Body", COLLECTION)
    b = shop("Paint", "Inner")
    prism(b, "Inner", list(CAVITY), along_x, -(HALF - 0.06), HALF - 0.06)
    inner, _ = b.build(PREFIX + "Tmp_Inner", COLLECTION)
    V.boolean(body, inner, "DIFFERENCE")
    cut = S.Cutters(A.ME)
    holes = [ngon(*TURRET, 0.91, 24), ngon(*DRIVER, 0.22, 10)]
    holes += [rect(x0, x1, -1.70, -1.12, 0.05) for x0, x1 in ((-0.85, -0.45), (-0.36, 0.36), (0.41, 0.85))]
    holes += [rect(x0, x1, -2.62, -1.84, 0.03) for x0, x1 in ((-0.85, -0.06), (0.06, 0.85))]
    for outline in holes:
        V.boolean(body, cut.prism(outline, along_z, DECK - 0.12, DECK + 0.12), "DIFFERENCE")
    A.repaint_cuts(body)
    V.dissolve_extra(body)
    PIECES.append((body, V.check_object(body)))


# ---- exterior fittings ----------------------------------------------------------------------------------------------
def glacis_z(y):
    return 1.02 + (3.02 - y) * 0.598


def fenders(t, s):
    def bent(drop, x0, x1):
        outline = [*FENDER, *((y, z - drop) for y, z in FENDER[::-1])]
        prism(t, "Paint", outline, along_x, *sorted((s * x0, s * x1)))
    bent(0.045, 0.99, 1.66)
    bent(0.095, 1.635, 1.668)                                              # rolled outer edge
    for x in (1.16, 1.33, 1.50):                                           # ridges on the front flap
        t.bar((s * x, 3.17, 1.03), (s * x, 2.86, 1.30), (0.04, 0.035), "Paint", chamfer=0.0)
    t.box((s * 1.31, -3.18, 0.93), (0.66, 0.03, 0.13), "Black", rot=(35, 0, 0))          # rubber mud flaps
    for y in (2.30, 0.84, -0.60, -1.56, -2.56):                            # brackets under the fender
        t.bar((s * 0.99, y, 1.17), (s * 1.50, y, 1.285), (0.03, 0.03), "Under", chamfer=0.0)


def fittings():
    t = shop("Paint", "Under", "Metal", "Black", "Red", "Lens")
    for s in (-1, 1):
        fenders(t, s)
        # towing hooks on the nose and the rear plate
        t.box((s * 0.50, 2.78, 0.76), (0.10, 0.12, 0.16), "Paint", chamfer=0.02, rot=(-42, 0, 0))
        t.tube([(s * 0.50, 2.80, 0.80), (s * 0.50, 2.94, 0.76), (s * 0.50, 2.93, 0.66), (s * 0.50, 2.83, 0.65)], 0.028,
               "Metal", sides=6)
        t.box((s * 0.50, -2.90, 0.82), (0.11, 0.09, 0.18), "Paint", chamfer=0.02)
        t.tube([(s * 0.50, -2.93, 0.88), (s * 0.50, -3.04, 0.84), (s * 0.50, -3.04, 0.74), (s * 0.50, -2.92, 0.72)], 0.028,
               "Metal", sides=6)
        # final drive covers
        t.cylinder((s * 1.00, SPROCKET[0], SPROCKET[1]), 0.25, 0.09, "Paint", sides=12, rot=(0, 90, 0))
        # fuel drums on the rear plate, with their straps and cradles
        t.cylinder((s * 0.57, -3.07, 1.64), 0.255, 0.66, "Paint", sides=14, rot=(0, 90, 0))
        for x in (0.40, 0.74):
            t.cylinder((s * x, -3.07, 1.64), 0.268, 0.045, "Under", sides=14, rot=(0, 90, 0))
            t.bar((s * x, -2.84, 1.30), (s * x, -3.08, 1.37), (0.05, 0.05), "Under", chamfer=0.0)
            t.bar((s * x, -2.78, 1.60), (s * x, -2.86, 1.64), (0.05, 0.05), "Under", chamfer=0.0)
    # headlamps in their guard, on the right of the front plate
    for x in (0.41, 0.66):
        t.cylinder((x, 2.45, 1.46), 0.105, 0.13, "Paint", sides=10, rot=(90, 0, 0))
        t.cylinder((x, 2.52, 1.46), 0.080, 0.02, "Lens", sides=10, rot=(90, 0, 0))
    t.box((0.535, 2.40, 1.37), (0.46, 0.14, 0.08), "Paint", chamfer=0.015)
    t.tube([(0.27, 2.58, glacis_z(2.58) - 0.02), (0.27, 2.55, 1.60), (0.80, 2.55, 1.60), (0.80, 2.58, glacis_z(2.58) - 0.02)],
           0.018, "Paint", sides=4)
    # splash board across the front plate
    prism(t, "Paint", [(2.75, glacis_z(2.75) - 0.02), (2.72, glacis_z(2.72) - 0.02), (2.78, glacis_z(2.78) + 0.09),
                       (2.81, glacis_z(2.78) + 0.09)], along_x, -0.96, 0.96)
    # driver's periscope housings
    for x in (-0.40, -0.67):
        t.box((x, 1.925, DECK + 0.045), (0.19, 0.09, 0.09), "Paint", chamfer=0.012)
    # tow cable from the front plate to the right fender
    t.tube([(0.86, 2.55, 1.32), (0.92, 2.36, 1.44), (0.96, 2.15, 1.57), (1.12, 2.02, 1.37), (1.36, 1.92, 1.37)], 0.022,
           "Under", sides=5)
    t.tube([(0.98, 2.72, 1.37), (1.55, 2.20, 1.37)], 0.016, "Under", sides=4)
    t.tube([(-0.98, 2.72, 1.37), (-1.50, 2.24, 1.37)], 0.016, "Under", sides=4)
    # narrow fuel tanks and the exhaust box on the fenders
    t.box((1.40, 0.12, 1.455), (0.27, 1.27, 0.23), "Paint", chamfer=0.03)
    t.box((-1.40, -0.40, 1.455), (0.25, 1.20, 0.23), "Paint", chamfer=0.03)
    t.box((-1.32, -1.36, 1.49), (0.62, 0.50, 0.30), "Paint", chamfer=0.035)
    t.box((-1.645, -1.36, 1.43), (0.03, 0.40, 0.11), "Black")
    for k in range(4):
        t.box((-1.34, -1.20 - k * 0.11, 1.645), (0.46, 0.03, 0.018), "Under")
    # turret ring collar, deck frames and belly plates
    ring(t, "Under", [(0.91, DECK - 0.01), (0.99, DECK - 0.01), (0.99, DECK + 0.014), (0.91, DECK + 0.014)], TURRET, 24)
    t.box((0.0, -1.78, DECK + 0.005), (1.82, 0.05, 0.02), "Under")
    t.box((0.0, -2.69, DECK + 0.005), (1.82, 0.07, 0.025), "Under")
    for x, y, wide, long in ((0.30, 1.30, 0.60, 0.55), (-0.35, -0.30, 0.50, 0.50), (0.20, -1.75, 0.65, 0.45)):
        t.box((x, y, 0.442), (wide, long, 0.024), "Under", chamfer=0.05)
    built(t, "Trim")

    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for x in (-0.40, -0.67):
        g.box((x, 1.975, DECK + 0.055), (0.13, 0.012, 0.045), "glass")
    glass(g, "DriverGlass")


def boxes():
    """Stowage boxes on the fenders: an open tray and a lid hinged along its outer edge."""
    for name, s, y0, y1 in BOXES:
        mid, long = (y0 + y1) / 2, y0 - y1
        w = shop("Paint", "Inner")
        w.box((s * 1.295, mid, 1.35), (0.47, long - 0.03, 0.022), "Inner")
        for x in (1.07, 1.52):
            w.box((s * x, mid, 1.44), (0.024, long - 0.02, 0.20), "Paint")
        for y in (y0 - 0.022, y1 + 0.022):
            w.box((s * 1.295, y, 1.44), (0.425, 0.024, 0.19), "Paint")
        built(w, f"BoxTray_{name}")
        lid = shop("Paint", "Metal")
        lid.box((s * 1.295, mid, 1.558), (0.49, long, 0.036), "Paint", chamfer=0.008)
        for k in (-1, 1):
            lid.bar((s * 1.10, mid - k * (long / 2 - 0.08), 1.578), (s * 1.49, mid + k * (long / 2 - 0.08), 1.578),
                    (0.022, 0.014), "Paint", chamfer=0.0)
        lid.cylinder((s * 1.295, mid, 1.585), 0.045, 0.012, "Paint", sides=8)
        for y in (y0 - 0.16, y1 + 0.16):
            lid.box((s * 1.05, y, 1.545), (0.03, 0.06, 0.07), "Metal")
        built(lid, f"Box_{name}", (s * 1.54, mid, 1.56))


# ---- deck lids and driver's hatch -----------------------------------------------------------------------------------
def lids():
    for name, x0, x1 in (("L", -0.87, -0.43), ("C", -0.38, 0.38), ("R", 0.39, 0.87)):
        w = shop("Paint", "Metal")
        prism(w, "Paint", rect(x0, x1, -1.72, -1.10, 0.07), along_z, DECK + 0.002, DECK + 0.032)
        for x in (x0 + 0.10, x1 - 0.10):
            w.box((x, -1.71, DECK + 0.042), (0.06, 0.09, 0.024), "Metal")
        w.box(((x0 + x1) / 2, -1.16, DECK + 0.044), (0.10, 0.03, 0.025), "Metal")
        built(w, "EnginePlate_" + name, ((x0 + x1) / 2, -1.72, DECK + 0.03))
    for s, name in ((-1, "L"), (1, "R")):
        x0, x1 = sorted((s * 0.04, s * 0.87))
        w = shop("Paint", "Black", "Under")
        S.band(w, "Paint", rect(x0, x1, -2.65, -1.81, 0.03), rect(x0 + 0.05, x1 - 0.05, -2.60, -1.86, 0.02), along_z,
               DECK + 0.002, DECK + 0.034)
        for k in range(5):                                          # long louvres, then short ones at the back
            x = x0 + 0.11 + k * 0.153
            w.box((x, -2.12, DECK + 0.018), (0.075, 0.48, 0.022), "Under", rot=(0, 18 * s, 0))
        w.box(((x0 + x1) / 2, -2.38, DECK + 0.018), (x1 - x0 - 0.08, 0.05, 0.028), "Paint")
        for k in range(3):
            w.box(((x0 + x1) / 2, -2.45 - k * 0.058, DECK + 0.016), (x1 - x0 - 0.09, 0.026, 0.020), "Black")
        built(w, "Grille_" + name, (s * 0.87, -2.23, DECK + 0.03))

    x, y = DRIVER
    w = shop("Paint", "Metal")
    prism(w, "Paint", ngon(x, y, 0.255, 10), along_z, DECK + 0.018, DECK + 0.062)
    w.box((x - 0.20, y - 0.20, DECK + 0.04), (0.14, 0.14, 0.045), "Paint", chamfer=0.012, rot=(0, 0, 45))
    w.tube([(x - 0.09, y + 0.05, DECK + 0.06), (x - 0.09, y + 0.05, DECK + 0.10), (x + 0.09, y + 0.05, DECK + 0.10),
            (x + 0.09, y + 0.05, DECK + 0.06)], 0.014, "Metal", sides=4)
    built(w, "DriverHatch", (x - 0.22, y - 0.22, DECK + 0.04))


# ---- turret ---------------------------------------------------------------------------------------------------------
def section(z):
    for a, b in zip(SECTIONS, SECTIONS[1:]):
        if z <= b[0]:
            t = max(0.0, (z - a[0]) / (b[0] - a[0]))
            return tuple(p + (q - p) * t for p, q in zip(a, b))
    return SECTIONS[-1]


def skin(z, deg, out=0.0):
    """A point on the turret's side at height z, deg round from +X (90 = front), out metres off the surface."""
    _, half, front, back = section(z)
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    long = front - TURRET[1] if s > 0 else TURRET[1] - back
    return (TURRET[0] + (half + out) * c, TURRET[1] + (long + out) * s, z)


def turret_shell():
    w = shop("Paint", "Inner")
    n = 16
    rows = [[w.bm.verts.new(skin(z, 90 + 360 / n * (k + 0.5))) for k in range(n)] for z, *_ in SECTIONS]
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            w.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    w.bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(w.bm, faces=w.bm.faces[:])
    ob, _ = w.build(PREFIX + "Turret", COLLECTION)
    m = ob.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset, m.material_offset = 0.05, -1.0, True, 1
    V.apply_modifiers(ob)
    cut = S.Cutters(A.ME)
    for centre, r in ((COMMANDER, 0.29), (LOADER, 0.26)):
        V.boolean(ob, cut.prism(ngon(*centre, r, 10), along_z, 2.05, 2.80), "DIFFERENCE")
    V.boolean(ob, cut.box((-0.21, 0.21), (0.80, 1.80), (1.85, 2.23)), "DIFFERENCE")          # the gun's slot
    A.repaint_cuts(ob)
    V.dissolve_extra(ob)
    return ob


def turret():
    ob = turret_shell()
    d = shop("Paint", "Under", "Metal", "Black", "Inner", "Lens")
    for centre, r in ((COMMANDER, 0.29), (LOADER, 0.26)):                                   # hatch rings
        ring(d, "Paint", [(r, 2.18), (r + 0.085, 2.18), (r + 0.075, 2.46), (r + 0.045, 2.50), (r, 2.50)], centre, 12)
    for lo, hi in ((2, 42), (316, 354), (138, 178), (186, 224)):                            # hand rails
        pts = [skin(2.20, lo + (hi - lo) * k / 4, 0.065) for k in range(5)]
        d.tube([skin(2.20, lo, -0.02), *pts, skin(2.20, hi, -0.02)], 0.018, "Paint", sides=4)
    for deg in (254, 270, 286):                                                             # lugs on the back
        x, y, z = skin(2.18, deg, 0.012)
        d.box((x, y, z), (0.04, 0.035, 0.11), "Under")
    for deg in (62, 118):                                                                   # ports beside the gun
        x, y, z = skin(2.06, deg, 0.004)
        d.box((x, y, z), (0.07, 0.04, 0.17), "Black", chamfer=0.012, rot=(0, 0, deg - 90))
    for deg in (44, 136):                                                                   # lifting eyes
        d.tube([skin(2.12, deg - 4, -0.01), skin(2.20, deg, 0.06), skin(2.26, deg + 4, -0.01)], 0.018, "Paint", sides=4)
    for x in (0.55, -0.34):                                                                 # periscope covers
        d.box((x, 0.20, 2.43), (0.17, 0.12, 0.09), "Paint", chamfer=0.015)
    d.cylinder((-0.50, 0.36, 2.40), 0.135, 0.18, "Paint", sides=10)                          # sight dome
    d.cylinder((-0.50, 0.36, 2.52), 0.095, 0.06, "Paint", sides=10)
    d.cylinder((0.09, -0.76, 2.38), 0.10, 0.09, "Paint", sides=8)                            # ventilator cap
    d.cylinder((-0.68, -0.70, 2.28), 0.045, 0.26, "Under", sides=6)                          # antenna
    d.cylinder((-0.68, -0.70, 2.92), 0.011, 1.04, "Black", sides=4)
    x, y = COMMANDER                                                                        # searchlight
    d.box((x - 0.08, y + 0.35, 2.56), (0.06, 0.07, 0.16), "Paint")
    d.cylinder((x - 0.08, y + 0.35, 2.70), 0.125, 0.16, "Paint", sides=10, rot=(90, 0, 0))
    d.cylinder((x - 0.08, y + 0.435, 2.70), 0.100, 0.02, "Lens", sides=10, rot=(90, 0, 0))
    d.cylinder((LOADER[0] + 0.03, LOADER[1] + 0.31, 2.61), 0.030, 0.24, "Metal", sides=8)     # machine gun pintle
    # turret basket, hung from the ring
    d.cylinder((TURRET[0], TURRET[1], 0.63), 0.78, 0.04, "Under", sides=16)
    for deg in (20, 160, 275):
        a = math.radians(deg)
        post = (TURRET[0] + 0.74 * math.cos(a), TURRET[1] + 0.74 * math.sin(a))
        d.bar((*post, 0.64), (*post, 1.74), (0.05, 0.05), "Under", chamfer=0.0)
        d.bar((*post, 1.74), skin(1.76, deg, -0.04), (0.05, 0.05), "Under", chamfer=0.0)
    d.box((0.0, -0.88, 2.00), (0.56, 0.18, 0.22), "Under", chamfer=0.012)                     # radio
    d.box((-0.42, 0.86, 2.14), (0.14, 0.34, 0.14), "Black", chamfer=0.012)                    # gunner's sight
    V.join(ob, [d.build(PREFIX + "Turret_Add", COLLECTION)[0]])
    V.set_origin(ob, (*TURRET, DECK))
    PIECES.append((ob, V.check_object(ob)))

    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for deg in (40, 142, 205):                                      # commander's vision blocks
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        g.box((COMMANDER[0] + c * 0.385, COMMANDER[1] + s * 0.385, 2.42), (0.12, 0.022, 0.055), "glass",
              rot=(0, 0, deg - 90))
    for x in (0.55, -0.34):
        g.box((x, 0.265, 2.435), (0.12, 0.012, 0.05), "glass")
    glass(g, "TurretGlass", parent="Turret")

    s = shop("Seat", "Metal")
    for x, y in ((-0.45, 0.30), (-0.45, -0.45), (0.50, -0.35)):     # gunner, commander, loader
        s.cylinder((x, y, 0.80), 0.035, 0.34, "Metal", sides=6)
        s.cylinder((x, y, 0.99), 0.16, 0.07, "Seat", sides=10)
        s.box((x, y - 0.19, 1.22), (0.26, 0.06, 0.20), "Seat", chamfer=0.015)
        s.bar((x, y - 0.12, 0.98), (x, y - 0.19, 1.14), (0.03, 0.03), "Metal", chamfer=0.0)
    built(s, "CrewSeats", parent="Turret")


def hatches():
    for name, (x, y), r in (("CommanderHatch", COMMANDER, 0.315), ("LoaderHatch", LOADER, 0.285)):
        w = shop("Paint", "Metal", "Under")
        prism(w, "Paint", ngon(x, y, r, 12), along_z, 2.502, 2.542)
        prism(w, "Paint", ngon(x, y, r * 0.62, 12), along_z, 2.540, 2.562)
        w.tube([(x - 0.15, y - r + 0.01, 2.54), (x + 0.15, y - r + 0.01, 2.54)], 0.028, "Under", sides=6)
        w.tube([(x - 0.07, y + 0.06, 2.55), (x - 0.07, y + 0.06, 2.59), (x + 0.07, y + 0.06, 2.59),
                (x + 0.07, y + 0.06, 2.55)], 0.012, "Metal", sides=4)
        built(w, name, (x, y - r, 2.52), parent="Turret")


def gun():
    z = GUN_Z
    g = shop("Paint", "Metal", "Black", "Under")
    g.box((0, 1.30, z), (0.54, 0.34, 0.52), "Paint", chamfer=0.07)                           # mantlet
    g.box((0, 1.47, z), (0.38, 0.04, 0.38), "Paint", chamfer=0.01)
    g.lathe([(1.46, 0.21), (1.66, 0.12), (1.78, 0.103), (3.08, 0.088), (3.11, 0.118), (3.75, 0.118), (3.78, 0.087),
             (MUZZLE, 0.083)], "Paint", sides=12, rot=(-90, 0, 0), pos=(0, 0, z))
    g.cylinder((0, MUZZLE + 0.002, z), 0.055, 0.008, "Black", sides=10, rot=(90, 0, 0))
    g.box((0, 0.72, z), (0.30, 0.70, 0.27), "Metal", chamfer=0.03)                           # breech
    g.box((0, 0.35, z), (0.22, 0.07, 0.20), "Under")
    for x in (-0.21, 0.21):                                                                 # recoil guard
        g.bar((x, 0.95, z - 0.06), (x, 0.08, z - 0.06), (0.03, 0.04), "Under", chamfer=0.0)
    g.bar((-0.21, 0.09, z - 0.06), (0.21, 0.09, z - 0.06), (0.03, 0.04), "Under", chamfer=0.0)
    built(g, "Gun", (0, TRUNNION, z), parent="Turret")


def machine_gun():
    x, y, z = LOADER[0] + 0.03, LOADER[1] + 0.31, 2.86
    m = shop("Gun", "Paint", "Metal", "Red")
    m.box((x, y - 0.06, z), (0.095, 0.48, 0.12), "Gun", chamfer=0.015)                       # receiver
    m.box((x, y - 0.14, z + 0.07), (0.06, 0.18, 0.025), "Gun")
    m.cylinder((x, y + 0.30, z + 0.01), 0.034, 0.26, "Gun", sides=8, rot=(90, 0, 0))
    m.cylinder((x, y + 0.70, z + 0.01), 0.018, 0.56, "Gun", sides=6, rot=(90, 0, 0))
    m.cylinder((x, y + 1.01, z + 0.01), 0.030, 0.08, "Gun", sides=6, rot=(90, 0, 0))
    m.box((x, y + 0.88, z + 0.065), (0.012, 0.025, 0.08), "Gun")                             # front sight
    m.cylinder((x, y + 0.36, z - 0.055), 0.013, 0.40, "Gun", sides=6, rot=(90, 0, 0))        # gas tube
    for dx in (-0.03, 0.03):
        m.box((x + dx, y - 0.33, z - 0.01), (0.022, 0.07, 0.09), "Gun")
        m.box((x + dx, y - 0.372, z - 0.01), (0.024, 0.014, 0.05), "Red")
    m.box((x - 0.19, y + 0.07, z - 0.03), (0.19, 0.20, 0.17), "Paint", chamfer=0.012)         # ammunition box
    m.box((x - 0.075, y + 0.07, z - 0.01), (0.05, 0.12, 0.04), "Metal")
    m.box((x, y, z - 0.085), (0.07, 0.09, 0.06), "Metal")
    built(m, "MG", (x, y, z - 0.07), parent="Turret")


# ---- running gear ---------------------------------------------------------------------------------------------------
def track_path():
    """Closed centre line of a track: round the end wheels, flat on the ground, resting on the road wheels on top."""
    pts = []
    for (y, z), r in (((ROAD_Y[0], ROAD_Z), ROAD_Z - 0.032), ((ROAD_Y[-1], ROAD_Z), ROAD_Z - 0.032), (SPROCKET, 0.315),
                      (IDLER, 0.31)):
        pts += ngon(y, z, r, 48)
    outline = A.hull_2d(pts)
    top = ROAD_Z + ROAD_R + 0.030
    rest = [(2.42, top + 0.14)]
    for i, y in enumerate(ROAD_Y):
        rest.append((y, top))
        if i + 1 < len(ROAD_Y):
            rest.append(((y + ROAD_Y[i + 1]) / 2, top + 0.018))
    rest.append((-2.32, top + 0.14))
    path = []
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        path.append(a)
        if math.dist(a, b) > 3.0 and (a[1] + b[1]) / 2 > 0.8:
            path += rest
    return A.resample(path)


def road_wheel(s, name, y):
    """Two rubber-tyred discs with the guide horns running between them."""
    w = shop("Rubber", "Paint", "Metal")
    turn = (0, 90 * s, 0)                                          # lathe axis pointing out of the vehicle
    for sign in (-1, 1):
        pos = (s * (TRACK_X + sign * 0.12), y, ROAD_Z)
        w.lathe([(-0.05, ROAD_R - 0.03), (-0.035, ROAD_R), (0.035, ROAD_R), (0.05, ROAD_R - 0.03)], "Rubber", sides=16,
                rot=turn, pos=pos)
        if sign > 0:
            w.lathe([(-0.056, 0.325), (0.064, 0.325), (0.053, 0.13), (0.085, 0.07), (0.10, 0.0)], "Paint", sides=12,
                    rot=turn, pos=pos)
            for k in range(6):
                a = 2 * math.pi * k / 6
                w.cylinder((s * (TRACK_X + 0.176), y + 0.19 * math.cos(a), ROAD_Z + 0.19 * math.sin(a)), 0.026, 0.016,
                           "Metal", sides=5, rot=turn)
        else:
            w.cylinder(pos, 0.325, 0.112, "Paint", sides=10, rot=turn)
    w.cylinder((s * TRACK_X, y, ROAD_Z), 0.085, 0.14, "Metal", sides=8, rot=turn)
    built(w, name, (s * TRACK_X, y, ROAD_Z))


def running_gear():
    teeth = []
    for k in range(11):                                            # sprocket outline: flat teeth
        for da, r in ((0.0, 0.23), (0.30, 0.272), (0.62, 0.272)):
            a = 2 * math.pi * (k + da) / 11
            teeth.append((r * math.cos(a), r * math.sin(a)))
    arms = shop("Under", "Metal")
    for s, letter in ((-1, "L"), (1, "R")):
        w = shop("Track", "Pad")
        A.links(w, s * TRACK_X, *track_path())
        built(w, "Track_" + letter, (s * TRACK_X, 0.0, 0.6))
        for i, y in enumerate(ROAD_Y, 1):
            road_wheel(s, f"Wheel_{letter}{i}", y)
            pivot = y + 0.34 if y > 0 else y + 0.30
            arms.cylinder((s * 1.03, pivot, 0.62), 0.085, 0.09, "Under", sides=8, rot=(0, 90, 0))     # torsion boss
            arms.bar((s * 1.045, pivot, 0.62), (s * 1.045, y, ROAD_Z), (0.06, 0.10), "Metal", chamfer=0.0)
            arms.cylinder((s * 1.12, y, ROAD_Z), 0.055, 0.17, "Metal", sides=6, rot=(0, 90, 0))      # axle
        for y, z in (SPROCKET, IDLER):
            arms.cylinder((s * 1.10, y, z), 0.09, 0.20, "Under", sides=8, rot=(0, 90, 0))
        A.spoked(s, "Sprocket_" + letter, SPROCKET, teeth)
        A.spoked(s, "Idler_" + letter, IDLER, ngon(0, 0, 0.255, 12))
    built(arms, "Suspension")


# ---- hull interior --------------------------------------------------------------------------------------------------
def interior():
    p = shop("Inner", "Metal", "Black", "Under", "Brass", "Red")
    p.box((0, -1.08, 1.055), (1.87, 0.05, 1.09), "Inner")                                    # engine bulkhead
    x = DRIVER[0]
    p.box((x - 0.20, 2.28, 1.12), (0.40, 0.07, 0.22), "Black", rot=(-30, 0, 0))              # instruments
    for dx in (-0.22, 0.22):                                                                # steering levers
        p.tube([(x + dx, 1.98, 0.52), (x + dx, 1.86, 1.02), (x + dx, 1.76, 1.16)], 0.020, "Metal")
        p.box((x + dx, 1.75, 1.18), (0.05, 0.05, 0.09), "Black")
    for dx in (-0.14, 0.04):
        p.box((x + dx, 2.28, 0.62), (0.10, 0.18, 0.03), "Metal", rot=(35, 0, 0))             # pedals
    for i in range(4):                                                                      # shells in the front rack
        for j in range(3):
            sx, sy = 0.30 + i * 0.16, 1.45 + j * 0.19
            p.cylinder((sx, sy, 0.78), 0.062, 0.52, "Brass", sides=6)
            p.cylinder((sx, sy, 1.09), 0.040, 0.12, "Under", sides=4)
    p.box((0.54, 1.64, 0.90), (0.68, 0.62, 0.04), "Under")                                   # rack shelf
    p.box((0.74, -0.80, 0.80), (0.32, 0.44, 0.56), "Under", chamfer=0.03)                    # fuel tank
    p.box((-0.74, -0.80, 0.74), (0.32, 0.40, 0.44), "Inner", chamfer=0.02)                   # batteries
    p.cylinder((-0.84, 0.95, 0.78), 0.07, 0.46, "Red", sides=8)                              # extinguisher
    built(p, "Interior")

    s = shop("Seat", "Metal")
    s.box((x, 1.42, 0.66), (0.20, 0.22, 0.28), "Metal")
    s.box((x, 1.43, 0.855), (0.40, 0.40, 0.09), "Seat", chamfer=0.025)
    s.box((x, 1.20, 1.13), (0.38, 0.09, 0.46), "Seat", chamfer=0.02, rot=(8, 0, 0))
    built(s, "Seats")

    e = shop("Engine", "Metal", "Black", "Red")                    # engine across the hull, radiator over the gearbox
    e.box((0, -1.55, 0.84), (1.34, 0.52, 0.54), "Engine", chamfer=0.07)
    for y in (-1.68, -1.42):
        e.box((0, y, 1.19), (1.18, 0.20, 0.15), "Metal", chamfer=0.03)
        for k in range(5):
            e.cylinder((-0.44 + k * 0.22, y, 1.29), 0.032, 0.05, "Black", sides=6)
    e.box((0, -2.28, 0.80), (0.88, 0.44, 0.50), "Engine", chamfer=0.05)                      # gearbox
    e.box((0, -2.18, 1.37), (1.50, 0.62, 0.10), "Black")                                    # radiator
    for k in range(10):
        e.box((-0.68 + k * 0.151, -2.18, 1.43), (0.03, 0.58, 0.03), "Metal")
    for sx in (-0.66, 0.66):
        e.box((sx, -2.18, 1.18), (0.06, 0.40, 0.30), "Metal")
    e.cylinder((0, -2.55, 0.96), 0.26, 0.09, "Black", sides=12, rot=(90, 0, 0))              # fan
    e.cylinder((0, -2.62, 0.96), 0.06, 0.07, "Metal", sides=8, rot=(90, 0, 0))
    e.cylinder((0.66, -1.34, 1.34), 0.115, 0.34, "Engine", sides=10, rot=(0, 90, 0))          # air cleaner
    e.tube([(0.50, -1.34, 1.30), (0.36, -1.38, 1.24), (0.22, -1.42, 1.22)], 0.05, "Black", sides=6)
    e.tube([(-0.40, -1.82, 1.08), (-0.52, -1.95, 1.26), (-0.55, -1.96, 1.32)], 0.045, "Red", sides=6)
    built(e, "Engine")

    V.empty("Cam_Driver", (DRIVER[0], DRIVER[1] - 0.10, 1.54), None, COLLECTION)
    for i, pos in enumerate(((-0.45, 0.30, 1.05), (-0.45, -0.45, 1.05), (0.50, -0.35, 1.05)), 1):
        V.empty(f"Slot_Crew_{i}", pos, None, COLLECTION)


# ---- checks and renders ---------------------------------------------------------------------------------------------
def clipping():
    trees = {o.name.removeprefix(PREFIX): A.tree(o) for o, _ in PIECES}
    gear = [n for n in trees if n.startswith(("Wheel_", "Sprocket_", "Idler_"))]
    pairs = [(g, other) for g in gear for other in ("Body", "Trim", "Track_L", "Track_R")]
    pairs += [(a, b) for i, a in enumerate(gear) for b in gear[i + 1:]]
    pairs += [(t, other) for t in ("Track_L", "Track_R") for other in ("Body", "Trim", "Suspension")]
    pairs += [("Engine", other) for other in ("Body", "Interior", "Grille_L", "Grille_R", "EnginePlate_C")]
    pairs += [("Seats", "Body"), ("Seats", "Interior"), ("CrewSeats", "Interior"), ("CrewSeats", "Gun"),
              ("Turret", "Body"), ("Turret", "Trim"), ("Turret", "Interior"), ("Turret", "DriverHatch"), ("MG", "Turret"),
              ("MG", "LoaderHatch"), ("DriverHatch", "Trim")]
    pairs += [(f"Box_{b[0]}", other) for b in BOXES for other in ("Trim", "Turret")]
    bad = []
    for a, b in pairs:
        if a in trees and b in trees:
            n = len(trees[a].overlap(trees[b]))
            if n:
                bad.append((a, b, n))
    print("CLIP", bad)


def see_through():
    """Under every open hatch and deck lid there is a floor or machinery, never the ground."""
    open_ = ("DriverHatch", "CommanderHatch", "LoaderHatch", "MG", "EnginePlate_L", "EnginePlate_C", "EnginePlate_R",
             "Grille_L", "Grille_R")
    lids_ = [piece(n) for n in open_ if PREFIX + n in bpy.data.objects]
    for o in lids_:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, (x, y), reach in (("driver", DRIVER, 0.14), ("commander", COMMANDER, 0.18), ("loader", LOADER, 0.16),
                                ("plates", (0.0, -1.41), 0.28), ("grille_l", (-0.46, -2.23), 0.33),
                                ("grille_r", (0.46, -2.23), 0.33)):
        bad = 0
        for i in range(11):
            for j in range(11):
                at = (x + (i / 5 - 1) * reach, y + (j / 5 - 1) * reach, 3.2)
                hit, where, *_ = bpy.context.scene.ray_cast(dg, at, (0, 0, -1))
                bad += not hit or where.z < 0.40
        print("SEE-THROUGH", name, bad)
    for o in lids_:
        o.hide_set(False)


POSES = (("Turret", (0, 0, 1), 28), ("Gun", (1, 0, 0), 12), ("DriverHatch", (0, 0, 1), 100),
         ("CommanderHatch", (1, 0, 0), 95), ("LoaderHatch", (1, 0, 0), 95), ("EnginePlate_L", (1, 0, 0), 70),
         ("EnginePlate_C", (1, 0, 0), 70), ("EnginePlate_R", (1, 0, 0), 70), ("Grille_L", (0, 1, 0), -70),
         ("Grille_R", (0, 1, 0), 70), *((f"Box_{n}", (0, 1, 0), 100 * s) for n, s, *_ in BOXES))
# the sheet's views (x, y, width, height in sheet pixels) and the camera that frames the model the same way
OVERLAYS = (("side", (30, 90, 670, 305), (-14, (407.5 - 365) / PX, (382.3 - 242.5) / PX), (90, 0, -90)),
            ("front", (760, 90, 330, 305), (-2 / PX, 14, (382.3 - 242.5) / PX), (90, 0, 180)),
            ("rear", (760, 475, 330, 305), (2 / PX, -14, (761.2 - 627.5) / PX), (90, 0, 0)),
            ("top", (30, 475, 660, 300), (4 / PX, (406.7 - 360) / PX, 14), (0, 0, -90)))


def review():
    centre = Vector((0, 0.35, 1.35))

    def shot(name, target, az, el, size, res=(1400, 900)):
        base.view(Vector(target), az, el, size, res, os.path.join(OUT, f"stage{STAGE}_{name}.png"))
    shot("front34", centre, -35, 22, 8.6)
    shot("rear34", centre, 145, 24, 8.6)
    shot("side", centre, -90, 0, 8.2)
    shot("front", centre, 0, 2, 4.2, (1000, 900))
    shot("rear", centre, 180, 2, 4.2, (1000, 900))
    shot("under", (0, 0, 0.8), -50, -40, 8.0)
    for name, box, loc, rot in OVERLAYS:                           # transparent renders at the sheet's framing
        x, y, w, h = box
        cam = base.camera("cam", loc, rot, max(w, h) / PX, (w * 3, h * 3))
        base.shoot(os.path.join(OUT, f"over_{name}.png"), transparent=True)
        bpy.data.objects.remove(cam)
    moved = []
    for part, axis, deg in () if BURNT else POSES:                 # the wreck already stands open
        o = piece(part)
        o.rotation_mode = "AXIS_ANGLE"
        o.rotation_axis_angle = (math.radians(deg), *axis)
        moved.append(o)
    shot("open_front", centre, -40, 40, 9.0)                      # (the wreck: just a high view)
    shot("open_rear", centre, 142, 36, 9.0)
    for o in moved:
        o.rotation_axis_angle = (0, 0, 0, 1)
        o.rotation_mode = "XYZ"
    hidden = [piece(n) for n in ("Body", "Trim", "Turret", "TurretGlass", "CommanderHatch", "LoaderHatch", "DriverHatch",
                                 "MG", "EnginePlate_L", "EnginePlate_C", "EnginePlate_R", "Grille_L", "Grille_R")
              if PREFIX + n in bpy.data.objects]
    for o in hidden:
        o.hide_render = True
    shot("inside", (0, 0, 0.9), -70, 55, 7.0)
    for o in hidden:
        o.hide_render = False


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    hull()
    fittings()
    boxes()
    lids()
    turret()
    hatches()
    gun()
    machine_gun()
    running_gear()
    interior()
    if BURNT:
        PIECES[:] = tank_burnt.finish(types.SimpleNamespace(**globals()))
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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "tank_work.blend"))
    if STAGE >= 8:
        import sedan_export                                        # changes the scene: last
        me = types.SimpleNamespace(**{**vars(A), **globals()})
        moving = [n for n in MOVING if PREFIX + n in bpy.data.objects]
        sedan_export.run(me, "vehicle_tank_wreck" if BURNT else "vehicle_tank_a", moving, root="tank", parents=PARENTS)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":
    main()
