"""Builds the clutter props of catalogs 3 and 4 (docs/art/prop-reference-prompts.md, section F) from the designer's sheets:
suitcase, suitcase_open, bedroll, tarp, tyre, tyre_stack, bottles, bottles_broken (catalog 3) and sign_fallen, km_stone,
sign_hazard_small, chair_broken, newspapers, bricks (catalog 4).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_clutter.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre (footprint centred on x and y, lowest point on z = 0), +Y is the front (the latch side of
the suitcase, the face of the signs and the km stone, the seat front of the chair), Z up. Collision comes from the layout box.
Helpers (group, ring_loft, paint, lathe_f, rr_ring, recentre, the framing render) come from build_props_catalog.py.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import build_props_catalog as K  # noqa: E402  (also frames tiny props in C.render)
import prop_textures as T  # noqa: E402
from build_ak import obj, skin  # noqa: E402
from build_props_catalog import group, lathe_f, paint, recentre, ring_loft, rr_ring  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = K.WORK

# new skins, low contrast, prefix tex_cl_
T.SKINS["tex_cl_leather"] = ((158, 98, 58), (
    ((172, 110, 66), 0.30, 3, 3, 0.20), ((132, 80, 48), 0.20, 4, 4, -0.20), ((190, 140, 100), 0.05, 6, 8, -0.40)))
T.SKINS["tex_cl_leather_l"] = ((200, 142, 90), (
    ((212, 154, 100), 0.30, 3, 3, 0.20), ((172, 118, 72), 0.20, 4, 4, -0.20), ((224, 180, 136), 0.05, 6, 8, -0.40)))
T.SKINS["tex_cl_leather_d"] = ((110, 66, 40), (
    ((124, 76, 46), 0.30, 3, 3, 0.20), ((88, 52, 32), 0.20, 4, 4, -0.20)))
T.SKINS["tex_cl_blanket"] = ((104, 114, 96), (
    ((116, 126, 106), 0.30, 18, 18, 0.15), ((88, 98, 80), 0.25, 14, 14, -0.15), ((130, 120, 90), 0.04, 5, 5, -0.15)))
T.SKINS["tex_cl_tarp"] = ((118, 124, 84), (
    ((130, 136, 94), 0.30, 3, 3, 0.20), ((100, 106, 70), 0.25, 4, 4, -0.20), ((146, 136, 92), 0.04, 6, 6, -0.30)))
T.SKINS["tex_cl_rubber"] = ((60, 60, 57), (
    ((74, 74, 70), 0.30, 4, 4, 0.20), ((46, 46, 43), 0.25, 4, 4, -0.20), ((98, 94, 82), 0.05, 6, 6, -0.20)))
T.SKINS["tex_cl_brick"] = ((190, 106, 76), (
    ((204, 120, 88), 0.30, 4, 4, 0.20), ((160, 86, 62), 0.25, 4, 4, -0.20), ((196, 170, 140), 0.04, 6, 6, -0.30)))
T.SKINS["tex_cl_paper"] = ((226, 214, 184), (
    ((238, 226, 196), 0.30, 3, 3, 0.20), ((196, 180, 150), 0.20, 4, 4, -0.20), ((140, 120, 90), 0.03, 6, 6, -0.30)))

T.SKINS["tex_cl_stone"] = ((190, 188, 176), (
    ((204, 202, 190), 0.30, 3, 3, 0.20), ((166, 164, 152), 0.22, 4, 4, -0.20), ((150, 140, 110), 0.05, 6, 8, -0.30)))

_image = T.image


def _paper_image(name, pixels, folder, data=False):
    """The newspaper skin gets rows of grey text bars drawn on it (blank lines, no letters)."""
    if name == "tex_cl_paper":
        px = pixels.copy()
        rng = np.random.default_rng(3)
        ink = np.array((.32, .31, .29))
        for y in range(44, 252, 6):
            for x0 in range(4, 250, 31):
                x1 = min(256, x0 + int(rng.integers(20, 27)))
                px[y:y + 2, x0:x1] = px[y:y + 2, x0:x1] * .35 + ink * .65
        px[8:34, 4:130] = px[8:34, 4:130] * .45 + ink * .55                                    # the headline block
        pixels = px
    return _image(name, pixels, folder, data)


T.image = _paper_image

BRASS, BRASS_D = (0, 5), (0, 3)
CLOTH, CLOTH_L, CLOTH_D = C.CANVAS, (13, 2), C.STEEL_D
MOSS_L = (3, 2)
YEL, YEL_D = (0, 3), (0, 4)
GLASS_GREEN, GLASS_AMBER, GLASS_OLIVE = (3, 0), (4, 2), (0, 2)
BRICK, BRICK_D = C.RUST, (12, 1)

SKIN_OF = {
    "suitcase": {C.WOOD: "tex_cl_leather", C.WOOD_L: "tex_cl_leather_l", C.WOOD_D: "tex_cl_leather_d"},
    "suitcase_open": {C.WOOD: "tex_cl_leather", C.WOOD_L: "tex_cl_leather_l", C.WOOD_D: "tex_cl_leather_d"},
    "bedroll": {C.GREEN: "tex_cl_blanket", C.WOOD: "tex_cl_leather"},
        "tyre": {C.RUBBER: "tex_cl_rubber"},
    "tyre_stack": {C.RUBBER: "tex_cl_rubber"},
    "sign_fallen": {C.WHITE: "tex_paint_cream", C.STEEL_L: "tex_ct_zinc"},
    "km_stone": {C.CONCRETE_L: "tex_cl_stone"},
    "sign_hazard_small": {YEL: "tex_paint_yellow", C.WOOD_D: "tex_ct_wood_dark"},
    "chair_broken": {C.WOOD: "tex_ct_wood_tan", C.WOOD_L: "tex_ct_wood_tan", C.WOOD_D: "tex_ct_wood_dark"},
    "newspapers": {CLOTH_L: "tex_cl_paper", C.WHITE_L: "tex_cl_paper"},
    "bricks": {BRICK: "tex_cl_brick", BRICK_D: "tex_cl_brick"},
}


def torus(name, prof, sides, color, lug=(), amt=0.0):
    """A ring solid round the Z axis from the closed cross-section prof = [(radius, height)]; the points listed in lug are pushed
    out on every second segment (tread blocks)."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    rings = []
    for k, (r, z) in enumerate(prof):
        rings.append([Vector((math.cos(a) * (r + (amt if k in lug and i % 2 else 0)), math.sin(a) * (r + (amt if k in lug and i % 2 else 0)), z))
                      for i, a in enumerate(ang)])
    bm = bmesh.new()
    skin(bm, rings + [[v.copy() for v in rings[0]]], caps=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return obj(name, bm, color)


# ---------------------------------------------------------------- catalog 3: luggage and bedding

def suitcase():
    """Leather suitcase 0.65 x 0.25 x 0.4 (carry handle included): a base and a lid in brown leather with a lighter piping band at
    the seam, dark corner caps, a strap with a brass buckle round the front and over the lid, two brass latches and a carry handle."""
    hx, hy = .325, .125
    parts = [ring_loft("base", [rr_ring(hx - .01, hy - .008, 0, .02), rr_ring(hx, hy, .012, .022), rr_ring(hx, hy, .178, .022)], C.WOOD),
             ring_loft("lid", [rr_ring(hx, hy, .182, .022), rr_ring(hx, hy, .335, .022), rr_ring(hx - .012, hy - .01, .358, .02)], C.WOOD),
             C.block("piping", (0, 0, .18), (hx * 2 + .008, hy * 2 + .008, .014), C.WOOD_L)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (.03, .33):
                parts.append(C.block(f"corner{sx}{sy}{z}", (sx * (hx - .014), sy * (hy - .008), z), (.042, .04, .048), C.WOOD_D))
    for sx in (-1, 1):                                                                          # the carry handle
        parts.append(C.block(f"mount{sx}", (sx * .075, 0, .36), (.03, .04, .016), C.WOOD_D))
    parts.append(tube_path("handle", [(-.07, 0, .36), (-.065, 0, .393), (.065, 0, .393), (.07, 0, .36)], .012, C.WOOD_D, 4))
    parts.append(C.block("strap_front", (0, hy + .004, .18), (.06, .01, .33), C.WOOD_L))
    parts.append(C.block("strap_top", (-.12, 0, .362), (.06, .2, .008), C.WOOD_L))
    parts.append(C.block("buckle", (0, hy + .011, .23), (.05, .012, .05), BRASS))
    parts.append(C.block("tongue", (0, hy + .016, .23), (.012, .008, .07), BRASS_D))
    for sx in (-1, 1):                                                                          # latches
        parts.append(C.block(f"latch{sx}", (sx * .22, hy + .008, .215), (.05, .014, .06), BRASS))
        parts.append(C.block(f"keeper{sx}", (sx * .22, hy + .006, .15), (.034, .012, .036), BRASS_D))
    return C.join_all("suitcase", parts)


def suitcase_open():
    """The same suitcase opened flat, 0.82 x 0.65 x 0.15: two leather trays side by side, the left with a cream lining and an
    empty pocket, the right packed with a shirt, trousers and cloth that spills over the wall and the front edge."""
    parts = []
    for s, x in ((-1, -.21), (1, .21)):
        parts.append(C.block(f"floor{s}", (x, 0, .01), (.4, .65, .02), C.WOOD))
        for sy in (-1, 1):
            parts.append(C.block(f"wall_y{s}{sy}", (x, sy * .315, .06), (.4, .02, .12), C.WOOD))
            parts.append(C.block(f"pipe_y{s}{sy}", (x, sy * .315, .122), (.404, .024, .012), C.WOOD_L))
        for sx in (-1, 1):
            parts.append(C.block(f"wall_x{s}{sx}", (x + sx * .19, 0, .06), (.02, .61, .12), C.WOOD))
        parts.append(C.block(f"lining{s}", (x, 0, .022), (.36, .61, .004), CLOTH_L))
    parts.append(solid("pocket", (-.21, .02, .031), (.3, .42, .012), CLOTH, rot=(0, 0, 3), jit=.004, seed=4))
    parts.append(C.block("hinge", (0, 0, .06), (.03, .5, .03), BRASS))
    parts.append(C.block("side_handle", (.43, 0, .07), (.03, .14, .03), C.WOOD_D))
    parts.append(C.block("latch_a", (-.4, .2, .12), (.03, .06, .02), BRASS))
    parts.append(C.block("latch_b", (-.4, -.2, .12), (.03, .06, .02), BRASS))
    parts.append(solid("shirt", (.22, .14, .06), (.24, .28, .07), CLOTH, rot=(4, -3, 12), jit=.018, seed=5))
    parts.append(solid("sleeve", (.3, .02, .075), (.1, .2, .05), CLOTH, rot=(0, 8, -25), jit=.012, seed=15))
    parts.append(solid("trousers", (.2, -.13, .055), (.2, .3, .06), CLOTH_D, rot=(-4, 3, -8), jit=.016, seed=6))
    parts.append(solid("cloth", (.25, .0, .105), (.16, .14, .04), CLOTH_L, rot=(0, 0, 25), jit=.01, seed=7))
    parts.append(solid("spill_a", (.43, -.18, .085), (.2, .16, .02), CLOTH_L, rot=(0, -50, 15), jit=.008, seed=8))
    parts.append(solid("spill_b", (.15, -.38, .075), (.16, .2, .02), CLOTH, rot=(-45, 0, 8), jit=.008, seed=9))
    return C.join_all("suitcase_open", parts)


def bedroll():
    """Rolled bedroll 0.7 long (X) x 0.25 across: a grey-green blanket roll with stepped spiral ends, two leather straps with
    brass buckles on top and a loose strap tail each."""
    prof = [(-.34, .04), (-.35, .07), (-.35, .1), (-.34, .126), (.34, .126), (.35, .1), (.35, .07), (.34, .04)]
    ang = [2 * math.pi * (i + .5) / 10 for i in range(10)]
    rings = [[Vector((x, math.cos(a) * r, .125 + math.sin(a) * r * .96)) for a in ang] for x, r in prof]
    roll = ring_loft("roll", rings, C.GREEN)
    paint(roll, lambda f: (3, 1) if abs(f.normal.x) > .85 and (f.center.y ** 2 + (f.center.z - .125) ** 2) < .105 ** 2 else None)
    parts = [roll]
    for x in (-.17, .17):
        parts.append(C.drum(f"strap{x}", (x - .025, 0, .125), (x + .025, 0, .125), .135, C.WOOD, 10))
        parts.append(C.block(f"buckle{x}", (x, .02, .258), (.035, .035, .014), BRASS))
        parts.append(C.block(f"tail{x}", (x + .035, .1, .245), (.025, .08, .01), C.WOOD))
    return C.join_all("bedroll", parts)


def tarp():
    """Crumpled olive tarp 1.5 x 1.2 x 0.15: a thin sheet with wavy folds, a corner folded back over itself (the raised flap), an
    uneven edge and four brass eyelets."""
    nx, ny, W, D, t = 9, 7, 1.5, 1.2, .012
    rnd = random.Random(2)
    smooth = lambda a: (min(1, max(0, a)) ** 2) * (3 - 2 * min(1, max(0, a)))

    def h(x, y):
        u, v = x / W, y / D
        z = .02 + .045 * (math.sin(u * 13 + 1.3 * v + .5) * .5 + .5) ** 2 + .025 * (math.sin(v * 10 - u * 3) * .5 + .5)
        z += .06 * smooth((-u - .05 + (v - .05) * -.6) * 6 + .5) if u < 0 < v else 0           # the folded corner
        z += .04 * smooth(1 - abs(u - .3) * 7) * smooth(1 - abs(v + .1) * 3)                     # a crease ridge
        return min(z, .14)

    grid = [[(((i / nx) - .5) * W + rnd.uniform(-.02, .02) * (i in (0, nx)), ((j / ny) - .5) * D + rnd.uniform(-.02, .02) * (j in (0, ny)))
             for j in range(ny + 1)] for i in range(nx + 1)]
    bm = bmesh.new()
    top = [[bm.verts.new(Vector((x, y, h(x, y)))) for x, y in row] for row in grid]
    bot = [[bm.verts.new(Vector((x, y, h(x, y) - t))) for x, y in row] for row in grid]
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]))
    for i in range(nx):
        bm.faces.new((bot[i][0], bot[i + 1][0], top[i + 1][0], top[i][0]))
        bm.faces.new((top[i][ny], top[i + 1][ny], bot[i + 1][ny], bot[i][ny]))
    for j in range(ny):
        bm.faces.new((top[0][j], top[0][j + 1], bot[0][j + 1], bot[0][j]))
        bm.faces.new((bot[nx][j], bot[nx][j + 1], top[nx][j + 1], top[nx][j]))
    parts = [obj("sheet", bm, C.OLIVE)]
    for k, (u, v) in enumerate(((.42, .4), (.42, -.4), (-.4, -.4), (.0, -.44))):                  # eyelets near the edge
        x, y = u * W, v * D
        parts.append(C.drum(f"eyelet{k}", (x, y, h(x, y) - .002), (x, y, h(x, y) + .006), .02, BRASS_D, 6))
    return C.join_all("tarp", parts)


