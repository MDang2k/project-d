"""kit_border_command_post, part 2: skins, roof gear (masts with guy wires, vents, duct, drains), the torn camouflage net and the
sandbag banks. Part 1 (walls, rooms, fittings, build()) is kit_post_command.py. Palette cells below are only skin keys.
"""
import math
import random

import bmesh
import numpy as np

import kit_post_lib as K
from kit_post_lib import box, colbox, beam, drum, pipe, lathe, loft, T

# skin keys (palette cells, rows 6+)
CAMO, CC, IW, CF, CE = (1, 6), (8, 6), (0, 6), (8, 7), (0, 8)
CM, ST, WD, CR, BAG, NET = (5, 6), (6, 6), (4, 6), (4, 7), (13, 6), (3, 6)

W, D = 28.0, 18.0
ZR = 3.65                                # top of the roof slab; its lip rises to ZR + .15

T.SKINS["tex_kp_cconc"] = ((156, 154, 146), (((149, 147, 139), .30, 3, 3, -.1), ((162, 160, 152), .22, 5, 5, .1)))
T.SKINS["tex_kp_inwall"] = ((176, 180, 166), (((182, 186, 172), .30, 3, 3, .1), ((169, 173, 160), .2, 5, 5, -.1)))
T.SKINS["tex_kp_cfloor"] = ((128, 128, 120), (((120, 120, 112), .30, 3, 3, -.1), ((136, 136, 128), .22, 4, 4, .1), ((98, 96, 90), .04, 6, 6, -.2)))
T.SKINS["tex_kp_ceilc"] = ((182, 182, 172), (((166, 166, 156), .25, 3, 3, -.2), ((198, 198, 188), .2, 4, 4, .2), ((130, 122, 104), .03, 4, 6, -.4)))
T.SKINS["tex_kp_cmetal"] = ((92, 88, 80), (
    ((150, 86, 52), .20, 4, 12, -.5), ((62, 58, 54), .25, 3, 6, -.2), ((116, 110, 98), .2, 4, 4, .2), ((176, 112, 66), .04, 3, 20, -.4)))
T.SKINS["tex_kp_steel"] = ((98, 112, 96), (((106, 120, 104), .30, 3, 3, .1), ((88, 101, 86), .22, 5, 5, -.1)))
T.SKINS["tex_kp_cwood"] = ((142, 108, 72), (
    ((164, 128, 88), .30, 2, 50, .3), ((98, 70, 46), .22, 3, 40, -.45), ((66, 46, 30), .04, 6, 20, -.7)))
T.SKINS["tex_kp_ccrate"] = ((150, 122, 82), (((170, 142, 98), .30, 2, 40, .3), ((108, 82, 52), .22, 3, 36, -.45), ((80, 62, 40), .04, 6, 20, -.7)))


def _camo(rng):
    """Washed-out camouflage on concrete: hard-edged olive, tan and grey blotches, one 512 px tile per 14 m so no shape repeats
    along a wall more than once. Damage, stains and rust are decals."""
    n = 512
    rgb = np.ones((n, n, 3)) * np.array((158, 156, 146))
    height = K.blotches(rng, rgb, [((176, 152, 112), .30, 5), ((112, 118, 116), .20, 7), ((100, 112, 78), .30, 5)], .025)
    wash = (T.noise(rng, 9, 9, n) * .25 + .25)[..., None]
    rgb[:] = rgb * (1 - wash) + np.array((196, 194, 184)) * wash
    return rgb, height


