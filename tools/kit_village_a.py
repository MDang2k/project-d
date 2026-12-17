"""kit_border_house_ruin_a: the ruined farmhouse, 14 x 10 m (see tools/build_kit_village.py).

Plan coordinates as in kit_customs_lib: p along the long axis as the front view shows it (left to right), q from the back
wall (0) to the front wall (D). Plastered brick, one storey and attic, gable roof of clay tiles (ridge along p at q = 5,
z = 6.5). The left half of the roof is still on, the right two thirds are down to bare rafters; the left gable is half
timber, the right gable wall is broken down to about 1.5 m. Plan: hall in the middle (stair to the attic against its left
wall), kitchen (stove) front left, living room front right, two small rooms at the back, a lean-to shed on the rear wall.
The chimney stack stands on the junction of the left hall wall and the cross wall of the left rooms.
"""
from kit_village_lib import *  # noqa: F401,F403
from kit_village_lib import Kit, Dk

L, D = 14.0, 10.0
ATT = 3.05                       # attic floor top (slab 0.2 thick under it)
WALL_TOP = 3.0
RIDGE_Q, RIDGE_Z = 5.0, 6.5
SLOPE = (RIDGE_Z - WALL_TOP) / RIDGE_Q            # 0.7
EAVE = -0.4
Z_EAVE = WALL_TOP + SLOPE * EAVE                  # 2.72
RTH = .10                                         # tile slab thickness
PA = -0.3                                         # roof overhang at the left gable
SKIN_OF = {c: SKIN[c] for c in (PL_OCH, PL_INT, BRICK, TIMBER, TILE, STONE, PLANK, ASH, CHARRED)}
PRE, POST = (make_skins,), (reuv_world,)

# ragged tops (start, end, height)
FRONT_TOP = [(0, 11.2, 3.0), (11.2, 12.1, 2.3), (12.1, 12.9, 1.8), (12.9, 14, 2.6)]
BACK_TOP = [(0, 11.0, 3.0), (11.0, 12.2, 2.4), (12.2, 13.2, 1.7), (13.2, 14, 2.7)]
RIGHT_TOP = [(0, 2.4, 2.4), (2.4, 4.2, 1.8), (4.2, 6.8, 1.5), (6.8, 8.4, 2.1), (8.4, 10, 2.7)]
FRONT_OPS = [(2.2, 3.4, SILL, HEAD), (9.2, 10.4, SILL, HEAD), (6.5, 7.5, F0, DOOR_T)]
BACK_OPS = [(1.8, 3.0, SILL, HEAD), (4.0, 5.0, F0, DOOR_T)]
# tile roof: front slope rows from the eave up (end of the tiled area along p), back slope likewise
FRONT_ROWS = [6.4, 6.0, 7.1, 6.8, 8.0, 7.4, 8.6, 8.2]
BACK_ROWS = [6.6, 5.8, 6.2, 5.4, 5.0, 4.6, 4.2, 4.8]
CH = (5.3, 4.7)                                   # chimney stack centre


def zq(q):
    """Roof top surface height at plan q."""
    return WALL_TOP + SLOPE * (q if q <= RIDGE_Q else D - q)


