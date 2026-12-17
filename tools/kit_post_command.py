"""kit_border_command_post: low concrete command bunker, 28 x 18 m (long axis X), single storey 3 m, heavy flat roof. Front (porch with
a canopy and the steel double door) on +Y; a rear door with a concrete step in the -X wall; four barred slit windows in the front and
rear walls, two in the +X wall; camouflage-painted concrete, sandbag banks on the front (both sides of the porch), +X side and rear;
a torn camouflage net over the +X / +Y roof corner, two antenna masts, vents, a duct and two rain pipes on the roof.
Plan (from the sheet, image right = -X): a long hall (x 7.2-21.3) with a map table, a north strip behind a partition (door at its +X
end), two stock rooms in the +X end (doors from the hall), an equipment room in the -X end (rear door, thick wall with a doorway to
the hall) and an alcove in the -X/rear corner reached through the equipment room's north door.
"""
import numpy as np

import kit_decals as DC
import kit_post_lib as K
from kit_post_lib import S, box, wall, frame, crate, turn
import kit_post_command_ext as X
from kit_post_command_ext import CAMO, CC, IW, CF, CE, CM, ST, WD, CR

W, D, TX, TI = 28.0, 18.0, .5, .25
FZ, ZC = .15, 3.15
SLIT = (1.45, 2.05)
SKIN_OF, REUV = X.SKIN_OF, X.REUV


def slit(name, axis, c, o0, o1, grp="body"):
    """Barred slit window: three vertical bars and a cross bar set in the opening."""
    for i in range(3):
        p = o0 + (o1 - o0) * (i + .5) / 3
        lo, hi = ((p - .02, c - .02, SLIT[0]), (p + .02, c + .02, SLIT[1])) if axis == "x" else ((c - .02, p - .02, SLIT[0]), (c + .02, p + .02, SLIT[1]))
        box(f"{name}_b{i}", lo, hi, CM, grp)
    z = (SLIT[0] + SLIT[1]) / 2
    lo, hi = ((o0, c - .02, z - .02), (o1, c + .02, z + .02)) if axis == "x" else ((c - .02, o0, z - .02), (c + .02, o1, z + .02))
    box(f"{name}_h", lo, hi, CM, grp)


def leaf(name, axis, c, o0, o1, hinge, deg, grp="body", top=2.3):
    """A steel door leaf in the wall plane, turned about its hinge end by deg."""
    lo, hi = ((o0 + .04, c - .03, FZ + .02), (o1 - .04, c + .03, top)) if axis == "x" else ((c - .03, o0 + .04, FZ + .02), (c + .03, o1 - .04, top))
    b = box(name, lo, hi, ST, grp)
    h = (o0 + .04, c) if (axis == "x" and hinge == "lo") else (o1 - .04, c) if axis == "x" else (c, o0 + .04) if hinge == "lo" else (c, o1 - .04)
    turn([b], h, deg)


