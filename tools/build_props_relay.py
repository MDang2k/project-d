"""Builds the Border Strip landmarks (docs/superpowers/specs/art/props-common-set-design.md) from the designer's sheets:
water_tower (Allied riveted steel tank on six lattice legs), radio_mast (24 m red/white lattice mast with three guy cables) and
relay_hut (concrete equipment hut of the signals relay hill).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_relay.py -- [id ...]
With no ids all three are built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, origin at the floor centre of the footprint (mast: centre of the mast foot), lowest point z = 0. Front = +Y.
water_tower: six legs on a hexagon with vertices on the X axis; the ladder climbs the +X leg (up to the catwalk, on to the roof).
radio_mast: triangle with vertices toward +Y, 210 and 330 degrees (the guys run out along them); the ladder is on the -Y face.
relay_hut: long axis along Y, door and steps on the +Y short side, cable tray and rain pipe on the rear (-Y) end, vents on the
long (+-X) sides.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# skins registered here (tools/prop_textures.py is not edited): name -> (base rgb, ((stain rgb, share, cells u, cells v, rise), ...))
T.SKINS["tex_rl_tank"] = ((152, 164, 154), (
    ((162, 174, 164), 0.30, 3, 3, 0.20), ((138, 150, 140), 0.22, 4, 4, -0.20), ((150, 112, 84), 0.05, 2, 14, -0.40),
    ((146, 156, 146), 0.20, 2, 18, 0.25)))
T.SKINS["tex_rl_frame"] = ((112, 124, 116), (
    ((122, 134, 126), 0.30, 3, 3, 0.20), ((100, 110, 104), 0.22, 4, 4, -0.20), ((132, 92, 68), 0.06, 2, 10, -0.40)))
T.SKINS["tex_rl_concrete"] = ((176, 174, 166), (
    ((182, 180, 172), 0.30, 2, 18, 0.30), ((164, 162, 154), 0.22, 3, 3, -0.15), ((142, 130, 118), 0.04, 12, 2, -0.40),
    ((130, 142, 118), 0.012, 5, 5, 0.0)))
T.SKINS["tex_rl_concrete_d"] = ((146, 144, 136), (
    ((154, 152, 144), 0.30, 3, 3, 0.20), ((130, 128, 120), 0.22, 4, 4, -0.20), ((118, 108, 98), 0.04, 12, 2, -0.40)))
T.SKINS["tex_rl_red"] = ((176, 62, 50), (
    ((188, 78, 62), 0.30, 3, 3, 0.20), ((152, 52, 42), 0.20, 4, 4, -0.20), ((178, 150, 130), 0.03, 2, 10, -0.40)))
T.SKINS["tex_rl_white"] = ((214, 210, 198), (
    ((226, 222, 210), 0.30, 3, 3, 0.20), ((190, 186, 174), 0.20, 4, 4, -0.20), ((166, 124, 98), 0.04, 2, 12, -0.40)))
T.SKINS["tex_rl_door"] = ((104, 122, 134), (
    ((116, 134, 146), 0.30, 3, 3, 0.20), ((92, 108, 120), 0.20, 4, 4, -0.20), ((138, 104, 80), 0.05, 3, 10, -0.40)))

SKIN_OF = {
    "water_tower": {C.STEEL: "tex_rl_tank", C.STEEL_D: "tex_rl_frame", C.CONCRETE: "tex_rl_concrete"},
    "radio_mast": {C.RED: "tex_rl_red", C.WHITE: "tex_rl_white", C.CONCRETE: "tex_rl_concrete", C.STEEL_D: "tex_rl_frame"},
    "relay_hut": {C.CONCRETE: "tex_rl_concrete", C.CONCRETE_L: "tex_rl_concrete", C.CONCRETE_D: "tex_rl_concrete_d",
                  C.STEEL: "tex_rl_door", C.STEEL_D: "tex_rl_frame"},
}


# ---------------------------------------------------------------- helpers

def blk(name, c, size, color):
    return C.block(name, c, size, color)


def bar(name, pts, r, color, sides=4):
    return tube_path(name, pts, r, color, sides)


def polar(r, deg, z):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a), z)


def ring_loft(name, rings, color, caps=True):
    bm = bmesh.new()
    skin(bm, rings, caps=caps)
    return obj(name, bm, color)


def band(name, r, z0, z1, sides, color):
    """An open ring (no caps) round a vertical axis: a rivet seam on a tank."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    return ring_loft(name, [[Vector((math.cos(a) * r, math.sin(a) * r, z)) for a in ang] for z in (z0, z1)], color, caps=False)


