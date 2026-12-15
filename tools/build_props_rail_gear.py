"""Builds the rail gear and the tunnel mouth of the Border Strip (catalog 12, docs/superpowers/specs/art/props-common-set-design.md):
rail_track, rail_track_torn, rail_buffer_stop, rail_signal, rail_handcart, tunnel_entrance.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_rail_gear.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, +Y front, origin at the floor centre, lowest point z = 0. Exception: tunnel_entrance, whose shaft goes down to
z = -2.0 (the map terrain gets a cut-out of 1.0 x 1.0 m). The track runs along X (gauge 1.435 m, rails at y = +-0.7575 centre to
centre), the buffer stop stands at +X, the signal arm and lamp face +Y, the handcar is long along X. Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402
from build_props_sandbags import bag  # noqa: E402  (also registers the tex_sb_* burlap skins)

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# new skins: low contrast, name prefix tex_rg_ (u runs along the longest face edge: few cells along u and many along v draw
# rust and grain as streaks)
T.SKINS["tex_rg_rail"] = ((112, 78, 60), (
    ((124, 86, 62), 0.30, 3, 3, 0.20), ((98, 68, 52), 0.20, 4, 4, -0.20), ((150, 98, 62), 0.05, 14, 3, -0.40),
    ((84, 74, 68), 0.03, 6, 6, -0.30)))
T.SKINS["tex_rg_timber"] = ((104, 82, 60), (
    ((118, 94, 70), 0.30, 2, 50, 0.30), ((82, 64, 48), 0.24, 3, 40, -0.40), ((126, 120, 104), 0.06, 3, 8, 0.0),
    ((60, 48, 36), 0.04, 6, 20, -0.60)))
T.SKINS["tex_rg_plank"] = ((138, 124, 96), (
    ((152, 138, 108), 0.30, 2, 60, 0.30), ((92, 80, 62), 0.22, 3, 46, -0.45), ((112, 118, 90), 0.06, 3, 5, 0.0),
    ((70, 60, 46), 0.04, 6, 20, -0.70)))
T.SKINS["tex_rg_red"] = ((140, 70, 56), (
    ((158, 82, 62), 0.30, 3, 3, 0.20), ((112, 60, 48), 0.20, 4, 4, -0.20), ((176, 150, 130), 0.04, 10, 5, -0.40),
    ((90, 60, 50), 0.04, 14, 3, -0.40)))
T.SKINS["tex_rg_grey"] = ((112, 116, 114), (
    ((124, 128, 126), 0.30, 3, 3, 0.20), ((96, 100, 98), 0.20, 4, 4, -0.20), ((130, 94, 70), 0.04, 14, 3, -0.40)))
T.SKINS["tex_rg_blue"] = ((98, 116, 128), (
    ((112, 130, 142), 0.30, 3, 3, 0.20), ((84, 98, 108), 0.20, 4, 4, -0.20), ((150, 140, 120), 0.06, 6, 10, -0.50),
    ((128, 88, 64), 0.04, 10, 6, -0.50)))
T.SKINS["tex_rg_white"] = ((206, 200, 184), (
    ((218, 212, 196), 0.30, 3, 3, 0.20), ((176, 168, 150), 0.15, 4, 6, -0.30), ((150, 110, 84), 0.04, 10, 5, -0.40)))
T.SKINS["tex_rg_earth"] = ((102, 82, 60), (
    ((114, 92, 68), 0.30, 3, 3, 0.20), ((82, 66, 48), 0.22, 4, 4, -0.20), ((128, 112, 86), 0.04, 8, 8, 0.0)))
T.SKINS["tex_rg_turf"] = ((74, 92, 46), (
    ((86, 106, 54), 0.30, 6, 6, 0.20), ((60, 76, 38), 0.20, 8, 8, -0.20), ((110, 94, 60), 0.05, 5, 5, 0.0)))
T.SKINS["tex_rg_camo"] = ((96, 108, 62), (
    ((60, 70, 40), 0.30, 3, 3, -0.10), ((142, 120, 78), 0.25, 3, 3, 0.10), ((52, 44, 34), 0.14, 4, 4, -0.20)))
T.SKINS["tex_rg_iron"] = ((72, 74, 78), (
    ((82, 84, 88), 0.30, 3, 3, 0.20), ((58, 60, 64), 0.20, 4, 4, -0.20), ((120, 84, 62), 0.04, 14, 3, -0.40)))

# palette cells used as skin keys (a skin replaces the cell's own colour)
RAILC, TIMB, REDP, GREY, BLUE, WHT = C.STEEL_D, C.TIMBER_D, C.RED_D, C.STEEL, C.METAL_D, C.WHITE_D
EARTH, PLANK, TURF, CAMO = C.WOOD_D, C.WOOD, (3, 1), C.GREEN
RUSTC = C.RUST
SAND, SAND_D, SAND_L, ROPE = (13, 0), (13, 1), (13, 2), (13, 3)
_RAIL = {RAILC: "tex_rg_rail", RUSTC: "tex_rg_rail"}
SKIN_OF = {
    "rail_track": {**_RAIL, TIMB: "tex_rg_timber"},
    "rail_track_torn": {**_RAIL, TIMB: "tex_rg_timber"},
    "rail_buffer_stop": {**_RAIL, TIMB: "tex_rg_timber", REDP: "tex_rg_red"},
    "rail_signal": {GREY: "tex_rg_grey", C.CONCRETE_L: "tex_concrete", REDP: "tex_rg_red", WHT: "tex_rg_white"},
    "rail_handcart": {**_RAIL, BLUE: "tex_rg_blue", PLANK: "tex_rg_plank", C.METAL: "tex_rg_iron"},
    "tunnel_entrance": {**_RAIL, PLANK: "tex_rg_plank", EARTH: "tex_rg_earth", TURF: "tex_rg_turf", CAMO: "tex_rg_camo",
                        SAND: "tex_sb_sand", SAND_D: "tex_sb_dark", SAND_L: "tex_sb_light"},
}
GY = .7575                                                          # rail centre to track centre


# ---------------------------------------------------------------- helpers

def group(parts, name, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Joins parts built round a local origin, then turns the lot (Euler degrees) and moves it to pos."""
    ob = C.join_all(name, parts)
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.location = pos
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return ob


