"""Second medium tank (vehicle_tank_b), built from the designer's four-view sheet: hollow hull with a centred driver's
station and an engine bay behind two rear doors, a long cast turret with a bustle basket, the commander's turning cupola
with its own small gun, a loader's hatch, fender stowage boxes with lids and the running gear (tracks as separate links,
six road wheels and five return rollers a side, idlers in front, sprockets behind).

Run from the repo root:   blender -b --factory-startup -P tools/build_tank_b.py [-- <stage> [burnt]]
Writes the work .blend and review renders to .superpowers/vehicle-work/tank_b/ (tank_b_burnt/ for the wreck, not
committed). Stage 8 also writes the game files (sedan_export.py). Variants: the default, burnt (the wreck, tank_burnt.py).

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
import tank_burnt  # noqa: E402

A, V, S, W = T.A, T.V, T.S, T.W
ngon, ring, prism, rect = T.ngon, T.ring, T.prism, T.rect
along_x, along_z = T.along_x, T.along_z
shop, built = T.shop, T.built
PIECES = A.PIECES

STAGE = A.STAGE
BURNT = T.BURNT
OUT = os.path.join(A.ROOT, ".superpowers", "vehicle-work", "tank_b_burnt" if BURNT else "tank_b")
PREFIX, COLLECTION = "TNB_", "Vehicle Tank B"
CELLS = {"Paint": (0, 2), "Inner": (10, 0), "Under": (0, 1), "Rubber": (11, 0), "Track": (5, 2), "Pad": (5, 0),
         "Metal": (6, 0), "Gun": (5, 1), "Engine": (6, 1), "Seat": (13, 1), "Red": (12, 0), "Lens": (10, 2),
         "Black": (15, 1), "Brass": (2, 2)}
if BURNT:
    CELLS.update(tank_burnt.CELLS)

TRACK_X, TRACK_W = 1.40, 0.66
HALF, DECK = 1.00, 1.84                      # hull half width and deck height
ROAD_R, ROAD_Z = 0.39, 0.455
ROAD_Y = (2.08, 1.27, 0.46, -0.35, -1.16, -1.98)
ROLLER_Y, ROLLER_Z, ROLLER_R = (1.62, 0.81, 0.0, -0.81, -1.64), 1.19, 0.17
IDLER, SPROCKET = (2.87, 0.955), (-2.81, 0.99)             # (y, z): front idler, rear drive
TURRET = (0.0, 0.20)                         # ring centre
DRIVER = (0.0, 1.88)
CUPOLA = (0.50, -0.05)                       # commander, on the right
LOADER = (-0.34, -0.05)
GUN_Z, TRUNNION, MUZZLE = 2.28, 1.55, 4.91

# turret cross-sections, bottom to top: (z, half width, front y, back y)
SECTIONS = ((1.88, 1.24, 1.50, -0.78), (2.16, 1.29, 1.58, -1.52), (2.45, 1.19, 1.40, -1.50), (2.70, 1.07, 1.22, -1.42),
            (2.90, 0.92, 0.68, -1.28))
FENDER = ((3.46, 1.28), (3.29, 1.50), (3.02, 1.585), (-3.15, 1.585), (-3.33, 1.46), (-3.46, 1.28))
# stowage boxes on the fenders: name, side, front y, back y, inner x, outer x
BOXES = tuple((f"{n}_{'LR'[s > 0]}", s, y0, y1, x0, x1) for s in (-1, 1)
              for n, y0, y1, x0, x1 in (("A", 1.42, -0.46, 1.38, 1.68), ("B", -0.69, -1.67, 1.20, 1.62),
                                        ("C", -1.86, -2.64, 1.24, 1.66)))
HULL = ((-2.92, 0.50), (2.55, 0.50), (3.18, 1.10), (2.70, 1.56), (2.15, DECK), (-3.18, DECK), (-3.18, 1.02))
CAVITY = ((-2.86, 0.56), (2.52, 0.56), (3.08, 1.10), (2.65, 1.52), (2.13, DECK - 0.06), (-3.12, DECK - 0.06),
          (-3.12, 1.04))
HUMP = ((-0.92, 1.80), (-1.64, 2.04), (-2.48, 2.04), (-3.17, 1.96), (-3.17, 1.80))
ENGINE_LID = (-0.36, 0.36, -2.34, -1.74)

MOVING = ("Turret", "Gun", "Cupola", "MG", "CupolaHatch", "LoaderHatch", "DriverHatch", "EngineLid", "EngineDoor_L",
          "EngineDoor_R", "Track_L", "Track_R", "Sprocket_L", "Sprocket_R", "Idler_L", "Idler_R",
          *(f"Box_{b[0]}" for b in BOXES), *(f"Wheel_{s}{i}" for s in "LR" for i in range(1, 7)))
PARENTS = {"Gun": "Turret", "Cupola": "Turret", "LoaderHatch": "Turret", "MG": "Cupola", "CupolaHatch": "Cupola",
           **{f"Slot_Crew_{i}": "Turret" for i in (1, 2, 3)}}


def along_y(u, v, d):
    """An outline (x, z), pushed along the vehicle."""
    return (u, d, v)


# ---- hull -----------------------------------------------------------------------------------------------------------
def door_outline(s):
    return [(s * x, z) for x, z in ((0.05, 1.12), (0.86, 1.12), (0.86, 1.62), (0.70, 1.78), (0.05, 1.78))]


def solid(name, mat, outline, half):
    w = shop("Paint", "Inner")
    prism(w, mat, list(outline), along_x, -half, half)
    return w.build(PREFIX + name, COLLECTION)[0]


def hull():
    body = solid("Body", "Paint", HULL, HALF)
    V.boolean(body, solid("Tmp_Hump", "Paint", HUMP, 0.68), "UNION")
    V.boolean(body, solid("Tmp_Inner", "Inner", CAVITY, HALF - 0.06), "DIFFERENCE")
    cut = S.Cutters(A.ME)
    holes = [ngon(*TURRET, 0.93, 24), ngon(*DRIVER, 0.22, 10), rect(*ENGINE_LID, 0.05)]
    holes += [rect(*sorted((s * 0.73, s * 0.95)), -2.76, -1.04, 0.03) for s in (-1, 1)]        # the deck grilles
    for outline in holes:
        V.boolean(body, cut.prism(outline, along_z, 1.70, 2.12), "DIFFERENCE")
    for s in (-1, 1):
        V.boolean(body, cut.prism(door_outline(s), along_y, -3.30, -3.06), "DIFFERENCE")
    A.repaint_cuts(body)
    V.dissolve_extra(body)
    PIECES.append((body, V.check_object(body)))


# ---- exterior fittings ----------------------------------------------------------------------------------------------
def fenders(t, s):
    def bent(drop, x0, x1):
        outline = [*FENDER, *((y, z - drop) for y, z in FENDER[::-1])]
        prism(t, "Paint", outline, along_x, *sorted((s * x0, s * x1)))
    bent(0.06, 0.99, 1.78)
    bent(0.11, 1.755, 1.79)                                                 # turned-down outer edge
    for y in (3.00, 2.26, 1.50, -0.575, -1.765, -2.77):                     # stiffeners
        t.box((s * 1.39, y, 1.592), (0.76, 0.035, 0.022), "Paint")
    for y, z in ((3.30, 1.36), (-3.30, 1.36)):                              # end flaps
        t.box((s * 1.40, y + math.copysign(0.07, y), z - 0.05), (0.76, 0.045, 0.16), "Paint", chamfer=0.01)
    for y in (2.35, 0.9, -0.5, -1.85, -2.7):                                # brackets under the fender
        t.bar((s * 0.99, y, 1.465), (s * 1.62, y, 1.515), (0.035, 0.035), "Under", chamfer=0.0)


def fittings():
    t = shop("Paint", "Under", "Metal", "Black", "Red", "Lens")
    for s in (-1, 1):
        fenders(t, s)
        # headlamp pair on the glacis, in a guard
        for dx, mat in ((0.07, "Lens"), (-0.07, "Black")):
            x = s * (0.77 + dx)
            t.cylinder((x, 2.82, 1.52), 0.075, 0.12, "Paint", sides=10, rot=(90, 0, 0))
            t.cylinder((x, 2.885, 1.52), 0.052, 0.018, mat, sides=10, rot=(90, 0, 0))
        t.box((s * 0.77, 2.77, 1.44), (0.30, 0.16, 0.07), "Paint", chamfer=0.012)
        t.tube([(s * 0.60, 2.86, 1.40), (s * 0.60, 2.93, 1.55), (s * 0.63, 2.90, 1.63), (s * 0.91, 2.90, 1.63),
                (s * 0.94, 2.93, 1.55), (s * 0.94, 2.86, 1.40)], 0.017, "Paint", sides=4)
        t.cylinder((s * 0.72, 2.97, 1.34), 0.032, 0.09, "Paint", sides=8, rot=(45, 0, 0))
        # towing shackles, front and rear
        for y, out, z in ((2.90, 1, 0.88), (-3.10, -1, 0.78)):
            t.box((s * 0.74, y - out * 0.02, z + 0.05), (0.12, 0.14, 0.12), "Paint", chamfer=0.02, rot=(45, 0, 0))
            t.tube([(s * 0.74, y + out * 0.03, z + 0.08), (s * 0.74, y + out * 0.12, z), (s * 0.74, y + out * 0.10, z - 0.12),
                    (s * 0.74, y, z - 0.12)], 0.028, "Metal", sides=6)
        # tail lamp and the cover plate beside it
        t.cylinder((s * 0.70, -3.19, 1.00), 0.085, 0.07, "Paint", sides=10, rot=(90, 0, 0))
        t.cylinder((s * 0.70, -3.23, 1.00), 0.058, 0.018, "Red", sides=10, rot=(90, 0, 0))
        t.box((s * 0.38, -3.18, 0.99), (0.28, 0.05, 0.20), "Paint", chamfer=0.015)
        # final drive covers
        t.cylinder((s * 1.01, SPROCKET[0], SPROCKET[1]), 0.30, 0.10, "Paint", sides=12, rot=(0, 90, 0))
        # grille slats and frame on the side decks
        for k in range(14):
            t.box((s * 0.84, -1.10 - k * 0.123, DECK - 0.012), (0.24, 0.05, 0.020), "Under", rot=(25, 0, 0))
        for x in (0.725, 0.955):
            t.box((s * x, -1.90, DECK + 0.012), (0.03, 1.74, 0.030), "Paint")
        t.tube([(s * 0.99, -0.95, DECK + 0.01), (s * 0.99, -2.40, DECK + 0.03), (s * 0.76, -2.72, 2.00)], 0.022, "Paint",
               sides=4)
        # small round lamps on the rear corners of the deck
        t.box((s * 0.88, -2.97, DECK + 0.05), (0.14, 0.20, 0.10), "Paint", chamfer=0.02)
    # the towing pintle in the middle of the rear plate
    t.box((0.0, -3.21, 0.88), (0.26, 0.09, 0.18), "Under", chamfer=0.02)
    t.box((0.0, -3.28, 0.88), (0.09, 0.09, 0.14), "Metal", chamfer=0.015)
    for x in (-0.15, 0.15):
        t.box((x, -3.24, 0.88), (0.05, 0.07, 0.16), "Metal")
    # travel lock on top of the engine deck
    t.box((0.0, -2.98, 2.03), (0.26, 0.22, 0.09), "Paint", chamfer=0.02)
    t.tube([(-0.09, -3.02, 2.06), (-0.09, -3.02, 2.12), (0.09, -3.02, 2.12), (0.09, -3.02, 2.06)], 0.02, "Metal", sides=4)
    # driver's periscope housings
    for x, turn in ((-0.40, 28), (0.0, 0), (0.40, -28)):
        t.box((x, 2.20, DECK + 0.025), (0.18, 0.10, 0.09), "Paint", chamfer=0.012, rot=(0, 0, turn))
    # turret ring collar
    ring(t, "Under", [(0.93, DECK - 0.01), (1.00, DECK - 0.01), (1.00, DECK + 0.034), (0.93, DECK + 0.034)], TURRET, 24)
    for x, y, wide, long in ((0.30, 1.30, 0.60, 0.55), (-0.35, -0.30, 0.50, 0.50), (0.20, -1.90, 0.65, 0.45)):
        t.box((x, y, 0.492), (wide, long, 0.024), "Under", chamfer=0.05)                  # belly plates
    built(t, "Trim")

    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for x, turn in ((-0.40, 28), (0.0, 0), (0.40, -28)):
        a = math.radians(turn)
        g.box((x - 0.055 * math.sin(a), 2.20 + 0.055 * math.cos(a), DECK + 0.035), (0.13, 0.012, 0.045), "glass",
              rot=(0, 0, turn))
    T.glass(g, "DriverGlass")


def boxes():
    """Stowage boxes on the fenders: an open tray and a lid hinged along its outer edge."""
    for name, s, y0, y1, x0, x1 in BOXES:
        mid, long, cx, wide = (y0 + y1) / 2, y0 - y1, (x0 + x1) / 2, x1 - x0
        w = shop("Paint", "Inner")
        w.box((s * cx, mid, 1.600), (wide - 0.024, long - 0.03, 0.022), "Inner")
        for x in (x0 + 0.012, x1 - 0.012):
            w.box((s * x, mid, 1.69), (0.024, long - 0.02, 0.19), "Paint")
        for y in (y0 - 0.022, y1 + 0.022):
            w.box((s * cx, y, 1.69), (wide - 0.045, 0.024, 0.18), "Paint")
        built(w, f"BoxTray_{name}")
        lid = shop("Paint", "Metal")
        lid.box((s * cx, mid, 1.800), (wide + 0.02, long, 0.034), "Paint", chamfer=0.008)
        for k in (-1, 0, 1):
            lid.box((s * cx, mid + k * long * 0.34, 1.822), (0.04, 0.10, 0.014), "Metal")
        for y in (y0 - 0.14, y1 + 0.14):
            lid.box((s * (x0 - 0.012), y, 1.77), (0.03, 0.06, 0.08), "Metal")
        built(lid, f"Box_{name}", (s * (x1 + 0.01), mid, 1.80))


# ---- hatches and doors ----------------------------------------------------------------------------------------------
def doors():
    for s, name in ((-1, "L"), (1, "R")):
        w = shop("Paint", "Under", "Metal", "Black")
        x0, x1 = sorted((s * 0.09, s * 0.82))
        inner = rect(x0, x1, 1.17, 1.73, 0.06)
        outer = rect(x0 - 0.03, x1 + 0.03, 1.135, 1.765, 0.07)
        S.band(w, "Paint", outer, inner, along_y, -3.215, -3.175)
        prism(w, "Black", rect(x0 + 0.008, x1 - 0.008, 1.178, 1.722, 0.055), along_y, -3.170, -3.162)    # fine mesh
        for k in range(10):                                     # slanting louvres, clipped to the frame
            c = 1.06 + k * 0.092                                # z of the slat at the door's left edge
            lo, hi = 0.0, x1 - x0
            lo = max(lo, (c - 1.71) / 0.42)
            hi = min(hi, (c - 1.19) / 0.42)
            if hi - lo > 0.06:
                w.bar((x0 + lo, -3.19, c - 0.42 * lo), (x0 + hi, -3.19, c - 0.42 * hi), (0.040, 0.026), "Under",
                      chamfer=0.0)
        w.bar((x0, -3.205, 1.19), (x1, -3.205, 1.71), (0.018, 0.012), "Paint", chamfer=0.0)
        for z in (1.28, 1.62):
            w.box((s * 0.865, -3.215, z), (0.07, 0.05, 0.09), "Metal")
        built(w, "EngineDoor_" + name, (s * 0.87, -3.215, 1.45))

    x0, x1, y0, y1 = ENGINE_LID
    w = shop("Paint", "Metal")
    prism(w, "Paint", rect(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, 0.06), along_z, 2.042, 2.072)
    for x in (-0.22, 0.22):
        w.box((x, y1 + 0.005, 2.082), (0.07, 0.09, 0.024), "Metal")
    w.box((0.0, y0 + 0.07, 2.084), (0.12, 0.03, 0.026), "Metal")
    built(w, "EngineLid", (0.0, y1 + 0.02, 2.07))

    x, y = DRIVER
    w = shop("Paint", "Metal")
    prism(w, "Paint", ngon(x, y, 0.255, 10), along_z, DECK + 0.050, DECK + 0.085)
    w.tube([(x - 0.09, y - 0.06, DECK + 0.08), (x - 0.09, y - 0.06, DECK + 0.115), (x + 0.09, y - 0.06, DECK + 0.115),
            (x + 0.09, y - 0.06, DECK + 0.08)], 0.014, "Metal", sides=4)
    built(w, "DriverHatch", (x - 0.24, y, DECK + 0.06))


# ---- turret ---------------------------------------------------------------------------------------------------------
def section(z):
    for a, b in zip(SECTIONS, SECTIONS[1:]):
        if z <= b[0]:
            t = max(0.0, (z - a[0]) / (b[0] - a[0]))
            return tuple(p + (q - p) * t for p, q in zip(a, b))
    return SECTIONS[-1]


def skin(z, deg, out=0.0):
    """A point on the turret's side at height z, deg round from +X (90 = front), out metres off the surface. The plan
    is a squared-off oval."""
    _, half, front, back = section(z)
    a = math.radians(deg)
    c, s = (math.copysign(abs(v) ** 0.8, v) for v in (math.cos(a), math.sin(a)))
    long = front - TURRET[1] if s > 0 else TURRET[1] - back
    return (TURRET[0] + (half + out) * c, TURRET[1] + (long + out) * s, z)


def turret_shell():
    w = shop("Paint", "Inner")
    n = 18
    rows = [[w.bm.verts.new(skin(z, 90 + 360 / n * (k + 0.5))) for k in range(n)] for z, *_ in SECTIONS]
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            w.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    w.bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(w.bm, faces=w.bm.faces[:])
    ob, _ = w.build(PREFIX + "Turret", COLLECTION)
    m = ob.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset, m.material_offset = 0.06, -1.0, True, 1
    V.apply_modifiers(ob)
    cut = S.Cutters(A.ME)
    for centre, r in ((CUPOLA, 0.36), (LOADER, 0.27)):
        V.boolean(ob, cut.prism(ngon(*centre, r, 10), along_z, 2.60, 3.20), "DIFFERENCE")
    V.boolean(ob, cut.box((-0.28, 0.28), (0.90, 2.00), (2.06, 2.52)), "DIFFERENCE")          # the gun's slot
    A.repaint_cuts(ob)
    V.dissolve_extra(ob)
    return ob


def rack(d):
    """The stowage basket round the back of the turret."""
    plan = ((-1.17, -0.78), (-0.96, -1.52), (-0.50, -1.86), (0.0, -1.90), (0.50, -1.86), (0.96, -1.52), (1.17, -0.78))
    for z, r in ((2.28, 0.020), (2.49, 0.015), (2.70, 0.022)):
        d.tube([(x, y, z) for x, y in plan], r, "Paint", sides=4)
    for (x0, y0), (x1, y1) in zip(plan, plan[1:]):
        d.bar((x0, y0, 2.28), (x0, y0, 2.70), (0.030, 0.030), "Paint", chamfer=0.0)
        d.bar(((x0 + x1) / 2, (y0 + y1) / 2, 2.28), ((x0 + x1) / 2, (y0 + y1) / 2, 2.70), (0.018, 0.018), "Paint",
              chamfer=0.0)
    d.bar((1.17, -0.78, 2.28), (1.17, -0.78, 2.70), (0.030, 0.030), "Paint", chamfer=0.0)
    for x, y in plan[1:-1]:                                                          # floor struts to the turret
        _, half, front, back = section(2.28)
        d.bar((x, y, 2.28), (x * 0.55, back + 0.15, 2.28), (0.028, 0.028), "Paint", chamfer=0.0)
    for s in (-1, 1):                                                                # top stays
        d.bar((s * 1.17, -0.78, 2.70), skin(2.70, 270 + s * 68, -0.03), (0.028, 0.028), "Paint", chamfer=0.0)


def turret():
    ob = turret_shell()
    d = shop("Paint", "Under", "Metal", "Black", "Inner")
    ring(d, "Paint", [(0.31, 2.885), (0.345, 2.885), (0.34, 2.935), (0.31, 2.935)], LOADER, 12)
    for deg in (180, 0):                                                    # range finder blisters
        x, y = TURRET[0] + (1.03 if deg == 0 else -1.03), 0.22
        s = 1 if deg == 0 else -1
        d.cylinder((x, y, 2.66), 0.135, 0.16, "Paint", sides=10, rot=(0, 90 * s, 0))
        d.cylinder((x + s * 0.095, y, 2.66), 0.085, 0.05, "Paint", sides=10, rot=(0, 90 * s, 0))
    for lo, hi in ((338, 400), (140, 202)):                                 # long hand rails
        pts = [skin(2.45, lo + (hi - lo) * k / 6, 0.075) for k in range(7)]
        d.tube([skin(2.45, lo, -0.02), *pts, skin(2.45, hi, -0.02)], 0.018, "Paint", sides=4)
    for deg in (56, 124):                                                   # lifting eyes at the front
        x, y, z = skin(2.70, deg, 0.0)
        d.tube([(x - 0.05, y, z - 0.01), (x - 0.04, y, z + 0.09), (x + 0.04, y, z + 0.09), (x + 0.05, y, z - 0.01)], 0.018,
               "Metal", sides=4)
    d.box((0.58, 0.58, 2.93), (0.18, 0.28, 0.09), "Paint", chamfer=0.015)                    # gunner's periscope
    d.cylinder((-0.30, 0.46, 2.91), 0.12, 0.06, "Paint", sides=10)
    d.cylinder((-0.30, 0.46, 2.95), 0.07, 0.03, "Paint", sides=10)
    d.cylinder((0.52, -0.95, 2.915), 0.17, 0.07, "Paint", sides=10)                          # ventilator
    d.cylinder((-0.48, -0.90, 2.925), 0.23, 0.09, "Paint", sides=14)                         # bustle cap
    d.cylinder((-0.48, -0.90, 2.975), 0.19, 0.03, "Paint", sides=14)
    d.box((0.0, 1.00, 2.80), (0.04, 0.16, 0.05), "Metal")
    # the gun shield: fills from the curved front out to a flat face the mantlet closes against, at any elevation
    S.band(d, "Paint", rect(-0.54, 0.54, GUN_Z - 0.37, GUN_Z + 0.37, 0.16), rect(-0.28, 0.28, 2.06, 2.52, 0.02), along_y,
           1.05, 1.525)
    rack(d)
    # turret basket, hung from the ring
    d.cylinder((TURRET[0], TURRET[1], 0.70), 0.80, 0.04, "Under", sides=16)
    for deg in (20, 160, 275):
        a = math.radians(deg)
        post = (TURRET[0] + 0.76 * math.cos(a), TURRET[1] + 0.76 * math.sin(a))
        d.bar((*post, 0.71), (*post, 1.92), (0.05, 0.05), "Under", chamfer=0.0)
        d.bar((*post, 1.92), skin(1.94, deg, -0.04), (0.05, 0.05), "Under", chamfer=0.0)
    d.box((-0.30, -1.15, 2.30), (0.56, 0.22, 0.28), "Under", chamfer=0.012)                  # radio in the bustle
    d.box((0.50, 0.88, 2.38), (0.14, 0.32, 0.14), "Black", chamfer=0.012)                    # gunner's sight
    V.join(ob, [d.build(PREFIX + "Turret_Add", COLLECTION)[0]])
    V.set_origin(ob, (*TURRET, DECK))
    PIECES.append((ob, V.check_object(ob)))

    s = shop("Seat", "Metal")
    for x, y in ((0.52, 0.42), (0.52, -0.22), (-0.48, -0.18)):     # gunner, commander, loader
        s.cylinder((x, y, 0.92), 0.035, 0.44, "Metal", sides=6)
        s.cylinder((x, y, 1.16), 0.16, 0.07, "Seat", sides=10)
        s.box((x, y - 0.19, 1.39), (0.26, 0.06, 0.20), "Seat", chamfer=0.015)
        s.bar((x, y - 0.12, 1.15), (x, y - 0.19, 1.31), (0.03, 0.03), "Metal", chamfer=0.0)
    built(s, "CrewSeats", parent="Turret")


def cupola():
    x, y = CUPOLA
    c = shop("Paint", "Under", "Black")
    ring(c, "Paint", [(0.365, 2.885), (0.52, 2.885), (0.52, 2.99), (0.41, 3.17), (0.31, 3.19), (0.31, 3.12),
                      (0.365, 3.02)], CUPOLA, 14)
    for k in range(8):                                      # frames of the vision blocks
        a = 2 * math.pi * (k + 0.5) / 8
        c.box((x + 0.462 * math.cos(a), y + 0.462 * math.sin(a), 3.075), (0.19, 0.035, 0.125), "Black",
              rot=(31, 0, math.degrees(a) - 90))
    c.box((x - 0.02, y + 0.52, 3.06), (0.20, 0.17, 0.16), "Paint", chamfer=0.03)             # the small gun's mounting
    built(c, "Cupola", (x, y, 2.885), parent="Turret")

    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        g.box((x + 0.480 * math.cos(a), y + 0.480 * math.sin(a), 3.086), (0.15, 0.012, 0.070), "glass",
              rot=(31, 0, math.degrees(a) - 90))
    T.glass(g, "CupolaGlass", parent="Cupola")

    h = shop("Paint", "Metal", "Under")
    prism(h, "Paint", ngon(x, y, 0.335, 14), along_z, 3.195, 3.235)
    prism(h, "Paint", ngon(x, y, 0.22, 14), along_z, 3.232, 3.262)
    h.tube([(x - 0.15, y - 0.32, 3.23), (x + 0.15, y - 0.32, 3.23)], 0.028, "Under", sides=6)
    h.box((x, y + 0.20, 3.29), (0.20, 0.13, 0.085), "Paint", chamfer=0.015)                 # its periscope
    built(h, "CupolaHatch", (x, y - 0.32, 3.215), parent="Cupola")

    m = shop("Gun")
    m.cylinder((x - 0.02, y + 0.70, 3.09), 0.034, 0.17, "Gun", sides=8, rot=(90, 0, 0))
    m.cylinder((x - 0.02, y + 0.93, 3.09), 0.019, 0.32, "Gun", sides=6, rot=(90, 0, 0))
    built(m, "MG", (x - 0.02, y + 0.61, 3.09), parent="Cupola")

    lid = shop("Paint", "Metal")
    lx, ly = LOADER
    outline = [(lx - 0.29, ly + 0.28), *((lx + 0.29 * math.cos(math.pi + math.pi * k / 7),
                                          ly + 0.31 * math.sin(math.pi + math.pi * k / 7)) for k in range(8)),
               (lx + 0.29, ly + 0.28)]
    prism(lid, "Paint", outline, along_z, 2.937, 2.972)
    for dx in (-0.14, 0.14):
        lid.box((lx + dx, ly - 0.27, 2.985), (0.05, 0.14, 0.03), "Metal")
    lid.box((lx, ly + 0.20, 2.985), (0.10, 0.04, 0.025), "Metal")
    built(lid, "LoaderHatch", (lx, ly - 0.31, 2.955), parent="Turret")


def gun():
    z = GUN_Z
    g = shop("Paint", "Metal", "Black", "Under")
    prism(g, "Paint", rect(-0.50, 0.50, z - 0.34, z + 0.34, 0.14), along_y, 1.53, 1.66)       # mantlet
    prism(g, "Paint", rect(-0.40, 0.40, z - 0.26, z + 0.28, 0.12), along_y, 1.65, 1.74)
    for x in (-0.24, 0.24):
        g.cylinder((x, 1.745, z + 0.05), 0.045 if x < 0 else 0.035, 0.012, "Black", sides=8, rot=(90, 0, 0))
    g.lathe([(1.72, 0.21), (2.05, 0.105), (2.93, 0.090), (2.95, 0.137), (3.51, 0.137), (3.53, 0.085), (4.62, 0.080),
             (4.64, 0.108), (MUZZLE, 0.108)], "Paint", sides=12, rot=(-90, 0, 0), pos=(0, 0, z))
    g.cylinder((0, MUZZLE + 0.002, z), 0.060, 0.008, "Black", sides=10, rot=(90, 0, 0))
    g.box((0, 0.98, z), (0.30, 0.76, 0.28), "Metal", chamfer=0.03)                           # breech
    g.box((0, 0.57, z), (0.22, 0.08, 0.21), "Under")
    for x in (-0.21, 0.21):                                                                 # recoil guard
        g.bar((x, 1.25, z - 0.06), (x, 0.36, z - 0.06), (0.03, 0.04), "Under", chamfer=0.0)
    g.bar((-0.21, 0.37, z - 0.06), (0.21, 0.37, z - 0.06), (0.03, 0.04), "Under", chamfer=0.0)
    built(g, "Gun", (0, TRUNNION, z), parent="Turret")


# ---- running gear ---------------------------------------------------------------------------------------------------
def track_path():
    """Closed centre line of a track: round the end wheels, flat on the ground, resting on the return rollers on top."""
    pts = []
    for (y, z), r in (((ROAD_Y[0], ROAD_Z), ROAD_Z - 0.032), ((ROAD_Y[-1], ROAD_Z), ROAD_Z - 0.032), (SPROCKET, 0.34),
                      (IDLER, 0.335)):
        pts += ngon(y, z, r, 48)
    outline = A.hull_2d(pts)
    top = ROLLER_Z + ROLLER_R + 0.030
    rest = []
    for i, y in enumerate(ROLLER_Y):
        rest.append((y, top))
        if i + 1 < len(ROLLER_Y):
            rest.append(((y + ROLLER_Y[i + 1]) / 2, top - 0.020))
    path = []
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        path.append(a)
        if math.dist(a, b) > 3.0 and (a[1] + b[1]) / 2 > 0.8:
            path += rest
    return A.resample(path)


def road_wheel(s, name, y):
    """Two rubber-tyred discs, eight bolts round the hub, the guide horns running between them."""
    w = shop("Rubber", "Paint", "Metal")
    turn = (0, 90 * s, 0)                                          # lathe axis pointing out of the vehicle
    for sign in (-1, 1):
        pos = (s * (TRACK_X + sign * 0.14), y, ROAD_Z)
        w.lathe([(-0.06, ROAD_R - 0.03), (-0.04, ROAD_R), (0.04, ROAD_R), (0.06, ROAD_R - 0.03)], "Rubber", sides=14,
                rot=turn, pos=pos)
        if sign > 0:
            w.lathe([(-0.066, 0.31), (0.068, 0.31), (0.055, 0.13), (0.095, 0.08), (0.10, 0.0)], "Paint", sides=10,
                    rot=turn, pos=pos)
            for k in range(8):
                a = 2 * math.pi * k / 8
                w.cylinder((s * (TRACK_X + 0.20), y + 0.19 * math.cos(a), ROAD_Z + 0.19 * math.sin(a)), 0.028, 0.016,
                           "Metal", sides=4, rot=turn)
        else:
            w.cylinder(pos, 0.31, 0.132, "Paint", sides=8, rot=turn)
    w.cylinder((s * TRACK_X, y, ROAD_Z), 0.085, 0.16, "Metal", sides=6, rot=turn)
    built(w, name, (s * TRACK_X, y, ROAD_Z))


def running_gear():
    teeth = []
    for k in range(12):                                            # sprocket outline: flat teeth
        for da, r in ((0.0, 0.280), (0.30, 0.306), (0.62, 0.306)):
            a = 2 * math.pi * (k + da) / 12
            teeth.append((r * math.cos(a), r * math.sin(a)))
    arms = shop("Under", "Metal", "Paint", "Rubber")
    for s, letter in ((-1, "L"), (1, "R")):
        w = shop("Track", "Pad")
        A.links(w, s * TRACK_X, *track_path())
        built(w, "Track_" + letter, (s * TRACK_X, 0.0, 0.7))
        for i, y in enumerate(ROAD_Y, 1):
            road_wheel(s, f"Wheel_{letter}{i}", y)
            arms.cylinder((s * 1.03, y + 0.33, 0.62), 0.085, 0.09, "Under", sides=8, rot=(0, 90, 0))     # torsion boss
            arms.bar((s * 1.05, y + 0.33, 0.62), (s * 1.05, y, ROAD_Z), (0.06, 0.10), "Metal", chamfer=0.0)
            arms.cylinder((s * 1.14, y, ROAD_Z), 0.055, 0.20, "Metal", sides=6, rot=(0, 90, 0))          # axle
        for y in ROLLER_Y:
            for dx in (-0.14, 0.14):
                arms.cylinder((s * (TRACK_X + dx), y, ROLLER_Z), ROLLER_R, 0.09, "Rubber", sides=10, rot=(0, 90, 0))
                arms.cylinder((s * (TRACK_X + dx), y, ROLLER_Z), 0.11, 0.10, "Paint", sides=8, rot=(0, 90, 0))
            arms.cylinder((s * 1.20, y, ROLLER_Z), 0.05, 0.42, "Metal", sides=6, rot=(0, 90, 0))
            arms.cylinder((s * (TRACK_X + 0.21), y, ROLLER_Z), 0.045, 0.04, "Metal", sides=6, rot=(0, 90, 0))
        for y0, y1 in ((2.52, 2.28), (1.70, 1.44), (-1.40, -1.64)):                              # shock absorbers
            arms.bar((s * 1.04, y0, 1.22), (s * 1.04, y1, 0.68), (0.06, 0.09), "Paint", chamfer=0.01)
        for a, b in zip(ROAD_Y, ROAD_Y[1:]):                                                    # bump stops
            arms.cylinder((s * 1.03, (a + b) / 2, 0.74), 0.07, 0.08, "Under", sides=8, rot=(0, 90, 0))
        for y, z in (SPROCKET, IDLER):
            arms.cylinder((s * 1.13, y, z), 0.10, 0.26, "Under", sides=8, rot=(0, 90, 0))
        A.spoked(s, "Sprocket_" + letter, SPROCKET, teeth)
        A.spoked(s, "Idler_" + letter, IDLER, ngon(0, 0, 0.31, 14))
    built(arms, "Suspension")


# ---- hull interior --------------------------------------------------------------------------------------------------
def interior():
    p = shop("Inner", "Metal", "Black", "Under", "Brass", "Red")
    p.box((0, -0.98, 1.165), (1.87, 0.05, 1.19), "Inner")                                    # engine bulkhead
    p.box((0.0, 2.58, 1.22), (0.44, 0.07, 0.24), "Black", rot=(-40, 0, 0))                   # instruments
    for dx in (-0.25, 0.25):                                                                # steering levers
        p.tube([(dx, 2.28, 0.58), (dx, 2.18, 1.10), (dx, 2.08, 1.24)], 0.020, "Metal")
        p.box((dx, 2.07, 1.26), (0.05, 0.05, 0.09), "Black")
    for dx in (-0.12, 0.10):
        p.box((dx, 2.45, 0.68), (0.10, 0.18, 0.03), "Metal", rot=(35, 0, 0))                 # pedals
    for s in (-1, 1):                                                                       # shells beside the driver
        p.box((s * 0.66, 1.62, 0.68), (0.50, 0.72, 0.05), "Under")
        for i in range(3):
            for j in range(4):
                sx, sy = s * (0.50 + i * 0.16), 1.34 + j * 0.19
                p.cylinder((sx, sy, 0.98), 0.062, 0.56, "Brass", sides=6)
                p.cylinder((sx, sy, 1.31), 0.040, 0.12, "Under", sides=4)
    p.cylinder((-0.86, 0.85, 0.82), 0.07, 0.46, "Red", sides=8)                              # extinguisher
    built(p, "Interior")

    s = shop("Seat", "Metal")
    s.box((0.0, 1.76, 0.73), (0.20, 0.22, 0.32), "Metal")
    s.box((0.0, 1.77, 0.935), (0.40, 0.40, 0.09), "Seat", chamfer=0.025)
    s.box((0.0, 1.55, 1.21), (0.38, 0.09, 0.46), "Seat", chamfer=0.02, rot=(8, 0, 0))
    built(s, "Seats")

    e = shop("Engine", "Metal", "Black", "Red")                    # engine, then the gearbox behind the rear doors
    e.box((0, -1.80, 0.94), (1.00, 1.30, 0.66), "Engine", chamfer=0.08)
    for x in (-0.30, 0.30):
        e.box((x, -1.80, 1.35), (0.30, 1.22, 0.18), "Metal", chamfer=0.04)
        for k in range(6):
            e.cylinder((x, -2.30 + k * 0.20, 1.47), 0.036, 0.07, "Black", sides=6)
    e.box((0, -2.69, 0.99), (1.36, 0.46, 0.60), "Engine", chamfer=0.09)                      # transmission
    e.cylinder((0, -2.94, 1.07), 0.17, 0.08, "Metal", sides=12, rot=(90, 0, 0))
    for x in (-0.52, 0.52):
        e.cylinder((x, -2.94, 1.12), 0.12, 0.08, "Black", sides=10, rot=(90, 0, 0))
        e.tube([(x * 0.9, -2.52, 1.30), (x, -2.76, 1.44), (x, -2.93, 1.42)], 0.045, "Red", sides=6)
    for s_ in (-1, 1):                                             # radiators and fans under the deck grilles
        e.box((s_ * 0.77, -1.90, 1.60), (0.30, 1.66, 0.12), "Black")
        for k in range(12):
            e.box((s_ * 0.77, -2.62 + k * 0.132, 1.675), (0.28, 0.025, 0.03), "Metal")
        for y in (-1.42, -2.36):
            e.cylinder((s_ * 0.77, y, 1.50), 0.15, 0.08, "Metal", sides=12)
    built(e, "Engine")

    V.empty("Cam_Driver", (DRIVER[0], DRIVER[1] - 0.10, 1.62), None, COLLECTION)
    for i, pos in enumerate(((0.52, 0.42, 1.22), (0.52, -0.22, 1.22), (-0.48, -0.18, 1.22)), 1):
        V.empty(f"Slot_Crew_{i}", pos, None, COLLECTION)


# ---- checks ---------------------------------------------------------------------------------------------------------
def clipping():
    trees = {o.name.removeprefix(PREFIX): A.tree(o) for o, _ in PIECES}
    gear = [n for n in trees if n.startswith(("Wheel_", "Sprocket_", "Idler_"))]
    pairs = [(g, other) for g in gear for other in ("Body", "Trim", "Track_L", "Track_R")]
    pairs += [(a, b) for i, a in enumerate(gear) for b in gear[i + 1:]]
    pairs += [(t, other) for t in ("Track_L", "Track_R") for other in ("Body", "Trim", "Suspension")]
    pairs += [("Engine", other) for other in ("Body", "Interior", "EngineDoor_L", "EngineDoor_R", "EngineLid")]
    pairs += [("Seats", "Body"), ("Seats", "Interior"), ("CrewSeats", "Interior"), ("CrewSeats", "Gun"),
              ("CrewSeats", "Engine"), ("Turret", "Body"), ("Turret", "Trim"), ("Turret", "Interior"),
              ("Turret", "DriverHatch"), ("Cupola", "LoaderHatch"), ("MG", "Turret"), ("MG", "Cupola"),
              ("Gun", "Body"), ("Gun", "DriverHatch"), ("DriverHatch", "Trim"), ("EngineLid", "Trim"),
              ("EngineDoor_L", "Trim"), ("EngineDoor_R", "Trim")]
    pairs += [(f"Box_{b[0]}", other) for b in BOXES for other in ("Trim", "Turret")]
    bad = []
    for a, b in pairs:
        if a in trees and b in trees:
            n = len(trees[a].overlap(trees[b]))
            if n:
                bad.append((a, b, n))
    print("CLIP", bad)


def see_through():
    """Under every open hatch and deck grille there is a floor or machinery, never the ground."""
    open_ = [T.piece(n) for n in ("DriverHatch", "CupolaHatch", "LoaderHatch", "MG", "EngineLid")]
    for o in open_:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, (x, y), reach in (("driver", DRIVER, 0.14), ("cupola", CUPOLA, 0.18), ("loader", LOADER, 0.18),
                                ("lid", (0.0, -2.04), 0.26), ("grille_l", (-0.84, -1.90), 0.09),
                                ("grille_r", (0.84, -1.90), 0.09)):
        bad = 0
        for i in range(11):
            for j in range(11):
                at = (x + (i / 5 - 1) * reach, y + (j / 5 - 1) * reach, 3.6)
                hit, where, *_ = bpy.context.scene.ray_cast(dg, at, (0, 0, -1))
                bad += not hit or where.z < 0.45
        print("SEE-THROUGH", name, bad)
    for o in open_:
        o.hide_set(False)


POSES = (("Turret", (0, 0, 1), 28), ("Gun", (1, 0, 0), 12), ("DriverHatch", (0, 0, 1), 100),
         ("CupolaHatch", (1, 0, 0), 95), ("LoaderHatch", (1, 0, 0), 95), ("EngineLid", (1, 0, 0), -70),
         ("EngineDoor_L", (0, 0, 1), -100), ("EngineDoor_R", (0, 0, 1), 100),
         *((f"Box_{n}", (0, 1, 0), 100 * s) for n, s, *_ in BOXES))
# the sheet's views (x, y, width, height in sheet pixels) and the camera that frames the model the same way
PX = 74.0                                    # sheet pixels per metre
OVERLAYS = (("side", (40, 90, 670, 305), (-14, (416.7 - 375) / PX, (376.7 - 242.5) / PX), (90, 0, -90)),
            ("front", (760, 90, 330, 305), (-(925 - 911.7) / PX, 14, (376.7 - 242.5) / PX), (90, 0, 180)),
            ("rear", (760, 475, 330, 305), ((925 - 911.7) / PX, -14, (757 - 627.5) / PX), (90, 0, 0)),
            ("top", (30, 475, 660, 300), (0.023, (416.7 - 360) / PX, 14), (0, 0, -90)))


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    # point the shared helpers at this vehicle
    A.PREFIX, A.COLLECTION, A.CELLS, A.OUT = PREFIX, COLLECTION, CELLS, OUT
    A.ME = types.SimpleNamespace(PREFIX=PREFIX, COLLECTION=COLLECTION)
    A.TRACK_X, A.TRACK_W, A.PITCH = TRACK_X, TRACK_W, 0.19
    T.PREFIX, T.OUT, T.PX, T.BURNT = PREFIX, OUT, PX, BURNT
    T.POSES, T.OVERLAYS = POSES, OVERLAYS
    V.collection(COLLECTION)
    hull()
    fittings()
    boxes()
    doors()
    turret()
    cupola()
    gun()
    running_gear()
    interior()
    if BURNT:
        PIECES[:] = tank_burnt.finish_b(types.SimpleNamespace(**{**vars(A), **globals()}))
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
        sedan_export.run(me, "vehicle_tank_b_wreck" if BURNT else "vehicle_tank_b", MOVING, root="tank", parents=PARENTS)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":
    main()