def tyre():
    """One car tyre 0.65 across, 0.2 wide, lying flat: rounded sidewalls, a flat tread with alternating tread blocks, a bead round
    the open centre."""
    prof = [(.178, .035), (.2, .002), (.29, .002), (.322, .04), (.327, .1), (.322, .16), (.29, .198), (.2, .198), (.178, .165)]
    return C.join_all("tyre", [torus("tyre", prof, 18, C.RUBBER, lug=(3, 4, 5), amt=.008)])


def tyre_stack():
    """Three car tyres stacked, each a little off the one below and turned, 0.65 across and about 0.57 high."""
    prof = [(.185, .02), (.29, .002), (.325, .05), (.325, .15), (.29, .198), (.185, .18)]
    parts = []
    for k, (dx, dy, yaw) in enumerate(((0, 0, 0), (.015, -.01, 20), (-.012, .016, 40))):
        t = torus(f"tyre{k}", prof, 12, C.RUBBER, lug=(2, 3), amt=.008)
        parts.append(group([t], f"grp_tyre{k}", pos=(dx, dy, k * .185), rot=(0, 0, yaw)))
    return C.join_all("tyre_stack", parts)


def bottle_profile(h):
    k = h / .28
    return [(.028, 0), (.034, .008), (.034, .15 * k), (.015, .2 * k), (.0125, .25 * k), (.0165, .255 * k), (.0165, h), (.01, h)]


