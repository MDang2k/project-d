"""Builds the painted ground plants, the forest floor bits, the vegetable rows and the ivy of the terrain and vegetation spec
(docs/superpowers/specs/maps/terrain-vegetation-design.md s3a, s7). Trees and bushes: tools/build_trees.py.

  blender -b --factory-startup -P tools/ground_plants.py -- <id ...|all> [--draft [--far]] [--paint | --paint=<picture,...>] [--cpu]

These plants are drawn by the thousand, so they are a few bent cards each, and all of them share ONE texture and ONE material
("ground_plants"; the ivy has its own, "ivy"). Every picture in the textures is painted here from small meshes (blades, leaves,
petals), like the branch pictures of tree_cards.py. Only wood, cones and soil are real meshes with their own materials.

--draft: only LOD 0 of each plant, rendered from three sides into .superpowers/tree-build/; changes nothing under assets/ except
textures that are missing. --far: the far version too. --paint: paint the textures again, all or only these pictures. Without --draft: LOD 0 and 1, the GLB files, the materials; the .blend only with all.

Sizes in metres. A plant is scaled to its "size" (height, width): the prompts' sizes, because hiding depends on them.
"""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_trees as BT
import tree_cards as TC
from small_plants import UP, polar, bezier

SHEET = 2048
SWAY_TOP = 1.8  # metres: the height that sways by the material's whole gust_sway (the reeds' top)
V = lambda x, z, y=0.0: Vector((x, y, z))

# The pictures: name: (left, bottom, width, height) in pixels. "unit": pixels per unit of the painters below.
SHEETS = {
    "ground_plants": dict(unit=512, cells={
        "reed": (0, 1024, 512, 1024), "rye": (512, 1024, 512, 1024), "thistle": (1024, 1024, 512, 1024), "nettle": (1536, 1280, 512, 768),
        "nettle_top": (1536, 1024, 256, 256), "berries": (1792, 1024, 256, 256),
        "grass_tall": (0, 512, 512, 512), "bramble": (512, 512, 512, 512), "fern": (1024, 512, 512, 512),
        "poppy_stem": (1536, 512, 64, 512), "poppy_pod": (1600, 512, 64, 512), "cornflower_stem": (1664, 512, 128, 512),
        "dandelion_leaf": (1792, 768, 256, 256), "poppy_leaf": (1792, 512, 256, 256),
        "grass_short": (0, 256, 512, 256), "grass_dry": (0, 0, 512, 256), "grass_rimed": (512, 256, 512, 256),
        "cabbage": (512, 0, 256, 256), "cabbage_heart": (768, 0, 256, 256), "potato": (1024, 0, 512, 512),
        "poppy": (1536, 256, 256, 256), "cornflower": (1792, 256, 256, 256), "dandelion": (1536, 0, 256, 256), "clock": (1792, 0, 256, 256)}),
    "ivy": dict(unit=580, cells={
        "ivy_01": (0, 880, 870, 1160), "ivy_02": (0, 0, 1450, 870), "ivy_03": (1460, 0, 580, 700), "puff_a": (900, 1400, 512, 512), "puff_b": (1450, 1400, 512, 512)}),
    "pine_cone": dict(unit=512, size=512, cells={"cone": (0, 0, 512, 512)}),
}
# half outlines of leaves, stalk to tip, and their veins
OUTLINE = {
    "oval": TC.HALF_LEAF["oval"],
    "thin": TC.HALF_LEAF["willow"],
    "saw": [(0, 0), (.24, .02), (.36, .10), (.33, .13), (.46, .22), (.42, .25), (.50, .35), (.44, .38), (.48, .48), (.40, .50), (.41, .60), (.31, .62), (.31, .71), (.21, .73), (.20, .82), (.10, .85), (0, 1)],
    "ivy": [(0, .04), (.10, -.07), (.28, -.09), (.45, .04), (.33, .21), (.54, .45), (.37, .50), (.20, .56), (.10, .80), (0, 1)],
    "thistle": [(0, 0), (.10, .05), (.34, .02), (.16, .16), (.50, .20), (.20, .32), (.52, .42), (.18, .50), (.42, .62), (.14, .68), (.28, .80), (.08, .84), (0, 1)],
    "dandelion": [(0, 0), (.09, .08), (.30, .12), (.10, .20), (.40, .25), (.12, .34), (.50, .41), (.15, .50), (.52, .60), (.22, .68), (.50, .80), (.30, .92), (0, 1)],
    "poppy": [(0, 0), (.04, .12), (.30, .20), (.08, .24), (.10, .32), (.50, .46), (.14, .44), (.12, .52), (.46, .72), (.12, .64), (.10, .74), (.28, .92), (.07, .84), (0, 1)],
    "round": [(0, 0), (.18, .01), (.36, .10), (.44, .22), (.52, .36), (.48, .50), (.52, .62), (.42, .78), (.34, .84), (.22, .95), (.10, .96), (0, 1)],
}
VEINS = {"ivy": [(.30, .00), (.42, .42)], "round": [(.34, .30), (.36, .52), (.24, .74)], "saw": [(.34, .30), (.34, .52), (.20, .72)]}


# ---------------------------------------------------------------- painting

class Paint:
    """Draws one picture as flat coloured meshes in the XZ plane: x -w/2..w/2, z 0..h, seen from -y (smaller y is in front)."""
    def __init__(self, w, h, seed):
        self.w, self.h, self.rng = w, h, random.Random(seed)
        self.bm = bmesh.new(); self.col = self.bm.loops.layers.color.new("Col")

    def face(self, pts, c):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        for lp in f.loops:
            lp[self.col] = (*[min(1, max(0, x)) for x in c], 1)

    def curve(self, p, ang, L, bend, n=9):
        return TC.curve(p, ang, L, bend, self.rng, n)

    def fits(self, p, m=.012):
        return abs(p.x) < self.w / 2 - m and 0 <= p.z < self.h - m

    def blade(self, pts, w, c0, c1, y=0.0, shade=1.0, full=.55):
        """A grass blade along pts, folded along the middle, colour c0 at the foot to c1 at the tip."""
        pts = [p for p in pts if self.fits(p)]; n = len(pts) - 1
        if n < 1:
            return
        rows = []
        for i, p in enumerate(pts):
            t = i / n; d = pts[min(i + 1, n)] - pts[max(0, i - 1)]; d.normalize(); s = V(d.z, -d.x); k = w / 2 * min(1, full + 2 * t) * max(.04, 1 - t) ** .65
            q = p + V(0, 0, y); c = [(a + (b - a) * t ** 1.3) * shade for a, b in zip(c0, c1)]
            rows.append((q - s * k, q + V(0, 0, -k * .6), q + s * k, c))
        for a, b in zip(rows, rows[1:]):
            self.face((a[0], a[1], b[1], b[0]), [x * 1.07 for x in b[3]]); self.face((a[1], a[2], b[2], b[1]), [x * .88 for x in b[3]])

    def stalk(self, pts, r0, r1, c, y=0.0):
        pts = [p + V(0, 0, y) for p in pts if self.fits(p, .004)]
        if len(pts) > 1:
            BT.tube(self.bm, pts, [r0 + (r1 - r0) * i / (len(pts) - 1) for i in range(len(pts))], 6, self.col, c, cap=False)

    def leaf(self, p, ang, L, W, kind, c, shade=1.0, y=0.0, tilt=None, rib=.12, fold=.22):
        """A leaf from p towards ang (0: up, + to the right), width W as a share of its length."""
        rng = self.rng; a, b = tilt or (rng.gauss(0, .35), rng.gauss(0, .25)); up = V(math.sin(ang), math.cos(ang)); f = Vector((0, -1, 0)); side = up.cross(f).normalized()
        R = Matrix.Rotation(a, 3, up) @ Matrix.Rotation(b, 3, side); side, up, n = R @ side, R @ up, R @ f; o = p + V(0, 0, y)
        pt = lambda x, t, lift=0.0: o + side * (x * 2 * L * W / 2 * 1.0) + up * (t * L) + n * (abs(x) * fold * L * W - t * t * .10 * L + lift)
        if not (self.fits(pt(0, 1)) and self.fits(pt(.5, .5)) and self.fits(pt(-.5, .5))):
            return False
        for s, k in ((1, 1.06), (-1, .90)):
            vs = [pt(s * x, t) for x, t in OUTLINE[kind]]; self.face(vs if s > 0 else vs[::-1], [x * shade * k for x in c])
        light = [x * shade + rib for x in c]; e = .016 / max(.3, W)
        self.face([pt(-e, .0, .004), pt(e, .0, .004), pt(e * .4, .93, .004), pt(-e * .4, .93, .004)], light)
        for x, t in VEINS.get(kind, ()):
            for s in (-1, 1):
                q = t * .62 if kind != "ivy" else .04
                self.face([pt(0, q, .004), pt(s * x, t, .005), pt(0, q + .03, .004)], light)
        return True

    def ball(self, p, r, c):
        TC.ball(self.bm, self.col, p, r, c)


C = BT.vcol
mix = lambda a, b, t: [x + (y - x) * t for x, y in zip(a, b)]


def blades(d, n, foot, size, width, c0s, c1s, spread=.75, curl=.9):
    """A tuft: n blades from a foot this wide, the outer ones leaning out and curling over."""
    rng, out = d.rng, []
    for k in range(n):
        x = (k + rng.uniform(.1, .9)) / n * 2 - 1; ang = x * spread + rng.uniform(-.16, .16); y = rng.uniform(-.1, .1)
        pts = d.curve(V(x * foot + rng.uniform(-.02, .02), 0), ang, rng.uniform(*size) * (1 - .18 * abs(x)), (1 if ang > 0 else -1) * rng.uniform(.1, curl) * (.4 + abs(x)), 10)
        d.blade(pts, width * rng.uniform(.75, 1.2), rng.choice(c0s), rng.choice(c1s), y, .80 + .22 * (y < 0) + rng.uniform(-.06, .06)); out.append(pts)
    return out


