"""Builds the eight wooden pallets of catalog 6 (docs/art/prop-reference-prompts.md) from the designer's sheet:
pallet_euro, pallet_block, pallet_plain, pallet_broken, pallet_half, pallet_mossy, pallet_stencil, pallet_tilted.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_pallets.py -- [id ...]
With no ids every model is built. Ids may be given with or without the pallet_ / prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre (footprint centred on x and y, lowest point on z = 0), the long side runs along X, Z up.
Every board and block is its own box with a little jitter, tilt and length variation. Layers, bottom up: bottom boards
(along X), blocks, stringer boards (along Y), top boards (along X). Collision comes from the layout box.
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
from build_props_road import solid  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")
TH = .022                                                         # board thickness


# ---------------------------------------------------------------- skins (low contrast, name prefix tex_pl_)

def family(name, base, lighten=1.1, darken=.84):
    """Registers tex_pl_<name>_l / tex_pl_<name> / tex_pl_<name>_d: the same grained timber in three tones."""
    for suffix, k in (("_l", lighten), ("", 1.0), ("_d", darken)):
        b = tuple(min(255, int(c * k)) for c in base)
        T.SKINS[f"tex_pl_{name}{suffix}"] = (b, (
            (tuple(min(255, int(c * 1.09)) for c in b), 0.30, 2, 60, 0.25),
            (tuple(int(c * .80) for c in b), 0.22, 3, 46, -0.35),
            (tuple(int(c * .62) for c in b), 0.04, 6, 20, -0.60)))


family("grey", (184, 178, 160))                                   # weathered grey timber
family("pale", (224, 204, 166))                                   # clean pale timber
family("tan", (194, 166, 126))                                    # ordinary tan timber
family("damp", (132, 114, 90))                                      # dark, damp-stained timber
T.SKINS["tex_pl_moss"] = ((122, 124, 84), (                         # damp board with low-contrast green moss
    ((132, 138, 92), 0.30, 3, 40, 0.25), ((96, 92, 64), 0.22, 3, 46, -0.35), ((140, 146, 98), 0.10, 5, 8, 0.10),
    ((60, 56, 40), 0.04, 6, 20, -0.60)))
T.SKINS["tex_pl_stencil"] = ((126, 140, 88), (                    # painted olive band, a little worn
    ((138, 152, 98), 0.30, 3, 3, 0.20), ((104, 116, 70), 0.20, 4, 4, -0.20), ((150, 132, 98), 0.05, 6, 8, -0.50)))

MOSS = (3, 1)


def skins_for(name, extra=None):
    """Light / mid / dark timber cells (WOOD_L, WOOD, WOOD_D) -> the tex_pl_<name> family, plus extra cells."""
    return {C.WOOD_L: f"tex_pl_{name}_l", C.WOOD: f"tex_pl_{name}", C.WOOD_D: f"tex_pl_{name}_d", **(extra or {})}


SKIN_OF = {
    "pallet_euro": skins_for("grey"),
    "pallet_block": skins_for("pale"),
    "pallet_plain": skins_for("tan"),
    "pallet_broken": skins_for("grey"),
    "pallet_half": skins_for("grey"),
    "pallet_mossy": skins_for("damp", {MOSS: "tex_pl_moss"}),
    "pallet_stencil": skins_for("tan", {C.OLIVE: "tex_pl_stencil"}),
    "pallet_tilted": skins_for("tan"),
}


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


def board(name, c, size, color, rnd, jit=.0018, tilt=.5, rot=(0, 0, 0)):
    """One timber piece (size x, y, z at centre c) with a random hair of yaw and pitch plus corner jitter."""
    r = (rot[0] + rnd.uniform(-tilt, tilt) * .4, rot[1] + rnd.uniform(-tilt, tilt) * .4, rot[2] + rnd.uniform(-tilt, tilt))
    return solid(name, c, size, color, rot=r, jit=jit, seed=rnd.randrange(10 ** 6))


def quad(name, pts, color):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(Vector(p)) for p in pts])
    return obj(name, bm, color)


def spread(n, extent, w):
    """n board centres across `extent` with the outer edges flush."""
    half = extent / 2 - w / 2
    return [-half + 2 * half * i / (n - 1) for i in range(n)]


def euro_like(L, W, H, n_top, top_w, sw, bw, bot_rows, seed, tops, bots, blks, strs, *, skip=(), trim=None, jit=.0018, tilt=.5,
              block=.1, ragged=0.0):
    """Euro-style deck: three stringer boards along Y on three columns of blocks, bottom boards along X under the block rows.
    L x W footprint, H tall. bot_rows is the number of block rows (3, or 2 for a half pallet). skip is a set of piece keys
    (top<i>, bot<j>, str<i>, blk<i><j>); trim {key: (x0, x1)} shortens a top or bottom board to that x range."""
    rnd = random.Random(seed)
    trim = trim or {}
    xs = (-(L / 2 - sw / 2), 0, L / 2 - sw / 2)
    ys = [-(W / 2 - bw / 2), (W / 2 - bw / 2)] if bot_rows == 2 else [-(W / 2 - bw / 2), 0, W / 2 - bw / 2]
    zb, zs, zt = TH / 2, H - 1.5 * TH, H - TH / 2
    bh = H - 3 * TH
    parts = []

    def long_board(key, y, z, w, col):
        x0, x1 = trim.get(key, (-L / 2, L / 2))
        x1 -= rnd.uniform(0, .008)
        x0 += rnd.uniform(0, .008)
        r = ragged
        parts.append(board(key, ((x0 + x1) / 2, y, z + rnd.uniform(-.0008, .0008)), (x1 - x0, w, TH), col, rnd, jit=jit + r, tilt=tilt))

    for j, y in enumerate(ys):
        if f"bot{j}" not in skip:
            long_board(f"bot{j}", y, zb, bw, bots[j % len(bots)])
        for i, x in enumerate(xs):
            if f"blk{i}{j}" not in skip:
                parts.append(board(f"blk{i}{j}", (x, y, TH + bh / 2), (block, block, bh), blks[(i + j) % len(blks)], rnd, jit=.002 + ragged / 2, tilt=.3))
    for i, x in enumerate(xs):
        if f"str{i}" not in skip:
            parts.append(board(f"str{i}", (x, 0, zs), (sw, W - rnd.uniform(0, .012), TH), strs[i % len(strs)], rnd, jit=jit, tilt=tilt))
    for i, y in enumerate(spread(n_top, W, top_w)):
        if f"top{i}" not in skip:
            long_board(f"top{i}", y, zt, top_w, tops[i % len(tops)])
    return parts


# ---------------------------------------------------------------- the eight pallets

def pallet_euro():
    """Euro pallet 1.2 x 0.8 x 0.144: nine blocks, three stringer boards, five 0.145 top boards and three bottom boards in grey,
    weathered timber (boards alternate two tones, blocks darker)."""
    return C.join_all("pallet_euro", euro_like(1.2, .8, .144, 5, .145, .145, .145, 3, 1, [C.WOOD, C.WOOD_L, C.WOOD], [C.WOOD, C.WOOD_L, C.WOOD],
                                               [C.WOOD_D], [C.WOOD]))


def pallet_block():
    """Block pallet 1.2 x 1.0 x 0.15: nine square 0.1 blocks, three stringer boards, seven narrow 0.1 top boards with wide
    gaps (small boards in the side view) and three bottom boards, all clean pale timber."""
    return C.join_all("pallet_block", euro_like(1.2, 1.0, .15, 7, .1, .12, .12, 3, 2, [C.WOOD, C.WOOD_L], [C.WOOD_L], [C.WOOD], [C.WOOD_L], block=.1))


def pallet_plain():
    """Plain pallet 1.2 x 1.0 x 0.12: three long 0.1 runners along Y (full depth) and seven tight top boards, no bottom boards."""
    rnd = random.Random(3)
    parts = []
    for i, x in enumerate((-.55, 0, .55)):
        parts.append(board(f"runner{i}", (x, 0, (.12 - TH) / 2), (.1, 1.0 - rnd.uniform(0, .01), .12 - TH), C.WOOD_D, rnd, jit=.002))
    for i, y in enumerate(spread(7, 1.0, .125)):
        parts.append(board(f"top{i}", (rnd.uniform(-.004, .004), y, .12 - TH / 2), (1.2 - rnd.uniform(0, .01), .125, TH), (C.WOOD, C.WOOD_L)[i % 2], rnd))
    return C.join_all("pallet_plain", parts)


def hanging(name, pivot, length, w, ang, rnd, color):
    """A board from `pivot` running along +Y and drooping by `ang` degrees (its far end lower), as a snapped stringer or board."""
    a = math.radians(ang)
    d = Vector((0, math.cos(a), -math.sin(a)))
    c = Vector(pivot) + d * length / 2
    return solid(name, c, (w, length, TH), color, rot=(-ang, 0, 0), jit=.004, seed=rnd.randrange(10 ** 6))


def pallet_broken():
    """Broken pallet 1.2 x 1.0 x 0.144: the euro layout with two top boards gone, one snapped half way (ragged end), one reduced to
    a drooping stub, one bottom board snapped short, the front stringer snapped with its far half hanging down onto the floor,
    its block knocked out and lying on the floor beside it, and two board stubs lying across the open stringers."""
    H = .144
    rnd = random.Random(8)
    parts = euro_like(1.2, 1.0, H, 6, .13, .145, .145, 3, 5, [C.WOOD, C.WOOD_L], [C.WOOD], [C.WOOD_D], [C.WOOD],
                      skip={"top2", "top3", "top4", "str0", "blk02", "bot2"}, trim={"top1": (-.6, -.02)}, jit=.004, ragged=.004)
    ys = spread(6, 1.0, .13)
    zt = H - TH / 2
    parts.append(solid("top3_stub", (.37, ys[3], zt - .012), (.46, .13, TH), C.WOOD_L, rot=(0, -9, 4), jit=.007, seed=31))   # a stub drooping off the stringers
    parts.append(solid("top4_snap", (.2, ys[4] + .01, zt - .03), (.5, .13, TH), C.WOOD, rot=(0, 14, -7), jit=.006, seed=32))   # a diagonal snapped board
    parts.append(solid("bot2_stub", (.3, .4275, TH / 2), (.6, .145, TH), C.WOOD, rot=(0, 0, 2), jit=.006, seed=33))             # bottom board snapped short
    x0 = -(1.2 / 2 - .145 / 2)
    parts.append(board("str0_near", (x0, -.26, H - 1.5 * TH), (.145, .48, TH), C.WOOD_L, rnd, jit=.004))                            # the standing half
    parts.append(hanging("str0_hang", (x0, -.02, H - 1.5 * TH), .48, .145, 12, rnd, C.WOOD_L))                                      # the hanging half
    parts.append(solid("block_fallen", (-.28, .4, .05), (.1, .1, .084), C.WOOD_D, rot=(0, 0, 32), jit=.003, seed=34))
    return C.join_all("pallet_broken", parts)


def pallet_half():
    """Half pallet 0.8 x 0.6 x 0.14: six blocks (three columns, two rows), three stringer boards, four top boards and two bottom
    boards in grey timber."""
    return C.join_all("pallet_half", euro_like(.8, .6, .14, 4, .12, .1, .1, 2, 6, [C.WOOD, C.WOOD_L], [C.WOOD], [C.WOOD_D], [C.WOOD_L]))


def pallet_mossy():
    """Mossy pallet 1.2 x 1.0 x 0.144: dark damp stained boards with rough, ragged edges (extra corner jitter), a top board bitten
    away at its end and a bottom board with a chunk gone, green moss on two top boards and the back stringer."""
    parts = euro_like(1.2, 1.0, .144, 5, .145, .145, .145, 3, 9, [C.WOOD, C.WOOD_D, MOSS, C.WOOD_L, MOSS], [C.WOOD_D, C.WOOD], [C.WOOD_D, MOSS], [C.WOOD_D, C.WOOD],
                      trim={"top1": (-.6, .43), "top3": (-.52, .6), "bot2": (-.6, .5)}, jit=.004, ragged=.006, tilt=.9)
    ys = spread(5, 1.0, .145)
    parts.append(solid("top1_bite", (.55, ys[1] - .035, .144 - TH / 2), (.1, .075, TH), C.WOOD_D, rot=(0, 0, 6), jit=.006, seed=41))  # the broken-off corner remains as a sliver
    return C.join_all("pallet_mossy", parts)


def pallet_stencil():
    """Stencilled pallet 1.2 x 1.0 x 0.144: six tan top boards, three bottom boards and nine blocks with chipped outer corners
    (extra jitter on the outer boards), and two plain olive painted bands (a wide one near the left end and a narrow one near
    the right) laid on the top boards as single quads."""
    H = .144
    parts = euro_like(1.2, 1.0, H, 6, .13, .145, .145, 3, 12, [C.WOOD, C.WOOD_L, C.WOOD], [C.WOOD, C.WOOD_L], [C.WOOD_D], [C.WOOD],
                      trim={"top0": (-.585, .6), "top5": (-.6, .57)}, jit=.003, ragged=.002)
    for i, y in enumerate(spread(6, 1.0, .13)):
        for k, (x0, x1) in enumerate(((-.5, -.36), (.3, .37))):
            parts.append(quad(f"band{i}{k}", ((x0, y - .065, H + .0015), (x1, y - .065, H + .0015), (x1, y + .065, H + .0015), (x0, y + .065, H + .0015)), C.OLIVE))
    return C.join_all("pallet_stencil", parts)


def pallet_tilted():
    """Tipped pallet standing on its short edge, leaning back about 10 degrees (deck facing up and away): the sheet draws it with
    the long boards vertical (1.2 tall), the euro layout with six tan top boards and the face of the deck toward -X."""
    parts = euro_like(1.2, .8, .144, 6, .115, .145, .145, 3, 14, [C.WOOD, C.WOOD_L, C.WOOD], [C.WOOD, C.WOOD_L], [C.WOOD_D], [C.WOOD])
    return group(parts, "pallet_tilted", rot=(0, -TILT_FROM_FLAT, 0))


TILT_FROM_FLAT = 80.0       # degrees about Y: 90 would stand it upright, 80 leans it back 10 degrees

MODELS = {"pallet_euro": pallet_euro, "pallet_block": pallet_block, "pallet_plain": pallet_plain, "pallet_broken": pallet_broken,
          "pallet_half": pallet_half, "pallet_mossy": pallet_mossy, "pallet_stencil": pallet_stencil, "pallet_tilted": pallet_tilted}


# ---------------------------------------------------------------- build

def recentre(ob):
    """Footprint centred on x and y, lowest point on z = 0."""
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.data.update()


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    recentre(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=(-1.0, -1.3, .7))
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", (-1.0, -1.3, .7)), ("hero2", (1.0, 1.3, .7))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    only = [o.replace("prop_common_", "") for o in only]
    for short in MODELS:
        if only and short not in only and short.replace("pallet_", "") not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
