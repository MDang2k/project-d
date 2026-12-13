"""Builds the rural props (docs/superpowers/specs/art/props-common-set-design.md) from the designer's four-view sheets.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_rural.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and four review renders
(left, front, top, hero) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre, +Y forward (the hitch of the wagon, the front of the plough), Z up, -X is the left
side. Parts named "...-colonly" are collision (Godot makes a StaticBody3D and drops the mesh).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# palette cells not named in build_props_common
HAY, HAY_D, HAY_L = (0, 5), (0, 4), (2, 2)
MOSS = (3, 1)
ROPE = (2, 1)
# palette cells that become textured materials (tools/prop_textures.py)
SKIN_OF = {HAY: "tex_hay", HAY_D: "tex_hay", C.CONCRETE: "tex_stone", C.CONCRETE_D: "tex_stone", C.CONCRETE_L: "tex_stone",
           C.WOOD: "tex_wood", C.WOOD_D: "tex_wood", C.WOOD_L: "tex_wood", C.TIMBER: "tex_wood", C.TIMBER_D: "tex_wood", C.TIMBER_L: "tex_wood"}


# ---------------------------------------------------------------- shapes

def solid(name, c, size, color, rot=(0, 0, 0), jit=0.0, seed=0, taper=1.0, shear=(0, 0)):
    """A box with its corners nudged: centre c, size (x, y, z), Euler rot in degrees, the top ring scaled by `taper`."""
    rnd = random.Random(seed)
    hx, hy, hz = (s / 2 for s in size)
    m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
    rings = []
    for z, k, sh in ((-hz, 1.0, (0, 0)), (hz, taper, shear)):
        ring = []
        for qx, qy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = Vector((qx * hx * k + sh[0], qy * hy * k + sh[1], z))
            if jit:
                p += Vector((rnd.uniform(-jit, jit), rnd.uniform(-jit, jit), rnd.uniform(-jit, jit)))
            ring.append(m @ p + Vector(c))
        rings.append(ring)
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def tube_x(name, cx, cy, cz, x0, x1, r_out, r_in, sides, color):
    """A hollow ring around an axis along X (wheel rims, iron bands)."""
    bm = bmesh.new()
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    ring = lambda x, r: [bm.verts.new(Vector((x, cy + math.cos(t) * r, cz + math.sin(t) * r))) for t in ang]
    o0, o1, i0, i1 = ring(x0, r_out), ring(x1, r_out), ring(x0, r_in), ring(x1, r_in)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((o0[i], o0[j], o1[j], o1[i]))
        bm.faces.new((i1[i], i1[j], i0[j], i0[i]))
        bm.faces.new((o0[j], o0[i], i0[i], i0[j]))
        bm.faces.new((o1[i], o1[j], i1[j], i1[i]))
    return obj(name, bm, color)


def wheel_x(name, cx, cy, cz, r, w, spokes, hub, sides=12, rim=C.METAL_D, wood=C.WOOD, hub_len=0.2):
    """A spoked cart wheel around an axis along X: iron-banded rim, radial spokes, a hub."""
    parts = [tube_x(name + "_rim", cx, cy, cz, cx - w / 2, cx + w / 2, r, r - .045, sides, rim)]
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + .2
        tip = (cx, cy + math.cos(a) * (r - .04), cz + math.sin(a) * (r - .04))
        parts.append(C.beam(f"{name}_spoke{k}", (cx, cy, cz), tip, .045, .045, wood, up=(1, 0, 0)))
    parts.append(C.drum(name + "_hub", (cx - hub_len / 2, cy, cz), (cx + hub_len / 2, cy, cz), hub, C.WOOD_D, 8))
    parts.append(C.drum(name + "_cap", (cx - hub_len / 2 - .025, cy, cz), (cx - hub_len / 2, cy, cz), hub * .6, C.METAL, 6))
    return parts


def round_bale(name, c, r, length, seed, sides=14, ropes=(-.3, .3)):
    """A round bale lying with its axis along X, a little squashed on the ground, two bands of twine."""
    rnd = random.Random(seed)
    rings = []
    for x, k in ((-length / 2, .93), (-length / 2 + .07, 1.0), (length / 2 - .07, 1.0), (length / 2, .93)):
        ring = []
        for i in range(sides):
            a = 2 * math.pi * i / sides + rnd.uniform(-.04, .04)
            rr = r * k * rnd.uniform(.965, 1.03)
            ring.append(Vector((c[0] + x, c[1] + math.cos(a) * rr, max(c[2] + math.sin(a) * rr, .0))))
        rings.append(ring)
    bm = bmesh.new()
    skin(bm, rings)
    parts = [obj(name, bm, HAY_D)]
    for k, x in enumerate(ropes):
        parts.append(C.drum(f"{name}_twine{k}", (c[0] + x - .018, c[1], c[2]), (c[0] + x + .018, c[1], c[2]), r * 1.025, ROPE, sides))
    return parts


def square_bale(name, c, size, seed, color=HAY, ropes=2, rot=0.0):
    """A small square bale, long axis along X, with strings round its cross-section."""
    parts = [solid(name, c, size, color, rot=(0, 0, rot), jit=.012, seed=seed, taper=.97)]
    if ropes:
        sx, sy, sz = size
        for k in range(ropes):
            x = (k - (ropes - 1) / 2) * sx * .55
            parts.append(solid(f"{name}_twine{k}", (c[0] + x * math.cos(math.radians(rot)), c[1] + x * math.sin(math.radians(rot)), c[2]),
                               (.03, sy + .02, sz + .02), ROPE, rot=(0, 0, rot)))
    return parts


def curved_plate(name, y0, y1, prof0, prof1, t, color):
    """A bent plate (mouldboard): arc profiles [(x, z)] at y0 and y1, thickness t, lofted between."""
    def ring(pf):
        n, outer, inner = len(pf), [], []
        for i, (x, z) in enumerate(pf):
            a, b = pf[max(i - 1, 0)], pf[min(i + 1, n - 1)]
            tx, tz = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(tx, tz)
            nx, nz = -tz / ln, tx / ln
            outer.append((x + nx * t / 2, z + nz * t / 2))
            inner.append((x - nx * t / 2, z - nz * t / 2))
        return outer + inner[::-1]
    bm = bmesh.new()
    skin(bm, [[Vector((x, y0, z)) for x, z in ring(prof0)], [Vector((x, y1, z)) for x, z in ring(prof1)]])
    return obj(name, bm, color)


# ---------------------------------------------------------------- the props

def wagon_hay():
    """Hay wagon: long open bed on a small front axle (with the drawbar) and big rear wheels, side rails, end racks."""
    bz, hw, hl = .88, .81, 1.87        # bed floor top, half width, half length
    fy, ry = 1.2, -1.12                # front and rear axle
    parts = [C.block("floor", (0, 0, bz - .03), (1.62, 2 * hl, .06), C.WOOD),
             C.block("floor_mid", (0, 0, bz - .036), (.5, 2 * hl - .1, .02), C.WOOD_D)]
    for sx in (-1, 1):
        parts.append(C.block(f"sill{sx}", (sx * .6, 0, bz - .13), (.09, 2 * hl - .1, .13), C.WOOD_D))
        for k, (z, col) in enumerate(((.98, C.WOOD_L), (1.15, C.WOOD), (1.32, C.WOOD_L))):
            parts.append(C.block(f"board{sx}_{k}", (sx * hw, 0, z), (.04, 2 * hl, .16), col))
        parts.append(C.block(f"rail{sx}", (sx * (hw + .03), 0, 1.69), (.06, 3.9, .06), C.WOOD_D))
        for k, y in enumerate((-1.45, -.5, .45, 1.45)):                       # short balusters under the rail
            parts.append(C.block(f"baluster{sx}_{k}", (sx * (hw + .03), y, 1.54), (.04, .045, .3), C.WOOD))
        for k, y in enumerate((fy + .02, ry - .02)):                           # the two tall stakes over the axles
            parts.append(C.block(f"stake{sx}_{k}", (sx * (hw + .03), y, 1.27), (.06, .09, 1.0), C.WOOD_D))
        parts.append(C.beam(f"brace{sx}", (sx * (hw + .035), fy + .02, 1.0), (sx * (hw + .035), -.1, 1.6), .055, .03, C.WOOD_D, up=(1, 0, 0)))
        for e in (-1, 1):                                                       # end stakes lean out of the bed
            parts.append(C.beam(f"endstake{sx}_{e}", (sx * .78, e * (hl - .02), bz), (sx * .92, e * (hl + .2), 2.05), .08, .06, C.WOOD_D))
    for e in (-1, 1):
        for k, z in enumerate((1.28, 1.6, 1.92)):                               # the three slats of each end rack
            span = .78 + (z - bz) * .13 + .1
            parts.append(C.block(f"slat{e}_{k}", (0, e * (hl + .02 + (z - bz) * .19), z), (2 * span, .05, .1), C.WOOD_L))
        parts.append(C.block(f"endboard{e}", (0, e * hl, bz + .1), (1.6, .04, .2), C.WOOD))
    # running gear
    parts += [C.block("bolster_front", (0, fy, .52), (1.2, .2, .12), C.WOOD_D), C.block("bolster_rear", (0, ry, .66), (1.3, .16, .12), C.WOOD_D),
              C.block("axle_front", (0, fy, .40), (1.7, .09, .09), C.METAL_D), C.block("axle_rear", (0, ry, .55), (1.95, .11, .11), C.METAL_D),
              C.block("reach", (0, .05, .6), (.1, 2.5, .1), C.WOOD_D)]
    parts += wheel_x("wf_L", -.88, fy, .40, .40, .07, 8, .07, 10) + wheel_x("wf_R", .88, fy, .40, .40, .07, 8, .07, 10)
    parts += wheel_x("wr_L", -.93, ry, .55, .55, .08, 10, .085, 12) + wheel_x("wr_R", .93, ry, .55, .55, .08, 10, .085, 12)
    # drawbar with its eye and the little prop it rests on
    parts.append(C.beam("drawbar", (0, fy + .05, .5), (0, 3.5, .36), .1, .08, C.WOOD_D))
    parts.append(tube_x("drawbar_eye", 0, 3.53, .36, -.02, .02, .075, .04, 8, C.METAL_D))
    for sx in (-1, 1):
        parts.append(C.beam(f"prop{sx}", (sx * .02, 3.0, .43), (sx * .16, 3.14, .03), .05, .05, C.WOOD_D))
    parts.append(C.block("prop_foot", (0, 3.14, .02), (.4, .12, .04), C.WOOD_D))
    return C.join_all("wagon_hay", parts)


def hay_round():
    return C.join_all("hay_round", round_bale("bale", (0, 0, .64), .65, 1.2, 1))


def hay_round_stack():
    r, L = .65, 1.2
    parts = (round_bale("b0", (0, -.66, r - .01), r, L, 2) + round_bale("b1", (.03, .66, r - .01), r, L - .04, 3)
             + round_bale("b2", (-.02, 0, r + .65 * 1.74), r, L, 4))
    return C.join_all("hay_round_stack", parts)


def hay_square():
    """Stack of 11: a 3 x 2 base, a 2 x 2 layer, one on top (bales 0.95 x 0.8 x 0.55)."""
    bx, by, bh = .95, .8, .55
    parts, seed = [], 10
    for layer, (nx, ny) in enumerate(((3, 2), (2, 2), (1, 1))):
        for i in range(nx):
            for j in range(ny):
                seed += 1
                c = ((i - (nx - 1) / 2) * bx, (j - (ny - 1) / 2) * by, bh * (layer + .5))
                parts += square_bale(f"bale{seed}", c, (bx - .02, by - .02, bh - .02), seed, HAY, ropes=2,
                                     rot=(seed % 3 - 1) * 2.0 if layer else 0.0)
    return C.join_all("hay_square", parts)


def hay_square_single():
    return C.join_all("hay_square_single", square_bale("bale", (0, 0, .27), (1.0, .72, .54), 5, HAY, ropes=3))


def plough():
    """Two-furrow plough: a long beam, a land wheel on a crank post at the front, two coulters and bodies, handles."""
    parts = [C.block("beam", (0, -.25, .6), (.09, 2.1, .13), C.WOOD_D),
             C.block("clevis", (0, 1.34, .6), (.1, .16, .06), C.METAL_D),
             C.block("clevis_pin", (0, 1.38, .6), (.11, .03, .12), C.METAL_D)]
    for k, y in enumerate((.9, .32, -.28, -.7)):                                   # iron straps and bolts along the beam
        parts.append(C.block(f"strap{k}", (0, y, .6), (.11, .09, .16), C.RUST_D))
    # land wheel on a crank post
    parts.append(C.block("post_block", (0, .9, .6), (.15, .14, .2), C.METAL_D))
    parts.append(C.beam("wheel_post", (-.07, .9, .75), (-.2, .9, .27), .05, .05, C.METAL, up=(0, 1, 0)))
    parts.append(C.beam("crank", (-.2, .9, .95), (-.2, .9, .75), .04, .04, C.METAL_D, up=(0, 1, 0)))
    parts.append(C.beam("crank_arm", (-.2, .83, .97), (-.2, 1.0, .97), .04, .04, C.METAL_D, up=(1, 0, 0)))
    parts += wheel_x("land", -.33, .9, .21, .21, .05, 6, .045, 10, rim=C.RUST, wood=C.RUST_D, hub_len=.12)
    # bodies
    for k, y in enumerate((.34, -.3)):
        parts.append(C.beam(f"shin{k}", (0, y + .02, .53), (.04, y - .06, .06), .05, .045, C.RUST_D, up=(1, 0, 0)))
        parts.append(solid(f"share{k}", (.08, y + .2, .035), (.2, .3, .03), C.RUST, rot=(-8, 0, 10), jit=.006, seed=20 + k))
        parts.append(curved_plate(f"mould{k}", y + .16, y - .3, [(.03, .05), (.12, .07), (.2, .16), (.25, .3)],
                                  [(.05, .05), (.18, .09), (.3, .22), (.37, .42)], .035, C.RUST_D))
        parts.append(solid(f"slide{k}", (.04, y - .06, .02), (.07, .55, .03), C.METAL_D, jit=.004, seed=50 + k))
        parts.append(C.beam(f"coulter{k}", (.0, y + .36, .58), (-.01, y + .5, .1), .02, .07, C.RUST, up=(1, 0, 0)))
    # handles
    for sx in (-1, 1):
        parts.append(C.beam(f"handle{sx}", (sx * .04, -.72, .6), (sx * .38, -1.42, 1.16), .05, .05, C.WOOD, up=(0, 1, 0)))
        parts.append(C.beam(f"grip{sx}", (sx * .38, -1.42, 1.16), (sx * .4, -1.5, 1.2), .06, .06, C.WOOD_L, up=(0, 1, 0)))
        parts.append(C.beam(f"strut{sx}", (sx * .02, -.18, .66), (sx * .25, -1.12, 1.0), .04, .04, C.RUST_D, up=(0, 1, 0)))
    parts.append(C.beam("crossbar", (-.27, -1.12, .98), (.27, -1.12, .98), .04, .04, C.RUST_D, up=(0, 1, 0)))
    return C.join_all("plough", parts)


def harrow():
    """Wooden zig-zag harrow: front and back rail joined by four slanted bars, an iron tine every 0.25 m, drawbar and ring."""
    parts = [C.block("rail_front", (0, .78, .36), (1.9, .1, .09), C.WOOD_D), C.block("rail_back", (0, -.78, .36), (1.9, .1, .09), C.WOOD_D)]
    for k, (x0, x1) in enumerate(((.8, -.35), (.35, -.8), (-.8, .35), (-.35, .8))):        # two pairs crossing in an X
        z = .395 + k * .008
        parts.append(C.beam(f"bar{k}", (x0, .78, z), (x1, -.78, z), .1, .06, C.WOOD, up=(0, 0, 1)))
        for t in range(5):                                                          # tines along the bar
            u = (t + .5) / 5
            parts.append(C.beam(f"tine{k}_{t}", (x0 + (x1 - x0) * u, .78 - 1.56 * u, .37), (x0 + (x1 - x0) * u, .78 - 1.56 * u, .08), .035, .035, C.RUST_D, up=(1, 0, 0)))
    parts.append(C.block("drawbar", (0, 1.25, .38), (.07, .9, .07), C.RUST_D))
    for sx in (-1, 1):
        parts.append(C.beam(f"chain{sx}", (sx * .8, .78, .4), (sx * .02, 1.3, .4), .03, .03, C.RUST, up=(0, 0, 1)))
    parts.append(tube_x("ring", 0, 1.72, .38, -.025, .025, .075, .04, 8, C.RUST_D))
    for sx in (-1, 1):
        parts.append(C.block(f"plate{sx}", (sx * .78, .78, .4), (.18, .11, .02), C.RUST))
    return C.join_all("harrow", parts)


def trough_water():
    """Plank water trough on two trestles, iron straps at the ends and the middle, a green slime line inside."""
    L, W, H, z0 = 2.3, .58, .5, .34
    parts = [C.block("floor", (0, 0, z0 + .02), (W - .15, L - .1, .06), C.WOOD_D),
             C.block("slime", (0, 0, z0 + .055), (W - .3, L - .3, .01), MOSS)]
    for sx in (-1, 1):
        for k, z in enumerate((z0 + .1, z0 + .3)):
            parts.append(solid(f"side{sx}_{k}", (sx * (W / 2 - .02 + (z - z0) * .06), 0, z), (.05, L, .2), C.WOOD_L if k else C.WOOD, rot=(0, sx * 7, 0), jit=.004, seed=sx * 3 + k))
    for e in (-1, 1):
        parts.append(C.block(f"end{e}", (0, e * (L / 2 - .02), z0 + .24), (W + .12, .06, H - .04), C.WOOD))
        for sx in (-1, 1):                                                          # iron corner straps
            parts.append(C.block(f"strap{e}{sx}", (sx * (W / 2 + .045), e * (L / 2 - .02), z0 + .24), (.025, .12, .42), C.RUST_D))
            parts.append(C.block(f"strapT{e}{sx}", (sx * (W / 2 - .02), e * (L / 2 + .035), z0 + .45), (.12, .025, .07), C.RUST_D))
    for sx in (-1, 1):
        parts.append(C.block(f"mid_strap{sx}", (sx * (W / 2 + .05), 0, z0 + .24), (.025, .09, .44), C.RUST_D))
    for y in (-.8, .8):                                                              # trestles
        parts.append(C.block(f"bearer{y}", (0, y, z0 - .03), (W + .16, .1, .06), C.WOOD_D))
        for sx in (-1, 1):
            parts.append(C.beam(f"leg{y}_{sx}", (sx * (W / 2 - .02), y, z0 - .05), (sx * (W / 2 + .1), y, 0), .13, .1, C.WOOD_D, up=(0, 1, 0)))
        parts.append(C.block(f"foot{y}", (0, y, .12), (W + .12, .06, .05), C.WOOD))
    return C.join_all("trough_water", parts)


def pump_hand():
    """Cast-iron hand pump on a square stone slab: fluted column, domed head, spout and a long balanced handle."""
    parts = [C.block("slab", (0, 0, .1), (.9, .9, .2), C.CONCRETE_L)]
    parts.append(C.drum("flange", (0, 0, .2), (0, 0, .24), .21, C.METAL_D, 8))
    parts.append(C.drum("column", (0, 0, .24), (0, 0, .98), .12, C.STEEL_D, 8))
    parts.append(C.drum("column_rim", (0, 0, .5), (0, 0, .54), .15, C.STEEL, 8))
    parts.append(C.drum("collar", (0, 0, .98), (0, 0, 1.04), .17, C.STEEL, 8))
    parts.append(C.cone("dome", (0, 0, 1.04), .16, .15, C.STEEL_D, 8))
    parts.append(C.block("lug", (0, 0, 1.17), (.07, .14, .2), C.STEEL))
    parts.append(C.block("spout_root", (0, .12, .72), (.14, .1, .14), C.STEEL))
    parts.append(C.drum("spout_a", (0, .1, .72), (0, .28, .76), .05, C.STEEL_D, 6))        # a gooseneck: out, over, down
    parts.append(C.drum("spout_b", (0, .28, .76), (0, .42, .68), .045, C.STEEL_D, 6))
    parts.append(C.drum("spout_lip", (0, .42, .68), (0, .46, .64), .055, C.RUST, 6))
    pts = [(.0, 1.26), (-.16, 1.27), (-.34, 1.14), (-.56, .96), (-.78, .78)]       # the handle: a pivot, a hump and a drop
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        parts.append(C.beam(f"handle{k}", (0, *a), (0, *b), .05, .045, C.STEEL_D, up=(1, 0, 0)))
    parts.append(C.drum("ball",(-.07, -.84, .74), (.07, -.84, .74), .09, C.STEEL_D, 8))
    parts.append(C.drum("ball_cap", (-.09, -.84, .74), (.09, -.84, .74), .05, C.METAL, 6))
    parts.append(C.drum("pivot", (-.06, 0, 1.26), (.06, 0, 1.26), .03, C.METAL, 6))
    return C.join_all("pump_hand", parts)


def fence_field(broken=False):
    """Two pointed log posts, three round rails on the front and a diagonal brace; the broken one has a snapped rail
    and a leaning post."""
    parts, cols = [], []
    posts = ((-1.06, 0), (1.06, 0) if not broken else (1.06, 9))
    for i, (x, lean) in enumerate(posts):
        a = (x, 0, 0)
        b = (x + (.17 if lean else 0), 0, 1.3)
        parts.append(C.drum(f"post{i}", a, b, .08, C.WOOD, 8))
        parts.append(C.cone(f"tip{i}", b, .12, .08, C.WOOD_L, 8, ((.0, 0))))
        cols.append(C.drum(f"post{i}-colonly", a, b, .08, C.BLACK, 6))
    rails = ((.28, C.WOOD_L), (.7, C.WOOD), (1.12, C.WOOD_L))
    for k, (z, col) in enumerate(rails):
        a, b = (-1.2, .13, z), (1.2, .13, z + (.02 if k % 2 else -.02))
        if broken and k == 1:
            a, b = (-1.2, .13, z), (.0, .13, z - .08)                                  # snapped, the other half hangs
            parts.append(C.drum("rail_hang", (.15, .13, z + .02), (1.26, .13, z - .42), .045, C.WOOD, 6))
            parts.append(C.drum("rail_stub", (.0, .13, z - .08), (.17, .13, z - .06), .04, C.WOOD_L, 6))
        elif broken and k == 2:
            a, b = (-1.2, .13, z + .02), (1.25, .13, z + .12)                          # sagging off the right post
        parts.append(C.drum(f"rail{k}", a, b, .045, col, 6))
        cols.append(C.drum(f"rail{k}-colonly", a, b, .045, C.BLACK, 6))
    if not broken:
        parts.append(C.beam("brace", (-1.0, .2, .3), (1.0, .2, 1.1), .12, .04, C.WOOD_D, up=(0, 1, 0)))
    else:
        parts.append(C.beam("brace", (-1.0, .2, .3), (.3, .2, .88), .12, .04, C.WOOD_D, up=(0, 1, 0)))
        parts.append(C.beam("brace_fallen", (.6, .24, .05), (1.6, .45, .22), .12, .04, C.WOOD_D, up=(0, 1, 0)))
    for k, z in enumerate((.28, .7, 1.12)):
        for x in (-1.06, 1.06):
            parts.append(C.drum(f"nail{k}_{x}", (x, .15, z), (x, .2, z), .014, C.RUST_D, 4))
    return C.join_all("fence_field_broken" if broken else "fence_field", parts)


def stone_wall(broken=False):
    """Dry-stone field wall, 3.0 x 0.55 x 0.9: three courses of stones on each face round a core, flat cap stones with moss."""
    rnd = random.Random(77 if broken else 66)
    L, T, H = 3.0, .55, .9
    shades = (C.CONCRETE, C.CONCRETE_L, C.CONCRETE_D)
    dip = lambda x: .62 * max(0.0, 1.0 - abs(x) / .9) if broken else 0.0            # how far the wall has slumped at x
    parts = []
    for i in range(6 if broken else 1):                                             # the core steps down into the gap
        xa, xb = (-L / 2 + L * i / 6, -L / 2 + L * (i + 1) / 6) if broken else (-L / 2, L / 2)
        h = max(.2, H * .9 - dip((xa + xb) / 2))
        parts.append(C.block(f"core{i}", ((xa + xb) / 2, 0, h / 2), (xb - xa - (.0 if broken else .1), T - .14, h), C.CONCRETE_D))

    def keep(x, ztop):
        return ztop <= H - dip(x) + 1e-6

    for side in (-1, 1):
        for course, (z0, h) in enumerate(((0.0, .28), (.28, .28), (.56, .26))):
            n = (5, 6, 5)[course]
            xs = [-L / 2 + L * (i + rnd.uniform(-.1, .1)) / n for i in range(n + 1)]
            for i in range(n):
                w = xs[i + 1] - xs[i] - .02
                xc = (xs[i] + xs[i + 1]) / 2
                if not keep(xc, z0 + h * .8):
                    continue
                parts.append(solid(f"s{side}{course}{i}", (xc, side * (T / 2 - .08 + rnd.uniform(0, .03)), z0 + h / 2),
                                   (w, .2, h - .015), rnd.choice(shades), rot=(0, 0, rnd.uniform(-2, 2)), jit=.022, seed=rnd.randint(0, 999), taper=.92))
    n = 5
    for i in range(n):
        xc = -L / 2 + L * (i + .5) / n
        w = L / n - .02
        if broken and dip(xc) > .05:
            continue
        parts.append(solid(f"cap{i}", (xc, rnd.uniform(-.02, .02), H - .04), (w, T + .04, .09), rnd.choice(shades), rot=(0, 0, rnd.uniform(-2, 2)), jit=.012, seed=300 + i))
        if i % 2 == 0:                                                              # a tuft of grass between the cap stones
            parts.append(C.cone(f"tuft{i}", (xc + w / 2, rnd.uniform(-.12, .12), H - .02), .16, .03, C.GREEN, 4, (rnd.uniform(-.04, .04), 0)))
    if broken:
        for k in range(16):                                                          # fallen stones in and at the foot of the gap
            x = rnd.uniform(-.8, .8)
            y = rnd.choice((-1, 1)) * rnd.uniform(.3, .5) if k < 10 else rnd.uniform(-.2, .2)
            z = 0.0 if k < 10 else max(.2, H * .9 - dip(x)) - .04                      # the inner ones sit on the stepped core
            parts.append(C.stone(f"rubble{k}", (x, y, z), rnd.uniform(.14, .24), rnd.choice(shades), 90 + k, 5))
    return C.join_all("stone_wall_broken" if broken else "stone_wall", parts)


MODELS = {
    "wagon_hay": wagon_hay, "hay_round": hay_round, "hay_round_stack": hay_round_stack, "hay_square": hay_square,
    "hay_square_single": hay_square_single, "plough": plough, "harrow": harrow, "trough_water": trough_water,
    "pump_hand": pump_hand, "fence_field": fence_field, "fence_field_broken": lambda: fence_field(True),
    "stone_wall": stone_wall, "stone_wall_broken": lambda: stone_wall(True),
}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF, WORK)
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
