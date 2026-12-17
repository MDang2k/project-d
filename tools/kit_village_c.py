"""kit_border_house_ruin_c: the sagging village house, 13 x 10 m (see tools/build_kit_village.py).

Plan coordinates as in kit_customs_lib (p left to right along the front view, q from the back wall to the front wall).
One storey and attic, washed-out blue-grey plaster, slate hip roof (ridge along p at q = 5, z = 6.2) that dips in the middle,
with holes and a slipped ridge cap. Covered porch on two timber posts at the front (one leaning, its roof half down), open
front door, four windows with grey shutters hanging at angles, a dormer with a broken window, a leaning chimney, a side
door with a lean-to woodshed at the right end, a stone well cover next to the porch. Plan: hall in the middle (attic stair
on its left), living room with a tiled stove at the front left, bedroom at the back left, kitchen (stove) at the front
right, small bedroom and pantry at the back right. Porch, woodshed and well lie outside the 13 x 10 footprint.
"""
from kit_village_lib import *  # noqa: F401,F403
from kit_village_lib import Kit, Dk

L, D = 13.0, 10.0
ATT = 3.05
WALL_TOP = 3.0
RIDGE_Q, RIDGE_Z = 5.0, 6.2
EAVE = -0.4
SLOPE = (RIDGE_Z - WALL_TOP) / RIDGE_Q
ZE = WALL_TOP + SLOPE * EAVE                       # eave height 2.744
RTH = .10
P0, P1 = 2.5, 10.5                                 # ridge ends (hips beyond)
SKIN_OF = {c: SKIN[c] for c in (PL_BLUE, PL_INT, BRICK, TIMBER, SLATE, STONE, PLANK, CHARRED, ASH)}
PRE, POST = (make_skins,), (reuv_world,)

# ridge height by column: (p0, p1, z at p0, z at p1); the dip is in the middle, the ends are twisted transition columns
COLS = [(P0, 4.3, 6.2, 6.2), (4.3, 5.1, 6.2, 5.75), (5.1, 7.9, 5.75, 5.75), (7.9, 8.7, 5.75, 6.05), (8.7, P1, 6.05, 6.05)]
FRONT_OPS = [(1.2, 2.2, SILL, HEAD), (3.3, 4.3, SILL, HEAD), (6.0, 7.0, F0, DOOR_T), (8.6, 9.6, SILL, HEAD), (10.9, 11.9, SILL, HEAD)]
BACK_OPS = [(1.4, 2.4, SILL, HEAD), (5.0, 5.8, SILL + .1, HEAD - .1), (6.2, 7.2, F0, DOOR_T), (11.0, 12.0, SILL, HEAD)]
LEFT_OPS = [(2.5, 3.5, SILL, HEAD), (6.5, 7.5, SILL, HEAD)]
RIGHT_OPS = [(3.1, 4.1, F0, DOOR_T)]
FRONT_HOLES = {(5.1, 5.6): [], (5.6, 7.1): [(6.5, 8.3)], (7.1, 7.9): []}     # roof holes: p range -> q bands that are missing
BACK_HOLES = {(8.7, 8.9): [], (8.9, 10.2): [(2.0, 3.6)], (10.2, P1): []}


def ridge_z(p):
    for a, b, za, zb in COLS:
        if a - 1e-6 <= p <= b + 1e-6:
            return za + (zb - za) * (p - a) / (b - a)
    return RIDGE_Z


def zs(q, zr):
    qe = D - EAVE if q > RIDGE_Q else EAVE
    return ZE + (zr - ZE) * (qe - q) / (qe - RIDGE_Q)