def reuv(ob, fns):
    """After T.apply: faces of the textured material fns[name] get planar UVs fn(point, face normal), so the skin runs on across faces."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        fn = fns.get(mesh.materials[f.material_index].name)
        if fn:
            for i in f.loop_indices:
                uv[i].uv = fn(mesh.vertices[mesh.loops[i].vertex_index].co, f.normal)


def bar(name, a, b, r, color, sides=3):
    """A slim round-ish bar between two points (lattice members, chain runs, rungs)."""
    return tube_path(name, [a, b], r, color, sides)


RAIL_PROF = [(-.06, 0), (.06, 0), (.06, .03), (.02, .05), (.02, .12), (.045, .13), (.04, .16),
             (-.04, .16), (-.045, .13), (-.02, .12), (-.02, .05), (-.06, .03)]


def rail_path(name, pts, color=RAILC):
    """A steel rail (I section 0.16 tall, foot 0.12 wide) along a path of points p = the centre of its foot underside; it stays upright."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((0, 1, 0))
        up = side.cross(d)
        rings.append([p + side * y + up * z for y, z in RAIL_PROF])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def ring_loft(name, rings, color, caps=True):
    bm = bmesh.new()
    skin(bm, rings, caps=caps)
    return obj(name, bm, color)


# ---------------------------------------------------------------- 1 + 2 track

def lower(ob):
    """The sleepers were laid with their undersides at z = 0.05 (an old offset); drops the lot so they stand on z = 0."""
    ob.data.transform(Matrix.Translation((0, 0, -.05)))
    return ob


