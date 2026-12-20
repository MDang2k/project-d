"""The second tree method of tools/build_trees.py: trunk and limbs are ONE closed mesh, the crown is made of bent branch cards.

- Bark: a single vertex extruded into a skeleton, Skin modifier with a radius per vertex (the trunk's measured on the reference
  sheet: "profile" or "stems"), Subdivision, Decimate, all applied.
- Atlas (style "branch" in build_trees.ATLASES): 4 pictures of a small branch (stem, twigs, leaves) in a 2 x 2 atlas. "kinds": a
  "fan" spreads up and out, a "hang" is a bundle of long thin twigs, an "arch" is a branch bending over with twigs hanging from it.
- Crown: groups of 3 or 4 cards along the limbs. A card is a grid cut around its picture's outline and bent; its stem starts on the
  limb. Hang cards leave the limb outwards and bend over until they hang (seen from outside); arch cards stand upright and point
  outwards (seen from the side, where a hang card is edge-on). Every LOD uses the same cards (LOD 2 every third, bigger), so switching does not show.

A tree uses this method when its build_trees.TREES entry has a "limb_arc". Several "stems": the others fork off the first. Only build_trees.py calls in here.
"""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
import build_trees as BT

# ---------------------------------------------------------------- the branch pictures

CELL, GRID = 1024, 2
LEAF = (0.078, 0.70)  # leaf length in cell widths; width as a share of it
# half outlines of leaves, stalk to tip
HALF_LEAF = {
    "birch": [(0.0, 0.0), (.30, .06), (.46, .20), (.43, .26), (.47, .34), (.37, .44), (.39, .52), (.27, .62), (.27, .69), (.13, .82), (0.0, 1.0)],
    "oval": [(0.0, 0.0), (.18, .05), (.38, .20), (.49, .40), (.46, .56), (.34, .74), (.16, .90), (0.0, 1.0)],
    "poplar": [(0.0, 0.0), (.24, .02), (.46, .13), (.50, .27), (.41, .46), (.26, .67), (.11, .87), (0.0, 1.0)],
    "willow": [(0.0, 0.0), (.30, .12), (.50, .36), (.45, .62), (.26, .84), (0.0, 1.0)],
}


def leaf(bm, col, p, up, tilt, L, colour, shade, outline, width):
    """Folded along the midrib, with a lighter rib. up: direction in the card; tilt: out-of-card turn."""
    f = Vector((0, -1, 0)); up = up.normalized(); side = up.cross(f).normalized()
    R = Matrix.Rotation(tilt[0], 3, up) @ Matrix.Rotation(tilt[1], 3, side)
    side, up, n = R @ side, R @ up, R @ f
    pt = lambda x, y: p + side * (x * L * width) + up * (y * L) + n * (abs(x) * .22 * L - y * y * .12 * L)
    for s, k in ((1, 1.06), (-1, .90)):
        vs = [bm.verts.new(pt(s * x, y)) for x, y in outline]
        fc = bm.faces.new(vs if s > 0 else vs[::-1])
        for lp in fc.loops:
            lp[col] = (*[min(1, c * shade * k) for c in colour], 1)
    rib = [bm.verts.new(pt(x, y) + n * .004) for x, y in ((-.025, -.16), (.025, -.16), (.012, .9), (-.012, .9))]
    fc = bm.faces.new(rib)
    for lp in fc.loops:
        lp[col] = (*[min(1, c * shade + .10) for c in colour], 1)


def ball(bm, col, p, r, colour):
    """A fruit, lit from the upper left."""
    light = Vector((-.45, -.6, .66)).normalized()
    vs = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)["verts"]
    for v in vs:
        v.co += p
    for f in {f for v in vs for f in v.link_faces}:
        k = .62 + .5 * max(0, (f.calc_center_median() - p).normalized().dot(light))
        for lp in f.loops:
            lp[col] = (*[min(1, c * k) for c in colour], 1)


def curve(p, ang, L, bend, rng, n=9):
    pts = [p.copy()]
    for _ in range(n):
        ang += bend / n + rng.uniform(-.06, .06)
        pts.append(pts[-1] + Vector((math.sin(ang), 0, math.cos(ang))) * (L / n))
    return pts


def at(pts, t):
    f = t * (len(pts) - 1); i = min(int(f), len(pts) - 2)
    return pts[i].lerp(pts[i + 1], f - i), (pts[i + 1] - pts[i]).normalized()