# ---------------------------------------------------------------- envelope
def envelope(k):
    k.tag = None
    k.both(0, L, 0, D, 0, F0, STONE)
    k.both(4.9, 8.1, D, D + 2.3, 0, F0, STONE)                                         # porch floor
    k.tag = "front"
    ragged(k, "p", 0, L, D - TW, D, F0, [(0, L, WALL_TOP)], FRONT_OPS, PL_BLUE, "front")
    k.tag = None
    ragged(k, "p", 0, L, 0, TW, F0, [(0, L, WALL_TOP)], BACK_OPS, PL_BLUE)
    ragged(k, "q", TW, D - TW, 0, TW, F0, [(TW, D - TW, WALL_TOP)], LEFT_OPS, PL_BLUE)
    ragged(k, "q", TW, D - TW, L - TW, L, F0, [(TW, D - TW, WALL_TOP)], RIGHT_OPS, PL_BLUE)
    # stone band round the foot, cut at the doors
    for axis, c0, c1, ops, tag in (("p", D, D + .06, [(5.9, 7.1, 0, .6)], "front"), ("p", -.06, 0, [(6.1, 7.3, 0, .6)], None)):
        k.tag = tag
        k.wall(axis, 0, L, c0, c1, 0, .55, ops, STONE, skip=("z-",))
    k.tag = None
    k.wall("q", 0, D, -.06, 0, 0, .55, [], STONE, skip=("z-",))
    k.wall("q", 0, D, L, L + .06, 0, .55, [(3.0, 4.2, 0, .6)], STONE, skip=("z-",))
    # window and door trim
    for axis, c0, c1, ops, out, tag in (("p", D - TW, D, FRONT_OPS, 1, "front"), ("p", 0, TW, BACK_OPS, -1, None),
                                        ("q", 0, TW, LEFT_OPS, -1, None), ("q", L - TW, L, RIGHT_OPS, 1, None)):
        k.tag = tag
        for a0, a1, zb, zt in ops:
            lintel(k, axis, a0, a1, c0, c1, zt, TIMBER, tag, h=.14, ext=.08)
            if zb > F0:
                sill(k, axis, a0, a1, c0, c1, zb, STONE, out, tag)
    k.tag = "front"
    # shutters hanging at angles (grey weathered timber), the front door open into the hall
    for hp, ang, tilt, z0, z1 in ((1.15, 70, 0, SILL, HEAD), (2.25, 128, -16, SILL, HEAD), (3.25, 100, -8, SILL, HEAD),
                                  (4.35, 52, 0, SILL, HEAD - .1), (8.55, 80, -11, SILL, HEAD), (9.65, 160, 0, SILL, HEAD),
                                  (10.85, 66, 0, SILL, HEAD), (11.95, 112, -20, SILL, HEAD)):
        door_leaf(k, hp, D + .02, .5, ang, z0, z1, .04, TIMBER, tilt, "front")
    k.tag = None
    door_leaf(k, 6.02, D - TW - .02, 1.0, -78, F0 + .02, DOOR_T, .05, TIMBER, -3)
    k.leaf(7.2, -.02, 1.0, 190, F0 + .02, DOOR_T, .04, TIMBER)                         # rear door ajar
    door_leaf(k, L + .02, 3.1, 1.0, 62, F0 + .02, DOOR_T, .05, TIMBER, -7)             # side door, hanging
    k.tag = "front"
    k.box(5.9, 7.1, D, D + .45, 0, F0 + .02, STONE, tag="front")                       # threshold
    k.tag = None
    k.box(6.0, 7.4, -.45, 0, 0, F0, STONE)
    k.box(L, L + .5, 3.0, 4.2, 0, F0, STONE)
    # gutters and downpipes
    for q0, q1, tag in ((D - EAVE - .04, D - EAVE + .06, "front"), (EAVE - .06, EAVE + .04, None)):
        k.tag = tag
        k.box(.3, L - .3, q0, q1, 2.6, 2.76, METAL_D, tag=tag)
    for p, q, tag in ((.3, D + .08, "front"), (L - .3, D + .08, "front"), (.3, -.08, None), (L - .3, -.08, None)):
        k.tube((p, q, 2.65), (p, q, .15), .05, METAL_D, 4, tag=tag)