def outer():
    wins_r = [(x, x + 2.1, SLIT[0], SLIT[1]) for x in (3.0, 8.2, 17.6, 23.0)]
    wins_f = [(2.4, 4.5, SLIT[0], SLIT[1]), (8.0, 10.1, SLIT[0], SLIT[1]), (18.0, 20.0, SLIT[0], SLIT[1]), (23.4, 25.5, SLIT[0], SLIT[1]), (13.0, 15.0, FZ, 2.5)]
    wall("rear", "x", TX / 2, TX, 0, W, FZ, ZC, CAMO, wins_r)
    wall("front", "x", D - TX / 2, TX, 0, W, FZ, ZC, CAMO, wins_f, "front")
    wall("wx0", "y", TX / 2, TX, TX, D - TX, FZ, ZC, CAMO, [(8.4, 9.8, FZ, 2.4)])
    wall("wx1", "y", W - TX / 2, TX, TX, D - TX, FZ, ZC, CAMO, [(3.5, 5.9, SLIT[0], SLIT[1]), (12.1, 14.4, SLIT[0], SLIT[1])])
    for i, (o0, o1, _, _) in enumerate(wins_r):
        slit(f"rs{i}", "x", .1, o0, o1)
    for i, (o0, o1, _, _) in enumerate(wins_f[:4]):
        slit(f"fs{i}", "x", D - .1, o0, o1, "front")
    for i, (o0, o1) in enumerate(((3.5, 5.9), (12.1, 14.4))):
        slit(f"xs{i}", "y", W - .1, o0, o1)
    frame("fdoor", "x", D - TX / 2, TX, 13.0, 15.0, FZ, 2.5, ST, ft=.1, bottom=False, grp="front")
    frame("rdoor", "y", TX / 2, TX, 8.4, 9.8, FZ, 2.4, ST, ft=.1, bottom=False)
    leaf("fd_l", "x", D - TX / 2, 13.0, 14.0, "lo", -38, "front", 2.4)
    leaf("fd_r", "x", D - TX / 2, 14.0, 15.0, "lo", 0, "front", 2.4)
    leaf("rd", "y", TX / 2, 8.4, 9.8, "lo", 42, "body", 2.3)
    # porch: two thick side walls, the canopy slab on them, the floor and two low steps; the rear step platform
    box("porch_l", (12.1, D, FZ), (13.0, 20.3, 2.6), CC, "front", True)
    box("porch_r", (15.0, D, FZ), (15.9, 20.3, 2.6), CC, "front", True)
    box("canopy", (11.6, D, 2.6), (16.4, 20.7, 2.85), CC, "front", True)
    box("porch_floor", (13.0, D, 0), (15.0, 20.3, FZ), CF, "front", True)
    box("step1", (12.6, 20.3, 0), (15.4, 20.75, .1), CC, "front", True)
    box("step2", (12.6, 20.75, 0), (15.4, 21.2, .05), CC, "front", True)
    box("rear_step", (-1.4, 8.0, 0), (0, 10.2, FZ), CC, "body", True)
    box("rear_step2", (-1.9, 8.3, 0), (-1.4, 9.9, .07), CC, "body", True)


def inner():
    box("floor", (0, 0, 0), (W, D, FZ), CF, "body", True)
    wall("A", "y", 21.4, TI, TX, D - TX, FZ, ZC, IW, [(7.05, 8.4, FZ, 2.3), (9.9, 11.3, FZ, 2.3)])
    wall("B", "x", 9.06, TI, 21.5, W - TX, FZ, ZC, IW)
    wall("H1", "x", 5.7, TI, 7.2, 21.4 - TI / 2, FZ, ZC, IW, [(19.3, 20.6, FZ, 2.3)])
    wall("V", "y", 6.8, .8, 4.2, 13.4, FZ, ZC, IW)
    wall("P1", "y", 6.8, .8, TX, 2.1, FZ, ZC, IW)
    wall("P2", "y", 6.8, .8, 15.5, D - TX, FZ, ZC, IW)
    wall("H2", "x", 4.9, .3, TX, 6.4, FZ, ZC, IW, [(2.75, 4.15, FZ, 2.3)])
    for nm, ax, c, o0, o1, deg, hinge in (("d1", "y", 21.4, 7.05, 8.4, 70, "lo"), ("d2", "y", 21.4, 9.9, 11.3, -65, "hi"),
                                           ("d3", "x", 5.7, 19.3, 20.6, 60, "hi"), ("d4", "x", 4.9, 2.75, 4.15, -70, "lo")):
        frame(f"{nm}f", ax, c, TI if c != 4.9 else .3, o0, o1, FZ, 2.3, ST, ft=.07, bottom=False)
        leaf(nm, ax, c, o0, o1, hinge, deg)
    frame("d5f", "y", 6.8, .8, 13.4, 15.5, FZ, 2.3, ST, ft=.08, bottom=False)
    leaf("d5", "y", 6.8, 13.4, 15.5, "hi", 55)


