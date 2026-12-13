"""Eight-wheeled armoured carrier (vehicle_apc_wheeled_a / _wreck), built from the designer's four-view sheet: faceted boat hull
with a real interior and a twin engine bay, turret with its gun, roof and side hatches, windscreen shutters, trim vane,
water-jet cover and eight wheels, each with its own pivot.

Run from the repo root:   blender -b --factory-startup -P tools/build_apc_wheeled.py [-- <stage> [burnt]]
Writes the work .blend and review renders to .superpowers/vehicle-work/apc_wheeled/ (not committed). Stage 8 also writes
the game files (sedan_export.py). Variant burnt is the wreck (apc_wheeled_burnt.py, from its own sheet; work files in
apc_wheeled_burnt/).

Shares the shape helpers of build_apc.py (the tracked carrier), pointed at this vehicle's prefix and colours.
Metres, Z up, +Y forward (Godot -Z), left-hand drive (driver at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys
import types

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apc as A  # noqa: E402  (shape helpers; puts vehicle_lib on the path)
import apc_wheeled_burnt  # noqa: E402
import tyre_tread  # noqa: E402

base, V, W, S, trim = A.base, A.V, A.W, A.S, A.sedan_trim
ngon, ring, prism, rect = A.ngon, A.ring, A.prism, A.base_rect
along_x, along_z = A.along_x, A.along_z
shop, built = A.shop, A.built

STAGE = A.STAGE
BURNT = A.BURNT
OUT = os.path.join(A.ROOT, ".superpowers", "vehicle-work", "apc_wheeled_burnt" if BURNT else "apc_wheeled")
PREFIX, COLLECTION = "APW_", "Vehicle Wheeled Carrier"
PX = 87.5                                    # sheet pixels per metre (about 7.5 m long, 3 m wide)
CELLS = {"Paint": (0, 2), "Inner": (10, 0), "Rubber": (15, 0), "Metal": (6, 0), "Gun": (5, 1), "Engine": (6, 1),
         "Seat": (2, 0), "Red": (12, 0), "Lens": (10, 2), "Black": (15, 1), "Wood": (13, 1)}
if BURNT:
    CELLS.update(apc_wheeled_burnt.CELLS)
A.PREFIX, A.COLLECTION, A.CELLS, A.OUT = PREFIX, COLLECTION, CELLS, OUT
A.ME = types.SimpleNamespace(PREFIX=PREFIX, COLLECTION=COLLECTION)
PIECES = A.PIECES
base.VARIANT = "burnt"                      # review renders show textures (the tyres have one)

WHEEL_R, WHEEL_X = 0.59, 1.20
WHEEL_Y = (2.13, 0.74, -0.975, -2.36)
TURRET = (0.0, 0.73)
HATCH_X, HATCH_Y, HATCH_R = 0.37, 1.80, 0.25
ROOF = 2.21

MOVING = ("Turret", "Gun", "Hatch_Driver", "Hatch_Commander", "Hatch_TroopL", "Hatch_TroopR", "EngineLid", "Shutter_L",
          "Shutter_R", "Door_L", "Door_R", "RearDoor_L", "RearDoor_R", "TrimVane", "JetCover", "Searchlight",
          "SteeringWheel", *(f"Wheel_{s}{i}" for s in "LR" for i in range(1, 5)))
PARENTS = {"Gun": "Turret"}

# hull cross-sections, tail to nose:
# y, belly z, belly x, side x, side chamfer z, side top z, crease x, crease z, roof x, roof z
HULL = ((-3.64, 0.72, 0.78, 0.94, 0.82, 1.10, 1.12, 1.45, 0.88, 1.79),
        (-2.95, 0.52, 0.72, 0.96, 0.70, 1.28, 1.32, 1.45, 0.92, 2.06),
        (-2.55, 0.52, 0.72, 0.96, 0.70, 1.30, 1.42, 1.45, 0.95, ROOF),
        (2.38, 0.52, 0.72, 0.96, 0.70, 1.30, 1.40, 1.45, 0.90, 2.19),
        (2.90, 0.62, 0.70, 0.94, 0.80, 1.30, 1.32, 1.45, 0.93, 1.70),
        (3.74, 1.45, 0.70, 0.76, 1.47, 1.49, 0.80, 1.52, 0.74, 1.59))


# ---- surfaces (outline coordinates -> 3D, d = outwards) -------------------------------------------------------------
def side(s):                                 # the sloped upper side plate, outline in (y, z)
    return lambda y, z, d: (s * (1.41 - (z - 1.45) * 0.62 + 0.85 * d), y, z + 0.527 * d)


def face(x, z, d):                           # the front face with the windscreens, outline in (x, z)
    return (x, 2.90 - (z - 1.70) * 1.06 + 0.686 * d, z + 0.728 * d)


def bow(x, z, d):                            # the lower nose plate
    return (x, 2.90 + (z - 0.62) * 1.012 + 0.703 * d, z - 0.711 * d)


def deck(x, y, d):                           # the sloped engine deck at the back, outline in (x, y)
    return (x, y - 0.358 * d, ROOF + (y + 2.55) * 0.385 + 0.934 * d)


def tail(x, z, d):                           # the rear plate
    return (x, -3.64 - d, z)


def solid(name, mat, outline, to3d, d0, d1, *more):
    """A one-material-list object holding one prism."""
    w = shop(mat, *more)
    prism(w, mat, outline, to3d, d0, d1)
    return w


def glass(name, outlines, to3d, d0, d1, parent=None):
    g = W.Workshop([("glass", "#9EC7DB")], 62)
    for outline in outlines:
        prism(g, "glass", outline, to3d, d0, d1)
    built(g, name, parent=parent).data.materials[0] = trim.glass_material()


# ---- hull -----------------------------------------------------------------------------------------------------------
def hull():
    stations = [(y, [(0, zb), (xb, zb), (xs, zm), (xs, zl), (xc, zc), (xr, zr), (0, zr)])
                for y, zb, xb, xs, zm, zl, xc, zc, xr, zr in HULL]
    w = shop("Paint", "Inner")
    V.loft(w.bm, stations)
    body, _ = w.build(PREFIX + "Body", COLLECTION)
    m = body.modifiers.new("shell", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset, m.material_offset = 0.05, -1.0, True, 1
    V.apply_modifiers(body)

    cut = S.Cutters(A.ME)
    holes = [ngon(*TURRET, 0.55, 12, math.pi / 12),
             ngon(-HATCH_X, HATCH_Y, HATCH_R, 10), ngon(HATCH_X, HATCH_Y, HATCH_R, 10),
             rect(-0.72, -0.24, -1.12, -0.40, 0.08), rect(0.24, 0.72, -1.12, -0.40, 0.08),      # troop hatches
             rect(-0.70, 0.74, -2.30, -1.50, 0.05)]                                             # engine lid
    for outline in holes:
        V.boolean(body, cut.prism(outline, along_z, 2.05, 2.40), "DIFFERENCE")
    for s in (-1, 1):
        V.boolean(body, cut.prism(windscreen(s), face, -0.12, 0.10), "DIFFERENCE")
        for outline in (rect(-0.43, 0.23, 1.53, 2.00, 0.09), rect(-2.21, -1.75, 1.60, 2.02, 0.08)):
            V.boolean(body, cut.prism(outline, side(s), -0.16, 0.12), "DIFFERENCE")
        x0, x1 = sorted((s * 0.08, s * 0.80))                                                   # radiator louvres
        V.boolean(body, cut.prism(rect(x0, x1, -3.50, -2.95, 0.03), deck, -0.14, 0.10), "DIFFERENCE")
    A.repaint_cuts(body)
    V.dissolve_extra(body)
    PIECES.append((body, V.check_object(body)))


def windscreen(s):
    return rect(*sorted((s * 0.15, s * 0.68)), 1.80, 2.00, 0.04)


# ---- exterior fittings ----------------------------------------------------------------------------------------------
def fittings():
    t = shop("Paint", "Metal", "Black", "Red", "Lens", "Wood")
    for s in (-1, 1):
        on = side(s)
        for outline in (rect(1.57, 1.72, 1.77, 1.98, 0.05), rect(0.40, 0.56, 1.77, 1.98, 0.05),      # firing ports
                        rect(-0.74, -0.59, 1.77, 1.98, 0.05)):
            prism(t, "Paint", outline, on, -0.004, 0.025)
        for y0, y1, z in ((1.20, 1.76, 2.07), (-1.14, -0.59, 2.07), (1.32, 1.93, 1.67), (0.48, 1.07, 1.67)):  # rails
            t.tube([on(y0, z, 0.0), on(y0 + 0.05, z + 0.02, 0.055), on(y1 - 0.05, z + 0.02, 0.055), on(y1, z, 0.0)],
                   0.016, "Paint", sides=4)
        # shovel
        prism(t, "Metal", [(-0.80, 1.78), (-0.87, 1.85), (-1.02, 1.85), (-1.02, 1.71), (-0.87, 1.71)], on, 0.012, 0.035)
        t.tube([on(-1.00, 1.78, 0.03), on(-1.70, 1.78, 0.03)], 0.022, "Wood", sides=6)
        for y in (-1.07, -1.52):
            prism(t, "Paint", rect(y - 0.025, y + 0.025, 1.74, 1.82), on, -0.004, 0.058)
        # muffler along the rear flank
        a, b = Vector((s * 1.16, -2.66, 1.93)), Vector((s * 1.16, -3.27, 1.60))
        t.tube([a, b], 0.12, "Paint", sides=8)
        for k in (0.12, 0.5, 0.88):
            t.tube([a.lerp(b, k - 0.035), a.lerp(b, k + 0.035)], 0.135, "Paint", sides=8)
        t.tube([(s * 1.03, -2.40, 2.02), (s * 1.10, -2.52, 2.03), a.lerp(b, 0.03)], 0.062, "Metal", sides=6)
        t.tube([a.lerp(b, 0.97), b + (b - a).normalized() * 0.13], 0.062, "Metal", sides=6)
        for y, z in ((-2.80, 1.74), (-3.15, 1.55)):
            t.box((s * 1.09, y, z), (0.12, 0.05, 0.10), "Paint")
        # lamps on the front bevels, with their guards
        for x, y, z, r, kind in ((1.15, 2.80, 1.72, 0.085, "Lens"), (1.03, 2.66, 1.92, 0.072, "Black" if s > 0 else "Lens")):
            t.cylinder((s * x, y, z), r, 0.13, "Paint", sides=8, rot=(90, 0, 0))
            t.cylinder((s * x, y + 0.07, z), r * 0.75, 0.018, kind, sides=8, rot=(90, 0, 0))
            t.bar((s * x, y - 0.02, z), (s * (x - 0.10), y - 0.12, z - 0.14), (0.04, 0.04), "Paint", chamfer=0.0)
        t.tube([(s * 1.28, 2.78, 1.52), (s * 1.28, 2.93, 1.72), (s * 1.20, 2.93, 1.84), (s * 1.05, 2.90, 1.84),
                (s * 1.02, 2.84, 1.66)], 0.015, "Paint", sides=4)
        # mirrors
        t.tube([(s * 1.17, 2.52, 1.66), (s * 1.38, 2.55, 1.70), (s * 1.45, 2.55, 1.84)], 0.016, "Metal", sides=4)
        t.box((s * 1.46, 2.55, 1.90), (0.13, 0.05, 0.27), "Paint", chamfer=0.02)
        t.box((s * 1.46, 2.522, 1.90), (0.10, 0.008, 0.23), "Lens")
        # side vision blocks of the crew
        for y in (2.02, 2.24):
            prism(t, "Paint", rect(y - 0.08, y + 0.08, 1.93, 2.05), on, -0.004, 0.04)
            prism(t, "Black", rect(y - 0.055, y + 0.055, 1.965, 2.02), on, 0.038, 0.046)
        # bow: towing lugs and the stays of the trim vane
        t.box(bow(s * 0.70, 0.82, 0.04), (0.10, 0.09, 0.11), "Paint", chamfer=0.02, rot=(45, 0, 0))
        t.tube([bow(s * 0.66, 0.82, 0.09), bow(s * 0.66, 0.74, 0.14), bow(s * 0.74, 0.74, 0.14), bow(s * 0.74, 0.82, 0.09)],
               0.018, "Metal", sides=4)
        t.tube([(s * 0.62, 3.80, 1.52), (s * 0.66, 3.58, 1.66), (s * 0.70, 3.42, 1.66)], 0.018, "Paint", sides=4)
        # lower hull: bracket frames between the wheels
        for y in (1.43, -1.67):
            t.tube([(s * 0.99, y + 0.17, 1.30), (s * 1.02, y + 0.10, 1.02), (s * 1.02, y - 0.10, 1.02),
                    (s * 0.99, y - 0.17, 1.30)], 0.022, "Paint", sides=4)
        t.box((s * 0.99, -0.12, 1.02), (0.08, 0.46, 0.66), "Paint", chamfer=0.03)
        # rear plate: stowage boxes, tail lamps, shackles
        x0, x1 = sorted((s * 0.44, s * 1.02))
        prism(t, "Paint", rect(x0, x1, 1.05, 1.50, 0.02), tail, -0.01, 0.15)
        prism(t, "Paint", rect(x0, x1, 1.38, 1.52, 0.02), tail, 0.148, 0.17)
        for x, kind in ((0.88, "Red"), (0.77, "Lens")):
            prism(t, "Black", rect(*sorted((s * (x - 0.05), s * (x + 0.05))), 1.63, 1.72), tail, -0.004, 0.015)
            prism(t, kind, rect(*sorted((s * (x - 0.035), s * (x + 0.035))), 1.645, 1.705), tail, 0.013, 0.025)
        prism(t, "Paint", rect(*sorted((s * 0.56, s * 0.68)), 1.61, 1.74, 0.04), tail, -0.004, 0.02)
        t.tube([tail(s * 0.82, 0.88, 0.0), tail(s * 0.82, 0.80, 0.07), tail(s * 0.70, 0.80, 0.07), tail(s * 0.70, 0.88, 0.0)],
               0.018, "Metal", sides=4)

    # front face: windscreen frames, vision blocks along its top, wiper bar
    for s in (-1, 1):
        S.band(t, "Paint", V.inset(windscreen(s), -0.035), windscreen(s), face, -0.004, 0.012)
    for x in (-0.66, -0.38, -0.13, 0.13, 0.66):
        prism(t, "Paint", rect(x - 0.085, x + 0.085, 2.07, 2.17), face, -0.004, 0.05)
        prism(t, "Black", rect(x - 0.055, x + 0.055, 2.095, 2.145), face, 0.048, 0.056)
    t.tube([face(-0.34, 1.695, 0.03), face(0.30, 1.695, 0.03)], 0.025, "Paint", sides=6)
    # nose: hatch and winch cover
    prism(t, "Paint", [(-0.27, 3.20), (0.22, 3.18), (0.27, 3.52), (-0.16, 3.60), (-0.27, 3.52)],
          lambda x, y, d: (x, y, 1.69 - (y - 2.90) * 0.119 + d), -0.004, 0.028)
    prism(t, "Paint", rect(-0.18, 0.18, 1.34, 1.50, 0.03), bow, -0.004, 0.035)
    # roof: round caps, small rear hatches, antenna base
    for s in (-1, 1):
        t.cylinder((s * 0.66, -1.31, ROOF + 0.02), 0.10, 0.05, "Paint", sides=10)
        x0, x1 = sorted((s * 0.44, s * 0.70))
        prism(t, "Paint", rect(x0, x1, -2.74, -2.44, 0.04), deck, -0.02, 0.04)
        # rear louvres
        x0, x1 = sorted((s * 0.06, s * 0.82))
        S.band(t, "Paint", rect(x0, x1, -3.53, -2.91, 0.04), rect(*sorted((s * 0.10, s * 0.78)), -3.48, -2.97, 0.03),
               deck, -0.01, 0.025)
        for y in (-3.40, -3.28, -3.16, -3.04):
            t.box(deck(s * 0.44, y, -0.01), (0.68, 0.075, 0.016), "Paint", rot=(-8, 0, 0))
    t.cylinder((-0.82, 0.05, ROOF + 0.03), 0.045, 0.08, "Metal", sides=6)
    t.cylinder((0.0, -2.52, ROOF + 0.01), 0.035, 0.05, "Metal", sides=6)
    built(t, "Trim")


# ---- opening parts --------------------------------------------------------------------------------------------------
def hatches():
    for s, name in ((-1, "L"), (1, "R")):
        # armour shutters over the windscreens, hinged at the top
        x0, x1 = sorted((s * 0.10, s * 0.74))
        h = solid("", "Paint", rect(x0, x1, 1.74, 2.04, 0.05), face, 0.014, 0.042, "Metal")
        S.band(h, "Paint", rect(x0 + 0.035, x1 - 0.035, 1.775, 2.005, 0.04), rect(x0 + 0.06, x1 - 0.06, 1.80, 1.98, 0.03),
               face, 0.040, 0.054)
        for x in (x0 + 0.12, x1 - 0.12):
            prism(h, "Metal", rect(x - 0.035, x + 0.035, 2.00, 2.065), face, 0.03, 0.07)
        built(h, "Shutter_" + name, face((x0 + x1) / 2, 2.04, 0.04))
        # side doors: front one hinged at the front edge, rear one at the rear edge
        for part, y0, y1, z0, z1, hinge in (("Door_", -0.46, 0.26, 1.50, 2.03, 0.26),
                                            ("RearDoor_", -2.24, -1.72, 1.57, 2.05, -2.24)):
            on = side(s)
            h = solid("", "Paint", rect(y0, y1, z0, z1, 0.10), on, 0.004, 0.042, "Metal")
            inward = -0.045 if hinge == y1 else 0.045
            for z in (z0 + 0.09, z1 - 0.09):
                prism(h, "Metal", rect(*sorted((hinge, hinge + inward * 2.2)), z - 0.028, z + 0.028), on, 0.038, 0.066)
            y = (y0 + y1) / 2 - (0.08 if hinge == y1 else -0.08)
            h.tube([on(y - 0.07, z0 + 0.20, 0.055), on(y + 0.07, z0 + 0.30, 0.055)], 0.016, "Metal", sides=4)
            built(h, part + name, on(hinge, (z0 + z1) / 2, 0.04))
        # crew hatches on the roof, hinged at the front
        h = solid("", "Paint", ngon(s * HATCH_X, HATCH_Y, HATCH_R + 0.035, 10), along_z, ROOF + 0.008, ROOF + 0.05, "Metal")
        for dx in (-0.12, 0.12):
            h.box((s * HATCH_X + dx, HATCH_Y + HATCH_R, ROOF + 0.045), (0.06, 0.11, 0.035), "Metal")
        built(h, "Hatch_" + ("Driver" if s < 0 else "Commander"), (s * HATCH_X, HATCH_Y + HATCH_R + 0.03, ROOF + 0.04))
        # troop hatches, hinged at the outer edge
        x0, x1 = sorted((s * 0.21, s * 0.75))
        h = solid("", "Paint", rect(x0, x1, -1.15, -0.37, 0.10), along_z, ROOF + 0.008, ROOF + 0.048, "Metal")
        for y in (-1.00, -0.52):
            h.box((s * 0.74, y, ROOF + 0.045), (0.13, 0.06, 0.035), "Metal")
        built(h, "Hatch_Troop" + name, (s * 0.75, -0.76, ROOF + 0.04))

    e = solid("", "Paint", rect(-0.74, 0.78, -2.34, -1.46, 0.05), along_z, ROOF + 0.008, ROOF + 0.042, "Metal")
    for k in range(6):                                             # raised cooling covers
        y = -1.56 - k * 0.135
        prism(e, "Paint", rect(-0.68, 0.72, y - 0.048, y + 0.048, 0.04), along_z, ROOF + 0.04, ROOF + 0.088)
    built(e, "EngineLid", (0.02, -1.46, ROOF + 0.04))

    v = solid("", "Paint", rect(-0.92, 0.92, 0.97, 1.29, 0.05), bow, 0.045, 0.09, "Metal")
    for s in (-1, 1):
        prism(v, "Metal", rect(*sorted((s * 0.80, s * 0.86)), 1.05, 1.21), bow, 0.088, 0.105)
        v.tube([bow(s * 0.50, 0.97, 0.06), bow(s * 0.50, 0.96, -0.005)], 0.035, "Metal", sides=6)
    built(v, "TrimVane", bow(0.0, 0.96, 0.05))

    drop = [(-0.30, 1.33), (-0.18, 1.34), (0.08, 1.20)]
    drop += [(0.02 + 0.27 * math.cos(a), 0.92 + 0.27 * math.sin(a)) for a in (math.radians(d) for d in range(30, -211, -30))]
    j = solid("", "Paint", drop, tail, 0.004, 0.07, "Metal")
    prism(j, "Paint", ngon(0.02, 0.92, 0.17, 10), tail, 0.068, 0.095)
    j.cylinder(tail(-0.22, 1.25, 0.085), 0.03, 0.04, "Metal", sides=6, rot=(90, 0, 0))
    built(j, "JetCover", tail(-0.12, 1.33, 0.05))

    lamp = shop("Paint", "Lens", "Metal")                          # roof searchlight
    lamp.cylinder((0.38, 2.22, 2.30), 0.035, 0.18, "Metal", sides=6)
    lamp.cylinder((0.38, 2.24, 2.42), 0.095, 0.12, "Paint", sides=10, rot=(90, 0, 0))
    lamp.cylinder((0.38, 2.31, 2.42), 0.072, 0.025, "Lens", sides=10, rot=(90, 0, 0))
    built(lamp, "Searchlight", (0.38, 2.22, 2.22))


def turret():
    cx, cy = TURRET
    t = shop("Paint", "Black", "Metal")
    ring(t, "Paint", [(0.55, ROOF + 0.003), (0.68, ROOF + 0.003), (0.68, 2.27), (0.43, 2.655), (0.38, 2.60), (0.55, 2.30)],
         TURRET, 12, math.pi / 12)
    prism(t, "Paint", ngon(cx, cy, 0.405, 12, math.pi / 12), along_z, 2.59, 2.65)
    for x in (-0.23, 0.27):                                        # lifting tabs on top
        t.box((x, 0.84, 2.66), (0.08, 0.10, 0.025), "Paint")
    for x, y in ((-0.30, 0.55),):                                  # sight
        t.box((x, y, 2.685), (0.11, 0.09, 0.08), "Paint", chamfer=0.012)
        t.box((x, y + 0.047, 2.695), (0.075, 0.01, 0.035), "Black")
    for a in (50, 215, 325):                                       # vision slits round the slope
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        t.box((cx + c * 0.575, cy + d * 0.575, 2.45), (0.12, 0.03, 0.055), "Black",
              rot=(33, 0, math.degrees(math.atan2(-c, d))))
    for x in (-0.22, 0.22):                                        # gun cheeks
        t.box((x, cy + 0.54, 2.44), (0.10, 0.20, 0.26), "Paint", chamfer=0.02)
    built(t, "Turret", (cx, cy, ROOF))

    g = shop("Gun", "Paint", "Metal")
    g.box((0, 1.27, 2.45), (0.33, 0.13, 0.22), "Paint", chamfer=0.03)
    g.box((0, 1.02, 2.46), (0.14, 0.42, 0.13), "Gun", chamfer=0.015)              # breech inside the turret
    g.cylinder((0.02, 1.52, 2.50), 0.042, 0.40, "Gun", sides=8, rot=(90, 0, 0))
    g.cylinder((0.02, 1.86, 2.50), 0.022, 0.36, "Gun", sides=6, rot=(90, 0, 0))
    g.cylinder((0.02, 1.74, 2.50), 0.036, 0.04, "Gun", sides=6, rot=(90, 0, 0))
    g.cylinder((0.02, 2.06, 2.50), 0.033, 0.08, "Gun", sides=6, rot=(90, 0, 0))
    g.cylinder((-0.09, 1.52, 2.43), 0.018, 0.42, "Gun", sides=6, rot=(90, 0, 0)) # coaxial gun
    built(g, "Gun", (0, 1.25, 2.45), parent="Turret")


# ---- running gear ---------------------------------------------------------------------------------------------------
# tyre section by (along the axle, radius), and where each point sits across the tread texture (0..1)
TYRE = ((-0.15, 0.37), (-0.20, 0.46), (-0.185, 0.545), (-0.12, WHEEL_R), (0.12, WHEEL_R), (0.185, 0.545), (0.20, 0.46),
        (0.06, 0.36))
TYRE_V = (0.0, 0.10, 0.22, 0.32, 0.68, 0.78, 0.90, 1.0)
PITCHES = 16                                 # tread blocks round the tyre, one texture tile each


# the bare rim's well and flanges, shown where the tyre burnt off
RIM = ((-0.14, 0.36), (-0.15, 0.42), (-0.11, 0.42), (-0.09, 0.375), (0.09, 0.375), (0.11, 0.42), (0.15, 0.42),
       (0.14, 0.355), (0.05, 0.355))


def wheel(s, name, y, bare=False):
    w = shop("Rubber", "Paint", "Metal", "Black")
    turn = (0, 90 * s, 0)                                         # lathe axis pointing out of the vehicle
    pos = (s * WHEEL_X, y, WHEEL_R)
    if bare:
        w.lathe(list(RIM), "Paint", sides=PITCHES, rot=turn, pos=pos)
    else:
        w.lathe(list(TYRE), "Rubber", sides=PITCHES, rot=turn, pos=pos)
    w.lathe([(0.05, 0.37), (0.18, 0.36), (0.15, 0.31), (0.10, 0.29), (0.12, 0.19), (0.17, 0.15), (0.17, 0.095),
             (0.22, 0.085), (0.225, 0.0)], "Paint", sides=14, rot=turn, pos=pos)
    for k in range(7):
        a = 2 * math.pi * k / 7
        w.cylinder((s * (WHEEL_X + 0.17), y + 0.122 * math.sin(a), WHEEL_R + 0.122 * math.cos(a)), 0.017, 0.035, "Metal",
                   sides=5, rot=turn)
    ob = built(w, name, pos)
    ob.data.transform(Matrix.Rotation(math.pi / PITCHES, 4, "X"))  # a corner of the section at the bottom, on the ground
    if not bare:
        tyre_tread.wrap(ob, s, TYRE, TYRE_V, PITCHES, OUT)


def running_gear():
    c = shop("Metal", "Paint", "Black")
    for i, y in enumerate(WHEEL_Y, 1):
        for s, letter in ((-1, "L"), (1, "R")):
            wheel(s, f"Wheel_{letter}{i}", y)
            c.cylinder((s * 0.78, y, WHEEL_R), 0.055, 0.54, "Metal", sides=8, rot=(0, 90, 0))          # half shaft
            c.cylinder((s * 0.985, y, WHEEL_R), 0.13, 0.07, "Black", sides=8, rot=(0, 90, 0))
            lead = 0.30 if i in (1, 3) else -0.30
            c.bar((s * 0.97, y + lead, 0.76), (s * 0.97, y, WHEEL_R), (0.06, 0.09), "Paint", chamfer=0.0)  # swing arm
            c.tube([(s * 0.95, y - lead * 0.5, 1.10), (s * 0.97, y, WHEEL_R + 0.06)], 0.03, "Metal", sides=6)
        c.box((0, y, 0.47), (0.36, 0.30, 0.14), "Metal", chamfer=0.04)                                 # differential
        c.cylinder((0, y, 0.50), 0.045, 1.30, "Metal", sides=6, rot=(0, 90, 0))
    c.cylinder((0, (WHEEL_Y[0] + WHEEL_Y[-1]) / 2, 0.47), 0.035, WHEEL_Y[0] - WHEEL_Y[-1], "Black", sides=6, rot=(90, 0, 0))
    for y, long in ((1.45, 0.60), (-0.12, 0.80), (-1.66, 0.55)):
        c.box((0, y, 0.51), (0.90, long, 0.025), "Paint", chamfer=0.05)                                # belly plates
    built(c, "Suspension")


# ---- interior -------------------------------------------------------------------------------------------------------
def interior():
    p = shop("Inner", "Metal", "Black", "Paint")
    p.box((0, 0.52, 0.665), (1.56, 3.77, 0.02), "Inner")                                  # floor
    prism(p, "Inner", [(-0.68, 0.60), (0.68, 0.60), (0.88, 0.76), (0.88, 1.34), (1.20, 1.52), (0.80, 2.10), (-0.80, 2.10),
                       (-1.20, 1.52), (-0.88, 1.34), (-0.88, 0.76)], lambda x, z, d: (x, d, z), -1.40, -1.37)     # firewall
    p.box((0, -1.355, 1.25), (0.60, 0.02, 0.70), "Black")                                 # engine access door
    p.box((-HATCH_X, 2.56, 1.50), (0.56, 0.09, 0.22), "Black", rot=(-30, 0, 0))           # instrument panel
    p.box((HATCH_X, 2.52, 1.48), (0.40, 0.16, 0.18), "Paint", chamfer=0.02)               # commander's radio
    p.tube([(-HATCH_X, 2.62, 0.90), (-HATCH_X, 2.34, 1.36)], 0.032, "Metal", sides=6)     # steering column
    for x in (-HATCH_X - 0.14, -HATCH_X, -HATCH_X + 0.14):
        p.box((x, 2.62, 0.74), (0.09, 0.15, 0.03), "Metal", rot=(40, 0, 0))               # pedals
    p.tube([(-0.08, 2.00, 0.67), (-0.08, 2.08, 1.10)], 0.018, "Metal")                    # gear lever
    for x, y in ((0.72, 0.55), (-0.72, 0.55)):                                            # ammunition drums by the turret
        p.box((x, y, 0.80), (0.20, 0.34, 0.26), "Paint", chamfer=0.012)
    built(p, "Interior")

    s = shop("Seat", "Metal", "Paint", "Red")
    for x in (-HATCH_X, HATCH_X):                                                          # driver and commander
        s.box((x, 1.72, 0.848), (0.20, 0.20, 0.34), "Metal")
        s.box((x, 1.72, 1.06), (0.42, 0.42, 0.10), "Seat", chamfer=0.03)
        s.box((x, 1.50, 1.39), (0.40, 0.09, 0.58), "Seat", chamfer=0.02, rot=(8, 0, 0))
    s.box((0, 0.55, 1.30), (0.34, 0.30, 0.07), "Seat", chamfer=0.02)                       # gunner's sling seat
    for x in (-0.16, 0.16):
        s.tube([(x, 0.46, 1.30), (x * 2.2, 0.50, 2.14)], 0.016, "Metal")
    for x in (-0.55, 0.55):                                                                # troop benches
        s.box((x, -0.66, 1.00), (0.40, 1.30, 0.085), "Seat", chamfer=0.02)
        s.box((x * 0.60, -0.66, 1.30), (0.07, 1.30, 0.40), "Seat", chamfer=0.02)
        for y in (-1.22, -0.10):
            s.box((x, y, 0.823), (0.05, 0.06, 0.29), "Metal")
    s.cylinder((0.77, -1.22, 0.93), 0.075, 0.44, "Red", sides=8)
    built(s, "Seats")

    e = shop("Engine", "Metal", "Black", "Red")                    # twin engines, radiators under the louvres
    for x in (-0.38, 0.38):
        e.box((x, -1.98, 0.90), (0.50, 0.80, 0.46), "Engine", chamfer=0.06)
        e.box((x, -1.98, 1.19), (0.26, 0.74, 0.14), "Metal", chamfer=0.03)
        for y in (-2.22, -2.02, -1.82):
            e.cylinder((x, y, 1.28), 0.035, 0.05, "Black", sides=6)
        e.cylinder((x, -1.66, 1.36), 0.13, 0.12, "Black", sides=10)                       # air cleaner
        e.box((x, -2.55, 0.85), (0.34, 0.34, 0.30), "Engine", chamfer=0.04)               # gearbox
        e.box((x * 1.15, -3.20, 1.30), (0.64, 0.46, 0.20), "Black")                       # radiator
        for k in range(6):
            e.box((x * 1.15 - 0.25 + k * 0.10, -3.20, 1.42), (0.035, 0.44, 0.05), "Metal")
        e.box((x * 1.15, -3.15, 0.94), (0.10, 0.10, 0.52), "Metal")                       # radiator leg
        e.tube([(x * 1.1, -2.30, 1.18), (x * 1.2, -2.70, 1.38), (x * 1.15, -2.98, 1.32)], 0.045, "Red", sides=6)
    built(e, "Engine")

    steer = shop("Black", "Metal")
    centre = Vector((-HATCH_X, 2.32, 1.39))
    up = Vector((0, 0.52, 0.854))
    loop = [centre + Vector((1, 0, 0)) * 0.19 * math.cos(a) + up * 0.19 * math.sin(a)
            for a in (2 * math.pi * k / 12 for k in range(13))]
    steer.tube(loop, 0.022, "Black", sides=4)
    for k in (0, 4, 8):
        steer.tube([centre, loop[k]], 0.014, "Metal", sides=4)
    built(steer, "SteeringWheel", tuple(centre))
    V.empty("SteeringAxis", tuple(centre), None, COLLECTION)

    V.empty("Cam_Driver", (-HATCH_X, 1.76, 1.92), None, COLLECTION)
    for i, pos in enumerate(((-0.55, -0.30, 1.05), (0.55, -0.30, 1.05), (-0.55, -1.00, 1.05), (0.55, -1.00, 1.05)), 1):
        V.empty(f"Slot_Troop_{i}", pos, None, COLLECTION)


# ---- checks and renders ---------------------------------------------------------------------------------------------
def clipping():
    trees = {o.name.removeprefix(PREFIX): A.tree(o) for o, _ in PIECES}
    wheels = [n for n in trees if n.startswith("Wheel_")]
    pairs = [(w, other) for w in wheels for other in ("Body", "Trim", "TrimVane")]
    pairs += [("Engine", other) for other in ("Body", "Interior", "Seats")]
    pairs += [("Interior", "Body"), ("Seats", "Body"), ("Seats", "Interior"), ("SteeringWheel", "Body"), ("Turret", "Body"), ("Gun", "Body")]
    pairs += [("Turret", other) for other in ("Hatch_Driver", "Hatch_Commander", "Hatch_TroopL", "Trim", "Searchlight")]
    pairs += [(d, "Trim") for d in ("Door_L", "Door_R", "RearDoor_L", "RearDoor_R", "Shutter_L", "Shutter_R", "JetCover")]
    bad = []
    for a, b in pairs:
        if a in trees and b in trees:
            n = len(trees[a].overlap(trees[b]))
            if n:
                bad.append((a, b, n))
    print("CLIP", bad)


def see_through():
    """Under every open roof hatch there is a floor or machinery, never the ground."""
    lids = [o for o in (bpy.data.objects.get(PREFIX + n) for n in ("Hatch_Driver", "Hatch_Commander", "Hatch_TroopL",
                                                  "Hatch_TroopR", "EngineLid", "Turret", "Gun", "Searchlight")) if o]
    for o in lids:
        o.hide_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    for name, (x, y), reach in (("driver", (-HATCH_X, HATCH_Y), 0.15), ("commander", (HATCH_X, HATCH_Y), 0.15),
                                ("troopL", (-0.48, -0.76), 0.20), ("troopR", (0.48, -0.76), 0.20),
                                ("engine", (0.0, -1.90), 0.35), ("turret", TURRET, 0.35)):
        bad = 0
        for i in range(11):
            for j in range(11):
                at = (x + (i / 5 - 1) * reach, y + (j / 5 - 1) * reach, 3.2)
                hit, where, *_ = bpy.context.scene.ray_cast(dg, at, (0, 0, -1))
                bad += not hit or where.z < (0.28 if BURNT else 0.45)   # the wreck sits lower
        print("SEE-THROUGH", name, bad)
    for o in lids:
        o.hide_set(False)


UP_R, UP_L = (-0.527, 0, 0.85), (0.527, 0, 0.85)                  # hinge lines of the side doors, up the plate
POSES = (("Turret", (0, 0, 1), 35), ("Gun", (1, 0, 0), 18), ("Hatch_Driver", (1, 0, 0), -80),
         ("Hatch_Commander", (1, 0, 0), -80), ("Hatch_TroopL", (0, 1, 0), -95), ("Hatch_TroopR", (0, 1, 0), 95),
         ("EngineLid", (1, 0, 0), -65), ("Shutter_L", (1, 0, 0), 70), ("Shutter_R", (1, 0, 0), 70),
         ("Door_R", UP_R, 80), ("Door_L", UP_L, -80), ("RearDoor_R", UP_R, -80), ("RearDoor_L", UP_L, 80),
         ("TrimVane", (1, 0, 0), 30), ("JetCover", (1, 0, 0), -70), ("SteeringWheel", (0, -0.854, 0.52), 60))
GROUND, GROUND_REAR = (352, 752) if BURNT else (367, 753)      # the sheet's ground lines
OVERLAYS = (("side", (60, 110, 680, 270), (-12, 0.0, (GROUND - 245) / PX), (90, 0, -90)),
            ("front", (780, 110, 330, 270), (-0.043, 12, (GROUND - 245) / PX), (90, 0, 180)),
            ("rear", (780, 495, 330, 270), (0.043, -12, (GROUND_REAR - 630) / PX), (90, 0, 0)),
            ("top", (60, 495, 680, 265), (0.014, 0.0, 12), (0, 0, -90)))


def review():
    centre = Vector((0, 0, 1.30))

    def shot(name, target, az, el, size, res=(1400, 900)):
        base.view(Vector(target), az, el, size, res, os.path.join(OUT, f"stage{STAGE}_{name}.png"))
    shot("front34", centre, -35, 22, 8.6)
    shot("rear34", centre, 145, 24, 8.6)
    shot("side", centre, -90, 0, 8.2)
    shot("front", centre, 0, 2, 3.8, (1000, 900))
    shot("rear", centre, 180, 2, 3.8, (1000, 900))
    shot("under", (0, 0, 0.7), -50, -40, 8.2)
    for name, box, loc, rot in OVERLAYS:                           # transparent renders at the sheet's framing
        x, y, w, h = box
        cam = base.camera("cam", loc, rot, max(w, h) / PX, (w * 3, h * 3))
        base.shoot(os.path.join(OUT, f"over_{name}.png"), transparent=True)
        bpy.data.objects.remove(cam)
    moved = []
    for part, axis, deg in () if BURNT else POSES:                  # the wreck already hangs open
        o = bpy.data.objects[PREFIX + part]
        o.rotation_mode = "AXIS_ANGLE"
        o.rotation_axis_angle = (math.radians(deg), *axis)
        moved.append(o)
    shot("open_front", centre, -40, 36, 9.0)                       # the wreck: high front and rear views
    shot("open_rear", centre, 140, 30, 9.0)
    for o in moved:
        o.rotation_axis_angle = (0, 0, 0, 1)
        o.rotation_mode = "XYZ"
    hidden = [o for o, _ in PIECES if o.name.removeprefix(PREFIX) in ("Body", "Trim", "EngineLid", "Turret", "Gun",
              "Searchlight", "Hatch_Driver", "Hatch_Commander", "Hatch_TroopL", "Hatch_TroopR", "Shutter_L",
              "Shutter_R", "Windscreen", "Door_L", "Door_R", "RearDoor_L", "RearDoor_R")]
    for o in hidden:
        o.hide_render = True
    shot("inside", (0, 0, 0.9), -70, 52, 8.0)
    for o in hidden:
        o.hide_render = False


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    V.collection(COLLECTION)
    hull()
    fittings()
    glass("Windscreen", [V.inset(windscreen(s), -0.015) for s in (-1, 1)], face, -0.032, -0.022)
    hatches()
    turret()
    running_gear()
    interior()
    if BURNT:
        PIECES[:] = apc_wheeled_burnt.finish(types.SimpleNamespace(**{**vars(A), **globals()}))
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
        me = types.SimpleNamespace(**{**vars(A), **globals()})
        sedan_export.run(me, "vehicle_apc_wheeled_" + ("wreck" if BURNT else "a"), MOVING, root="apc", parents=PARENTS)
    print("DONE stage", STAGE, OUT)


if __name__ == "__main__":
    main()