def partitions(k):
    k.tag = None
    top = ATT - .2
    ragged(k, "q", TW, D - TW, 5.2, 5.4, F0, [(TW, D - TW, top)], [(1.8, 2.8, F0, DOOR_T), (6.8, 7.8, F0, DOOR_T)], PL_INT)
    ragged(k, "q", TW, D - TW, 7.6, 7.8, F0, [(TW, D - TW, top)], [(1.6, 2.6, F0, DOOR_T), (8.3, 9.3, F0, DOOR_T)], PL_INT)
    ragged(k, "p", TW, 5.2, 4.8, 5.0, F0, [(TW, 5.2, top)], [(2.2, 3.2, F0, DOOR_T)], PL_INT)
    ragged(k, "p", 7.8, L - TW, 4.8, 5.0, F0, [(7.8, L - TW, top)], [(8.4, 9.4, F0, DOOR_T)], PL_INT)
    ragged(k, "q", TW, 4.8, 10.2, 10.4, F0, [(TW, 4.8, top)], [(1.5, 2.5, F0, DOOR_T)], PL_INT)
    for a0, a1, c0, c1 in ((1.8, 2.8, 5.2, 5.4), (6.8, 7.8, 5.2, 5.4), (1.6, 2.6, 7.6, 7.8), (8.3, 9.3, 7.6, 7.8)):
        lintel(k, "q", a0, a1, c0, c1, DOOR_T, TIMBER, h=.12, ext=.06)


def floors(k):
    k.tag = None
    for p0, p1 in ((TW, 5.2), (7.8, L - TW)):                                           # plank floors in the rooms, flags in the hall
        k.box(p0, p1, TW, D - TW, F0, F0 + .03, PLANK)


def chimney_stack(k):
    """A brick stack on the junction of the hall wall and the cross wall, leaning a little towards +p above the roof."""
    k.tag = None
    p, q = 7.7, 4.9
    k.both(p - .45, p + .45, q - .45, q + .45, F0, ATT - .2, BRICK, skip=("z-",))
    k.tag = "roof"
    h = .9
    ring = lambda dp, z: [(p + dp - h / 2, q - h / 2, z), (p + dp + h / 2, q - h / 2, z),
                          (p + dp + h / 2, q + h / 2, z), (p + dp - h / 2, q + h / 2, z)]
    k.loft([ring(0, ATT - .2), ring(.1, 5.0), ring(.28, 7.3)], BRICK, "roof")
    k.box(p + .28 - h / 2 - .07, p + .28 + h / 2 + .07, q - h / 2 - .07, q + h / 2 + .07, 7.3, 7.46, BRICK, tag="roof")
    k.box(p + .28 - h / 2 - .035, p + .28 + h / 2 + .035, q - h / 2 - .035, q + h / 2 + .035, 7.18, 7.3, BRICK, tag="roof")


# ---------------------------------------------------------------- roof
def slope_col(k, side, p0, p1, zr0, zr1, holes=()):
    """One column of a main slope; q bands in `holes` are left out."""
    qe = D - EAVE if side > 0 else EAVE
    pts = sorted({qe, RIDGE_Q, *[b for h in holes for b in h]}, key=lambda q: -abs(q - RIDGE_Q))
    bands = list(zip(pts[:-1], pts[1:]))
    for a, b in bands:
        if any(h[0] - 1e-6 <= min(a, b) and max(a, b) <= h[1] + 1e-6 for h in holes):
            continue
        z = lambda q, zr: ZE + (zr - ZE) * (qe - q) / (qe - RIDGE_Q)
        slab(k, [(p0, a, z(a, zr0)), (p1, a, z(a, zr1)), (p1, b, z(b, zr1)), (p0, b, z(b, zr0))], RTH, SLATE, "roof")


