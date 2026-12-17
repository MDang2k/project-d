"""kit_border_house_ruin_b: the burnt-out brick house, 13 x 10 m (see tools/build_kit_village.py).

Plan coordinates as in kit_customs_lib (p along the long axis as the front view shows it, q from the back wall to the
front wall). A roofless shell of bare red-brown brick, 0.35 m walls, soot above every opening. The front wall (q = 10) stands
full height with a doorway and two windows; the left end wall is full height at the front with a window and steps down
towards the rear; the right end wall is broken down in a stepped line; the rear wall stands to 3 m on the left and breaks
down to 1 m on the right, with a big hole. A tall chimney stack stands against the middle of the rear wall (5.5 m).
Inside: remains of brick partitions (four room outlines), charred floor-beam stubs at 2.6 m, a cellar stair going down
through an opening in the floor, heaps of brick and burnt timber.
"""
from kit_village_lib import *  # noqa: F401,F403
from kit_village_lib import Kit, Dk

L, D = 13.0, 10.0
CELLAR = -2.15
SKIN_OF = {c: SKIN[c] for c in (BRICK, CHARRED, STONE, ASH, PL_INT)}
PRE, POST = (lambda: make_skins(brick=(146, 82, 62), mortar=(176, 166, 148)),), (reuv_world,)

FRONT_TOP = [(0, 12.1, 3.0), (12.1, 12.6, 2.2), (12.6, 13, 1.7)]
FRONT_OPS = [(1.9, 3.1, SILL, HEAD), (5.6, 6.6, F0, DOOR_T), (9.2, 10.4, SILL, HEAD)]
BACK_TOP = [(0, 7.6, 3.0), (7.6, 8.4, 2.6), (8.4, 10.7, 2.4), (10.7, 11.4, 1.9), (11.4, 12.2, 1.4), (12.2, 13, 1.0)]
BACK_OPS = [(8.9, 10.5, .8, 2.15)]
LEFT_TOP = [(TW, .7, 3.0), (.7, 1.8, 1.0), (1.8, 2.6, 1.4), (2.6, 3.4, 2.0), (3.4, 4.2, 2.6), (4.2, D - TW, 3.0)]
LEFT_OPS = [(6.4, 7.6, SILL, HEAD)]
RIGHT_TOP = [(TW, 2.5, 1.0), (2.5, 3.4, 1.4), (3.4, 4.3, 1.9), (4.3, 5.2, 2.4), (5.2, D - TW, 3.0)]
RIGHT_OPS = [(7.0, 8.2, SILL, HEAD)]
HOLE = (6.9, 8.2, 4.5, 7.9)                      # cellar stair opening in the floor (p0, p1, q0, q1)