def furniture():
    # hall: the map table, benches against the partition and the stock-room wall, a console along the thick wall
    box("table", (11.5, 9.9, FZ), (16.9, 13.3, .85), WD, "body", True)
    box("table_base", (11.8, 10.2, FZ), (16.6, 13.0, .78), IW)
    for i, (x0, x1) in enumerate(((14.4, 18.4), (9.2, 13.3))):
        box(f"bench{i}", (x0, 5.95, FZ), (x1, 6.7, .5), WD, "body", True)
    box("bench_a", (20.2, 12.5, FZ), (21.25, 17.3, .5), WD, "body", True)
    box("console", (7.3, 8.5, FZ), (8.3, 12.6, .95), ST, "body", True)
    box("console_top", (7.3, 8.5, .95), (8.4, 12.6, 1.0), CM)
    # equipment room (-X end): three cabinets along the thick wall, an L of benches, the bench along the NE alcove
    for i, (y0, y1, h) in enumerate(((6.6, 7.8, 1.8), (8.4, 10.9, 2.0), (11.2, 12.2, 1.3))):
        box(f"cab{i}", (4.9, y0, FZ), (6.35, y1, h), ST, "body", True)
        box(f"cab_door{i}", (4.86, y0 + .1, FZ + .1), (4.9, y1 - .1, h - .1), CM)
    box("conduit", (4.7, 7.8, 2.1), (4.8, 16.4, 2.2), CM)
    box("l_south", (.5, 16.4, FZ), (6.3, 17.5, .9), WD, "body", True)
    box("l_east", (.5, 11.7, FZ), (1.4, 16.4, .9), WD, "body", True)
    box("l_east2", (.5, 5.3, FZ), (1.4, 8.1, .9), WD, "body", True)
    box("alcove_bench", (.5, .5, FZ), (6.3, 1.6, .9), WD, "body", True)
    # stock rooms (+X end) and the north strip
    crate("lr_a", 25.6, 1.0, FZ, .9, .7, .6, CR, WD)
    crate("lr_b", 25.8, 1.1, FZ + .6, .7, .5, .5, CR, WD)
    crate("lr_c", 26.2, 14.8, FZ, .9, .7, .6, CR, WD)
    crate("lr_d", 24.5, 16.4, FZ, .7, .7, .5, CR, WD)
    crate("ns_a", 9.0, 1.0, FZ, .9, .7, .6, CR, WD)
    crate("ns_b", 15.5, 1.2, FZ, .8, .6, .5, CR, WD)


# ---------------------------------------------------------------- damage decals (kit_decals; six clusters, clean wall between)

def _pocks(c):
    """Shrapnel pocks in concrete: a loose swarm of small craters, dense in the middle, each with a pale broken lip."""
    rng, W, H = c.rng, c.w, c.h
    for i in range(17):
        r = rng.uniform(11, 27) if i < 4 else rng.uniform(4, 12)
        x = min(W - r - 6, max(r + 6, rng.normal(W / 2, W * .2)))
        y = min(H - r - 6, max(r + 6, rng.normal(H / 2, H * .2)))
        jag = (c.noise(9) - .5) * r * .9
        d = np.hypot(c.x - x, c.y - y) + jag
        c.put(d < r, (196, 191, 176))
        c.put(d < r * .68, (128, 122, 108))
        c.put((d < r * .68) & (np.hypot(c.x - x, c.y - y - r * .25) > r * .5), (98, 93, 82))


def _dark_crack(c):
    DC.crack(c, (1, c.h - 2), (c.w * .88, c.h * .18))
    c.rgb *= .68


def _damp(c):
    """Water soaked in under the roof lip: a broad ragged patch with a stippled fading edge (no runs, so nothing reads as icicles)."""
    W, H = c.w, c.h
    bell = np.clip(1 - np.abs(c.x / W * 2 - 1) ** 3, 0, 1)
    field = 1 - c.y / np.maximum(1, H * (.3 + .65 * c.noise(70, H)) * bell)
    ragged = field + (c.noise(5) - .5) * .9 + (c.noise(22) - .5) * .7
    c.put((ragged > .3) & (c.x > 3) & (c.x < W - 4), (146, 147, 132))
    c.put((ragged > .85) & (c.x > 3) & (c.x < W - 4), (130, 132, 116))


def _spall(shape):
    """DC.peel on bare concrete with the broken lip dulled, so it sits in the camouflage paint instead of outlining it."""
    def draw(c):
        DC.peel(c, shape, False)
        c.rgb = np.minimum(c.rgb, (172, 168, 154))
    return draw


DECALS = {
    "spall_base": (512, 192, _spall("base")), "spall_base_b": (384, 144, _spall("base")),
    "spall_top": (512, 192, _spall("top")), "spall_top_b": (384, 144, _spall("top")),
    "spall_blob": (256, 256, _spall("blob")), "spall_blob_b": (192, 256, _spall("blob")),
    "pocks_b": (256, 256, _pocks),
    "pocks": (384, 256, _pocks),
    "crack_d": (256, 192, _dark_crack),
    "sill": (256, 192, lambda c: DC.sill(c, ((140, 100, 70), (120, 90, 66), (154, 118, 88)))),
    "damp": (320, 192, _damp),
}