def roof(k):
    k.tag = "roof"
    for side in (1, -1):
        qe = D - EAVE if side > 0 else EAVE
        holes = FRONT_HOLES if side > 0 else BACK_HOLES
        for a, b, za, zb in COLS:
            subs = [(r, h) for r, h in holes.items() if a <= r[0] and r[1] <= b + 1e-6]
            if subs and za == zb:
                for (r0, r1), hl in subs:
                    slope_col(k, side, r0, r1, za, zb, hl)
            else:
                slope_col(k, side, a, b, za, zb)
        # wedges of the main slope beyond the ridge ends, and the hip planes
        slab(k, [(-.4, qe, ZE), (P0, qe, ZE), (P0, RIDGE_Q, RIDGE_Z)], RTH, SLATE, "roof")
        slab(k, [(P1, qe, ZE), (L + .4, qe, ZE), (P1, RIDGE_Q, 6.05)], RTH, SLATE, "roof")
    slab(k, [(-.4, -.4, ZE), (-.4, D + .4, ZE), (P0, RIDGE_Q, RIDGE_Z - .02)], RTH, SLATE, "roof")
    slab(k, [(L + .4, D + .4, ZE), (L + .4, -.4, ZE), (P1, RIDGE_Q, 6.03)], RTH, SLATE, "roof")
    # ridge cap, slipped in the last piece; ridge beam showing in the dip
    k.box(P0 - .1, 4.4, 4.92, 5.08, RIDGE_Z - .02, RIDGE_Z + .1, SLATE, tag="roof")
    k.box(5.3, 7.7, 4.92, 5.08, 5.73, 5.85, SLATE, tag="roof")
    k.box(8.8, P1 + .1, 4.99, 5.15, 6.05, 6.17, SLATE, tag="roof")
    for (pa, za), (pb, zb) in (((P0, 6.1), (5.1, 5.66)), ((5.1, 5.66), (7.9, 5.66)), ((7.9, 5.66), (P1, 5.94))):
        k.bar((pa, 5.0, za), (pb, 5.0, zb), .12, .16, TIMBER, up=(0, 1, 0), tag="roof")
    # rafters under the slate, showing at the holes and the eaves
    for side in (1, -1):
        qe = D - EAVE if side > 0 else EAVE
        for i in range(10):
            p = 3.0 + 0.8 * i
            k.bar((p, qe, ZE - .2), (p, RIDGE_Q, ridge_z(p) - .2), .09, .14, TIMBER, tag="roof")
    for p0, p1, qm in ((P0, P1, D - 1.4), (P0, P1, 1.4)):
        k.bar((p0, qm, zs(qm, 6.0) - .22), (p1, qm, zs(qm, 6.0) - .22), .09, .13, TIMBER, up=(0, 1, 0), tag="roof")
    # roof collision: one slab per stable column, the hips as two coarse ramps
    for a, b, za, zb in ((P0, 4.3, 6.2, 6.2), (8.7, P1, 6.05, 6.05)):
        k.ramp(((a + b) / 2, D - EAVE, ZE), ((a + b) / 2, RIDGE_Q, za), b - a)
    k.ramp((6.5, D - EAVE, ZE), (6.5, RIDGE_Q, 5.75), 1.4)
    k.ramp((P0 + 2.0, EAVE, ZE), (P0 + 2.0, RIDGE_Q, 6.2), 3.4)
    k.ramp((9.8, EAVE, ZE), (9.8, RIDGE_Q, 6.05), 1.5)
    k.ramp((1.0, 5.0, ZE), (P0, 5.0, RIDGE_Z), 7.0)
    k.ramp((L - 1.0, 5.0, ZE), (P1, 5.0, 6.05), 7.0)