def spray(atlas, variant, season):
    """One branch, flat in the XZ plane: x -0.5..0.5, z 0..1, starting at the middle of the bottom edge.
    Autumn has the summer leaves in other colours, with some fallen: the normal map and the card outlines fit both."""
    spec = BT.ATLASES[atlas]
    rng, fall = random.Random(BT.stable(atlas) * 31 + variant), random.Random(BT.stable(atlas + "_autumn") + variant)
    autumn = season == "autumn"
    bm = bmesh.new(); col = bm.loops.layers.color.new("Col")  # byte colours: sRGB hex goes in as is
    if spec.get("needles"):
        return frond(bm, col, spec, variant, rng)
    pal = [BT.vcol(h) for h in spec["summer"]]
    pal_autumn = [BT.vcol(h) for h in spec.get("autumn") or spec["summer"]]
    dark, young = BT.vcol(spec["twig"]), BT.vcol(spec["twig_young"])
    kind = spec["kinds"][variant]
    hanging = kind != "fan"
    (leaf_len, leaf_width), outline, strands = spec.get("leaf", LEAF), HALF_LEAF[spec.get("outline", "birch")], spec.get("strands", 11)
    spread, step = spec.get("spread", 1), spec.get("step", 1)  # angle of the side twigs; distance between leaves
    lean = (-.10, .12, .02, -.04)[variant]; bend = (.35, -.40, .10, -.15)[variant]
    main = curve(Vector((0, 0, 0)), lean, .94 if hanging else (.84, .84, .88, .80)[variant], bend, rng, 14)
    twigs = [(main, .0105, .0035, .30)]  # points, radius at both ends, where the leaves start
    n_side = (9, 8, 10, 9)[variant]
    if kind == "arch":  # starts at the left edge, see ORIGIN
        main = curve(Vector((ORIGIN["arch"][0] - .5, 0, ORIGIN["arch"][1])), .45, 1.08, 2.3, rng, 16)
        twigs = [(main, .0095, .0028, .12)]
        for k in range(strands + 1):
            q, e = at(main, .16 + .82 * k / strands)
            ang, pts = math.atan2(e.x, e.z) + rng.uniform(-.1, .5), [q.copy()]
            for _ in range(max(3, round((q.z - .03) * rng.uniform(spec.get("fall", .35), 1.0) / .05))):
                ang += (math.pi - ang) * .42 + rng.uniform(-.09, .09)  # turns down fast, then hangs
                pts.append(pts[-1] + Vector((math.sin(ang), 0, math.cos(ang))) * .05)
            twigs.append((pts, .0040, .0017, .06))
        for k in range(9):  # short ones on top, so the branch carries a body of leaves
            q, e = at(main, .12 + .74 * k / 8)
            twigs.append((curve(q, math.atan2(e.x, e.z) - rng.uniform(.4, .9), rng.uniform(.10, .19), .5, rng, 5), .0036, .002, .1))
    if kind == "hang":  # long thin twigs that leave the stem early and run along it, each to its own length
        twigs = [(main, .0075, .0022, .10)]
        for k in range(strands):
            t = .03 + .56 * k / (strands - 1)
            p, d = at(main, t)
            sgn = 1 if (k + variant) % 2 else -1
            a0 = math.atan2(d.x, d.z) + sgn * rng.uniform(.35, .75)
            twigs.append((curve(p, a0, (.97 - p.z) * rng.uniform(.55, .98), -sgn * rng.uniform(.35, .75), rng), .0042, .0018, .08))
    for k in range(0 if hanging else n_side):
        t = .16 + .74 * (k + rng.uniform(-.2, .2)) / (n_side - 1)
        p, d = at(main, min(.97, max(.08, t)))
        sgn = 1 if (k + variant) % 2 else -1
        a0 = math.atan2(d.x, d.z) + sgn * rng.uniform(.75, 1.0) * spread
        L = (.50 * math.sin(math.pi * min(1, .30 + .62 * t)) ** .8 + .02) * rng.uniform(.85, 1.1) * spec.get("side", 1)
        pts = curve(p, a0, L, -sgn * rng.uniform(.1, .6), rng)
        twigs.append((pts, .0062, .0026, .12))
        for j in range(2 if L > .26 else 1):
            q, e = at(pts, rng.uniform(.3, .5) + .25 * j)
            s2 = 1 if j % 2 else -1
            sub = curve(q, math.atan2(e.x, e.z) + s2 * rng.uniform(.6, .9), L * rng.uniform(.32, .48), -s2 * .3, rng, 6)
            twigs.append((sub, .004, .0022, .10))
    inside = lambda p, m=0: abs(p.x) < .485 - m and .02 < p.z < .985 - m
    spots = []
    for ti, (pts, r0, r1, start) in enumerate(twigs):
        pts = [p for p in pts if inside(p, .07) or p.z <= .02 or (kind == "arch" and ti == 0)]  # room for the tip leaf
        if len(pts) < 2:
            continue
        radii = [r0 + (r1 - r0) * i / (len(pts) - 1) for i in range(len(pts))]
        BT.tube(bm, pts, radii, 6, col, dark if ti == 0 else [(a + b) / 2 for a, b in zip(dark, young)], cap=False)
        length = sum((b - a).length for a, b in zip(pts, pts[1:]))
        n = max(2, int(length * (1 - start) / (.026 if hanging else .030) / step))
        for i in range(n + 1):  # alternate leaves, one at the tip
            t = start + (1 - start) * i / n
            q, e = at(pts, min(t, .999))
            sgn = 1 if i % 2 else -1
            if hanging and t > .55 and rng.random() < .35:  # thinner towards the tips
                continue
            a = math.atan2(e.x, e.z) + (0 if i == n else sgn * (rng.uniform(.3, .8) if hanging else rng.uniform(.55, 1.15)))
            spots.append((q, a, t))
    for q, a, t in spots:
        up = Vector((math.sin(a), 0, math.cos(a)))
        L = leaf_len * rng.uniform(.78, 1.15) * (.85 if t > .9 else 1)
        p = q + up * L * .16
        if not (inside(p) and inside(p + up * L)):
            continue
        back = rng.random() < .42  # a darker layer behind the twigs gives the picture depth
        p.y = rng.uniform(.02, .06) if back else rng.uniform(-.06, -.015)
        pick = rng.choice(range(len(pal)))
        odd = rng.random() < .02
        base = pal_autumn[pick % len(pal_autumn)] if autumn else BT.vcol(spec["odd_leaf"]) if odd else pal[pick]
        out = min(1, (abs(q.x) * 1.5 + q.z) / 1.3)
        tilt = (rng.gauss(0, .42), rng.gauss(0, .30))
        shade = (.66 if back else .92) + .16 * out + rng.uniform(-.05, .05)
        if autumn and fall.random() > spec["autumn_keep"]:
            continue
        leaf(bm, col, p, up, tilt, L, base, shade, outline, leaf_width)
    for k in range(spec.get("fruit_n", 0)):  # in front of the leaves, under a twig
        q, _, _ = fall.choice([s for s in spots if abs(s[0].x) < .36 and .25 < s[0].z < .8])
        ball(bm, col, Vector((q.x, -.10, q.z - .02)), .042 * fall.uniform(.85, 1.1), BT.vcol(spec["fruit"][k % len(spec["fruit"])]))
    if variant == 3 and "berries" in spec:  # (clusters, berries in each, radius, summer colours, autumn colours): only in the last picture
        n, count, r, summer, fallen = spec["berries"]; tones = [BT.vcol(h) for h in (fallen if autumn else summer)]
        for mid in rng.sample([s[0] for s in spots if abs(s[0].x) < .30 and .40 < s[0].z < .86], n):
            for k in range(count):
                q = rng.uniform(0, 1) ** .5 * r * 3.2; a = rng.uniform(0, 6.28)
                ball(bm, col, Vector((mid.x + math.cos(a) * q * 1.25, -.10 - rng.uniform(0, .04), mid.z + math.sin(a) * q * .8)), r * rng.uniform(.8, 1.15), rng.choice(tones))
    return picture(bm, variant)


def picture(bm, variant):
    ob = BT.link(bpy.data.objects.new(f"spray{variant}", BT.mesh_from_bm(f"spray{variant}", bm)))
    ob.location = (0, 0, -.5)
    return ob