def lathe(name, prof, sides, color, c=(0, 0, 0)):
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    return ring_loft(name, [[Vector((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + z)) for a in ang] for r, z in prof], color)


def place(o, M):
    o.data.transform(M)
    return o


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- water tower

R0, R1, ZB, ZT = 3.0, 2.25, .3, 11.3         # leg axis radius at the foot / under the tank, foot and top heights
CAT_Z = 11.5                                  # catwalk deck top


def wt_r(z):
    return lerp(R0, R1, (z - ZB) / (ZT - ZB))


def wt_leg(i, z):
    return polar(wt_r(z), 60 * i, z)


def water_tower():
    """Riveted steel water tower ~16 m: six inward leaning legs on concrete feet (6 m across at the foot, 4.5 m under the tank), X
    bracing in three bays between four ring beams, a 5 m tank with a dished underside, three rivet seams and a shallow conical roof
    (hatch, apex boss), a 12-sided ring catwalk with railing at 11.5 m, a central riser pipe with a valve wheel on a base slab, and a
    ladder with safety hoops up the +X leg to the catwalk and on up the tank to a hoop over the roof edge."""
    P = []
    # feet and legs
    for i in range(6):
        a = 60 * i
        P.append(solid(f"foot{i}", polar(R0 + .05, a, .2), (.9, .9, .4), C.CONCRETE, rot=(0, 0, a)))
        P.append(bar(f"leg{i}", [wt_leg(i, ZB), wt_leg(i, ZT + .15)], .13, C.STEEL_D, 6))
    # ring beams and X bracing
    levels = (.9, 4.5, 7.9, 11.0)
    for j, z in enumerate(levels):
        for i in range(6):
            P.append(bar(f"ring{j}_{i}", [wt_leg(i, z), wt_leg((i + 1) % 6, z)], .075, C.STEEL_D, 4))
    for j, (z0, z1) in enumerate(zip(levels, levels[1:])):
        for i in range(6):
            k = (i + 1) % 6
            P.append(bar(f"xa{j}_{i}", [wt_leg(i, z0), wt_leg(k, z1)], .05, C.STEEL_D, 3))
            P.append(bar(f"xb{j}_{i}", [wt_leg(k, z0), wt_leg(i, z1)], .05, C.STEEL_D, 3))
    # riser pipe on a base slab, flanges, valve with a hand wheel facing +Y
    P.append(lathe("slab", [(1.15, 0), (1.15, .3)], 12, C.CONCRETE))
    P.append(lathe("riser", [(.3, .3), (.3, 4.4), (.44, 4.4), (.44, 4.58), (.3, 4.58), (.3, 8.2), (.44, 8.2), (.44, 8.38), (.3, 8.38),
                             (.3, 10.5)], 10, C.STEEL_L))
    P.append(lathe("riser_foot", [(.5, .3), (.5, .5), (.3, .5)], 10, C.STEEL_L))
    P.append(blk("valve", (0, .3, 1.7), (.5, .42, .42), C.STEEL_D))
    P.append(bar("stem", [(0, .5, 1.7), (0, .95, 1.7)], .035, C.STEEL_D, 4))
    wheel = [(.3 * math.cos(math.radians(a)), .95, 1.7 + .3 * math.sin(math.radians(a))) for a in range(0, 361, 45)]
    P.append(bar("wheel", wheel, .03, C.RED, 4))
    P.append(blk("spoke_h", (0, .95, 1.7), (.6, .035, .035), C.RED))
    P.append(blk("spoke_v", (0, .95, 1.7), (.035, .035, .6), C.RED))

    # tank: dished underside, 14-sided wall, eaves lip, shallow cone roof, seams, apex boss, hatch
    P.append(lathe("tank", [(.02, 10.35), (.9, 10.4), (1.6, 10.7), (2.1, 11.15), (2.42, 11.5), (2.5, 11.65), (2.5, 14.7), (2.62, 14.7),
                            (.3, 15.4), (.02, 15.4)], 14, C.STEEL))
    for z in (12.75, 13.7, 14.45):
        P.append(band(f"seam{z}", 2.56, z, z + .14, 14, C.STEEL_D))
    P.append(lathe("boss", [(.32, 15.35), (.32, 15.6), (.12, 15.62)], 8, C.STEEL_D))
    hatch = C.block("hatch", (0, 0, 0), (.6, .5, .14), C.STEEL_D)
    place(hatch, Matrix.Translation((1.25, -.95, 15.2)) @ Matrix.Rotation(math.radians(-22), 4, "Z"))
    P.append(hatch)

    # catwalk: 12 sectors (the one at +X left out for the ladder), posts on the sector corners, two rails
    N = 12
    r_in, r_out = 2.2, 3.2
    for i in range(N):
        if i == 0:
            continue
        a0, a1 = 30 * i - 15, 30 * i + 15
        quad = lambda z: [polar(r_in, a0, z), polar(r_out, a0, z), polar(r_out, a1, z), polar(r_in, a1, z)]
        P.append(ring_loft(f"deck{i}", [quad(CAT_Z - .12), quad(CAT_Z)], C.STEEL_D))
    RP = r_out - .06
    for i in range(N):
        a = 30 * i + 15
        P.append(blk(f"post{i}", (*polar(RP, a, 0)[:2], CAT_Z + .52), (.07, .07, 1.04), C.STEEL_L))
    for i in range(N):
        if i == 0:
            continue
        a0, a1 = 30 * i - 15, 30 * i + 15
        P.append(bar(f"rtop{i}", [polar(RP, a0, CAT_Z + 1.04), polar(RP, a1, CAT_Z + 1.04)], .04, C.STEEL_L, 4))
        P.append(bar(f"rmid{i}", [polar(RP, a0, CAT_Z + .55), polar(RP, a1, CAT_Z + .55)], .03, C.STEEL_L, 3))
    # struts from the catwalk rim down to the legs
    for i in range(6):
        P.append(bar(f"strut{i}", [wt_leg(i, 10.7), polar(r_out - .15, 60 * i, CAT_Z - .12)], .05, C.STEEL_D, 3))

    # ladder up the +X leg: slanted to the catwalk gap, then vertical up the tank, hoop over the roof edge
    def lx(z):
        return (wt_r(z) + .5) if z <= 11.5 else lerp(wt_r(11.5) + .5, 2.75, min(1, (z - 11.5) / 1.0))

    pts = [2.5, 11.5, 12.5, 15.4]
    for y in (-.25, .25):
        P.append(bar(f"lrail{y}", [(lx(z), y, z) for z in pts], .035, C.STEEL_L, 4))
    P.append(bar("hoop_top", [(2.75, -.25, 15.4), (2.75, -.25, 15.78), (2.75, .25, 15.78), (2.75, .25, 15.4)], .035, C.STEEL_L, 4))
    z = 2.8
    while z < 15.2:
        if not 11.4 < z < 11.8:
            P.append(blk(f"rung{z:.1f}", (lx(z), 0, z), (.04, .5, .04), C.STEEL_L))
        z += .7
    for z in (5.0, 6.8, 8.6, 10.4):
        xc = lx(z)
        P.append(bar(f"cage{z}", [(xc, -.27, z), (xc + .5, -.27, z), (xc + .5, .27, z), (xc, .27, z)], .02, C.STEEL_L, 4))
    for z in (4.5, 7.9, 11.0):                      # brackets from the leg to the ladder rails
        for y in (-.25, .25):
            P.append(bar(f"lbr{z}{y}", [(wt_r(z), y * .3, z), (lx(z), y, z)], .03, C.STEEL_D, 3))
    return C.join_all("water_tower", P)