def _bags(rng):
    """Sandbags in staggered rows (0.5 m x 0.25 m): domed bags in dusty khaki with dark seams. 1 m tile."""
    n = T.SIZE
    y, x = np.mgrid[0:n, 0:n]
    r = y // 64
    xs = x + np.where(r % 2 == 1, 64, 0)
    cell = (xs // 128)
    u, v = ((xs % 128) + .5) / 128, ((y % 64) + .5) / 64
    tint = np.array([(178, 152, 110), (162, 140, 102), (190, 168, 124), (148, 136, 100), (170, 150, 116)])
    col = tint[(r * 7 + cell * 3 + (r * cell) % 3) % 5].astype(float)
    dome = (np.sin(np.pi * u) ** .6) * (np.sin(np.pi * v) ** .6)
    edge = np.clip(np.minimum(np.minimum(u, 1 - u) * 1.6, np.minimum(v, 1 - v)) / .12, 0, 1)
    rgb = col * (.72 + .36 * dome[..., None]) * (.5 + .5 * edge[..., None])
    dust = (T.noise(rng, 5, 5) * .35)[..., None]
    rgb = rgb * (1 - dust) + np.array((200, 186, 150)) * dust
    return rgb, dome * 1.2 + edge * .6


def _net(rng):
    """Torn camouflage net: dark olive with a pale diamond lattice and scraps of olive and tan cloth. 1 m tile."""
    n = T.SIZE
    y, x = np.mgrid[0:n, 0:n]
    rgb = np.ones((n, n, 3)) * np.array((58, 62, 44))
    strand = (((x + y) % 16) < 2) | (((x - y) % 16) < 2)
    rgb[strand] = (108, 110, 80)
    for colour, share, cu in (((92, 100, 62), .30, 9), ((142, 124, 86), .16, 7)):
        nn = T.noise(rng, cu, cu) + .5 * T.noise(rng, cu * 2, cu * 2)
        al = np.clip((nn - np.quantile(nn, 1 - share)) / .06 + .5, 0, 1)[..., None] * .75
        rgb = rgb * (1 - al) + np.array(colour) * al
    return rgb, strand * 1.0


K.SPECIAL.update({"tex_kp_camo": _camo, "tex_kp_bags": _bags, "tex_kp_net": _net})
SKIN_OF = {CAMO: "tex_kp_camo", CC: "tex_kp_cconc", IW: "tex_kp_inwall", CF: "tex_kp_cfloor", CE: "tex_kp_ceilc", CM: "tex_kp_cmetal",
           ST: "tex_kp_steel", WD: "tex_kp_cwood", CR: "tex_kp_ccrate", BAG: "tex_kp_bags", NET: "tex_kp_net"}


def _outside(c, nrm):
    return c.x < .03 or c.x > W - .03 or c.y < .03 or c.y > D - .03


CAMO_SHIFT = {(0, True): (.31, .5), (0, False): (.64, .25), (1, False): (.47, .72)}      # (axis, facing +) -> uv offset


def _shift_camo(ob):
    """Each side of the building shows a different part of the camo tile."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name != "tex_kp_camo":
            continue
        ax = 0 if abs(f.normal.x) > abs(f.normal.y) else 1
        du, dv = CAMO_SHIFT.get((ax, f.normal[ax] > 0), (0, 0))
        for i in f.loop_indices:
            uv[i].uv.x += du
            uv[i].uv.y += dv


REUV = [lambda ob: K.reassign(ob, "tex_kp_camo", "tex_kp_inwall", lambda c, nrm: not _outside(c, nrm)),
        K.reuv_planar({"tex_kp_camo": 1 / 14, "tex_kp_cconc": .5, "tex_kp_inwall": .5, "tex_kp_cfloor": .5, "tex_kp_ceilc": .5, "tex_kp_bags": 1.0,
                       "tex_kp_net": 1.0}), _shift_camo]


# ---------------------------------------------------------------- roof gear

def roof_gear():
    box("roofslab", (-.25, -.25, 3.15), (W + .25, D + .25, ZR), CC, "roof")
    K.colbox("roof", (0, 0, 3.15), (W, D, ZR))
    for i, (lo, hi) in enumerate((((-.25, -.25, ZR), (W + .25, -.1, ZR + .15)), ((-.25, D + .1, ZR), (W + .25, D + .25, ZR + .15)),
                                  ((-.25, -.1, ZR), (-.1, D + .1, ZR + .15)), ((W + .1, -.1, ZR), (W + .25, D + .1, ZR + .15)))):
        box(f"lip{i}", lo, hi, CC, "roof")
    for i in range(1, 8):                                                         # slab joints
        box(f"joint{i}", (3.5 * i - .02, -.1, ZR), (3.5 * i + .02, D + .1, ZR + .012), IW, "roof")
    # two antenna masts on base plates with four guy wires each
    for k, mx in enumerate((4.1, 23.9)):
        my = 4.5
        box(f"mast_plate{k}", (mx - .3, my - .3, ZR), (mx + .3, my + .3, ZR + .1), CM, "roof")
        drum(f"mast{k}", (mx, my, ZR + .1), (mx, my, ZR + 1.9), .055, CM, 6, "roof")
        drum(f"mast_collar{k}", (mx, my, ZR + 1.3), (mx, my, ZR + 1.4), .1, CM, 6, "roof")
        beam(f"whip{k}", (mx, my, ZR + 1.9), (mx, my, ZR + 2.4), .03, .03, CM, (1, 0, 0), "roof")
        for j, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            ax, ay = mx + sx * 2.0, my + sy * 2.4
            box(f"anchor{k}{j}", (ax - .08, ay - .08, ZR), (ax + .08, ay + .08, ZR + .18), CM, "roof")
            pipe(f"guy{k}{j}", [(mx, my, ZR + 1.5), (ax, ay, ZR + .17)], .012, CM, 3, "roof")
    # the stack vent with its plate, the duct to the east edge with straps, two dome vents, a small cowl
    box("stack_plate", (17.6, 4.0, ZR), (19.0, 5.4, ZR + .12), CC, "roof")
    lathe("stack", [(.45, ZR + .12), (.45, ZR + .75), (.52, ZR + .8), (.4, ZR + .86)], 8, CM, (18.3, 4.7), "roof")
    box("riser", (18.2, 5.4, ZR), (18.4, 9.4, ZR + .22), CM, "roof")
    box("duct", (-.45, 9.0, ZR), (18.5, 9.4, ZR + .36), CM, "roof")
    for i in range(8):
        x = .8 + i * 2.2
        box(f"strap{i}", (x, 8.95, ZR), (x + .1, 9.45, ZR + .42), CM, "roof")
    box("duct_end", (-.55, 8.95, ZR), (-.4, 9.45, ZR + .42), CM, "roof")
    for k, (vx, vy) in enumerate(((9.2, 4.4), (9.2, 13.5))):
        lathe(f"dome{k}", [(.52, ZR), (.52, ZR + .1), (.44, ZR + .3), (.24, ZR + .46), (.04, ZR + .5)], 8, CM, (vx, vy), "roof")
    lathe("cowl", [(.18, ZR), (.18, ZR + .45), (.3, ZR + .5), (.1, ZR + .6)], 6, CM, (25.2, 15.8), "roof")
    # rain pipes on the rear wall, near both ends
    for k, x in enumerate((.9, 27.2)):
        pipe(f"drain{k}", [(x, -.07, 3.5), (x, -.07, .4), (x, -.14, .28), (x, -.3, .22)], .06, CM, 6, "body")
        for z in (.8, 1.9, 2.9):
            box(f"drain_clamp{k}{z}", (x - .09, -.12, z), (x + .09, 0, z + .06), CM)
    for k, x in enumerate((.9, 27.2)):
        box(f"drain_hopper{k}", (x - .18, -.25, 3.35), (x + .18, 0, 3.6), CM)


# ---------------------------------------------------------------- the net

def _patch(name, nu, nv, pt, keep=lambda i, j: True, grp="roof"):
    bm = bmesh.new()
    vs = {(i, j): bm.verts.new(pt(i, j)) for i in range(nu + 1) for j in range(nv + 1)}
    for i in range(nu):
        for j in range(nv):
            if keep(i, j):
                bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    K.add(K.obj(name, bm, NET), grp)


def net():
    """Torn net over the +X / +Y roof corner: a ragged patch on the roof, one flap hanging down the +X wall and one down the front wall."""
    rnd = random.Random(7)
    top = ZR + .2
    jit = {}
    j3 = lambda i, j, a=.07: jit.setdefault((i, j), rnd.uniform(-a, a))
    nu = nv = 8
    cut = {(i, j): rnd.uniform(-.18, .1) for i in range(nu) for j in range(nv)}
    _patch("net_roof", nu, nv, lambda i, j: (W + .32 - 9.6 * i / nu, 10.3 + 8.0 * j / nv, top + j3(i, j)),
           lambda i, j: (j + .5) / nv - (i + .5) / nu > cut[i, j] - .02)
    ny = 8                                                                          # flap on the +X wall: y 11.0 .. 18.32
    zb = lambda t: 2.9 - 1.8 * t + rnd.uniform(-.35, .35)
    bots = [zb(i / ny) for i in range(ny + 1)]
    _patch("net_flap_x", ny, 2, lambda i, j: (W + .33 + .08 * math.sin(math.pi * i / ny) * (j > 0) + j3(i, j, .03), 11.0 + 7.32 * i / ny,
                                               top - .1 + (bots[i] - top + .1) * j / 2 + (j3(i, j + 9, .08) if j else 0)))
    nx = 9                                                                          # flap on the front wall: x 19.9 .. 28.3
    bots2 = [2.1 + .5 * ((nx - i) / nx) + rnd.uniform(-.3, .3) for i in range(nx + 1)]
    _patch("net_flap_y", nx, 2, lambda i, j: (W + .3 - 8.4 * i / nx, D + .33 + .08 * math.sin(math.pi * i / nx) * (j > 0) + j3(i + 20, j, .03),
                                               top - .1 + (bots2[i] - top + .1) * j / 2 + (j3(i + 30, j, .08) if j else 0)))


# ---------------------------------------------------------------- sandbag banks

TIERS = ((.9, 0.0, .3), (.7, .28, .28), (.48, .54, .26))


def bank(name, axis, a0, a1, face, side, grp="body", seed=0):
    """A chunky stepped sandbag bank along `axis` from a0 to a1 against the wall plane `face`, growing to `side` (+1/-1): three tiers of
    lofted bags, every ring jittered in height, the ends tapered."""
    rnd = random.Random(seed)
    n = max(2, round((a1 - a0) / .85))
    pt = (lambda u, v, z: (u, face + side * v, z)) if axis == "x" else (lambda u, v, z: (face + side * v, u, z))
    for ti, (d, z0, h) in enumerate(TIERS):
        rings = []
        for i in range(n + 1):
            end = i in (0, n)
            b = rnd.uniform(-.015, .035) * (0 if end else 1)
            dd, hh = d * (.78 if end else 1), h * (.8 if end else 1)
            prof = [(0, z0), (dd, z0), (dd, z0 + .55 * hh), (dd - .09, z0 + hh + b), (0, z0 + hh + b)]
            rings.append([pt(a0 + (a1 - a0) * i / n, v, z) for v, z in prof])
        loft(f"{name}_t{ti}", rings, BAG, grp)
    lo = pt(a0, 0, 0)
    hi = pt(a1, .9, .7)
    K.colbox(name, tuple(min(p, q) for p, q in zip(lo, hi)), tuple(max(p, q) for p, q in zip(lo, hi)))


def banks():
    bank("sb_front_l", "x", 16.4, W, D, 1, "front", 1)
    bank("sb_front_r", "x", 0, 11.6, D, 1, "front", 2)
    bank("sb_side", "y", 7.4, D + .9, W, 1, "body", 3)
    bank("sb_rear", "x", 3.5, 21.0, 0, -1, "body", 4)