def p_grass_short(d):
    blades(d, 23, .15, (.28, .50), .034, [C("4C7427"), C("5A842C"), C("43682A")], [C("94A83E"), C("B9B64C"), C("7FA03A"), C("C9BE5A")], .95, 1.0)


def p_grass_dry(d):
    blades(d, 23, .15, (.26, .50), .030, [C("7A4A24"), C("8A5528"), C("6A4222")], [C("B08350"), C("C29C66"), C("9C6A3C"), C("CBAA76")], 1.0, 1.3)


def p_grass_rimed(d):
    rng = d.rng
    for pts in blades(d, 22, .15, (.28, .49), .030, [C("557A63"), C("4A6E5A"), C("62866C")], [C("A9C0B8"), C("C2D2CE"), C("93B0A5")], .95, 1.0):
        d.blade(pts, .050, C("9DB5AD"), C("F3F6F7"), .13, 1)  # the white rim
        pts = [p for p in pts if d.fits(p, .03)]
        for i in range(len(pts) * 2):  # crystals on the edges, thicker towards the tip
            t = rng.random() ** .6; q, e = TC.at(pts, min(.99, t)) if len(pts) > 1 else (None, None)
            if q and rng.random() < .35 + .6 * t:
                s = rng.choice((-1, 1)); a = math.atan2(e.x, e.z) + s * rng.uniform(.5, 1.1); L = rng.uniform(.008, .015)
                d.blade([q + V(0, 0, -.13), q + V(math.sin(a) * L, math.cos(a) * L, -.13)], .008, C("EEF2F3"), C("FFFFFF"))


def panicle(d, p, ang, L, c):
    """A loose seed head: short twigs to both sides with small grains."""
    rng = d.rng; axis = d.curve(p, ang, L, .5 if ang > 0 else -.5, 8); d.stalk(axis, .004, .002, C("A88F52"))
    for k in range(22):
        t = .04 + .95 * k / 21; q, e = TC.at(axis, min(.99, t)); a = math.atan2(e.x, e.z) + (1 if k % 2 else -1) * rng.uniform(.3, .75); m = L * (.42 * (1 - t) + .12)
        for j in range(4):
            r = q + V(math.sin(a), math.cos(a)) * m * (j + 1) / 4
            d.leaf(r, a + rng.uniform(-.4, .4), rng.uniform(.026, .040), .42, "thin", rng.choice(c), rng.uniform(.85, 1.1), rng.uniform(-.05, .0))


def p_grass_tall(d):
    rng = d.rng; c = [C("B8985A"), C("A88548"), C("C9AE70")]
    for k, (x, a, L) in enumerate(((-.07, -.52, .66), (-.03, -.20, .80), (.02, .10, .84), (.05, .36, .74), (.08, .62, .62))):
        pts = d.curve(V(x, 0), a * .55, L * .86, a * .75, 12); d.stalk(pts, .0055, .0035, C("99904C")); q, e = TC.at(pts, .99); panicle(d, q, math.atan2(e.x, e.z), .20, c)
    blades(d, 34, .12, (.42, .82), .025, [C("5C6C2E"), C("6C7834"), C("536230")], [C("9AA04C"), C("C0AE62"), C("868F42"), C("CDBB74")], .72, 1.5)


def p_reed(d):
    rng = d.rng; green = [C("5F7350"), C("6E8058"), C("546848")]
    for k in range(7):
        x = (k - 3) * .046; a = (k - 3) * .036 + rng.uniform(-.03, .03); H = 1.50 - .07 * abs(k - 3) - .13 * (k % 2); pts = d.curve(V(x, 0), a, H, a * .4, 16); y = .04 * (k % 3) - .04
        d.stalk(pts, .0095, .006, rng.choice([C("7F8A5C"), C("8C9260"), C("74825A")]), y)
        for j in range(9):  # long leaves, left and right in turn
            t = .10 + .80 * j / 8 + rng.uniform(-.03, .03); q, e = TC.at(pts, t); s = 1 if (j + k) % 2 else -1; L = rng.uniform(.24, .40) * (1 - .30 * t)
            d.blade(d.curve(q, math.atan2(e.x, e.z) + s * rng.uniform(.30, .55), L, s * rng.uniform(.2, 1.5), 9), .030, rng.choice(green), mix(rng.choice(green), C("A3A674"), .5), y - .02, rng.uniform(.82, 1.08), .6)
        q, e = TC.at(pts, .985); ang = math.atan2(e.x, e.z); P = .34; axis = d.curve(q, ang, P, .3 if a > 0 else -.3, 8)
        for j in range(120):  # the feathery plume
            t = rng.random() ** 1.1; o, f = TC.at(axis, min(.99, t)); s = rng.choice((-1, 1)); L = .115 * math.sin(math.pi * (.14 + .80 * t)) + .02
            d.blade(d.curve(o, math.atan2(f.x, f.z) + s * rng.uniform(.10, .55), L, s * .4, 4), .009, rng.choice([C("6E5038"), C("80603F")]), rng.choice([C("A5835C"), C("94704C"), C("B99A74")]), y - .03 - rng.random() * .04, rng.uniform(.85, 1.12))


def p_rye(d):
    rng = d.rng; straw = [C("B99A50"), C("A88A46"), C("C6A95E")]
    for k in range(7):
        x = (k - 3) * .030; a = (k - 3) * .050 + rng.uniform(-.02, .02); H = 1.44 - .05 * abs(k - 3) - .26 * (k % 2); pts = d.curve(V(x, 0), a, H, a * .5, 14); y = .03 * (k % 3)
        d.stalk(pts, .0085, .005, rng.choice(straw), y)
        for j in range(3):
            q, e = TC.at(pts, .14 + .22 * j + rng.uniform(-.05, .05)); s = 1 if (j + k) % 2 else -1
            d.blade(d.curve(q, math.atan2(e.x, e.z) + s * rng.uniform(.25, .5), rng.uniform(.22, .36), s * rng.uniform(1.2, 2.6), 10), .020, rng.choice(straw), C("D9C27E"), y - .02, rng.uniform(.78, 1.0))
        q, e = TC.at(pts, .99); axis = d.curve(q, math.atan2(e.x, e.z), .33, .35 if a > 0 else -.35, 8)
        for j in range(22):  # the ear: grains in rows, a long awn on each
            t = j / 21; o, f = TC.at(axis, min(.99, t)); s = 1 if j % 2 else -1; b = math.atan2(f.x, f.z); n = V(f.z, -f.x); w = .62 + .5 * math.sin(math.pi * min(1, t + .15))
            d.blade(d.curve(o + n * s * .012, b + s * rng.uniform(.14, .26), .19 - .05 * t, -s * .1, 5), .0065, C("CDAE66"), C("E8D59A"), y - .035)
            d.leaf(o + n * s * .008, b + s * .30, .082 * w, .48, "oval", rng.choice([C("D3AC55"), C("C79C48"), C("DDBB6A")]), rng.uniform(.9, 1.08), y - .05, (s * .3, 0))


def p_thistle(d):
    rng = d.rng; green = [C("54774A"), C("496A42"), C("618453")]; stem = C("5F7C4C"); main = d.curve(V(0, 0), -.04, 1.50, .10, 16); ends = [(main, .99, 1.0)]; d.stalk(main, .017, .009, stem, .02)
    for t, a, L in ((.50, .62, .42), (.62, -.66, .42), (.78, .55, .25), (.30, -.6, .30)):
        q, e = TC.at(main, t); pts = d.curve(q, math.atan2(e.x, e.z) + a, L, -a * .9, 9); d.stalk(pts, .011, .007, stem, .01); ends.append((pts, .99, .82))
        for s in (.35, .7):
            o, f = TC.at(pts, s); d.leaf(o, math.atan2(f.x, f.z) + (1 if a > 0 else -1) * .9, .17, .62, "thistle", rng.choice(green), 1, -.01)
    for j in range(15):  # spiny leaves, big at the foot
        t = .03 + .86 * j / 14; q, e = TC.at(main, t); s = 1 if j % 2 else -1
        d.leaf(q, math.atan2(e.x, e.z) + s * (1.25 - .45 * t), .40 * (1 - .60 * t) * rng.uniform(.9, 1.1), .58, "thistle", rng.choice(green), rng.uniform(.82, 1.08), rng.uniform(-.04, .03), (s * .3, rng.uniform(-.1, .2)), .16)
    for pts, t, k in ends:  # a green ball of scales, a purple tuft out of it
        q, e = TC.at(pts, t); a = math.atan2(e.x, e.z); r = .066 * k; up = V(math.sin(a), math.cos(a)); c = q + up * r * .7
        for j in range(30):
            x = rng.uniform(-1, 1); d.blade(d.curve(c + up * r * .5 + V(up.z, -up.x) * x * r * .6, a + x * .75, r * rng.uniform(1.7, 2.1), x * .3, 4), .013, C("8A4A92"), rng.choice([C("B874BC"), C("A45CAA"), C("C88CCB")]), -.02 - rng.random() * .03, rng.uniform(.88, 1.1), 1)
        d.ball(c + V(0, 0, -.05), r, C("5B7A4C"))
        for j in range(16):
            b = a + (j % 8 - 3.5) * .34; o = c + V(math.sin(b), math.cos(b), 0) * r * (.35 if j < 8 else -.25); d.leaf(o, b, r * .85, .5, "thin", C("6E8E5A"), .95, -.11, (0, 0))


