"""Bushes, hedges, saplings, the spruce thicket and the fallen log for tools/build_trees.py (entries with "plant").

Same idea as tree_cards.py (bent cards with pictures of leafy branches), but for plants with many thin stems: the stems are wires
thickened by the Skin modifier, every side branch grown out of its stem, and all cards are planned once as a list, so each LOD
draws the same cards with fewer triangles. Sizes in metres.
"""
import bpy, bmesh, math, random
from types import SimpleNamespace
from mathutils import Vector, Matrix
import build_trees as BT
import tree_cards as TC

# per LOD: grid cells per side of a card (0: two, folded along the stem), every how many cards one stays, card size
LODS = [(2, 1, 1.0), (1, 1, 1.08), (1, 1, 1.08)]
UP = Vector((0, 0, 1))


def polar(az, r, z=0):
    return Vector((math.cos(az) * r, math.sin(az) * r, z))


def bezier(a, b, c, n):
    return [a.lerp(b, i / n).lerp(b.lerp(c, i / n), i / n) for i in range(n + 1)]


def close(bm):
    """Skin leaves inner walls, flaps and small holes where wires fork: take the first two out, fill the rest. Returns the bad edges left."""
    n = lambda e: len(e.link_faces)
    for _ in range(4):
        left, walls = set(bm.faces), []
        while left:  # patches of faces between bad edges; a wall is one or two faces with bad edges all around
            patch = [left.pop()]
            for f in patch:
                for e in f.edges:
                    for g in e.link_faces if n(e) == 2 else ():
                        if g in left:
                            left.remove(g); patch.append(g)
            rim = [n(e) for f in patch for e in f.edges if n(e) != 2]
            if len(patch) <= 2 and any(k > 2 for k in rim) and len(rim) <= 4:
                walls += patch
        bmesh.ops.delete(bm, geom=walls, context="FACES")
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    return sum(not e.is_manifold for e in bm.edges)