# ---------------------------------------------------------------- radio mast

M_BOT, M_TOP, M_H = .462, .231, 23.7            # circumradius at z=0 and z=24 (0.8 m / 0.4 m a side), height of the lattice
ZF = .35                                        # concrete foot top
MZ = (ZF, 3, 6, 9, 12, 15, 18, 21, M_H)         # band boundaries: eight bands, red first


def m_r(z):
    return lerp(M_BOT, M_TOP, z / 24.0)


def m_leg(k, z, off=0.0):
    return polar(m_r(z) + off, 90 + 120 * k, z)


def dish(name, r, depth, color, sides=8):
    """A shallow parabolic dish with its axis along +Z, rim at z = 0."""
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    rings = [[Vector((math.cos(a) * rho, math.sin(a) * rho, -depth * (1 - (rho / r) ** 2))) for a in ang] for rho in (.06, r * .55, r)]
    return ring_loft(name, rings, color)


def radio_mast():
    """Red/white lattice mast 24 m: three 0.8 m (base) to 0.4 m (top) legs in eight 3 m bands, X bracing and a ring of bars at every
    band boundary, concrete foot with a cable cabinet, a ladder on the -Y face, a hexagonal railed platform at 20 m, two panel
    antennas, a dish and a red lamp on top, and three guy cables from 16 m to concrete anchors 9 m out along the leg directions."""
    P = []
    P.append(blk("foot", (0, 0, ZF / 2), (1.9, 1.9, ZF), C.CONCRETE))
    for b in range(8):
        col = C.RED if b % 2 == 0 else C.WHITE
        z0, z1 = MZ[b], MZ[b + 1]
        for k in range(3):
            P.append(bar(f"leg{b}_{k}", [m_leg(k, z0 - (.02 if b else 0)), m_leg(k, z1 + (.02 if b < 7 else 0))], .07, col, 4))
            n = (k + 1) % 3
            P.append(bar(f"xa{b}_{k}", [m_leg(k, z0), m_leg(n, z1)], .04, col, 3))
            P.append(bar(f"xb{b}_{k}", [m_leg(n, z0), m_leg(k, z1)], .04, col, 3))
    for j, z in enumerate(MZ[1:]):
        col = C.RED if j % 2 == 0 else C.WHITE      # the ring belongs to the band below it
        for k in range(3):
            P.append(bar(f"ring{j}_{k}", [m_leg(k, z), m_leg((k + 1) % 3, z)], .045, col, 3))

    # ladder on the -Y face, 0.14 m off it, rails x = +-0.17, rungs every 0.9 m, brackets at four band boundaries
    def ly(z):
        return -(m_r(z) / 2 + .14)

    for x in (-.17, .17):
        P.append(bar(f"lrail{x}", [(x, ly(ZF), ZF), (x, ly(21.1), 21.1)], .03, C.STEEL_D, 4))
        for z in (3, 9, 15, 21):
            P.append(bar(f"lbr{x}{z}", [(x, ly(z), z), (x * .8, -m_r(z) / 2, z)], .025, C.STEEL_D, 3))
    z = .9
    while z < 21:
        P.append(blk(f"rung{z:.1f}", (0, ly(z), z), (.34, .035, .035), C.STEEL_D))
        z += .9

    # foot details: a cable cabinet and a conduit up the ladder side
    P.append(blk("cabinet", (.55, -.62, ZF + .45), (.5, .3, .9), C.STEEL_L))
    P.append(blk("cabinet_cap", (.55, -.62, ZF + .92), (.56, .34, .05), C.STEEL_D))
    P.append(bar("conduit", [(.55, -.62, ZF + .95), (.5, -.5, 1.8), (.3, -.43, 2.3), (.3, -.43, 6.5)], .025, C.STEEL_D, 4))

    # platform at 20 m: hexagon (flat edge toward -Y, the ladder side), braces, posts, two rails with a gap at the ladder
    PZ, PR = 20.0, 1.0
    hexpts = lambda r, z: [polar(r, 60 * i, z) for i in range(6)]
    P.append(ring_loft("deck", [hexpts(PR, PZ - .1), hexpts(PR, PZ)], C.STEEL_D))
    for k in range(3):
        P.append(bar(f"pbrace{k}", [m_leg(k, 18.2), polar(.85, 90 + 120 * k, PZ - .1)], .035, C.STEEL_D, 4))
    for i in range(6):
        P.append(blk(f"post{i}", (*polar(PR - .04, 60 * i, 0)[:2], PZ + .52), (.05, .05, 1.04), C.STEEL_L))
        if i != 4:                                   # edge between 240 and 300 degrees faces -Y (ladder)
            a, b = polar(PR - .04, 60 * i, 1), polar(PR - .04, 60 * (i + 1), 1)
            P.append(bar(f"rtop{i}", [(a[0], a[1], PZ + 1.04), (b[0], b[1], PZ + 1.04)], .03, C.STEEL_L, 4))
            P.append(bar(f"rmid{i}", [(a[0], a[1], PZ + .55), (b[0], b[1], PZ + .55)], .025, C.STEEL_L, 3))

    # antennas: two panels (150 and 30 degrees) and a dish (270 degrees, over the ladder), each on two arms
    for name, az, z in (("panelA", 150, 22.4), ("panelB", 30, 22.8)):
        panel = blk(name, (.62, 0, z), (.1, .3, .95), C.STEEL_L)
        place(panel, Matrix.Rotation(math.radians(az), 4, "Z"))
        P.append(panel)
        for dz in (-.3, .3):
            arm = blk(f"{name}_arm{dz}", (.4, 0, z + dz), (.45, .05, .05), C.STEEL_D)
            place(arm, Matrix.Rotation(math.radians(az), 4, "Z"))
            P.append(arm)
    d = dish("dish", .38, .12, C.WHITE)
    place(d, Matrix.Translation((.72, 0, 22.0)) @ Matrix.Rotation(math.radians(98), 4, "Y"))
    place(d, Matrix.Rotation(math.radians(270), 4, "Z"))
    P.append(d)
    for dz in (-.15, .15):
        arm = blk(f"dish_arm{dz}", (.4, 0, 22.0 + dz), (.5, .05, .05), C.STEEL_D)
        place(arm, Matrix.Rotation(math.radians(270), 4, "Z"))
        P.append(arm)
    # red lamp and a lightning rod on the top plate
    P.append(blk("topplate", (0, 0, M_H + .02), (.36, .36, .04), C.STEEL_D))
    P.append(lathe("lamp", [(.13, M_H + .04), (.13, M_H + .3), (.05, M_H + .36)], 8, C.RED_L))
    P.append(bar("rod", [(0, 0, M_H + .3), (0, 0, M_H + .7)], .015, C.STEEL_D, 4))

    # guys: from a plate on each leg at 16 m to an anchor block 9 m out along the leg's direction, with a turnbuckle near the anchor
    GZ, DIST, AZ = 16.0, 9.0, .5
    for k in range(3):
        deg = 90 + 120 * k
        top = Vector(m_leg(k, GZ, .1))
        end = Vector(polar(DIST - .45, deg, AZ + .05))
        P.append(blk(f"guyplate{k}", (top.x, top.y, GZ), (.14, .14, .14), C.STEEL_D))
        P.append(bar(f"guy{k}", [top, end], .02, C.STEEL_D, 4))
        d = (end - top).normalized()
        tb = top.lerp(end, .88)
        P.append(C.drum(f"turn{k}", tb - d * .28, tb + d * .28, .05, C.METAL, 6))
        anchor = solid(f"anchor{k}", polar(DIST, deg, .25), (1.3, 1.3, .5), C.CONCRETE, rot=(0, 0, deg), taper=.8)
        P.append(anchor)
        P.append(blk(f"eye{k}", (*polar(DIST - .45, deg, 0)[:2], AZ + .02), (.12, .12, .08), C.STEEL_D))
    return C.join_all("radio_mast", P)