def p_fern(d):
    """One bracken frond: side fronds in pairs, each with rows of small leaflets."""
    rng = d.rng; greens = [C("4E7A34"), C("5A8A3C"), C("43692E"), C("6A9746")]; main = d.curve(V(0, 0), 0, .97, .10, 14); d.stalk(main, .0085, .003, C("7A7A40"), -.02)
    for k in range(14):
        t = .14 + .84 * k / 13
        for s in (-1, 1):
            q, e = TC.at(main, t); L = .455 * (1 - t) ** .72 * min(1, .62 + 1.6 * t) + .02; ang = math.atan2(e.x, e.z) + s * (1.20 - .42 * t)
            pts = d.curve(q, ang, L, -s * .25, 8); d.stalk(pts, .004, .0015, C("6F8040"), -.015); n = max(3, round(L / .019)); c = rng.choice(greens)
            for j in range(n + 1):
                u = j / n; o, f = TC.at(pts, min(.99, .04 + .96 * u)); m = min(.030, L * .13) * (1 - .60 * u) + .007; b = math.atan2(f.x, f.z)
                for r in ((-1, 1) if j < n else (0,)):
                    d.leaf(o, b + r * 1.10, m, .62, "thin", c, rng.uniform(.80, 1.08) * (.94 + .10 * (r == s)), rng.uniform(-.01, .02), (r * .25, 0))


def p_nettle(d):
    rng = d.rng; greens = [C("4C7636"), C("578440"), C("42682F")]; main = d.curve(V(0, 0), .0, 1.36, .05, 14); d.stalk(main, .013, .007, C("6F8646"), .0)
    for k in range(9):
        t = .12 + .86 * k / 8; q, e = TC.at(main, min(.99, t)); L = .33 * math.sin(math.pi * (.30 + .62 * t)) + .04
        for s in (-1, 1):
            turn = .55 if k % 2 else 1.0  # every second pair points to the viewer: shorter
            if t > .45 and k < 8:
                for j in range(2):  # strings of small flowers
                    x = s * rng.uniform(.03, .07); pts = d.curve(q + V(x * .3, 0), s * 2.3, rng.uniform(.08, .12), s * .6, 5)
                    for i in range(9):
                        o, _ = TC.at(pts, i / 9); d.ball(o + V(rng.uniform(-.006, .006), 0, -.05), .0065, C("A3AE72"))
            d.leaf(q, s * (1.45 - .55 * t ** 2 + rng.uniform(-.12, .12)) * (1 if k % 2 == 0 else .95), L * (.82 if k % 2 else 1), .58, "saw", rng.choice(greens), (.88 if k % 2 else 1.02) + rng.uniform(-.05, .05), .02 if k % 2 else -.02 - .004 * k, (s * .35 / turn, -.15))
    for s in (-.35, .0, .35):
        d.leaf(TC.at(main, .97)[0], s, .10, .5, "saw", C("6A9648"), 1.05, -.06, (0, 0))


def p_nettle_top(d):
    """From above: pairs of leaves crosswise, smaller towards the middle."""
    c = V(0, .25)
    for k, (L, a0) in enumerate(((.235, .78), (.215, 0), (.15, .78), (.10, 0), (.055, .78))):
        for j in range(4):
            d.leaf(c, a0 + j * math.pi / 2 + (.25 if k in (2, 3) else 0), L, .58, "saw", [C("42682F"), C("4C7636"), C("578440"), C("659148"), C("7AA556")][k], 1, -.03 * k, (d.rng.uniform(-.12, .12), 0))


def trefoil(d, q, a, L, c, y, kind="saw"):
    for s, m in ((-1, .82), (1, .82), (0, 1)):
        d.leaf(q + V(math.sin(a), math.cos(a)) * L * (.12 if s else .28), a + s * 1.15, L * m, .68, kind, c, d.rng.uniform(.88, 1.08), y - .012 * (s == 0))


def blackberry(d, p, r, c):
    for k in range(17):
        a = k * 2.4; q = math.sqrt(k / 17) * r; d.ball(p + V(math.cos(a) * q, math.sin(a) * q * 1.12, -.06 - (r - q) * .6), r * .36, c)


def p_bramble(d):
    """A cane with leaves of three, thorns, and berries near its end. The card's bend makes the arch."""
    rng = d.rng; greens = [C("3F6230"), C("4B7338"), C("365529"), C("587F40")]; main = d.curve(V(0, 0), .06, .95, -.14, 14); cane = C("7A3E34"); d.stalk(main, .0115, .005, cane, -.015)
    for k in range(17):
        q, e = TC.at(main, .05 + .88 * k / 16); s = 1 if k % 2 else -1; a = math.atan2(e.x, e.z) + s * 1.1; d.blade([q, q + V(math.sin(a), math.cos(a)) * .022], .010, cane, C("9C5E4C"), -.02, 1, 1)
    for k in range(13):
        t = .10 + .88 * k / 12; q, e = TC.at(main, min(.98, t)); s = 1 if k % 2 else -1; a = math.atan2(e.x, e.z) + (s * rng.uniform(.75, 1.15) if k < 12 else 0); L = rng.uniform(.07, .16) * (1 - .4 * t)
        pts = d.curve(q, a, L, s * .2, 5); d.stalk(pts, .0045, .003, C("6E5A3A"), -.01); trefoil(d, pts[-1], a + s * .15, rng.uniform(.165, .200) * (1 - .25 * t), rng.choice(greens), rng.uniform(-.05, .03))
    for x, z in ((.17, .84), (-.19, .70)):
        q, _ = TC.at(main, z); p = V(x, z - .02); d.stalk([q, q.lerp(p, .5) + V(0, .02), p], .004, .003, C("6E5A3A"), -.07)
        for dx, dz, c in ((0, 0, "23202E"), (.045, -.030, "2B2536"), (-.038, -.040, "1E1B28"), (.006, -.066, "5C2430")):
            blackberry(d, p + V(dx, dz, -.02), .024, C(c))


def p_berries(d):
    for x, z, r, c in ((-.07, .30, .050, "23202E"), (.07, .34, .048, "2B2536"), (.02, .20, .050, "1E1B28"), (-.09, .16, .042, "5C2430"), (.12, .20, .044, "272231")):
        d.stalk([V(0, .47), V(x * .5, (z + .5) / 2), V(x, z + r)], .006, .005, C("6E5A3A")); blackberry(d, V(x, z), r, C(c))


def flower_stem(d, c, r=.008, hairs=False, top=.97):
    pts = [V(.012 * math.sin(k * 1.1) * math.sin(math.pi * k / 10), top * k / 10) for k in range(11)]; d.stalk(pts, r, r * .75, C(c))
    for k in range(46 if hairs else 0):
        q, _ = TC.at(pts, .04 + .9 * k / 46); s = 1 if k % 2 else -1; d.blade([q, q + V(s * .020, .006)], .004, C(c), C("A8B88A"), -.01, 1, 1)
    return pts


def p_poppy_stem(d):
    flower_stem(d, "64804A", .0085, True)


def p_poppy_pod(d):
    """A stem with a ripe seed pod."""
    q = flower_stem(d, "64804A", .0075, True, .87)[-1]
    for k in range(5):
        d.leaf(q, (k - 2) * .30, .085, .50, "oval", C("8FA06C"), .84 + .06 * (k % 3), -.02 - .01 * (2 - abs(k - 2)), (0, 0), .06)
    d.face([q + V(-.036, .080, -.06), q + V(.036, .080, -.06), q + V(.028, .100, -.06), q + V(-.028, .100, -.06)], C("6B6A48"))


def p_cornflower_stem(d):
    rng = d.rng; pts = flower_stem(d, "6E8668", .007)
    for k in range(10):
        q, _ = TC.at(pts, .03 + .72 * k / 9); s = 1 if k % 2 else -1; d.blade(d.curve(q, s * rng.uniform(.25, .42), rng.uniform(.17, .25), s * .15, 6), .015, C("657F62"), C("93A88A"), -.01, rng.uniform(.88, 1.08))
    d.leaf(pts[-1] - V(0, .075), 0, .085, .50, "oval", C("6C7C56"), 1, -.03, (0, 0)); d.leaf(pts[-1] - V(0, .05), 0, .05, .6, "oval", C("55663F"), 1, -.04, (0, 0))


def p_dandelion_leaf(d):
    d.leaf(V(0, .005), 0, .475, .40, "dandelion", C("4F7C34"), 1, 0, (0, 0), .20)


def p_poppy_leaf(d):
    d.leaf(V(0, .005), 0, .475, .80, "poppy", C("557E42"), 1, 0, (0, 0), .14)


def petal(d, c, a, L, W, c0, c1, y, waves=4):
    """A broad petal from the middle: pale or dark at its foot (c0), c1 at the rim."""
    rows = 5; n = 8; f = lambda i, j: (a + (j / n - .5) * W * (.55 + .45 * min(1, i / rows * 1.5)), L * i / rows * (1 + .035 * math.cos(j * waves) * (i == rows) - .20 * (abs(j / n - .5) * 2) ** 3 * (i / rows)))
    P = [[c + V(math.sin(t) * r, math.cos(t) * r, y - .08 * (r / L) ** 2 * L + .012 * math.sin(j * 2.4) * i / rows) for j in range(n + 1) for t, r in (f(i, j),)] for i in range(rows + 1)]
    for i in range(rows):
        for j in range(n):
            k = mix(c0, c1, min(1, (i + .8) / rows * 1.25)); e = .96 + .07 * (j % 2) - .10 * (abs(j / n - .5) * 2) ** 2; self_pts = [P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j]]
            d.face(self_pts if i else self_pts[1:], [x * e for x in k])


