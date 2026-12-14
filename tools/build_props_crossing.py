"""Builds the border-crossing props of the "Border Strip" map (docs/superpowers/specs/art/props-common-set-design.md) from the
designer's sheets: barrier_gate, barrier_gate_open, guard_booth, crossing_canopy.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_crossing.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, origin at the floor centre, lowest point z = 0, +Y is the front. Gates: origin at the centre of the housing foot, the
boom runs along +X (hinge at x = 0.28, support post at x = 4.5); the gate and the open gate share one code path. Booth: door on the
rear (-Y), windows on the other three sides. Canopy: 14 (X) x 10 (Y), clearance 5.2 under the roof slab.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_aftermath import group  # noqa: E402
from build_props_road import lathe, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# skins registered here (tools/prop_textures.py is not edited): name -> (base rgb, ((stain rgb, share, cells u, cells v, rise), ...))
T.SKINS["tex_cx_conc"] = ((148, 146, 138), (
    ((136, 134, 126), 0.30, 3, 3, -0.25), ((160, 158, 150), 0.22, 4, 4, 0.15), ((128, 112, 98), 0.05, 2, 14, -0.35),
    ((130, 140, 114), 0.012, 5, 5, 0.0)))
T.SKINS["tex_cx_roof"] = ((112, 114, 114), (
    ((100, 102, 102), 0.30, 3, 3, -0.25), ((124, 126, 124), 0.20, 4, 4, 0.15), ((88, 82, 74), 0.08, 2, 12, -0.35),
    ((108, 116, 96), 0.03, 5, 5, 0.0)))
T.SKINS["tex_cx_green"] = ((162, 186, 152), (
    ((176, 198, 166), 0.30, 3, 3, 0.20), ((146, 168, 138), 0.20, 4, 5, -0.20), ((150, 110, 82), 0.04, 6, 16, -0.45),
    ((206, 204, 188), 0.05, 4, 8, 0.1)))
T.SKINS["tex_cx_steel"] = ((112, 124, 136), (
    ((124, 136, 148), 0.30, 3, 3, 0.20), ((98, 108, 118), 0.22, 4, 6, -0.20), ((140, 100, 76), 0.05, 6, 16, -0.45)))
T.SKINS["tex_cx_white"] = ((214, 210, 198), (
    ((226, 222, 210), 0.30, 3, 3, 0.20), ((190, 184, 170), 0.18, 4, 6, -0.20), ((170, 150, 130), 0.04, 6, 16, -0.35)))

CONC = {C.CONCRETE: "tex_cx_conc", C.CONCRETE_D: "tex_cx_conc", C.CONCRETE_L: "tex_cx_conc"}
STEEL = {C.STEEL: "tex_cx_steel", C.STEEL_D: "tex_cx_steel"}
SKIN_OF = {
    "barrier_gate": {**CONC, **STEEL},
    "guard_booth": {**CONC, C.GREEN: "tex_cx_green", C.WHITE: "tex_cx_white", C.STEEL: "tex_cx_steel", C.STEEL_D: "tex_cx_roof",
                    C.WOOD_D: "tex_wood"},
    "crossing_canopy": {**CONC, C.WHITE: "tex_cx_white"},
}
SKIN_OF["barrier_gate_open"] = SKIN_OF["barrier_gate"]
UV_SCALE = {"barrier_gate": 1.0, "barrier_gate_open": 1.0, "guard_booth": .7, "crossing_canopy": (.6, .12)}

GLASS, GLASS_CRACKED, CRACK, INTERIOR = (14, 1), (5, 0), (14, 0), (15, 1)
LAMP = (12, 2)


# ---------------------------------------------------------------- helpers

def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def rect(hx, hy, z):
    return [Vector((sx * hx, sy * hy, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def reuv(ob, scale):
    """After T.apply: planar UVs (by the face's main axis, `scale` repeats per metre) so a skin runs on across the faces."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name.startswith("tex_cx_"):
            ax = max(range(3), key=lambda k: abs(f.normal[k]))
            pts = [mesh.vertices[mesh.loops[i].vertex_index].co for i in f.loop_indices]
            k = scale[1] if isinstance(scale, tuple) and max((pts[j] - pts[j - 1]).length for j in range(len(pts))) > 4 else \
                (scale[0] if isinstance(scale, tuple) else scale)
            for i in f.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv[i].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
                uv[i].uv = (uv[i].uv[0] * k, uv[i].uv[1] * k)


# ---------------------------------------------------------------- boom gate

PIVOT = Vector((.28, 0, 1.0))      # hinge of the boom, on a bracket on the +X face of the housing
POST_X = 4.5


def gate_fixed():
    """Concrete foot 0.9 x 0.7 x 0.15, steel housing 0.4 x 0.4 x 1.2 with an inspection door on +Y, a round plate on -Y, a red lamp
    on top, the hinge bracket on the +X face, and the Y-shaped support post on its own small foot at x = 4.5."""
    P = [C.block("foot", (0, 0, .045), (.9, .7, .09), C.CONCRETE), C.block("foot_top", (0, 0, .12), (.8, .6, .06), C.CONCRETE_L)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.block(f"bolt{sx}{sy}", (sx * .22, sy * .22, .165), (.04, .04, .03), C.METAL))
    P.append(C.block("housing", (0, 0, .75), (.4, .4, 1.2), C.STEEL))
    P.append(C.block("flange", (0, 0, .18), (.46, .46, .06), C.STEEL_D))
    P.append(C.block("cap", (0, 0, 1.37), (.46, .46, .04), C.STEEL_D))
    P.append(C.block("door", (0, .207, .66), (.28, .014, .52), C.STEEL_D))
    P.append(C.block("door_handle", (.08, .22, .66), (.03, .02, .1), C.METAL))
    for z in (.5, .82):
        P.append(C.block(f"hinge{z}", (-.13, .218, z), (.03, .02, .08), C.METAL))
    P.append(C.drum("plate", (0, -.2, .95), (0, -.218, .95), .1, C.STEEL_D, 8))
    P.append(lathe("lamp_base", [(.09, 1.39), (.09, 1.43)], 8, C.METAL_D))
    P.append(lathe("lamp", [(.085, 1.43), (.095, 1.47), (.075, 1.53), (.035, 1.57), (.012, 1.58)], 8, LAMP))
    # hinge bracket on the +X face: a back plate and two cheeks, the pin through them
    P.append(C.block("bracket", (.215, 0, PIVOT.z), (.03, .2, .22), C.METAL))
    for sy in (-1, 1):
        P.append(C.block(f"cheek{sy}", (.29, sy * .075, PIVOT.z), (.15, .03, .2), C.METAL))
    P.append(C.drum("pin", (PIVOT.x, -.1, PIVOT.z), (PIVOT.x, .1, PIVOT.z), .035, C.METAL_D, 8))
    # the support post: a small foot, a stem, a flat cradle for the boom and two splayed arms (the Y)
    x = POST_X
    P.append(C.block("post_foot", (x, 0, .06), (.5, .5, .12), C.CONCRETE))
    P.append(C.block("post_stem", (x, 0, .52), (.07, .1, .8), C.STEEL))
    P.append(C.block("post_cradle", (x, 0, .945), (.1, .16, .03), C.STEEL_D))
    for sy in (-1, 1):
        P.append(C.beam(f"post_arm{sy}", (x, sy * .05, .9), (x, sy * .19, 1.1), .035, .07, C.STEEL, up=(1, 0, 0)))
    P.append(C.block("post_plate", (x, 0, .13), (.14, .2, .02), C.STEEL_D))
    return P


def gate_lever():
    """The moving part, built round the hinge (origin = pin): the 4.5 m red/white boom along +X, a hub, the short counterweight arm
    on the -Y side (clear of the housing) ending in a round lead weight."""
    P = [C.block("boom", (2.17, 0, 0), (4.5, .08, .1), C.WHITE)]
    for k in range(1, 9, 2):                                                   # red bands, 0.5 m, slightly proud
        x0 = -.08 + .5 * k
        P.append(C.block(f"band{k}", (x0 + .25, 0, 0), (.5, .088, .108), C.RED))
    P.append(C.block("boom_end", (4.42, 0, 0), (.02, .09, .11), C.RED_D))
    P.append(C.block("hub", (0, -.255, 0), (.14, .33, .14), C.STEEL_D))
    P.append(tube_path("arm", [(.02, -.36, 0), (-.5, -.36, 0), (-.68, -.36, 0)], .03, C.STEEL_D, 6))
    P.append(C.drum("weight", (-.62, -.36, 0), (-.76, -.36, 0), .15, C.STEEL, 10))
    return P


def barrier_gate(open_):
    P = gate_fixed()
    P.append(group(gate_lever(), "lever", pos=tuple(PIVOT), rot=(0, -80 if open_ else 0, 0)))
    return C.join_all("barrier_gate_open" if open_ else "barrier_gate", P)


# ---------------------------------------------------------------- guard booth

SIDES = {"f": ((0, 1), (1, 0)), "b": ((0, -1), (-1, 0)), "l": ((-1, 0), (0, 1)), "r": ((1, 0), (0, -1))}   # outward normal, tangent


def pt(side, u, n, z):
    N, T_ = SIDES[side]
    return (T_[0] * u + N[0] * n, T_[1] * u + N[1] * n, z)


def guard_booth():
    """Guard booth 1.6 x 1.6 plinth, 2.6 tall: a concrete plinth, pale-green panel walls to 1.0 with a white sill, wood-framed windows
    above on the front and both sides (on the left side one cracked pane and one pane missing), a plain steel door with a small
    window on the rear, a low hipped roof with 0.3 overhang, a lamp bracket under the front eave and a stovepipe."""
    P = []

    def wb(side, name, u, n, z0, z1, w, t, color):
        N, T_ = SIDES[side]
        c = (T_[0] * u + N[0] * n, T_[1] * u + N[1] * n, (z0 + z1) / 2)
        P.append(C.block(f"{name}_{side}", c, (abs(T_[0]) * w + abs(N[0]) * t, abs(T_[1]) * w + abs(N[1]) * t, z1 - z0), color))

    P.append(C.block("plinth", (0, 0, .075), (1.6, 1.6, .15), C.CONCRETE))
    P.append(C.block("walls", (0, 0, .55), (1.5, 1.5, .8), C.GREEN))
    P.append(C.block("core", (0, 0, 1.475), (1.4, 1.4, .95), INTERIOR))
    P.append(C.block("sill", (0, 0, .975), (1.56, 1.56, .05), C.WHITE))
    P.append(C.block("header", (0, 0, 2.075), (1.5, 1.5, .25), C.GREEN))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.block(f"post{sx}{sy}", (sx * .71, sy * .71, 1.475), (.08, .08, .95), C.GREEN))
    for side in "flr":                                                         # vertical ribs on the panel walls
        for u in (-.25, .25):
            wb(side, f"rib{u}", u, .757, .2, .93, .03, .014, C.GREEN)
    # windows: (u0, u1, columns, rows) of the glazed span, 1.0 to 1.95
    spans = {"f": (-.67, .67, 3), "l": (-.67, .67, 4), "r": (-.67, .67, 4), "b": (.1, .67, 2)}
    zlo, zhi, rows = 1.06, 1.89, 2
    for side, (u0, u1, cols) in spans.items():
        wb(side, "head", (u0 + u1) / 2, .74, zhi, zhi + .06, u1 - u0 + .04, .06, C.WOOD_D)
        wb(side, "base", (u0 + u1) / 2, .74, zlo - .06, zlo, u1 - u0 + .04, .06, C.WOOD_D)
        for k in range(cols + 1):
            u = u0 + (u1 - u0) * k / cols
            wb(side, f"mul{k}", u, .74, zlo, zhi, .05, .06, C.WOOD_D)
        wb(side, "rail", (u0 + u1) / 2, .74, (zlo + zhi) / 2 - .025, (zlo + zhi) / 2 + .025, u1 - u0, .06, C.WOOD_D)
        cw, ch = (u1 - u0) / cols, (zhi - zlo) / rows
        for c in range(cols):
            for r in range(rows):
                uc, z0 = u0 + cw * (c + .5), zlo + ch * r
                if side == "l" and r == 0 and c == 0:                          # missing pane at the rear end: a hole onto the dark inside
                    continue
                cracked = side == "l" and r == 0 and c == cols - 1
                wb(side, f"pane{c}{r}", uc, .735, z0 + .03, z0 + ch - .03, cw - .05, .02, GLASS_CRACKED if cracked else GLASS)
                if cracked:
                    zc = z0 + ch / 2
                    for k, (du, dz) in enumerate(((.14, .17), (-.1, .19), (.12, -.17), (-.15, -.1), (0, .0))):
                        if k in (2, 3):
                            continue
                        a = pt(side, uc, .748, zc)
                        b = pt(side, uc + du, .748, zc + dz)
                        if k == 4:
                            a, b = pt(side, uc - .11, .748, zc + .04), pt(side, uc + .12, .748, zc - .03)
                        N = SIDES[side][0]
                        P.append(C.beam(f"crack{side}{k}", a, b, .012, .006, CRACK, up=(N[0], N[1], 0)))
    # the rear door
    wb("b", "door", -.325, .775, .15, 1.95, .72, .05, C.STEEL)
    wb("b", "door_win", -.325, .8, 1.25, 1.7, .34, .012, GLASS)
    wb("b", "door_frame_t", -.325, .8, 1.7, 1.75, .44, .012, C.STEEL_D)
    wb("b", "door_frame_b", -.325, .8, 1.2, 1.25, .44, .012, C.STEEL_D)
    wb("b", "handle", -.02, .83, .95, 1.07, .04, .05, C.METAL)
    for z in (.3, 1.05, 1.8):
        wb("b", f"hinge{z}", -.69, .81, z - .07, z + .07, .04, .05, C.METAL)
    # the roof: eave slab with a low hip up to a flat top
    P.append(ring_loft("roof", [rect(1.05, 1.05, 2.2), rect(1.05, 1.05, 2.26), rect(.78, .78, 2.4)], C.STEEL_D))
    # lamp bracket under the front eave
    P.append(C.block("lamp_arm", (0, .86, 2.13), (.03, .22, .03), C.METAL))
    P.append(lathe("lamp", [(.012, 2.15), (.05, 2.14), (.09, 2.07), (.09, 2.03), (.04, 2.01)], 6, C.METAL_D, c=(0, .94, 0)))
    P.append(C.drum("bulb", (0, .94, 2.0), (0, .94, 2.03), .03, C.WHITE_L, 6))
    # stovepipe
    P.append(C.drum("stovepipe", (.42, -.3, 2.38), (.42, -.3, 2.56), .05, C.METAL_D, 6))
    P.append(C.drum("stove_collar", (.42, -.3, 2.42), (.42, -.3, 2.46), .065, C.RUST_D, 6))
    P.append(lathe("stove_hat", [(.1, 2.56), (.1, 2.585), (.03, 2.62), (.012, 2.62)], 6, C.METAL_D, c=(.42, -.3, 0)))
    return C.join_all("guard_booth", P)


