"""Builds the road and village props (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
barrier_concrete, pole_telegraph(+_leaning), street_lamp, bus_shelter, sign_cluster, sign_board_hazard, column_ad.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_road.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre, +Y is the front (the side the signs, the lamp arm and the shelter opening face), Z up.
Parts named "...-colonly" are collision (Godot makes a StaticBody3D and drops the mesh).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

YEL, YEL_D = (0, 3), (0, 4)            # sign yellow
MOSS = (3, 1)
SAND = C.KHAKI
POSTER_COLOURS = [(0, 5), (14, 0), C.RED, C.GREEN, C.WHITE, (2, 2)]

CONC = {C.CONCRETE: "tex_concrete", C.CONCRETE_D: "tex_concrete", C.CONCRETE_L: "tex_concrete"}
TIMB = {C.WOOD: "tex_wood", C.WOOD_D: "tex_wood", C.WOOD_L: "tex_wood"}
SKIN_OF = {
    "barrier_concrete": CONC,
    "pole_telegraph": {C.TIMBER: "tex_pole", C.TIMBER_D: "tex_pole", C.TIMBER_L: "tex_pole"},
    "street_lamp": {C.GREEN: "tex_paint_green"},
    "bus_shelter": {C.GREEN: "tex_paint_pale", **TIMB},
    "sign_cluster": {},
    "sign_board_hazard": {C.WOOD: "tex_wood_grey", C.WOOD_D: "tex_wood_grey", C.WOOD_L: "tex_wood_grey"},
    "column_ad": {C.CANVAS: "tex_poster", C.CONCRETE_L: "tex_stone"},
}
SKIN_OF["pole_telegraph_leaning"] = SKIN_OF["pole_telegraph"]


# ---------------------------------------------------------------- shapes

def solid(name, c, size, color, rot=(0, 0, 0), jit=0.0, seed=0, taper=1.0):
    """A box with its corners nudged: centre c, size (x, y, z), Euler rot in degrees, the top ring scaled by `taper`."""
    rnd = random.Random(seed)
    hx, hy, hz = (s / 2 for s in size)
    m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
    rings = []
    for z, k in ((-hz, 1.0), (hz, taper)):
        ring = []
        for qx, qy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = Vector((qx * hx * k, qy * hy * k, z))
            if jit:
                p += Vector((rnd.uniform(-jit, jit), rnd.uniform(-jit, jit), rnd.uniform(-jit, jit)))
            ring.append(m @ p + Vector(c))
        rings.append(ring)
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def lathe(name, prof, sides, color, c=(0, 0, 0)):
    """A solid of revolution round a vertical axis through c: prof is [(radius, height)] from the bottom up."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    bm = bmesh.new()
    skin(bm, [[Vector((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + z)) for a in ang] for r, z in prof])
    return obj(name, bm, color)