def fishplate(s, x):
    parts = []
    for sy in (-1, 1):
        parts.append(C.block(f"fish{s}{sy}", (x, s * GY + sy * .028, .19 + .085), (.4, .016, .07), RAILC))
    yo = s * (GY + .036)
    for k, bx in enumerate((-.12, 0, .12)):
        parts.append(C.drum(f"bolt{s}{k}", (x + bx, yo - .008, .19 + .085), (x + bx, yo + .012 * s + s * .008, .19 + .085), .014, RAILC, 5))
    return parts


def rail_track():
    """Straight 3.0 m (X) section of single track: eight timber sleepers 2.6 m long at 0.4 m, two steel rails 1.435 m apart on them,
    a bolted fishplate pair at the joint in the middle of each rail, all standing directly on z = 0 (no ballast)."""
    rnd = random.Random(7)
    parts = []
    for i in range(8):
        parts.append(solid(f"sl{i}", (-1.4 + .4 * i + rnd.uniform(-.012, .012), rnd.uniform(-.02, .02), .12), (.24, 2.6, .14), TIMB,
                           rot=(0, 0, rnd.uniform(-1.2, 1.2)), jit=.006, seed=i))
    for s in (-1, 1):
        parts.append(rail_path(f"rail{s}", [(-1.5, s * GY, .19), (1.5, s * GY, .19)]))
        parts += fishplate(s, 0)
    return lower(C.join_all("rail_track", parts))


def rail_track_torn():
    """3.0 m section blown up: the far rail (+Y) bent up and sideways in an S-curve, the near rail cut and its right piece kinked
    up at the end, one sleeper snapped in two (one half thrown across the track), one thrown out aside, one splintered, one
    shoved out of line, a loose rail fragment and a fishplate, """
    rnd = random.Random(13)
    parts = []
    spec = [  # x, y, z, yaw, length, tilt x, tilt y
        (-1.4, 0, .12, 0, 2.6, 0, 0), (-1.0, .02, .12, -1, 2.6, 0, 0), (-.6, -.03, .135, 7, 2.6, 0, 3),
        (-.2, -.68, .135, 0, 1.25, 0, -4), (-.1, 1.0, .17, 28, 1.1, 12, 0),
        (.15, -1.15, .12, 70, 1.35, 0, 0),                                                      # thrown out aside
        (.6, -.52, .12, -3, 1.6, 0, 0), (1.03, .12, .12, 5, 2.6, 0, 0), (1.4, 0, .12, 0, 2.6, 0, 0)]
    for i, (x, y, z, yaw, ln, tx, ty) in enumerate(spec):
        parts.append(solid(f"sl{i}", (x, y, z), (.24, ln, .14), TIMB, rot=(tx, ty, yaw), jit=.02 if ln < 2 else .006, seed=i + 20))
    for i, (a, b) in enumerate((((.6, .31, .17), (.78, .56, .27)), ((.55, .3, .15), (.5, .6, .2)), ((.7, .28, .15), (.95, .4, .24)))):
        parts.append(C.beam(f"splinter{i}", a, b, .05, .02, TIMB))
    far = [(-1.5, 0, 0), (-.8, 0, 0), (-.4, .04, .08), (0, .16, .3), (.35, .24, .42), (.75, .18, .28), (1.15, .05, .06), (1.5, 0, 0)]
    parts.append(rail_path("rail_far", [(x, GY + dy, .19 + dz) for x, dy, dz in far]))
    parts.append(rail_path("rail_near_a", [(-1.5, -GY, .19), (-.25, -GY, .19)]))
    parts.append(rail_path("rail_near_b", [(.35, -GY - .05, .34), (.6, -GY - .02, .23), (1.0, -GY, .19), (1.5, -GY, .19)]))
    parts.append(rail_path("rail_frag", [(-.9, 1.33, .05), (-.3, 1.22, .05)]))
    parts.append(C.block("fish_lost", (-.7, -1.2, .085), (.4, .016, .07), RAILC))
    return lower(C.join_all("rail_track_torn", parts))