def p_poppy(d):
    c = V(0, .25)
    for k in range(4):
        petal(d, c, k * math.pi / 2 + .4, .235 if k % 2 else .222, 2.05, C("7A1E16"), C("CE3B28") if k % 2 else C("BC3022"), -.04 * (k % 2))
    for k in range(34):
        a = k * 2.4; r = .035 + .035 * ((k * 7) % 10) / 10; d.stalk([c + V(0, 0, -.12), c + V(math.sin(a) * r, math.cos(a) * r, -.13)], .002, .002, C("1E1A20")); d.ball(c + V(math.sin(a) * r, math.cos(a) * r, -.14), .0075, C("241E26"))
    d.ball(c + V(0, 0, -.14), .030, C("6F7F4A"))


def p_cornflower(d):
    rng = d.rng; c = V(0, .25); blue = [C("3F57B5"), C("4C68C8"), C("3A4DA2")]
    for ring, (n, r0, L, y) in enumerate(((11, .05, .175, 0), (8, .03, .13, -.05))):
        for k in range(n):  # trumpets with a toothed rim
            a = k * 2 * math.pi / n + ring * .3 + rng.uniform(-.08, .08); col = rng.choice(blue); u, s = V(math.sin(a), math.cos(a)), V(math.cos(a), -math.sin(a)); o = c + u * r0 + V(0, 0, y - .01 * (k % 2))
            for j in range(5):
                x = (j - 2) / 2; d.face([o - s * .006, o + s * .006, o + u * L * .62 + s * (x + .32) * .040, o + u * L * (1 - .10 * abs(x)) + s * x * .058, o + u * L * .62 + s * (x - .32) * .040], [v * (1.12 - .10 * (j % 2)) for v in col])
    for k in range(30):
        a = k * 2.4; r = .062 * math.sqrt(k / 30); d.blade([c + V(math.sin(a) * r * .5, math.cos(a) * r * .5, -.09), c + V(math.sin(a) * (r + .025), math.cos(a) * (r + .025), -.13)], .011, C("4A2E72"), C("8A68B0"), 0, 1, 1)


def p_dandelion(d):
    rng = d.rng; c = V(0, .25)
    for n, L, y, col in ((30, .232, 0, "D9A420"), (26, .19, -.03, "E8B72C"), (20, .14, -.06, "F0C53C"), (14, .085, -.09, "E3A824")):
        for k in range(n):
            a = k * 2 * math.pi / n + rng.uniform(-.07, .07); d.blade([c + V(0, 0, y), c + V(math.sin(a), math.cos(a)) * L * .6 + V(0, 0, y - .01), c + V(math.sin(a), math.cos(a)) * L * rng.uniform(.92, 1) + V(0, 0, y)], .042, C(col), C(col), 0, rng.uniform(.86, 1.10), 1)


def p_clock(d):
    rng = d.rng; c = V(0, .25)
    for k in range(120):
        a = k * 2.39996; r = .205 * math.sqrt((k + .5) / 120); p = c + V(math.sin(a) * r, math.cos(a) * r, -.2 * math.sqrt(max(0, 1 - (r / .21) ** 2))); m = rng.uniform(.026, .032)
        for j in range(6):
            b = a + j * math.pi / 3; d.blade([p, p + V(math.sin(b), math.cos(b)) * m], .0085, C("D8DAD2"), C("F4F5F0"), 0, rng.uniform(.86, 1.02), 1)
    d.ball(c + V(0, 0, -.02), .13, C("B9B7A4")); d.ball(c + V(0, 0, -.16), .03, C("8C7B58"))


def p_cabbage(d):
    d.leaf(V(0, .012), 0, .465, 1.0, "round", C("6F9A62"), 1, 0, (0, 0), .30, .10)
    d.face([V(-.022, .01, -.02), V(.022, .01, -.02), V(.006, .40, -.02), V(-.006, .40, -.02)], C("C6D6AE"))


def p_cabbage_heart(d):
    c = V(0, .25); n = 40
    for r, y, col in ((.236, .10, "7FA86C"),):
        d.face([c + V(math.sin(k * 2 * math.pi / n) * r, math.cos(k * 2 * math.pi / n) * r, y) for k in range(n)], C(col))
    for k in range(6):  # leaves wrapped over each other, their foot outside
        a = k * 2.4 + .4; p = c + V(math.sin(a), math.cos(a)) * (.225 - .018 * k); d.leaf(p, a + math.pi, .36 - .030 * k, 1.05, "round", mix(C("82AB6E"), C("B2CC92"), k / 5), 1, .04 - .025 * k, (.10, 0), .16, .05)


def p_potato(d):
    rng = d.rng; greens = [C("45702F"), C("528039"), C("3C6229"), C("5F8E44")]
    for m, (a, L) in enumerate(((-.50, .72), (.46, .74), (-.04, .90), (-.95, .50), (.95, .50))):
        main = d.curve(V(a * .05, 0), a, L, -a * .5, 10); d.stalk(main, .010, .005, C("6A8048"), .01 * m)
        for k in range(7):
            t = .20 + .80 * k / 6; q, e = TC.at(main, min(.98, t)); s = 1 if (k + m) % 2 else -1; b = math.atan2(e.x, e.z) + (s * .95 if k < 6 else 0); arm = d.curve(q, b, .13, 0, 3); d.stalk(arm, .0045, .003, C("6A8048"))
            for j, (u, w) in enumerate(((.35, -1), (.45, 1), (.8, -1), (.9, 1), (1, 0))):
                o, f = TC.at(arm, min(.99, u)); d.leaf(o, b + w * 1.05, rng.uniform(.115, .145) * (1.2 if w == 0 else 1), .62, "oval", rng.choice(greens), rng.uniform(.84, 1.08), rng.uniform(-.06, .04))


IVY = [C("55733F"), C("4B693B"), C("62804C"), C("425C35"), C("6D8A58")]


def vine(d, pts, size, step, r=.006, colour="6B5A40", y=0.0, dark=0.0):
    """A stem with ivy leaves left and right in turn, smaller towards its tip."""
    rng = d.rng; pts = [p for p in pts if d.fits(p, .02)]
    if len(pts) < 3:
        return
    d.stalk(pts, r, .0022, C(colour), y + .03); L = sum((b - a).length for a, b in zip(pts, pts[1:])); n = max(3, round(L / step))
    for k in range(n + 1):
        t = k / n; q, e = TC.at(pts, min(.99, t)); s = 1 if k % 2 else -1; m = size * (1 - .55 * t ** 2.5) * rng.uniform(.82, 1.12); a = math.atan2(e.x, e.z) + s * rng.uniform(.8, 1.5); foot = q + V(math.sin(a), math.cos(a)) * m * .35
        d.stalk([q, foot], .0022, .0018, C("7E8A58"), y); hang = math.atan2(math.sin(a) * .9, math.cos(a) * .9 + .10)
        d.leaf(foot, hang, m, .98, "ivy", rng.choice(IVY), (rng.uniform(.84, 1.10) + .10 * t) * (1 - dark), y - rng.uniform(0, .05), (rng.gauss(0, .30), rng.gauss(0, .25)), .16)


def climb(d, p, ang, L, pull=0.0, wild=.22, n=16):
    """A stem that wanders, pulled to the angle "pull"."""
    pts = [p]
    for _ in range(n):
        ang += (pull - ang) * .16 + d.rng.uniform(-wild, wild); pts.append(pts[-1] + V(math.sin(ang), math.cos(ang)) * (L / n))
    return pts


def p_ivy_01(d):
    rng = d.rng
    for k in range(7):  # woody stems, crossing low down
        x = (k - 3) * .060; pts = climb(d, V(x, 0), -(k - 3) * .16 + rng.uniform(-.2, .2), .75, (k - 3) * .22, .2, 9); d.stalk(pts, .021 - .002 * abs(k - 3), .010, C(("6E5843", "7C6650", "5F4C3A")[k % 3]), .10 - .02 * (k % 2))
    for k in range(20):  # dark leaves behind
        x = rng.uniform(-.26, .26); vine(d, climb(d, V(x, rng.uniform(.22, .6)), x * 1.2, rng.uniform(.5, .95), x * 1.2), .105, .058, y=.06, dark=.28)
    for x, z, a, L in ((0, .25, .02, 1.70), (-.10, .25, -.28, 1.45), (.12, .25, .28, 1.45), (-.16, .22, -.60, 1.10), (.18, .22, .60, 1.12), (.05, .3, .12, 1.35), (-.05, .3, -.14, 1.40), (-.14, .30, -1.0, .72), (.16, .34, 1.0, .74),
                       (-.04, .2, -.4, 1.0), (.06, .2, .42, 1.0), (0, .5, .2, 1.0), (.0, .5, -.2, 1.0)):
        vine(d, climb(d, V(x, z), a, L, a * .55), .120, .062)
    for s in (-1, 1):
        vine(d, climb(d, V(s * .12, .12), s * .9, .42, s * 1.2, .1, 8), .13, .12)