# ---------------------------------------------------------------- envelope
def envelope(k):
    k.tag = None
    k.both(0, L, 0, D, 0, F0, STONE)                                         # plinth
    k.tag = "front"
    ragged(k, "p", 0, L, D - TW, D, F0, FRONT_TOP, FRONT_OPS, PL_OCH, "front")
    k.tag = None
    ragged(k, "p", 0, L, 0, TW, F0, BACK_TOP, BACK_OPS, PL_OCH)
    k.wall("q", TW, D - TW, 0, TW, F0, 3.0, [], PL_OCH, col=True, skip=("z-",))                  # left gable, lower wall
    ragged(k, "q", TW, D - TW, L - TW, L, F0, RIGHT_TOP, [], PL_OCH)                          # right gable wall, broken down
    # stone band round the foot (outside), cut at the doors
    for axis, c0, c1, ops in (("p", D, D + .06, [(6.4, 7.6, 0, .6)]), ("p", -.06, 0, [(3.9, 5.1, 0, .6)])):
        k.tag = "front" if c0 == D else None
        k.wall(axis, 0, L, c0, c1, 0, .55, ops, STONE, skip=("z-",))
    k.tag = None
    k.wall("q", 0, D, -.06, 0, 0, .55, [], STONE, skip=("z-",))
    k.wall("q", 0, D, L, L + .06, 0, .55, [], STONE, skip=("z-",))
    # window and door trim (front)
    k.tag = "front"
    for a0, a1, zb, zt in FRONT_OPS:
        lintel(k, "p", a0, a1, D - TW, D, zt, TIMBER, "front", h=.18, ext=.12)
        if zb > F0:
            sill(k, "p", a0, a1, D - TW, D, zb, STONE, 1, "front")
    for a0, a1, zb, zt in BACK_OPS:
        lintel(k, "p", a0, a1, 0, TW, zt, TIMBER, None, h=.18, ext=.12)
        if zb > F0:
            sill(k, "p", a0, a1, 0, TW, zb, STONE, -1, None)
    # shutters: one open and one hanging on each front window, the plank door on one hinge
    door_leaf(k, 2.1, D + .02, .6, 75, SILL, HEAD, .04, TIMBER, 0, "front")
    door_leaf(k, 3.5, D + .02, .6, 118, SILL, HEAD, .04, TIMBER, -14, "front")
    door_leaf(k, 9.1, D + .02, .6, 70, SILL, HEAD, .04, TIMBER, -9, "front")
    door_leaf(k, 10.5, D + .02, .6, 160, SILL, HEAD - .1, .04, TIMBER, 0, "front")
    door_leaf(k, 6.5, D + .1, 1.0, 17, F0 + .02, DOOR_T, .05, TIMBER, -9, "front")
    k.tag = None
    k.leaf(4.0, -.02, 1.0, -160, F0 + .02, DOOR_T, .04, TIMBER)           # the rear door stands open
    # steps
    k.tag = "front"
    k.box(6.1, 7.9, D, D + .55, 0, F0, STONE, tag="front")
    k.box(6.3, 7.7, D + .55, D + .95, 0, .08, STONE, tag="front")
    k.tag = None
    k.box(3.7, 5.3, -.5, 0, 0, F0, STONE)
    # downpipes
    for p, q in ((.3, D + .04), (13.5, -.04)):
        k.tube((p, q, 2.9), (p, q, .15), .05, METAL_D, 4, tag="front" if q > 0 else None)


def floors(k):
    k.tag = None
    for p0, p1, q0, q1 in ((TW, 5.3, 4.8, D - TW), (TW, 5.3, TW, 4.6), (8.7, 13.65, TW, 4.6)):          # plank floors
        k.box(p0, p1, q0, q1, F0, F0 + .03, PLANK)


def partitions(k):
    k.tag = None
    top = ATT - .2
    ragged(k, "q", TW, D - TW, 5.2, 5.4, F0, [(TW, 9.65, top)], [(.7, 1.7, F0, DOOR_T), (7.0, 8.0, F0, DOOR_T)], PL_INT)
    ragged(k, "q", TW, D - TW, 8.6, 8.8, F0, [(TW, 3.5, top), (3.5, 5.2, 1.6), (5.2, 9.65, 2.2)],
           [(1.0, 2.0, F0, DOOR_T), (6.5, 7.5, F0, DOOR_T)], PL_INT)
    ragged(k, "p", TW, 5.2, 4.6, 4.8, F0, [(TW, 5.2, top)], [(2.2, 3.2, F0, DOOR_T)], PL_INT)
    ragged(k, "p", 8.8, L - TW, 4.6, 4.8, F0, [(8.8, 10.5, 2.2), (10.5, 11.8, 1.2), (11.8, 13.65, .9)],
           [(9.2, 10.2, F0, DOOR_T)], PL_INT)
    for a0, a1, c0, c1 in ((.7, 1.7, 5.2, 5.4), (7.0, 8.0, 5.2, 5.4), (2.2, 3.2, 4.6, 4.8)):                  # door heads
        lintel(k, "q" if c0 == 5.2 else "p", a0, a1, c0, c1, DOOR_T, TIMBER, h=.14, ext=.08)


