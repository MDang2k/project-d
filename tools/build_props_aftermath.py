"""Builds the village and aftermath props (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
phone_box_west, phone_box_east, bench_park, post_box, rubble (+ _s _m _l), wall_chunk, barricade.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_aftermath.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre, +Y is the front (the door of a phone box, the open side of the bench, the face of the
post box, the plaster face of the wall chunk, the open side of the barricade), Z up. Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

YEL, YEL_D = (0, 3), (0, 4)             # sign yellow
MOSS, MOSS_L = (3, 1), (3, 2)
BRICK, BRICK_D = C.RUST, (12, 1)        # brick red-browns (both get the brick texture)
PLASTER = C.WHITE_D
WALLPAPER = (14, 0)
SANDBAG = [C.KHAKI, C.CANVAS, C.KHAKI]
DARK = C.RUBBER

BRICKS = {BRICK: "tex_brick", BRICK_D: "tex_brick"}
SKIN_OF = {
    "phone_box_west": {YEL: "tex_paint_yellow"},
    "phone_box_east": {C.WHITE: "tex_paint_cream", C.GREEN: "tex_paint_darkgreen"},
    "bench_park": {C.GREEN: "tex_paint_flaked", C.METAL_D: "tex_iron_green"},
    "post_box": {C.WOOD_D: "tex_wood", YEL: "tex_paint_yellow"},
    "wall_chunk": {**BRICKS, PLASTER: "tex_plaster", WALLPAPER: "tex_wallpaper", C.WOOD_D: "tex_wood", C.CONCRETE_L: "tex_concrete"},
    "barricade": {MOSS_L: "tex_door_sage", C.WHITE_L: "tex_paint_cream", (13, 1): "tex_door_sage_p", (13, 2): "tex_door_cream_p", (13, 3): "tex_wood_warm",
                  BRICK_D: "tex_rust_red", C.WOOD: "tex_wood", C.WOOD_L: "tex_wood_grey"},
}
for _n in ("rubble", "rubble_s", "rubble_m", "rubble_l"):
    SKIN_OF[_n] = {**BRICKS, PLASTER: "tex_plaster", C.CONCRETE: "tex_concrete", C.CONCRETE_D: "tex_concrete", C.CONCRETE_L: "tex_concrete",
                   C.WOOD_D: "tex_wood"}


# ---------------------------------------------------------------- helpers

def group(parts, name, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Joins parts built round a local origin, then turns the lot (Euler degrees) and moves it to pos."""
    ob = C.join_all(name, parts)
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.location = pos
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return ob