def p_ivy_02(d):
    rng = d.rng; top = d.h - .14
    for k in range(34):  # the body under the wall's top
        x = rng.uniform(-1.08, 1.08); vine(d, climb(d, V(x, top), math.pi + x * .1, rng.uniform(.24, .46) * (1.25 - .62 * abs(x)), math.pi), .115, .056, y=.06, dark=.26)
    for k in range(27):
        x = -1.14 + 2.28 * k / 26 + rng.uniform(-.03, .03); L = (1.32 if k % 4 == 1 else 1.02 if k % 2 else .68) * (1 - .30 * abs(x)) * rng.uniform(.88, 1.06)
        vine(d, climb(d, V(x, top + .03), math.pi + rng.uniform(-.3, .3), L, math.pi, .16), .112, .060, colour="5F6B42")
    for k in range(44):  # leaves over the edge
        x = -1.15 + 2.3 * k / 43; d.leaf(V(x, top + rng.uniform(-.05, .02)), rng.uniform(-.9, .9), rng.uniform(.09, .125), .98, "ivy", rng.choice(IVY), rng.uniform(.95, 1.15), -.09, None, .16)


def p_ivy_03(d):
    for x, a, L in ((-.02, .0, 1.16), (-.10, -.42, .86), (.08, .36, .98), (-.12, -.75, .58), (.10, .78, .66), (.03, .16, .72)):
        vine(d, climb(d, V(x, 0), a, L, a * .62, .20), .100, .088, .0065, "66793F")


def p_puff(d):
    rng = d.rng; c = V(0, d.h * .42)
    for k in range(46):
        t = (k + .5) / 46; a = k * 2.39996; r = .34 * math.sqrt(1 - t) * d.w; p = c + V(math.sin(a) * r, math.cos(a) * r)
        d.leaf(p, math.pi + rng.uniform(-.8, .8) + .5 * math.sin(-a), rng.uniform(.11, .14), .98, "ivy", rng.choice(IVY), .74 + .36 * t, .06 - .16 * t, None, .16)


p_puff_a = p_puff_b = p_puff


def p_cone(d):
    """The scales of a pine cone, rows shifted by half a scale; goes on around x (u around the cone, v from its foot to its tip)."""
    d.face([V(-.6, -.1, .3), V(.6, -.1, .3), V(.6, 1.1, .3), V(-.6, 1.1, .3)], C("2E2119")); rows, n = 9, 7
    for j in range(rows + 2):
        for k in range(-1, n + 1):
            c = V((k + .5 * (j % 2)) / n - .43, (j - .9) / rows, .02 * j); w, h = .5 / n, 1.45 / rows; tone = mix(C("6E4E34"), C("8A6646"), ((k % n) * 5 + j * 3) % 7 / 7)
            rim = [(-.75, .0), (-1.0, .5), (-.62, .88), (0, 1.0), (.62, .88), (1.0, .5), (.75, 0)]; mid = c + V(0, h * .62, -.05)
            P = [c + V(x * w, z * h, 0) for x, z in rim]
            for a, b in zip(P, P[1:]):
                d.face((a, mid, b), [x * (1.18 if b.z > mid.z else .80) for x in tone])
            d.ball(mid + V(0, .01, .006), .012, C("A98A66"))


def rect_render(ob, w, h, unit, path, normal_pass):
    scn = bpy.context.scene; scn.render.resolution_x, scn.render.resolution_y = w, h
    BT.render_cell(ob, "front", max(w, h) / unit, path, normal_pass)


def paint_sheet(sheet, only=()):
    """<sheet>_albedo.png and <sheet>_normal.png. only: paint just these pictures, keep the others."""
    spec = SHEETS[sheet]; BT.setup_render(512); bpy.context.scene.cycles.samples = 32
    files = {k: os.path.join(BT.TEX, f"{sheet}_{k}.png") for k in ("albedo", "normal")}; keep = only and os.path.exists(files["albedo"])
    size = spec.get("size", SHEET); alb = BT.load_px(files["albedo"]) if keep else np.zeros((size, size, 4), np.float32)
    nrm = BT.load_px(files["normal"]) if keep else np.tile(np.float32([.5, .5, 1, 1]), (size, size, 1))
    for name, (x, y, w, h) in spec["cells"].items():
        if keep and name not in only:
            continue
        d = Paint(w / spec["unit"], h / spec["unit"], BT.stable(name)); globals()["p_" + name](d)
        ob = BT.link(bpy.data.objects.new(name, BT.mesh_from_bm(name, d.bm))); ob.location = (0, 0, -d.h / 2); out = []
        for normal in (False, True):
            ob.data.materials.clear(); ob.data.materials.append(BT.emission_mat("n" if normal else "c", normal=normal))
            path = os.path.join(BT.TMP, f"{sheet}_{name}_{'n' if normal else 'c'}.png"); rect_render(ob, w, h, spec["unit"], path, normal); out.append(BT.load_px(path))
        bpy.data.objects.remove(ob, do_unlink=True); c, n = out
        if name == "cabbage":  # eaten by caterpillars
            yy, xx = np.mgrid[0:h, 0:w]; rng = random.Random(3)
            for _ in range(11):
                a, r = rng.uniform(0, 6.28), rng.uniform(.18, .40) * w; s = rng.uniform(4, 11)
                c[((xx - w / 2 - math.cos(a) * r) / s) ** 2 + ((yy - h / 2 - math.sin(a) * r) / s * 1.4) ** 2 < 1, 3] = 0
        m = c[..., 3] > .5; c[~m, :3] = c[m][:, :3].mean(axis=0) * .95 if m.any() else 0  # no dark fringes when the texture is filtered
        k = n[..., 3:4]; n = np.concatenate([n[..., :3] * k + np.array([.5, .5, 1]) * (1 - k), np.ones_like(k)], axis=2)
        alb[y:y + h, x:x + w], nrm[y:y + h, x:x + w] = c, n
        print(f"PICTURE {name}: {m.mean():.0%} covered")
    BT.save_px(alb, files["albedo"]); BT.save_px(nrm, files["normal"])


# ---------------------------------------------------------------- the plants

# size: (height, width). far: cards that stay in LOD 1 are drawn this much wider.
PLANTS = {
    "grass_short": dict(size=(.25, .42)), "grass_tall": dict(size=(.90, .95)), "rye_thistle": dict(size=(1.20, .85)), "reed": dict(size=(1.80, 1.0)),
    "grass_dry": dict(size=(.30, .50)), "grass_rimed": dict(size=(.30, .50)),
    "bramble": dict(size=(.80, 1.50)), "fern": dict(size=(.70, 1.10)), "nettle": dict(size=(.80, .75)),
    "poppy": dict(size=(.50, .48)), "cornflower": dict(size=(.50, .46)), "dandelion": dict(size=(.20, .40)),
    "twigs": dict(size=None), "branch_dead": dict(size=None), "cones_bark": dict(size=None),
    "cabbage_row": dict(size=None), "potato_row": dict(size=None), "tilled_end": dict(size=None),
    "ivy_01": dict(size=None, sheet="ivy"), "ivy_02": dict(size=None, sheet="ivy"), "ivy_03": dict(size=None, sheet="ivy"),
}