# ---------------------------------------------------------------- crossing canopy

COL_X, COL_Y = 6.0, 3.2
CLEAR, SLAB = 5.2, .6


def crossing_canopy():
    """Canopy 14 x 10, 5.2 clearance under a 0.6 slab on six 0.5 m square concrete columns (two rows of three) on 0.15 kerb footings:
    a white fascia with a red stripe on all four edges, a shallow hipped deck behind a parapet, four light panels in the underside,
    a downpipe on two columns and two lamp brackets."""
    P = []
    cols = [(sx * COL_X, sy * COL_Y) for sx in (-1, 0, 1) for sy in (-1, 1)]
    for i, (cx, cy) in enumerate(cols):
        P.append(C.block(f"kerb{i}", (cx, cy, .075), (1.0, 1.0, .15), C.CONCRETE_D))
        P.append(C.block(f"col{i}", (cx, cy, (.15 + CLEAR) / 2), (.5, .5, CLEAR - .15), C.CONCRETE))
    zt = CLEAR + SLAB
    # slab: underside at 5.2, edge of the deck at 5.62 rising to 5.76 in a hip; the fascia ring stands round it up to 5.8
    P.append(ring_loft("deck", [rect(6.88, 4.88, CLEAR), rect(6.88, 4.88, zt - .18), rect(4.6, 2.5, zt - .04)], C.CONCRETE))
    for sy in (-1, 1):
        P.append(C.block(f"fascia_x{sy}", (0, sy * 4.94, CLEAR + SLAB / 2), (14, .12, SLAB), C.WHITE))
        P.append(C.block(f"stripe_x{sy}", (0, sy * 5.01, CLEAR + SLAB / 2), (14.02, .02, .2), C.RED))
    for sx in (-1, 1):
        P.append(C.block(f"fascia_y{sx}", (sx * 6.94, 0, CLEAR + SLAB / 2), (.12, 9.76, SLAB), C.WHITE))
        P.append(C.block(f"stripe_y{sx}", (sx * 7.01, 0, CLEAR + SLAB / 2), (.02, 9.76, .2), C.RED))
    # light panels in the underside: a dark frame of four bars round a pale lens
    for lx in (-3, 3):
        for ly in (-2, 2):
            P.append(C.block(f"lens{lx}{ly}", (lx, ly, CLEAR - .015), (1.5, .7, .03), C.WHITE_L))
            for sy in (-1, 1):
                P.append(C.block(f"frame_x{lx}{ly}{sy}", (lx, ly + sy * .4, CLEAR - .03), (1.7, .1, .06), C.METAL))
            for sx in (-1, 1):
                P.append(C.block(f"frame_y{lx}{ly}{sx}", (lx + sx * .8, ly, CLEAR - .03), (.1, .7, .06), C.METAL))
    # rainwater downpipes on the outer face (+Y) of the two end columns, a hopper at the slab and an elbow at the foot
    for sx in (-1, 1):
        x, y = sx * COL_X, COL_Y + .25 + .06
        P.append(tube_path(f"pipe{sx}", [(x, y, CLEAR - .05), (x, y, .35), (x, y + .03, .22), (x, y + .12, .17)], .07, C.METAL, 4))
        P.append(C.block(f"hopper{sx}", (x, y, CLEAR - .06), (.2, .16, .12), C.METAL_D))
        for z in (1.4, 3.0):
            P.append(C.drum(f"clamp{sx}{z}", (x, y, z), (x, y, z + .05), .075, C.METAL_D, 4))
    # lamp brackets on the inner side of two columns
    for sx in (-1, 1):
        x, y = sx * COL_X, -COL_Y
        d = -sx
        P.append(C.block(f"arm{sx}", (x + d * .4, y, 4.62), (.3, .04, .04), C.METAL))
        P.append(lathe(f"shade{sx}", [(.012, 4.66), (.05, 4.65), (.1, 4.58), (.1, 4.54), (.05, 4.52)], 6, C.METAL_D, c=(x + d * .52, y, 0)))
    return C.join_all("crossing_canopy", P)


# ---------------------------------------------------------------- build

MODELS = {"barrier_gate": lambda: barrier_gate(False), "barrier_gate_open": lambda: barrier_gate(True), "guard_booth": guard_booth,
          "crossing_canopy": crossing_canopy}
HERO = {"barrier_gate": (-1.0, -1.3, .7), "barrier_gate_open": (-1.0, -1.3, .7)}


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    reuv(ob, UV_SCALE[short])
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
