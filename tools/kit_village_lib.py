"""Shared helpers for the three ruined village houses (tools/build_kit_village.py, kit_village_a/b/c.py).

Builds on tools/kit_customs_lib.py (the Kit class: boxes, lofts, bars, walls with openings, one visual and one collision
bmesh) and adds what the houses need: broken wall profiles, sloped roof slabs, rubble mounds, fallen beams, plank
panels, drawn skins (brick, clay tile, slate), world-space UVs for walls and roofs, and a decal helper that works in plan
coordinates. Plan coordinates as in kit_customs_lib: p runs left to right along the long axis as the FRONT view shows it,
q from the back wall (0) to the front wall (D); Blender x = L - p, y = q, z up, front facade on +Y.
"""
import random

import numpy as np
from mathutils import Euler, Vector

from kit_customs_lib import *  # noqa: F401,F403
from kit_customs_lib import Kit, custom_skin  # noqa: F401

TW = 0.35                # outer wall thickness
F0 = 0.15                # floor top
DOOR_T = 2.25            # head of a door opening (2.1 m above the floor)
SILL, HEAD = 1.05, 2.25  # window sill (0.9 above the floor) and head

# ---------------------------------------------------------------- palette cells that stand for the drawn skins (row 6, markers)
PL_OCH, PL_INT, BRICK, TIMBER, CHARRED = (0, 6), (1, 6), (2, 6), (3, 6), (4, 6)
TILE, SLATE, STONE, PLANK, PL_BLUE, ASH = (5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6)
SKIN = {PL_OCH: "tex_vh_plaster", PL_INT: "tex_vh_plaster_i", BRICK: "tex_vh_brick", TIMBER: "tex_vh_timber",
        CHARRED: "tex_vh_char", TILE: "tex_vh_tile", SLATE: "tex_vh_slate", STONE: "tex_stone", PLANK: "tex_vh_plank",
        PL_BLUE: "tex_vh_plaster_b", ASH: "tex_vh_ash"}

# calm skins: gentle tones, no repeated blobs; the damage comes from the decals
T.SKINS["tex_vh_plaster"] = ((192, 168, 120), (((197, 173, 125), 0.30, 2, 2, 0.02), ((187, 163, 116), 0.25, 3, 2, -0.02)))
T.SKINS["tex_vh_plaster_i"] = ((206, 198, 178), (((211, 203, 183), 0.30, 2, 2, 0.02), ((200, 192, 172), 0.25, 3, 2, -0.02)))
T.SKINS["tex_vh_plaster_b"] = ((156, 170, 184), (((160, 174, 188), 0.30, 2, 2, 0.02), ((152, 166, 180), 0.25, 3, 2, -0.02)))
T.SKINS["tex_vh_timber"] = ((132, 124, 108), (((144, 136, 118), 0.30, 2, 60, 0.30), ((104, 96, 82), 0.22, 3, 46, -0.45)))
T.SKINS["tex_vh_char"] = ((48, 42, 38), (((58, 51, 46), 0.30, 2, 60, 0.30), ((34, 30, 28), 0.22, 3, 46, -0.45)))
T.SKINS["tex_vh_plank"] = ((140, 116, 86), (((152, 128, 96), 0.30, 2, 50, 0.30), ((114, 94, 68), 0.22, 3, 40, -0.45)))
T.SKINS["tex_vh_ash"] = ((134, 126, 116), (((140, 132, 122), 0.30, 2, 2, 0.02), ((128, 120, 110), 0.25, 3, 3, -0.03)))


# ---------------------------------------------------------------- drawn skins
def _noise_rgb(rng, rgb, amp=7):
    rgb += ((T.noise(rng, 64, 64) - .5) * amp * 2)[..., None]
    return rgb