def ground_uv(p, n):
    return (p.x, p.y)


# ---------------------------------------------------------------- 3 buffer stop

def rail_buffer_stop():
    """End-of-track buffer, 1.6 long (X) on the track end at +X: stub rails on four short timber sleepers, a heavy faded-red
    steel beam across the track on four posts and two diagonal braces that lean back, an X of flat bars on the sleepers, and a
    sprung round buffer (housing and disc) for each rail."""
    parts = []
    for i, (x, w) in enumerate(((-.65, .22), (-.2, .22), (.25, .22), (.62, .3))):
        parts.append(C.block(f"sl{i}", (x, 0, .06), (w, 1.8, .12), TIMB))
    for s in (-1, 1):
        parts.append(rail_path(f"rail{s}", [(-.8, s * GY, .12), (.78, s * GY, .12)]))
    zb = 1.0
    parts.append(C.block("beam", (.5, 0, zb), (.2, 1.7, .28), REDP))
    for s in (-1, 1):
        y = s * .55
        parts.append(C.beam(f"brace{s}", (-.42, y, .2), (.42, y, zb - .18), .12, .1, REDP, up=(0, 1, 0)))
        parts.append(C.block(f"post{s}", (.52, y, .5), (.12, .1, .74), REDP))
        parts.append(C.block(f"shoe{s}", (-.3, y, .135), (.5, .16, .03), REDP))
        by = s * GY
        parts.append(C.drum(f"housing{s}", (.6, by, zb), (.7, by, zb), .09, RAILC, 8))
        parts.append(C.drum(f"disc{s}", (.7, by, zb), (.75, by, zb), .12, RAILC, 8))
    for s in (-1, 1):
        parts.append(C.beam(f"xbar{s}", (-.3, -.55 * s, .16), (.3, .55 * s, .16), .07, .035, RAILC))
    return C.join_all("rail_buffer_stop", parts)


# ---------------------------------------------------------------- 4 signal

ARM_DEG = 45                                  # the sheet draws the arm raised 45 degrees; the brief says "lowered": set to -45 to flip