def bottles():
    """Three standing glass bottles, 0.27 to 0.29 tall, 0.07 across, in opaque green, amber and olive glass, a row 0.09 apart."""
    parts = [lathe_f("bottle_green", bottle_profile(.28), 8, GLASS_GREEN, c=(-.09, 0, 0), jit=.01, seed=1),
             lathe_f("bottle_amber", bottle_profile(.29), 8, GLASS_AMBER, c=(0, 0, 0), jit=.01, seed=2),
             lathe_f("bottle_olive", bottle_profile(.27), 8, GLASS_OLIVE, c=(.09, 0, 0), jit=.01, seed=3)]
    return C.join_all("bottles", parts)


def bottles_broken():
    """Two bottles lying on the floor: an amber one whole, a green one broken off above the shoulder with a jagged edge, and
    five glass shards scattered round the broken one."""
    rnd = random.Random(6)
    whole = lathe_f("whole", bottle_profile(.28), 8, GLASS_AMBER, jit=.01, seed=2)
    ang = [2 * math.pi * (i + .5) / 8 for i in range(8)]
    rings = [[Vector((math.cos(a) * r, math.sin(a) * r, z)) for a in ang] for r, z in ((.028, 0), (.034, .008), (.034, .09))]
    rings.append([Vector((math.cos(a) * .033, math.sin(a) * .033, .115 + (.05 if i % 2 else -.025) * rnd.uniform(.7, 1.2))) for i, a in enumerate(ang)])
    broken = ring_loft("broken", rings, GLASS_GREEN)
    neck = lathe_f("neck", [(.034, 0), (.015, .05), (.0125, .1), (.0165, .105), (.0165, .13), (.01, .13)], 8, GLASS_GREEN)
    parts = [group([whole], "grp_whole", pos=(-.2, .1, .034), rot=(0, 90, 8)),
             group([broken], "grp_broken", pos=(.12, -.06, .034), rot=(0, -90, -15)),
             group([neck], "grp_neck", pos=(.3, .1, .034), rot=(0, 90, 55))]
    for k, (x, y, yaw) in enumerate(((.25, -.05, 20), (.3, -.13, 70), (.2, .04, 120), (.32, .02, 40), (.05, -.12, 100))):
        parts.append(solid(f"shard{k}", (x, y, .003), (.045, .03, .005), GLASS_GREEN, rot=(rnd.uniform(-8, 8), rnd.uniform(-8, 8), yaw), jit=.006, seed=10 + k, taper=.35))
    return C.join_all("bottles_broken", parts)