def chimney_stack(k):
    k.tag = None
    p, q = CH
    k.both(p - .45, p + .45, q - .45, q + .45, F0, ATT - .2, BRICK, skip=("z-",))
    k.tag = "roof"
    chimney(k, p, q, .9, .9, ATT - .2, 7.9, BRICK, "roof")


def gable_left(k):
    """The half-timber gable (p = 0): plaster infill with a timber frame outside, attic window in the triangle."""
    k.tag = "roof"
    e = .09                                           # inset so the sloped edges sit under the roof slab, not in its surface
    prism(k, [(e, WALL_TOP), (D - e, WALL_TOP), (7.714 - e, 4.6), (2.286 + e, 4.6)], 0, TW, PL_OCH, "roof")
    prism(k, [(2.286 + e, 4.6), (4.55, 4.6), (4.55, 5.5), (3.571 + e, 5.5)], 0, TW, PL_OCH, "roof")
    prism(k, [(5.45, 4.6), (7.714 - e, 4.6), (6.429 - e, 5.5), (5.45, 5.5)], 0, TW, PL_OCH, "roof")
    prism(k, [(3.571 + e, 5.5), (6.429 - e, 5.5), (5.0, RIDGE_Z - .06)], 0, TW, PL_OCH, "roof")
    for q0, q1, z0, z1 in ((1.2, 8.8, 3.0, 3.8), (2.3, 7.7, 3.8, 4.6), (3.45, 4.55, 4.6, 5.4), (5.45, 6.55, 4.6, 5.4),
                           (4.45, 5.55, 5.5, 6.1)):           # boxes inside the triangle, round the attic window
        k.cbox(0, TW, q0, q1, z0, z1)
    k.box(-.05, TW, 4.52, 5.48, 4.52, 4.6, TIMBER, tag="roof")                    # attic window: sill and head
    k.box(-.05, TW, 4.52, 5.48, 5.5, 5.58, TIMBER, tag="roof")
    # timber frame on the outside face
    k.tag = None
    for q in (.2, 1.55, 3.0, 5.0, 7.0, 8.45, 9.8):
        k.box(-.06, 0, q - .07, q + .07, F0, WALL_TOP, TIMBER)
    for z0, h in ((F0, .16), (1.45, .12), (2.3, .12), (2.85, .2)):
        k.box(-.06, 0, 0, D, z0, z0 + h, TIMBER)
    for (qa, za), (qb, zb) in (((.2, 1.5), (1.55, 2.3)), ((9.8, 1.5), (8.45, 2.3)),
                               ((.2, 2.3), (1.55, 2.85)), ((9.8, 2.3), (8.45, 2.85))):
        k.bar((-.03, qa, za), (-.03, qb, zb), .1, .06, TIMBER, up=(1, 0, 0))
    k.tag = "roof"
    k.box(-.06, 0, 4.93, 5.07, WALL_TOP, 6.3, TIMBER, tag="roof")
    for z in (4.4, 3.7):
        h = (RIDGE_Z - z) / SLOPE
        k.box(-.06, 0, 5 - h + .1, 5 + h - .1, z, z + .1, TIMBER, tag="roof")
    k.bar((-.03, 2.3, 4.5), (-.03, 4.0, 5.6), .1, .06, TIMBER, up=(1, 0, 0))
    k.bar((-.03, 7.7, 4.5), (-.03, 6.0, 5.6), .1, .06, TIMBER, up=(1, 0, 0))


# ---------------------------------------------------------------- roof
def surf(q):
    """(q, z) on the roof top surface for a plan q (front slope for q > 5, back slope for q < 5)."""
    return q, zq(q)