def envelope(k):
    k.tag = None
    p0, p1, q0, q1 = HOLE
    for rect in ((0, p0, 0, D), (p1, L, 0, D), (p0, p1, 0, q0), (p0, p1, q1, D)):        # ground slab round the stair opening
        k.both(*rect, 0, F0, ASH)
    ragged(k, "p", 0, L, 0, TW, F0, BACK_TOP, BACK_OPS, BRICK)
    ragged(k, "q", TW, D - TW, 0, TW, F0, LEFT_TOP, LEFT_OPS, BRICK)
    ragged(k, "q", TW, D - TW, L - TW, L, F0, RIGHT_TOP, RIGHT_OPS, BRICK)
    k.tag = "front"
    ragged(k, "p", 0, L, D - TW, D, F0, FRONT_TOP, FRONT_OPS, BRICK, "front")
    k.tag = None
    for axis, c0, c1, ops, out, tag in (("p", D - TW, D, FRONT_OPS, 1, "front"), ("q", 0, TW, LEFT_OPS, -1, None),
                                        ("q", L - TW, L, RIGHT_OPS, 1, None)):
        for a0, a1, zb, zt in ops:
            lintel(k, axis, a0, a1, c0, c1, zt, CHARRED, tag, h=.18, ext=.14)
            if zb > F0:
                sill(k, axis, a0, a1, c0, c1, zb, STONE, out, tag, ext=.08)
    k.tag = "front"
    k.box(5.3, 6.9, D, D + .45, 0, F0, STONE, tag="front")                       # door step
    k.tag = None
    # beam stubs sticking out of the inner faces at 2.6 m (only where the wall still reaches that high)
    for p in [1.0 + 1.05 * i for i in range(11)]:
        if not any(a - .2 < p < b + .2 for a, b, zb, zt in FRONT_OPS):
            k.box(p - .07, p + .07, D - TW - .3, D - TW, 2.5, 2.72, CHARRED, tag="front")
    for p in (.9, 2.0, 3.0, 4.1, 5.0, 7.0):
        k.box(p - .07, p + .07, TW, TW + .3, 2.5, 2.72, CHARRED)
    for q in (4.7, 5.8, 8.0, 9.0):
        k.box(TW, TW + .3, q - .07, q + .07, 2.5, 2.72, CHARRED)
    for q in (5.6, 6.7, 8.5, 9.3):
        k.box(L - TW - .3, L - TW, q - .07, q + .07, 2.5, 2.72, CHARRED)


def cellar(k):
    """A stair shaft in the floor, lined with stone, 12 steps down to a landing at CELLAR (below the ground slab)."""
    k.tag = None
    p0, p1, q0, q1 = HOLE
    n = 12
    rise, tread = (F0 - CELLAR) / n, (q1 - q0 - .3) / n
    k.both(p0 - .2, p1 + .2, q0 - .2, q1 + .2, CELLAR - .2, CELLAR, STONE)
    for i in range(n):
        k.box(p0, p1, q1 - tread * (i + 1), q1 - tread * i, CELLAR, F0 - rise * (i + 1), STONE, skip=("z-",))
    k.ramp(((p0 + p1) / 2, q1, F0), ((p0 + p1) / 2, q0 + .3, CELLAR), p1 - p0, .15)
    for rect in ((p0 - .2, p0, q0 - .2, q1 + .2), (p1, p1 + .2, q0 - .2, q1 + .2), (p0, p1, q0 - .2, q0), (p0, p1, q1, q1 + .2)):
        k.both(*rect, CELLAR, F0, STONE, skip=("z-",))


def chimney_stack(k):
    k.tag = None
    k.wall("p", 5.55, 7.25, TW, 1.1, F0, 3.0, [(6.05, 6.75, F0, 1.3)], BRICK, col=True, skip=("z-",))            # breast with the hearth
    k.box(6.0, 6.8, TW, 1.12, 1.3, 1.4, STONE)                                                                     # hearth lintel stone
    chimney(k, 6.4, .48, .9, .95, 3.0, 5.4, BRICK)


def partitions(k):
    k.tag = None
    for axis, c, a0, a1, prof in (
            ("q", 4.1, TW, 3.6, [(TW, 2.0, 2.4), (2.0, 3.6, 1.5)]),
            ("q", 8.2, TW, 3.4, [(TW, 1.4, 1.9), (1.4, 3.4, 1.2)]),
            ("p", 4.25, 6.5, 10.6, [(6.5, 8.5, 1.6), (8.5, 10.6, 1.1)]),
            ("p", 5.2, 2.6, 5.4, [(2.6, 3.8, 1.3), (3.8, 5.4, .9)]),
            ("q", 4.0, 4.2, 6.4, [(4.2, 5.2, 1.0), (5.2, 6.4, .6)]),
            ("q", 4.1, 8.2, D - TW, [(8.2, 9.65, 1.3)]),
            ("q", 8.2, 8.4, D - TW, [(8.4, 9.0, 1.7), (9.0, 9.65, 1.1)]),
            ("p", 5.3, 10.8, L - TW, [(10.8, 11.6, 1.3), (11.6, 12.65, .9)]),
            ("p", 5.5, TW, 1.8, [(TW, 1.0, 1.8), (1.0, 1.8, 1.2)])):
        ragged(k, axis, a0, a1, c - .125, c + .125, F0, prof, [], BRICK)


