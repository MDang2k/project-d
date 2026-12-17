"""Baked vertex-colour variation for the Border Strip kit buildings (zero run-time cost).

apply(obj, seed) (1) optionally cuts only LARGE exterior wall / roof / floor faces so the colour can vary inside them,
then (2) writes a float CORNER colour attribute "Col" (linear, white = no change, mean about 0.9). Godot's glTF importer
multiplies COLOR_0 into the albedo, so the skins keep their texture and just stop looking like one tile repeated.

Layers (strengths are the constants below, all seeded per building id and deterministic):
  face tint      random lightness / warm-cool shift per original face (stronger on roof sheets)
  blotches       low-frequency world-space value noise, same skin on two buildings differs
  exterior wall  splash-zone dirt at the base, a soft dark band under the eaves, vertical streak columns
  interior       grime near wall bases and corners (ray based), big soft dark patches on floors
  roof           soft blotches, darker along gutters (roof edges) and valleys
Glass-like materials, faces under the plinth and "-colonly" objects are left alone.
Run order: call apply() on the joined visual mesh right before C.finish exports.
"""
import math
import random
import zlib

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------- strengths (tune here)
TARGET_MEAN = 0.90          # area-weighted mean of the written colour (visible faces); a gain is solved per building
SHOULDER = 0.90             # values above this are compressed softly instead of clipped, so highlights keep contrast
FACE_LIGHT = 0.16           # +- lightness per face
FACE_LIGHT_ROOF = 0.22      # +- lightness per roof sheet / panel
FACE_WARM = 0.04            # +- warm/cool shift (red up / blue down)
BLOTCH_LAYERS = ((20.0, 0.22), (9.0, 0.28), (5.5, 0.26))   # (metres, +- strength) world-space value noise, on everything
BLOTCH_GAIN = 1.7           # contrast of each noise layer before its strength (1 = raw value noise)
ROOF_BAY = 0.18             # roof only: smooth 3 m tone variation (per sheet / bay), replaces per-cell jitter
PATCHES_BRIGHT = (9, 0.20)  # per building: (count, strength) of lighter, bleached patches
PATCHES_STAIN = (18, 0.34)  # per building: (count, strength) of darker, warm-stained patches
PATCH_RADIUS = (2.5, 6.0)   # metres
PATCH_FULL_DIAG = 45.0      # building diagonal (m) from which the full patch counts apply
SPLASH = 0.62               # wall multiplier at the ground ...
SPLASH_TOP = 1.6            # ... ramping to 1.0 at this height (metres)
SPLASH_FLAT = 0.4           # flat part of the splash zone
EAVE_BAND = 0.80            # wall multiplier right under the eaves ...
EAVE_REACH = 0.9            # ... fading out over this many metres
STREAK = 0.38               # streak columns: max darkening (at the eave, running down STREAK_BAND metres)
STREAK_BAND = 3.0           # metres of wall below the top edge that carry streaks (cut into columns)
STREAK_SHARE = 0.5          # share of columns that streak
GRIME = 0.26                # interior darkening in contact with a wall / floor / corner
GRIME_DIST = 0.6            # metres the grime reaches
FLOOR_PATCH = 0.22          # large soft dark patches on interior floors
ROOF_BLOTCH = 0.28          # roof blotches go down to 1 - this
ROOF_GUTTER = 0.76          # roof multiplier along gutters and valleys
SOFFIT = 0.85               # underside of eaves outside