def roof(k):
    k.tag = "roof"
    rows = 8
    for side, ends in (("front", FRONT_ROWS), ("back", BACK_ROWS)):
        qe, qr = (D - EAVE, RIDGE_Q) if side == "front" else (EAVE, RIDGE_Q)
        for i in range(rows):
            t0, t1 = i / rows, (i + 1) / rows
            q0, q1 = qe + (qr - qe) * t0, qe + (qr - qe) * t1
            pe = ends[i]
            slab(k, [(PA, q0, zq(q0)), (pe, q0, zq(q0)), (pe, q1, zq(q1)), (PA, q1, zq(q1))], RTH, TILE, "roof")
    # ridge cap on the tiled part, bargeboard along the left gable edge
    k.box(PA, 4.4, 4.92, 5.08, RIDGE_Z - .02, RIDGE_Z + .1, TILE, tag="roof")
    k.box(6.4, 11.2, D - TW + .02, D - .02, WALL_TOP, WALL_TOP + .12, TIMBER, tag="roof")          # wall plates left bare
    k.box(5.8, 11.0, .02, TW - .02, WALL_TOP, WALL_TOP + .12, TIMBER, tag="roof")
    for qa, qb in ((EAVE, RIDGE_Q), (D - EAVE, RIDGE_Q)):
        k.bar((PA + .02, qa, zq(qa) - .24), (PA + .02, qb, zq(qb) - .24), .2, .05, TIMBER, up=(1, 0, 0), tag="roof")
    # roof collision: the tiled area as two sloped slabs (the broken edge is approximated by its mean)
    k.ramp((2.85, D - EAVE, Z_EAVE), (2.85, RIDGE_Q, RIDGE_Z), 6.3)
    k.ramp((2.55, EAVE, Z_EAVE), (2.55, RIDGE_Q, RIDGE_Z), 5.7)
    # bare rafters over the collapsed part: (p, side, share of the slope still there, lean along p)
    rafters = [(6.3, 1, 1.0, 0), (7.2, 1, .85, .2), (8.1, 1, 1.0, 0), (9.0, 1, .6, .0), (9.9, 1, .9, -.15), (10.8, 1, 1.0, 0),
               (11.7, 1, .45, 0), (12.6, 1, .8, .1), (13.5, 1, .55, 0),
               (5.7, -1, 1.0, 0), (6.6, -1, .9, 0), (7.5, -1, 1.0, .15), (8.4, -1, .7, 0), (9.3, -1, 1.0, 0), (10.2, -1, .5, -.1),
               (11.1, -1, .95, 0), (12.0, -1, .6, .2), (12.9, -1, 1.0, 0)]
    for p, side, share, lean in rafters:
        qe = D - EAVE if side > 0 else EAVE
        q1 = qe + (RIDGE_Q - qe) * share
        k.bar((p, qe, Z_EAVE - .2), (p + lean, q1, zq(q1) - .2), .1, .16, TIMBER, tag="roof")
    for side, p0, p1 in ((1, 6.3, 13.5), (-1, 5.7, 12.9)):                           # purlins
        qm = D - 1.3 if side > 0 else 1.3
        k.bar((p0, qm, zq(qm) - .22), (p1 - 3.2, qm, zq(qm) - .22), .09, .14, TIMBER, up=(0, 1, 0), tag="roof")
        k.bar((p1 - 2.0, qm, zq(qm) - .22), (p1, qm, zq(qm) - .22), .09, .14, TIMBER, up=(0, 1, 0), tag="roof")
    k.bar((6.8, 5.0, RIDGE_Z - .14), (12.2, 5.0, RIDGE_Z - .14), .12, .16, TIMBER, up=(0, 1, 0), tag="roof")


def attic(k):
    k.tag = "upper"
    k.both(TW, 5.2, TW, D - TW, ATT - .2, ATT, PLANK)
    k.both(5.2, 8.8, TW, 2.4, ATT - .2, ATT, PLANK)
    for q in (.6, 1.3, 2.0, 2.7, 3.4, 4.1, 5.0, 6.0, 7.2, 8.6):                      # joists hanging over the collapsed part
        far = 13.65 - (q * 1.3) % 2.5
        k.box(8.8, far, q - .06, q + .06, ATT - .3, ATT - .12, TIMBER, tag="upper")
    k.bar((8.9, 2.8, ATT - .1), (11.6, 3.9, 1.3), .14, .08, TIMBER, up=(0, 0, 1), tag="upper")      # a fallen board
    k.bar((9.6, 8.7, ATT - .1), (12.4, 7.0, 1.0), .14, .08, TIMBER, up=(0, 0, 1), tag="upper")