def debris(k):
    k.tag = None
    for i, (p, q, rp, rq, h, c) in enumerate((
            (1.5, 8.3, 1.7, 1.4, .95, BRICK), (11.5, 1.8, 1.6, 1.4, .9, BRICK), (9.6, 7.1, 1.1, 1.0, .45, BRICK),
            (3.6, 2.6, 1.1, .9, .4, BRICK), (6.5, 2.6, .8, .7, .35, CHARRED), (11.0, 6.6, .9, .8, .3, BRICK),
            (4.2, 7.2, .9, .8, .3, BRICK), (2.0, 4.0, .8, .7, .25, CHARRED), (10.6, 3.6, .8, .7, .3, CHARRED))):
        mound(k, p, q, rp, rq, h, c, 20 + i)
    for i, (p, q, rp, rq, h, c) in enumerate((
            (-.9, 1.3, 1.0, 1.4, .6, BRICK), (13.9, 1.5, 1.1, 1.5, .6, BRICK), (13.8, 4.5, .8, 1.0, .4, BRICK),
            (-.7, 3.8, .7, .9, .35, BRICK), (13.4, 10.8, 1.0, .8, .45, BRICK), (7.5, -.9, 1.2, .8, .45, BRICK),
            (11.4, -.8, 1.0, .7, .5, BRICK))):
        mound(k, p, q, rp, rq, h, c, 50 + i, z0=0)
    # charred timber: leaning and fallen beams on the heaps, joists standing against the partitions
    for a, b, w, t in (((.8, 7.6, .45), (3.2, 9.0, 1.1), .14, .2), ((.6, 9.0, .5), (2.8, 7.4, 1.0), .12, .18),
                       ((1.3, 8.8, .9), (2.4, 7.9, .3), .12, .16),
                       ((10.6, 2.6, .4), (12.7, 1.2, 1.0), .14, .2), ((10.9, 1.1, .6), (12.4, 2.8, .4), .12, .18),
                       ((11.9, .8, 1.0), (12.6, 3.0, .25), .12, .16),
                       ((.9, 5.9, .2), (3.9, 5.2, 1.25), .12, .2), ((4.6, 3.1, .2), (8.0, 3.6, 1.4), .12, .2),
                       ((8.4, 7.6, .2), (9.9, 5.0, .9), .12, .18), ((5.2, 8.9, .2), (7.6, 9.3, .3), .12, .18),
                       ((2.0, 2.0, .2), (2.5, 4.4, .5), .12, .18), ((9.0, 8.7, .2), (11.8, 8.0, .25), .12, .18)):
        k.bar(a, b, w, t, CHARRED, up=(0, 0, 1))
    # a few loose bricks
    rnd = random.Random(3)
    for _ in range(9):
        p, q = rnd.uniform(.8, 12.0), rnd.uniform(.8, 9.0)
        a = rnd.uniform(0, 3)
        k.bar((p, q, F0 + .04), (p + .22 * math.cos(a), q + .22 * math.sin(a), F0 + .04), .11, .07, BRICK)


def make(hidden=()):
    k = Kit(L, D, hidden, floors=(F0,))
    k.mats = dict(brick=BRICK, plaster=PL_INT, tile=None, timber=CHARRED, stone=STONE, base=CHARRED)
    k.rscale = .75
    k.avoid = [(HOLE[0] - .15, HOLE[1] + .15, HOLE[2] - .15, HOLE[3] + .15)]     # no debris falls into the cellar opening
    envelope(k)
    cellar(k)
    chimney_stack(k)
    partitions(k)
    debris(k)
    return k


DECALS = {}