# ---------------------------------------------------------------- subdivision
MIN_FACE_AREA = 3.0         # faces smaller than this are never cut
INSET = 0.6                 # extra cut rings so grime / gutter darkening can sit this close to the face border
# cut tiers, richest first; the first one that fits the triangle budget wins.
# step: grid spacing (m) on exterior walls / roofs / floors; step_i: same on interior walls and ceilings;
# rings: grime / gutter inset rings on floors and roofs; zcut: splash + eave rows on exterior walls, base row on interior walls;
# streak: column width (m) of the streak cuts in the top STREAK_BAND of exterior walls (0 = none)
TIERS = (dict(step=4.0, step_i=8.0, rings=True, zcut=True, streak=0.6), dict(step=4.0, step_i=12.0, rings=True, zcut=True, streak=0.6),
         dict(step=4.0, step_i=16.0, rings=True, zcut=True, streak=0.6), dict(step=5.0, step_i=16.0, rings=True, zcut=True, streak=0.9),
         dict(step=6.0, step_i=16.0, rings=True, zcut=True, streak=1.2), dict(step=6.0, step_i=16.0, rings=False, zcut=True, streak=1.2),
         dict(step=8.0, step_i=16.0, rings=False, zcut=True, streak=1.8), dict(step=8.0, step_i=16.0, rings=False, zcut=True, streak=0),
         dict(step=8.0, step_i=16.0, rings=False, zcut=False, streak=0), dict(step=12.0, step_i=24.0, rings=False, zcut=False, streak=0))
MAX_TRIS = 8000
MAX_GROWTH = 1.5            # triangles may grow by at most this factor (the 8000 cap binds first on the big halls)

SKIP_MATS = ("glass", "glaz", "emiss", "window")
(SKIP, ROOF, EXTH, FLOOR, CEIL, SOFFT, WALL_E, WALL_I, HIDDEN) = range(9)
CLASS_NAMES = ("skip", "roof", "ext-horiz", "floor", "ceiling", "soffit", "wall-ext", "wall-int", "hidden")


# ---------------------------------------------------------------- small helpers
def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _lerp(a, b, t):
    return a + (b - a) * t


def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h &= 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 0xFFFFFFFF


def vnoise(p, scale, seed):
    """Smooth value noise in 0..1, feature size about `scale` metres, world space."""
    x, y, z = p[0] / scale, p[1] / scale, p[2] / scale
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = (v * v * (3 - 2 * v) for v in (x - ix, y - iy, z - iz))
    out = 0.0
    for dz, wz in ((0, 1 - fz), (1, fz)):
        for dy, wy in ((0, 1 - fy), (1, fy)):
            for dx, wx in ((0, 1 - fx), (1, fx)):
                out += _hash(ix + dx, iy + dy, iz + dz, seed) * wx * wy * wz
    return out


def blotch(p, seed, layers=BLOTCH_LAYERS):
    """About -1..1 times the layer strengths: stretched value noise at several scales."""
    out = 0.0
    for i, (scale, amp) in enumerate(layers):
        out += amp * max(-1.0, min(1.0, (vnoise(p, scale, seed + i * 17) - 0.5) * 2 * BLOTCH_GAIN))
    return out


def _shoulder(v):
    return v if v <= SHOULDER else SHOULDER + (1 - SHOULDER) * math.tanh((v - SHOULDER) / (1 - SHOULDER))


# ---------------------------------------------------------------- classification
def _basis(n):
    t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
    return t, n.cross(t)


def _escape_fraction(tree, c, n):
    t1, t2 = _basis(n)
    dirs = [n] + [(n * 0.7 + t * s * 0.7).normalized() for t in (t1, t2) for s in (-1, 1)]
    return sum(1 for d in dirs if tree.ray_cast(c + n * 0.03, d)[0] is None) / len(dirs)