def stair(k):
    k.tag = None
    n, rise, tread = 15, 3.0 / 15, .24
    qb = 6.0
    for i in range(n):
        k.box(5.5, 6.5, qb - tread * (i + 1), qb - tread * i, F0, F0 + rise * (i + 1) - .0, PLANK, skip=("z-",))
    k.ramp((6.0, qb, F0), (6.0, qb - tread * n, ATT), 1.0, .15)


def shed(k):
    k.tag = None
    P0, P1, QE = 6.4, 11.6, -2.3
    k.box(P0, P1, QE, 0, 0, .08, STONE)
    for p, q in ((P0 + .1, QE + .1), (P1 - .1, QE + .1), (9.0, QE + .1)):
        post(k, p, q, .08, 2.05 + (.1 if p == 9.0 else 0), .16, TIMBER, col=True)
    rnd = random.Random(4)
    for p in (P0 + .02, P1 - .02):                                                    # plank sides, ragged
        plank_wall(k, "q", QE, 0, p, .08, lambda i, a, rnd=rnd: None if rnd.random() < .15 else
                   2.35 - .55 * (-a / 2.3) + rnd.uniform(-.25, .25) - (.5 if i % 4 == 3 else 0), seed=2)
    rnd2 = random.Random(9)
    plank_wall(k, "p", P0, 8.0, QE + .02, .08, lambda i, a: None if i in (2, 3) else 1.5 + rnd2.uniform(0, .5), w=.4)
    # sagging roof: near half follows the wall, far half drops
    zn, zf, zm = 2.8, 2.0, 2.45
    slab(k, [(P0 - .15, 0, zn), (P1 + .15, 0, zn), (P1 + .15, QE / 2, zm), (P0 - .15, QE / 2, zm)], .08, TIMBER)
    slab(k, [(P0 - .15, QE / 2, zm), (P1 + .15, QE / 2, zm), (P1 + .15, QE - .15, zf), (P0 - .15, QE - .15, zf)], .08, TIMBER)
    k.ramp((9.0, 0, zn), (9.0, QE / 2, zm), 5.5, .12)
    k.ramp((9.0, QE / 2, zm), (9.0, QE - .15, zf), 5.5, .12)


# ---------------------------------------------------------------- furniture, rubble, debris
def interior(k):
    k.tag = None
    k.both(4.2, 5.0, 5.15, 5.75, F0, F0 + .95, STONE)                          # kitchen stove against the chimney
    k.box(4.3, 4.9, 5.25, 5.65, F0 + .95, F0 + 1.0, TIMBER)
    k.both(.4, .95, 5.3, 7.4, F0, F0 + .9, TIMBER)                              # sink counter
    k.both(1.3, 2.5, 6.6, 7.5, F0, F0 + .75, TIMBER)                            # kitchen table, chair
    k.box(2.7, 3.15, 6.8, 7.25, F0, F0 + .45, TIMBER)
    k.both(.5, 1.6, .6, 2.6, F0, F0 + .45, TIMBER)                              # bed frame, back left
    k.both(10.2, 11.5, 7.0, 8.0, F0, F0 + .75, TIMBER)                          # table in the living room
    k.box(11.8, 12.3, 5.4, 6.0, F0, F0 + .5, TIMBER)
    k.box(10.0, 12.2, 5.6, 5.9, F0, F0 + .3, TIMBER)
    # rubble in the collapsed right half: bricks and tiles
    for i, (p, q, rp, rq, h, c) in enumerate(((12.6, 7.6, 1.5, 1.3, .8, BRICK), (11.2, 2.5, 1.3, 1.1, .55, TILE),
                                              (9.7, 7.6, 1.0, 1.0, .45, TILE), (12.9, 2.2, 1.0, .9, .5, BRICK),
                                              (10.4, 4.1, .9, .8, .3, TILE), (7.5, 8.4, .8, .7, .25, TILE),
                                              (7.2, 2.6, .8, .8, .3, BRICK))):
        mound(k, p, q, rp, rq, h, c, 10 + i)
    for i, (p, q, rp, rq, h, c) in enumerate(((14.8, 8.4, 1.0, 1.2, .5, BRICK), (14.7, 4.6, .9, 1.0, .4, TILE),
                                              (13.2, 10.7, 1.0, .7, .35, BRICK), (11.6, -.9, .8, .6, .3, TILE),
                                              (1.0, 10.8, .6, .5, .2, BRICK))):
        mound(k, p, q, rp, rq, h, c, 30 + i, z0=0)
    # fallen beams and a door frame lying about
    for a, b, w, t in (((9.2, 6.6, .4), (12.6, 8.4, .8), .14, .2), ((7.4, 3.2, .3), (10.9, 3.6, .55), .12, .18),
                       ((11.8, 8.9, .9), (14.5, 9.6, .5), .13, .2), ((9.0, 1.0, .2), (10.6, 2.9, .6), .12, .16),
                       ((13.3, 3.9, .7), (15.2, 6.3, .25), .14, .18)):
        k.bar(a, b, w, t, TIMBER, up=(0, 0, 1))