# ---------------------------------------------------------------- catalog 4: roadside and ruin

def sign_fallen():
    """Fallen road sign: a round sign 0.6 across (blank cream face with three dark placeholder bars, a steel rim) leaning on its
    galvanised pole, which lies on the ground 2.2 long and bends 20 degrees to the side half way."""
    disc = [C.drum("face", (0, 0, 0), (0, 0, .012), .3, C.WHITE, 14), C.drum("rim", (0, 0, -.004), (0, 0, .008), .308, C.STEEL_L, 14)]
    for k, x in enumerate((-.07, 0, .07)):
        disc.append(solid(f"bar{k}", (x, 0, .0135), (.035, .24, .004), (5, 0), rot=(0, 0, 20)))
    parts = [group(disc, "grp_disc", pos=(-.82, 0, .075), rot=(0, -13, 0))]
    a = math.radians(20)
    pts = [(-.82, 0, .035), (.3, 0, .035), (.3 + 1.1 * math.cos(a), 1.1 * math.sin(a), .035)]
    parts.append(tube_path("pole", pts, .03, C.STEEL_L, 6))
    parts.append(C.block("clamp", (-.74, 0, .065), (.06, .09, .02), C.METAL_D))
    return C.join_all("sign_fallen", parts)


def km_stone():
    """Kilometre stone 0.25 x 0.2 x 0.8: a concrete post with a rounded top, a red band, a blank plate with three placeholder bars
    on the front, mossy at the foot and on the top."""
    rnd = random.Random(8)
    zs = [(0, .125, .1, .02), (.06, .125, .1, .02), (.5, .125, .1, .02), (.6, .125, .1, .02), (.7, .124, .098, .03), (.765, .112, .088, .04), (.8, .08, .062, .04)]
    rings = [[v + Vector((rnd.uniform(-.004, .004), rnd.uniform(-.004, .004), 0)) for v in rr_ring(hx, hy, z, ch)] for z, hx, hy, ch in zs]
    stone = ring_loft("stone", rings, C.CONCRETE_L)
    paint(stone, lambda f: C.RED if .5 < f.center.z < .6 and abs(f.normal.z) < .5 else
          (MOSS_L if (f.center.z < .06 and abs(f.normal.z) < .5) else None))
    parts = [stone, C.block("plate", (0, .104, .4), (.15, .008, .12), C.WHITE_L)]
    for k, (z, w) in enumerate(((.43, .09), (.4, .11), (.37, .08))):
        parts.append(C.block(f"bar{k}", (0, .11, z), (w, .004, .012), (5, 0)))
    parts.append(C.block("moss_top", (.03, .02, .8), (.07, .05, .006), MOSS_L))
    return C.join_all("km_stone", parts)