# ---------------------------------------------------------------- cutting
def _cuts(f, c, cfg, top):
    """{axis: [cut coordinates]} (+ "streak": (axis, width, zband) for exterior walls) for face f of class c under tier cfg.
    top: height of the wall's top edge (same for every row of a wall plane)."""
    area = f.calc_area()
    wall_streak = c == WALL_E and cfg["streak"] and top > 2.8
    if c not in (ROOF, FLOOR, CEIL, WALL_E, WALL_I) or (area < MIN_FACE_AREA and not (wall_streak and area >= 0.3)):
        return {}
    n = f.normal
    an = max(range(3), key=lambda a: abs(n[a]))
    lo = Vector((min(v.co[i] for v in f.verts) for i in range(3)))
    hi = Vector((max(v.co[i] for v in f.verts) for i in range(3)))
    step = cfg["step_i"] if c in (CEIL, WALL_I) else cfg["step"]
    big = area >= MIN_FACE_AREA
    zb = max(lo.z, top - STREAK_BAND)
    streak = wall_streak and an != 2 and hi.z > top - STREAK_BAND + 0.3 and hi[1 - an] - lo[1 - an] > cfg["streak"] * 1.5
    out = {}
    for ax in (a for a in range(3) if a != an):
        L = hi[ax] - lo[ax]
        cuts = []
        if big and L > step * 1.05:
            k = math.ceil(L / step)
            cuts += [lo[ax] + L * i / k for i in range(1, k)]
        if big and cfg["rings"] and c in (FLOOR, ROOF) and L > INSET * 3:
            cuts += [lo[ax] + INSET, hi[ax] - INSET]
        if ax == 2:
            if big and cfg["zcut"]:
                if c == WALL_E:
                    if lo.z < 1.0 and hi.z - SPLASH_TOP > 0.4:
                        cuts.append(SPLASH_TOP)
                    if top > 2.2:
                        cuts.append(top - 0.8)
                elif c == WALL_I and L > INSET * 3:
                    cuts.append(lo.z + INSET)
            if streak:
                cuts.append(zb)
        cuts = sorted(set(round(x, 3) for x in cuts if lo[ax] + 0.25 < x < hi[ax] - 0.25))
        keep = []
        for x in cuts:
            if not keep or x - keep[-1] > 0.3:
                keep.append(x)
        if keep:
            out[ax] = keep
    if streak:
        out["streak"] = (1 - an, cfg["streak"], zb)
    return out


def _bisect(bm, pieces, ax, x):
    no = [0, 0, 0]
    no[ax] = 1
    co = [0, 0, 0]
    co[ax] = x
    geom = list(dict.fromkeys(g for q in pieces for g in [q, *q.edges, *q.verts]))
    r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=no)
    new = [g for g in r["geom"] if isinstance(g, bmesh.types.BMFace)]
    return list(dict.fromkeys([q for q in pieces if q.is_valid] + new))


def _subdivide(bm, cls_layer, cfg):
    plans = []
    top_l = bm.faces.layers.float["ptop"]
    for f in bm.faces:
        p = _cuts(f, f[cls_layer], cfg, f[top_l])
        if p:
            plans.append((f, p))
    for f, plan in plans:
        pieces = [f]
        for ax, cuts in plan.items():
            if ax == "streak":
                continue
            for x in cuts:
                pieces = _bisect(bm, pieces, ax, x)
        if "streak" in plan:                    # columns only in the band under the eaves
            ha, w, zb = plan["streak"]
            band = [q for q in pieces if q.is_valid and min(v.co.z for v in q.verts) >= zb - 0.01]
            if band:
                lo = min(v.co[ha] for q in band for v in q.verts)
                hi = max(v.co[ha] for q in band for v in q.verts)
                k = max(1, round((hi - lo) / w))
                for i in range(1, k):
                    band = _bisect(bm, band, ha, lo + (hi - lo) * i / k)
    bm.normal_update()


def _tris(bm):
    return len(bm.calc_loop_triangles())


# ---------------------------------------------------------------- colour
def _buried(tree, p, n):
    hit = tree.ray_cast(p + n * 0.03, n)
    return hit[0] is not None and hit[1].dot(n) > 0.05      # the origin sits inside another solid