class GroundPlant:
    def __init__(self, pid):
        self.pid, self.spec, self.rng = pid, PLANTS[pid], random.Random(BT.stable(pid))
        self.sheet = self.spec.get("sheet", "ground_plants"); self.cards, self.solids = [], []  # solids: functions (LOD) that return objects
        getattr(self, "ivy" if self.sheet == "ivy" else pid)()

    def card(self, cell, p, U, N, L, grid=(1, 2), bend=0.0, cup=0.0, bowl=0.0, width=1.0, middle=False, far=True, lit=None, far_grid=(1, 1)):
        """A picture of height L standing on p (or with its middle there), along U, its face towards N. It bends away from N; its sides
        fold away too (cup); bowl > 0: the rim rises towards N. lit: normal for the light, None: round, out of the plant."""
        N = (N - U * N.dot(U)).normalized()
        self.cards.append(dict(cell=cell, p=Vector(p), U=U, N=N, L=L, grid=grid, bend=bend or .001, cup=cup, bowl=bowl, width=width, middle=middle, far=far, lit=lit, phase=self.rng.random(), mir=self.rng.random() < .5,
                               far_grid=far_grid))

    def ring(self, cell, n, L, lean, bend, foot=.03, turn=0.0, at=(0, 0, 0), **more):
        """n cards in a circle, leaning out by lean degrees (lo, hi), curling over by bend."""
        rng = self.rng
        for k in range(n):
            az = turn + (k + rng.uniform(-.18, .18)) * 2 * math.pi / n; a = math.radians(rng.uniform(*lean)); o = polar(az, 1)
            self.card(cell, Vector(at) + o * foot, o * math.sin(a) + UP * math.cos(a), UP * math.sin(a) - o * math.cos(a), L * rng.uniform(.90, 1.08), bend=rng.uniform(*bend), far=n < 4 or k % 2 == 0, **more)

    # ---- grasses

    def tuft(self, cell, L):
        self.ring(cell, 5, L, (24, 40), (.4, .8), -.02, width=.85); self.ring(cell, 3, L * 1.05, (4, 14), (.1, .3), -.01, .5, width=.8)

    def grass_short(self): self.tuft("grass_short", .27)
    def grass_dry(self): self.tuft("grass_dry", .32)
    def grass_rimed(self): self.tuft("grass_rimed", .32)

    def grass_tall(self):
        self.ring("grass_tall", 5, .92, (15, 26), (.3, .6), -.02, width=.72); self.ring("grass_tall", 3, .98, (3, 10), (.05, .25), -.02, .5, width=.8)

    def reed(self):
        self.ring("reed", 5, 1.80, (7, 13), (.10, .25), .09, width=.9); self.ring("reed", 3, 1.90, (1, 5), (0, .1), -.02, .6, width=.9)

    def rye_thistle(self):
        self.ring("rye", 6, 1.26, (5, 16), (.1, .35), .03)
        for k in range(3):
            az = .7 + k * 2.1; o = polar(az, 1); lean = math.radians(13)
            for j in range(2):
                f = polar(az + j * math.pi / 2 + .3, 1); self.card("thistle", o * .13, (o * math.sin(lean) + UP * math.cos(lean)).normalized(), f, .98 - .10 * k, bend=.05, far=j == 0 or k == 0)

    # ---- undergrowth

    def bramble(self):
        rng = self.rng
        for k in range(7):  # canes that rise, arch over and come down
            az = k * 2 * math.pi / 7 + rng.uniform(-.2, .2); a = math.radians((4, 30, 17)[k % 3]); o = polar(az, 1); L = (1.45, .92, 1.15)[k % 3]; U = o * math.sin(a) + UP * math.cos(a)
            self.card("bramble", o * .05, U, Matrix.Rotation((-1) ** k * rng.uniform(.45, .85), 3, U) @ (UP * math.sin(a) - o * math.cos(a)), L, (1, 4), (2.2, 1.5, 1.9)[k % 3], 0, width=.95, far=k % 3 != 1, far_grid=(1, 2))
        for k in range(10):  # the thick middle, upright: seen from the side
            az = k * 2.4; r = .05 + .30 * (k / 10) ** .5; self.card("bramble", polar(az, r), (UP + polar(az, .10 + .5 * r)).normalized(), polar(az * 1.3 + k, 1), rng.uniform(.82, .98) - .85 * r, (1, 1), .2, width=1.1, far=k % 2 == 0)
        for k in range(3):
            o = polar(.4 + k * 2.1, 1); self.card("berries", o * .46 + UP * .42, UP, o + UP * .3, .17, (1, 1), far=False)

    def fern(self):
        rng = self.rng
        for k in range(9):
            az = k * 2 * math.pi / 9 + rng.uniform(-.15, .15); a = math.radians((16, 46, 30)[k % 3]); o = polar(az, 1); L = (.86, .74, .82)[k % 3]
            N = Matrix.Rotation(rng.uniform(-.25, .25), 3, UP) @ (UP * math.sin(a) - o * math.cos(a))
            self.card("fern", o * .03, o * math.sin(a) + UP * math.cos(a), N, L, (1, 3), rng.uniform(.8, 1.1), width=.85, far=k % 3 != 1)

    def nettle(self):
        rng = self.rng
        for k in range(7):
            r, az = (0, 0) if k == 0 else (.20 if k % 2 else .25, k * 2 * math.pi / 6); p = polar(az, r); H = .80 - (.02 if k == 0 else rng.uniform(.08, .24)); U = (UP + polar(az, .12 if k else 0)).normalized()
            for j in range(2):
                self.card("nettle", p, U, polar(k * 1.3 + j * math.pi / 2, 1), H, (1, 1), far=j == 0)
            self.card("nettle_top", p + U * H * .90, polar(k * 1.9, 1), U, .30, (1, 1), middle=True, far=k < 4, lit=UP)

    def flower(self, stem, head, p, H, size, bowl, tilt, az, far, stem_bend=.25):
        """A stem of two crossed cards (one further away) and a bowl-shaped flower on its tip."""
        U = (UP + polar(az, math.tan(tilt) * .45)).normalized(); side = polar(az, 1); tip = p + U * H * .965
        for j in range(2):
            self.card(stem, p, U, polar(az + .8 + j * math.pi / 2, 1), H, (1, 1), far=far and j == 0)
        N = (UP * math.cos(tilt) + side * math.sin(tilt)).normalized(); along = (polar(az + 1.57, 1)).normalized()
        if head:
            self.card(head, tip, along, N, size, (2, 2), bowl=bowl, middle=True, far=far, lit=(N + UP * .6).normalized())

    def poppy(self):
        rng = self.rng
        for k, (r, H, az) in enumerate(((.02, .49, .3), (.13, .42, .9), (.14, .44, 2.3), (.13, .37, 3.7), (.15, .41, 5.1))):
            self.flower("poppy_stem", "poppy", polar(az, r * .35), H, .125, 1.5, .35 if k == 0 else rng.uniform(.45, .75), az, True)
        for az, H in ((1.6, .42), (4.4, .38), (3.0, .33)):
            self.card("poppy_pod", polar(az, .05), (UP + polar(az, .32)).normalized(), polar(az + .6, 1), H, (1, 1), far=False)
        self.ring("poppy_leaf", 6, .21, (38, 66), (.3, .7), .015)

    def cornflower(self):
        rng = self.rng
        for k in range(7):
            az = k * 2.4; r = 0 if k == 0 else .05; bud = k in (3, 5); self.flower("cornflower_stem", None if bud else "cornflower", polar(az, r), .47 - (.0 if k == 0 else rng.uniform(.02, .13)), .105, .75, .1 if k == 0 else rng.uniform(.45, .75), az, not bud)
        self.ring("cornflower_stem", 4, .26, (25, 48), (.3, .6), .02, .4)

    def dandelion(self):
        self.ring("dandelion_leaf", 9, .205, (56, 78), (.25, .55), .012)
        for az, H, size, head in ((.5, .155, .068, "dandelion"), (2.5, .135, .066, "dandelion"), (3.9, .120, .060, "dandelion"), (5.2, .165, 0, None), (1.6, .14, 0, None)):
            self.flower("poppy_stem", head, polar(az, .02), H, size, -.55, .35, az, True)
            if head is None:  # a clock: the same ball from three sides
                top = polar(az, .02) + (UP + polar(az, math.tan(.35) * .45)).normalized() * (H + .012)
                for j, N in enumerate((polar(az, 1), polar(az + 1.57, 1), UP)):
                    self.card("clock", top, UP if j < 2 else polar(az, 1), N, .080, (1, 1), middle=True, far=j == 0, lit=UP)

    # ---- forest floor: wood

    def twigs(self):
        rng = self.rng; lines = []
        for k in range(15):
            az, turn = k * 2.4, rng.uniform(0, 6.28); L = rng.uniform(.20, .38); c = polar(az, .20 * math.sqrt(k / 15), .012 + .0034 * k); d = polar(turn, 1, rng.uniform(-.10, .10)); e = polar(turn + 1.57, rng.uniform(-.02, .02))
            pts = [c - d * L / 2, c + e, c + d * L / 2]; r = rng.uniform(.0085, .0135); lines.append((pts, [r, r * .85, r * .45], 4))
            if k % 2:
                q = pts[1].lerp(pts[2], .3); lines.append(([q, q + polar(turn + rng.choice((-.8, .8)), L * .34, .030)], [r * .65, r * .35], 3))
        for pts, *_ in lines:
            for p in pts:
                p.z = max(.006, p.z)
        self.solids.append(lambda lod: [self.sticks(lines if lod == 0 else [([l[0][0], l[0][-1]], [l[1][0] * 1.2, l[1][-1] * 1.2], 3) for l in lines if len(l[0]) > 2], "bush")])

    def branch_dead(self):
        """2 m long, lies along x on its side twigs."""
        rng = self.rng; main = [Vector((x, y, z)) for x, y, z in ((-1.0, 0, .055), (-.70, .02, .062), (-.38, -.01, .075), (-.05, .05, .085), (.28, -.02, .075), (.58, .05, .060), (.82, .02, .045), (1.0, .08, .030))]
        lines = [(main, [.072, .066, .060, .048, .037, .027, .018, .009], 6)]
        for at, az, L, el in ((2, .75, .72, .48), (3, -.70, .72, .10), (4, .80, .56, .62), (4, -.95, .42, -.02), (5, -.60, .46, .36), (1, -.85, .34, .50), (5, .7, .34, .2), (6, -.5, .26, .2)):
            p = main[at]; pts = [p.copy()]; a, r = az, lines[0][1][at] * .60
            for j in range(4):
                a += rng.uniform(-.28, .28) - az * .06; pts.append(pts[-1] + polar(a, L / 4, el * L / 4 + rng.uniform(-.02, .02))); pts[-1].z = max(.010, pts[-1].z)
            lines.append((pts, [r * (1 - .70 * j / 4) for j in range(5)], 4))
            for j in (2, 3):
                q = pts[j]; b = a + (1 if j % 2 else -1) * rng.uniform(.6, .9); m = L * rng.uniform(.28, .40); t = q + polar(b, m, rng.uniform(.0, .10)); t.z = max(.008, t.z)
                lines.append(([q, q.lerp(t, .5) + polar(b + 1.57, rng.uniform(-.02, .02)), t], [r * .50, r * .36, r * .18], 3))
        self.solids.append(lambda lod: [self.sticks(lines if lod == 0 else [([p for i, p in enumerate(l[0]) if i % 2 == 0 or i == len(l[0]) - 1], [p for i, p in enumerate(l[1]) if i % 2 == 0 or i == len(l[0]) - 1], 4 if k == 0 else 3) for k, l in enumerate(lines) if l[2] > 3], "bush", True)])

    def sticks(self, lines, bark, broken=False):
        """Tubes [(points, radii, sides)] with a bark texture. broken: the first one starts with a torn end."""
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); tile = BT.BARKS[bark].get("tile", 2.0)
        for k, (pts, radii, sides) in enumerate(lines):
            acc = [0]
            for a, b in zip(pts, pts[1:]):
                acc.append(acc[-1] + (b - a).length)
            rings = BT.tube(bm, pts, radii, sides, uv_layer=uv, v_of=lambda i, acc=acc: acc[i] / tile)
            if broken and k == 0:
                for j, v in enumerate(rings[0]):
                    v.co.x -= (.10, .01, .06, .0, .08, .03)[j % 6]
            f = bm.faces.new(rings[0][::-1])
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.y * 3, lp.vert.co.z * 3)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces)
        return self.solid("Sticks", bm, BT.bark_material(dict(bark=bark)))

    def solid(self, name, bm, mat, smooth=True):
        for f in bm.faces:
            f.smooth = smooth
        me = BT.mesh_from_bm(name, bm); me.materials.append(mat)
        return bpy.data.objects.new(name, me)

    def cones_bark(self):
        rng = self.rng; spots = [(-.17, .06, .7), (-.10, -.10, 2.6), (-.02, .05, 1.5), (.02, -.15, 4.2), (.20, -.12, 5.4)]

        def cones(lod):
            bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); sides, rows = (7, 6) if lod == 0 else (5, 3)
            for x, y, az in spots:
                d, e = polar(az, 1, .12).normalized(), polar(az + 1.57, 1); u = d.cross(e); L, R = .105, .036; o = Vector((x, y, R * .9)) - d * L / 2; rings = []
                for i in range(rows + 1):
                    s = i / rows; r = R * math.sin(math.pi * min(1, .07 + .89 * s ** .8)) ** .75
                    rings.append([bm.verts.new(o + d * L * s + (e * math.cos(k * 2 * math.pi / sides) + u * math.sin(k * 2 * math.pi / sides)) * r) for k in range(sides)])
                for i in range(rows):
                    for k in range(sides):
                        f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
                        for lp, (a, b) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                            lp[uv].uv = (a / sides, b / rows)
                for f in (bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])):
                    for lp in f.loops:
                        lp[uv].uv = (.5, .02)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces)
            return self.solid("Cones", bm, BT.tex_mat("pine_cone", *[os.path.join(BT.TEX, f"pine_cone_{k}.png") for k in ("albedo", "normal")], False))

        def plate(lod):  # a piece of bark, curved like the trunk it came off, hollow side down
            bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); nx, ny = (5, 4) if lod == 0 else (2, 2); R = random.Random(6); P = {}
            for i in range(nx + 1):
                for j in range(ny + 1):
                    s, a = i / nx - .5, (j / ny - .5) * 2.3; end = (R.uniform(-.07, .06) if i in (0, nx) else R.uniform(-.015, .015)); r = .062
                    for k, h in ((0, 0), (1, -.014)):
                        q = Vector((s * .34 + end, math.sin(a) * (r + h) * (1 + .18 * s), (math.cos(a) - .36) * (r + h) + .008 + .018 * (s + .5))); P[i, j, k] = bm.verts.new(Matrix.Translation((.10, .04, 0)) @ Matrix.Rotation(1.95, 4, "Z") @ q)
            def quad(*k):
                f = bm.faces.new([P[q] for q in k])
                for lp, (i, j, _) in zip(f.loops, k):
                    lp[uv].uv = (j / ny * .55, i / nx * .85)
            for i in range(nx):
                for j in range(ny):
                    quad((i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0)); quad((i, j, 1), (i, j + 1, 1), (i + 1, j + 1, 1), (i + 1, j, 1))
                quad((i, 0, 0), (i, 0, 1), (i + 1, 0, 1), (i + 1, 0, 0)); quad((i, ny, 0), (i + 1, ny, 0), (i + 1, ny, 1), (i, ny, 1))
            for j in range(ny):
                quad((0, j, 0), (0, j + 1, 0), (0, j + 1, 1), (0, j, 1)); quad((nx, j, 0), (nx, j, 1), (nx, j + 1, 1), (nx, j + 1, 0))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            return self.solid("Plate", bm, BT.bark_material(dict(bark="spruce")), False)
        self.solids += [lambda lod: [cones(lod)], lambda lod: [plate(lod)]]

    # ---- vegetable plots: soil ridges along x

    def ridge(self, X, W, H):
        """A heap of tilled soil that runs out into the ground all around. Returns its height at (x, y)."""
        wave = lambda x, y: .010 * math.cos(y / W * 2 * math.pi * 3) + .012 * math.sin(x * 13 + y * 5) + .012 * math.sin(x * 29 + 1 - y * 11)
        half = lambda x: W / 2 * max(.02, 1 - abs(2 * x / X) ** 7) ** .5 * (1 + .07 * math.sin(x * 9 + 1))
        top = lambda x, y: (H + wave(x, y)) * max(0, 1 - abs(y / max(.01, half(x))) ** 2.6) * max(0, 1 - abs(2 * x / X) ** 8)

        def make(lod):
            bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); nx, across = (round(X * 5) + 5, (-1, -.86, -.62, -.34, 0, .34, .62, .86, 1)) if lod == 0 else (4, (-1, -.6, .6, 1)); rows = []
            for i in range(nx + 1):
                s = -1 + 2 * i / nx; x = math.sin(s * math.pi / 2) * X / 2; rows.append([bm.verts.new((x, q * half(x), top(x, q * half(x)) - (.03 if abs(q) == 1 or i in (0, nx) else 0))) for q in across])
            for a, b in zip(rows, rows[1:]):
                for j in range(len(across) - 1):
                    f = bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
                    for lp in f.loops:
                        lp[uv].uv = (lp.vert.co.x / 2 + .5, lp.vert.co.y / 2 + .5)  # the picture covers 2 x 2 m, furrows along x
            soil = BT.tex_mat("soil_tilled", *[os.path.join(BT.TEX, f"soil_tilled_{k}.png") for k in ("albedo", "normal")], False)
            return [self.solid("Soil", bm, soil)]
        self.solids.append(make)
        return top

    def cabbage_row(self):
        rng = self.rng; top = self.ridge(2.0, .52, .085)
        for k in range(5):
            x = -.76 + .38 * k; y = rng.uniform(-.02, .02); p = Vector((x, y, top(x, y) - .045)); s = (1, .90, 1.08, .86, .98)[k]
            for j in range(8):  # four leaves closed around the ball, four open ones outside
                shut = j % 2; az = k + j * math.pi / 4 + rng.uniform(-.1, .1); o = polar(az, 1); a = math.radians((86, 80)[shut] + rng.uniform(-5, 5))
                self.card("cabbage", p + o * .02 * s, o * math.sin(a) + UP * math.cos(a), UP * math.sin(a) - o * math.cos(a), (.215, .300)[shut] * s, (2, 3), (-1.1, -2.5)[shut], (-.5, -1.0)[shut], far=shut == 1, far_grid=(2, 3),
                          lit=(o + UP * .55).normalized())
            self.card("cabbage_heart", p + UP * .245 * s, polar(rng.uniform(0, 6), 1), UP, .250 * s, (3, 3), bowl=-1.5, middle=True, lit="dome", far_grid=(1, 1))

    def potato_row(self):
        rng = self.rng; top = self.ridge(2.0, .52, .10)
        for k in range(5):
            x = -.76 + .38 * k; y = rng.uniform(-.03, .03); p = Vector((x, y, top(x, y) - .01)); H = (.40, .36, .44, .36, .40)[k]
            self.ring("potato", 5, H, (22, 42), (.3, .7), -.03, k, p); self.ring("potato", 2, H * 1.02, (4, 12), (.05, .2), -.02, k + .4, p)

    def tilled_end(self):
        self.ridge(1.0, .34, .065); p = Vector((.38, -.06, -.05)); d = Vector((.13, .05, 1)).normalized()
        self.solids.append(lambda lod: [self.sticks([([p, p + d * .25, p + d * .52], [.017, .016, .014], 5 if lod == 0 else 3)], "bush")])

    # ---- ivy: the wall is the plane y = 0, the leaves look to -y

    def ivy(self):
        out = Vector((0, -1, 0)); _, _, w, h = SHEETS["ivy"]["cells"][self.pid]; W, H = w / 580, h / 580; rng = self.rng; hang = self.pid == "ivy_02"; z0 = -(H - .14) if hang else 0  # ivy_02: the origin on the wall's top edge
        lit = lambda n: (n + UP * .25).normalized()
        self.card(self.pid, Vector((0, -.025, z0)), UP, out, H, (4, 4), lit=lit(out), far_grid=(1, 1)); self.cards[-1].update(mir=False, bumps=.045)
        spots = {"ivy_01": [(0, .55), (-.2, .78), (.2, .85), (0, 1.05), (-.14, 1.28), (.16, 1.22), (.28, .55), (-.28, .52)],
                 "ivy_02": [(-.96 + .24 * k, -.06 - .10 * (k % 2)) for k in range(9)], "ivy_03": []}[self.pid]
        for k, (x, z) in enumerate(spots):  # puffs that stand off the wall, so it has depth when one looks along it
            o = (out + Vector((rng.uniform(-.75, .75), 0, rng.uniform(-.1, .5)))).normalized(); self.card(("puff_a", "puff_b")[k % 2], Vector((x, -.075, z)), UP, o, rng.uniform(.34, .44), (1, 1), middle=True, far=False, lit=lit((o + out).normalized()))
        if hang:  # over the edge and back along the wall's top
            for k in range(5):
                self.card("puff_b", Vector((-.92 + .46 * k, .02, .015)), Vector((1, 0, 0)), (UP + out * .25).normalized(), .50, (1, 1), middle=True, far=k % 2 == 0, lit=UP)

    # ---- meshes

    def crown(self, lod, mat):
        cells, px = SHEETS[self.sheet]["cells"], alpha(self.sheet); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); wind = bm.loops.layers.uv.new("Wind"); data = []
        still = self.sheet == "ivy"; mid = Vector((0, 0, -.15 * (self.spec["size"] or (1,))[0]))
        for c in self.cards:
            if lod and not c["far"]:
                continue
            x0, y0, w, h = cells[c["cell"]]; nx, ny = c["far_grid"] if lod else c["grid"]; N, U, L = c["N"], c["U"], c["L"]; X = U.cross(N).normalized(); rows = extents(px[y0:y0 + h, x0:x0 + w], ny)
            wide = (1.25 if lod and not c["middle"] and not still else 1) * c["width"] * (-1 if c["mir"] else 1); b = c["bend"]; made = []
            for y, lo, hi in rows:
                line = []
                for i in range(nx + 1):
                    u = lo + (hi - lo) * i / nx; x = (u - .5) * w / h * wide; t = y - .5 if c["middle"] else y
                    co = c["p"] + (X * x + U * (math.sin(b * t) / b) - N * ((1 - math.cos(b * t)) / b + c["cup"] * x * x) + N * (c["bowl"] * (x * x + t * t) if nx > 1 else 0)) * L
                    if c.get("bumps") and 0 < i < nx and not lod:
                        co += N * c["bumps"] * (.4 + .6 * math.sin(i * 2.3 + y * 9))
                    v = bm.verts.new(co); line.append(v)
                    n = c["lit"] if isinstance(c["lit"], Vector) else (N * .6 + X * x * 2.2 + U * t * 2.2).normalized() if c["lit"] == "dome" else ((co - mid).normalized() * .75 + UP * .65).normalized()
                    data.append((n, (x0 + u * w) / SHEET, (y0 + y * h) / SHEET, c["phase"]))
                made.append(line)
            for a, e in zip(made, made[1:]):
                for i in range(nx):
                    q = (a[i], a[i + 1], e[i + 1], e[i]); bm.faces.new(q if X.cross(U).dot(N) * wide > 0 else q[::-1]).smooth = True
        self.fit(bm, lod); bm.verts.index_update()
        for f in bm.faces:
            for lp in f.loops:
                _, u, v, ph = data[lp.vert.index]; lp[uv].uv = (u, v); lp[wind].uv = (ph, 0.001 if still else min(1, math.sqrt(max(0, lp.vert.co.z) / SWAY_TOP)) + .001)
        me = BT.mesh_from_bm("Crown", bm); me.normals_split_custom_set_from_vertices([d[0] for d in data]); me.materials.append(mat)
        return bpy.data.objects.new("Crown", me)

    def fit(self, bm, lod):
        """Scale to the size in PLANTS (both LODs alike, so switching does not show) and keep everything above the ground."""
        if not self.spec["size"]:
            return
        if lod == 0:
            H, W = self.spec["size"]; z = max(v.co.z for v in bm.verts); r = max(max(v.co.x for v in bm.verts) - min(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts) - min(v.co.y for v in bm.verts))
            self.scale = (W / r, W / r, H / z); print(f"  {self.pid}: {z:.2f} m high, {r:.2f} m wide, scaled by {H / z:.2f} and {W / r:.2f}")
        s = self.scale if lod == 0 else (*self.scale[:2], self.spec["size"][0] / max(v.co.z for v in bm.verts))  # the far version is as tall
        for v in bm.verts:
            v.co = Vector([a * k for a, k in zip(v.co, s)]); v.co.z = max(v.co.z, 0)

    def build(self, mat, coll, count):
        out = []
        for lod in range(count):
            parts = ([self.crown(lod, mat)] if self.cards else []) + [o for f in self.solids for o in f(lod)]
            out.append(BT.join(parts, f"{self.pid}_LOD{lod}", coll))
        return out