def sign_hazard_small():
    """Small hazard sign: a 0.4 x 0.3 yellow board with chamfered corners, a black triangle with a placeholder bar and dot,
    nailed to a 1.0 m stake with a pointed foot, the board a little crooked."""
    def tri(name, w, h, cx, cz, y0, y1, color):
        pts = lambda y: [Vector((cx - w / 2, y, cz)), Vector((cx + w / 2, y, cz)), Vector((cx, y, cz + h))]
        return ring_loft(name, [pts(y0), pts(y1)], color)

    bz = .82
    outline = [(-.18, bz - .15), (.18, bz - .15), (.2, bz - .13), (.2, bz + .13), (.18, bz + .15), (-.18, bz + .15), (-.2, bz + .13), (-.2, bz - .13)]
    board = [ring_loft("board", [[Vector((x, y, z)) for x, z in outline] for y in (-.008, .008)], YEL),
             tri("tri_black", .26, .21, 0, bz - .1, .008, .012, C.BLACK),
             tri("tri_yellow", .17, .135, 0, bz - .075, .012, .015, YEL),
             C.block("bang", (0, .017, bz - .035), (.018, .004, .06), C.BLACK),
             C.block("dot", (0, .017, bz - .095), (.018, .004, .018), C.BLACK)]
    sign = group(board, "grp_board", pos=(-.043, 0, 0), rot=(0, 3, 0))
    rings = [[Vector((x, y, z)) for x, y in ((-r, -r), (r, -r), (r, r), (-r, r))] for z, r in ((0, .004), (.14, .018), (1.0, .018))]
    stake = ring_loft("stake", [[v + Vector((0, -.028, 0)) for v in ring] for ring in rings], C.WOOD_D)
    return C.join_all("sign_hazard_small", [sign, stake, C.block("nail_a", (-.12, -.0, .93), (.016, .012, .016), C.METAL_D),
                                          C.block("nail_b", (.12, -.0, .71), (.016, .012, .016), C.METAL_D)])


