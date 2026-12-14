"""Builds the ten steel oil drums of catalog 5 (docs/art/prop-reference-prompts.md) from the designer's sheet:
drum_red, drum_blue, drum_green, drum_grey (galvanised), drum_yellow (black stripe), drum_black, drum_red_tipped,
drum_blue_tipped (on their side), drum_green_open (lid missing, ragged rim) and drum_grey_crushed.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_drums.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, 0.6 across and 0.9 tall. Upright drums stand on z = 0, the footprint centred on x and y; the tipped ones lie along X
(the bung end at +X) with their lowest point (the rolling rings) on z = 0. Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# new skins: low-contrast, name prefix tex_dr_ (u runs along the longest face edge, so a few cells along u and many along v
# draw the rust as thin streaks running down the drum)
T.SKINS["tex_dr_red"] = ((176, 76, 62), (
    ((192, 90, 74), 0.30, 3, 3, 0.20), ((146, 62, 52), 0.20, 4, 4, -0.20), ((170, 108, 72), 0.06, 14, 3, -0.40),
    ((160, 116, 88), 0.03, 6, 6, -0.45)))
T.SKINS["tex_dr_blue"] = ((86, 124, 166), (
    ((102, 140, 182), 0.30, 3, 3, 0.20), ((68, 104, 146), 0.20, 4, 4, -0.20), ((150, 120, 90), 0.04, 14, 3, -0.35),
    ((160, 172, 182), 0.03, 4, 14, -0.30)))
T.SKINS["tex_dr_green"] = ((88, 104, 68), (
    ((102, 118, 80), 0.30, 3, 3, 0.20), ((68, 82, 52), 0.20, 4, 4, -0.20), ((130, 94, 62), 0.06, 14, 3, -0.40),
    ((142, 112, 86), 0.02, 6, 6, -0.45)))
T.SKINS["tex_dr_galvanised"] = ((168, 172, 170), (
    ((186, 190, 188), 0.30, 3, 3, 0.20), ((142, 146, 144), 0.20, 4, 4, -0.20), ((146, 104, 74), 0.07, 14, 3, -0.45),
    ((122, 86, 62), 0.02, 16, 4, -0.55)))
T.SKINS["tex_dr_yellow"] = ((224, 188, 66), (
    ((238, 206, 88), 0.30, 3, 3, 0.20), ((196, 160, 54), 0.20, 4, 4, -0.20), ((168, 112, 58), 0.04, 14, 3, -0.40)))
T.SKINS["tex_dr_black"] = ((46, 46, 45), (
    ((60, 60, 58), 0.30, 3, 3, 0.20), ((30, 30, 30), 0.22, 4, 4, -0.20), ((74, 60, 48), 0.06, 14, 3, -0.30)))

SKY_D = (0, 1)                                                      # dark olive inside the open drum
BUNG, VENT = C.STEEL_D, C.STEEL                                     # untextured steel

N_PLAIN, N_CRUSH = 16, 14

# profile of the upright drum, (radius, height) from the bottom up: bottom chime, three body sections split by two triangular
# rolling rings, a top chime, the rim and the lid sunk a hair
UP = [(.28, 0), (.30, .022), (.29, .29), (.308, .315), (.29, .34), (.29, .585), (.308, .61), (.29, .635), (.29, .85),
      (.30, .9), (.265, .875)]
# the open drum: the lid is gone, the wall runs down inside to a dark floor
OPEN = UP[:10] + [(.284, .9), (.282, .62)]
# the crushed drum gets one more row in each upper body section for the dents
CRUSH = UP[:5] + [(.29, .46)] + UP[5:8] + [(.29, .75)] + UP[8:]

# id: cell, skin, profile, sides, dents [(angle, height, depth)], seed, stripe, tipped
DRUMS = {
    "drum_red": dict(cell=C.RED, skin="tex_dr_red", dents=[(.6, .5, .05), (3.9, .78, .035)], seed=1),
    "drum_blue": dict(cell=(1, 0), skin="tex_dr_blue", dents=[(2.4, .45, .06), (5.3, .2, .03), (4.2, .74, .035)], seed=2),
    "drum_green": dict(cell=C.GREEN, skin="tex_dr_green", dents=[(4.6, .7, .055), (1.2, .22, .03)], seed=3),
    "drum_grey": dict(cell=C.STEEL_L, skin="tex_dr_galvanised", dents=[(1.9, .55, .05), (5.6, .35, .03)], seed=4),
    "drum_yellow": dict(cell=(0, 3), skin="tex_dr_yellow", dents=[(3.2, .25, .05), (0.3, .72, .04)], seed=5, stripe=True),
    "drum_black": dict(cell=C.RUBBER, skin="tex_dr_black", dents=[(5.0, .52, .045), (2.2, .78, .035)], seed=6),
    "drum_red_tipped": dict(cell=C.RED, skin="tex_dr_red", dents=[(2.0, .5, .06), (5.0, .25, .035)], seed=7, tipped=True),
    "drum_blue_tipped": dict(cell=(1, 0), skin="tex_dr_blue", dents=[(4.4, .62, .055), (.9, .3, .04)], seed=8, tipped=True),
    "drum_green_open": dict(cell=C.GREEN, skin="tex_dr_green", dents=[(.8, .4, .05)], seed=9, kind="open"),
    "drum_grey_crushed": dict(cell=C.STEEL_L, skin="tex_dr_galvanised", dents=[], seed=10, kind="crush"),
}
SKIN_OF = {k: {d["cell"]: d["skin"]} for k, d in DRUMS.items()}


# ---------------------------------------------------------------- helpers

def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def paint(ob, pick):
    """Re-colours faces: pick(face) returns a palette cell or None."""
    uv = ob.data.uv_layers["UVMap"].data
    for f in ob.data.polygons:
        c = pick(f)
        if c:
            u, v = (c[0] * 16 + 8) / 256, 1 - (c[1] * 16 + 8) / 256
            for i in f.loop_indices:
                uv[i].uv = (u, v)


def angdiff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def lobe(a, a0, w):
    return math.exp(-(angdiff(a, a0) / w) ** 2)


def band(z, zc, w):
    return math.exp(-((z - zc) / w) ** 2)


def recentre(ob):
    """Footprint centred on x and y, lowest point on z = 0."""
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.data.update()


def wrap_uv(ob, shift):
    """Textured faces get UVs wrapped round the axis (u twice round, v up), the caps planar, so the skin runs on across faces."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if f.material_index == 0:
            continue
        pts = [mesh.vertices[mesh.loops[i].vertex_index].co for i in f.loop_indices]
        a0 = None
        for i, p in zip(f.loop_indices, pts):
            if abs(f.normal.z) > .9:
                uv[i].uv = (p.x * 1.1 + shift, p.y * 1.1)
                continue
            a = math.atan2(p.y, p.x)
            a0 = a if a0 is None else a0
            while a - a0 > math.pi:
                a -= 2 * math.pi
            while a - a0 < -math.pi:
                a += 2 * math.pi
            uv[i].uv = (a / math.pi + shift, p.z * 1.1)