def _classify(bm, tree, skip_mat, cls_l, par_l, top_l, hgt_l, area_l, calm=False):
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        zs = [v.co.z for v in f.verts]
        f[par_l] = f.index + 1
        f[top_l], f[hgt_l], f[area_l] = max(zs), max(zs) - min(zs), f.calc_area()
        if skip_mat[f.material_index] or (n.z < -0.7 and max(zs) < 0.05):
            k = SKIP
        else:
            at = c      # calm: a long wall behind a canopy is not buried because its centre is, so sample near a free corner
            if calm and _buried(tree, c, n):
                at = next((p for p in (c.lerp(v.co, 0.9) for v in f.verts) if not _buried(tree, p, n)), c)
            if _buried(tree, at, n):
                k = HIDDEN
            else:
                esc = _escape_fraction(tree, at, n) >= 0.6
                if n.z > 0.7:
                    k = (ROOF if c.z > 1.2 else EXTH) if esc else FLOOR
                elif n.z < -0.7:
                    k = SOFFT if esc else CEIL
                elif 0.2 < n.z <= 0.7 and esc and c.z > 1.2:
                    k = ROOF
                else:
                    k = WALL_E if esc else WALL_I
        f[cls_l] = k
    planes = {}                      # exterior walls: every row of a wall plane shares the plane's top height
    for f in bm.faces:
        if f[cls_l] == WALL_E:
            key = _plane_key(f)
            planes[key] = max(planes.get(key, 0.0), f[top_l])
    for f in bm.faces:
        if f[cls_l] == WALL_E:
            f[top_l] = planes[_plane_key(f)]


def _plane_key(f):
    c, n = f.calc_center_median(), f.normal
    an = 0 if abs(n.x) > abs(n.y) else 1
    return (an, n[an] > 0, round(c[an] * 4))


def _patches(bm, cls_l, seed):
    """[(centre, radius, strength, warm)] lighter / darker patches centred on random surface corners."""
    rng = random.Random(f"{seed}:patches")
    ext = [l.vert.co.copy() for f in bm.faces if f[cls_l] in (WALL_E, ROOF) for l in f.loops]
    inn = [l.vert.co.copy() for f in bm.faces if f[cls_l] in (FLOOR, WALL_I) for l in f.loops]
    out = []
    pts = ext + inn
    diag = (Vector((max(q[i] for q in pts) for i in range(3))) - Vector((min(q[i] for q in pts) for i in range(3)))).length if pts else 0
    share = max(0.25, min(1.0, diag / PATCH_FULL_DIAG))      # small buildings get proportionally fewer patches
    for (count, strength), sign in ((PATCHES_BRIGHT, 1), (PATCHES_STAIN, -1)):
        for _ in range(max(1, round(count * share))):
            pool = ext if (ext and (rng.random() < 0.75 or not inn)) else inn
            if pool:
                out.append((rng.choice(pool), rng.uniform(*PATCH_RADIUS), sign * strength * rng.uniform(0.6, 1.0)))
    return out