def tube_path(name, pts, r, color, sides=4):
    """A round bar through the points (pipes, wires, the arm of a lamp)."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u)
        rings.append([p + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * (k + .5) / sides for k in range(sides))])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def plate(name, pts, n, t, color, back=0.0):
    """A thin flat slab: the outline pts (3D, one plane) pushed along the normal n by t (starting `back` behind the plane)."""
    n = Vector(n).normalized()
    bm = bmesh.new()
    skin(bm, [[Vector(p) - n * back for p in pts], [Vector(p) + n * t for p in pts]])
    return obj(name, bm, color)


def wedge_x(name, x, t, y0, y1, zb, zt0, zt1, color):
    """A wall board along Y whose top edge follows the roof: bottom zb, top zt0 at y0 and zt1 at y1, thickness t about x."""
    ring = lambda y, zt: [Vector((x - t / 2, y, zb)), Vector((x + t / 2, y, zb)), Vector((x + t / 2, y, zt)), Vector((x - t / 2, y, zt))]
    bm = bmesh.new()
    skin(bm, [ring(y0, zt0), ring(y1, zt1)])
    return obj(name, bm, color)


def wobble_pole(name, r0, r1, h, sides, color, seed=0, wob=.012):
    """A tapering round pole with a slight crook, base at the origin."""
    rnd = random.Random(seed)
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    rings = []
    for k in range(5):
        t = k / 4
        r = r0 + (r1 - r0) * t
        cx, cy = (rnd.uniform(-wob, wob), rnd.uniform(-wob, wob)) if 0 < k < 4 else (0, 0)
        rings.append([Vector((cx + math.cos(a) * r, cy + math.sin(a) * r, h * t)) for a in ang])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


# ---------------------------------------------------------------- the props

def barrier_concrete():
    """Precast barrier 2.0 long (X), 0.6 wide at the foot and 0.19 at the top, 0.79 tall: a flared foot, a straight taper,
    two fork-lift gaps under it, two lifting loops, a rebar stub and a faded red and white stripe band on both faces."""
    hp = [(.30, 0.0), (.30, .13), (.17, .29), (.115, .76), (.095, .79)]
    cut = [(.30, .08)] + hp[1:]

    def ring(x, k):
        return [Vector((x, y * k, z)) for y, z in cut] + [Vector((x, -y * k, z)) for y, z in reversed(cut)]

    bm = bmesh.new()
    skin(bm, [ring(-1.0, .93), ring(-.975, 1.0), ring(.975, 1.0), ring(1.0, .93)])
    parts = [obj("body", bm, C.CONCRETE)]
    for i, (x0, x1) in enumerate(((-1.0, -.515), (-.245, .245), (.515, 1.0))):                    # the base between the gaps
        parts.append(C.block(f"foot{i}", ((x0 + x1) / 2, 0, .04), (x1 - x0, .6 - (.04 if i != 1 else 0), .08), C.CONCRETE_D))
    for i, x in enumerate((-.75, .75)):                                                           # lifting loops
        parts.append(tube_path(f"loop{i}", [(x - .1, 0, .74), (x - .1, 0, .86), (x - .05, 0, .94), (x + .05, 0, .94), (x + .1, 0, .86), (x + .1, 0, .74)],
                               .02, C.RUST_D, 5))
    parts.append(tube_path("rebar", [(-.9, -.28, .16), (-.9, -.4, .11), (-.9, -.52, .03)], .018, C.RUST, 5))   # a bent stub at the foot
    parts.append(C.block("chip_a", (.93, .28, .09), (.16, .06, .14), C.CONCRETE_L))                                # chipped, paler corners
    parts.append(C.block("chip_b", (-.94, -.12, .7), (.12, .06, .1), C.CONCRETE_L))

    def p(s, x, z):
        return (x, s * (.17 - .117 * (z - .29)), z)

    for s in (1, -1):                                                                             # the stripe band, both faces
        n = (0, s, .117)
        parts.append(plate(f"band{s}", [p(s, -.96, .36), p(s, .96, .36), p(s, .96, .52), p(s, -.96, .52)], n, .007, C.WHITE, back=.004))
        for k in range(6):
            xa = -.86 + k * .3
            parts.append(plate(f"stripe{s}_{k}", [p(s, xa, .36), p(s, xa + .15, .36), p(s, xa + .25, .52), p(s, xa + .10, .52)], n, .012, C.RED, back=.004))
    return C.join_all("barrier_concrete", parts)


def telegraph(lean):
    """Telegraph pole 7.0 m: a tapering dark timber pole, a double cross-arm at the top (one each side of the pole)
    with four white insulators on each arm, V braces, climbing spikes, an iron band and strap; the leaning one is tipped
    12 degrees with wires trailing from the insulators and the strap hanging."""
    th = math.radians(12.0) if lean else 0.0
    tilt = lambda p: Vector((p[0], p[1] * math.cos(th) - p[2] * math.sin(th), p[1] * math.sin(th) + p[2] * math.cos(th)))
    parts = [wobble_pole("shaft", .125, .09, 7.0, 8, C.TIMBER_D, seed=4)]
    arm_z = 6.33
    for s in (-1, 1):
        y = s * .15
        parts.append(C.block(f"arm{s}", (0, y, arm_z), (1.4, .08, .1), C.TIMBER))
        parts.append(C.block(f"arm_cap{s}", (0, y, arm_z + .06), (.14, .1, .03), C.METAL_D))                 # the saddle over the pole
        for sx in (-1, 1):
            parts.append(C.beam(f"brace{s}{sx}", (sx * .02, y, 5.92), (sx * .46, y, arm_z - .05), .05, .035, C.METAL_D, up=(0, 1, 0)))
        for k, x in enumerate((-.58, -.3, .3, .58)):
            parts.append(lathe(f"ins{s}_{k}", [(.034, 0), (.06, .05), (.032, .11)], 6, C.WHITE_L, c=(x, y, arm_z + .05)))
    parts.append(C.block("bolt_through", (0, 0, arm_z), (.04, .34, .04), C.METAL_D))
    parts.append(C.drum("band", (0, 0, 5.0), (0, 0, 5.07), .145, C.RUST_D, 8))
    for k in range(6):                                                                                  # climbing spikes, alternate sides
        sx = 1 if k % 2 else -1
        z = 2.0 + k * .6
        parts.append(C.beam(f"step{k}", (sx * .1, 0, z), (sx * .25, 0, z + .09), .035, .035, C.METAL_D, up=(0, 1, 0)))
    parts.append(C.block("tag", (0, .115, 2.7), (.1, .02, .17), C.STEEL_L))
    if not lean:
        parts.append(C.beam("guy", (0, .14, 5.0), (0, .62, 6.05), .05, .03, C.METAL_D, up=(1, 0, 0)))
    for p in parts:                                                                                     # tip the whole pole
        p.rotation_euler = (th, 0, 0)
    extra = []
    stub = lambda x, s: tube_path(f"stub{x}{s}", [tilt((x, s * .15, arm_z + .1)), tilt((x + (.08 if x > 0 else -.08), s * .17, arm_z - .08)),
                                                  tilt((x + (.12 if x > 0 else -.12), s * .2, arm_z - .3))], .012, C.METAL, 3)
    if not lean:
        extra += [stub(-.58, 1), stub(.58, 1), stub(-.58, -1), stub(.58, -1)]
    else:
        extra.append(C.cone("mound", (0, 0, -.02), .1, .42, SAND, 7))
        ins = {(x, sy): tilt((x, sy * .15, arm_z + .11)) for x in (-.58, -.3, .3, .58) for sy in (-1, 1)}
        for k, (ka, kb, sag) in enumerate((((-.58, 1), (-.3, 1), 1.1), ((.3, 1), (.58, 1), .7), ((-.58, -1), (-.3, -1), .8), ((.3, -1), (.58, -1), 1.3))):
            pa, pb = ins[ka], ins[kb]                                                                   # loops hanging between insulators
            extra.append(tube_path(f"loop{k}", [pa + (pb - pa) * t + Vector((0, 0, -sag * 4 * t * (1 - t))) for t in (0, .12, .3, .5, .7, .88, 1)], .02, C.METAL, 4))
        for k, (key, side) in enumerate((((-.3, 1), -1), ((.3, -1), 1))):                                # two trailing to the ground
            pa = ins[key]
            gnd = Vector((pa.x + side * .45, pa.y + .15, .03))
            zs = [pa.z - d for d in (0, .3, .8, 1.5, 2.3, 3.1, 3.9)]                                   # hangs, swaying like a loose rope
            pts = [Vector((pa.x + side * (.12 + .1 * math.sin(1.7 * i + k)), pa.y + .1 * math.sin(2.3 * i + 1 + k), z)) for i, z in enumerate(zs)] + [gnd]
            pts += [gnd + Vector((math.cos(t) * .3, math.sin(t) * .22, 0)) for t in (.8, 2.2, 3.6, 5.0)]
            extra.append(tube_path(f"trail{k}", pts, .02, C.METAL, 4))
        a = tilt((0, .14, 5.0))
        extra.append(tube_path("guy_hang", [a, a + Vector((0, .22, -.5)), a + Vector((0, .3, -1.1))], .025, C.METAL_D, 4))
    ob = C.join_all("pole_telegraph_leaning" if lean else "pole_telegraph", parts + extra)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)                          # bake the tilt
    return ob


def street_lamp():
    """Village lamp 4.5 m: a cast foot flaring into a thick base with a service hatch, a slim shaft, a swan-neck arm that
    arcs over to +Y and carries a shallow cone shade with a bulb, a brace and two clamp bands."""
    g = C.GREEN
    parts = []
    pole = [(.26, 0.0), (.26, .05), (.2, .09), (.14, .2), (.118, .42), (.118, .55), (.15, .57), (.15, .62), (.12, .64), (.12, 1.33), (.15, 1.35),
            (.15, 1.4), (.1, 1.42), (.07, 4.0)]
    parts.append(lathe("pole", pole, 8, g))
    parts.append(C.block("hatch", (0, .125, .95), (.17, .035, .3), C.STEEL_D))
    parts.append(C.block("hatch_lock", (0, .145, .95), (.05, .02, .05), C.RUST))
    R = .5
    arc = [(0, R - R * math.cos(t), 4.5 - R + R * math.sin(t)) for t in [math.pi * i / 12 for i in range(13)]]
    parts.append(tube_path("arm", arc + [(0, 2 * R, 3.78)], .042, g, 6))
    parts.append(tube_path("stay", [(0, .04, 3.35), (0, .2, 3.95), (0, .45, 4.47)], .022, g, 4))
    for i, p in enumerate(((0, 0, 3.55), (0, .014, 4.12))):
        parts.append(C.drum(f"clamp{i}", (p[0], p[1], p[2]), (p[0], p[1], p[2] + .07), .075 if i == 0 else .06, C.RUST_D, 6))
    parts.append(lathe("shade", [(.42, 3.2), (.42, 3.25), (.39, 3.27), (.3, 3.35), (.2, 3.44), (.1, 3.51), (.07, 3.56), (.07, 3.78)], 10, g, c=(0, 2 * R, 0)))
    parts.append(lathe("shade_lining", [(.39, 3.195), (.39, 3.21)], 10, C.WHITE_L, c=(0, 2 * R, 0)))
    parts.append(lathe("bulb", [(.04, 3.19), (.085, 3.11), (.045, 3.04)], 8, C.WHITE_L, c=(0, 2 * R, 0)))
    return C.join_all("street_lamp", parts)


def bus_shelter():
    """Open-front timber bus stop 3.0 x 1.5: back wall and two side walls of painted planks (a window on the left, boards
    missing), a front stub with a notice board, log and square posts, a sloped moss-grown roof and a bench along the back."""
    rnd = random.Random(21)
    under = lambda y: 2.25 + .2667 * y                   # underside of the roof at depth y (low at the back, high at the open front)
    tilt = 14.93
    parts, cols = [], []
    paint = lambda: C.GREEN if rnd.random() > .2 else C.WOOD_L
    bands = [(.05, .35), (.35, .65), (.65, .95), (.95, 1.25), (1.25, 1.55), (1.55, 1.85)]
    # back wall (x), wall plane y = -.73
    for i, (z0, z1) in enumerate(bands + [(1.85, under(-.75) - .01)]):
        x0, x1 = -1.5, 1.5
        if i == 3:
            x1 = 1.0                                      # two planks gone
        if i == 5:
            x0 = -1.0
        parts.append(C.block(f"back{i}", ((x0 + x1) / 2, -.73, (z0 + z1) / 2), (x1 - x0, .04, z1 - z0 - .006), paint()))
    # left wall (back 1.0 of the depth) with a window; right wall full depth
    for s, y1 in ((-1, .25), (1, .75)):
        x = s * 1.5
        for i, (z0, z1) in enumerate(bands):
            if s == -1 and 3 <= i <= 5:                   # boards split round the window y in [-.575, -.025]
                for k, (ya, yb) in enumerate(((-.75, -.575), (-.025, y1))):
                    parts.append(C.block(f"wall{s}_{i}_{k}", (x, (ya + yb) / 2, (z0 + z1) / 2), (.04, yb - ya, z1 - z0 - .006), paint()))
            else:
                parts.append(C.block(f"wall{s}_{i}", (x, (-.75 + y1) / 2, (z0 + z1) / 2), (.04, y1 + .75, z1 - z0 - .006), paint()))
        parts.append(wedge_x(f"wall{s}_top", x, .04, -.75, y1, 1.86, under(-.75), under(y1) - .01, C.GREEN))
    for k, (cx, cz, w, h) in enumerate(((-1.5, 1.0, .6, .05), (-1.5, 1.8, .6, .05))):                  # window sill and head, jambs, mullion
        parts.append(C.block(f"win_h{k}", (cx - .02, -.3, cz), (.07, w, h), C.WOOD))
    for k, y in enumerate((-.575, -.025, -.3)):
        parts.append(C.block(f"win_v{k}", (-1.52, y, 1.4), (.07, .05, .8), C.WOOD))
    parts.append(C.block("win_bar", (-1.52, -.3, 1.4), (.06, .55, .04), C.WOOD))
    # front stub on the right, with a blank notice board
    for i, (z0, z1) in enumerate(bands + [(1.85, 2.15), (2.15, under(.7) - .01)]):
        parts.append(C.block(f"stub{i}", (-1.15, .7, (z0 + z1) / 2), (.7, .04, z1 - z0 - .006), paint()))
    parts.append(C.block("notice", (-1.15, .73, 1.35), (.5, .03, .62), C.WOOD_L))
    parts.append(C.block("notice_pin", (-1.15, .755, 1.62), (.06, .01, .06), C.RUST_D))
    # posts and beams
    parts.append(C.drum("post_log", (1.45, .7, 0), (1.45, .7, under(.7)), .09, C.WOOD_D, 8))
    for name, x, y, top in (("post_mid", -.8, .7, under(.7)), ("post_fr", -1.47, .7, under(.7)), ("post_bl", -1.46, -.71, under(-.71)),
                            ("post_br", 1.47, -.71, under(-.71)), ("post_lf", -1.46, .25, under(.25))):
        parts.append(C.block(name, (x, y, top / 2), (.1, .1, top), C.WOOD_D))
    parts.append(C.block("fascia", (0, .82, under(.82) - .05), (3.0, .07, .13), C.WOOD))
    parts.append(C.beam("knee", (1.43, .7, 1.7), (.92, .7, under(.7) - .04), .09, .05, C.WOOD_D, up=(0, 1, 0)))
    for k, x in enumerate((-1.2, -.4, .4, 1.2)):
        parts.append(C.beam(f"rafter{k}", (x, -.75, under(-.75) - .04), (x, .85, under(.85) - .04), .07, .09, C.WOOD_D, up=(1, 0, 0)))
    # roof: a thick sloped slab with moss
    ctop = lambda y: under(y) + .1242                    # top surface of the roof slab
    parts.append(solid("roof", (0, .05, under(.05) + .062), (3.3, 2.0, .12), C.STEEL_D, rot=(tilt, 0, 0), jit=.01, seed=3))
    for k, (x, y, w, d) in enumerate(((-1.0, -.35, .8, .6), (.9, .45, .6, .5), (.1, -.7, .7, .4))):
        parts.append(solid(f"moss{k}", (x, y, ctop(y) + .004), (w, d, .03), (3, 2), rot=(tilt, 0, rnd.uniform(-8, 8)), jit=.03, seed=30 + k))
    # bench along the back wall
    parts.append(C.block("seat", (-.35, -.5, .46), (1.8, .38, .05), C.WOOD))
    parts.append(C.block("back_rest", (-.35, -.69, .84), (1.8, .04, .17), C.WOOD_L))
    for x in (-1.15, .45):
        parts.append(C.block(f"bench_leg{x}", (x, -.5, .22), (.06, .34, .44), C.WOOD_D))
        parts.append(C.block(f"bench_back{x}", (x, -.69, .64), (.06, .05, .4), C.WOOD_D))
    ob = C.join_all("bus_shelter", parts)
    for name, c, size in (("back", (0, -.73, 1.02), (3.0, .1, 2.05)), ("left", (-1.5, -.25, 1.1), (.1, 1.0, 2.2)),
                          ("right", (1.5, 0, 1.15), (.1, 1.5, 2.3)), ("stub", (-1.15, .7, 1.1), (.7, .1, 2.2))):
        C.block_col(name, c, size)
    return ob


def sign_cluster():
    """Signpost 3.2 m: a galvanised round pole on a foot flange with a cap, carrying (top to bottom) a warning triangle,
    a round sign, an arrow-shaped direction sign pointing to -X and a small plate, each strapped on with two clamps; every
    sign has a bare galvanised back; lettering is placeholder bars."""
    parts = [C.drum("pole", (0, 0, 0), (0, 0, 3.2), .055, C.STEEL_L, 8), C.drum("flange", (0, 0, 0), (0, 0, .06), .11, C.RUST_D, 8),
             C.drum("flange_collar", (0, 0, .06), (0, 0, .1), .075, C.STEEL, 8), C.drum("cap", (0, 0, 3.2), (0, 0, 3.26), .068, C.STEEL, 8)]
    y0 = .064                                    # the back of every sign
    bar = lambda name, c, w, h: C.block(name, (c[0], y0 + .028, c[1]), (w, .008, h), C.METAL)
    strap = lambda name, z: C.block(name, (0, .045, z), (.12, .05, .035), C.STEEL)

    def tri(name, zc, w, h, y, t, color):
        pts = [(-w / 2, zc - h / 3), (w / 2, zc - h / 3), (0, zc + 2 * h / 3)]
        return plate(name, [(x, y, z) for x, z in pts], (0, 1, 0), t, color)

    parts += [tri("tri_back", 2.7, .82, .72, y0, .004, C.STEEL_L), tri("tri_red", 2.7, .82, .72, y0 + .004, .014, C.RED),
              tri("tri_white", 2.7, .5, .44, y0 + .018, .006, C.WHITE),
              bar("tri_bar_a", (0, 2.72), .22, .05), bar("tri_bar_b", (0, 2.62), .15, .04), strap("tri_s1", 2.56), strap("tri_s2", 2.92)]
    parts += [C.drum("rnd_back", (0, y0, 2.0), (0, y0 + .004, 2.0), .31, C.STEEL_L, 12), C.drum("rnd_red", (0, y0 + .004, 2.0), (0, y0 + .018, 2.0), .31, C.RED, 12),
              C.drum("rnd_white", (0, y0 + .018, 2.0), (0, y0 + .024, 2.0), .235, C.WHITE, 12),
              bar("rnd_bar_a", (0, 2.04), .28, .05), bar("rnd_bar_b", (0, 1.94), .2, .045), strap("rnd_s1", 1.78), strap("rnd_s2", 2.22)]
    arrow = [(-.02, 1.57), (-.77, 1.57), (-1.0, 1.45), (-.77, 1.33), (-.02, 1.33)]
    parts += [plate("arrow_back", [(x, y0, z) for x, z in arrow], (0, 1, 0), .004, C.STEEL_L),
              plate("arrow", [(x, y0 + .004, z) for x, z in arrow], (0, 1, 0), .014, YEL),
              C.block("arrow_bar_a", (-.45, y0 + .022, 1.5), (.55, .008, .05), C.METAL), C.block("arrow_bar_b", (-.4, y0 + .022, 1.4), (.42, .008, .045), C.METAL),
              strap("arrow_s1", 1.5), strap("arrow_s2", 1.36)]
    parts += [C.block("plate_back", (0, y0 + .002, 1.12), (.5, .004, .24), C.STEEL_L), C.block("plate", (0, y0 + .011, 1.12), (.5, .014, .24), C.WHITE),
              bar("plate_bar_a", (0, 1.15), .34, .04), bar("plate_bar_b", (0, 1.07), .26, .035), strap("plate_s1", 1.12)]
    return C.join_all("sign_cluster", parts)


def sign_board_hazard():
    """Quarantine board 2.0 x 1.2 m, bottom edge 1.0 m up, on two square posts: five weathered planks with a cream painted
    face and a red frame, a red triangle sign top left, placeholder text bars; cleats and bolts behind, algae at the post feet."""
    parts = []
    for sx in (-1, 1):
        parts.append(C.block(f"post{sx}", (sx * .71, 0, 1.165), (.12, .12, 2.33), C.WOOD_D))
        parts.append(C.block(f"algae{sx}", (sx * .71, 0, .15), (.126, .126, .3), (3, 2)))
        parts.append(C.block(f"cap{sx}", (sx * .71, 0, 2.34), (.14, .14, .03), C.WOOD))
    for k, z in enumerate((1.33, 2.07)):
        parts.append(C.block(f"cleat{k}", (0, .075, z), (1.52, .04, .1), C.WOOD_D))
    for i in range(5):
        z = 1.12 + i * .24
        parts.append(C.block(f"plank{i}", (0, .115, z), (2.0, .04, .235), C.WOOD_L))                     # the timber
        parts.append(C.block(f"paint{i}", (0, .1375, z), (1.99, .005, .225), C.WHITE_L if i != 2 else C.WHITE))  # the cream paint on the face
    for z in (1.04, 2.16):                                                                              # red frame
        parts.append(C.block(f"frame_h{z}", (0, .143, z), (1.92, .006, .06), C.RED))
    for sx in (-1, 1):
        parts.append(C.block(f"frame_v{sx}", (sx * .95, .143, 1.6), (.07, .006, 1.14), C.RED))
    parts.append(plate("tri_red", [(x, .146, z) for x, z in [(-.55, 1.78), (-.15, 1.78), (-.35, 2.09)]], (0, 1, 0), .008, C.RED))
    parts.append(plate("tri_white", [(x, .154, z) for x, z in [(-.46, 1.82), (-.24, 1.82), (-.35, 2.0)]], (0, 1, 0), .004, C.WHITE_L))
    for k, (cx, z, w) in enumerate(((.25, 2.07, .8), (.55, 1.95, .4), (-.3, 1.62, 1.1), (.2, 1.62, .6), (-.35, 1.44, .9), (.1, 1.44, .55), (.45, 1.28, .5))):
        parts.append(C.block(f"bar{k}", (cx, .15, z), (w, .006, .055 if k < 2 else .035), C.METAL))
    for sx in (-1, 1):
        for z in (1.33, 2.07):
            parts.append(C.drum(f"bolt{sx}{z}", (sx * .71, .135, z), (sx * .71, .15, z), .022, C.RUST_D, 6))
    return C.join_all("sign_board_hazard", parts)


def column_ad():
    """Advertising column 3.4 m, 1.2 m across: a stone plinth, a 16-sided drum wrapped in torn posters (a texture plus a
    few raised, curling patches), a grey-green domed cap with a lip and a finial, a steel door with a lock plate at the back."""
    rnd = random.Random(9)
    parts = [lathe("plinth", [(.66, 0), (.66, .38), (.64, .4), (.6, .4)], 12, C.CONCRETE_L),
             C.drum("drum", (0, 0, .4), (0, 0, 2.55), .6, C.CANVAS, 16),
             lathe("cap", [(.72, 2.55), (.72, 2.64), (.62, 2.7), (.58, 2.78), (.5, 2.9), (.34, 3.02), (.18, 3.08), (.12, 3.1)], 12, (1, 2)),
             lathe("finial", [(.05, 3.1), (.05, 3.16), (.1, 3.2), (.1, 3.26), (.04, 3.3), (.012, 3.42)], 8, C.STEEL_D)]
    parts.append(C.drum("cap_ring", (0, 0, 2.55), (0, 0, 2.58), .735, (1, 0), 12))
    for k in range(8):                                                                                  # raised, torn poster patches
        a0 = rnd.uniform(-60, 170)                                                                       # keep clear of the door at -Y
        w = rnd.uniform(34, 64)
        z0 = rnd.uniform(.55, 1.5)
        h = rnd.uniform(.4, .7)
        angs = [a0, a0 + w / 2, a0 + w]
        bot = [(math.radians(a), z0 + rnd.uniform(0, .06)) for a in angs]
        top = [(math.radians(a), z0 + h + rnd.uniform(-.1, .06)) for a in reversed(angs)]
        mk = lambda r: [Vector((r * math.cos(a), r * math.sin(a), z)) for a, z in bot + top]
        bm = bmesh.new()
        skin(bm, [mk(.598), mk(.616)])
        parts.append(obj(f"poster{k}", bm, POSTER_COLOURS[k % len(POSTER_COLOURS)]))
    parts.append(C.block("door", (0, -.6, 1.06), (.56, .14, 1.2), C.STEEL))
    parts.append(C.block("door_frame", (0, -.585, 1.06), (.64, .12, 1.28), C.METAL_D))
    parts.append(C.block("lock_plate", (-.18, -.665, 1.05), (.06, .02, .14), C.STEEL_L))
    parts.append(C.block("handle", (-.18, -.69, 1.05), (.03, .04, .09), C.METAL))
    return C.join_all("column_ad", parts)


MODELS = {
    "barrier_concrete": barrier_concrete, "pole_telegraph": lambda: telegraph(False), "pole_telegraph_leaning": lambda: telegraph(True),
    "street_lamp": street_lamp, "bus_shelter": bus_shelter, "sign_cluster": sign_cluster,
    "sign_board_hazard": sign_board_hazard, "column_ad": column_ad,
}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=(-1.0, -1.3, .7))
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", (-1.0, -1.3, .7)), ("hero2", (1.0, 1.3, .7))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