def rail_signal():
    """Semaphore signal post 4.5 m tall: a slim steel lattice mast (four legs tapering from 0.36 to 0.2 m, ties and diagonals) on
    a stepped concrete foot, a small platform, a ladder up the back (-Y), a lamp box with a red and a green lens on the front (+Y) and
    the hinged arm (faded red and white bands, round spectacle plate, a counterweight tail) pivoting on the post top and
    pointing +Y at 45 degrees."""
    parts = [solid("foot", (0, 0, .15), (.62, .62, .3), C.CONCRETE_L, taper=.72), C.block("foot2", (0, 0, .31), (.42, .42, .04), C.CONCRETE_L)]
    z0, z1 = .32, 3.95
    h = lambda z: .18 - .08 * (z - z0) / (z1 - z0)
    corners = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    for i, (sx, sy) in enumerate(corners):
        parts.append(C.beam(f"leg{i}", (sx * h(z0), sy * h(z0), z0), (sx * h(z1), sy * h(z1), z1), .05, .05, GREY, up=(0, 0, 1)))
    levels = [z0 + k * (z1 - z0) / 4 for k in range(5)]
    for k, z in enumerate(levels):
        hh = h(z)
        for i, ((ax, ay), (bx, by)) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))):
            parts.append(bar(f"tie{k}_{i}", (ax * hh, ay * hh, z), (bx * hh, by * hh, z), .014, GREY))
        if k < 4:
            h2, z2 = h(levels[k + 1]), levels[k + 1]
            for i, ((ax, ay), (bx, by)) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))):
                if (k + i) % 2:
                    ax, ay, bx, by = bx, by, ax, ay
                parts.append(bar(f"dia{k}_{i}", (ax * hh, ay * hh, z), (bx * h2, by * h2, z2), .012, GREY))
    parts.append(C.block("platform", (0, 0, z1 + .02), (.44, .44, .04), GREY))
    for x in (-.15, .15):                                                                 # ladder up the back
        parts.append(bar(f"lad{x}", (x, -(h(.5) + .07), .5), (x, -(h(3.8) + .07), 3.8), .013, GREY))
    for k in range(7):
        z = .7 + k * .5
        parts.append(bar(f"rung{k}", (-.15, -(h(z) + .07), z), (.15, -(h(z) + .07), z), .012, GREY))
    parts.append(C.block("lamp", (0, h(3.4) + .09, 3.35), (.22, .18, .36), GREY))
    for nm, z, col in (("lens_r", 3.47, C.RED_L), ("lens_g", 3.25, C.GREEN)):
        parts.append(C.drum(nm, (0, h(3.4) + .18, z), (0, h(3.4) + .215, z), .055, col, 6))
    pz = z1 - .22                                                                         # the arm: pivot on the post front
    pv = Vector((0, h(pz) + .03, pz))
    d = Vector((0, math.cos(math.radians(ARM_DEG)), math.sin(math.radians(ARM_DEG))))
    parts.append(C.drum("boss", pv - Vector((.05, 0, 0)), pv + Vector((.05, 0, 0)), .06, GREY, 8))
    n_seg, ln = 5, .85
    for k in range(n_seg):
        parts.append(C.beam(f"arm{k}", pv + d * (ln * k / n_seg), pv + d * (ln * (k + 1) / n_seg), .13, .04, REDP if k % 2 == 0 else WHT, up=(1, 0, 0)))
    parts.append(C.beam("tail", pv, pv - d * .28, .08, .04, REDP, up=(1, 0, 0)))
    parts.append(C.block("weight", pv - d * .3 + Vector((0, 0, 0)), (.07, .08, .1), GREY))
    tip = pv + d * ln
    parts.append(C.drum("plate", tip - Vector((.02, 0, 0)), tip + Vector((.02, 0, 0)), .17, REDP, 8))
    parts.append(C.drum("plate_in", tip + Vector((.015, 0, 0)), tip + Vector((.026, 0, 0)), .09, WHT, 8))
    return C.join_all("rail_signal", parts)


# ---------------------------------------------------------------- 5 handcart

def wheel(tag, x, y, z, s):
    """A solid disc wheel 0.44 m across on a Y axis with a hub and a cross of spoke bars on the outer face (s = +1 / -1)."""
    out = [C.drum(f"disc{tag}", (x, y - .025, z), (x, y + .025, z), .22, C.METAL, 8),
           C.drum(f"hub{tag}", (x, y - .03 * s, z), (x, y + .045 * s, z), .05, C.METAL, 5)]
    yo = y + .03 * s
    out.append(C.beam(f"spoke_a{tag}", (x - .2, yo, z), (x + .2, yo, z), .035, .014, RAILC, up=(0, 1, 0)))
    out.append(C.beam(f"spoke_b{tag}", (x, yo, z - .2), (x, yo, z + .2), .035, .014, RAILC, up=(0, 1, 0)))
    return out