_alpha = {}


def alpha(sheet):
    if sheet not in _alpha:
        _alpha[sheet] = BT.load_px(os.path.join(BT.TEX, f"{sheet}_albedo.png"))[..., 3] > .5
    return _alpha[sheet]


def extents(m, ny):
    """[(height, left, right)] as shares of the picture: the lines of a card that hugs what is painted, so little empty air is drawn."""
    h, w = m.shape; ys = np.nonzero(m.any(axis=1))[0]; y0, y1 = max(0, ys[0] - 2) / h, min(h, ys[-1] + 3) / h; strips = []
    if ys[0] < h * .04:
        y0 = 0
    for k in range(ny):
        a, b = int((y0 + (y1 - y0) * k / ny) * h), max(1, int((y0 + (y1 - y0) * (k + 1) / ny) * h)); xs = np.nonzero(m[a:b].any(axis=0))[0]; strips.append((max(0, xs[0] - 2) / w, min(w, xs[-1] + 3) / w))
    out = []
    for k in range(ny + 1):
        near = strips[max(0, k - 1):k + 1]; out.append((y0 + (y1 - y0) * k / ny, min(s[0] for s in near), max(s[1] for s in near)))
    return out


# ---------------------------------------------------------------- output

# leaf_cards.gdshader with small movements; flat flowers and ivy must not fade at the low angles one sees them from
GODOT = BT.GODOT_MAT.rstrip("\n") + """
shader_parameter/fade_start = {fade[0]}
shader_parameter/fade_end = {fade[1]}
shader_parameter/gust_sway = {sway}
shader_parameter/clump_sway = {clump}
shader_parameter/flutter = {flutter}
"""
LOOK = {"ground_plants": dict(fade=(.05, .25), sway=.22, clump=.02, flutter=.003), "ivy": dict(fade=(.02, .12), sway=0.0, clump=0.0, flutter=.004)}