def frond(bm, col, spec, variant, rng):
    """Spruce: a stem with side twigs in one plane, needles close together on both sides. The last picture is the upright leading shoot."""
    pal, tip = [BT.vcol(h) for h in spec["summer"]], BT.vcol(spec["tip"]); dark = BT.vcol(spec["twig"]); lead = variant == 3
    main = curve(Vector((0, 0, 0)), (.05, -.06, .02, 0)[variant], .93, (.15, -.2, .1, 0)[variant], rng, 12); twigs = [(main, .011, 1.0)]
    for k in range(7 if lead else 17):
        t = (.05 + .5 * k / 6) if lead else (.07 + .84 * k / 16); p, d = at(main, t); s = 1 if k % 2 else -1
        L = (.30 - .12 * k / 6 if lead else .47 * (1 - t) ** .72 * min(1, .55 + 2.2 * t) + .05) * rng.uniform(.88, 1.1)
        pts = curve(p, math.atan2(d.x, d.z) + s * rng.uniform(.72, .92) * (.7 if lead else 1), L, -s * rng.uniform(.1, .4), rng, 7); twigs.append((pts, .007, .9))
        for j in range(0 if lead or L < .2 else 2):
            q, e = at(pts, .35 + .3 * j); u = 1 if j % 2 else -1
            twigs.append((curve(q, math.atan2(e.x, e.z) + u * .7, L * .34, 0, rng, 4), .005, .8))
    for pts, r, size in twigs:
        pts = [q for q in pts if abs(q.x) < .46 and q.z < .95]
        if len(pts) < 2:
            continue
        BT.tube(bm, pts, [r * (1 - .6 * i / len(pts)) for i in range(len(pts))], 5, col, dark, cap=False); length = sum((b - a).length for a, b in zip(pts, pts[1:]))
        n = max(4, int(length / .0075))
        for i in range(n + 1):
            t = i / n; q, e = at(pts, min(t, .999)); s = 1 if i % 2 else -1; a = math.atan2(e.x, e.z) + (0 if i == n else s * rng.uniform(.45, .95))
            up = Vector((math.sin(a), 0, math.cos(a))); L = spec["leaf"][0] * size * rng.uniform(.8, 1.15) * (1 - .35 * t); p = q.copy(); p.y = rng.uniform(-.05, .05)
            if abs((p + up * L).x) > .49 or not .0 < (p + up * L).z < .985:
                continue
            c = rng.choice(pal); w = max(0, t - .6) * 1.6; c = [x * (1 - w) + y * w for x, y in zip(c, tip)]
            leaf(bm, col, p, up, (rng.gauss(0, .5), rng.gauss(0, .3)), L, c, rng.uniform(.75, 1.08), HALF_LEAF["willow"], spec["leaf"][1])
    return picture(bm, variant)