def rail_handcart():
    """Manual pump handcar, 2.4 m long (X): a plank deck on two blue-grey side girders and four solid spoked wheels at gauge,
    a plank seat at each end, a pair of A-frames at the middle carrying the see-saw pump handle (two cross grips) with a link
    rod down to a counter-shaft and a chain drive to the +X axle."""
    parts = []
    for ix, x in enumerate((-.85, .85)):
        parts.append(C.drum(f"axle{ix}", (x, -.72, .22), (x, .72, .22), .025, RAILC, 5))
        for s in (-1, 1):
            parts += wheel(f"{ix}{s}", x, s * .7175, .22, s)
            parts.append(C.block(f"hanger{ix}{s}", (x, s * .58, .34), (.1, .06, .26), BLUE))
    for s in (-1, 1):
        parts.append(C.block(f"girder{s}", (0, s * .5, .5), (2.36, .1, .1), BLUE))
    for s in (-1, 1):
        parts.append(C.block(f"head{s}", (s * 1.2, 0, .5), (.08, 1.3, .1), BLUE))
    rnd = random.Random(5)
    for i in range(6):
        y = -.5 + i * .2
        parts.append(C.block(f"plank{i}", (rnd.uniform(-.02, .02), y, .575), (2.3, .19, .05), PLANK))
    for s in (-1, 1):                                                                     # a seat at each end
        parts.append(C.block(f"seat{s}", (s * .95, 0, .72), (.3, 1.0, .04), PLANK))
        for y in (-.4, .4):
            for dx in (-.1, .1):
                parts.append(C.block(f"seatleg{s}{y}{dx}", (s * .95 + dx, y, .65), (.05, .05, .1), BLUE))
    pz = .93
    for y in (-.26, .26):                                                                 # the A-frames
        for sx in (-1, 1):
            parts.append(C.beam(f"aleg{y}{sx}", (sx * .3, y, .6), (0, y, pz), .06, .05, BLUE, up=(0, 1, 0)))
    parts.append(C.drum("pivot", (0, -.34, pz), (0, .34, pz), .03, RAILC, 6))
    tilt = math.radians(9)
    hl = .95
    a, b = (-hl * math.cos(tilt), 0, pz - hl * math.sin(tilt)), (hl * math.cos(tilt), 0, pz + hl * math.sin(tilt))
    parts.append(C.beam("handle", a, b, .05, .04, BLUE, up=(0, 1, 0)))
    for s, p in ((-1, a), (1, b)):
        parts.append(C.drum(f"grip{s}", (p[0], -.22, p[2]), (p[0], .22, p[2]), .022, RAILC, 6))
    parts.append(bar("link", (.5, 0, pz + .075), (.4, 0, .5), .015, RAILC))
    parts.append(C.drum("counter", (.3, -.3, .4), (.3, .62, .4), .02, RAILC, 5))
    parts.append(bar("crank", (.3, 0, .4), (.4, 0, .5), .015, RAILC))
    parts.append(C.drum("sprocket_a", (.85, .6, .22), (.85, .64, .22), .08, RAILC, 6))
    parts.append(C.drum("sprocket_b", (.3, .6, .4), (.3, .64, .4), .06, RAILC, 6))
    for nm, (z_a, z_b) in (("top", (.3, .46)), ("bot", (.14, .34))):
        parts.append(C.beam(f"chain_{nm}", (.85, .62, z_a), (.3, .62, z_b), .02, .02, RAILC, up=(0, 1, 0)))
    return C.join_all("rail_handcart", parts)


# ---------------------------------------------------------------- 6 tunnel entrance

HATCH_L, HATCH_DEG, FRAME_TOP = 1.05, 70, .34


def mound_z(x, y):
    m = max(abs(x), abs(y))
    return .2 if m < .62 else max(0.0, .2 * (1.2 - m) / .58)


def mound(rnd):
    """The earth heaped round the shuttering: a hollow lumpy ring, 2.4 across, 0.2 high against the frame."""
    def loop(r, sq, z, j):
        pts = []
        for i in range(12):
            a = 2 * math.pi * i / 12
            c, s = math.cos(a), math.sin(a)
            k = r * (1 + (1 / max(abs(c), abs(s)) - 1) * sq)
            pts.append(Vector((c * k + rnd.uniform(-j, j), s * k + rnd.uniform(-j, j), z + (rnd.uniform(-j, j) * .4 if z else 0))))
        return pts
    return ring_loft("mound", [loop(1.2, .25, 0, .05), loop(.9, .6, .12, .05), loop(.56, 1, .2, .01)], EARTH, caps=False)