def chair_broken():
    """Wooden spindle chair 0.4 x 0.4 x 0.8 with damage: the front-right leg snapped (the lower half lies under the seat), the seat
    cracked in two and drooping at that corner, one back spindle broken off short and a second missing."""
    parts = [solid("seat_a", (-.07, 0, .405), (.24, .36, .03), C.WOOD_L, rot=(0, 2, 0), jit=.003, seed=1),
             solid("seat_b", (.12, 0, .396), (.14, .36, .03), C.WOOD_L, rot=(-5, -6, 0), jit=.004, seed=2)]
    for sx in (-1, 1):
        if sx == 1:
            parts.append(C.beam("leg_stub", (.17, .15, .24), (.16, .15, .385), .034, .034, C.WOOD, up=(1, 0, 0)))
        else:
            parts.append(C.beam("leg_f", (-.17, .16, 0), (-.16, .15, .39), .034, .034, C.WOOD, up=(1, 0, 0)))
        parts.append(C.beam(f"post{sx}", (sx * .165, -.15, 0), (sx * .15, -.19, .79), .034, .034, C.WOOD, up=(1, 0, 0)))
    parts.append(C.beam("leg_fallen", (.07, .17, .03), (.1, -.06, .02), .034, .03, C.WOOD, up=(0, 0, 1)))
    parts.append(C.block("crest", (0, -.19, .76), (.3, .03, .075), C.WOOD))
    parts.append(C.block("mid_rail", (0, -.175, .56), (.3, .026, .035), C.WOOD))
    for k, x in enumerate((-.09, -.03, .03, .09)):
        if k == 2:
            continue
        top = .745 if k != 1 else .6
        parts.append(C.beam(f"spindle{k}", (x, -.15, .42), (x, -.18 - .01 * (top > .7), top), .02, .02, C.WOOD, up=(1, 0, 0)))
    parts.append(C.beam("str_l", (-.165, -.14, .17), (-.165, .15, .17), .022, .022, C.WOOD_D, up=(1, 0, 0)))
    parts.append(C.beam("str_f", (-.16, .15, .2), (.1, .15, .2), .022, .022, C.WOOD_D, up=(0, 1, 0)))
    parts.append(C.beam("str_b", (-.16, -.15, .17), (.16, -.15, .17), .022, .022, C.WOOD_D, up=(0, 1, 0)))
    return C.join_all("chair_broken", parts)