# ---------------------------------------------------------------- the drum

def drum(short):
    d = DRUMS[short]
    kind = d.get("kind", "plain")
    n = N_CRUSH if kind == "crush" else N_PLAIN
    rnd = random.Random(d["seed"])
    prof = {"plain": UP, "open": OPEN, "crush": CRUSH}[kind]
    angs = [2 * math.pi * (i + .5) / n for i in range(n)]
    jit = [[rnd.uniform(-1, 1) for _ in angs] for _ in prof]
    rim_dz = [0, .012, -.02, -.03, -.028, .008, .02, 0, -.015, -.025, .01, .015, -.01, .012, .02, -.012]   # the ragged open rim
    rim_dr = [0, .012, -.008, .014, .01, -.01, .006, .012, -.006, .01, 0, -.012, .008, 0, .01, -.006]

    def point(k, i):
        r, z = prof[k]
        a = angs[i]
        dx = dy = dz = 0.0
        s = 1 + .006 * jit[k][i]
        for a0, zc, depth in d["dents"]:                                                        # shallow dents in the sheet
            s -= depth * lobe(a, a0, .55) * band(z, zc, .13)
        if kind == "crush":
            s += .05 * jit[k][i] - .07 * band(z, .5, .22)
            s -= .28 * band(z, .52, .2) * lobe(a, .5, .9) + .2 * band(z, .74, .12) * lobe(a, 3.6, .8)
            s -= .12 * band(z, .25, .15) * lobe(a, 2.2, .7) + .07 * band(z, .9, .12) * lobe(a, 1.8, 1.0)
            s -= .08 * band(z, .62, .1) * lobe(a, 5.4, .6)
            w = min(1.0, max(0.0, (z - .55) / .35)) ** 1.5
            dz = -.06 * lobe(a, 5.0, .8) * w - .04 * lobe(a, 2.6, .6) * w                        # the top sinks on one side
            dx = .015 * w
            dy = -.01 * w
        if kind == "open" and k in (9, 10):                                                       # torn, bent rim
            i2 = i % len(rim_dz)
            dz, s = rim_dz[i2], s + rim_dr[i2]
        return Vector((math.cos(a) * r * s + dx, math.sin(a) * r * s + dy, z + dz))

    rings = [[point(k, i) for i in range(n)] for k in range(len(prof))]
    body = ring_loft("body", rings, d["cell"])
    parts = [body]
    if kind == "open":
        def inside(f):
            c, nm = f.center, f.normal
            if nm.z > .9 and abs(c.z - .62) < .02:
                return C.BLACK
            if c.z > .6 and abs(nm.z) < .6 and c.x * nm.x + c.y * nm.y < 0:
                return SKY_D
        paint(body, inside)
    if d.get("stripe"):                                                                          # the black stripe, ragged
        zig = [(.005 * math.sin(i * 2.3 + 1), .006 * math.cos(i * 1.7)) for i in range(n)]
        sr = [[Vector((math.cos(a) * .294, math.sin(a) * .294, zc + zg[j])) for a, zg in zip(angs, zig)] for j, zc in enumerate((.385, .5))]
        bm = bmesh.new()
        skin(bm, sr, caps=False)
        parts.append(obj("stripe", bm, C.BLACK))
    if kind != "open":                                                                           # bung and vent plug on the lid
        tipped = d.get("tipped")
        (bx, by), (vx, vy) = ((0, .14), (-.15, -.05)) if tipped else ((.14, .11), (-.15, -.06))
        zl = .875
        lean = lambda x, y: Vector((x, y, zl))
        if kind == "crush":
            off = Vector((.015, -.01, 0))
            parts.append(C.drum("bung", lean(bx, by) + off, lean(bx, by) + off + Vector((0, 0, .025)), .05, BUNG, 6))
            parts.append(C.drum("vent", lean(vx, vy) + off, lean(vx, vy) + off + Vector((0, 0, .015)), .026, VENT, 6))
        else:
            parts.append(C.drum("bung", lean(bx, by), lean(bx, by) + Vector((0, 0, .025)), .05, BUNG, 6))
            parts.append(C.drum("vent", lean(vx, vy), lean(vx, vy) + Vector((0, 0, .015)), .026, VENT, 6))
    return C.join_all(short, parts)


# ---------------------------------------------------------------- build

MODELS = {k: (lambda k=k: drum(k)) for k in DRUMS}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))                                         # the round wall stays smooth, the rings stay crisp
    T.apply(ob, SKIN_OF[short], WORK)
    wrap_uv(ob, DRUMS[short]["seed"] * .37)
    if DRUMS[short].get("tipped"):
        ob.data.transform(Matrix.Rotation(math.radians(90), 4, "Y"))                           # the top (+Z) now points to +X
    recentre(ob)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=(-1.0, -1.3, .7))
    os.makedirs(WORK, exist_ok=True)
    for tag, dr in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", (-1.0, -1.3, .7)), ("hero2", (1.0, 1.3, .7))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), dr, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