def damage(p):
    d = Dk(p, L)
    W, C = d.w, d.crack
    low, top = .2, 2.97
    # --- front wall, outside (q = 10): soot over the openings, lime patches low down, moss at the foot, two cracks
    W("soot2", "front", D, 1.6, 3.4, 2.45, top)
    W("soot2", "front", D, 5.3, 6.9, 2.45, top)
    W("soot2", "front", D, 9.0, 10.8, 2.45, top, mirror=True)
    W("soot", "front", D, 3.6, 4.8, 1.8, top)
    W("lime", "front", D, .4, 1.6, low, 1.35)
    W("lime2", "front", D, 3.6, 4.6, low, 1.5)
    W("lime", "front", D, 7.2, 8.6, low, 1.4, mirror=True)
    W("lime2", "front", D, 10.8, 11.8, low, 1.3)
    W("moss", "front", D, .3, 1.8, low, .75)
    W("moss", "front", D, 7.1, 8.7, low, .7, mirror=True)
    W("moss", "front", D, 10.7, 12.0, low, .65)
    C("crack_a", "front", D, 3.3, 1.0, 1.5, -.7)
    C("crack_b", "front", D, 8.9, 2.0, -1.2, -.9)
    # --- front wall, inside (q = 9.65)
    W("soot", "back", D - TW, 1.7, 3.3, 2.46, top)
    W("soot", "back", D - TW, 5.3, 6.9, 2.46, top)
    W("soot", "back", D - TW, 9.0, 10.6, 2.46, top)
    W("lime2", "back", D - TW, 4.3, 5.1, .3, 1.7)
    W("lime", "back", D - TW, 7.0, 8.0, .6, 1.6)
    W("moss", "back", D - TW, 10.8, 12.0, low, .6)
    # --- back wall, outside (q = 0)
    W("soot2", "back", 0, .4, 2.0, 2.2, top)
    W("soot2", "back", 0, 2.4, 4.2, 2.2, top, mirror=True)
    W("lime", "back", 0, .4, 1.6, low, 1.3)
    W("lime2", "back", 0, 4.4, 5.4, low, 1.5)
    W("lime", "back", 0, 11.6, 12.9, .45, .95)
    W("moss", "back", 0, 2.2, 3.8, low, .7)
    C("crack_a", "back", 0, 5.2, 2.3, -1.2, -1.0)
    # --- back wall inside (q = .35) and the chimney breast
    W("soot", "front", TW, 3.12, 3.95, 1.5, 2.45)
    W("soot", "front", 1.1, 5.95, 6.85, 1.45, top)                        # on the breast
    W("lime", "front", TW, .5, 1.7, .3, 1.5)
    W("lime2", "front", TW, 3.2, 3.9, .3, 1.7)
    # --- left end wall
    W("soot2", "left", 0, 6.2, 7.8, 2.45, top)
    W("soot", "left", 0, 8.4, 9.6, 1.8, top)
    W("lime", "left", 0, 4.4, 5.8, low, 1.35)
    W("lime2", "left", 0, 8.4, 9.5, low, 1.4)
    W("moss", "left", 0, 4.3, 6.0, low, .65)
    W("lime2", "left", 0, 2.65, 3.35, .3, 1.8)
    W("soot", "right", TW, 6.3, 7.7, 2.46, top)
    W("lime", "right", TW, 4.45, 5.3, .3, 1.5)
    W("lime2", "right", TW, 8.2, 9.3, 1.0, 1.9)
    # --- right end wall
    W("soot2", "right", L, 6.8, 8.4, 2.45, top)
    W("lime", "right", L, 5.4, 6.6, low, 1.4)
    W("lime2", "right", L, 8.6, 9.5, low, 1.3)
    W("moss", "right", L, 5.4, 6.7, low, .7)
    W("soot", "left", L - TW, 6.9, 8.3, 2.46, top)
    W("lime", "left", L - TW, 5.6, 6.6, .3, 1.5)
    W("lime2", "left", L - TW, 8.6, 9.5, .3, 1.5)