def newspapers():
    """A few scattered newspapers on the floor, about 0.7 x 0.65 x 0.03: one opened out flat in two halves (a slight V at the fold),
    two sheets under it at an angle and a loose sheet with a curled corner. The text is rows of blank grey bars on the paper."""
    parts = []
    parts.append(solid("under_a", (-.12, .05, .003), (.4, .54, .004), CLOTH_L, rot=(0, 0, 14), jit=.003, seed=1))
    parts.append(solid("under_b", (.14, -.07, .007), (.36, .5, .004), C.WHITE_L, rot=(0, 0, -10), jit=.003, seed=2))
    for s, x in ((-1, -.19), (1, .19)):                                                          # the opened paper, two raised halves
        parts.append(solid(f"open{s}", (x, .08, .018), (.38, .52, .004), CLOTH_L, rot=(0, -s * 4, 5), jit=.004, seed=3 + s))
    parts.append(solid("loose", (.0, -.17, .011), (.34, .3, .004), C.WHITE_L, rot=(0, 0, 25), jit=.004, seed=7))
    parts.append(solid("curl", (.18, -.3, .017), (.1, .09, .004), CLOTH_L, rot=(-18, 10, 25), jit=.003, seed=8))
    parts.append(solid("curl2", (-.26, .3, .02), (.1, .09, .004), C.WHITE_L, rot=(15, -15, 10), jit=.003, seed=9))
    return C.join_all("newspapers", parts)


def bricks():
    """Nine red bricks scattered, 0.22 x 0.1 x 0.065 each: a low heap of five (two on top), two lying apart, two broken in half with
    jagged ends, and two chips."""
    def b(name, c, rot, size, seed, color):
        return solid(name, c, size, color, rot=rot, jit=.004 if size[0] > .15 else .016, seed=seed, taper=1.0 if size[0] > .15 else .75)

    full = (.22, .1, .065)
    parts = [b("a", (-.27, 0, .033), (0, 0, 5), full, 1, BRICK), b("b", (-.03, .02, .033), (0, 0, -4), full, 2, BRICK_D),
             b("c", (.22, -.02, .033), (0, 0, 10), full, 3, BRICK), b("d", (-.15, .02, .098), (0, 0, 12), full, 4, BRICK_D),
             b("e", (.1, .0, .1), (6, 0, -22), full, 5, BRICK), b("f", (-.28, .22, .033), (0, 0, 35), full, 6, BRICK_D),
             b("g", (.3, .22, .033), (0, 0, -60), full, 7, BRICK), b("h_half", (0, .24, .03), (0, 0, 80), (.12, .1, .065), 8, BRICK_D),
             b("i_half", (.48, -.02, .03), (0, 0, 15), (.13, .1, .065), 9, BRICK),
             b("chip_a", (.17, .27, .014), (0, 0, 40), (.05, .04, .03), 10, BRICK), b("chip_b", (-.08, .32, .012), (0, 0, 10), (.04, .035, .025), 11, BRICK_D)]
    return C.join_all("bricks", parts)


# ---------------------------------------------------------------- build

MODELS = {
    "suitcase": suitcase, "suitcase_open": suitcase_open, "bedroll": bedroll, "tarp": tarp, "tyre": tyre, "tyre_stack": tyre_stack,
    "bottles": bottles, "bottles_broken": bottles_broken, "sign_fallen": sign_fallen, "km_stone": km_stone,
    "sign_hazard_small": sign_hazard_small, "chair_broken": chair_broken, "newspapers": newspapers, "bricks": bricks,
}


def planar_skin(ob, name, cell):
    """Textures the faces of one palette cell with a skin projected straight down (T.apply's per-face axes show seams on a bent sheet)."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    mesh.materials.append(T.skin(name, WORK))
    for f in mesh.polygons:
        u, v = uv[f.loop_start].uv
        if (int(u * 16), int((1 - v) * 16)) != cell:
            continue
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = (p.x * .8, p.y * .8)
        f.material_index = len(mesh.materials) - 1


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    recentre(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    if short == "tarp":
        planar_skin(ob, "tex_cl_tarp", C.OLIVE)
    elif SKIN_OF.get(short):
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