def dormer(k):
    k.tag = "roof"
    p0, p1 = 3.0, 4.2
    k.wall("p", p0, p1, 8.9, 9.05, 3.5, 4.5, [(3.35, 3.85, 3.78, 4.38)], PL_BLUE, tag="roof", col=False, skip=("z-",))
    for pa, pb in ((p0, p0 + .1), (p1 - .1, p1)):
        prism(k, [(8.9, 3.55), (8.9, 4.5), (7.75, 4.5), (7.75, 4.35)], pa, pb, PL_BLUE, "roof")
    pm = (p0 + p1) / 2
    slab(k, [(p0 - .1, 9.15, 4.42), (pm, 9.15, 5.0), (pm, 7.0, 5.0), (p0 - .1, 7.0, 4.42)], .06, SLATE, "roof")
    slab(k, [(pm, 9.15, 5.0), (p1 + .1, 9.15, 4.42), (p1 + .1, 7.0, 4.42), (pm, 7.0, 5.0)], .06, SLATE, "roof")
    k.box(3.35 - .05, 3.85 + .05, 8.9, 9.1, 3.72, 3.78, STONE, tag="roof")
    k.box(3.35 - .05, 3.85 + .05, 8.9, 9.1, 4.38, 4.46, TIMBER, tag="roof")
    k.cbox(p0, p1, 7.7, 9.05, 3.5, 4.5)


def porch(k):
    k.tag = "front"
    # posts: one standing, one leaning out; beam sagging between; roof slab: the left half on, the right half down
    k.bar((5.2, D + 2.15, 0), (5.2, D + 2.15, 2.75), .16, .16, TIMBER, up=(1, 0, 0), tag="front")
    k.cbox(5.12, 5.28, D + 2.07, D + 2.23, 0, 2.75)
    k.bar((7.75, D + 2.15, 0), (8.05, D + 2.5, 2.45), .16, .16, TIMBER, up=(1, 0, 0), tag="front")
    k.cbox(7.67, 7.83, D + 2.07, D + 2.23, 0, 2.45)
    k.bar((5.0, D + 2.2, 2.78), (6.6, D + 2.2, 2.7), .16, .14, TIMBER, up=(0, 0, 1), tag="front")
    k.bar((6.6, D + 2.2, 2.7), (8.2, D + 2.55, 2.3), .16, .14, TIMBER, up=(0, 0, 1), tag="front")
    slab(k, [(4.9, D, 3.0), (6.6, D, 3.0), (6.6, D + 2.4, 2.72), (4.9, D + 2.4, 2.82)], .08, SLATE, "front")
    slab(k, [(6.6, D, 3.0), (8.25, D, 3.0), (8.25, D + 2.7, 2.05), (6.6, D + 2.4, 2.64)], .08, SLATE, "front")
    for p in (5.3, 5.95, 6.6):
        k.bar((p, D, 2.88), (p, D + 2.3, 2.62), .08, .12, TIMBER, tag="front")
    k.bar((7.2, D, 2.88), (7.3, D + 2.55, 2.1), .08, .12, TIMBER, tag="front")
    k.bar((7.8, D, 2.88), (7.95, D + 2.7, 1.9), .08, .12, TIMBER, tag="front")
    k.tag = None
    k.cbox(4.9, 6.6, D, D + 2.4, 2.5, 2.9)