class Plant:
    def __init__(self, tree):
        self.tree, self.rng = tree, random.Random(tree["seed"])
        self.wires = []  # (Branch, number of its parent wire or None, the parent's point it leaves from)
        self.cards = []  # (stem point, stem direction, face normal, length, picture, bend, cup, mirrored, clump centre, outwards, phase, width)
        self.limits = None  # cards do not go past x = -limits .. limits[1] (the flat ends of a hedge)
        self.extra = []  # functions (LOD) that make more objects
        self.shift = Vector((0, 0, 0))
        getattr(self, tree["plant"])(tree)
        self.top = max([p.z + L * .6 for p, _, _, L, *_ in self.cards] + [q.z for b, *_ in self.wires for q in b.pts])
        self.wind_top = 4 * math.sqrt(self.top)  # a small plant sways by the same share of its height as a 16 m tree

    # ---- parts

    def wire(self, pts, r0, r1, parent=None, at=0):
        n = len(pts) - 1
        if parent is not None:
            pts = [self.wires[parent][0].pts[at].copy()] + pts[1:]
        self.wires.append((BT.Branch(pts, [r0 + (r1 - r0) * i / n for i in range(n + 1)], 0 if parent is None else 1), parent, at))
        return len(self.wires) - 1

    def card(self, p, U, N, L, pic, bend, cup, centre, out, phase, width=1.0):
        N = (N - U * N.dot(U)).normalized()
        self.cards.append((p, U, N, L, pic, bend, cup, self.rng.random() < .5, centre, out, phase, width))

    def clump(self, base, axis, c, n, out):
        """A puff of leaves of radius c on a twig's end: a ring of cards that leave the twig outwards and curl over, two caps on top."""
        rng, pics = self.rng, self.tree.get("pictures", (0, 1, 2, 3)); phase, turn = rng.random(), rng.uniform(0, 6.28)
        centre, ring = base + axis * c * .6, max(2, n - 2)
        for k in range(ring):
            e = BT.rotate_out(axis, math.pi / 2, turn + (k + rng.uniform(-.15, .15)) * 2 * math.pi / ring); a = math.radians(rng.uniform(50, 68))
            self.card(base + e * c * .15, axis * math.cos(a) + e * math.sin(a), e, c * rng.uniform(1.5, 1.75), rng.choice(pics), rng.uniform(1.3, 1.6), .8, centre, out, phase)
        for k in range(n - ring):
            L, bend = c * rng.uniform(1.5, 1.7), .9; e = BT.rotate_out(axis, math.pi / 2, turn + .6 + k * 2.2)
            N = (axis + BT.rotate_out(axis, math.pi / 2, turn + k * 3.1) * .3).normalized(); e = (e - N * e.dot(N)).normalized()
            U = e * math.cos(bend / 2) + N * math.sin(bend / 2)
            self.card(base + axis * c * (1.02 + .12 * k) - e * L * .48, U, N, L, rng.choice(pics), bend, .8, centre, out, phase)

    # ---- plants

    def bush(self, t):
        rng = self.rng; (H, R), n, c = t["size"], t["clumps"], t["clump"]
        lo, hi = t.get("low", .24) * H, H - c * .98
        spots = []
        for k in range(n):
            x = k / (n - 1); h = lo + (hi - lo) * x ** .85 + rng.uniform(-.03, .03) * H; s = (h / H - .44) / .60
            r = (R - c * .7) * math.sqrt(max(.04, 1 - s * s)) * rng.uniform(.9, 1.06) * (t.get("inner", .5) if k % 4 == 3 else 1)
            az = k * 2.39996 + rng.uniform(-.2, .2); C = polar(az, r, h)
            A = (polar(az, 1) * (.75 - .55 * x) * min(1, r / (R * .5)) + UP * (.75 + .25 * x)).normalized()
            spots.append((az % (2 * math.pi), C, A, c * rng.uniform(.85, 1.12)))
        spots.sort(key=lambda s: s[0])
        m = t["stems"]; spread = .085 * R
        for j in range(m):
            group = sorted(spots[j * n // m:(j + 1) * n // m], key=lambda s: -s[1].z)
            az = sum(math.atan2(s[1].y, s[1].x) % 6.283 for s in group) / len(group)
            foot = polar(az, spread * rng.uniform(.6, 1.1), -.06)
            for q, (_, C, A, size) in enumerate(group):
                base = C - A * size * .7
                if q == 0:
                    ctrl = foot.lerp(base, .45); ctrl.z = base.z * .68
                    main = self.wire(bezier(foot, ctrl, base, 6), t["stem_r"] * rng.uniform(.85, 1.1), t["stem_r"] * .3)
                else:
                    pts = self.wires[main][0].pts
                    at = max(1, max((i for i in range(1, 5) if pts[i].z < base.z * .72), default=1) - (q > 1))
                    ctrl = pts[at].lerp(base, .5) + UP * (base.z - pts[at].z) * .22
                    self.wire(bezier(pts[at], ctrl, base, 3), self.wires[main][0].radii[at] * .7, t["stem_r"] * .25, main, at)
                self.clump(base, A, size, t.get("cards", 6), (C - Vector((0, 0, H * .35))).normalized())
        for j in range(t.get("bare", 0)):  # dead twigs that stick out of the leaves
            k = rng.randrange(m); mains = [i for i, w in enumerate(self.wires) if w[1] is None]; main = mains[j * len(mains) // t["bare"]]
            pts = self.wires[main][0].pts; at = 2 + j % 3; d = (pts[at] - Vector((0, 0, pts[at].z))).normalized()
            d = Matrix.Rotation(rng.uniform(-.7, .7), 3, "Z") @ d; e = rng.uniform(.15, .9)
            tip = polar(math.atan2(d.y, d.x), R * rng.uniform(.98, 1.1), min(H, pts[at].z + R * e))
            w = self.wire(bezier(pts[at], pts[at].lerp(tip, .5) - UP * .05 * H, tip, 5), t["stem_r"] * .4, t["stem_r"] * .14, main, at)
            side = Matrix.Rotation(rng.choice((-.7, .7)), 3, "Z") @ d
            q = self.wires[w][0].pts[4]; self.wire([q, q + (side + UP * .5) * R * .09, q + (side + UP * .7) * R * .18], t["stem_r"] * .2, t["stem_r"] * .12, w, 4)

    def hedge(self, t):
        """A wall of clumps along x. "end": from the flat end at x 0 it gets lower and narrower to a round end."""
        rng = self.rng; X, D, H = t["size"]; end, c = t.get("end", False), t["clump"]
        x0, x1 = (0, X) if end else (-X / 2, X / 2)
        self.limits = (x0, x1 + (.3 if end else 0))

        def shape(x):  # (height, half depth) there
            if not end:
                return H, D / 2
            s = min(1, max(0, (x - X * .56) / (X * .40)))
            return H * (1 - .52 * s ** 1.4), D / 2 * (1 - .45 * s * s)

        nx = round(X / t["gap"]); lows = []
        for row in range(t["rows"] + 1):
            top = row == t["rows"]
            for side in (-1, 0, 1) if top else (-1, 1):
                for i in range(nx):
                    x = x0 + (i + .5 + (.25 if (row + (side > 0)) % 2 else -.25)) * X / nx + rng.uniform(-.08, .08)
                    h, half = shape(x); z = h * (.14 + .72 * row / t["rows"]) + (0 if top else .09 * (-1) ** i) + rng.uniform(-.06, .06)
                    y = side * (half - c * .55) * (.8 if top else 1)
                    A = Vector((0, side * (.35 if top else 1), 1.0 if top else .28 + .3 * row / t["rows"]))
                    if end and x > X * .72:
                        A.x = (x - X * .72) / X * 4
                    A.normalize(); base = Vector((x, y, z)) - A * c * .7
                    if h > H * .75 or row < t["rows"] - (h < H * .6):  # fewer rows where the end gets low
                        self.clump(base, A, c * rng.uniform(.9, 1.1) * (1.12 if top else 1), t["cards"], (A + Vector((0, 0, .25))).normalized())
                    if row < 2:
                        lows.append(base)
        if end:  # the round end
            for k in range(7):
                az = (-.5 + k / 6) * 2.6; h, half = shape(X * .97); z = h * (.28 + .42 * (k % 2))
                A = (polar(az, 1) + UP * .35).normalized(); base = Vector((X * .84, 0, z)) + polar(az, half * .7)
                self.clump(base, A, c, t["cards"], A); lows.append(base)
        for i in range(round(X / .33)):  # cards inside the wall, so no daylight comes through
            x = x0 + (i + .5) * .33; h, half = shape(x)
            for z in (.12, .34, .56):
                turn = rng.uniform(-.5, .5)
                self.card(Vector((x, rng.uniform(-.1, .1), h * z)), Vector((math.sin(turn) * .5, 0, 1)).normalized(), Vector((.2, 1 if i % 2 else -1, 0)), .78, rng.choice(t["pictures"]),
                          .3, .2, Vector((x, 0, h * .4)), UP * .2, rng.random())
        for x, s in ((x0, -1), (x1, 1))[:1 if end else 2]:  # leaves behind the flat ends, or one sees into the hedge
            for y, z in ((-.3, .1), (.3, .1), (0, .75)):
                self.card(Vector((x - s * .04, y, z)), UP, Vector((s, 0, 0)), 1.05, rng.choice(t["pictures"]), .01, 0, Vector((x - s, y, H / 2)), Vector((s, 0, .3)), rng.random())
        for i in range(t["shoots"]):  # nobody has cut it for five years
            x = x0 + (i + rng.uniform(.2, .8)) * X / t["shoots"]; h, half = shape(x)
            p = Vector((x, rng.uniform(-.6, .6) * half, h * .84)); U = Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), 1)).normalized(); L = rng.uniform(.45, .70)
            for k in range(2):
                self.card(p, U, Matrix.Rotation(k * 1.5 + rng.uniform(-.3, .3), 3, "Z") @ Vector((0, 1, 0)), L, rng.choice(t["pictures"]), .25, .3, p, UP, rng.random(), .5)
        plants = round(X)
        for i in range(plants):
            foot = Vector((x0 + (i + .5) * X / plants, rng.uniform(-.08, .08), -.06)); h, _ = shape(foot.x)
            near = sorted(lows, key=lambda b: (b - foot).length)[:7]
            for b in near:
                b = Vector((min(x1 - .05, max(x0 + .05, b.x)), b.y, b.z + .12)); p = foot + Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 0))
                ctrl = p.lerp(b, .35); ctrl.z = b.z * .6
                self.wire(bezier(p, ctrl, b, 4), t["stem_r"] * rng.uniform(.8, 1.15), t["stem_r"] * .4)

    def sapling(self, t):
        """A thin stem with a few limbs, two or three card groups on each."""
        rng = self.rng; H = t["size"][0]; pts, p = [Vector((0, 0, -.08))], Vector((0, 0, 0))
        zs = [0, .05, .35, .75, 1.15] + [H * s for s in (.42, .48, .55, .62, .69, .76, .83, .9, .98)]
        for z in zs:
            s = z / H; pts.append(Vector((math.sin(z * 2.1) * .03, math.cos(z * 1.7) * .03 - .03, z)))
        stem = self.wire(pts, t["stem_r"], .006); w = self.wires[stem][0]
        w.radii[:3] = [t["stem_r"] * 1.9, t["stem_r"] * 1.7, t["stem_r"] * 1.25]
        n = t["limbs"]; first = 6
        for k in range(n):
            at = first + k * (len(pts) - 2 - first) // max(1, n - 1); p = pts[at]; x = k / (n - 1)
            az = k * 2.39996 + .3; L = t["limb_len"] * (1 - .62 * x) * rng.uniform(.92, 1.08)
            arm = TC.arc(p, az, 46, 58, L, 4, rng, .6); limb = self.wire(arm, w.radii[at] * .6, .004, stem, at)
            for s, size in ((.42, .75), (.7, .95), (1, 1.0)) if x < .6 else ((.5, .8), (1, 1)):
                q, d = BT.interp(arm, min(.97, s)); self.clump(q, d, t["clump"] * size * (1 - .25 * x), t["cards"], (polar(az, 1) + UP * .6).normalized())
        self.clump(pts[-2], UP, t["clump"] * .75, t["cards"], UP)

    def spruce(self, t, at=Vector((0, 0, 0)), H=None, turn=0.0):
        """Tiers of needle fronds, each roofed over its stem; the leading shoot stands free. Picture 3 is the shoot."""
        rng = self.rng; H = H or t["size"][0]; R = t["size"][1] * (.55 + .45 * H / t["size"][0])
        lean = Vector((rng.uniform(-.02, .02), rng.uniform(-.02, .02), 1)); on = lambda z: at + lean * z
        self.wire([on(z * H) for z in (-.03, .04, .2, .4, .6, .8, .88)], t["stem_r"] * H / t["size"][0], .006)
        n = round(t["tiers"] * (.6 + .4 * H / t["size"][0]))
        for k in range(n):
            x = k / (n - 1); z = H * (.10 + .76 * x ** .92); L = R * (1 - .80 * x) * rng.uniform(.94, 1.06); m = t["fronds"] - (x > .55) - (x > .8)
            for j in range(m):
                az = turn + k * .52 + j * 2 * math.pi / m + rng.uniform(-.12, .12); el = math.radians(-40 + 90 * x ** 1.2 + rng.uniform(-5, 5))
                U = polar(az, math.cos(el), math.sin(el)); N = UP - U * UP.dot(U)
                self.card(on(z), U, Matrix.Rotation(rng.uniform(-.2, .2), 3, U) @ N, L * rng.uniform(.92, 1.08), rng.choice((0, 1, 2)), -rng.uniform(.35, .8) * (1 - x), 1.1,
                          on(z - .1), (polar(az, .8) + UP * .5).normalized(), rng.random())
        for k in range(2):
            self.card(on(H * .80), lean.normalized(), polar(turn + k * 1.57, 1), H * .21, 3, .02, .05, on(H * .8), polar(turn, .3) + UP, rng.random())

    def thicket(self, t):
        for k, (x, y, H) in enumerate(t["at"]):
            self.spruce(t, Vector((x, y, 0)), H, k * .7)
        for k in range(t["bare"]):  # brown dead twigs low down, on the outside
            x, y, H = t["at"][1 + k % (len(t["at"]) - 1)]; az = math.atan2(y, x) + self.rng.uniform(-.5, .5); p = Vector((x, y, .30 + .1 * (k % 3)))
            tip = p + polar(az, .62, .02); w = self.wire(bezier(p, p.lerp(tip, .5) + UP * .04, tip, 4), .012, .005)
            for s in (-1, 1):
                q = self.wires[w][0].pts[3]; self.wire([q, q + polar(az + s * .7, .08, .02), q + polar(az + s * .6, .17, .03)], .007, .004, w, 3)

    def log(self, t):
        """Lies along x: root plate at x 0, the broken end at x size[0]. The trunk's picture is not tiled: moss at the top."""
        rng = self.rng; X, H = t["size"]
        axis = lambda x: Vector((x, math.sin(x * .9) * .05, .86 - .60 * min(1, x / (X * .97)) ** .9))
        rad = lambda x: .27 * (1 - .5 * x / X) + .46 * max(0, 1 - x / .9) ** 2
        stubs = t["stubs"]; on = [q[0] for q in stubs]  # at least .42 apart, or Skin's joints touch and pinch the trunk
        xs = sorted([.02, .18, .40, .70, 1.15, X - .30, X] + on + [(p + q) / 2 for p, q in zip(on, on[1:])])
        self.wires.append((BT.Branch([axis(x) for x in xs], [rad(x) for x in xs], 0), None, 0))
        for x, deg, L, r in stubs:
            at = min(range(len(xs)), key=lambda i: abs(xs[i] - x)); p = axis(xs[at]); a = math.radians(deg)
            d = Vector((.45, math.cos(a), math.sin(a))).normalized()
            R = rad(xs[at]); self.wire([p, p + d * (R * 1.35 + r), p + d * (R * 1.35 + r + L * .5) + UP * .02, p + d * (R * 1.35 + r + L)], r, r * .6, 0, at)
        for k in range(t["roots"]):  # out of the trunk, under the soil (which is the far side of the plate) and past its edge
            az = k * 2 * math.pi / t["roots"] + rng.uniform(-.15, .15); L = rng.uniform(.95, 1.16) * H / 2; c = axis(0); c.z = H / 2
            f = lambda s, dx: Vector((dx, math.cos(az + (s - .5) * rng.uniform(-.4, .4)) * L * s, c.z + math.sin(az) * L * s))
            pts = [Vector((.62, 0, .83)), f(.34, .30), f(.60, .17), f(.84, .06), f(1.04, rng.uniform(-.16, -.02)), f(1.20, rng.uniform(-.42, -.12))]
            for q in pts:
                q.z = max(.03, q.z)
            w = self.wire(pts, .10, .014)
            for s in (-1, 1):
                q = self.wires[w][0].pts[3 + (s > 0)]; e = polar(0, 0) + Vector((-.5, math.cos(az + s * .8), math.sin(az + s * .8))) * rng.uniform(.14, .26)
                self.wire([q, q + e * .5, Vector((q.x + e.x, q.y + e.y, max(.02, q.z + e.z)))], .02, .007, w, 3 + (s > 0))
        self.shift = Vector((-X / 2, 0, 0))  # the origin in the middle of the trunk
        for k in range(9):  # root tips that come out of the soil
            a, r = k * 2.4 + 1, rng.uniform(.25, .82) * H / 2; p = Vector((-.12, math.cos(a) * r, H / 2 + math.sin(a) * r)); d = Vector((-1, math.cos(a) * .7, math.sin(a) * .7 + .15))
            self.wire([p, p + d * .16, p + d * rng.uniform(.26, .34) + Vector((0, rng.uniform(-.08, .08), rng.uniform(-.05, .08)))], .022, .007)
        self.extra.append(lambda i: self.root_plate(t, i))
        self.extra.append(lambda i: self.splinters(axis(X), rad(X)))

    def root_plate(self, t, lod):
        rng = random.Random(5); H = t["size"][1]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        bmesh.ops.create_icosphere(bm, subdivisions=3 if lod < 2 else 2, radius=1)
        for v in bm.verts:
            x, y, z = v.co; a = math.atan2(z, y); r = H / 2 * (.90 + .07 * math.sin(a * 5 + 1) + .05 * math.sin(a * 9)) ; k = .05 * math.sin(y * 9 + z * 4) + .04 * math.sin(z * 11)
            v.co = Vector((((.26 + k) if x < 0 else .12) * x - .02, y * r, max(0, H / 2 + z * r)))
        for f in bm.faces:
            f.smooth = True
            for l in f.loops:
                l[uv].uv = (l.vert.co.y / 1.2 + l.vert.co.x * .5, l.vert.co.z / 1.2)
        soil = BT.mesh_from_bm("Soil", bm); soil.materials.append(BT.tex_mat("soil_bark", *[BT.os.path.join(BT.TEX, f"soil_bark_{k}.png") for k in ("albedo", "normal")], False))
        out = [bpy.data.objects.new("Soil", soil)]
        if lod == 2:
            return out
        bm = bmesh.new()
        for k in range(9):
            a, r = k * 2.4, rng.uniform(.35, .85) * H / 2; s = rng.uniform(.04, .085)
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s, matrix=Matrix.Translation((-.25 * math.sqrt(1 - (r / H * 2) ** 2) - .01, math.cos(a) * r, H / 2 + math.sin(a) * r)) @ Matrix.Diagonal((.7, 1.2, .9, 1)))
        me = BT.mesh_from_bm("Stones", bm); me.materials.append(BT.palette_mat("root_stone", "85847E")); out.append(bpy.data.objects.new("Stones", me))
        return out

    def splinters(self, p, R):
        rng = random.Random(8); bm = bmesh.new()
        for k in range(6):
            a = k * 2 * math.pi / 6; c = p + Vector((0, math.cos(a), math.sin(a))) * R * .46 - Vector((.07, 0, 0)); L = rng.uniform(.08, .34)
            geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=R * .50, radius2=R * .10, depth=L)
            for v in geom["verts"]:
                x, y, z = v.co; v.co = c + Vector((z + L / 2 - .03, y, x))
        me = BT.mesh_from_bm("Splinters", bm); me.materials.append(BT.palette_mat("split_wood", "A38A63"))
        return [bpy.data.objects.new("Splinters", me)]

    # ---- meshes

    def stems(self):
        me = bpy.data.meshes.new("Wires"); bm = bmesh.new(); skin = bm.verts.layers.skin.verify(); made = []
        for b, parent, at in self.wires:
            vs = [] if parent is None else [made[parent][at]]
            for q, r in list(zip(b.pts, b.radii))[len(vs):]:
                v = bm.verts.new(q); v[skin].radius = (r, r); v[skin].use_root = not vs
                if vs:
                    bm.edges.new((vs[-1], v))
                vs.append(v)
            made.append(vs)
        bm.to_mesh(me); bm.free()
        o = BT.link(bpy.data.objects.new("Stems", me)); m = o.modifiers.new("Skin", "SKIN"); m.branch_smoothing = 0; m.use_smooth_shade = True
        TC.apply_modifiers(o)
        bm = bmesh.new(); bm.from_mesh(o.data); bad = close(bm); bm.to_mesh(o.data); bm.free()
        if self.tree.get("smooth"):
            o.modifiers.new("Subdivision", "SUBSURF").levels = 1; TC.apply_modifiers(o)
        print(f"STEMS {len(self.wires)} wires, {TC.tris(o)} tris, {bad} bad edges")
        return self.finish(o)

    def finish(self, o):
        """Bark layout and material."""
        roots = [b for b, parent, _ in self.wires if parent is None]; rest = [b for b, parent, _ in self.wires if parent is not None]
        fake = SimpleNamespace(all=roots + rest, stems=[SimpleNamespace(pts=b.pts, radius=lambda z, b=b: b.radii[0]) for b in roots], tree=self.tree, top=self.top,
                               is_dead=[False] * len(self.wires))
        if self.tree["plant"] == "log":
            self.log_uv(o.data)
        else:
            TC.CardTree.uv_map(fake, o.data)
        o.data.materials.clear(); o.data.materials.append(BT.bark_material(self.tree))
        for p in o.data.polygons:
            p.use_smooth = True; p.material_index = 0
        return o

    def log_uv(self, me):
        """v along the log, u around it with the top at .5; roots and stubs use a plain strip of bark."""
        X = self.tree["size"][0]; trunk = self.wires[0][0]; uv = me.uv_layers.new(name="UVMap")
        lines = [TC.segs(b)[0] for b, *_ in self.wires]

        def near(p, segs):
            best = None
            for a, c, _, L in segs:
                t = min(1, max(0, (p - a).dot(c - a) / (L * L))); q = a.lerp(c, t); d = (p - q).length
                if best is None or d < best[0]:
                    best = (d, q)
            return best
        for f in me.polygons:
            c = f.center; scores = []
            for (b, *_), s in zip(self.wires, lines):
                d, q = near(c, s); scores.append(d / max(b.radii[0] if b is not trunk else max(.12, .27 * (1 - .5 * c.x / X) + .46 * max(0, 1 - c.x / .9) ** 2), 1e-3))
            trunkish = scores[0] <= min(scores[1:]) and c.x > 0
            u0 = None
            for li in f.loop_indices:
                p = me.vertices[me.loops[li].vertex_index].co
                if trunkish:
                    _, q = near(p, lines[0]); r = p - q; u = (math.atan2(r.y, -r.z) / (2 * math.pi)) % 1; u0 = u if u0 is None else u0; u += round(u0 - u)
                    uv.data[li].uv = (u, min(.999, max(.001, p.x / X)))
                else:
                    uv.data[li].uv = ((p.y + p.z) * .35, .015 + (p - f.center).length * .02)

    def leaves(self, grids, n, keep, grow, mat):
        kinds, needles = BT.ATLASES[self.tree["atlas"]]["kinds"], BT.ATLASES[self.tree["atlas"]].get("needles")
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); wind = bm.loops.layers.uv.new("Wind"); normals = []
        for i, (p, U, N, L, v, bend, cup, mir, centre, out, phase, width) in enumerate(self.cards):
            turned = mir  # a mirrored picture turns the winding; every face must look along N
            if i % keep and not (v == 3 and needles):  # the leading shoot stays
                continue
            X = U.cross(N).normalized(); ox, oy = TC.ORIGIN[kinds[v]]; pts, quads = grids[n][v]; made = {}; L *= grow; bend = bend or .01
            for key, q in pts.items():
                x, y = (q.x - ox) * (-width if mir else width) * (1 if width == 1 else 1.35 - 1.2 * q.y), q.y - oy  # a narrow card is a shoot: pointed
                co = p + (X * x + U * (math.sin(bend * y) / bend) - N * ((1 - math.cos(bend * y)) / bend + cup * x * x * (1.6 if cup > 1 else 1))) * L
                if self.limits:
                    co.x = min(self.limits[1], max(self.limits[0], co.x))
                co.z = max(co.z, .02)
                made[key] = bm.verts.new(co); normals.append(((co - centre).normalized() * .7 + out * .8 + UP * .35).normalized())
            for q in quads:
                f = bm.faces.new([made[c] for c in (q[::-1] if turned else q)]); f.smooth = True
                for lp, c in zip(f.loops, q[::-1] if turned else q):
                    lp[uv].uv = ((v % 2 + pts[c].x) / 2, (1 - v // 2 + pts[c].y) / 2)
                    lp[wind].uv = (phase, min(1, max(0, lp.vert.co.z / self.wind_top)))
        me = BT.mesh_from_bm("Crown", bm); me.normals_split_custom_set_from_vertices(normals); me.materials.append(mat)
        return bpy.data.objects.new("Crown", me)

    def far_stems(self, i):
        """LOD 1: a four-sided tube per wire; LOD 2: three sides, main stems only. (Decimating the skin mesh this far leaves spikes.)"""
        bm = bmesh.new()
        for b, parent, _ in self.wires:
            if parent is None or i == 1:
                k = [0, len(b.pts) // 2, len(b.pts) - 1] if parent is None and len(b.pts) < 9 else list(range(0, len(b.pts), i + 1)) if parent is None else [0, len(b.pts) - 1]
                BT.tube(bm, [b.pts[j] for j in k], [b.radii[j] * 1.25 for j in k], 5 - i, cap=False)
        return self.finish(BT.link(bpy.data.objects.new("Stems", BT.mesh_from_bm("Stems", bm))))

    def build_lods(self, name, mat, coll, count=3):
        lods, log = self.tree.get("lods", LODS), self.tree["plant"] == "log"; out = []; stems = self.stems()
        if mat:
            grids = TC.outlines(self.tree["atlas"], [l[0] for l in lods if l[0]]); V = lambda x, y: Vector((x, y))
            grids[0] = [({(a, b): V(a / 2, b) for a in range(3) for b in range(2)}, [((a, 0), (a + 1, 0), (a + 1, 1), (a, 1)) for a in (0, 1)])] * 4  # folded along the stem
        for i, (n, keep, grow) in enumerate(lods[:count]):
            parts = [self.leaves(grids, n, keep, grow, mat)] if mat else []
            parts += [o for f in self.extra for o in f(i)]
            b = self.far_stems(i) if i and not log else TC.CardTree.lighter_bark(None, stems, round(self.tree["bark_tris"] * (1, .4, .28)[i]), whole=False)
            bpy.context.scene.collection.objects.unlink(b)
            out.append(BT.join([b] + parts, f"{name}_LOD{i}", coll)); out[-1].data.transform(Matrix.Translation(self.shift))
        bpy.data.objects.remove(stems)
        return out