def tunnel_entrance():
    """Smuggler's tunnel mouth: a 1.0 x 1.0 m shaft framed above ground by four rough timber planks (0.3 m high), a plank hatch
    (1.4 wide, 1.05 deep) hinged on the -X side and propped open 70 degrees by a stick, a rusty ladder on the -Y wall down to the
    dark floor at z = -2.0, a rope coil over the +Y edge, an earth mound 2.4 across with turf pieces, dirty sandbags and loose planks,
    and a torn camouflage cloth over the +X side. The shaft below ground has timber lining on all four walls."""
    rnd = random.Random(31)
    parts = [mound(rnd)]
    for i, (c, sz) in enumerate((((0, -.54, .145), (1.2, .08, .39)), ((0, .54, .145), (1.2, .08, .39)),
                                 ((-.54, 0, .15), (.08, 1.0, .38)), ((.54, 0, .15), (.08, 1.0, .38)))):
        parts.append(solid(f"frame{i}", c, sz, PLANK, jit=.008, seed=40 + i))
    parts.append(C.block("floor", (0, 0, -1.98), (1.0, 1.0, .04), C.BLACK))
    for s in (-1, 1):                                                                     # the timber lining of the shaft
        parts.append(C.block(f"lin_y{s}", (0, s * .52, -1.05), (1.08, .04, 1.9), PLANK))
        parts.append(C.block(f"lin_x{s}", (s * .52, 0, -1.05), (.04, 1.0, 1.9), PLANK))
        for z in (-.6, -1.4):
            parts.append(C.block(f"bat_y{s}{z}", (0, s * .49, z), (.96, .03, .1), PLANK))
            parts.append(C.block(f"bat_x{s}{z}", (s * .49, 0, z), (.03, .96, .1), PLANK))
    for x in (-.18, .18):                                                                 # the ladder
        parts.append(C.block(f"lad{x}", (x, -.45, -.775), (.045, .04, 2.45), RAILC))
    for k in range(7):
        parts.append(bar(f"rung{k}", (-.18, -.45, -1.85 + k * .35), (.18, -.45, -1.85 + k * .35), .014, RAILC))
    hp = Vector((-.6, 0, FRAME_TOP + .015))                                               # the hatch, built flat from the hinge line
    hp_parts = []
    for i in range(5):
        hp_parts.append(solid(f"hp{i}", (HATCH_L * (i + .5) / 5, 0, .02), (HATCH_L / 5 - .012, 1.4, .04), PLANK, jit=.004, seed=60 + i))
    for y in (-.5, .5):
        hp_parts.append(C.block(f"hbat{y}", (HATCH_L / 2, y, .055), (HATCH_L - .12, .09, .035), PLANK))
        hp_parts.append(C.block(f"hinge{y}", (.13, y, .078), (.26, .08, .012), RUSTC))
    hp_parts.append(bar("hhandle_a", (HATCH_L - .12, -.2, .07), (HATCH_L - .12, -.2, .1), .012, RUSTC))
    hp_parts.append(bar("hhandle_b", (HATCH_L - .12, -.2, .1), (HATCH_L - .12, .2, .1), .012, RUSTC))
    hp_parts.append(bar("hhandle_c", (HATCH_L - .12, .2, .1), (HATCH_L - .12, .2, .07), .012, RUSTC))
    parts.append(group(hp_parts, "hatch", pos=tuple(hp), rot=(0, -HATCH_DEG, 0)))
    d = Vector((math.cos(math.radians(HATCH_DEG)), 0, math.sin(math.radians(HATCH_DEG))))
    top = hp + d * (HATCH_L * .72) + Vector((0, 0, 0))
    parts.append(tube_path("prop", [(.28, .3, FRAME_TOP + .02), (top.x + .03, .3, top.z - .03)], .02, PLANK, 5))
    for i, (x, y, yaw, w) in enumerate(((.78, .5, 32, .6), (.45, .98, 25, .5))):          # loose planks on the earth
        z = mound_z(x, y)
        parts.append(solid(f"loose{i}", (x, y, z + .02), (.8, .16, .035), PLANK, rot=(0, 3, yaw), jit=.006, seed=80 + i))
    for i, (x, y, yaw, w, dd) in enumerate(((-.78, .72, 20, .3, 0), (.08, -.83, 8, .26, 0), (-.82, -.8, -35, .28, 0))):   # turf
        parts.append(solid(f"turf{i}", (x, y, mound_z(x, y) + .035), (.34, w, .06), TURF, rot=(0, 0, yaw), jit=.012, seed=90 + i))
    for i, (x, y, yaw, kind, lift) in enumerate(((.95, -.72, 28, "hex", 0), (.78, -.88, 70, "rect", 0), (.86, -.8, 40, "rect", 1),
                                                  (-.35, -1.0, 8, "hex", 0), (-.72, 1.0, -20, "rect", 0))):
        col = (SAND_D, SAND, SAND_D, SAND_D, SAND)[i]
        rest = mound_z(x, y) + (.15 if lift else 0)
        parts.append(bag(f"bag{i}", (x, y, 0), yaw=yaw, tilt=(0, 0), L=.44, W=.25, H=.14, color=col, seed=100 + i, kind=kind, rest=rest))
    cloth = []                                                                            # torn camouflage, over the +X side
    path = [(1.2, .0), (.95, .06), (.7, .2), (.585, .37), (.5, .37), (.455, .2), (.45, -.3)]
    ys = [(-.3, .05, .4, .75), (-.28, .05, .4, .72), (-.22, .08, .4, .68), (-.18, .1, .38, .62), (-.15, .1, .36, .58), (-.1, .05, .3, .46), (-.05, .02, .18, .3)]
    rings = [[Vector((x, y + rnd.uniform(-.015, .015), z + (.012 if x < 1 else 0))) for y in row] for (x, z), row in zip(path, ys)]
    bm = bmesh.new()
    skin(bm, rings, closed=False, caps=False)
    parts.append(obj("cloth", bm, CAMO))
    cx, cy = .12, FRAME_TOP + .01                                                         # rope coil over the +Y edge
    for k, dx in enumerate((.0, .035)):
        pts = [(cx + dx, .54 + math.cos(a) * .12, cy - .02 + math.sin(a) * .12) for a in (2 * math.pi * i / 7 for i in range(8))]
        parts.append(tube_path(f"rope{k}", pts, .016, ROPE, 3))
    parts.append(tube_path("rope_tail", [(cx, .5, cy - .06), (cx + .02, .46, -.6)], .016, ROPE, 3))
    return C.join_all("tunnel_entrance", parts)


# ---------------------------------------------------------------- build

MODELS = {"rail_track": rail_track, "rail_track_torn": rail_track_torn, "rail_buffer_stop": rail_buffer_stop,
          "rail_signal": rail_signal, "rail_handcart": rail_handcart, "tunnel_entrance": tunnel_entrance}
HERO = {"rail_signal": (-1.0, -1.3, .45), "tunnel_entrance": (-1.0, -1.3, 1.5)}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    vs = [v.co for v in ob.data.vertices]
    if short != "tunnel_entrance":
        ob.data.transform(Matrix.Translation((0, 0, -min(v.z for v in vs))))
        ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    if short == "tunnel_entrance":
        reuv(ob, {"tex_rg_earth": ground_uv, "tex_rg_turf": ground_uv})
    tris, lo, hi = C.stats()
    hero = HERO.get(short, (-1.0, -1.3, .7))
    C.finish(out_id, "props/common", hero=hero)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", hero), ("hero2", (-hero[0], -hero[1], hero[2]))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