def material(sheet):
    BT.FADE_START, BT.FADE_END = LOOK[sheet]["fade"]
    return BT.tex_mat(sheet, *[os.path.join(BT.TEX, f"{sheet}_{k}.png") for k in ("albedo", "normal")], True)


def godot_look(src):
    """A stand-in for the preview: Blender darkens a card lit from behind, Godot does not (it lights by the normal alone)."""
    m = src.copy(); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = lambda name: b.inputs[name].links[0].from_socket if b.inputs[name].links else None
    colour, normal, shown = link("Base Color"), link("Normal"), link("Alpha"); new = nt.nodes.new
    dot = new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = Vector((.35, -.55, .76)).normalized()
    nt.links.new(normal or new("ShaderNodeNewGeometry").outputs["Normal"], dot.inputs[0]); k = new("ShaderNodeMath"); k.operation = "MULTIPLY_ADD"; k.use_clamp = False
    top = new("ShaderNodeMath"); top.operation = "MAXIMUM"; top.inputs[1].default_value = 0; nt.links.new(dot.outputs["Value"], top.inputs[0]); nt.links.new(top.outputs[0], k.inputs[0]); k.inputs[1].default_value, k.inputs[2].default_value = .75, .42
    em = new("ShaderNodeEmission"); em.inputs["Color"].default_value = b.inputs["Base Color"].default_value
    if colour:
        nt.links.new(colour, em.inputs["Color"])
    nt.links.new(k.outputs[0], em.inputs["Strength"]); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if shown:
        tr, mx = new("ShaderNodeBsdfTransparent"), new("ShaderNodeMixShader"); nt.links.new(shown, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = [a for a in argv if not a.startswith("--")]; draft = "--draft" in argv
    if not ids or ids == ["all"]:
        ids = list(PLANTS)
    os.makedirs(BT.TMP, exist_ok=True); BT.clear_scene()
    if "--cpu" not in argv:
        BT.use_gpu()
    only = [a[8:].split(",") for a in argv if a.startswith("--paint=")]
    for sheet in sorted({PLANTS[p].get("sheet", "ground_plants") for p in ids} | ({"pine_cone"} if "cones_bark" in ids else set())):
        mine = [c for c in (only[0] if only else []) if c in SHEETS[sheet]["cells"]]
        if "--paint" in argv or mine or not os.path.exists(os.path.join(BT.TEX, f"{sheet}_albedo.png")):
            paint_sheet(sheet, mine)
        if not draft and sheet in LOOK:
            with open(os.path.join(BT.ROOT, "assets", "materials", "vegetation", f"{sheet}.tres"), "w", newline="\n") as f:
                f.write(GODOT.format(albedo=f"{sheet}_albedo.png", normal=f"{sheet}_normal.png", **LOOK[sheet]))
    BT.clear_scene(); coll = bpy.data.collections.new("Game"); bpy.context.scene.collection.children.link(coll); roots = []
    for pid in ids:
        plant = GroundPlant(pid); root = BT.link(bpy.data.objects.new(pid, None), coll); lods = plant.build(material(plant.sheet) if plant.cards else None, coll, 1 if draft and "--far" not in argv else 2)
        for o in lods:
            o.parent = root
        print(f"PLANT {pid}: {[TC.tris(o) for o in lods]} tris"); roots.append(root)
        if not draft:
            folder = BT.OUT if plant.sheet == "ivy" else os.path.join(BT.OUT, "plants"); os.makedirs(folder, exist_ok=True); BT.export(root, os.path.join(folder, f"{pid}.glb"))
    for r in roots if draft else []:
        for lod in r.children:
            mats = list(lod.data.materials); low = min(v.co.z for v in lod.data.vertices); lod.location.z = -low if low < -.1 else 0
            for i, m in enumerate(mats):
                lod.data.materials[i] = godot_look(m)
            bpy.context.view_layer.update(); BT.view_renders(lod, lod.name if lod.name[-1] != "0" else r.name, samples=24); lod.location.z = 0
            for i, m in enumerate(mats):
                lod.data.materials[i] = m
    if not draft and set(ids) == set(PLANTS):  # a build of a few plants must not drop the others from the source file
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BT.SRC, "ground_plants.blend"))


if __name__ == "__main__":
    main()