def woodshed(k):
    """Lean-to against the right wall, open towards +p, roof sagging on its far side."""
    k.tag = None
    Q0, Q1, PE = 2.6, 7.0, L + 2.6
    k.box(L, PE, Q0, Q1, 0, .06, STONE)
    for p, q, h in ((PE - .1, Q0 + .1, 2.0), (PE - .1, Q1 - .1, 1.85), (PE - .1, (Q0 + Q1) / 2, 2.05)):
        post(k, p, q, .06, h, .14, TIMBER, col=True)
    rnd = random.Random(11)
    for q in (Q0 + .02, Q1 - .02):
        plank_wall(k, "p", L, PE, q, .06, lambda i, a, rnd=rnd: None if rnd.random() < .12 else 2.55 - .5 * (a - L) / 2.6 + rnd.uniform(-.2, .15),
                   seed=3, w=.4)
    k.box(L, L + .06, Q0, Q1, 2.62, 2.7, TIMBER)
    slab(k, [(L - .05, Q0 - .15, 2.7), (PE + .1, Q0 - .15, 2.15), (PE + .1, 4.8, 1.95), (L - .05, 4.8, 2.62)], .07, TIMBER)
    slab(k, [(L - .05, 4.8, 2.62), (PE + .1, 4.8, 1.95), (PE + .1, Q1 + .15, 2.1), (L - .05, Q1 + .15, 2.68)], .07, TIMBER)
    k.ramp(((L + PE) / 2, Q0 - .1, 2.45), ((L + PE) / 2, 4.8, 2.3), 2.5, .12)
    k.ramp(((L + PE) / 2, 4.8, 2.3), ((L + PE) / 2, Q1 + .1, 2.42), 2.5, .12)
    for i, (q0, h) in enumerate(((2.8, .9), (3.3, .9), (3.8, .5), (4.3, .9), (4.8, .5), (5.3, .9))):         # stacked logs
        k.both(PE - 1.0, PE - .15, q0, q0 + .45, .06, .06 + h, TIMBER)


def well(k):
    k.tag = None
    p, q = 9.9, D + 1.6
    k.tube((p, q, 0), (p, q, .85), .62, STONE, 10)
    k.cbox(p - .55, p + .55, q - .55, q + .55, 0, .85)
    k.tube((p - .1, q, .85), (p + .15, q, .98), .58, TIMBER, 10)                    # cover, shifted a little


def attic(k):
    k.tag = "upper"
    for p0, p1, q0, q1 in ((TW, 5.4, TW, D - TW), (6.6, L - TW, TW, D - TW), (5.4, 6.6, TW, 4.4), (5.4, 6.6, 8.3, D - TW)):
        k.both(p0, p1, q0, q1, ATT - .2, ATT, PLANK)
    # a fallen board or two on the attic floor
    k.bar((9.0, 2.9, ATT), (11.0, 3.9, ATT + .12), .14, .08, TIMBER, up=(0, 0, 1), tag="upper")


def stair(k):
    k.tag = None
    n, rise, tread = 15, 3.0 / 15, .24
    qb = 8.2
    for i in range(n):
        k.box(5.5, 6.5, qb - tread * (i + 1), qb - tread * i, F0, F0 + rise * (i + 1), PLANK, skip=("z-",))
    k.ramp((6.0, qb, F0), (6.0, qb - tread * n, ATT), 1.0, .15)