def make_branch_atlas(atlas):
    """<atlas>_{summer,autumn}_albedo.png and <atlas>_normal.png."""
    BT.setup_render(CELL)
    bpy.context.scene.cycles.samples = 32
    A = CELL * GRID
    for season in ["summer"] + (["autumn"] if BT.ATLASES[atlas].get("autumn") else []):
        alb = np.zeros((A, A, 4), np.float32); nrm = np.ones((A, A, 4), np.float32); nrm[..., :3] = (.5, .5, 1)
        for v in range(GRID * GRID):
            ob = spray(atlas, v, season)
            x0, y0 = (v % GRID) * CELL, (GRID - 1 - v // GRID) * CELL
            for pas in ([False, True] if season == "summer" else [False]):
                ob.data.materials.clear(); ob.data.materials.append(BT.emission_mat("n" if pas else "c", normal=pas))
                path = os.path.join(BT.TMP, f"{atlas}_{season}_{v}_{'n' if pas else 'c'}.png")
                BT.render_cell(ob, "front", 1.0, path, pas)
                px = BT.load_px(path)
                if pas:
                    m = px[..., 3:4]
                    px = np.concatenate([px[..., :3] * m + np.array([.5, .5, 1]) * (1 - m), np.ones_like(m)], axis=2)
                else:
                    m = px[..., 3] > .5
                    px[~m, :3] = px[m][:, :3].mean(axis=0) * .9  # no dark fringes when the texture is filtered
                (nrm if pas else alb)[y0:y0 + CELL, x0:x0 + CELL] = px
            bpy.data.objects.remove(ob, do_unlink=True)
        BT.save_px(alb, os.path.join(BT.TEX, f"{atlas}_{season}_albedo.png"))
        if season == "summer":
            BT.save_px(nrm, os.path.join(BT.TEX, f"{atlas}_normal.png"))


# ---------------------------------------------------------------- card outlines

# per LOD: grid cells per side, every how many cards one stays, card size, triangle limit of the whole tree (vegetation spec s6)
LODS = [(6, 1, 1.0, 15000), (2, 1, 1.0, 2500), (1, 3, 1.55, 600)]
BEND, CUP, RIPPLE = .75, .55, .022  # radians over the length; across; small waves (share of the size)
HANG_BEND, HANG_CUP = 1.55, .5  # hang cards: from level to nearly straight down
ORIGIN = {"fan": (.5, 0), "hang": (.5, 0), "arch": (.06, .59)}  # where the stem starts in the picture
M = 128  # cells per side of the coarse distance map


def outlines(atlas, grids=None):
    """{grid size: [(points, quads) per picture]}: flat grids over the pictures, empty cells dropped, the border pulled in to the leaves."""
    px = BT.load_px(os.path.join(BT.TEX, f"{atlas}_summer_albedo.png"))[..., 3] > .5
    A = px.shape[0] // 2
    masks = [px[(1 - v // 2) * A:(2 - v // 2) * A, (v % 2) * A:(v % 2 + 1) * A] for v in range(4)]
    dists = []  # distance to the nearest leaf pixel, in cell widths
    for m in masks:
        ys, xs = np.nonzero(m.reshape(M, A // M, M, A // M).any(axis=(1, 3)))
        d = np.empty((M, M), np.float32)
        for y in range(M):
            d[y] = np.sqrt(((ys[None] - y) ** 2 + (xs[None] - np.arange(M)[:, None]) ** 2).min(axis=1))
        dists.append(d / M)
    return {n: [outline(masks[v], dists[v], n) for v in range(4)] for n in grids or [l[0] for l in LODS]}


def outline(mask, dist_map, n):
    h = mask.shape[0] / n
    pts = {(i, j): Vector((i / n, j / n)) for i in range(n + 1) for j in range(n + 1)}
    quads = [((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)) for j in range(n) for i in range(n)
             if mask[int(j * h):int((j + 1) * h), int(i * h):int((i + 1) * h)].mean() > .004]
    count, rim, near = {}, {}, {}
    for q in quads:
        for a, b in zip(q, q[1:] + q[:1]):
            count[frozenset((a, b))] = count.get(frozenset((a, b)), 0) + 1
    for e, c in count.items():
        a, b = e
        near.setdefault(a, set()).add(b); near.setdefault(b, set()).add(a)
        if c == 1:
            rim.setdefault(a, set()).add(b); rim.setdefault(b, set()).add(a)
    dist = lambda p: dist_map[min(M - 1, max(0, int(p.y * M))), min(M - 1, max(0, int(p.x * M)))]
    start = {k: p.copy() for k, p in pts.items()}
    for _ in range(14):
        for k, nb in rim.items():
            p = pts[k].lerp(sum((pts[o] for o in near[k]), Vector((0, 0))) / len(near[k]), .12)
            if (p - start[k]).length > .48 / n * (1 if n > 4 else .8):
                continue
            if all(dist(p.lerp(pts[o], t / 8)) > .010 for o in nb for t in range(9)):
                pts[k] = p
    return {k: pts[k] for k in {k for q in quads for k in q}}, quads


# ---------------------------------------------------------------- the tree

LIMB_SHARE, LIMB_TIP = 0.42, 0.018  # limb root radius as a share of the trunk there; tip radius in metres
SINK = 0.25  # the foot goes this deep into the ground
BARK_TRIS = 1450  # LOD 0; in the other LODs the bark gets what the leaves leave of the limit
SITE_GAP = 1.35  # metres between card groups along a limb
LOWEST_LEAF = 2.9  # metres: cards shrink to end above this, so one can walk and see under the crown (trees are placed down to 0.85 size)
CROWN_OVER = 1.6  # metres the leaves stand over the trunk's tip, for the wind's height share


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def segs(b):
    out, acc = [], 0
    for a, c in zip(b.pts, b.pts[1:]):
        out.append((a, c, acc, (c - a).length)); acc += (c - a).length
    return out, acc


def arc(p, az, el0, el1, L, n, rng, wild=1):
    """n points from p: leaves at elevation el0 and arches over to el1 (degrees)."""
    pts = [p.copy()]
    for i in range(n):
        e = math.radians(el0 + (el1 - el0) * (i / max(1, n - 1)) ** 1.3 + rng.uniform(-5, 5) * wild); az += rng.uniform(-.12, .12) * wild
        pts.append(pts[-1] + Vector((math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e))) * (L / n))
    return pts


def flaws(me):
    """Where a mesh is torn: middles of the edges that do not have exactly two faces, corners of the pieces that came off."""
    bm = bmesh.new(); bm.from_mesh(me)
    left, parts = set(bm.verts), []
    while left:
        stack = [left.pop()]; part = list(stack)
        while stack:
            for e in stack.pop().link_edges:
                for w in e.verts:
                    if w in left:
                        left.remove(w); stack.append(w); part.append(w)
        parts.append(part)
    parts.sort(key=len)
    out = [(e.verts[0].co + e.verts[1].co) / 2 for e in bm.edges if not e.is_manifold] + [v.co.copy() for p in parts[:-1] for v in p]
    bm.free()
    return out


def check_one_piece(o):
    torn = flaws(o.data)
    assert not torn, f"{o.name}: bark torn in {len(torn)} places, the first at {torn[0]}"


def apply_modifiers(o):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear(); o.data = me
    if len({i for p in me.polygons for i in p.vertices}) < len(me.vertices):  # Skin can leave a stray vertex at a fork
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(me); bm.free()


class Stem:
    """A trunk, or a big arm that forks off it. profile: [(share of its top's height, radius)]."""
    def __init__(self, pts, profile):
        self.pts, self.profile, self.top = pts, profile, pts[-1].z
        self.flat = (pts[-1].z - pts[0].z) / segs(BT.Branch(pts, [], 0))[1] < .7  # an arm that spreads more than it rises

    def slope(self, z):
        """Height won per metre of a flat arm: its rings are spaced along it, the plan counts in heights."""
        if not self.flat:
            return 1
        a, b = next(((a, b) for a, b in zip(self.pts, self.pts[1:]) if z <= b.z), self.pts[-2:])
        return (b.z - a.z) / (b - a).length

    def radius(self, z):
        s = z / self.top
        for (a, ra), (b, rb) in zip(self.profile, self.profile[1:]):
            if s <= b:
                return ra + (rb - ra) * max(0, s - a) / (b - a)
        return self.profile[-1][1]

    def at(self, z):
        z = max(z, self.pts[0].z)
        for a, b in zip(self.pts, self.pts[1:]):
            if z <= b.z:
                return a.lerp(b, (z - a.z) / (b.z - a.z))
        return self.pts[-1].copy()


class Limb:
    """z: height on its stem; forks: [(limb point it leaves from, Branch)]; dead: a dark twig without leaves."""
    def __init__(self, stem, z, branch, forks, dead=False):
        self.stem, self.z, self.branch, self.forks, self.dead = stem, z, branch, forks, dead
        self.shoots = []  # [(limb point, Branch)]: bare upright twigs

    def branches(self):
        return [self.branch] + [x for _, f in self.forks for x in [f] + [k for _, k in kids(f)]] + [s for _, s in self.shoots]


def kids(fork):
    """[(fork point, Branch)]: the twigs on a fork (bare trees only)."""
    return getattr(fork, "kids", [])


class CardTree:
    def __init__(self, tree):
        self.tree = tree
        self.thick = tree.get("thickness", 1.0)
        if "stems" in tree:  # [(height, sideways, radius)] each, in an upright plane turned by "turn" degrees (one for all, or a list)
            turns = tree.get("turn", 0); turns = turns if isinstance(turns, list) else [turns] * len(tree["stems"])
            self.stems = [Stem([Matrix.Rotation(math.radians(a), 3, "Z") @ Vector((x, 0, z)) for z, x, _ in s],
                               [(z / s[-1][0], r * self.thick) for z, _, r in s]) for s, a in zip(tree["stems"], turns)]
        else:
            self.stems = [Stem(BT.skeleton(dict(tree, limbs=0))[0].pts, [(s, r * self.thick) for s, r in tree["profile"]])]
        self.top = max(s.top for s in self.stems)
        self.split = self.stems[1].pts[0].z if len(self.stems) > 1 else None  # the height where the other stems fork off the first
        self.limbs = [l for s in self.stems for l in self.fitting(s, sorted(self.plan(s) + self.dead_twigs(s) + self.extra_limbs(s), key=lambda l: l.z))]
        self.add_shoots()
        limbs = [(b, l.dead) for l in self.limbs for b in l.branches()]
        self.all = [BT.Branch(s.pts, [s.radius(p.z) for p in s.pts], 0) for s in self.stems] + [b for b, _ in limbs]
        self.is_dead = [False] * len(self.stems) + [d for _, d in limbs]

    def outward(self, stem):
        """Azimuth away from the other stems."""
        d = stem.pts[-1] - sum((s.pts[-1] for s in self.stems), Vector()) / len(self.stems)
        return math.atan2(d.y, d.x) if len(self.stems) > 1 else 0

    def dead_twigs(self, stem):
        """tree["dead"]: (stem number, height, degrees from outwards, length[, elevation at the root, at the tip, radius at the root,
        at the tip])"""
        out, rng = [], random.Random(self.tree["seed"] + 5)
        for i, z, deg, L, *more in self.tree.get("dead", []):
            el0, el1, r0, r1 = more or (48, 18, .045, .010)
            if self.stems[i] is not stem:
                continue
            az = self.outward(stem) + math.radians(deg); p = stem.at(z); R = stem.radius(z)
            pts = arc(p, az, el0, el1, L, 4, rng)
            pts.insert(1, p + (pts[1] - p).normalized() * (R * 1.3 + .05) / math.cos(math.radians(el0)))
            pts = pts[:2] + [q for q in pts[2:] if (q - p).length > (pts[1] - p).length + .12]
            m = len(pts) - 1
            twig = BT.Branch(pts, [r0] + [r0 - (r0 - r1) * (i - 1) / (m - 1) for i in range(1, m + 1)], 1)
            fork = arc(pts[2], az + rng.choice((-.8, .8)), el0 + 12, el1 + 12, L * .42, 2, rng)
            out.append(Limb(stem, z, twig, [(2, BT.Branch(fork, [.024, .018, .009], 2))] if r1 < .05 else [], True))  # a thick tip: a stub
        return out

    def plan(self, stem):
        t, out = self.tree, []
        rng = random.Random(t["seed"] + self.stems.index(stem)); away = self.outward(stem)
        (short, more), (el0, el1) = t["limb_len"], t["limb_arc"]
        n = t["limbs"][self.stems.index(stem)] if isinstance(t["limbs"], list) else t["limbs"]
        for k in range(n):
            x = k / max(1, n - 1)
            z = stem.top * (t["crown_base"] + round(.94 - t["crown_base"], 3) * x ** .78)
            if stem.flat:
                z = BT.interp(stem.pts, .34 + .58 * x)[0].z
            R = stem.radius(z) / self.thick; r0 = max(.02, R * t.get("limb_share", LIMB_SHARE))  # full size: paths do not move with the thickness
            az = k * 2.39996 + rng.uniform(-.25, .25)
            L = (more * (1 - x) ** t.get("taper", .55) + short) * (.78 if k == 0 else 1) * rng.uniform(.92, 1.08)
            if len(self.stems) > 1:  # short towards the other stem
                L *= 1 - .55 * max(0, -math.cos(az)); az += away
            if stem.flat:  # to both sides
                az = away + (1 if k % 2 else -1) * rng.uniform(.7, 1.1)
            out.append(self.limb(stem, z, az, L, el0, el1, k, rng, r0))
        return out

    def extra_limbs(self, stem):
        """tree["extra"]: (stem number, height, degrees from outwards, length, elevation at the root, at the tip, radius at the root)"""
        rng = random.Random(self.tree["seed"] + 9)
        return [self.limb(stem, z, self.outward(stem) + math.radians(deg), L, el0, el1, k, rng, r0)
                for k, (i, z, deg, L, el0, el1, r0) in enumerate(self.tree.get("extra", [])) if self.stems[i] is stem]

    def fitting(self, stem, limbs):
        """Without the limbs that are too close to the one below for a ring of the trunk in between."""
        out, low = [], 0
        if self.split and stem is not self.stems[0]:
            low = stem.pts[1].z
        for l in limbs:
            f = stem.slope(l.z); bottom = l.z - (stem.radius(l.z) * .7 + .06) * f
            if self.split and stem is self.stems[0]:
                ring = next(p.z for p in stem.pts if p.z > self.split + .01)
                if self.split - .3 < l.z < ring or (l.z > self.split and bottom < ring + .02):
                    continue
            if bottom > low + .02 * f:
                out.append(l); low = l.z
        return out

    def add_shoots(self):
        rng = random.Random(self.tree["seed"] + 7); n = self.tree.get("shoots", 0)
        limbs = [l for l in self.limbs if not l.dead and len(l.branch.pts) > 4]
        for j in range(n):
            l = limbs[int((j + .5) * len(limbs) / n)]; i = len(l.branch.pts) - 2 - (j % 2 and len(l.branch.pts) > 5)
            p, L = l.branch.pts[i], rng.uniform(1.5, 2.3); d = Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), 1)).normalized()
            e = Vector((rng.uniform(-.2, .2), rng.uniform(-.2, .2), 1)).normalized()
            pts = [p, p + d * .16, p + d * L * .5, p + d * L * .5 + e * L * .5]
            l.shoots.append((i, BT.Branch(pts, [.026, .026, .019, .009], 3)))

    def limb(self, stem, z, az, L, el0, el1, k, rng, r0):
            t = self.tree; R, wild = stem.radius(z) / self.thick, t.get("wild", 1)
            pts = arc(stem.at(z), az, el0, el1, L, t.get("limb_segs") or (5 if L > 2.6 else 4), rng, wild)
            # first ring clear of the trunk's corners (skin rings are square: corners reach 1.41 R)
            e = math.radians(40)
            d = Vector((math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e)))
            pts.insert(1, pts[0] + d * ((R * 1.3 + r0 * .6) / math.cos(e)))
            if (pts[2] - pts[1]).length < .3:
                del pts[2]
            m = len(pts) - 1; r0 *= self.thick
            limb = BT.Branch(pts, [r0] + [r0 + (LIMB_TIP - r0) * ((i - 1) / (m - 1)) ** .8 for i in range(1, m + 1)], 1)
            forks = []
            for j, i in enumerate(range(2, 2 + t["forks"]) if "forks" in t else (2, 3) if m >= 5 else (2,)):
                if i >= m:
                    continue
                sgn = 1 if (j + k) % 2 else -1
                turn, fl = rng.uniform(.6, .95) * t.get("fork_turn", 1), L * max(.28, .5 - .12 * j)
                fp = arc(pts[i], az + sgn * turn, el0 + 1, el1 - 2, fl, 4 if t.get("twigs") else 3, rng, wild)
                fr = limb.radii[i] * .72
                fork = BT.Branch(fp, [fr, fr * .8, fr * .5, .012] if len(fp) == 4 else [fr, fr * .85, fr * .65, fr * .4, .012], 2)
                if t.get("twigs"):
                    fork.kids = []
                    for q in (2, 3):
                        kp = arc(fp[q], az + sgn * turn + (1 if q == 2 else -1) * rng.uniform(.6, 1.0), el0 + 8, el1 + 8, fl * rng.uniform(.34, .5), 2, rng, wild)
                        fork.kids.append((q, BT.Branch(kp, [fork.radii[q] * .7, fork.radii[q] * .55, .010], 3)))
                forks.append((i, fork))
            return Limb(stem, z, limb, forks)

    # ---- bark

    def skeleton_mesh(self):
        """Every vertex after the first comes from an extrude, so the result is one connected wire."""
        me = bpy.data.meshes.new("Skeleton"); bm = bmesh.new()
        skin = bm.verts.layers.skin.verify()

        def extrude(v, co, r):
            n = bmesh.ops.extrude_vert_indiv(bm, verts=[v])["verts"][0]
            n.co = co; n[skin].radius = (r, r)
            return n

        foot = bm.verts.new((0, 0, -SINK)); foot[skin].radius = (self.stems[0].profile[0][1] * 1.05,) * 2
        joints, split = [], self.split

        def grow(v, b, children):
            nodes = [v]
            for q, r in zip(b.pts[1:], b.radii[1:]):
                nodes.append(extrude(nodes[-1], q, r))
            for start, c in children:
                grow(nodes[start], c, kids(c))

        for stem in self.stems:
            R = stem.radius; first = stem is self.stems[0]
            items = sorted([(l.z, l) for l in self.limbs if l.stem is stem] + ([(split, "split")] if split and first else []), key=lambda i: i[0])
            if first:
                v, stops = foot, [(x * stem.top, None) for x in (0, .016, .047, .094, .14, .21) if x * stem.top < items[0][0] - .4]
            else:
                v, stops = fork, [(stem.pts[1].z, None)]
            for i, (z, l) in enumerate(items):  # a trunk ring between every two joints, or the joints pinch
                if l == "split":  # the stems part at a joint; each has its first ring at its next point
                    stops += [(z, l), (next(p.z for p in stem.pts if p.z > split + .01), None)]
                    continue
                # the ring above must clear the limb's first ring, or the joint swallows it and the trunk pinches
                limb, f = l.branch, stem.slope(z)
                above = limb.pts[1].z + limb.radii[1] * .8 + R(z) * .2 if f == 1 else z + (R(z) * .9 + limb.radii[1] * 1.2) * f
                if i + 1 < len(items):
                    nz, n = items[i + 1]
                    above = min(above, nz - .2 if n == "split" else nz - (R(nz) * .7 + .06) * f)
                stops += [(z - R(z) * .7 * f, None), (z, l)]
                # two rings close together on a thick trunk make a lip: the next limb's lower ring does for both
                if not (R(z) > .3 and i + 1 < len(items) and items[i + 1][1] != "split" and nz - R(nz) * .7 * f - above < .3 * R(z)):
                    stops.append((min(above, stem.top - .05), None))
            stops.append((stem.top, None))
            assert all(a[0] < b[0] for a, b in zip(stops, stops[1:])), f"limbs too close: {[round(s[0], 2) for s in stops]}"
            for z, l in stops:
                v = extrude(v, stem.at(z), stem.radius(z))
                if l is None:
                    continue
                joints.append(v)
                if l == "split":
                    fork = v
                    continue
                grow(v, l.branch, l.forks + l.shoots)
        # A joint vertex gets no ring of its own; its radius only tells Skin how finely to split the edges around it.
        # A big one stops the split: an extra ring inside the trunk would cut the limb loose.
        # Trunk joints only: two joints in a row (the forks) would get a ring of that size between them.
        for w in joints:
            w[skin].radius = (max(e.calc_length() for e in w.link_edges) * 1.05,) * 2
        bm.to_mesh(me); bm.free()
        me.skin_vertices[0].data[0].use_root = True  # set here: the flag does not survive the extrudes
        return me

    def build_bark(self):
        """Trunk and limbs as one closed mesh of about BARK_TRIS triangles."""
        for _ in range(60):  # Skin tears a fork whose rings touch: open that fork a little more and try again
            o = BT.link(bpy.data.objects.new("Skin", self.skeleton_mesh())); ratio = None
            m = o.modifiers.new("Skin", "SKIN"); m.branch_smoothing = .2; m.use_smooth_shade = True
            apply_modifiers(o); skin = o.data; torn = flaws(skin)
            if not torn:
                break
            self.open_forks(torn); bpy.data.objects.remove(o)
        assert not torn, f"{len(torn)} torn edges left, the first at {torn[0]}"
        for _ in range(2):  # first without Decimate, to count
            bpy.data.objects.remove(o)
            o = BT.link(bpy.data.objects.new("Bark", skin.copy()))  # a new object: one whose mesh was swapped decimates into holes
            s = o.modifiers.new("Subdivision", "SUBSURF"); s.levels = s.render_levels = 1
            if ratio:
                d = o.modifiers.new("Decimate", "DECIMATE"); d.use_collapse_triangulate = True; d.ratio = ratio
            apply_modifiers(o); check_one_piece(o)
            ratio = self.tree.get("bark_tris", BARK_TRIS) / tris(o)
        self.uv_map(o.data)
        o.data.materials.clear(); o.data.materials.append(BT.bark_material(self.tree))
        for p in o.data.polygons:
            p.use_smooth = True; p.material_index = 0
        return o

    def open_forks(self, torn):
        joints = []  # (point, the branch that leaves there with all it carries, the way its parent goes on)
        for l in self.limbs:
            b = l.branch
            joints.append((b.pts[0], l.branches(), l.stem.at(l.z + .3) - l.stem.at(l.z - .3)))
            for i, f in l.forks + l.shoots:
                joints.append((f.pts[0], [f] + [k for _, k in kids(f)], b.pts[i + 1] - b.pts[i]))
                joints += [(k.pts[0], [k], f.pts[q + 1] - f.pts[q]) for q, k in kids(f)]
        for k in {min(range(len(joints)), key=lambda k: (joints[k][0] - p).length) for p in torn}:
            at, moved, on = joints[k]; at = at.copy(); d = moved[0].pts[1] - at
            moved[0].opened = getattr(moved[0], "opened", 0) + 1
            if moved[0].opened > 8:  # no room for it: leave the twig out
                assert all(l.branch is not moved[0] for l in self.limbs), f"no room for the limb at {at}: move it"
                for l in self.limbs:
                    for owner, name in [(l, "forks"), (l, "shoots")] + [(f, "kids") for _, f in l.forks if kids(f)]:
                        setattr(owner, name, [c for c in getattr(owner, name) if c[1] is not moved[0]])
                gone = {id(b) for b in moved}; keep = [id(b) not in gone for b in self.all]
                self.is_dead = [d for d, k in zip(self.is_dead, keep) if k]; self.all[:] = [b for b, k in zip(self.all, keep) if k]
                continue
            if on.angle(d) < 1.35:
                R = Matrix.Rotation(math.radians(7), 3, on.cross(d).normalized())
            else:  # wide open already: turn it around its parent
                R = Matrix.Rotation(math.radians(11), 3, on.normalized())
            for b in moved:
                b.pts[:] = [at + R @ (q - at) for q in b.pts]; b.radii[:] = [x * .94 for x in b.radii]

    def lighter_bark(self, bark, target, whole):
        o = bark.copy(); o.data = bark.data.copy(); BT.link(o)
        if target < tris(o):
            m = o.modifiers.new("Decimate", "DECIMATE"); m.use_collapse_triangulate = True; m.ratio = target / tris(o)
            apply_modifiers(o)
        if whole:
            check_one_piece(o)
        return o

    def uv_map(self, me):
        """The bark layout of build_trees.build_trunk. Birch: trunk v = height share, limbs v 0.3-0.9, dead twigs the
        dark foot; tiling barks: metres. u once around."""
        lines = [segs(b) for b in self.all]
        axes = [(b.pts[-1] - b.pts[0]).normalized() for b in self.all]
        birch, tile = self.tree["bark"] == "birch", BT.BARKS[self.tree["bark"]].get("tile", 2.0)

        def locate(p, bi):
            """(distance to the branch axis, length share, radial vector, the point on the axis)"""
            best = None
            for a, c, acc, L in lines[bi][0]:
                t = min(1, max(0, (p - a).dot(c - a) / (L * L)))
                q = a.lerp(c, t); dist = (p - q).length
                if best is None or dist < best[0]:
                    best = (dist, (acc + t * L) / lines[bi][1], p - q, q)
            return best

        uv = me.uv_layers.new(name="UVMap")
        for f in me.polygons:
            c, pick = f.center, None
            for bi, b in enumerate(self.all):
                dist, s, _, q = locate(c, bi)
                score = dist / (self.stems[bi].radius(q.z) if bi < len(self.stems) else b.radii[0] * (1 - s) + b.radii[-1] * s)
                if pick is None or score < pick[0]:
                    pick = (score, bi)
            bi = pick[1]; ax = axes[bi]
            ref = Vector((1, 0, 0)) if bi < len(self.stems) else Vector((0, 0, 1))
            e1 = (ref - ax * ref.dot(ax)).normalized(); e2 = ax.cross(e1)
            ang = lambda p: (math.atan2(p.dot(e2), p.dot(e1)) / (2 * math.pi)) % 1
            u0 = ang(locate(c, bi)[2])
            for li in f.loop_indices:
                p = me.vertices[me.loops[li].vertex_index].co
                _, s, rad, _ = locate(p, bi)
                u = ang(rad) if rad.length > 1e-4 else u0
                u += round(u0 - u)  # no jump across the seam
                v = ((s * lines[bi][1] + (self.stems[bi].pts[0].z if bi < len(self.stems) else 0)) / tile if not birch else min(1, max(0, p.z / self.top)) if bi < len(self.stems)
                     else .01 + .03 * s if self.is_dead[bi] else .3 + .6 * s)
                uv.data[li].uv = (u, v)

    # ---- crown

    def sites(self):
        """Card groups: (point, branch direction, card size, at the tip?, stem, on the stem's top?)"""
        out, small, gap = [], self.tree.get("card", 1.95), self.tree.get("site_gap", SITE_GAP)
        for l in self.limbs:
            if l.dead:
                continue
            limb = l.branch; size = min(max(2.7, small), max(small, segs(limb)[1] * .58))
            on_limb, on_fork = self.tree.get("leaves_from", (.42, .55))  # the share of the branch where the leaves start
            for b, t0 in [(limb, on_limb)] + [(f, on_fork) for _, f in l.forks]:
                k = max(1, round(segs(b)[1] * (1 - t0) / gap))
                for i in range(k + 1 if b is limb else k):
                    t = t0 + (1 - t0) * (i / k if b is limb else (i + 1) / k)
                    p, d = BT.interp(b.pts, min(.985, t))
                    if all((p - q[0]).length > gap * .62 for q in out):
                        out.append((p, d, size * (1 if b is limb else .88), t > .95, l.stem, False))
        for stem in self.stems:
            for s in self.tree.get("leaders", (.80, .87, .93, .985)):
                out.append((stem.at(stem.top * s), Vector((0, 0, 1)), small + .15, s > .9, stem, True))
        if "low_card" in self.tree:  # the lowest group's cards are this much bigger, the top's are not
            zs = [g[0].z for g in out]
            out = [(p, d, size * (1 + (self.tree["low_card"] - 1) * (max(zs) - p.z) / (max(zs) - min(zs))), *rest) for p, d, size, *rest in out]
        if "leafy" in self.tree:  # leaves on this side only
            side = Vector(self.tree["leafy"])
            out = [g for g in out if (g[0] - self.stems[0].at(min(self.stems[0].top, g[0].z))).to_2d().dot(side) > .25]
        return out

    def build_crown(self, cards, n, keep, grow, mat):
        """keep: every how many cards one stays (the random draws stay in step, so kept cards sit where LOD 0 has them)."""
        rng = random.Random(self.tree["crown_seed"])
        kinds = BT.ATLASES[self.tree["atlas"]]["kinds"]; of = {k: [v for v in range(4) if kinds[v] == k] for k in ORIGIN}
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); wind = bm.loops.layers.uv.new("Wind"); normals = []
        curtain, lowest, splay = not of["fan"], self.tree.get("lowest", LOWEST_LEAF), self.tree.get("splay", 1)
        over = self.tree.get("hang_over", 1)  # the share of a hang card that bends over; the rest falls straight
        upward = self.tree.get("upward", 0)  # pulls the fans up
        droop = self.tree.get("droop", 1)  # every how many groups have arch and hang cards
        groups = self.sites(); mid = sum((g[0] for g in groups), Vector()) / len(groups); drawn = 0
        for gi, (p, d, size, tip, stem, leader) in enumerate(groups):
            count = self.tree.get("cards", 3) + (gi % 2); base = rng.uniform(0, 2 * math.pi); gc = p + d * size * .45
            axis = stem.at(min(stem.top, max(0, gc.z))); out = gc - axis; out.z = (gc.z - mid.z) * .35
            out = (out.normalized() if out.length > .2 else Vector((0, 0, 1))) * .75 + Vector((0, 0, .3))
            phase = rng.random()
            for k in range(count):
                pitch = math.radians(rng.uniform(10, 26) if leader else rng.uniform(22, 42) if tip else rng.uniform(42, 66)) * splay
                U = BT.rotate_out(d, pitch, base + k * 2 * math.pi / count + rng.uniform(-.3, .3))
                U = (U + Vector((0, 0, upward))).normalized() if upward else U
                if U.z < -.35:
                    U.z = -.35; U.normalize()
                ref = Vector((0, 0, 1)) if abs(U.z) < .9 else Vector((1, 0, 0))
                N = (ref - U * ref.dot(U)).normalized()
                # planes turned apart: the group shows from every side
                N = Matrix.Rotation(math.radians(k * 180 / count + rng.uniform(-18, 18) - 60), 3, U) @ N
                if N.z < 0:
                    N = -N
                L = size * rng.uniform(.88, 1.1); v = rng.choice(of["fan"] or of["hang"]); mir = rng.random() < .5
                bend, cup, ph = BEND * rng.uniform(.6, 1.2), CUP * rng.uniform(.6, 1.3), rng.uniform(0, 6.28)
                drawn += 1; L *= grow
                side = p - stem.at(min(stem.top, max(0, p.z)))
                az = gi * 2.39996 if leader else math.atan2(side.y, side.x)
                turn, el = rng.uniform(-.9, .9), rng.uniform(-.1, .45)
                if gi % droop == 0 and of["arch"] and not (curtain and leader) and (k == count - 1 or (leader and k == count - 2)):
                    az += k * 2.2 if leader else turn * .8
                    U, N = Vector((0, 0, 1)), Vector((math.sin(az), -math.cos(az), 0))  # U x N is the way out
                    v, mir, bend = rng.choice(of["arch"]), False, .25
                    L *= rng.uniform(.8, 1.15)
                elif curtain or (gi % droop == 0 and k == count - 2 and of["hang"] and not leader):
                    az = base + k * 2 * math.pi / (count if leader else count - 1) + turn * .3 if curtain else az + turn
                    U = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
                    N = Vector((-math.cos(az) * math.sin(el), -math.sin(az) * math.sin(el), math.cos(el)))
                    v = rng.choice(of["hang"]); bend = HANG_BEND * rng.uniform(.9, 1.15); cup = HANG_CUP * rng.uniform(.6, 1.3)
                    L *= 1.05
                X = U.cross(N).normalized()
                if drawn % keep:
                    continue
                (ox, oy), (pts, quads), made = ORIGIN[kinds[v]], cards[n][v], {}
                for key, q in pts.items():
                    x, y = (q.x - ox) * (-1 if mir else 1), q.y - oy; th = bend * y
                    f, drop = math.sin(th) / bend, (1 - math.cos(th)) / bend  # along a circle that falls away from N
                    if over < 1 and kinds[v] == "hang":
                        b, y1 = bend / over, min(y, over)
                        f, drop = math.sin(b * y1) / b + (y - y1) * math.cos(bend), (1 - math.cos(b * y1)) / b + (y - y1) * math.sin(bend)
                    off = -drop - cup * x * x + RIPPLE * (math.sin(x * 9 + ph) + math.sin(y * 8 + ph * 1.7)) * min(1, abs(y) * 3)
                    made[key] = X * x + U * f + N * off
                # a curtain opens around the trunk, so that its branches show
                low = lowest + max(0, 2.6 - side.to_2d().length) * 1.3 if curtain else lowest
                low = min(low, p.z - .8) if curtain else low
                L = min(L, (p.z - low) / max(1e-3, -min(v.z for v in made.values())))
                # the bigger cards of LOD 2 must not make the tree taller
                if grow > 1:
                    L = min(L, max(.5, (max(self.crown_top, stem.top + CROWN_OVER + .3) - p.z) / max(1e-3, max(v.z for v in made.values()))))
                assert L > .3, f"a card at {p.z:.1f} m has no room to hang"
                for key, rel in made.items():
                    co = p + rel * L
                    made[key] = bm.verts.new(co); normals.append(((co - gc) / size + out * .8).normalized())
                faces = [bm.faces.new([made[c] for c in q]) for q in quads]
                for f, q in zip(faces, quads):
                    for lp, c in zip(f.loops, q):
                        lp[uv].uv = ((v % 2 + pts[c].x) / 2, (1 - v // 2 + pts[c].y) / 2)
                        lp[wind].uv = (phase, min(1, max(0, lp.vert.co.z / (self.top + CROWN_OVER))))
                    f.normal_update(); f.smooth = True
                if sum(f.normal.dot(f.calc_center_median() - mid) for f in faces) < 0:
                    for f in faces:
                        f.normal_flip()
        if grow == 1:
            self.crown_top = max(v.co.z for v in bm.verts)
        me = BT.mesh_from_bm("Crown", bm); me.normals_split_custom_set_from_vertices(normals)
        me.materials.append(mat)
        return bpy.data.objects.new("Crown", me)

    def build_lods(self, name, mat, coll, extras, count=3):
        """The first count of [<name>_LOD0..LOD2], one mesh each, inside their triangle limits. extras(): more objects for LOD 0 and 1."""
        bark, cards, out = self.build_bark(), outlines(self.tree["atlas"]) if mat else None, []
        for i, (n, keep, grow, limit) in enumerate(LODS[:count]):
            if i == 2:
                keep, grow = self.tree.get("far_cards", (keep, grow))  # for crowns of few groups, where a lost card shows
            parts = ([self.build_crown(cards, n, keep, grow, mat)] if mat else []) + (extras() if i < 2 else [])
            b = self.lighter_bark(bark, limit - 10 - sum(tris(p) for p in parts), whole=i < 2)
            bpy.context.scene.collection.objects.unlink(b)  # join links it into coll
            out.append(BT.join([b] + parts, f"{name}_LOD{i}", coll))
            assert tris(out[-1]) <= limit, f"{name}_LOD{i}: {tris(out[-1])} triangles"
        bpy.data.objects.remove(bark)
        return out
