"""Builds the vehicles of the props common set (docs/superpowers/specs/art/props-common-set-design.md, section 3).

Run from the repo root:  blender -b --python tools/build_vehicles.py [-- id ...]
With no ids every vehicle is built. Writes assets/source/vehicles/<id>.blend, assets/models/vehicles/<id>.glb and
preview renders. Rebuilding overwrites hand edits in the .blend files.

Metres, origin at the floor centre, the vehicle faces Blender +Y (Godot -Z), Z up. Vehicles have box collision from
the layout, so no collision meshes are exported. No brand names, badges or real markings: period-like shapes only.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from build_ak import obj, skin  # noqa: E402
from build_props_common import (BLACK, BRASS_L, CANVAS, CONCRETE_D, GREEN, KHAKI, METAL, METAL_D, OLIVE, RED, RED_D, RED_L,  # noqa: E402
                                RUBBER, RUST, RUST_D, STEEL, STEEL_D, STEEL_L, TIMBER, TIMBER_D, WHITE, WHITE_D,
                                WHITE_L, WOOD, beam, block, clear, drum, finish, join_all, tube)

GLASS = (1, 1)
SEAT = (2, 1)
CHAR, CHAR_D = (11, 0), (15, 1)
HERO = (1, 1.25, .6)


def loft(name, stations, color):
    """Cross-sections along Y: (y, half profile [(x, z) bottom to top]); mirrored into full rings."""
    rings = []
    for y, half in stations:
        rings.append([Vector((x, y, z)) for x, z in half] + [Vector((-x, y, z)) for x, z in reversed(half)])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def boxy(w, zb, zt):
    """A chamfered box cross-section, half profile."""
    return [(w * .94, zb), (w, zb + .1), (w, zt - .1), (w * .92, zt), (w * .55, zt)]


def round_ring(w, zb, zt, n=6, e=.62):
    """A rounded cross-section (superellipse), half profile from the bottom to the top."""
    zm, hz = (zb + zt) / 2, (zt - zb) / 2
    out = []
    for k in range(n):
        a = math.radians(-90 + (k + .5) * 180 / n)
        c, s = math.cos(a), math.sin(a)
        out.append((w * math.copysign(abs(c) ** e, c), zm + hz * math.copysign(abs(s) ** e, s)))
    return out


def wheel(name, x, y, z, r, width, tyre=RUBBER, rim=STEEL, sides=14, rim_r=None, bare=False):
    """Tyre and hub on the X axis; outward is the sign of x. bare: a burnt wheel, rim only."""
    out = x / abs(x)
    parts = []
    if not bare:
        parts.append(drum(name + "_tyre", (x - out * width / 2, y, z), (x + out * width / 2, y, z), r, tyre, sides))
    parts.append(drum(name + "_hub", (x - out * width * .3, y, z), (x + out * width * .56, y, z), rim_r or r * .55, rim, 6))
    return parts


def seat_row(x_list, y, z, back_lean=0.0, color=SEAT):
    parts = []
    for i, x in enumerate(x_list):
        parts.append(block(f"seat{y}_{i}", (x, y, z + .06), (.52, .5, .12), color))
        parts.append(block(f"seatback{y}_{i}", (x, y - .26, z + .2), (.52, .1, .38), color))
    return parts


# ---------------------------------------------------------------- sedan

def sedan(body, dark, light, burnt=False, loaded=False):
    """Four-door sedan, 4.5 x 1.78 x 1.46 m, period-like (no marque)."""
    w = .89
    stations = [(2.25, .86, .40, .70), (2.12, .89, .30, .78), (1.6, w, .28, .90), (.95, w, .28, .95), (-1.1, w, .28, .98),
                (-1.9, w, .28, .95), (-2.15, .88, .32, .85), (-2.25, .85, .36, .78)]
    parts = [loft("lower", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in stations], body)]
    # greenhouse: glass between the pillars, a roof slab on top
    glass = [(.9, .86, .95, .96), (.33, .84, .95, 1.4), (-.62, .84, .95, 1.4), (-1.1, .86, .95, 1.0)]
    if not burnt:
        parts.append(loft("glass", [(y, [(ww, zb), (ww * .78, zt)]) for y, ww, zb, zt in glass], GLASS))
    parts.append(loft("roof", [(.45, [(.62, 1.4), (.5, 1.46)]), (-.7, [(.62, 1.4), (.5, 1.46)])], dark if not burnt else CHAR))
    for s in (-1, 1):
        parts.append(beam("pillarA", (s * .85, .9, .95), (s * .68, .33, 1.4), .07, .05, dark, up=(0, 0, 1)))
        parts.append(block("pillarB", (s * .86, -.15, 1.18), (.04, .08, .46), dark))
        parts.append(beam("pillarC", (s * .85, -.62, 1.4), (s * .86, -1.1, .98), .08, .05, dark, up=(0, 0, 1)))
        for y in (.82, -.15, -1.0):                       # door seams
            parts.append(block("seam", (s * .897, y, .62), (.012, .014, .52), BLACK))
        for y in (.3, -.5):                                # handles
            parts.append(block("handle", (s * .9, y, .86), (.014, .13, .03), STEEL_L))
        parts.append(block("mirror", (s * .96, .78, 1.0), (.1, .06, .08), dark))
        # wheel arches, wheels
        for y in (1.35, -1.35):
            parts.append(drum("arch", (s * .885, y, .34), (s * .9, y, .34), .34, BLACK, 12))
            parts += wheel("wheel", s * .8, y, .31, .31, .21, bare=burnt, sides=12)
        parts.append(block("headlight", (s * .6, 2.255, .6), (.24, .05, .15), WHITE_L))
        parts.append(block("taillight", (s * .62, -2.255, .62), (.22, .04, .1), RED))
        parts.append(block("indicator", (s * .74, 2.25, .5), (.1, .05, .06), BRASS_L))
    for x in (-.35, .15):                                   # wipers
        parts.append(beam("wiper", (x, .75, 1.0), (x + .3, .72, 1.22), .025, .015, BLACK, up=(0, 1, 0)))
    parts.append(drum("exhaust", (.5, -1.7, .3), (.5, -2.3, .3), .035, METAL_D, 6))
    parts.append(block("fuel_cap", (.9, -1.3, .9), (.02, .1, .1), STEEL_L))
    parts.append(block("grille", (0, 2.26, .55), (.8, .04, .17), BLACK))
    parts.append(block("bumper_front", (0, 2.3, .42), (1.82, .12, .1), STEEL))
    parts.append(block("bumper_rear", (0, -2.3, .42), (1.82, .12, .1), STEEL))
    parts.append(block("plate_front", (0, 2.34, .42), (.5, .02, .11), WHITE))
    parts.append(block("plate_rear", (0, -2.34, .55), (.5, .02, .11), WHITE))
    if not burnt:
        parts += seat_row((-.4, .4), .45, .95) + seat_row((0,), -.7, .95)
        parts.append(block("dash", (0, .72, 1.08), (1.5, .3, .22), SEAT))
        parts.append(tube("steering", .5, .53, .19, .15, 1.15, METAL_D, 8))
        parts[-1].location.x = -.4
    else:
        parts += seat_row((-.4, .4), .45, .95, color=CHAR_D)
    if loaded:
        parts += luggage()
    return join_all("sedan", parts)


def luggage():
    """A mattress and cases tied on the roof."""
    top = 1.46
    parts = [block("mattress", (0, -.1, top + .13), (1.35, 1.85, .22), WHITE_D),
             block("mattress_stripe", (0, -.1, top + .245), (1.1, 1.6, .02), WHITE),
             block("case_a", (-.35, .0, top + .42), (.7, .45, .3), TIMBER),
             block("case_b", (.3, -.4, top + .4), (.6, .4, .26), TIMBER_D),
             block("bundle", (.2, .35, top + .4), (.5, .4, .28), CANVAS)]
    for y in (.65, -.15, -.85):                              # ropes over the load and down the sides
        parts.append(block("rope_top", (0, y, top + .27), (1.4, .04, .03), WOOD))
        for s in (-1, 1):
            parts.append(block("rope_side", (s * .7, y, top + .15), (.03, .04, .3), WOOD))
    return parts


# ---------------------------------------------------------------- small car

def car_small(body, dark, light, burnt=False):
    """Small rounded two-door car, 4.0 x 1.55 x 1.5 m, period-like (no marque)."""
    st = [(2.02, .52, .38, .62), (1.85, .68, .30, .74), (1.5, .84, .26, .80), (1.0, .79, .24, .86), (.2, .78, .24, .88),
          (-.6, .78, .24, .88), (-1.0, .79, .24, .86), (-1.25, .84, .26, .84), (-1.7, .72, .26, .78), (-1.95, .56, .34, .66)]
    parts = [loft("lower", [(y, round_ring(ww, zb, zt)) for y, ww, zb, zt in st], body)]
    cab = [(.75, .7, .86, .92), (.35, .66, .86, 1.3), (-.1, .6, .86, 1.42), (-.55, .6, .86, 1.38), (-.95, .68, .86, 1.2),
           (-1.15, .72, .86, .92)]
    if not burnt:
        parts.append(loft("glass", [(y, round_ring(ww, zb, zt, 5, .7)) for y, ww, zb, zt in cab], GLASS))
    parts.append(loft("roof", [(.15, [(.5, 1.395), (.42, 1.45)]), (-.7, [(.5, 1.36), (.42, 1.41)])], body if not burnt else CHAR))
    for s in (-1, 1):
        parts.append(beam("pillarA", (s * .7, .75, .9), (s * .5, .2, 1.4), .07, .05, dark, up=(0, 0, 1)))
        parts.append(beam("pillarC", (s * .68, -.7, 1.3), (s * .72, -1.12, .9), .1, .05, dark, up=(0, 0, 1)))
        parts.append(block("seam", (s * .79, .3, .62), (.012, .014, .5), BLACK))
        parts.append(block("seam", (s * .79, -.7, .62), (.012, .014, .5), BLACK))
        parts.append(block("handle", (s * .8, .2, .8), (.014, .12, .03), STEEL_L))
        for y in (1.3, -1.25):
            parts.append(drum("arch", (s * .83, y, .33), (s * .85, y, .33), .33, BLACK, 12))
            parts += wheel("wheel", s * .74, y, .3, .3, .2, bare=burnt)
        parts.append(drum("headlight", (s * .5, 1.78, .66), (s * .5, 1.88, .66), .1, WHITE_L, 8))
        parts.append(block("taillight", (s * .45, -1.95, .62), (.16, .06, .1), RED))
        parts.append(block("running_board", (s * .86, .0, .22), (.12, 1.7, .04), METAL_D))
    parts.append(block("bumper_front", (0, 2.0, .35), (1.4, .1, .09), STEEL))
    parts.append(block("bumper_rear", (0, -1.98, .35), (1.4, .1, .09), STEEL))
    parts.append(block("plate_rear", (0, -1.99, .56), (.42, .02, .1), WHITE))
    parts.append(drum("exhaust", (.35, -1.6, .3), (.35, -2.15, .3), .035, METAL_D, 6))
    for x in (-.28, .12):
        parts.append(beam("wiper", (x, .72, .98), (x + .28, .68, 1.2), .025, .015, BLACK, up=(0, 1, 0)))
    parts.append(block("hood_ridge", (0, 1.45, .83), (.08, 1.2, .03), dark))
    if not burnt:
        parts += seat_row((-.3, .3), .2, .9) + seat_row((0,), -.65, .9)
        parts.append(tube("steering", .45, .48, .17, .14, 1.1, METAL_D, 8))
        parts[-1].location.x = -.3
    return join_all("car_small", parts)


# ---------------------------------------------------------------- cargo truck

def truck_cargo(body, dark, canvas, canvas_d, burnt=False, wreck=False):
    """Medium cargo truck with a canvas back, 7.1 x 2.4 x 3.1 m, period-like (no marque). wreck: burnt out, bows only."""
    w = 1.1
    glass_c = GLASS
    parts = []
    # chassis rails and cross bars
    for s in (-1, 1):
        parts.append(block("rail", (s * .6, -.05, .88), (.14, 7.0, .2), METAL_D))
    for y in (3.2, 1.8, .3, -1.9, -3.3):
        parts.append(block("cross", (0, y, .86), (1.3, .12, .12), METAL_D))
    # hood and cab
    hood = [(3.5, .98, 1.02, 1.5), (3.4, 1.02, .95, 1.72), (2.0, w, .95, 1.78)]
    parts.append(loft("hood", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in hood], body))
    cab = [(2.0, w, .95, 1.78), (.55, w, .95, 1.78)]
    parts.append(loft("cab_lower", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in cab], body))
    if not wreck:
        parts.append(loft("cab_glass", [(1.9, [(1.04, 1.78), (.96, 1.8)]), (1.5, [(1.04, 1.78), (.96, 2.6)]), (.7, [(1.04, 1.78), (.96, 2.6)]),
                                        (.58, [(1.04, 1.78), (.96, 1.9)])], glass_c))
    parts.append(loft("cab_roof", [(1.7, [(.98, 2.58), (.88, 2.66)]), (.55, [(.98, 2.58), (.88, 2.66)])], dark if not burnt else CHAR))
    for s in (-1, 1):
        parts.append(beam("pillarA", (s * 1.05, 1.95, 1.78), (s * 1.0, 1.55, 2.6), .1, .06, dark, up=(0, 0, 1)))
        parts.append(block("pillarB", (s * 1.06, .55, 2.2), (.06, .12, .84), dark))
        parts.append(block("seam", (s * 1.108, 1.3, 1.35), (.012, .016, .8), BLACK))
        parts.append(block("handle", (s * 1.115, 1.0, 1.55), (.016, .16, .04), STEEL_L))
        parts.append(block("step", (s * 1.12, 1.25, .62), (.22, .6, .05), METAL_D))
        parts.append(beam("mirror_arm", (s * 1.1, 1.75, 2.0), (s * 1.42, 1.75, 2.15), .05, .04, METAL_D, up=(0, 1, 0)))
        parts.append(block("mirror", (s * 1.45, 1.75, 2.1), (.06, .1, .4), dark))
        parts.append(block("fender", (s * 1.12, 2.5, 1.14), (.46, 1.1, .08), body))
        parts.append(drum("headlight", (s * .72, 3.5, 1.28), (s * .72, 3.58, 1.28), .11, WHITE_L, 8))
        parts.append(block("blinker", (s * .98, 3.48, 1.05), (.12, .06, .08), BRASS_L))
        parts.append(block("taillight", (s * .95, -3.52, 1.0), (.2, .05, .14), RED))
        # wheels: front axle and a rear tandem
        for y in (2.5, -1.2, -2.6):
            parts.append(drum("arch", (s * 1.08, y, .55), (s * 1.1, y, .55), .55, BLACK, 12))
            parts += wheel("wheel", s * .98, y, .55, .55, .32, bare=wreck and (y == -2.6 and s == 1 or y == 2.5 and s == -1),
                           sides=14, rim_r=.3)
    parts.append(block("grille", (0, 3.52, 1.28), (1.0, .06, .5), BLACK))
    for x in (-.3, 0, .3):
        parts.append(block("grille_bar", (x, 3.56, 1.28), (.04, .03, .46), STEEL))
    parts.append(block("bumper", (0, 3.62, .82), (2.3, .16, .16), METAL_D))
    parts.append(drum("tow_hook", (.0, 3.7, .8), (.0, 3.55, .8), .035, STEEL, 6))
    parts.append(drum("exhaust", (.95, 1.2, .95), (.95, 1.2, 2.5), .05, METAL_D, 6))
    parts.append(drum("fuel_tank", (-.75, -.3, .85), (-.75, .7, .85), .3, METAL, 10))
    if not wreck:
        parts += seat_row((0,), 1.3, 1.75)
        parts.append(tube("steering", 1.55, 1.59, .24, .2, 2.2, METAL_D, 8))
        parts[-1].location.x = -.4
    # bed: floor, boards, tailgate
    parts.append(block("floor", (0, -1.55, 1.12), (2.3, 3.9, .1), TIMBER))
    for s in (-1, 1):
        parts.append(block("side_board", (s * 1.12, -1.55, 1.4), (.06, 3.9, .5), WOOD))
    parts.append(block("front_board", (0, .38, 1.4), (2.3, .06, .5), WOOD))
    parts.append(block("tailgate", (0, -3.5, 1.36), (2.3, .06, .42), WOOD))
    for y in (-.4, -1.55, -2.7):
        parts.append(block("bed_support", (0, y, .98), (2.0, .1, .1), METAL_D))
    # canvas over the bed: bows, and the tarp unless wrecked
    arch = lambda k, lift=0.0: [(1.06 * k, 1.4), (1.1 * k, 2.2 + lift), (.9 * k, 2.85 + lift), (.5 * k, 3.1 + lift), (.2 * k, 3.12 + lift)]
    bows = (.25, -.85, -1.95, -3.05)
    if not wreck:
        parts.append(loft("canvas", [(.3, arch(.98)), (-3.4, arch(.98))], canvas))
        for y in bows:
            parts.append(loft("bow", [(y + .04, arch(1.0, .015)), (y - .04, arch(1.0, .015))], canvas_d))
    else:
        for y in bows:                                       # burnt-out bows: arch frames, no tarp
            pts = [(-x, z) for x, z in reversed(arch(1.0))] + [(x, z) for x, z in arch(1.0)]
            for (xa, za), (xb, zb) in zip(pts, pts[1:]):
                parts.append(beam("bow", (xa, y, za), (xb, y, zb), .06, .05, CHAR_D, up=(0, 1, 0)))
        for s in (-1, 1):
            parts.append(beam("bow_rail", (s * 1.1, .3, 2.2), (s * 1.1, -3.4, 2.2), .05, .05, CHAR_D, up=(1, 0, 0)))
    return join_all("truck_cargo", parts)


MODELS = {
    "vehicle_car_sedan_a": lambda: sedan(GREEN, (3, 1), (3, 2)),
    "vehicle_car_sedan_b": lambda: sedan(KHAKI, (2, 1), (2, 2)),
    "vehicle_car_sedan_burnt": lambda: sedan(RUST_D, CHAR, CHAR, burnt=True),
    "vehicle_car_sedan_loaded": lambda: sedan(CANVAS, (13, 1), (13, 2), loaded=True),
    "vehicle_car_small_a": lambda: car_small(OLIVE, (0, 1), (0, 2)),
    "vehicle_car_small_b": lambda: car_small(RED, RED_D, RED_L),
    "vehicle_car_small_burnt": lambda: car_small(RUST_D, CHAR, CHAR, burnt=True),
    "vehicle_truck_cargo_a": lambda: truck_cargo(OLIVE, (0, 1), CANVAS, (13, 1)),
    "vehicle_truck_cargo_wreck": lambda: truck_cargo(RUST_D, CHAR, CHAR, CHAR_D, burnt=True, wreck=True),
}


def main(only):
    for out_id, build in MODELS.items():
        if only and out_id not in only and not any(out_id.startswith("vehicle_" + o) for o in only):
            continue
        clear()
        build()
        finish(out_id, "vehicles", HERO)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