# ---------------------------------------------------------------- furniture and rubble
def interior(k):
    k.tag = None
    k.both(3.9, 4.8, 5.1, 5.9, F0, F0 + 1.65, PL_INT)                          # living room: tiled stove against the cross wall
    k.box(3.85, 4.85, 5.05, 5.95, F0 + 1.65, F0 + 1.72, STONE)
    k.both(1.6, 2.7, 7.0, 7.9, F0, F0 + .08, TIMBER)                           # overturned table
    for dp, dq in ((.1, .1), (.9, .1), (.1, .7), (.9, .7)):
        k.bar((1.6 + dp, 7.0 + dq, F0 + .08), (1.6 + dp + .1, 7.0 + dq - .3, F0 + .7), .07, .07, TIMBER, up=(1, 0, 0))
    k.both(.5, .95, 8.6, 9.1, F0, F0 + .45, TIMBER)                            # chair
    k.bar((.5, 6.0, F0), (.9, 5.4, 1.5), .5, .08, TIMBER, up=(0, 1, 0))        # tipped wardrobe door against the wall
    k.both(.5, 1.7, 1.0, 2.6, F0, F0 + .45, TIMBER)                            # back-left room: bed frame
    k.both(7.95, 8.75, 5.05, 5.75, F0, F0 + .95, STONE)                        # kitchen stove at the chimney
    k.box(7.9, 8.8, 5.0, 5.8, F0 + .95, F0 + 1.0, TIMBER)
    k.both(8.3, 12.4, 9.0, 9.5, F0, F0 + .9, TIMBER)                           # kitchen counter along the front wall
    k.both(10.2, 11.4, 6.6, 7.4, F0, F0 + .75, TIMBER)                         # table
    k.box(11.7, 12.15, 6.9, 7.35, F0, F0 + .45, TIMBER)
    k.bar((9.8, 6.5, F0), (10.3, 6.2, F0 + .4), .4, .08, TIMBER, up=(0, 0, 1))
    k.both(8.0, 8.9, .6, 2.3, F0, F0 + .45, TIMBER)                            # small bedroom: bed
    k.both(10.5, 12.5, .5, .9, F0, F0 + 1.6, TIMBER)                           # pantry shelves
    k.both(12.3, 12.6, 1.1, 3.6, F0, F0 + 1.6, TIMBER)
    # slate and plaster rubble under the roof holes, on the attic floor and on the hall floor
    for i, (p, q, rp, rq, h, c, z0) in enumerate(((6.85, 7.4, .7, .7, .3, SLATE, ATT), (9.55, 2.9, .9, .8, .35, SLATE, ATT),
                                                   (6.0, 2.8, .8, .7, .3, PL_INT, F0), (2.2, 8.5, .6, .5, .2, PL_INT, F0))):
        mound(k, p, q, rp, rq, h, c, 7 + i, z0=z0, tag="upper" if z0 > 1 else None)
    for i, (p, q, rp, rq, h, c) in enumerate(((-.9, 10.9, .9, .6, .3, SLATE), (13.0, -.9, .9, .6, .25, SLATE),
                                              (11.4, -.9, .6, .5, .2, PL_INT), (.9, -.9, .6, .5, .2, SLATE),
                                              (11.3, D + 1.4, .7, .5, .2, SLATE))):
        mound(k, p, q, rp, rq, h, c, 20 + i, z0=0)
    for a, b, w, t in (((9.8, 6.1, ATT), (11.4, 7.9, ATT + .1), .13, .2), ((5.9, 1.2, F0), (7.3, 2.0, .5), .12, .16)):
        k.bar(a, b, w, t, TIMBER, up=(0, 0, 1))


def make(hidden=()):
    k = Kit(L, D, hidden, floors=(F0, ATT), ceils=(ATT - .2,))
    k.mats = dict(brick=BRICK, plaster=PL_BLUE, tile=SLATE, timber=TIMBER, stone=STONE, base=CHARRED)
    k.avoid = [(5.4, 6.6, 4.4, 8.3)]                                          # stair and attic stair hole stay clear
    envelope(k)
    floors(k)
    partitions(k)
    chimney_stack(k)
    roof(k)
    dormer(k)
    porch(k)
    woodshed(k)
    well(k)
    attic(k)
    stair(k)
    interior(k)
    return k


# ---------------------------------------------------------------- damage decals
DECALS = {}
FRONT_UP = lambda zr: (0, -(D - EAVE - RIDGE_Q), zr - ZE)
BACK_UP = lambda zr: (0, (RIDGE_Q - EAVE), zr - ZE)