def damage(p):
    def front(name, *q, **kw):
        p.wall(name, "+y", D, *q, **kw)

    def rear(name, *q, **kw):
        p.wall(name, "-y", 0.0, *q, **kw)

    def west(name, *q, **kw):                    # the -X wall (rear door)
        p.wall(name, "-x", 0.0, *q, **kw)

    def east(name, *q, **kw):
        p.wall(name, "+x", W, *q, **kw)
    foot, top = FZ + .006, ZC - .006

    # 1. front, between the two -X slits
    front("damp", 4.9, 7.6, 2.2, top)
    front("pocks", 5.0, 7.3, .95, 2.4)
    front("spall_top_b", 6.3, 8.6, 2.6, top)
    p.crack("crack_d", "+y", D, 7.95, 2.05, -1.5, .9)
    front("sill", 2.6, 4.3, .9, 1.444)
    # 2. front, +X of the porch
    front("spall_blob_b", 16.6, 17.8, .95, 2.45)
    front("spall_top", 16.5, 19.2, 2.5, top)
    p.crack("crack_d", "+y", D, 17.97, 1.45, -1.3, -.55)
    front("sill", 23.6, 25.3, .9, 1.444)
    # 3. rear, the long blank middle
    rear("pocks", 11.3, 14.1, .95, 2.75)
    rear("spall_blob", 14.1, 15.5, 1.5, 2.9)
    rear("spall_top", 12.6, 16.0, 2.55, top, mirror=True)
    rear("damp", 14.6, 17.2, 1.9, top)
    p.crack("crack_d", "-y", 0.0, 10.35, 2.05, 1.5, .9)
    rear("sill", 23.2, 24.9, .86, 1.444)
    # 4. rear, the drain pipe corner
    rear("spall_base_b", 1.1, 3.45, foot, 1.15)
    rear("rust_edge", 1.0, 1.5, .95, 1.89)
    rear("damp", 1.15, 2.9, 2.0, top)
    # 5. -X end, between the corner and the rear door
    west("damp", 1.6, 4.8, 2.1, top)
    west("spall_base", 1.8, 5.6, foot, 1.25)
    west("spall_blob_b", 3.1, 4.3, 1.2, 2.6, mirror=True)
    west("moss", 2.2, 5.2, foot, .5)
    p.crack("crack_d", "-x", 0.0, 8.35, 2.4, -1.8, .7)
    west("spall_top_b", .6, 2.8, 2.65, top, mirror=True)
    # 6. +X end, round the first slit
    east("spall_top", 2.4, 5.6, 2.55, top)
    east("sill", 3.7, 5.7, .7, 1.444)
    east("spall_base_b", .8, 3.4, foot, 1.1, mirror=True)
    east("pocks_b", 6.0, 7.35, 1.05, 2.5)
    east("moss", 1.2, 4.2, foot, .48)
    # roof: dried puddles and felt inside the slab bays, moss against the lip
    roof = 3.65
    for name, x0, x1, y0, y1, turn in (("stain_a", .5, 3.3, 11.0, 14.2, 0), ("stain_b", 11.0, 13.6, 2.0, 4.6, 0),
                                       ("stain_c", 14.6, 17.2, 13.6, 16.6, 2), ("stain_a", 19.1, 20.8, 6.0, 8.6, 2)):
        p.flat(name, x0, x1, y0, y1, roof, turn=turn)
    p.flat("felt", 7.4, 8.4, 11.2, 16.0, roof, turn=1)
    p.flat("felt", 15.0, 16.0, 1.2, 5.4, roof, turn=1)
    p.flat("moss", 3.6, 6.9, -.08, .7, roof)
    p.flat("moss", 7.1, 10.2, -.08, .6, roof, mirror=True)
    p.flat("moss", -.08, .7, 2.0, 7.5, roof, turn=3)


def build():
    K.reset()
    outer()
    inner()
    furniture()
    X.roof_gear()
    X.net()
    X.banks()
    K.assemble("kit_border_command_post", SKIN_OF, REUV, hero=(1.0, 1.25, .6), inside_dir=(.35, 1.0, .9),
               plan_bounds=(K.Vector((0, 0, 0)), K.Vector((W, D, 0))), left=(1, 0, 0),
               damage=damage, decals=DECALS)