def apply(obj, seed, subdivide=True, max_tris=MAX_TRIS, max_growth=MAX_GROWTH, name="Col", verbose=True, streaks=True, calm_walls=False):
    """Cuts the large faces (within the triangle budget) and writes the colour attribute `name` on the visual mesh `obj`.
    streaks=False drops the streak columns and their cuts (buildings with drip decals, see kit_decals).
    calm_walls=True drops the per-face tint and round stains on exterior walls and softens blotches and base/eave dirt: on a
    plain render they showed as hard-edged rectangles."""
    assert not obj.name.endswith("-colonly"), "never touch the collision mesh"
    seed = zlib.crc32(str(seed).encode()) & 0x7FFFFFFF
    mesh = obj.data
    # ponytail: the kit meshes sit at the origin with identity transform, so local coordinates are world coordinates
    mat_names = [m.name if m else "" for m in mesh.materials]
    skip_mat = [any(s in n.lower() for s in SKIP_MATS) for n in mat_names]

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    cls_l = bm.faces.layers.int.new("vcol_class")   # kept in the .blend for the review renders (not exported: no underscore)
    par_l = bm.faces.layers.int.new("par")
    top_l = bm.faces.layers.float.new("ptop")
    hgt_l = bm.faces.layers.float.new("phgt")
    area_l = bm.faces.layers.float.new("parea")
    _classify(bm, BVHTree.FromBMesh(bm), skip_mat, cls_l, par_l, top_l, hgt_l, area_l, calm=calm_walls)

    base_tris = _tris(bm)
    budget = min(max_tris, int(base_tris * max_growth))
    chosen = None
    if subdivide:
        for cfg in (TIERS if streaks else [dict(t, streak=0) for t in TIERS]):
            trial = bm.copy()
            _subdivide(trial, trial.faces.layers.int["vcol_class"], cfg)
            t = _tris(trial)
            trial.free()
            chosen = (cfg, t)
            if t <= budget:
                break
        else:
            if chosen[1] > max_tris:      # nothing fits: the coarsest tier is still over the hard cap
                print("KITVCOL WARNING", obj.name, "over budget", chosen)
        _subdivide(bm, cls_l, chosen[0])
    sw = chosen[0]["streak"] if chosen else 0
    bm.faces.ensure_lookup_table()

    tree = BVHTree.FromBMesh(bm)
    col_l = bm.loops.layers.float_color.new(name)
    counts = [0] * 9
    rng_cache = {}

    def face_rng(par):
        if par not in rng_cache:
            r = random.Random(f"{seed}:{par}")
            rng_cache[par] = (r.uniform(-1, 1), r.uniform(-1, 1))
        return rng_cache[par]

    roof_edge = set()
    for e in bm.edges:
        fs = e.link_faces
        if len(fs) != 2 or fs[0][cls_l] != ROOF or fs[1][cls_l] != ROOF:
            roof_edge.update(v.index for v in e.verts if any(f[cls_l] == ROOF for f in fs))
        elif fs[0].normal.dot(fs[1].normal) < 0.999:
            a, b = fs
            ca, cb = a.calc_center_median(), b.calc_center_median()
            if (cb - ca).dot(a.normal) > 1e-3:        # concave fold = valley
                roof_edge.update(v.index for v in e.verts)
    bm.verts.ensure_lookup_table()
    patches = _patches(bm, cls_l, seed)

    items = []                                   # (loop, r, g, b, class, weight) with the gain still to be solved
    for f in bm.faces:
        k = f[cls_l]
        counts[k] += 1
        n = f.normal
        area = f.calc_area()
        horiz_wall = abs(n.x) < abs(n.y)
        light_amt = FACE_LIGHT_ROOF if k == ROOF else FACE_LIGHT
        scale = 0.5 + 0.5 * _smooth(0.1, 2.0, f[area_l])
        u1, u2 = face_rng(f[par_l])
        tint = 1 + u1 * light_amt * scale
        warm = u2 * FACE_WARM * scale
        streak = 0.0
        if k == WALL_E and sw and f[top_l] > 2.8:
            hs = [(l.vert.co.x if horiz_wall else l.vert.co.y) for l in f.loops]
            if max(hs) - min(hs) <= sw * 2.1:
                col = math.floor((sum(hs) / len(hs)) / sw)
                h1, h2 = _hash(col, int(horiz_wall), 7, seed), _hash(col, int(horiz_wall), 11, seed)
                if h1 < STREAK_SHARE:
                    streak = STREAK * (0.45 + 0.55 * h2)
        calm = calm_walls and k == WALL_E
        if calm:
            tint, warm = 1.0, 0.0
        w = 0 if k in (SKIP, HIDDEN) else area / len(f.loops)
        for l in f.loops:
            p = l.vert.co
            if k == SKIP:
                l[col_l] = (1, 1, 1, 1)
                continue
            m = tint * (1 + blotch(p, seed) * (0.2 if calm else 1.0))
            stain = 0.0
            if k != HIDDEN and not calm:
                for c, r, s in patches:
                    d = (p - c).length
                    if d < r:
                        t = 1 - d / r
                        m *= 1 + s * t * t * (3 - 2 * t)
                        if s < 0:
                            stain += -s * t
            if k == WALL_E:
                m *= _lerp(0.86 if calm else SPLASH + 0.08 * blotch(p, seed + 5, ((3.0, 1.0),)), 1.0, _smooth(SPLASH_FLAT, SPLASH_TOP, p.z))
                if f[top_l] > 2.2:
                    m *= _lerp(0.93 if calm else EAVE_BAND, 1.0, _smooth(0.0, EAVE_REACH, f[top_l] - p.z))
                if streak:
                    m *= 1 - streak * (1 - _smooth(0.0, STREAK_BAND, f[top_l] - p.z))
            elif k in (FLOOR, CEIL, WALL_I):
                m *= _grime(tree, p, n)
                if k == FLOOR:
                    m *= 1 - FLOOR_PATCH * _smooth(0.55, 0.8, vnoise(p, 5.0, seed + 23))
            elif k == ROOF:
                m *= 1 + ROOF_BAY * max(-1.0, min(1.0, (vnoise(p, 3.0, seed + 41) - 0.5) * 2 * BLOTCH_GAIN))
                m *= 1 - ROOF_BLOTCH * _smooth(0.35, 0.8, vnoise(p, 6.0, seed + 31))
                if l.vert.index in roof_edge:
                    m *= ROOF_GUTTER
            elif k == SOFFT:
                m *= SOFFIT
            elif k == EXTH:
                m *= 0.9
            wk = warm + 0.05 * min(1.0, stain)          # stains lean warm (brown)
            items.append((l, m * (1 + wk), m, m * (1 - wk), k, w))

    # one gain per building so the area-weighted mean lands on TARGET_MEAN (soft shoulder keeps the highlights)
    wtot = sum(it[5] for it in items if it[4] != HIDDEN) or 1e-9
    def mean_for(gain):
        return sum(_shoulder(max(0.0, it[2] * gain)) * it[5] for it in items if it[4] != HIDDEN) / wtot
    glo, ghi = 0.2, 4.0
    for _ in range(40):
        g = (glo + ghi) / 2
        glo, ghi = (g, ghi) if mean_for(g) < TARGET_MEAN else (glo, g)
    gain = (glo + ghi) / 2
    cls_tot, cls_area = [0.0] * 9, [1e-9] * 9
    vmin, vmax = 9.0, 0.0
    vals = []
    for l, r, g_, b, k, w in items:
        rr, gg, bb = (min(1.0, _shoulder(max(0.0, v * gain))) for v in (r, g_, b))
        l[col_l] = (rr, gg, bb, 1.0)
        if k != HIDDEN:
            cls_tot[k] += gg * w
            cls_area[k] += w
            vmin, vmax = min(vmin, gg), max(vmax, gg)
            vals.append((gg, w))

    bm.to_mesh(mesh)
    bm.free()
    for nm in ("par", "ptop", "phgt", "parea"):
        if nm in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[nm])
    mesh.color_attributes.active_color = mesh.color_attributes[name]
    mesh.color_attributes.render_color_index = mesh.color_attributes.find(name)
    mesh.update()
    mean = sum(cls_tot) / max(sum(cls_area), 1e-6)
    vals.sort()
    acc, p10, p90 = 0.0, 0.0, 1.0
    for v, w in vals:
        acc += w
        if acc / wtot < 0.10:
            p10 = v
        if acc / wtot < 0.90:
            p90 = v
    if verbose:
        print("KITVCOL", obj.name, "tris", base_tris, "->", _count(mesh), "tier", next((i for i, t in enumerate(TIERS) if all(t[k] == chosen[0][k] for k in t if k != "streak")), None) if chosen else None,
              "mean %.3f min %.2f max %.2f p10 %.2f p90 %.2f gain %.2f" % (mean, vmin, vmax, p10, p90, gain), dict(zip(CLASS_NAMES, counts)))
        print("   mean by class", {CLASS_NAMES[i]: round(cls_tot[i] / cls_area[i], 2) for i in range(1, 8)})
    return mean


def _count(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _grime(tree, p, n):
    """Ray-based contact darkening: walls, floors and ceilings within GRIME_DIST of the corner."""
    occ = []
    for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
        if abs(d.dot(n)) > 0.5:
            continue
        hit = tree.ray_cast(p + n * 0.04 - d * 0.03, d, GRIME_DIST + 0.03)
        if hit[0] is not None:
            occ.append(1 - max(0.0, hit[3] - 0.03) / GRIME_DIST)
    occ.sort(reverse=True)
    o = min(1.3, sum(v * w for v, w in zip(occ, (1.0, 0.5, 0.25))))
    return 1 - GRIME * o