def damage(p):
    d = Dk(p, L)
    W, C = d.w, d.crack
    foot, eave = .62, 2.5
    ifoot = .2

    # --- front facade, outside: long diagonal cracks, rust under the gutter, damp at the foot (clear of shutters, downpipes, well)
    C("crack_a", "front", D, 4.95, .9, .9, 1.4)
    C("crack_b", "front", D, 10.0, 2.3, .7, -1.05)
    C("crack_a", "front", D, 2.35, 2.3, .6, -1.2)
    W("rust_run", "front", D, .45, 1.0, 1.0, 2.4)
    W("rust_run", "front", D, 2.35, 3.0, 1.1, 2.4)
    W("rust_run", "front", D, 7.3, 8.2, 1.0, 2.4)
    W("rust_run", "front", D, 12.05, 12.55, 1.0, 2.4)
    W("base_brick", "front", D, 4.9, 5.85, .64, 1.0)
    W("base_brick", "front", D, 12.05, 12.55, .64, 1.4)
    W("moss", "front", D, 7.2, 8.4, foot, .95)
    W("damp", "front", D, 2.3, 3.0, .64, .92)
    # --- back wall, outside
    C("crack_b", "back", 0, 8.0, 1.0, 1.4, 1.2)
    C("crack_a", "back", 0, 3.0, .9, 1.2, 1.4)
    W("rust_run", "back", 0, 2.6, 4.8, 1.65, 2.4)
    W("rust_run", "back", 0, 8.5, 10.8, 1.65, 2.4)
    W("base_brick", "back", 0, 3.0, 4.5, foot, 1.5)
    W("moss", "back", 0, 8.0, 10.2, foot, .9)
    # --- left and right gable walls, outside (the woodshed hides the right wall between q 2.6 and 7.0)
    C("crack_a", "left", 0, 4.4, 1.0, 1.3, 1.2)
    W("rust_run", "left", 0, 3.7, 6.3, 1.7, 2.4)
    W("base_brick", "left", 0, 7.8, 9.4, foot, 1.5)
    W("moss", "left", 0, 3.6, 5.8, foot, .9)
    C("crack_b", "right", L, 7.5, .9, 1.4, 1.2)
    W("rust_run", "right", L, 7.4, 9.4, 1.6, 2.4)
    W("moss", "right", L, 7.4, 9.2, foot, .85)
    W("base_brick", "right", L, .5, 2.3, foot, 1.5)
    # --- inside: damp and fallen plaster
    W("base_brick", "back", D - TW, 2.3, 3.2, ifoot, 1.5)
    W("base_brick", "back", D - TW, 4.4, 5.05, ifoot, 1.2)
    W("damp", "back", D - TW, 9.75, 10.75, 1.1, 2.4)
    W("moss", "back", D - TW, 4.5, 5.2, ifoot, .55)
    W("base_brick", "front", TW, 2.6, 4.4, ifoot, 1.4)
    W("damp", "front", TW, 8.95, 10.15, ifoot, 1.3)
    W("base_brick", "right", TW, 3.7, 4.6, ifoot, 1.5)
    W("damp", "right", TW, 7.6, 8.4, ifoot, 1.4)
    W("base_brick", "left", L - TW, 5.5, 7.5, ifoot, 1.4)
    W("damp", "left", L - TW, 7.2, 8.8, ifoot, 1.1)
    # --- slate: moss and water stains on the pieces still in place
    for name, origin, upf, zr, u0, u1, s0, s1 in (
            ("moss", (0, D - EAVE, ZE), FRONT_UP, 6.2, 2.7, 4.2, .15, .8), ("stain_s", (0, D - EAVE, ZE), FRONT_UP, 6.2, 2.55, 4.15, 4.6, 5.8),
            ("stain_s2", (0, D - EAVE, ZE), FRONT_UP, 6.05, 8.8, 10.4, 1.4, 2.6), ("moss", (0, D - EAVE, ZE), FRONT_UP, 6.05, 8.8, 10.4, .15, .7),
            ("moss", (0, EAVE, ZE), BACK_UP, 6.2, 2.7, 4.2, .15, .8), ("stain_s2", (0, EAVE, ZE), BACK_UP, 6.2, 2.9, 4.1, 2.0, 3.3),
            ("stain_s", (0, EAVE, ZE), BACK_UP, 5.75, 5.2, 7.8, 1.2, 2.5), ("moss", (0, EAVE, ZE), BACK_UP, 6.05, 8.75, 10.4, .15, .65),
            ("stain_s2", (0, EAVE, ZE), BACK_UP, 5.75, 5.3, 7.7, 3.6, 4.7)):
        d.roof(name, origin, upf(zr), u0, u1, s0, s1, check=True)