def make(hidden=()):
    k = Kit(L, D, hidden, floors=(F0, ATT), ceils=(ATT - .2,))
    k.mats = dict(brick=BRICK, plaster=PL_OCH, tile=TILE, timber=TIMBER, stone=STONE, base=CHARRED)
    envelope(k)
    floors(k)
    partitions(k)
    chimney_stack(k)
    gable_left(k)
    roof(k)
    attic(k)
    stair(k)
    shed(k)
    interior(k)
    return k


# ---------------------------------------------------------------- damage decals
DECALS = {}
FRONT_UP, BACK_UP = (0, -5.4, 3.78), (0, 5.4, 3.78)


def damage(p):
    d = Dk(p, L)
    W, C = d.w, d.crack
    foot, top, eave = .62, 2.9, 2.5      # clean wall above the stone band; under the eaves the tiles overhang below 2.6 m
    ifoot = .2                           # inside: the plank decks are 3 cm proud

    # --- front facade, outside (q = 10): left corner and window one, the hall, the broken right end (rafter tails: below 2.4 m)
    W("base_brick", "front", D, .45, 2.0, foot, 1.55)
    W("moss", "front", D, .45, 2.0, foot, 1.0)
    W("blob_brick", "front", D, 3.65, 4.85, 1.0, 2.2)
    W("drips_o", "front", D, 3.6, 6.2, 1.9, eave)
    C("crack_a", "front", D, 3.55, 1.0, 1.5, -.36)
    W("base_brick", "front", D, 4.9, 6.25, foot, 1.8, mirror=True)
    W("lime2", "front", D, 4.9, 5.9, 1.0, 1.9)
    W("blob_brick", "front", D, 7.65, 8.9, .85, 2.1)
    W("top_brick", "front", D, 7.7, 9.0, 2.35 - .5, 2.35)
    W("moss", "front", D, 7.7, 9.0, foot, 1.0)
    W("drips_o", "front", D, 10.9, 11.15, 1.3, 2.35)
    W("base_brick", "front", D, 10.6, 13.5, foot, 1.7)
    W("moss", "front", D, 10.7, 13.3, foot, 1.05, mirror=True)
    C("crack_b", "front", D, 10.6, 2.3, .9, -.6)

    # --- back wall, outside: left of the rear door and the corner of the broken right end
    W("base_brick", "back", 0, .45, 1.7, foot, 1.6)
    W("drips_o", "back", 0, .5, 1.6, 1.9, eave)
    W("blob_brick", "back", 0, 5.3, 6.3, 1.0, 2.2)
    W("moss", "back", 0, 5.25, 6.3, foot, .95)
    C("crack_a", "back", 0, 1.65, 1.05, -1.1, -.42)
    W("base_brick", "back", 0, 13.65, 13.95, foot, 1.3)
    W("moss", "back", 0, 11.8, 13.3, foot, .9)

    # --- the half-timber gable: plaster between the posts and rails, a patch or two of brick
    W("blob_brick", "left", 0, 1.72, 2.85, .62, 1.42)
    W("base_brick", "left", 0, 3.15, 4.85, .62, 1.4)
    W("blob_brick", "left", 0, 7.15, 8.3, .62, 1.42)
    W("blob_brick", "left", 0, 5.4, 6.6, 1.62, 2.28)
    W("drips_o", "left", 0, 3.12, 4.88, 2.45, 2.83)
    W("moss", "left", 0, 5.12, 6.9, .62, .95)
    W("blob_brick", "left", 0, 3.3, 4.85, 3.84, 4.36)

    # --- right gable wall, outside and in
    W("base_brick", "right", L, 5.0, 6.7, foot, 1.42)
    W("blob_brick", "right", L, .6, 1.9, .8, 2.2)
    W("moss", "right", L, 5.0, 6.6, foot, 1.0)
    W("drips_o", "right", L, 8.5, 9.55, 1.2, 2.65)
    W("blob_brick", "left", L - TW, 2.9, 4.1, .9, 1.7)
    W("blob_brick", "left", L - TW, 7.0, 8.2, 1.1, 2.0)

    # --- inside: back-left room, kitchen, hall, right rooms
    W("blob_brick", "front", TW, .55, 1.65, .7, 2.1)                  # back-left room, back wall
    W("blob_brick", "front", TW, 3.1, 3.95, .6, 1.7)
    W("blob_brick", "right", TW, .9, 2.4, .7, 2.0)                    # gable wall inside
    W("drips_w", "right", TW, 6.0, 9.0, 1.7, 2.8)
    W("blob_brick", "front", 4.8, .6, 1.9, .5, 2.2)                   # kitchen, cross wall
    W("base_brick", "back", D - TW, 1.0, 4.9, ifoot, 1.0)             # kitchen, front wall inside
    W("moss", "back", D - TW, 1.2, 3.0, ifoot, .6)
    W("blob_brick", "right", 5.4, 6.15, 6.95, .5, 2.0)                # hall, left wall
    W("base_brick", "right", 5.4, 8.1, 9.4, ifoot, 1.2)
    W("blob_brick", "left", 8.6, 2.1, 3.4, .6, 2.1)                   # hall, right wall
    W("base_brick", "back", D - TW, 5.45, 6.4, ifoot, 1.3)
    W("moss", "left", 8.6, 8.1, 9.5, ifoot, .6)
    W("blob_brick", "back", 4.6, 10.55, 11.75, .5, 1.15)              # right rooms
    W("moss", "front", TW, 9.3, 11.7, ifoot, .65)
    W("drips_w", "back", D - TW, 10.55, 11.15, 1.5, 2.8)

    # --- roof: moss along the eaves, dried puddles and stains on the tiles that are left
    for name, origin, up, u0, u1, s0, s1 in (
            ("moss", (0, D - EAVE, Z_EAVE), FRONT_UP, .35, 3.1, .12, .7), ("stain_t", (0, D - EAVE, Z_EAVE), FRONT_UP, 1.2, 2.9, 1.9, 3.2),
            ("stain_t2", (0, D - EAVE, Z_EAVE), FRONT_UP, 3.5, 5.5, 3.6, 4.9), ("moss", (0, D - EAVE, Z_EAVE), FRONT_UP, 3.9, 5.5, 5.0, 5.55),
            ("stain_t", (0, D - EAVE, Z_EAVE), FRONT_UP, .4, 1.9, 5.0, 6.1),
            ("moss", (0, EAVE, Z_EAVE), BACK_UP, .35, 2.4, .12, .65), ("stain_t", (0, EAVE, Z_EAVE), BACK_UP, 1.0, 2.9, 2.0, 3.2),
            ("stain_t2", (0, EAVE, Z_EAVE), BACK_UP, .5, 2.6, 4.3, 5.4), ("moss", (0, EAVE, Z_EAVE), BACK_UP, 2.8, 3.9, 5.2, 5.75)):
        d.roof(name, origin, up, u0, u1, s0, s1, check=True)
