"""Builds the ammunition containers of catalog 7 (docs/art/prop-reference-prompts.md, "Catalog 7") from the designer's sheet:
ammo_crate_rifle, ammo_crate_large, ammo_can, ammo_crate_long, ammo_crate_grenade, ammo_crate_open, ammo_crate_shell, ammo_crate_broken.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_ammo.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, origin at the floor centre (footprint centred on x and y, lowest point on z = 0), +Y is the front (the hinge/latch
side, the stencil face), the long axis of a crate runs along X, Z up. Collision comes from the layout box.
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
import build_props_catalog as K  # noqa: E402  (also swaps C.render for the small-prop framing)
import prop_textures as T  # noqa: E402
from build_ak import obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = K.WORK

# skins: low contrast, name prefix tex_am_. Wood grain runs along the boards (few cells along, many across).
T.SKINS["tex_am_olive"] = ((118, 128, 84), (
    ((130, 140, 94), 0.30, 2, 50, 0.20), ((98, 108, 68), 0.22, 3, 40, -0.25), ((150, 126, 90), 0.05, 6, 20, -0.50)))
T.SKINS["tex_am_olive_worn"] = ((122, 130, 90), (
    ((134, 142, 102), 0.30, 2, 50, 0.20), ((102, 110, 72), 0.20, 3, 40, -0.25), ((150, 126, 92), 0.14, 5, 18, -0.55),
    ((120, 84, 54), 0.03, 7, 9, -0.50)))
T.SKINS["tex_am_grey"] = ((124, 134, 114), (
    ((136, 146, 126), 0.30, 2, 50, 0.20), ((104, 114, 96), 0.22, 3, 40, -0.25), ((150, 134, 104), 0.05, 6, 20, -0.50)))
T.SKINS["tex_am_dark"] = ((100, 110, 80), (
    ((112, 122, 90), 0.30, 2, 50, 0.20), ((78, 88, 58), 0.22, 3, 40, -0.25), ((140, 118, 86), 0.05, 6, 20, -0.50)))
T.SKINS["tex_am_tan"] = ((188, 164, 116), (
    ((200, 178, 130), 0.30, 2, 50, 0.20), ((154, 134, 94), 0.22, 3, 40, -0.25), ((128, 104, 74), 0.05, 6, 20, -0.50)))
T.SKINS["tex_am_steel"] = ((84, 88, 86), (
    ((98, 102, 100), 0.30, 3, 3, 0.20), ((68, 70, 68), 0.20, 4, 5, -0.20), ((120, 80, 52), 0.07, 6, 8, -0.50)))
T.SKINS["tex_am_can"] = ((112, 122, 82), (
    ((124, 134, 94), 0.30, 3, 3, 0.20), ((92, 102, 66), 0.20, 4, 4, -0.20), ((134, 88, 54), 0.07, 6, 8, -0.50),
    ((150, 104, 64), 0.02, 9, 9, -0.60)))
T.SKINS["tex_am_wood"] = ((158, 132, 96), (
    ((172, 146, 110), 0.30, 2, 60, 0.25), ((112, 92, 66), 0.22, 3, 46, -0.35), ((88, 70, 50), 0.04, 6, 20, -0.60)))
T.SKINS["tex_am_wood_pale"] = ((190, 164, 122), (
    ((204, 178, 134), 0.30, 2, 60, 0.25), ((140, 118, 86), 0.22, 3, 46, -0.35), ((110, 90, 64), 0.04, 6, 20, -0.60)))
T.SKINS["tex_am_wood_dark"] = ((114, 94, 70), (
    ((126, 106, 80), 0.30, 2, 60, 0.25), ((72, 58, 42), 0.22, 3, 46, -0.35), ((54, 44, 32), 0.04, 6, 20, -0.60)))

OLIVE, FIELD, KHAKI, GREEN = C.OLIVE, C.FIELD, C.KHAKI, C.GREEN
ROPE = (13, 1)
PALE = C.WHITE_L                                                                                # blank stencil patch
WOODS = [C.WOOD, C.WOOD_L, C.WOOD_D]
WOOD_SKINS = {C.WOOD: "tex_am_wood", C.WOOD_L: "tex_am_wood_pale", C.WOOD_D: "tex_am_wood_dark", C.STEEL_D: "tex_am_steel",
              C.STEEL: "tex_am_steel"}


def skins(paint, name, extra=None):
    d = dict(WOOD_SKINS)
    d[paint] = name
    d.update(extra or {})
    return d


SKIN_OF = {
    "ammo_crate_rifle": skins(OLIVE, "tex_am_olive"),
    "ammo_crate_large": skins(FIELD, "tex_am_grey"),
    "ammo_can": {OLIVE: "tex_am_can", C.STEEL_D: "tex_am_steel", C.STEEL: "tex_am_steel"},
    "ammo_crate_long": skins(KHAKI, "tex_am_tan", {OLIVE: "tex_am_olive"}),
    "ammo_crate_grenade": skins(GREEN, "tex_am_dark"),
    "ammo_crate_open": skins(OLIVE, "tex_am_olive"),
    "ammo_crate_shell": skins(FIELD, "tex_am_grey"),
    "ammo_crate_broken": skins(OLIVE, "tex_am_olive_worn"),
}


# ---------------------------------------------------------------- helpers

def bx(name, x0, x1, y0, y1, z0, z1, col):
    """A box given by its extents."""
    x0, x1, y0, y1, z0, z1 = *sorted((x0, x1)), *sorted((y0, y1)), *sorted((z0, z1))
    return C.block(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), col)


def piece(name, c, L, w, t, col, yaw=0, pitch=0, roll=0, taper=1.0, jit=.003, seed=0):
    """A board lying along X (length L, width w along Y, thickness t along Z) with nudged corners, turned by roll (about X, 90 stands
    it on its edge so the width runs up), pitch (about Y, positive drops the +X end) and yaw (about Z), then moved to c.
    taper < 1 narrows the +X end to a splintered point."""
    rnd = random.Random(seed)
    m = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ").to_matrix()
    rings = []
    for x, k in ((-L / 2, 1.0), (L / 2, taper)):
        ring = []
        for qy, qz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = Vector((x, qy * w / 2 * k, qz * t / 2 * (.5 + .5 * k)))
            if jit:
                p += Vector((rnd.uniform(-jit, jit), rnd.uniform(-jit, jit), rnd.uniform(-jit, jit)))
            ring.append(m @ p + Vector(c))
        rings.append(ring)
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, col)


def ground(ob):
    """Lowers or lifts a finished object so that its lowest point sits on z = 0."""
    lo = min(v.co.z for v in ob.data.vertices)
    ob.data.transform(__import__("mathutils").Matrix.Translation((0, 0, -lo)))


def latch(x, yf, zb, top, n="lat", w=.014):
    """A steel latch on the front face: a plate on the body, a hasp flap on the lid edge and a pin."""
    return [bx(n + "p", x - w, x + w, yf - .004, yf + .003, zb - .065, zb - .012, C.STEEL_D),
            bx(n + "h", x - w * .8, x + w * .8, yf, yf + .008, zb - .015, top - .004, C.STEEL_D),
            bx(n + "k", x - w * .5, x + w * .5, yf + .008, yf + .013, zb - .05, zb - .03, C.STEEL_L)]


def rope_loop(s, hx, zc, n="rope", r=.0085, half=.05, out=.065):
    """A rope handle: a loop sticking out of the end face at s * hx, sagging a little (1.7 cm thick)."""
    ys = (-half * .9, -half, -half * .65, 0, half * .65, half, half * .9)
    xs = (hx - .012, hx + .022, hx + out * .85, hx + out, hx + out * .85, hx + .022, hx - .012)
    zs = (0, 0, -.006, -.016, -.006, 0, 0)
    return tube_path(n, [(s * x, y, zc + z) for x, y, z in zip(xs, ys, zs)], r, ROPE, 4)


def wood_crate(L, W, H, lid_t, nslat, paint, t=.014, planks=3, battens=(), bat_col=None, latches=(), hinges=(), stencil=None,
               ropes=False, posts=0.0, lid=True, bat_w=.035):
    """A slatted wooden crate L x W x H (x, y, z) standing on the floor: a dark core, nslat boards on each side and end with small
    gaps, optional corner posts, a lid of planks lying along X (z from H - lid_t) with battens across it, latches on the
    front (+Y) and hinges at the back, a blank pale stencil patch on the front and rope handles on the ends. Returns the parts."""
    hx, hy = L / 2, W / 2
    zb = H - lid_t
    bt = .008 if battens else 0.0
    top = H - bt
    g = .004
    P = [bx("core", -hx + t, hx - t, -hy + t, hy - t, 0, zb, C.WOOD_D)]
    sh = (zb - g * (nslat - 1)) / nslat
    for k in range(nslat):
        z0 = k * (sh + g)
        for s in (-1, 1):
            P.append(bx(f"ls{k}{s}", -hx, hx, s * (hy - t), s * hy, z0, z0 + sh, paint))
            P.append(bx(f"es{k}{s}", s * (hx - t), s * hx, -hy + t, hy - t, z0, z0 + sh, paint))
    if posts:
        for sx in (-1, 1):
            for sy in (-1, 1):
                P.append(bx(f"post{sx}{sy}", sx * (hx - posts), sx * (hx + .003), sy * (hy - posts), sy * (hy + .003), 0, zb, paint))
    if lid:
        w = (W + .008 - g * (planks - 1)) / planks
        for i in range(planks):
            y0 = -hy - .004 + i * (w + g)
            P.append(bx(f"lid{i}", -hx - .004, hx + .004, y0, y0 + w, zb, top, paint))
        for i, x in enumerate(battens):
            P.append(bx(f"bat{i}", x - bat_w / 2, x + bat_w / 2, -hy - .004, hy + .004, top, H, bat_col or paint))
    for i, x in enumerate(latches):
        P += latch(x, hy + .004, zb, top, f"lat{i}")
    for i, x in enumerate(hinges):
        P.append(bx(f"hinge{i}", x - .02, x + .02, -hy - .011, -hy - .004, zb - .025, zb + .02, C.STEEL_D))
    if stencil:
        sx, sw, shh = stencil
        P.append(bx("stencil", sx - sw / 2, sx + sw / 2, hy, hy + .003, zb * .42 - shh / 2, zb * .42 + shh / 2, PALE))
    if ropes:
        for s in (-1, 1):
            P.append(rope_loop(s, hx, zb * .55, f"rope{s}"))
    return P


# ---------------------------------------------------------------- the models

def ammo_crate_rifle():
    """Rifle ammunition crate 0.5 x 0.3 x 0.2 (+ rope loops on the ends): olive slatted box, a three-plank lid with two battens, two
    latches on the front, two hinges at the back, a pale stencil patch and a rope handle on each end."""
    P = wood_crate(.5, .3, .2, .04, 2, OLIVE, battens=(-.19, .19), latches=(-.13, .13), hinges=(-.13, .13),
                   stencil=(0, .1, .055), ropes=True)
    return C.join_all("ammo_crate_rifle", P)


def ammo_crate_large():
    """Large wooden crate 0.8 x 0.4 x 0.3: grey-green boards, steel caps on the bottom corners, steel end handles, two steel latch
    straps on the front, and a plank lid with steel straps and corner caps hinged at the back and propped ajar by 9 degrees."""
    L, W, H, lt = .8, .4, .3, .035
    hx, hy = L / 2, W / 2
    zb = H - lt
    P = wood_crate(L, W, H, lt, 2, FIELD, t=.016, lid=False, hinges=(-.25, .25), stencil=(0, .16, .1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(bx(f"foot{sx}{sy}", sx * (hx - .055), sx * (hx + .004), sy * (hy - .055), sy * (hy + .004), 0, .07, C.STEEL))
        zc = zb * .55
        P.append(bx(f"hstub{sx}a", sx * hx, sx * (hx + .03), -.075, -.065, zc - .005, zc + .005, C.STEEL_D))
        P.append(bx(f"hstub{sx}b", sx * hx, sx * (hx + .03), .065, .075, zc - .005, zc + .005, C.STEEL_D))
        P.append(bx(f"hgrip{sx}", sx * (hx + .02), sx * (hx + .032), -.075, .075, zc - .007, zc + .007, C.STEEL_D))
        P.append(bx(f"strap{sx}", sx * .26 - .02, sx * .26 + .02, hy, hy + .005, .07, zb - .01, C.STEEL_D))
        P.append(bx(f"catch{sx}", sx * .26 - .01, sx * .26 + .01, hy + .005, hy + .013, zb - .08, zb - .06, C.STEEL_L))
    lp = []                                                                                     # the lid, hinge line at the origin
    n, g = 4, .004
    w = (W + .008 - g * (n - 1)) / n
    for i in range(n):
        y0 = -.004 + i * (w + g)
        lp.append(bx(f"lid{i}", -hx - .004, hx + .004, y0, y0 + w, 0, lt, FIELD))
    for sx in (-1, 1):
        lp.append(bx(f"lstrap{sx}", sx * .26 - .02, sx * .26 + .02, -.004, W + .004, lt, lt + .006, C.STEEL_D))
        lp.append(bx(f"hasp{sx}", sx * .26 - .013, sx * .26 + .013, W + .004, W + .011, -.03, lt - .003, C.STEEL_D))
        lp.append(bx(f"lcap{sx}", sx * (hx + .004), sx * (hx - .05), W + .004, W - .05, 0, lt + .006, C.STEEL))
    P.append(K.group(lp, "lid", pos=(0, -hy, zb), rot=(9, 0, 0)))
    return C.join_all("ammo_crate_large", P)


def ammo_can():
    """Steel ammo can 0.3 x 0.15 x 0.2: a chamfered olive box with a pressed seam where the lid sits, a pressed diagonal rib on each
    broad side, a folding wire handle on top in two brackets between two stacking ribs, and a lever latch on the front."""
    rings = [K.rr_ring(.142, .067, 0, .014), K.rr_ring(.15, .075, .01, .016), K.rr_ring(.15, .075, .146, .016),
             K.rr_ring(.146, .071, .149, .014), K.rr_ring(.153, .078, .153, .016), K.rr_ring(.153, .078, .17, .016),
             K.rr_ring(.144, .069, .176, .014)]
    P = [K.ring_loft("body", rings, OLIVE)]
    for s in (-1, 1):
        y = s * (.075 + .004)
        P.append(C.beam(f"rib{s}", (-.09, y, .125), (.09, y, .03), .026, .02, OLIVE, up=(0, 1, 0)))
        P.append(bx(f"stack{s}", -.055, .055, s * .045 - .006, s * .045 + .006, .176, .18, OLIVE))
    for sx in (-1, 1):
        P.append(bx(f"bracket{sx}", sx * .05 - .007, sx * .05 + .007, -.014, .014, .176, .19, C.STEEL_D))
    P.append(tube_path("handle", [(-.05, 0, .184), (-.05, 0, .2), (.05, 0, .2), (.05, 0, .184)], .005, C.STEEL_D, 4))
    P.append(bx("latch_plate", .149, .157, -.02, .02, .1, .158, C.STEEL_D))
    P.append(bx("latch_lever", .157, .163, -.014, .014, .15, .172, C.STEEL_D))
    return C.join_all("ammo_can", P)


def ammo_crate_long():
    """Long mortar crate 1.0 x 0.3 x 0.25: tan boards with olive battens across the lid, two latches on the front, two hinges, a rope
    handle at each end and a pale stencil patch."""
    P = wood_crate(1.0, .3, .25, .04, 2, KHAKI, t=.016, battens=(-.38, .38), bat_col=OLIVE, latches=(-.28, .28),
                   hinges=(-.28, .28), stencil=(0, .16, .06), ropes=True)
    return C.join_all("ammo_crate_long", P)


def ammo_crate_grenade():
    """Grenade box 0.35 x 0.25 x 0.2: dark olive frame of four corner posts with boards between them, a two-plank lid, one wire catch
    in the middle of the front and two hinges, with a pale stencil patch to the left of the catch."""
    L, W, H, lt = .35, .25, .2, .035
    hx, hy = L / 2, W / 2
    zb = H - lt
    P = wood_crate(L, W, H, lt, 2, GREEN, planks=2, posts=.026, battens=(-.11, .11), hinges=(-.09, .09), stencil=(-.095, .1, .06))
    P.append(bx("catch_plate", .01 - .025, .01 + .025, hy, hy + .006, zb - .09, zb - .02, C.STEEL_D))
    P.append(bx("catch_staple", .01 - .02, .01 + .02, hy + .004, hy + .014, zb + .004, zb + .03, C.STEEL_D))
    P.append(tube_path("wire", [(.01, hy + .012, zb - .08), (.01, hy + .03, zb - .06), (.01, hy + .032, zb), (.01, hy + .02, zb + .022)], .005,
                       C.STEEL_L, 4))
    return C.join_all("ammo_crate_grenade", P)


def ammo_crate_open():
    """Open empty crate 0.6 x 0.36 x 0.22: olive outside and raw wood inside (boards with gaps, four corner posts, a floor, two
    partitions across it), a rope handle on each end, and its lid lying beside it, tilted, with two battens."""
    L, W, H, t, g = .6, .36, .22, .015, .004
    hx, hy = L / 2, W / 2
    sh = (H - g) / 2
    P = [bx("floor", -hx + t, hx - t, -hy + t, hy - t, 0, t, C.WOOD)]
    for k in range(2):
        z0 = k * (sh + g)
        for s in (-1, 1):
            P.append(bx(f"ls{k}{s}", -hx, hx, s * (hy - t), s * hy, z0, z0 + sh, C.WOOD))
            P.append(bx(f"es{k}{s}", s * (hx - t), s * hx, -hy + t, hy - t, z0, z0 + sh, C.WOOD))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(bx(f"post{sx}{sy}", sx * (hx - t - .022), sx * (hx - t), sy * (hy - t - .022), sy * (hy - t), 0, H, C.WOOD_L))
    for sx in (-1, 1):
        P.append(bx(f"part{sx}", sx * .105 - .006, sx * .105 + .006, -hy + t, hy - t, t, H - .03, C.WOOD_L))
    body = C.join_all("body", P)

    def outer(f):                                                                               # olive on the outside faces only
        n, c = f.normal, f.center
        if (abs(n.y) > .9 and abs(c.y) > hy - .002) or (abs(n.x) > .9 and abs(c.x) > hx - .002):
            return OLIVE
        return None
    K.paint(body, outer)
    parts = [body] + [rope_loop(s, hx, H * .55, f"rope{s}") for s in (-1, 1)]
    parts.append(bx("stencil", -.1, .1, hy, hy + .003, .07, .15, PALE))
    lp = []                                                                                     # the lid, lying face up, local origin at its centre
    w = (W + .008 - 2 * g) / 3
    for i in range(3):
        lp.append(bx(f"lid{i}", -hx - .004, hx + .004, -hy - .004 + i * (w + g), -hy - .004 + i * (w + g) + w, 0, .03, OLIVE))
    for sx in (-1, 1):
        lp.append(bx(f"bat{sx}", sx * .19 - .0175, sx * .19 + .0175, -hy - .004, hy + .004, .03, .038, OLIVE))
    lid = K.group(lp, "lid", pos=(hx + .075 + .33, -.05, .05), rot=(6, -4, 15))
    ground(lid)
    parts.append(lid)
    return C.join_all("ammo_crate_open", parts)


def ammo_crate_shell():
    """Tall shell crate 0.4 x 0.4 x 0.8 standing: grey-green upright boards on every side (two per face), a two-plank lid, steel
    caps on all eight corners, a latch on the front with a pale stencil patch, and a lifting rope arching over the top."""
    hx = hy = .2
    t, zb, lt = .016, .70, .02
    top = zb + lt
    P = [bx("core", -hx + t, hx - t, -hy + t, hy - t, 0, zb, C.WOOD_D)]
    for s in (-1, 1):
        for a, b in ((-hx, -.002), (.002, hx)):
            P.append(bx(f"fb{s}{a}", a, b, s * (hy - t), s * hy, 0, zb, FIELD))
        for a, b in ((-hy + t, -.002), (.002, hy - t)):
            P.append(bx(f"eb{s}{a}", s * (hx - t), s * hx, a, b, 0, zb, FIELD))
        P.append(bx(f"lid{s}", -hx - .003, hx + .003, min(s * .002, s * (hy + .003)), max(s * .002, s * (hy + .003)), zb, top, FIELD))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, z1 in ((0, .07), (top - .07, top)):
                P.append(bx(f"cap{sx}{sy}{z0}", sx * (hx - .05), sx * (hx + .004), sy * (hy - .05), sy * (hy + .004), z0, z1, C.STEEL))
    P += latch(0, hy + .003, zb, top, "lat", w=.024)
    for sx in (-1, 1):
        for z in (.12, .5):
            P.append(bx(f"strap{sx}{z}", sx * .17 - .035, sx * .17 + .035, hy, hy + .005, z, z + .035, C.STEEL_D))
    P.append(bx("stencil", -.08, .08, hy, hy + .003, .22, .34, PALE))
    for sx in (-1, 1):
        P.append(bx(f"eye{sx}", sx * .07 - .018, sx * .07 + .018, -.018, .018, top, top + .012, C.STEEL_D))
    arc = [(-.07, 0, top + .004), (-.07, 0, top + .03), (-.04, 0, top + .062), (0, 0, top + .078), (.04, 0, top + .062), (.07, 0, top + .03),
           (.07, 0, top + .004)]
    P.append(tube_path("lift_rope", arc, .0085, ROPE, 4))
    return C.join_all("ammo_crate_shell", P)


def ammo_crate_broken():
    """Wrecked crate about 0.6 x 0.36 x 0.26, three boards high: four corner posts (one snapped short, one leaning out) and two cleats
    on the front and back, the back with its middle board split, the front with its middle board snapped (the right half hanging up
    diagonally) and the top board stubs, the -X end with a cracked top board, the +X end collapsed (a board leaning out, two on the
    floor outside), a cracked floor, and two splintered lid boards fallen inside."""
    P = []
    zs = (.042, .129, .216)                                                                     # board centres, boards 0.08 wide
    # frame posts and cleats
    P.append(solid("post_bl", (-.28, -.16, .13), (.035, .035, .26), C.WOOD_D, jit=.002, seed=1))
    P.append(solid("post_fl", (-.28, .16, .13), (.035, .035, .26), C.WOOD_D, jit=.002, seed=2))
    P.append(solid("post_br", (.31, -.16, .125), (.035, .035, .26), C.WOOD_D, rot=(0, 16, 0), jit=.002, seed=3))
    P.append(solid("post_fr", (.28, .16, .06), (.035, .035, .12), C.WOOD_D, rot=(6, -4, 0), taper=.45, jit=.003, seed=4))
    P.append(solid("cleat_f", (-.12, .1905, .13), (.045, .012, .26), C.WOOD_L, jit=.002, seed=5))
    P.append(solid("cleat_b", (-.12, -.1905, .13), (.045, .012, .26), C.WOOD_L, jit=.002, seed=6))
    P.append(solid("cleat_b2", (.17, -.1905, .13), (.045, .012, .26), C.WOOD_L, jit=.002, seed=7))
    # floor, cracked
    P.append(piece("floor_a", (0, -.085, .01), .58, .165, .02, C.WOOD_D, jit=.002, seed=8))
    P.append(piece("floor_b", (-.14, .085, .01), .3, .165, .02, C.WOOD_D, jit=.002, seed=9))
    P.append(piece("floor_c", (.17, .09, .013), .26, .16, .02, C.WOOD_D, yaw=-4, taper=.6, jit=.004, seed=10))
    # back wall: bottom board whole, middle split in two, top whole and a little crooked
    P.append(piece("back_0", (0, -.1775, zs[0]), .6, .08, .015, OLIVE, roll=90, jit=.002, seed=11))
    P.append(piece("back_1a", (-.13, -.1775, zs[1]), .34, .08, .015, C.WOOD, roll=90, taper=.55, jit=.003, seed=12))
    P.append(piece("back_1b", (.19, -.178, zs[1] - .004), .22, .08, .015, C.WOOD, roll=90, pitch=5, jit=.003, seed=13))
    P.append(piece("back_2", (0, -.1775, zs[2]), .6, .08, .015, C.WOOD_L, roll=90, pitch=1.5, jit=.002, seed=14))
    # front wall: bottom board whole, middle snapped (left stub, right half hanging up diagonally), top board stubs
    P.append(piece("front_0", (0, .1775, zs[0]), .6, .08, .015, C.WOOD_L, roll=90, jit=.002, seed=15))
    P.append(piece("front_1a", (-.16, .1775, zs[1]), .28, .08, .015, OLIVE, roll=90, taper=.5, jit=.003, seed=16))
    P.append(piece("front_1b", (.13, .187, .168), .34, .08, .015, C.WOOD, roll=90, pitch=-24, taper=.5, jit=.003, seed=17))
    P.append(piece("front_2a", (-.2, .1775, zs[2]), .2, .08, .015, C.WOOD, roll=90, taper=.4, jit=.003, seed=18))
    P.append(piece("front_2b", (.22, .18, zs[2] - .01), .1, .08, .015, C.WOOD_L, roll=90, pitch=10, taper=.3, jit=.003, seed=19))
    # the -X end: bottom board whole, middle whole, top cracked
    P.append(piece("endl_0", (-.2975, 0, zs[0]), .32, .08, .015, C.WOOD_L, roll=90, yaw=90, jit=.002, seed=20))
    P.append(piece("endl_1", (-.2975, 0, zs[1]), .32, .08, .015, C.WOOD, roll=90, yaw=90, jit=.002, seed=21))
    P.append(piece("endl_2a", (-.2975, -.08, zs[2]), .17, .08, .015, C.WOOD_L, roll=90, yaw=94, jit=.003, seed=22))
    P.append(piece("endl_2b", (-.298, .09, zs[2] - .004), .13, .08, .015, C.WOOD_L, roll=90, yaw=-86, taper=.5, jit=.003, seed=23))
    # the +X end: collapsed, the bottom board leaning out, the others lying on the floor outside
    P.append(piece("endr_0", (.335, 0, .035), .32, .08, .015, OLIVE, roll=65, yaw=90, jit=.003, seed=24))
    P.append(piece("endr_1", (.43, -.05, .008), .3, .08, .015, C.WOOD, yaw=80, jit=.003, seed=25))
    P.append(piece("endr_2", (.5, .07, .008), .3, .08, .015, C.WOOD_L, yaw=96, jit=.003, seed=26))
    # lid boards fallen inside
    P.append(piece("lid_a", (-.02, -.02, .1), .5, .105, .018, C.WOOD, yaw=16, pitch=-14, jit=.004, seed=27))
    P.append(piece("lid_b", (.1, .07, .04), .3, .105, .018, C.WOOD_L, yaw=-24, taper=.4, jit=.004, seed=28))
    return C.join_all("ammo_crate_broken", P)


MODELS = {
    "ammo_crate_rifle": ammo_crate_rifle, "ammo_crate_large": ammo_crate_large, "ammo_can": ammo_can,
    "ammo_crate_long": ammo_crate_long, "ammo_crate_grenade": ammo_crate_grenade, "ammo_crate_open": ammo_crate_open,
    "ammo_crate_shell": ammo_crate_shell, "ammo_crate_broken": ammo_crate_broken,
}


# ---------------------------------------------------------------- build

def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    K.recentre(ob)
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