def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def toward(rot_from, rot_to):
    """Euler degrees turning local +Z to point along rot_to."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(rot_to).normalized())
    return [math.degrees(a) for a in q.to_euler("XYZ")]


def poly(name, pts, y0, y1, color):
    """A slab from a polygon in the XZ plane, pushed from y0 to y1."""
    bm = bmesh.new()
    skin(bm, [[Vector((x, y0, z)) for x, z in pts], [Vector((x, y1, z)) for x, z in pts]])
    return obj(name, bm, color)


# ---------------------------------------------------------------- phone boxes

SIDES = {"f": ((0, 1), (1, 0)), "b": ((0, -1), (-1, 0)), "l": ((-1, 0), (0, 1)), "r": ((1, 0), (0, -1))}   # outward normal, tangent


def phone_box(east):
    """Public phone box 1.0 x 1.0 x 2.3: a steel frame (four corner posts, a plinth), glazed front and sides (2 x 4 panes in the
    door, 2 x 3 on the sides, the glass long gone), a solid back with rails, a vent band, a lamp box over the door, door handle
    and hinges, a coin telephone on the back wall inside. West: chipped yellow, black frame, a flat roof sloped up to the front.
    East: grey-cream with a dark green base band and frame, a rounded domed roof."""
    body = C.WHITE if east else YEL
    trim = C.GREEN if east else C.BLACK
    parts = []

    def wb(side, name, u, n, z0, z1, w, t, color):
        N, T_ = SIDES[side]
        c = (T_[0] * u + N[0] * n, T_[1] * u + N[1] * n, (z0 + z1) / 2)
        size = (abs(T_[0]) * w + abs(N[0]) * t, abs(T_[1]) * w + abs(N[1]) * t, z1 - z0)
        parts.append(C.block(f"{name}_{side}", c, size, color))

    zw0, zw1, zv1 = .50, 1.90, 2.12
    parts.append(C.block("plinth", (0, 0, .05), (1.0, 1.0, .1), trim))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(C.block(f"post{sx}{sy}", (sx * .455, sy * .455, 1.06), (.09, .09, 1.96), trim))
    for side in "flr":
        if east:
            wb(side, "band", 0, .48, .1, .38, .82, .04, trim)
            wb(side, "lower", 0, .48, .38, zw0, .82, .04, body)
        else:
            wb(side, "lower", 0, .48, .1, zw0, .82, .04, body)
        wb(side, "sill", 0, .49, zw0, zw0 + .05, .82, .06, trim)
        wb(side, "head", 0, .49, zw1 - .05, zw1, .82, .06, trim)
        for sg in (-1, 1):
            wb(side, f"jamb{sg}", sg * .39, .49, zw0, zw1, .04, .06, trim)
        h = zw1 - zw0 - .1
        wb(side, "mull", 0, .495, zw0 + .05, zw1 - .05, .055, .05, body if not east else trim)
        rows = 4 if side == "f" else 3
        for k in range(1, rows):
            z = zw0 + .05 + k * h / rows
            wb(side, f"rail{k}", 0, .495, z - .03, z + .03, .76, .05, body if not east else trim)
        wb(side, "vent", 0, .48, zw1, zv1, .82, .04, body)
    wb("b", "back", 0, .48, .1, zv1, .82, .04, body)
    for k, z in enumerate((.62, 1.14, 1.66)):
        wb("b", f"rib{k}", 0, .50, z - .025, z + .025, .80, .02, body)
    wb("b", "plate", 0, .505, .22, .34, .2, .012, C.STEEL_L)
    for side in "bl":                                                                       # vent slots on the top band
        for sg in (-1, 1):
            wb(side, f"slot{sg}", sg * .17, .50, 1.99, 2.05, .22, .02, trim)
    for sg in (-1, 1):
        wb("r", f"slot{sg}", sg * .17, .50, 1.99, 2.05, .22, .02, trim)
    wb("f", "lamp", 0, .505, 1.93, 2.09, .58, .05, C.WHITE_L)                                 # the lamp box over the door
    wb("f", "lamp_bar_a", .0, .535, 2.01, 2.04, .4, .012, C.METAL)
    wb("f", "lamp_bar_b", .06, .535, 1.96, 1.98, .26, .012, C.METAL)
    # the door: a handle on the +X side, three hinges on the -X side
    parts.append(C.block("handle", (.30, .545, 1.05), (.035, .05, .42), C.METAL))
    for z in (.78, 1.32):
        parts.append(C.block(f"handle_arm{z}", (.30, .525, z), (.03, .04, .03), C.METAL))
    parts.append(C.block("lock", (.30, .515, .72), (.05, .02, .08), C.STEEL_L))
    for z in (.3, 1.1, 1.85):
        parts.append(C.block(f"hinge{z}", (-.46, .515, z), (.06, .05, .12), trim))
    # roof
    if east:
        def rr(h, c, z):
            q = []
            for cx, cy, a0 in ((h - c, -h + c, -90), (h - c, h - c, 0), (-h + c, h - c, 90), (-h + c, -h + c, 180)):
                q += [(cx + c * math.cos(math.radians(a0 + d)), cy + c * math.sin(math.radians(a0 + d))) for d in (0, 45, 90)]
            return [Vector((x, y, z)) for x, y in q]
        parts.append(ring_loft("rim", [rr(.58, .2, zv1), rr(.58, .2, zv1 + .09)], trim))
        parts.append(ring_loft("dome", [rr(.55, .2, zv1 + .09), rr(.5, .19, zv1 + .15), rr(.38, .17, zv1 + .2), rr(.2, .1, zv1 + .22)], body))
    else:
        parts.append(C.block("roof_lip", (0, 0, zv1 + .015), (1.04, 1.04, .03), trim))
        parts.append(solid("roof", (0, 0, zv1 + .08), (1.18, 1.18, .09), body, rot=(4, 0, 0), jit=.004, seed=3))
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(C.block(f"roof_corner{sx}{sy}", (sx * .5, sy * .5, zv1 + .15), (.1, .1, .015), trim))
    # the telephone on the back wall, inside
    parts.append(C.block("phone", (-.2, -.405, 1.2), (.21, .09, .3), C.STEEL_D))
    parts.append(C.drum("dial", (-.2, -.355, 1.26), (-.2, -.34, 1.26), .045, C.WHITE_L, 8))
    parts.append(C.block("handset", (-.33, -.35, 1.22), (.05, .07, .27), C.BLACK))
    parts.append(C.block("coin_slot", (-.2, -.355, 1.1), (.1, .02, .06), C.METAL))
    parts.append(C.block("shelf", (-.2, -.39, .95), (.28, .14, .025), C.WOOD_D))
    parts.append(tube_path("cord", [(-.33, -.34, 1.09), (-.31, -.3, .96), (-.26, -.33, .95), (-.22, -.35, 1.05)], .009, C.BLACK, 3))
    return C.join_all("phone_box_east" if east else "phone_box_west", parts)


# ---------------------------------------------------------------- park bench

def bench_park():
    """Park bench 1.8 x 0.6 x 0.88: two cast-iron side frames (a scrolled armrest curling forward, a curved rear leg that rises
    into the backrest and curls back at the top, a seat rail, foot pads), cross rails and diagonal braces under the seat, a
    central strap behind the backrest, three seat slats and three backrest slats of flaking green paint over bare timber, with
    one seat slat and one backrest slat half broken away."""
    iron = C.METAL_D
    parts = []

    def spiral(name, x, cy, cz, r0, r1, a0, step, n, r):
        pts = []
        for k in range(n):
            a = math.radians(a0 + step * k)
            rad = r0 + (r1 - r0) * k / (n - 1)
            pts.append((x, cy + rad * math.cos(a), cz + rad * math.sin(a)))
        return tube_path(name, pts, r, iron, 4)

    for s in (-1, 1):
        x = s * .83
        P = lambda *pts: [(x, y, z) for y, z in pts]
        parts.append(tube_path(f"leg_f{s}", P((.26, .0), (.24, .14), (.215, .28), (.2, .41)), .052, iron, 4))
        parts.append(tube_path(f"leg_r{s}", P((-.24, .0), (-.2, .14), (-.14, .28), (-.11, .41), (-.14, .52), (-.2, .65), (-.25, .76), (-.29, .86)),
                               .052, iron, 4))
        parts.append(tube_path(f"seat_rail{s}", P((.31, .40), (.12, .41), (-.12, .41)), .046, iron, 4))
        parts.append(tube_path(f"arm{s}", P((.31, .575), (.2, .58), (.06, .60), (-.08, .63), (-.22, .67)), .044, iron, 4))
        parts.append(spiral(f"scroll_f{s}", x, .30, .49, .09, .035, 90, -50, 9, .042))
        parts.append(spiral(f"scroll_t{s}", x, -.335, .84, .06, .03, 0, 50, 7, .04))
        parts.append(tube_path(f"arch{s}", P((.225, .13), (.14, .22), (.03, .28), (-.07, .31), (-.13, .38)), .04, iron, 4))
        for y in (.26, -.24):
            parts.append(C.block(f"foot{s}{y}", (x, y, .018), (.07, .16, .036), C.RUST_D))
        parts.append(C.beam(f"diag{s}", (s * .81, -.22, .14), (s * .12, -.08, .39), .04, .035, iron, up=(0, 1, 0)))
    for y in (.24, -.10):
        parts.append(C.block(f"cross{y}", (0, y, .385), (1.64, .04, .05), iron))
    parts.append(C.beam("strap", (0, -.10, .42), (0, -.33, .86), .06, .035, C.RUST, up=(1, 0, 0)))
    for k, (y, half) in enumerate(((.20, None), (.055, "L"), (-.09, None))):                    # seat slats
        x0, x1 = (-.87, .87) if half is None else (-.87, .02)
        parts.append(solid(f"seat{k}", ((x0 + x1) / 2, y, .445), (x1 - x0, .125, .04), C.GREEN, rot=(0, 0, 0), jit=.004, seed=10 + k))
    for k, (t, half) in enumerate(((.30, None), (.60, "R"), (.92, None))):                       # backrest slats, along the leaning back
        y, z = -.10 + (-.29 + .10) * t, .45 + (.86 - .45) * t
        x0, x1 = (-.87, .87) if half is None else (.02, .87)
        parts.append(solid(f"back{k}", ((x0 + x1) / 2, y - .03, z), (x1 - x0, .035, .125), C.GREEN, rot=(25, 0, 0), jit=.004, seed=20 + k))
    return C.join_all("bench_park", parts)


# ---------------------------------------------------------------- post box

def post_box():
    """Letter box on a 2.0 m round timber post: a yellow box 0.46 x 0.36 with an arched lid that overhangs the front, a hinged
    flap with a pull bar, a blank round plate and a small door with a keyhole, an arched back plate, two iron straps round the
    post, hinge hardware on the left, moss at the foot; the post top is cut at a slant."""
    parts = []
    ang = [2 * math.pi * (i + .5) / 8 for i in range(8)]
    rings = []
    for z, r in ((0, .105), (.5, .1), (1.2, .095), (1.8, .09)):
        rings.append([Vector((math.cos(a) * r, math.sin(a) * r, z)) for a in ang])
    rings.append([Vector((math.cos(a) * .088, math.sin(a) * .088, 1.9 + .05 * (1 + math.sin(a)))) for a in ang])
    parts.append(ring_loft("post", rings, C.WOOD_D))
    parts.append(C.drum("moss", (0, 0, 0), (0, 0, .16), .108, MOSS, 8))
    arch = lambda w, z0, zt, rise, y: [Vector((x, y, z)) for x, z in
                                       ((-w, z0), (w, z0), (w, zt), (w * .8, zt + rise * .45), (w * .45, zt + rise * .85), (0, zt + rise),
                                        (-w * .45, zt + rise * .85), (-w * .8, zt + rise * .45), (-w, zt))]
    parts.append(ring_loft("back_plate", [arch(.29, .95, 1.66, .17, .10), arch(.29, .95, 1.66, .17, .12)], YEL))
    parts.append(C.block("box", (0, .30, 1.30), (.46, .36, .70), YEL))
    parts.append(ring_loft("lid", [arch(.245, 1.6, 1.65, .11, .12), arch(.245, 1.6, 1.65, .11, .55)], YEL))
    parts.append(C.block("lid_lip", (0, .555, 1.655), (.5, .03, .05), YEL_D))
    parts.append(C.block("flap", (0, .495, 1.52), (.36, .04, .08), YEL))
    parts.append(C.block("flap_bar", (0, .525, 1.52), (.22, .03, .02), C.METAL_D))
    parts.append(C.drum("plate", (0, .48, 1.34), (0, .51, 1.34), .085, YEL_D, 10))
    parts.append(C.block("door", (0, .49, 1.08), (.34, .02, .25), YEL))
    parts.append(C.block("keyhole", (.1, .505, 1.07), (.03, .012, .05), C.BLACK))
    for z in (1.5, 1.0):
        parts.append(C.block(f"hinge{z}", (-.24, .30, z), (.025, .04, .07), C.METAL_D))
    for z in (1.12, 1.5):
        parts.append(C.drum(f"band{z}", (0, 0, z), (0, 0, z + .05), .115, C.RUST_D, 8))
        parts.append(C.block(f"strap{z}", (0, .1, z + .025), (.09, .05, .05), C.RUST_D))
    return C.join_all("post_box", parts)


# ---------------------------------------------------------------- rubble

BRICK_CELLS = [BRICK, BRICK_D, BRICK]


def rubble(seed, W, D, H, nb, nc, nt, slab, corner=False):
    """A heap of collapsed masonry W x D x about H: a low flat mound under a pile of bricks, plaster and concrete chunks, a leaning
    concrete slab, splintered roof timbers and bent rebar sticking out, and a few weeds; the large one has a broken brick wall
    corner standing out of it."""
    rnd = random.Random(seed)
    Hm = H * .45
    surf = lambda x, y: Hm * max(0.0, 1 - ((x / (W / 2)) ** 2 + (y / (D / 2)) ** 2)) ** .75
    parts = []
    rings = []
    for zf, rf in ((0, .8), (.28, .74), (.55, .62), (.8, .44), (.94, .26)):
        rings.append([Vector((math.cos(a) * W / 2 * rf * rnd.uniform(.92, 1.06), math.sin(a) * D / 2 * rf * rnd.uniform(.92, 1.06), zf * Hm))
                      for a in (2 * math.pi * (i + .5) / 10 for i in range(10))])
    parts.append(ring_loft("mound", rings, C.KHAKI))

    def spot(rmax=.92):
        while True:
            x, y = rnd.uniform(-1, 1) * W / 2 * rmax, rnd.uniform(-1, 1) * D / 2 * rmax
            if (x / (W / 2)) ** 2 + (y / (D / 2)) ** 2 < rmax ** 2:
                return x, y

    unit = min(1.0, W / 3.0)
    for i in range(nb):
        x, y = spot()
        s = rnd.uniform(.9, 1.2) * (.8 + .2 * unit) * 1.3
        parts.append(solid(f"brick{i}", (x, y, surf(x, y) + .04), (.22 * s, .105 * s, .07 * s), BRICK_CELLS[i % 3],
                           rot=(rnd.uniform(-45, 45), rnd.uniform(-45, 45), rnd.uniform(0, 360)), jit=.006, seed=100 + i))
    for i in range(nc):
        x, y = spot(.95)
        size = rnd.uniform(.2, .38) * (.6 + .4 * unit)
        parts.append(C.stone(f"chunk{i}", (x, y, surf(x, y) + size * .15), size, [PLASTER, C.CONCRETE_L, PLASTER, PLASTER][i % 4], 200 + i))
    if slab:
        sw = W * .34
        sx, sy = -W * .1, D * .04
        parts.append(solid("slab", (sx, sy, surf(sx, sy) + .22 * unit + .06), (sw, sw * .66, .12 * (.6 + .4 * unit)), C.CONCRETE_L,
                           rot=(20, 7, 24), jit=.02, seed=7))
        if W > 2.5:
            parts.append(solid("slab2", (W * .22, -D * .16, surf(W * .22, -D * .16) + .12), (sw * .6, sw * .5, .1), C.CONCRETE_L,
                               rot=(-8, 10, -30), jit=.02, seed=8))
    for i in range(nt):
        x, y = spot(.7)
        az = rnd.uniform(0, 2 * math.pi)
        el = math.radians(rnd.uniform(18, 38))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        L = rnd.uniform(.75, 1.05) * (.5 + .5 * unit)
        c = Vector((x, y, surf(x, y) + .03)) + d * (L / 2 - .12)
        parts.append(solid(f"timber{i}", c, (.14 * (.6 + .4 * unit), .1 * (.6 + .4 * unit), L), C.WOOD_D, rot=toward(0, d), jit=.012, seed=300 + i, taper=.55))
    for i in range(max(1, nt - 1)):
        x, y = spot(.8)
        az = rnd.uniform(0, 2 * math.pi)
        p = Vector((x, y, surf(x, y) + .03))
        e = Vector((math.cos(az), math.sin(az), 0))
        parts.append(tube_path(f"rebar{i}", [p, p + e * .1 + Vector((0, 0, .16)), p + e * .25 + Vector((0, 0, .26)), p + e * .42 + Vector((0, 0, .2))],
                               .012, C.METAL_D, 4))
    for i in range(max(2, nc // 3)):
        x, y = spot(.97)
        parts.append(C.cone(f"weed{i}", (x, y, surf(x, y)), .2 * (.6 + .4 * unit), .02, MOSS_L, 3, (rnd.uniform(-.04, .04), rnd.uniform(-.04, .04))))
    if corner:
        cx, cy = -W * .2, -D * .28
        z0 = surf(cx, cy) - .1
        parts.append(solid("wall_a", (cx, cy, z0 + .5), (1.5, .26, 1.0), BRICK, rot=(0, 0, 4), jit=.02, seed=31))
        parts.append(solid("wall_a_top", (cx - .35, cy, z0 + 1.1), (.8, .26, .25), BRICK_D, rot=(0, 0, 4), jit=.03, seed=32))
        parts.append(solid("wall_b", (cx - .62, cy + .5, z0 + .4), (.26, 1.0, .8), BRICK, rot=(0, 0, 3), jit=.02, seed=33))
        parts.append(solid("wall_b_top", (cx - .62, cy + .75, z0 + .87), (.26, .5, .2), BRICK_D, rot=(0, 0, 3), jit=.03, seed=34))
        parts.append(C.block("wall_plaster", (cx, cy + .14, z0 + .5), (1.4, .03, .8), PLASTER))
    return C.join_all("rubble", parts)


# ---------------------------------------------------------------- wall chunk

def wall_chunk():
    """Chunk of collapsed brick wall 2.5 x 1.2 x 0.85, a plastered brick slab tipped 28 degrees from the ground with its plaster
    face up and to the front: a window opening with a broken wood frame, torn edges where plaster stops short of the bricks, a
    patch of diamond wallpaper, loose bricks and chunks round the foot and a block propping the high edge."""
    rnd = random.Random(14)
    X0, X1, Z0, Z1 = -1.25, 1.25, -.65, .65
    HX0, HX1, HZ0, HZ1 = -.65, .13, -.22, .34
    sheet = [
        # bottom, top, left, right pieces round the window opening, flag 1 = outer (torn) point
        [(X0, Z0, 1), (-.6, Z0 - .02, 1), (.1, Z0 + .03, 1), (.7, Z0 - .01, 1), (X1, Z0 + .05, 1), (X1 + .02, -.40, 1), (X1, HZ0, 0), (X0, HZ0, 0), (X0 - .02, -.4, 1)],
        [(X0, HZ1, 0), (X1, HZ1, 0), (X1 + .01, .5, 1), (X1, Z1, 1), (.6, Z1 + .02, 1), (0, Z1 - .03, 1), (-.7, Z1 + .01, 1), (X0, Z1 - .03, 1), (X0 - .02, .48, 1)],
        [(X0, HZ0, 0), (HX0, HZ0, 0), (HX0, HZ1, 0), (X0, HZ1, 0), (X0 - .01, .22, 1), (X0 - .03, .06, 1)],
        [(HX1, HZ0, 0), (X1, HZ0, 0), (X1 + .02, 0, 1), (X1 - .01, .2, 1), (X1, HZ1, 0), (HX1, HZ1, 0)],
    ]
    parts = []
    for i, pts in enumerate(sheet):
        outer = [(x + rnd.uniform(-.025, .025) * f, z + rnd.uniform(-.025, .025) * f) for x, z, f in pts]
        parts.append(poly(f"brick{i}", outer, -.23, .03, BRICK))
        inner = []
        for (x, z, f) in pts:
            if f:
                d = Vector((x, z)).normalized() * rnd.uniform(.07, .2)
                x, z = x - d.x, z - d.y
            inner.append((x, z))
        parts.append(poly(f"plaster{i}", inner, .02, .08, PLASTER))
    parts.append(poly("wallpaper", [(.38, .12), (.7, .07), (1.0, .14), (1.04, .4), (.8, .5), (.42, .45)], .08, .092, WALLPAPER))
    parts.append(C.block("frame_l", (HX0 + .03, -.07, .06), (.06, .2, .56), C.WOOD_D))
    parts.append(C.block("frame_r", (HX1 - .03, -.07, -.07), (.06, .2, .3), C.WOOD_D))
    parts.append(C.block("sill", (-.26, -.02, HZ0 + .03), (.84, .3, .06), C.WOOD_D))
    parts.append(C.block("head", (-.26, -.07, HZ1 - .03), (.78, .2, .06), C.WOOD_D))
    parts.append(C.beam("splinter", (HX1 - .04, -.04, .1), (-.05, -.04, .3), .045, .05, C.WOOD_D, up=(0, 1, 0)))
    parts.append(C.block("lintel", (-.26, -.26, .42), (1.0, .06, .1), C.WOOD_D))
    ob = group(parts, "grp_wall", rot=(55, 0, 0))
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z + .02)))
    ob.data.update()
    yf, yb = (hi.y - lo.y) / 2, -(hi.y - lo.y) / 2
    debris = []
    for i in range(7):                                                                          # loose bricks round the foot and sides
        x = rnd.uniform(-1.3, 1.4)
        y = yf + rnd.uniform(.0, .3) if i < 5 else rnd.uniform(yb, yf)
        if i >= 5:
            x = rnd.choice((-1.45, 1.5)) + rnd.uniform(-.1, .1)
        debris.append(solid(f"loose{i}", (x, y, .04), (.22, .105, .07), BRICK if i % 2 else BRICK_D, rot=(0, 0, rnd.uniform(0, 360)), jit=.006, seed=40 + i))
    for i, (x, size, col) in enumerate(((.25, .42, C.CONCRETE_L), (-.6, .36, PLASTER), (.95, .3, C.CONCRETE_L))):   # the heap under the high edge
        debris.append(C.stone(f"prop{i}", (x, yb + .28, size * .3 - .02), size, col, 61 + i))
    for i, (x, z) in enumerate(((.55, .06), (.4, .06), (.5, .17), (-.2, .06), (-.05, .06))):
        debris.append(solid(f"prop_brick{i}", (x, yb + .22 + .05 * (i % 2), z), (.22, .105, .07), BRICK if i % 2 else BRICK_D, rot=(0, 0, 70 * i), jit=.006, seed=80 + i))
    debris.append(C.stone("chunk_c", (1.05, yf + .12, .05), .22, PLASTER, 66))
    return C.join_all("wall_chunk", [ob] + debris)


# ---------------------------------------------------------------- barricade

def bag(name, c, rot, seed, color, L=.46, Wd=.27, Hh=.15):
    """A sandbag: a rounded pillow, wider at the middle than at the foot and the top."""
    rnd = random.Random(seed)
    m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()

    def rr(hx, hy, z):
        q = [(-hx * .6, -hy), (hx * .6, -hy), (hx, 0), (hx * .6, hy), (-hx * .6, hy), (-hx, 0)]
        return [m @ Vector((x * rnd.uniform(.94, 1.04), y * rnd.uniform(.94, 1.04), z)) + Vector(c) for x, y in q]

    return ring_loft(name, [rr(L / 2 * .78, Wd / 2 * .78, 0), rr(L / 2, Wd / 2, Hh * .5), rr(L / 2 * .6, Wd / 2 * .6, Hh)], color)


def barricade():
    """Improvised barricade 3.5 wide x about 1.3 deep x 1.7 tall: two interior doors (pale green and cream, four panels each)
    leaning back together at 26 degrees on the front edge of a wardrobe that lies on its back, a bent car bonnet laid against the
    left door, a bed frame with spindles and wires leaning on the left door, sandbags piled at both feet, a few planks wedged in
    and a rope round the wardrobe."""
    parts = []
    d = []                                                                                      # the doors, built upright then leaned
    for k, (x, leaf, panel) in enumerate(((-.40, MOSS_L, (13, 1)), (.41, C.WHITE_L, (13, 2)))):
        d.append(C.block(f"door{k}", (x, 0, .925), (.78, .045, 1.85), leaf))
        for dx in (-.155, .155):
            for z0, z1 in ((.12, .80), (.94, 1.72)):
                d.append(C.block(f"panel{k}{dx}{z0}", (x + dx, .033, (z0 + z1) / 2), (.27, .022, z1 - z0), panel))
        d.append(C.block(f"handle{k}", (x + .31 * (1 if k == 0 else -1), .06, .95), (.03, .04, .1), C.METAL))
    parts.append(group(d, "grp_doors", pos=(0, .30, .02), rot=(26, 0, 0)))
    rings = []                                                                                  # the bonnet: a thin arched shell
    for zf, k, ar in ((0, 1.0, .07), (.3, 1.0, .08), (.65, .94, .07), (1.0, .8, .05)):
        top = [(u * .95 / 2 * k, ar * (1 - u * u)) for u in (-1, -.6, 0, .6, 1)]
        rings.append([Vector((x, y + .035, zf * 1.0)) for x, y in top] + [Vector((x, y, zf * 1.0)) for x, y in reversed(top)])
    parts.append(group([ring_loft("bonnet", rings, BRICK_D), C.block("bonnet_rib", (0, .11, .78), (.1, .02, .3), BRICK_D),
                        C.drum("bonnet_vent", (.15, .1, .45), (.15, .12, .45), .06, DARK, 6)], "grp_bonnet", pos=(-.5, .40, .03), rot=(28, 0, 0)))
    parts.append(C.block("wardrobe", (.9, -.285, .31), (1.7, .57, .62), C.WOOD))                 # the wardrobe lying on its back
    for k, (x0, x1) in enumerate(((.08, .88), (.92, 1.72))):
        parts.append(C.block(f"wpanel{k}", ((x0 + x1) / 2, -.285, .632), (x1 - x0 - .08, .43, .03), (13, 3)))
    parts.append(C.block("wcrown", (.9, .005, .56), (1.76, .05, .1), C.WOOD))
    parts.append(C.block("wplinth", (.9, -.575, .1), (1.74, .04, .2), C.WOOD))
    parts.append(C.block("wknob", (.9, .03, .36), (.05, .04, .05), C.METAL))
    parts.append(tube_path("rope", [(1.2, -.58, .0), (1.2, -.58, .66), (1.2, .02, .66), (1.2, .02, .0)], .014, C.CANVAS, 4))
    bed = []                                                                                    # the bed frame, leaning forward onto the left door
    for sx in (-1, 1):
        bed.append(C.block(f"bed_post{sx}", (sx * .55, 0, .5), (.055, .055, 1.0), C.RUST_D))
        bed.append(C.drum(f"bed_cap{sx}", (sx * .55, 0, 1.0), (sx * .55, 0, 1.06), .04, C.RUST_D, 6))
    for z in (.1, .55, .95):
        bed.append(C.block(f"bed_rail{z}", (0, 0, z), (1.1, .045, .05), C.RUST_D))
    for k in range(-2, 3):
        bed.append(C.block(f"bed_spindle{k}", (k * .21, 0, .53), (.025, .025, .8), C.METAL_D))
    bed.append(C.beam("bed_wire_a", (-.5, -.02, .15), (.5, -.02, .92), .02, .02, C.METAL_D, up=(0, 1, 0)))
    bed.append(C.beam("bed_wire_b", (.5, -.02, .15), (-.5, -.02, .92), .02, .02, C.METAL_D, up=(0, 1, 0)))
    parts.append(group(bed, "grp_bed", pos=(-.7, -.5, .0), rot=(-10, 0, 0)))
    bags = [(-1.58, .40, 0, 4), (-1.12, .42, 0, -8), (-.68, .50, 0, 10), (-1.36, .40, .12, 6), (-.9, .44, .12, -6), (-1.12, .41, .24, 12),
            (-1.7, .05, 0, 80), (.95, .38, 0, 5), (1.42, .36, 0, -10), (1.2, .38, .12, 8), (.2, .6, 0, -6), (1.66, .04, 0, 75),
            (-1.7, .05, .12, 70), (1.6, .45, 0, 20), (.55, .62, 0, 8), (-1.0, .52, .0, -12)]
    for i, (x, y, z, yaw) in enumerate(bags):                                                   # sandbags at both feet
        parts.append(bag(f"bag{i}", (x, y, z), (0, 0, yaw), 70 + i, SANDBAG[i % 3]))
    parts.append(C.beam("plank_a", (1.55, .5, .02), (1.0, -.05, 1.05), .14, .03, C.WOOD_L, up=(0, 1, 0)))
    parts.append(C.beam("plank_b", (.78, .62, .02), (.3, .3, .55), .12, .03, C.WOOD_L, up=(0, 1, 0)))
    parts.append(C.beam("plank_c", (-1.72, .5, .2), (-1.0, .4, .46), .13, .03, C.WOOD_L, up=(0, 0, 1)))
    parts.append(C.beam("plank_d", (1.78, .25, .05), (1.45, -.45, .66), .11, .03, C.WOOD_L, up=(0, 1, 0)))
    return C.join_all("barricade", parts)


# ---------------------------------------------------------------- build

MODELS = {
    "phone_box_west": lambda: phone_box(False), "phone_box_east": lambda: phone_box(True), "bench_park": bench_park, "post_box": post_box,
    "rubble": lambda: rubble(5, 3.0, 2.5, 1.0, 44, 12, 4, True),
    "rubble_s": lambda: rubble(11, 1.2, 1.0, .4, 10, 3, 1, False),
    "rubble_m": lambda: rubble(12, 2.0, 1.7, .7, 22, 6, 2, True),
    "rubble_l": lambda: rubble(13, 4.5, 3.5, 1.5, 64, 16, 6, True, corner=True),
    "wall_chunk": wall_chunk, "barricade": barricade,
}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    if SKIN_OF.get(short):
        T.apply(ob, SKIN_OF[short], WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=(-1.0, -1.3, .7))
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", (-1.0, -1.3, .7)), ("hero2", (1.0, 1.3, .7))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