def brick_skin(name, base, mortar, spread=.06, bw=32, bh=16, seed=5):
    """Running-bond bricks, 8 per tile along u and 16 courses (0.25 x 0.125 m at TILE 2): calm per-brick tint."""
    S = T.SIZE
    rng = np.random.default_rng(seed)
    rgb = np.ones((S, S, 3)) * np.array(mortar, float)
    height = np.zeros((S, S))
    for row in range(S // bh):
        off = bw // 2 if row % 2 else 0
        for c in range(-1, S // bw + 1):
            x0, y0 = c * bw + off, row * bh
            xs, ys = np.arange(x0 + 1, x0 + bw - 1) % S, np.arange(y0 + 1, y0 + bh - 1)
            rgb[np.ix_(ys, xs)] = np.array(base, float) * (1 + rng.uniform(-spread, spread))
            height[np.ix_(ys, xs)] = 1.0
    custom_skin(name, _noise_rgb(rng, rgb), height * 1.1, WORK)


def course_skin(name, base, cw, rh, shade=.78, tint=.05, seed=7, joint=.7):
    """Overlapping courses of tiles or slates (rows rh px high, tiles cw px wide, every second row shifted by half a tile).
    Each tile darkens towards its lower edge (the overlap shadow)."""
    S = T.SIZE
    rng = np.random.default_rng(seed)
    rgb = np.ones((S, S, 3)) * np.array(base, float)
    height = np.zeros((S, S))
    ramp = np.linspace(1.0, shade, rh)
    for r in range(S // rh):
        off = cw // 2 if r % 2 else 0
        for c in range(-1, S // cw + 2):
            x0, y0 = c * cw + off, r * rh
            xs, ys = np.arange(x0, x0 + cw) % S, np.arange(y0, y0 + rh)
            tile = np.array(base, float) * (1 + rng.uniform(-tint, tint))
            rgb[np.ix_(ys, xs)] = tile * ramp[:, None, None]
            rgb[np.ix_(ys, xs[:2])] *= joint                      # vertical joint
            rgb[np.ix_(ys[:2], xs)] *= joint                      # lower edge
            height[np.ix_(ys, xs)] = np.linspace(.8, 0, rh)[:, None]
    custom_skin(name, _noise_rgb(rng, rgb, 5), height, WORK)


def make_skins(brick=(152, 88, 66), mortar=(178, 170, 154), tile=(172, 94, 66), slate=(92, 98, 108)):
    """PRE step: registers the drawn skins (tex_vh_brick, tex_vh_tile, tex_vh_slate) before T.apply looks them up."""
    brick_skin("tex_vh_brick", brick, mortar)
    course_skin("tex_vh_tile", tile, 32, 32)
    course_skin("tex_vh_slate", slate, 40, 32, shade=.82, tint=.04, seed=3)


# ---------------------------------------------------------------- world-space UVs (after T.apply)
WALL_SKINS = ("tex_vh_plaster", "tex_vh_brick", "tex_stone", "tex_vh_plank", "tex_vh_ash")
ROOF_SKINS = ("tex_vh_tile", "tex_vh_slate")


def reuv_world(ob):
    """Walls, floors and stone: planar world UVs (courses run level, seams match between neighbouring boxes). Roofs: u along
    the eave, v up the slope, so tile courses run with the roof."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        name = mesh.materials[f.material_index].name
        n = f.normal
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            if name in ROOF_SKINS:
                if abs(n.z) > .2:
                    a = Vector((-n.y, n.x, 0))
                    if a.length < 1e-4:
                        a = Vector((1, 0, 0))
                    a.normalize()
                    uv[i].uv = (p.dot(a) / T.TILE, p.dot(n.cross(a)) / T.TILE)
            elif name in WALL_SKINS:
                if abs(n.z) > .7:
                    uv[i].uv = (p.x / T.TILE, p.y / T.TILE)
                else:
                    uv[i].uv = ((p.x * -n.y + p.y * n.x) / T.TILE, p.z / T.TILE)


# ---------------------------------------------------------------- geometry
def slab(k, top, th, color, tag=None):
    """A convex slab: `top` is the ring of plan points (p, q, z) of its upper surface, th the vertical thickness."""
    k.loft([top, [(p, q, z - th) for p, q, z in top]], color, tag)


def prism(k, poly, p0, p1, color, tag=None):
    """A polygon given in (q, z) extruded along p from p0 to p1 (convex)."""
    k.loft([[(p0, q, z) for q, z in poly], [(p1, q, z) for q, z in poly]], color, tag)


def ragged(k, axis, a0, a1, c0, c1, z0, prof, ops, color, tag=None):
    """A wall run whose top follows prof = [(s, e, top), ...] (clipped to a0..a1). Openings as in Kit.wall; collision follows."""
    for s, e, top in prof:
        s, e = max(s, a0), min(e, a1)
        if e - s > 1e-3:
            k.wall(axis, s, e, c0, c1, z0, top, ops, color, tag=tag, col=True, skip=("z-",))


def lintel(k, axis, a0, a1, c0, c1, zt, color, tag=None, h=.16, ext=.1):
    args = (a0 - ext, a1 + ext, c0 - .02, c1 + .02) if axis == "p" else (c0 - .02, c1 + .02, a0 - ext, a1 + ext)
    k.box(*args, zt, zt + h, color, tag=tag)


def sill(k, axis, a0, a1, c0, c1, zb, color, out, tag=None, ext=.07):
    """A stone sill raised 2 cm over the opening's bottom, projecting `ext` outside (out = -1 when outside is the c0 face)."""
    q0, q1 = (c0 - ext, c1) if out < 0 else (c0, c1 + ext)
    args = (a0 - .06, a1 + .06, q0, q1) if axis == "p" else (q0, q1, a0 - .06, a1 + .06)
    k.box(*args, zb - .06, zb + .02, color, tag=tag)


def post(k, p, q, z0, z1, w, color, tag=None, col=False):
    k.box(p - w / 2, p + w / 2, q - w / 2, q + w / 2, z0, z1, color, tag=tag)
    if col:
        k.cbox(p - w / 2, p + w / 2, q - w / 2, q + w / 2, z0, z1)


GREEN = (3, 0)                                   # palette green, for weed tufts
_KIND = {BRICK: "brick", TILE: "tile", SLATE: "tile", PL_OCH: "plaster", PL_INT: "plaster", PL_BLUE: "plaster",
         CHARRED: "timber", TIMBER: "timber", STONE: "brick"}
# piece weights per pile kind: brick, chunk (broken brick), plaster shard, tile/slate shard, stone, timber piece
_MIX = {"brick": (46, 26, 8, 0, 6, 8), "plaster": (22, 18, 40, 0, 4, 8), "tile": (18, 14, 8, 44, 4, 8),
        "timber": (28, 20, 10, 4, 4, 30)}


def _put(k, c, rings, rot, color, tag):
    """A loft whose rings are local (x, y, z) points, rotated by `rot` about the piece centre c (plan coordinates)."""
    k.loft([[tuple(Vector(c) + rot @ Vector(pt)) for pt in ring] for ring in rings], color, tag)


def _rot(yaw, pitch, roll):
    return Euler((pitch, roll, yaw), "XYZ").to_matrix()


def _brick(rnd, l=.25):
    w, t = l * .48 * rnd.uniform(.95, 1.05), .065 * rnd.uniform(.95, 1.1)
    r = lambda z: [(-l / 2, -w / 2, z), (l / 2, -w / 2, z), (l / 2, w / 2, z), (-l / 2, w / 2, z)]
    return [r(-t / 2), r(t / 2)], t


def _poly(rnd, rad, t, n, taper=.65):
    """An irregular n-sided chunk (convex-ish): bottom ring full size, top ring tapered and jittered."""
    ang = [2 * math.pi * (i + rnd.uniform(-.25, .25)) / n for i in range(n)]
    rr = [rad * rnd.uniform(.6, 1.0) for _ in ang]
    ring = lambda sc, z: [(math.cos(a) * r * sc * rnd.uniform(.9, 1.1), math.sin(a) * r * sc * rnd.uniform(.9, 1.1), z)
                          for a, r in zip(ang, rr)]
    return [ring(1, -t / 2), ring(taper, t / 2)], t


def _tile(rnd, l, w):
    """A curved roof-tile shard: three rings along its length, the middle one arched."""
    ring = lambda x, zc: [(x, -w / 2, zc - .012), (x, w / 2, zc - .012), (x, w / 2, zc + .012), (x, -w / 2, zc + .012)]
    return [ring(-l / 2, 0), ring(0, .04), ring(l / 2, 0.005)], .06


def mound(k, p, q, rp, rq, h, color, seed, tag=None, z0=F0, n=None, col=True):
    """A heap of debris: a dark low core, then layers of individually modelled pieces (whole and half bricks, broken
    chunks, plaster shards, roof-tile or slate shards, stones, timber) thinning out to single pieces at an irregular edge.
    Seeded; piles outside the footprint spill away from the house, pieces never end up inside the walls or in k.avoid
    rectangles. Collision is two low steps (max 0.6 m)."""
    rnd = random.Random(seed)
    mats = getattr(k, "mats", {})
    kind = _KIND.get(color, "brick")
    if kind == "tile" and not mats.get("tile"):
        kind = "brick"
    wts = [w * rnd.uniform(.6, 1.4) for w in _MIX[kind]]
    if not mats.get("tile"):
        wts[3] = 0
    if kind != "timber" and rnd.random() < .5:
        wts[5] *= .5
    L, D = k.L, k.D
    inside = 0 <= p <= L and 0 <= q <= D
    cx, cy = (L / 2, D / 2)
    phi = math.atan2(q - cy, p - cx) if not inside else None
    harm = [(rnd.uniform(.12, .3), rnd.randint(2, 4), rnd.uniform(0, 6.3)) for _ in range(2)]

    def edge(th):                                   # irregular footprint radius factor
        f = 1 + sum(a * math.cos(m * th + ph) for a, m, ph in harm)
        return f * (1 + .35 * math.cos(th - phi) if phi is not None else 1)

    def ok(x, y):
        for a0, a1, b0, b1 in getattr(k, "avoid", ()):
            if a0 <= x <= a1 and b0 <= y <= b1:
                return False
        if not inside and -.4 <= x <= L + .4 and -.4 <= y <= D + .4:
            return False
        return True

    def pt(rf, th):                                 # plan point at radius fraction rf of the pile edge, clamped inside the walls
        r = rf * edge(th)
        x, y = p + rp * r * math.cos(th), q + rq * r * math.sin(th)
        if inside:
            x, y = min(max(x, .6), L - .6), min(max(y, .6), D - .6)
        return x, y, max(0.0, 1 - min(r, 1.0) ** 2)

    area, sc = rp * rq, getattr(k, "rscale", 1.0)
    layers = [(0, .7, max(4, round(area * 5 * sc))), (3, .35, max(2, round(area * 2 * sc))), (1, .9, int((3 + 6 * area) * sc)),
              (2, 1.2, int((1 + 3 * area) * sc))]
    bigw = [0, wts[0] * .6 + wts[1], wts[2], wts[3] * 1.5, wts[4], 0]               # the heap's bulk: chunks, slabs, stones
    pieces = 0
    for layer, reach, cnt in layers:
        for _ in range(cnt):
            th = rnd.uniform(0, 2 * math.pi)
            rf = reach * math.sqrt(rnd.uniform(.05, 1)) if layer in (1, 2) else reach * rnd.uniform(.05, 1) ** .6
            x, y, s = pt(rf, th)
            if not ok(x, y):
                continue
            surf = z0 + h * s ** .8
            big = layer in (0, 3)
            c = rnd.choices(range(6), bigw if big else wts)[0]
            tilt = rnd.uniform(.1, .45 if layer < 2 else .2)
            rot = _rot(rnd.uniform(0, 6.3), rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt))
            if c == 0:                              # whole or half brick
                rings, t = _brick(rnd, .25 if rnd.random() > .3 else .125)
                color_ = mats.get("brick", BRICK)
            elif c == 1:                            # broken brick chunk
                rings, t = _poly(rnd, rnd.uniform(.22, .38) if big else rnd.uniform(.07, .14), rnd.uniform(.16, .26) if big else .08,
                                 5)
                color_ = mats.get("brick", BRICK)
            elif c == 2:                            # plaster slab / lump
                if rnd.random() < .75:
                    rings, t = _poly(rnd, rnd.uniform(.25, .4) if big else rnd.uniform(.12, .22), .05 if big else .035, rnd.randint(4, 5), 1.0)
                else:
                    rings, t = _poly(rnd, .08, .1, 5)
                color_ = mats.get("plaster", PL_INT)
            elif c == 3:                            # tile or slate shard
                if color in (SLATE,) or mats.get("tile") == SLATE:
                    rings, t = _poly(rnd, rnd.uniform(.22, .34) if big else rnd.uniform(.14, .24), .03, rnd.randint(4, 5), 1.0)
                else:
                    rings, t = _tile(rnd, .4 if big else .3, .22 if big else .18)
                color_ = mats["tile"]
            elif c == 4:                            # stone
                rings, t = _poly(rnd, rnd.uniform(.18, .32) if big else rnd.uniform(.07, .12), rnd.uniform(.14, .24), 6, .8)
                color_ = mats.get("stone", STONE)
            else:                                   # short timber piece
                rings, t = _brick(rnd, rnd.uniform(.35, .7))
                rings = [[(x_, y_ * .35, z_ * 1.4) for x_, y_, z_ in r_] for r_ in rings]
                color_ = mats.get("timber", TIMBER)
            z = z0 + t * .5 + (h * s * (.25 if layer == 0 else .55) if big else h * s * .75 + rnd.uniform(0, .06) if layer == 1 else .02)
            _put(k, (x, y, z), rings, rot, color_, tag)
            pieces += 1
    # long timber sticking out of the heap, pointing away from the centre
    nb = {"timber": 3, "tile": 1, "brick": 1, "plaster": 1}[kind] - (1 if rp * rq < .5 else 0)
    for _ in range(max(0, nb) if rnd.random() < .85 else 0):
        th = rnd.uniform(0, 2 * math.pi)
        x0, y0, s0 = pt(rnd.uniform(.05, .3), th)
        ln, up = rnd.uniform(.8, 1.5), rnd.uniform(.2, .55)
        dx, dy = math.cos(th), math.sin(th)
        x1, y1 = x0 + dx * ln * math.cos(up), y0 + dy * ln * math.sin(up) * 1 + 0
        z1 = z0 + h * s0 * .6 + ln * math.sin(up) * rnd.uniform(.5, 1.0)
        if ok(x1, y1) and (not inside or (.6 < x1 < L - .6 and .6 < y1 < D - .6)):
            k.bar((x0, y0, z0 + h * s0 * .55), (x1, y1, z1), rnd.uniform(.1, .16), rnd.uniform(.05, .12), mats.get("timber", TIMBER),
                  up=(0, 0, 1), tag=tag)
            pieces += 1
    # weeds: a tuft of green stems at the edge of some piles
    if rnd.random() < .45:
        th = rnd.uniform(0, 2 * math.pi)
        x, y, _s = pt(rnd.uniform(.75, 1.0), th)
        if ok(x, y):
            for i in range(2):
                st = (rnd.uniform(.04, .07),) * 2
                zl = rnd.uniform(.14, .26)
                rings = [[(-st[0] / 2, -st[1] / 2, 0), (st[0] / 2, -st[1] / 2, 0), (st[0] / 2, st[1] / 2, 0), (-st[0] / 2, st[1] / 2, 0)],
                         [(-st[0] / 2 * .6, -st[1] / 2 * .6, zl), (st[0] / 2 * .6, -st[1] / 2 * .6, zl),
                          (st[0] / 2 * .6, st[1] / 2 * .6, zl), (-st[0] / 2 * .6, st[1] / 2 * .6, zl)]]
                _put(k, (x + rnd.uniform(-.08, .08), y + rnd.uniform(-.08, .08), z0 + .02), rings,
                     _rot(0, rnd.uniform(-.4, .4), rnd.uniform(-.4, .4)), GREEN, tag)
    if col and h > .12:
        k.cbox(p - .72 * rp, p + .72 * rp, q - .72 * rq, q + .72 * rq, z0, z0 + min(h, .3))
        if h > .35:
            k.cbox(p - .4 * rp, p + .4 * rp, q - .4 * rq, q + .4 * rq, z0 + min(h, .3), z0 + min(h * .8, .6))


def plank_wall(k, axis, a0, a1, c, z0, tops, th=.05, w=.36, seed=1, color=TIMBER, tag=None, col=True, skip=()):
    """A wall of vertical board pairs of width w at plane c; tops(i) gives the height of pair i (None = missing)."""
    n = max(1, round((a1 - a0) / w))
    ww = (a1 - a0) / n
    for i in range(n):
        top = tops(i, a0 + ww * i)
        if top is None or top <= z0 + .05:
            continue
        args = (a0 + ww * i + .01, a0 + ww * (i + 1) - .01, c - th / 2, c + th / 2) if axis == "p" else \
               (c - th / 2, c + th / 2, a0 + ww * i + .01, a0 + ww * (i + 1) - .01)
        k.box(*args, z0, top, color, ("z-",) if abs(z0 - F0) < EPS or z0 <= .1 else (), tag)
        if col and i % 2 == 0:
            j = min(i + 1, n - 1)
            top2 = tops(j, 0) or top
            args = (a0 + ww * i, a0 + ww * (j + 1), c - th / 2, c + th / 2) if axis == "p" else \
                   (c - th / 2, c + th / 2, a0 + ww * i, a0 + ww * (j + 1))
            k.cbox(*args, z0, min(top, top2))


def chimney(k, p, q, w, d, z0, z1, color=BRICK, tag=None, cap=True):
    """A square stack with a corbelled cap and a flue notch (cap rim in four boxes)."""
    k.both(p - w / 2, p + w / 2, q - d / 2, q + d / 2, z0, z1, color, tag=tag, skip=("z-",))
    if cap:
        e = .07
        k.box(p - w / 2 - e, p + w / 2 + e, q - d / 2 - e, q + d / 2 + e, z1, z1 + .16, color, tag=tag)
        k.box(p - w / 2 - e / 2, p + w / 2 + e / 2, q - d / 2 - e / 2, q + d / 2 + e / 2, z1 - .12, z1, color, tag=tag)


def door_leaf(k, hp, hq, length, ang, z0, z1, thick, color, tilt=0.0, tag=None):
    """A door leaf hinged at plan point (hp, hq) pointing ang degrees from +p. tilt (degrees, negative = free end drops)
    turns it in its own plane about the upper hinge, so a leaf can hang from one hinge."""
    a = math.radians(ang)
    d, n = (math.cos(a), math.sin(a)), (-math.sin(a) * thick, math.cos(a) * thick)
    pivot = z1 - .25
    t = math.radians(tilt)

    def pt(s, z, off):
        zz = pivot + (z - pivot) * math.cos(t) + s * math.sin(t)
        ss = s * math.cos(t) - (z - pivot) * math.sin(t)
        return (hp + d[0] * ss + n[0] * off, hq + d[1] * ss + n[1] * off, zz)

    ring = lambda off: [pt(0, z0, off), pt(length, z0, off), pt(length, z1, off), pt(0, z1, off)]
    k.loft([ring(0), ring(1)], color, tag)


# ---------------------------------------------------------------- decals in plan coordinates
class Dk:
    """DC.Placer wrapper: walls by plan face. face = 'front' (looks +q, world +y), 'back' (-q), 'left' (looks -p, world +x),
    'right' (+p, world -x). c is the wall plane (q for front/back, p for left/right), a the coordinate along it (p or q)."""

    def __init__(self, placer, L):
        self.p, self.L = placer, L

    @staticmethod
    def _f(face):
        return {"front": "+y", "back": "-y", "left": "+x", "right": "-x"}[face]

    def w(self, name, face, c, a0, a1, z0, z1, **kw):
        if face in ("front", "back"):
            self.p.wall(name, self._f(face), c, self.L - a1, self.L - a0, z0, z1, **kw)
        else:
            self.p.wall(name, self._f(face), self.L - c, a0, a1, z0, z1, **kw)

    def crack(self, name, face, c, a, z, da, dz, **kw):
        if face in ("front", "back"):
            self.p.crack(name, self._f(face), c, self.L - a, z, -da, dz, **kw)
        else:
            self.p.crack(name, self._f(face), self.L - c, a, z, da, dz, **kw)

    def roof(self, name, origin, up, u0, u1, s0, s1, tg=(1, 0, 0), **kw):
        """A decal on a roof plane. origin = plan point (p, q, z) on the plane, up = plan vector up the slope, tg = plan vector
        along the eave. u0..u1 measured along tg, s0..s1 along the slope (not horizontal)."""
        o = Vector((self.L - origin[0], origin[1], origin[2]))
        s = Vector((-up[0], up[1], up[2])).normalized()
        t = Vector((-tg[0], tg[1], tg[2])).normalized()
        n = t.cross(s).normalized()
        if n.z < 0:
            n = -n
        c = o + t * ((u0 + u1) / 2) + s * ((s0 + s1) / 2)
        self.p.add(c, n, s.cross(n), s, u1 - u0, s1 - s0, name, **kw)


# ---------------------------------------------------------------- extra decal painters (kit_decals.apply(extra=...))
def _soot(c):
    """A smoke plume above an opening: near black and wide at the bottom edge (the lintel), thinning and browner towards the
    top, with a frayed edge and a few flecks."""
    W, H = c.w, c.h
    t = c.y / H                                                     # 0 at the top of the quad, 1 at the bottom
    half = (.16 + .34 * t ** .7) * W * (1 + (c.noise(W / 3, H / 2) - .5) * .5)
    m = (np.abs(c.x - W / 2) < half) & (c.y < H - 1) & (c.noise(W / 4, H / 3) > .62 * (1 - t) ** 1.3 - .08)
    fade = np.clip(1 - t, 0, 1)[..., None]
    c.rgb[m] = (np.array((26, 22, 20)) + fade * np.array((50, 40, 32)) + (c.noise(9) - .5)[..., None] * 14)[m]
    c.a |= m
    rng = c.rng
    for _ in range(22):                                             # flecks above the plume
        x, y = W / 2 + rng.normal(0, W * .22), rng.uniform(H * .05, H * .55)
        c.disc(x, y, rng.uniform(1.5, 3.5), (58, 48, 40))


def _lime(c):
    """A patch of white lime plaster still stuck to brick: a squarish, ragged-edged slab with a shaded lower lip."""
    W, H = c.w, c.h
    rng = c.rng
    cx, cy = W / 2 + rng.uniform(-.06, .06) * W, H / 2 + rng.uniform(-.06, .06) * H
    f = (np.abs(c.x - cx) / (W * rng.uniform(.38, .46))) ** 3 + (np.abs(c.y - cy) / (H * rng.uniform(.36, .44))) ** 3
    f += (c.noise(W / 6, H / 6) - .5) * .9 + (c.noise(W / 18, H / 18) - .5) * .35
    m = (f < 1.0) & (c.x > 2) & (c.x < W - 3) & (c.y > 2) & (c.y < H - 3)
    c.put(m, (214, 210, 196))
    c.put(m & (c.noise(W / 5, H / 5) > .62), (200, 196, 182))
    c.put(m & (c.noise(W / 14, H / 14) > .72), (224, 220, 208))
    lip = m & ~np.roll(m, -5, 0)                                    # the plaster's thickness, shaded (image y runs down)
    c.put(lip, (140, 132, 118))
    c.put(m & ~np.roll(m, 4, 1), (176, 170, 154))                   # and its left edge


def _drips_tint(rgbs):
    return lambda c: DC.drips(c, rgbs)


def _rust_run(c):
    """Rust-brown runs under a gutter: a wide wash that breaks into hairlines (dirt colours close to blue-grey plaster)."""
    DC.drips(c, ((150, 112, 92), (160, 120, 98), (138, 104, 86)))


EXTRA = {
    "soot": (192, 256, _soot), "soot2": (256, 256, _soot),
    "lime": (256, 192, _lime), "lime2": (192, 256, _lime),
    "drips_o": (320, 256, _drips_tint(((176, 150, 104), (184, 158, 110), (168, 142, 98)))),
    "rust_run": (320, 256, _rust_run),
    "stain_t": (192, 192, lambda c: DC.stain(c, (118, 62, 48))),
    "stain_t2": (256, 192, lambda c: DC.stain(c, (126, 70, 52))),
    "stain_s": (192, 192, lambda c: DC.stain(c, (66, 72, 80))),
    "stain_s2": (256, 192, lambda c: DC.stain(c, (74, 80, 88))),
    "damp": (256, 128, lambda c: DC.stain(c, (112, 98, 76))),
}


# ---------------------------------------------------------------- build and review
VIEWS = (("left", (1, 0, 0)), ("front", (0, 1, 0)), ("rear", (0, -1, 0)), ("top", (0, .001, 1)),
         ("hero", (-1, 1.3, .7)), ("hero2", (1, -1.3, .7)))


def _compose(out_id, mod, hidden, decals):
    C.clear()
    T.TILE = 2.0
    kit = mod.make(hidden)
    vis, col = kit.objects(out_id)
    for f in mod.PRE:
        f()
    T.apply(vis, mod.SKIN_OF, WORK)
    for f in mod.POST:
        f(vis)
    if decals:
        DC.apply(vis, out_id, WORK, mod.damage, extra={**EXTRA, **getattr(mod, "DECALS", {})}, verbose=decals == "verbose")
    return kit, vis, col


def build(out_id, mod):
    """Builds, textures, decals, exports (blend, glb, previews) and renders the review views of one house."""
    kit, vis, col = _compose(out_id, mod, (), "verbose")
    os.makedirs(WORK, exist_ok=True)
    tris, lo, hi = C.stats()
    bounds = (lo, hi)
    C.finish(out_id, "kit", hero=(-1, 1.3, .7))
    gd = os.path.join(ROOT, "assets", "source", "kit", ".gdignore")
    if not os.path.exists(gd):
        open(gd, "w").close()
    col.data.calc_loop_triangles()
    print("COLLISION", out_id, "boxes", kit.ncol, "tris", len(col.data.loop_triangles))
    for o in bpy.data.objects:
        if o.name.endswith("-colonly"):
            o.hide_render = True
    for tag, d in VIEWS:
        render_view(os.path.join(WORK, f"{out_id}_{tag}.png"), d, bounds, res=1100)
    return bounds


def review(out_id, mod, bounds):
    """Floor-plan cut (roof and upper floor hidden), inside view, and the collision mesh alone."""
    for tag, hidden, d, deco in (("plan", {"roof", "upper", "plan"}, (0, .001, 1), False),
                                 ("inside", {"roof", "front"}, (-.45, 1, 1.1), True),
                                 ("inside2", {"roof", "front", "upper"}, (.5, 1, .9), True)):
        kit, vis, col = _compose(out_id, mod, hidden, deco)
        col.hide_render = True
        render_view(os.path.join(WORK, f"{out_id}_{tag}.png"), d, bounds, res=1100)
    for tag, d in (("col_plan", (0, .001, 1)), ("col_hero", (-1, 1.3, .7))):
        C.clear()
        kit = mod.make(())
        vis, col = kit.objects(out_id)
        vis.hide_render = True
        render_view(os.path.join(WORK, f"{out_id}_{tag}.png"), d, bounds, res=1100, single=True)