# ---------------------------------------------------------------- relay hut

HX, HY = 1.15, 1.55                # half sizes of the wall box (2.3 x 3.1)
PL, ROOF0 = .25, 2.35              # plinth height, roof underside; the roof slab is 0.25 thick (top at 2.6)


def relay_hut():
    """Concrete equipment hut 3.6 x 2.8 x 2.6 m (the roof slab): a plinth, shuttered walls, an overhanging flat roof, a steel door
    with frame, hinges and a padlock on the +Y short end with two steps, a barred vent on each long side, a cable tray up the -Y
    end and over the roof to a short stub mast with a small antenna, a rain pipe on the rear corner."""
    P = []
    P.append(blk("plinth", (0, 0, PL / 2), (2 * HX + .2, 2 * HY + .2, PL), C.CONCRETE_D))
    P.append(blk("walls", (0, 0, (PL + ROOF0) / 2), (2 * HX, 2 * HY, ROOF0 - PL), C.CONCRETE))
    P.append(blk("roof", (0, 0, ROOF0 + .125), (2.8, 3.6, .25), C.CONCRETE_L))
    # door end (+Y)
    P.append(blk("frame", (0, HY + .035, PL + 1.0), (1.3, .07, 2.0), C.CONCRETE_L))
    P.append(blk("door", (0, HY + .09, PL + .96), (1.0, .06, 1.9), C.STEEL))
    P.append(blk("door_plate", (.0, HY + .13, PL + 1.35), (.4, .02, .16), C.STEEL_D))
    P.append(blk("lock", (-.38, HY + .15, PL + .95), (.1, .05, .12), C.BRASS_L))
    P.append(blk("handle", (-.36, HY + .14, PL + 1.1), (.05, .05, .2), C.STEEL_D))
    for k, z in enumerate((.55, 1.45)):
        P.append(blk(f"hinge{k}", (.52, HY + .13, PL + z), (.2, .04, .1), C.STEEL_D))
    P.append(blk("step_hi", (0, HY + .38, .09), (1.5, .6, .18), C.CONCRETE_D))
    P.append(blk("step_lo", (0, HY + .88, .05), (1.5, .4, .1), C.CONCRETE_D))
    # barred vents on the long sides
    for sx in (-1, 1):
        P.append(blk(f"vframe{sx}", (sx * (HX + .03), .15, 1.45), (.06, 1.0, .5), C.CONCRETE_L))
        P.append(blk(f"vhole{sx}", (sx * (HX + .055), .15, 1.45), (.02, .86, .36), C.BLACK))
        for k in range(5):
            P.append(blk(f"vbar{sx}{k}", (sx * (HX + .075), .15 - .35 + k * .175, 1.45), (.03, .035, .38), C.RUST))
    # cable tray up the rear end (-Y), standing off the wall, then over the roof to the stub mast
    TY, TX = -(HY + .29), -.6
    P.append(blk("tray_v", (TX, TY, 1.55), (.34, .05, 2.4), C.STEEL_L))
    for s in (-1, 1):
        P.append(blk(f"tray_vr{s}", (TX + s * .16, TY - .03, 1.55), (.03, .06, 2.4), C.STEEL_D))
    for z in (.7, 1.7):
        P.append(blk(f"tray_br{z}", (TX, (TY - HY) / 2, z), (.1, abs(TY) - HY, .06), C.STEEL_D))
    P.append(blk("tray_h", (TX, -1.42, ROOF0 + .25 + .025), (.34, .84, .05), C.STEEL_L))
    P.append(bar("conduit", [(TX, -1.0, 2.66), (.9, -1.0, 2.66), (1.3, -1.0, 2.62)], .03, C.STEEL_D, 4))
    # stub mast and a small Yagi
    P.append(blk("mast_base", (TX, -1.0, 2.69), (.24, .24, .06), C.STEEL_D))
    P.append(bar("mast", [(TX, -1.0, 2.7), (TX, -1.0, 3.7)], .035, C.STEEL_L, 4))
    P.append(bar("boom", [(TX - .45, -1.0, 3.55), (TX + .45, -1.0, 3.55)], .015, C.STEEL_L, 4))
    for k, (x, w) in enumerate(((-.38, .5), (-.18, .4), (.02, .4), (.22, .36), (.4, .3))):
        P.append(blk(f"elem{k}", (TX + x, -1.0, 3.55), (.02, w, .02), C.STEEL_L))
    # rain pipe on the rear (-Y) corner of the +X side, from the roof underside to a kick-out above the plinth
    P.append(bar("pipe", [(HX + .08, -1.3, ROOF0 - .02), (HX + .08, -1.3, .55), (HX + .16, -1.3, .42), (HX + .3, -1.3, .36)], .055, C.STEEL_D, 6))
    for z in (.9, 1.8):
        P.append(blk(f"clamp{z}", (HX + .04, -1.3, z), (.12, .12, .06), C.STEEL_D))
    return C.join_all("relay_hut", P)


MODELS = {"water_tower": water_tower, "radio_mast": radio_mast, "relay_hut": relay_hut}


# ---------------------------------------------------------------- build

def render(path, direction, bounds, res=1100):
    """C.render with a bigger image (these props are thin and tall)."""
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .5)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size * 1.02
    cam.location = centre + d * (size * 2 + 3)
    cam.data.clip_end = size * 6 + 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.55, 0.6, 0.66)
    scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    ob.name = ob.data.name = out_id
    tris, lo, hi = C.stats()
    hero = (-1.0, -1.3, .7)
    C.finish(out_id, "props/common", hero=hero)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", hero), ("hero2", (1.0, 1.3, .7))):
        render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
