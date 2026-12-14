"""Builds the two Border Strip watchtowers (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
watchtower_east (steel-pipe tower, glazed cabin, searchlight) and watchtower_allied (timber tower, open platform, sandbags, tin roof).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_towers.py -- [id ...]
With no ids both are built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, origin at the floor centre of the footprint, lowest point z = 0. Front = +Y. The ladder is on the back (-Y) face of
both towers (the sheets show it from the rear views), the sandbag wall of the allied tower is on the front (+Y). The east tower's
searchlight sits on the (+X, -Y) corner of the cabin roof and throws its light toward +Y.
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
from build_props_road import tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# skins registered here (tools/prop_textures.py is not edited): name -> (base rgb, ((stain rgb, share, cells u, cells v, rise), ...))
T.SKINS["tex_wt_cabin"] = ((112, 122, 112), (
    ((122, 132, 122), 0.30, 3, 3, 0.20), ((98, 108, 100), 0.22, 4, 4, -0.20), ((128, 106, 88), 0.04, 8, 16, -0.40)))
T.SKINS["tex_wt_rust"] = ((116, 114, 106), (
    ((104, 102, 96), 0.30, 3, 4, -0.20), ((138, 114, 94), 0.10, 5, 14, -0.40), ((128, 126, 116), 0.20, 3, 3, 0.20)))
T.SKINS["tex_wt_rustfoot"] = ((118, 96, 80), (
    ((104, 84, 70), 0.30, 3, 6, -0.30), ((134, 106, 84), 0.25, 4, 8, 0.20), ((96, 92, 86), 0.10, 4, 4, 0.0)))
T.SKINS["tex_wt_timber"] = ((140, 134, 118), (
    ((152, 146, 128), 0.30, 2, 60, 0.30), ((112, 106, 90), 0.22, 3, 46, -0.45), ((118, 126, 100), 0.06, 3, 5, 0.0)))
T.SKINS["tex_wt_board"] = ((120, 134, 102), (
    ((132, 146, 112), 0.30, 2, 40, 0.30), ((160, 154, 128), 0.08, 3, 20, -0.50), ((102, 116, 88), 0.20, 3, 30, -0.20)))
T.SKINS["tex_wt_zinc"] = ((150, 156, 158), (
    ((138, 144, 148), 0.30, 3, 3, -0.10), ((166, 172, 174), 0.20, 4, 4, 0.20), ((152, 112, 88), 0.08, 4, 12, -0.30)))
T.SKINS["tex_wt_sand"] = ((168, 150, 112), (
    ((180, 162, 124), 0.30, 4, 8, 0.25), ((148, 132, 98), 0.25, 3, 6, -0.30), ((118, 110, 84), 0.05, 5, 8, -0.50)))

FIELD, FIELD_D = (1, 0), (1, 1)
GLASS = (14, 1)                                   # blue-grey, opaque
SKIN_OF = {
    "watchtower_east": {C.RUST_D: "tex_wt_rustfoot", FIELD: "tex_wt_cabin", C.STEEL_D: "tex_wt_rust", C.STEEL: "tex_wt_rust", C.CONCRETE: "tex_concrete"},
    "watchtower_allied": {C.TIMBER: "tex_wt_timber", C.TIMBER_D: "tex_wt_timber", C.GREEN: "tex_wt_board", C.STEEL_L: "tex_wt_zinc",
                          C.KHAKI: "tex_wt_sand", C.CONCRETE: "tex_concrete"},
}

SIDES = {"f": ((0, 1), (1, 0)), "b": ((0, -1), (-1, 0)), "l": ((-1, 0), (0, 1)), "r": ((1, 0), (0, -1))}   # outward normal, tangent


# ---------------------------------------------------------------- helpers

def blk(name, c, size, color):
    return C.block(name, c, size, color)


def bar(name, pts, r, color, sides=4):
    return tube_path(name, pts, r, color, sides)


def wall(parts, side, name, u, n, z0, z1, w, t, color):
    """A box on a cabin side: u along the side's tangent, n out along its normal, z0..z1 high, w wide, t thick."""
    N, Tn = SIDES[side]
    c = (Tn[0] * u + N[0] * n, Tn[1] * u + N[1] * n, (z0 + z1) / 2)
    size = (abs(Tn[0]) * w + abs(N[0]) * t, abs(Tn[1]) * w + abs(N[1]) * t, z1 - z0)
    parts.append(C.block(f"{name}_{side}", c, size, color))


def loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


# ---------------------------------------------------------------- east tower

def hw_e(z):
    """Half width of the east tower's leg axes: 0.95 at the foot (2.4 m with the feet), 0.8 at the platform."""
    return .95 - .15 * z / 6.25


def watchtower_east():
    """East-bloc tower ~9.1 m: four 8-sided steel legs on concrete feet tapering to a 3.4 m platform at 6.4 m, X bracing in two bays
    on every side, a ladder on the back face, a railed platform with a 0.5 m ledge round a glazed cabin (one cracked pane), a hip roof
    and a searchlight on a bracket at the (+X, -Y) roof corner."""
    P = []
    ZT, ZF = 6.25, 6.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(blk(f"foot{sx}{sy}", (sx * .95, sy * .95, .125), (.5, .5, .25), C.CONCRETE))
            P.append(bar(f"leg{sx}{sy}", [(sx * hw_e(.2), sy * hw_e(.2), .2), (sx * hw_e(ZT + .1), sy * hw_e(ZT + .1), ZT + .1)], .085, C.STEEL_D, 8))
            P.append(bar(f"rust{sx}{sy}", [(sx * hw_e(.25), sy * hw_e(.25), .25), (sx * hw_e(.9), sy * hw_e(.9), .9)], .1, C.RUST_D, 6))

    pt = {"f": lambda u, z: (u * hw_e(z), hw_e(z), z), "b": lambda u, z: (u * hw_e(z), -hw_e(z), z),
          "r": lambda u, z: (hw_e(z), u * hw_e(z), z), "l": lambda u, z: (-hw_e(z), u * hw_e(z), z)}
    ties = (.9, 3.6, 6.0)
    for side, f in pt.items():
        for z in ties:
            P.append(bar(f"tie{side}{z}", [f(-1, z), f(1, z)], .05, C.STEEL_D, 4))
        for z0, z1 in zip(ties, ties[1:]):
            P.append(bar(f"da{side}{z0}", [f(-1, z0), f(1, z1)], .04, C.STEEL_D, 4))
            P.append(bar(f"db{side}{z0}", [f(1, z0), f(-1, z1)], .04, C.STEEL_D, 4))
            c = f(0, (z0 + z1) / 2)
            P.append(blk(f"gusset{side}{z0}", c, (.26, .07, .26) if side in "fb" else (.07, .26, .26), C.STEEL))

    # ladder on the back face, 0.5 m off the legs: rails to 7.4, rungs every 0.4 m, brackets to the ties
    LY = -1.45
    for x in (-.25, .25):
        P.append(blk(f"lrail{x}", (x, LY, 3.7), (.05, .08, 7.4), C.STEEL_D))
        for z in ties:
            P.append(C.beam(f"lbr{x}{z}", (x, -hw_e(z), z), (x, LY, z), .05, .05, C.STEEL_D, up=(1, 0, 0)))
    for k in range(17):
        P.append(blk(f"rung{k}", (0, LY, .35 + k * .4), (.5, .04, .04), C.STEEL_D))

    # platform 3.4 x 3.4, hatch, railing with a gap at the ladder
    P.append(blk("floor", (0, 0, ZF - .075), (3.4, 3.4, .15), C.STEEL_D))
    P.append(blk("hatch", (0, LY, ZF + .015), (.62, .44, .03), GLASS))
    E, RT, RM = 1.65, 7.4, 6.9
    posts = [(sx * E, sy * E) for sx in (-1, 1) for sy in (-1, 1)]
    posts += [(x, E) for x in (-.55, .55)] + [(x, -E) for x in (-.4, .4)] + [(sx * E, y) for sx in (-1, 1) for y in (-.55, .55)]
    for i, (x, y) in enumerate(posts):
        P.append(blk(f"rpost{i}", (x, y, (ZF + RT) / 2), (.06, .06, RT - ZF), FIELD))
    runs = [("x", E, -E, E), ("x", -E, -E, -.4), ("x", -E, .4, E), ("y", E, -E, E), ("y", -E, -E, E)]
    for k, (ax, off, a, b) in enumerate(runs):
        for nm, z, th in (("top", RT, .06), ("mid", RM, .05)):
            size = ((b - a), th, th) if ax == "x" else (th, (b - a), th)
            c = ((a + b) / 2, off, z) if ax == "x" else (off, (a + b) / 2, z)
            P.append(blk(f"rail{k}{nm}", c, size, FIELD))
        size = ((b - a), .03, .32) if ax == "x" else (.03, (b - a), .32)
        c = ((a + b) / 2, off, ZF + .16) if ax == "x" else (off, (a + b) / 2, ZF + .16)
        P.append(blk(f"kick{k}", c, size, FIELD))

    # cabin 2.4 x 2.4 x 2.2: three panes a side in dark glass with frames, one pane cracked
    ZC0, ZC1 = ZF, ZF + 2.2
    P.append(blk("cabin", (0, 0, (ZC0 + ZC1) / 2), (2.4, 2.4, 2.2), FIELD))
    for s in "fblr":
        wall(P, s, "glass", 0, 1.205, ZC0 + .95, ZC0 + 1.95, 2.0, .03, GLASS)
        wall(P, s, "sill", 0, 1.225, ZC0 + .88, ZC0 + .95, 2.1, .1, FIELD_D)
        wall(P, s, "head", 0, 1.22, ZC0 + 1.95, ZC0 + 2.02, 2.1, .08, FIELD_D)
        for u in (-.333, .333):
            wall(P, s, f"mull{u}", u, 1.215, ZC0 + .93, ZC0 + 1.97, .06, .06, FIELD_D)
    N, Tn = SIDES["l"]
    zc, uc = ZC0 + 1.45, -.667
    for k, (du, dz) in enumerate(((-.3, .4), (.28, .35), (-.2, -.4), (.3, -.3))):
        a = Vector((N[0] * 1.222 + Tn[0] * uc, N[1] * 1.222 + Tn[1] * uc, zc))
        b = Vector((N[0] * 1.222 + Tn[0] * (uc + du), N[1] * 1.222 + Tn[1] * (uc + du), zc + dz))
        P.append(C.beam(f"crack{k}", a, b, .018, .012, C.STEEL_L, up=(N[0], N[1], 0)))

    # hip roof with a short overhang
    P.append(loft("roof", [[Vector((sx * 1.45, sy * 1.45, ZC1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                           [Vector((sx * .12, sy * .12, ZC1 + .4)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], C.STEEL))

    # searchlight on the (+X, -Y) corner: arm and brace from the cabin wall, a post, a yoke and a 0.44 m drum
    LX, LYY = 1.65, -1.12
    P.append(C.beam("arm", (1.2, LYY, ZC1 - .35), (LX, LYY, ZC1 - .35), .08, .08, C.STEEL_D, up=(0, 1, 0)))
    P.append(C.beam("armbrace", (1.2, LYY, ZC1 - .75), (LX, LYY, ZC1 - .35), .06, .05, C.STEEL_D, up=(0, 1, 0)))
    P.append(blk("lpost", (LX, LYY, ZC1 - .1), (.08, .08, .5), C.STEEL_D))
    P.append(blk("yoke", (LX, LYY, ZC1 + .17), (.14, .3, .05), C.STEEL_D))
    P.append(C.drum("lamp", (LX, LYY - .25, ZC1 + .27), (LX, LYY + .25, ZC1 + .22), .22, C.STEEL_D, 8))
    P.append(C.drum("lens", (LX, LYY + .245, ZC1 + .22), (LX, LYY + .28, ZC1 + .215), .19, C.WHITE_L, 8))
    P.append(blk("lback", (LX, LYY - .3, ZC1 + .27), (.14, .1, .14), C.STEEL))
    return C.join_all("watchtower_east", P)


# ---------------------------------------------------------------- allied tower

def hw_a(z):
    """Half width of the allied tower's leg axes: 1.3 at the foot, 1.1 at the platform."""
    return 1.3 - .2 * z / 4.7


def sandbag(name, c, seed, L=.5, W=.3, H=.18):
    """A pillow of five-sided rings, fatter at the middle."""
    import random
    rnd = random.Random(seed)

    def ring(hx, hy, z):
        q = [(-hx, -hy * .6), (hx, -hy * .6), (hx * 1.05, hy * .5), (0, hy), (-hx * 1.05, hy * .5)]
        return [Vector((c[0] + x * rnd.uniform(.94, 1.04), c[1] + y * rnd.uniform(.94, 1.04), c[2] + z)) for x, y in q]
    return loft(name, [ring(L * .4, W * .4, 0), ring(L * .5, W * .5, H * .5), ring(L * .32, W * .32, H)], C.KHAKI)


def watchtower_allied():
    """Allied timber tower ~7.3 m: four 0.2 m legs splayed from 2.6 to 2.2 m, rails and X braces of grey boards on every side, a plank
    ladder on the back face, an open 2.6 m platform at 4.8 m with a plank railing (a few olive boards), a sandbag wall on the front
    edge and, on four 0.1 m posts 2.2 m above it, a light pitched corrugated roof (ridge along Y)."""
    P = []
    ZD = 4.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(blk(f"foot{sx}{sy}", (sx * 1.3, sy * 1.3, .075), (.4, .4, .15), C.CONCRETE))
            P.append(C.beam(f"leg{sx}{sy}", (sx * hw_a(.1), sy * hw_a(.1), .1), (sx * 1.1, sy * 1.1, ZD - .1), .2, .2, C.TIMBER, up=(0, 1, 0)))

    # girts and X braces on the outside of the legs (one diagonal in front of the other)
    O = .1
    gz = ((.75, .18), (4.45, .22))
    faces = {"f": (0, 1), "b": (0, -1), "l": (-1, 0), "r": (1, 0)}
    for side, (nx, ny) in faces.items():
        def at(u, z, off):
            h = hw_a(z) + off
            return (u * h * abs(ny) + nx * h, u * h * abs(nx) + ny * h, z) if True else None
        for z, h in gz:
            P.append(C.beam(f"girt{side}{z}", at(-1, z, O + .14), at(1, z, O + .14), h, .1, C.TIMBER_D, up=(1, 0, 0) if ny == 0 else (0, 1, 0)))
        z0, z1 = .85, 4.35
        P.append(C.beam(f"da{side}", at(-1, z0, O + .035), at(1, z1, O + .035), .13, .07, C.TIMBER, up=(nx, ny, 0)))
        P.append(C.beam(f"db{side}", at(1, z0, O + .105), at(-1, z1, O + .105), .13, .07, C.TIMBER_D, up=(nx, ny, 0)))

    # plank ladder on the back face near +X: rails, rungs, brackets to the girts
    for x in (.55, 1.0):
        a, b = (x, -(hw_a(.3) + .34), .3), (x, -(hw_a(5.75) + .34), 5.75)
        P.append(C.beam(f"lrail{x}", a, b, .08, .05, C.TIMBER, up=(1, 0, 0)))
        for z in (.75, 4.45):
            P.append(C.beam(f"lbr{x}{z}", (x, -(hw_a(z) + .2), z), (x, -(hw_a(z) + .34), z), .06, .05, C.TIMBER, up=(1, 0, 0)))
    for k in range(15):
        z = .35 + k * .36
        P.append(blk(f"rung{k}", (.775, -(hw_a(z) + .34), z), (.5, .05, .07), C.TIMBER_D))

    # platform, hatch
    P.append(blk("deck", (0, 0, ZD - .05), (2.6, 2.6, .1), C.TIMBER_D))
    P.append(blk("hatch", (.775, -1.1, ZD + .012), (.55, .4, .025), C.BLACK))

    # railing: corner posts, planks on the sides and back (gap at the ladder), two planks over the sandbags at the front
    RE = 1.24
    posts = [(sx * RE, sy * RE) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * RE, 0) for sx in (-1, 1)] + [(0, RE), (-.5, -RE), (.3, -RE)]
    for i, (x, y) in enumerate(posts):
        P.append(blk(f"rpost{i}", (x, y, ZD + .55), (.08, .08, 1.1), C.TIMBER_D))
    zs = (.2, .45, .7, .95)
    for k, z in enumerate(zs):
        col = C.GREEN if k == 2 else C.TIMBER
        for sx in (-1, 1):
            P.append(blk(f"side{sx}{k}", (sx * (RE + .06), 0, ZD + z), (.04, 2 * RE + .16, .2), col))
        P.append(blk(f"back{k}", (-.5, -(RE + .06), ZD + z), (1.6, .04, .2), col if k != 1 else C.GREEN))
        if k >= 2:
            P.append(blk(f"front{k}", (0, RE + .06, ZD + z), (2 * RE + .16, .04, .2), C.GREEN if k == 3 else C.TIMBER))
    # sandbags: three courses (5, 4, 5) inside the front rail
    n = 0
    for row, cnt in enumerate((5, 4, 5)):
        for j in range(cnt):
            x = (j - (cnt - 1) / 2) * .46
            P.append(sandbag(f"bag{n}", (x, 1.07, ZD + row * .18), 10 + n))
            n += 1

    # roof: posts, plates, king posts, ridge, knee braces, two corrugated sheets
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(blk(f"rp{sx}{sy}", (sx * 1.15, sy * 1.15, (ZD + 7.0) / 2), (.1, .1, 7.0 - ZD), C.TIMBER))
    for sy in (-1, 1):
        P.append(C.beam(f"plate{sy}", (-1.3, sy * 1.15, 6.97), (1.3, sy * 1.15, 6.97), .14, .08, C.TIMBER_D, up=(0, 1, 0)))
        P.append(blk(f"king{sy}", (0, sy * 1.15, 7.2), (.08, .08, .4), C.TIMBER))
    for sx in (-1, 1):
        P.append(C.beam(f"purlin{sx}", (sx * 1.15, -1.4, 7.0), (sx * 1.15, 1.4, 7.0), .1, .1, C.TIMBER_D, up=(1, 0, 0)))
        for sy in (-1, 1):
            P.append(C.beam(f"knx{sx}{sy}", (sx * 1.15, sy * 1.15, 6.4), (sx * .7, sy * 1.15, 6.95), .08, .05, C.TIMBER_D, up=(0, 1, 0)))
            P.append(C.beam(f"kny{sx}{sy}", (sx * 1.15, sy * 1.15, 6.4), (sx * 1.15, sy * .7, 6.95), .08, .05, C.TIMBER_D, up=(1, 0, 0)))
    P.append(blk("ridge", (0, 0, 7.38), (.1, 2.9, .08), C.TIMBER_D))
    L = math.hypot(1.5, .5)
    for sg in (-1, 1):
        d = Vector((sg * 1.5, -.5)) / L
        nrm = Vector((sg * .5, 1.5)) / L
        up, lo = [], []
        for i in range(13):
            p = Vector((0, 7.45)) + d * (i * L / 12) + nrm * (.035 * (i % 2))
            up.append(p)
            lo.append(p - nrm * .025)
        prof = up + lo[::-1]
        P.append(loft(f"roof{sg}", [[Vector((p.x, y, p.y)) for p in prof] for y in (-1.45, 1.45)], C.STEEL_L))
    return C.join_all("watchtower_allied", P)


MODELS = {"watchtower_east": watchtower_east, "watchtower_allied": watchtower_allied}


# ---------------------------------------------------------------- build

def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    ob.name = ob.data.name = out_id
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
