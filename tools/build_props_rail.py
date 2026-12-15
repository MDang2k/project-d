"""Builds the rail-halt props of the "Border Strip" map (docs/superpowers/specs/art/props-common-set-design.md) from the
designer's sheets: railcar_boxcar, railcar_boxcar_tipped, rail_platform, signal_box.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_rail.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, +Y is the front = the track / door side (the side the sheets' "left" view shows), origin at the floor centre, lowest
point z = 0. Boxcar: 9 m along X, brake platform + ladder at +X, the sliding door slightly open on +Y. The derailed car is tilted 2
degrees; the tipped car is the same builder rotated 90 degrees onto its -Y side
(roof toward -Y, underframe toward +Y) with damage added and one wheelset lying beside it. Platform: 12 m along X, the track edge
(stone coping) at +Y, handrail on the -Y edge, canopy in the middle, lamp post at -X, sign post at +X. Signal box: track side
(windows) at +Y, the outside stair and door at +X, cables on insulators at -X.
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
from build_props_road import lathe, solid, tube_path  # noqa: E402
from build_props_transport import group  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# skins registered here (tools/prop_textures.py is not edited): name -> (base rgb, ((stain rgb, share, cells u, cells v, rise), ...))
T.SKINS["tex_rc_plank_a"] = ((146, 78, 64), (
    ((152, 142, 124), 0.14, 3, 40, -0.50), ((124, 62, 52), 0.22, 4, 30, -0.20), ((162, 92, 74), 0.22, 3, 40, 0.20),
    ((96, 70, 58), 0.03, 6, 16, -0.60)))
T.SKINS["tex_rc_plank_b"] = ((154, 84, 70), (
    ((158, 148, 130), 0.20, 3, 40, -0.50), ((130, 66, 56), 0.20, 4, 30, -0.20), ((168, 98, 78), 0.20, 3, 40, 0.20),
    ((100, 72, 60), 0.03, 6, 16, -0.60)))
T.SKINS["tex_rc_roof"] = ((140, 76, 64), (
    ((146, 124, 110), 0.10, 4, 10, -0.40), ((120, 64, 54), 0.24, 3, 6, -0.20), ((158, 90, 72), 0.20, 4, 6, 0.20),
    ((100, 76, 66), 0.03, 6, 8, -0.50)))
T.SKINS["tex_rc_steel"] = ((98, 68, 56), (
    ((140, 86, 58), 0.16, 3, 24, -0.50), ((70, 54, 48), 0.26, 4, 10, -0.30), ((116, 82, 62), 0.22, 3, 6, 0.20)))
T.SKINS["tex_rc_rust"] = ((128, 78, 58), (
    ((150, 96, 64), 0.22, 4, 12, 0.20), ((84, 56, 46), 0.22, 4, 8, -0.40), ((176, 116, 72), 0.05, 6, 20, -0.30)))
T.SKINS["tex_rc_wood_dark"] = ((88, 68, 54), (
    ((104, 82, 64), 0.30, 2, 50, 0.30), ((62, 48, 38), 0.24, 3, 40, -0.45), ((46, 36, 28), 0.04, 6, 20, -0.70)))
T.SKINS["tex_rc_wood_grey"] = ((140, 130, 110), (
    ((154, 144, 122), 0.30, 2, 60, 0.30), ((104, 96, 78), 0.22, 3, 46, -0.40), ((78, 70, 54), 0.04, 6, 20, -0.70)))
T.SKINS["tex_rc_conc"] = ((164, 161, 152), (
    ((134, 132, 124), 0.30, 3, 3, -0.25), ((160, 158, 150), 0.22, 4, 4, 0.15), ((108, 104, 96), 0.05, 2, 14, -0.50),
    ((122, 136, 104), 0.02, 5, 5, 0.0)))
T.SKINS["tex_rc_conc_l"] = ((184, 180, 168), (
    ((156, 152, 140), 0.30, 3, 3, -0.20), ((182, 178, 166), 0.22, 4, 4, 0.15), ((126, 122, 110), 0.04, 2, 14, -0.45)))
T.SKINS["tex_rc_asphalt"] = ((84, 86, 86), (
    ((72, 74, 74), 0.30, 3, 3, -0.20), ((98, 100, 98), 0.20, 4, 4, 0.15), ((48, 48, 48), 0.05, 2, 16, -0.70),
    ((96, 112, 74), 0.012, 5, 5, 0.0)))
T.SKINS["tex_rc_green"] = ((88, 114, 90), (
    ((158, 148, 122), 0.12, 3, 40, -0.50), ((102, 130, 104), 0.30, 2, 50, 0.20), ((68, 90, 72), 0.20, 3, 40, -0.20),
    ((132, 92, 66), 0.03, 6, 20, -0.50)))
T.SKINS["tex_rc_green_d"] = ((62, 84, 68), (
    ((120, 112, 92), 0.08, 3, 40, -0.50), ((76, 100, 82), 0.28, 2, 50, 0.20), ((46, 64, 52), 0.20, 3, 40, -0.20)))
T.SKINS["tex_rc_tile"] = ((104, 104, 106), (
    ((90, 90, 92), 0.30, 3, 3, -0.25), ((120, 118, 114), 0.20, 4, 4, 0.15), ((84, 96, 72), 0.03, 5, 5, 0.0),
    ((70, 68, 66), 0.05, 2, 12, -0.40)))
T.SKINS["tex_rc_zinc"] = ((164, 172, 172), (
    ((150, 158, 158), 0.30, 3, 12, 0.20), ((112, 120, 122), 0.22, 4, 10, -0.20), ((152, 104, 74), 0.05, 3, 20, -0.40)))
T.SKINS["tex_rc_paint_steel"] = ((78, 104, 92), (
    ((92, 118, 104), 0.30, 3, 12, 0.20), ((60, 82, 72), 0.22, 4, 10, -0.20), ((140, 94, 66), 0.04, 6, 16, -0.45)))

GLASS, GLASS_CRACKED, CRACK, INTERIOR = (14, 1), (5, 0), (14, 0), (15, 1)
GREEN = C.GREEN


# ---------------------------------------------------------------- helpers

def ring_loft(name, rings, color):
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def prism_x(name, x0, x1, pts_yz, color):
    """A prism along X from the outline pts_yz = [(y, z)]."""
    return ring_loft(name, [[Vector((x, y, z)) for y, z in pts_yz] for x in (x0, x1)], color)


def settle(ob, floor=0.0):
    """Centres the footprint on the origin and drops the lowest point to z = floor. Returns the shift applied."""
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    sh = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, floor - lo.z))
    ob.data.transform(Matrix.Translation(sh))
    ob.data.update()
    return sh


def splinter(name, a, b, w0, t0, w1, t1, color, up=(1, 0, 0)):
    """A bar from a to b whose section shrinks from w0 x t0 to w1 x t1 (broken planks)."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(Vector(up))
    if side.length < 1e-4:
        side = axis.cross(Vector((0, 1, 0)))
    side.normalize()
    deep = axis.cross(side).normalized()
    ring = lambda p, w, t: [p + side * sx * w / 2 + deep * sy * t / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return ring_loft(name, [ring(a, w0, t0), ring(b, w1, t1)], color)


def reuv_planar(ob, prefix, k=1.0):
    """After T.apply: planar UVs (by each face's main axis, k repeats per metre) on the faces of every skin starting with prefix."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name.startswith(prefix):
            ax = max(range(3), key=lambda a: abs(f.normal[a]))
            for i in f.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv[i].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
                uv[i].uv = (uv[i].uv[0] * k, uv[i].uv[1] * k)


def reuv_vertical(ob, prefix):
    """After T.apply: boards that run up and down. UV u follows Z on the wall faces of every skin whose name starts with prefix."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        if not mesh.materials[f.material_index].name.startswith(prefix) or abs(f.normal.z) > .6:
            continue
        n = f.normal
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = (p.z, p.x if abs(n.y) > abs(n.x) else p.y)


# ================================================================ boxcar
# palette cells used as skin triggers (rows 6 and up repeat the base colours of rows 0-2)
PLK_A, PLK_B, ROOF = (9, 6), (9, 7), (9, 8)
STL, RST, WDK, WGR = (5, 6), (9, 9), (4, 6), (4, 7)

HL = 3.8                        # half length of the body
WYO = 1.36                      # outer plank face
FZ0, FZ1 = 1.1, 1.3             # underframe, its top is the floor
WZ0, WZ1 = 1.3, 3.45            # wall
AXZ, GAUGE, WR = .54, .72, .5   # axle height, half gauge, tread radius
AXLES = (-2.6, 2.6)
APX = (-.95, .95)               # the door aperture
RH = (WZ1 - WZ0) / 7            # one plank row


def wheelset(tag, x, y=0.0, z=AXZ):
    """Two 1.0 m wheels (tread, inner flange, hub boss) on an axle along Y."""
    P = [C.drum(f"{tag}_axle", (x, y - 1.0, z), (x, y + 1.0, z), .055, STL, 6)]
    for s in (-1, 1):
        yw = y + s * GAUGE
        P.append(C.drum(f"{tag}_tread{s}", (x, yw - .07, z), (x, yw + .07, z), WR, C.STEEL_D, 10))
        P.append(C.drum(f"{tag}_flange{s}", (x, yw - s * .07, z), (x, yw - s * .105, z), WR + .04, C.STEEL_D, 10))
        P.append(C.drum(f"{tag}_hub{s}", (x, yw + s * .07, z), (x, yw + s * .15, z), .15, RST, 6))
    return P


def arc(x, dz=0.0, hw=1.4, n=9, rise=.26, z0=WZ1):
    """Cross-section of the curved roof at x: n points across the width, the ridge `rise` above the eaves."""
    return [Vector((x, -hw + 2 * hw * k / (n - 1), z0 + dz + rise * (1 - ((-hw + 2 * hw * k / (n - 1)) / hw) ** 2)))
            for k in range(n)]


def door_leaf(s, xc, tilt=False):
    """The sliding door on side s: leaf (2.0 x 1.9), two cross bars, a diagonal brace, a handle; the rail above it."""
    y = s * 1.40
    P = [solid(f"leaf{s}", (xc, y, 2.37), (2.0, .05, 1.9), PLK_B, jit=.006, seed=5),
         C.block(f"leafbar_a{s}", (xc, y + s * .03, 1.62), (2.0, .02, .1), WGR),
         C.block(f"leafbar_b{s}", (xc, y + s * .03, 3.12), (2.0, .02, .1), WGR),
         C.beam(f"brace{s}", (xc - .85, y + s * .03, 1.67), (xc + .85, y + s * .03, 3.07), .1, .02, WGR, up=(0, 1, 0)),
         C.block(f"handle{s}", (xc + .85, y + s * .05, 2.3), (.04, .05, .42), C.METAL_D),
         C.block(f"hang_a{s}", (xc - .7, y + s * .02, 3.37), (.08, .05, .12), STL),
         C.block(f"hang_b{s}", (xc + .7, y + s * .02, 3.37), (.08, .05, .12), STL)]
    if tilt:                                    # half off its rail: the foot swung out, the leaf slewed
        return [group(P, f"leaf_g{s}", rot=(s * 10, 0, 3), pivot=(xc, y, 3.37))]
    return P


def boxcar_parts(tipped=False):
    """The goods boxcar built upright, wheel bottoms at z = 0. Returns (parts, loose wheelset parts). Damaged: planks smashed on the
    +Y side, the +Y door swung off its rail, and the wheelset at x = -2.6 torn off (returned separately)."""
    P, rnd = [], random.Random(11)
    # ---- underframe: girder, headstocks, cross members, brake cylinder
    P.append(C.block("frame", (0, 0, 1.2), (7.9, 2.6, .2), STL))
    for sx in (-1, 1):
        P.append(C.block(f"headstock{sx}", (sx * 3.95, 0, 1.2), (.16, 2.5, .34), STL))
    for sy in (-1, 1):
        P.append(C.block(f"sill{sy}", (0, sy * .55, .99), (7.6, .1, .22), STL))
    for x in (-1.5, 0, 1.5):
        P.append(C.block(f"cross{x}", (x, 0, 1.03), (.12, 2.2, .1), STL))
    P.append(C.drum("brake_cyl", (-.55, -.45, .96), (.55, -.45, .96), .13, STL, 6))
    P.append(C.drum("brake_rod", (.55, -.45, .96), (1.5, -.45, .96), .03, C.METAL_D, 4))
    # ---- wheelsets, axle boxes, leaf springs
    for ax in AXLES:
        if not (tipped and ax == AXLES[0]):
            P += wheelset(f"ws{ax}", ax)
        for s in (-1, 1):
            P.append(C.block(f"box{ax}{s}", (ax, s * .95, AXZ), (.2, .18, .24), STL))
            P.append(C.block(f"spring{ax}{s}", (ax, s * .95, .82), (1.5, .06, .07), RST))
            P.append(C.block(f"link{ax}{s}", (ax, s * .95, .72), (.1, .08, .12), STL))
    loose = wheelset("loose", 0, 0, AXZ) if tipped else []
    # ---- buffers and screw couplings
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.drum(f"stem{sx}{sy}", (sx * 3.95, sy * .92, 1.14), (sx * 4.4, sy * .92, 1.14), .07, C.METAL_D, 6))
            P.append(C.drum(f"head{sx}{sy}", (sx * 4.4, sy * .92, 1.14), (sx * 4.5, sy * .92, 1.14), .17, STL, 8))
        P.append(C.block(f"hook{sx}", (sx * 4.15, 0, 1.1), (.3, .06, .12), RST))
        P.append(C.drum(f"turnbuckle{sx}", (sx * 3.95, 0, 1.0), (sx * 4.25, 0, .98), .04, C.METAL_D, 6))
    # ---- body core (dark, shows through plank gaps) and the dark door opening
    P.append(C.block("core", (0, 0, (WZ0 + WZ1) / 2), (2 * HL - .04, 2.64, WZ1 - WZ0), WDK))
    P.append(C.block("opening", (.5, WYO - .03, 2.38), (.9, .04, 1.84), INTERIOR))
    # ---- planks, long sides: rows 0 and 6 whole, rows 1-5 split by the door aperture
    smashed = {1: ((.95, 1.8), (2.9, 3.76)), 2: ((.95, 1.35),), 3: ((.95, 3.76),)}
    for s in (-1, 1):
        for r in range(7):
            z = WZ0 + RH * (r + .5)
            if r in (0, 6):
                segs = [(-3.76, 3.76)]
            else:
                segs = [(-3.76, APX[0]), (APX[1], 3.76)]
                if tipped and s == 1 and r in smashed:
                    segs = [(-3.76, APX[0])] + list(smashed[r])
            for i, (x0, x1) in enumerate(segs):
                P.append(solid(f"pl{s}{r}{i}", ((x0 + x1) / 2, s * (WYO - .02), z), (x1 - x0 - .02, .04, RH - .02),
                               PLK_A if (r + i + (s > 0)) % 2 else PLK_B, rot=(rnd.uniform(-.6, .6), 0, 0), jit=.004, seed=r * 9 + i + (s > 0) * 4))
        for x in (-3.7, -2.9, -2.1, 2.1, 2.9, 3.7):                                   # vertical iron straps
            P.append(C.block(f"strap{s}{x}", (x, s * (WYO + .005), (WZ0 + WZ1) / 2), (.09, .03, WZ1 - WZ0), STL))
        for x in (-2.4, 2.4):                                                          # louvre vents (a frame, three slats)
            P.append(C.block(f"vent{s}{x}", (x, s * (WYO + .015), 2.75), (.55, .03, .34), STL))
            for k in (-1, 1):
                P.append(C.block(f"slat{s}{x}{k}", (x, s * (WYO + .035), 2.75 + k * .07), (.46, .02, .05), INTERIOR))
    if tipped:                                                                         # splinters from the smashed planks (+Y side)
        P.append(splinter("spl_a", (1.35, WYO + .0, WZ0 + RH * 2.5), (1.45, WYO + .25, WZ0 + RH * 2.85), .26, .03, .05, .02, WGR, up=(0, 1, 0)))
        P.append(splinter("spl_b", (1.8, WYO + .0, WZ0 + RH * 1.5), (1.65, WYO + .3, WZ0 + RH * 1.2), .3, .03, .04, .02, WGR, up=(0, 1, 0)))
        P.append(splinter("spl_c", (2.9, WYO + .0, WZ0 + RH * 1.5), (2.75, WYO + .2, WZ0 + RH * 2.1), .22, .03, .05, .02, WGR, up=(0, 1, 0)))
        P.append(splinter("spl_d", (1.4, WYO, WZ0 + RH * 2.0), (1.9, WYO + .12, WZ0 + RH * 2.25), .2, .03, .04, .02, WGR, up=(0, 0, 1)))
    # ---- ends: planks across, two straps, a small hatch
    for sx in (-1, 1):
        for r in range(7):
            P.append(solid(f"epl{sx}{r}", (sx * (HL - .02), 0, WZ0 + RH * (r + .5)), (.04, 2.72, RH - .02), PLK_A if (r + (sx > 0)) % 2 else PLK_B,
                           rot=(0, 0, 0), jit=.004, seed=70 + r + (sx > 0) * 9))
        for y in (-.95, .95):
            P.append(C.block(f"estrap{sx}{y}", (sx * (HL + .005), y, (WZ0 + WZ1) / 2), (.03, .09, WZ1 - WZ0), STL))
        P.append(C.block(f"hatch{sx}", (sx * (HL + .02), 0, 2.85), (.03, .62, .56), PLK_B))
        P.append(C.block(f"hatch_bar{sx}", (sx * (HL + .035), 0, 2.85), (.02, .62, .06), STL))
    # ---- sliding doors: +Y open (leaf slid toward -X), -Y shut
    P += door_leaf(1, -1.3 if tipped else -.9, tilt=tipped)
    P += door_leaf(-1, 0)
    P.append(C.block("rail_p", (-.3, 1.45, 3.4), (6.0, .05, .05), STL))
    P.append(C.block("rail_n", (0, -1.45, 3.4), (4.4, .05, .05), STL))
    # ---- curved roof, bands, vents, ridge walk and its rail
    P.append(ring_loft("roof", [arc(-3.9), arc(3.9)], ROOF))
    for x in (-3.3, -1.1, 1.1, 3.3):
        P.append(ring_loft(f"band{x}", [arc(x - .05, .035), arc(x + .05, .035)], STL))
    for x in (-2.4, 2.4):
        P.append(lathe(f"vent_r{x}", [(.13, 0), (.13, .06), (.2, .09), (.2, .14), (.03, .17)], 6, STL, c=(x, .55, 3.67)))
    P.append(C.block("walk", (-1.3, -.12, 3.8), (4.7, .5, .04), WGR))
    for x in (-3.5, -1.2):
        P.append(C.block(f"walk_post{x}", (x, .22, 3.84), (.04, .04, .12), STL))
    P.append(C.beam("walk_rail", (-3.7, .22, 3.9), (1.2, .22, 3.9), .03, .03, STL, up=(0, 1, 0)))
    # ---- brake platform and ladder (+X end)
    P.append(C.block("deck", (4.2, 0, 1.36), (.8, 2.7, .05), WDK))
    for sy in (-1, 1):
        P.append(C.block(f"rpost{sy}", (4.55, sy * 1.28, 1.88), (.05, .05, 1.0), STL))
        for z in (2.35, 1.85):
            P.append(C.beam(f"srail{sy}{z}", (3.82, sy * 1.28, z), (4.55, sy * 1.28, z), .04, .04, STL, up=(0, 1, 0)))
    for z in (2.35, 1.85):
        P.append(C.beam(f"orail{z}", (4.55, -1.28, z), (4.55, 1.28, z), .04, .04, STL, up=(1, 0, 0)))
    P.append(C.block("rpost_mid", (4.55, 0, 1.88), (.05, .05, 1.0), STL))
    P.append(C.block("brake_post", (4.2, .8, 1.8), (.06, .06, .9), STL))
    P.append(C.drum("brake_wheel", (4.2, .8, 2.27), (4.2, .8, 2.3), .24, C.METAL_D, 8))
    P.append(C.drum("brake_hub", (4.2, .8, 2.2), (4.2, .8, 2.34), .04, STL, 6))
    for y in (.65, 1.0):
        P.append(C.block(f"ladder_rail{y}", (HL + .09, y, 2.55), (.04, .04, 2.5), STL))
    for k in range(6):
        P.append(C.block(f"rung{k}", (HL + .09, .825, 1.55 + k * .4), (.03, .39, .03), STL))
    return P, loose


def boxcar_derailed():
    """The derailed car: tilted 2 degrees about X (low-side wheels at z = 0, high side ~5 cm up), nothing around it."""
    P, _ = boxcar_parts(False)
    car = group(P, "car", rot=(2, 0, 0), pivot=(0, -GAUGE, 0))
    settle(car)
    return car


def boxcar_tipped():
    """The same car lying on its -Y side (roof toward -Y, underframe toward +Y) with the damage added and a wheelset on the ground."""
    P, loose = boxcar_parts(True)
    car = group(P, "car", rot=(90, 0, 0))
    sh = settle(car)
    vs = [v.co for v in car.data.vertices]
    ymax = max(v.y for v in vs)
    lw = group(loose, "loose_ws", pos=(-2.6 + sh.x, ymax - .05, .12), rot=(8, 0, 78))
    return C.join_all("railcar_boxcar_tipped", [car, lw])


# ================================================================ platform
CON, CONL, ASPH = (8, 6), (8, 7), (8, 8)
PST, ZINC, WOOD_P, WOOD_G, RUST_P = (6, 6), (6, 8), (4, 6), (4, 7), (9, 9)


def rail_platform():
    """Platform 12 x 3 x 0.9: concrete edge slabs with a stone coping, cracked asphalt, ramps at both ends with sloped rails, a handrail
    on the -Y edge, a single-pitch corrugated canopy over the middle 6 m on four steel posts (high side +Y, one panel gone), a slatted
    bench, an empty lamp post at -X, a blank sign post at +X and weeds."""
    P, rnd = [], random.Random(4)
    P.append(C.block("core", (0, 0, .4), (8.8, 2.6, .8), CON))
    for sy in (-1, 1):
        for k in range(4):
            P.append(solid(f"slab{sy}{k}", (-3.3 + 2.2 * k, sy * 1.39, .4), (2.16, .22, .8), CON, jit=.008, seed=k + (sy > 0) * 7))
        P.append(C.block(f"coping{sy}", (0, sy * 1.34, .85), (8.8, .32, .1), CONL))
    P.append(C.block("asphalt", (0, 0, .84), (8.8, 2.36, .08), ASPH))
    for sx in (-1, 1):                                                        # ramps
        P.append(ring_loft(f"ramp{sx}", [[Vector((sx * 4.4, y, z)) for y, z in ((-1.3, 0), (1.3, 0), (1.3, .88), (-1.3, .88))],
                                         [Vector((sx * 6.0, y, z)) for y, z in ((-1.3, 0), (1.3, 0), (1.3, .03), (-1.3, .03))]], CON))
        for sy in (-1, 1):
            P.append(C.beam(f"rr_top{sx}{sy}", (sx * 4.4, sy * 1.3, 1.78), (sx * 6.0, sy * 1.3, .93), .05, .05, PST, up=(0, 1, 0)))
            P.append(C.beam(f"rr_mid{sx}{sy}", (sx * 4.4, sy * 1.3, 1.34), (sx * 6.0, sy * 1.3, .49), .04, .04, PST, up=(0, 1, 0)))
            P.append(C.block(f"rr_post_a{sx}{sy}", (sx * 4.4, sy * 1.3, 1.34), (.05, .05, .88), PST))
            P.append(C.block(f"rr_post_b{sx}{sy}", (sx * 6.0, sy * 1.3, .48), (.05, .05, .9), PST))
    for x in (-4.0, -2.4, -.8, .8, 2.4, 4.0):                                  # rear handrail
        P.append(C.block(f"hr_post{x}", (x, -1.3, 1.34), (.05, .05, .88), PST))
    for z in (1.76, 1.3):
        P.append(C.beam(f"hr_rail{z}", (-4.4, -1.3, z), (4.4, -1.3, z), .05, .04, PST, up=(0, 1, 0)))
    # canopy: roof plane z(y), high at +Y
    zp = lambda y: 3.775 + .203 * y
    for sy, zpost in ((1, zp(.9) - .2), (-1, zp(-.9) - .2)):
        for sx in (-1, 1):
            P.append(C.block(f"post{sx}{sy}", (sx * 2.5, sy * .9, (.9 + zpost) / 2), (.12, .12, zpost - .9), PST))
            P.append(C.block(f"plate{sx}{sy}", (sx * 2.5, sy * .9, .915), (.28, .28, .03), PST))
        P.append(C.block(f"beam_x{sy}", (0, sy * .9, zpost + .1), (6.4, .1, .14), PST))
    for x in (-2.5, 0, 2.5):
        P.append(C.beam(f"rafter{x}", (x, -1.55, zp(-1.55) - .07), (x, 1.55, zp(1.55) - .07), .08, .1, PST, up=(0, 0, 1)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.beam(f"brace{sx}{sy}", (sx * 2.5, sy * .9, zp(sy * .9) - .75), (sx * 2.5, sy * .3, zp(sy * .3) - .17), .07, .06, PST, up=(1, 0, 0)))

    def panel(name, x0, x1, y0, y1):
        ring = lambda y: [Vector((x0 + (x1 - x0) * k / 8, y, zp(y) + (.05 if k % 2 else 0))) for k in range(9)]
        return ring_loft(name, [ring(y0), ring(y1)], ZINC)

    for i in range(6):
        x0 = -3.0 + i
        if i == 3:                                                           # the missing panel: only a torn strip at the high edge
            P.append(panel("torn", x0 + .02, x0 + .98, .75, 1.6))
        else:
            P.append(panel(f"roof{i}", x0 + .02, x0 + .98, -1.6, 1.6))
    for sy in (-1, 1):
        P.append(C.block(f"fascia{sy}", (0, sy * 1.6, zp(sy * 1.6) - .02), (6.0, .05, .13), WOOD_G))
    # bench (against the rear), lamp post, sign post
    for k in (-1, 0, 1):
        P.append(C.block(f"seat{k}", (.5, -.78 + k * .14, 1.33), (1.7, .12, .03), WOOD_G))
    for z in (1.58, 1.74):
        P.append(C.block(f"back{z}", (.5, -1.0, z), (1.7, .03, .12), WOOD_G))
    for sx in (-1, 1):
        P.append(C.block(f"bleg{sx}", (.5 + sx * .8, -.88, 1.12), (.05, .5, .44), WOOD_P))
    P.append(lathe("lamp_post", [(.1, .9), (.07, 1.2), (.05, 3.5), (.04, 4.4)], 6, PST, c=(-3.9, -1.2, 0)))
    P.append(C.beam("lamp_arm", (-3.9, -1.2, 4.35), (-3.9, -.7, 4.42), .05, .05, PST, up=(1, 0, 0)))
    P.append(C.block("lamp_head", (-3.9, -.62, 4.38), (.26, .34, .12), C.METAL_D))
    P.append(C.block("lamp_glass", (-3.9, -.62, 4.3), (.2, .28, .03), INTERIOR))
    P.append(C.block("sign_post", (3.9, -1.2, 1.6), (.06, .06, 1.4), RUST_P))
    P.append(C.block("sign", (3.9, -1.2, 2.15), (.55, .03, .38), C.WHITE_D))
    P.append(C.block("sign_frame", (3.9, -1.22, 2.15), (.6, .02, .43), RUST_P))
    # weeds along the coping and in the cracks
    for i, (x, y) in enumerate(((-4.1, 1.25), (-1.2, 1.2), (2.2, -1.18), (3.6, 1.18), (-.4, -1.15), (-3.0, .2), (4.9, .9), (-5.0, -.9))):
        z = .9 if abs(x) < 4.4 else max(.05, .93 - (abs(x) - 4.4) * .53)
        for k in range(3):
            P.append(C.cone(f"weed{i}{k}", (x + rnd.uniform(-.06, .06), y + rnd.uniform(-.06, .06), z - .02), rnd.uniform(.14, .26), .028, GREEN, 3,
                            (rnd.uniform(-.06, .06), rnd.uniform(-.06, .06))))
    return C.join_all("rail_platform", P)


# ================================================================ signal box
BRK, BRK_D, GRN, GRN_D, TILE, CONS, WOOD_S, GRNH = (9, 6), (9, 7), (3, 6), (3, 7), (5, 6), (8, 6), (4, 6), (3, 6)
BX, BY = 1.88, 1.33              # half width / depth of the timber floor
Z_BR, Z_FL, Z_EV, Z_RG = 1.75, 1.9, 4.02, 5.0     # brick top, timber floor start, wall top at the eaves, ridge


def signal_box():
    """Signal box 4.2 x 3.0 (roof), 5.0 to the ridge: plinth and brick ground floor (small door and barred window on the track side),
    green timber upper floor with a band of six panes on +Y (two cracked, one gone), a tiled gable roof with brick chimney and stovepipe,
    an outside timber stair with handrail from the +X landing and door, a lamp bracket, cables on insulators at -X, a downpipe."""
    P = []
    P.append(C.block("plinth", (0, 0, .15), (4.04, 2.84, .3), CONS))
    P.append(C.block("brick", (0, 0, (.3 + Z_BR) / 2), (3.8, 2.66, Z_BR - .3), BRK))
    P.append(C.block("band", (0, 0, Z_BR + .075), (3.9, 2.76, .15), GRN_D))
    # ground floor: door and window on +Y with arches/lintels
    P.append(C.block("door", (.95, 1.34, .3 + .68), (.82, .05, 1.36), GRN))
    P.append(C.block("door_frame_l", (.95 - .45, 1.345, 1.0), (.08, .06, 1.4), GRN_D))
    P.append(C.block("door_frame_r", (.95 + .45, 1.345, 1.0), (.08, .06, 1.4), GRN_D))
    P.append(C.block("door_lintel", (.95, 1.345, 1.7 - .02), (1.04, .07, .1), BRK_D))
    P.append(C.block("door_handle", (1.2, 1.38, .95), (.04, .04, .1), C.METAL_D))
    P.append(C.block("door_panel", (.95, 1.37, 1.05), (.5, .02, .8), GRN_D))
    P.append(C.block("win_g", (-1.0, 1.325, 1.05), (.62, .03, .72), INTERIOR))
    for dx in (-1, 0, 1):
        P.append(C.block(f"win_bar{dx}", (-1.0 + dx * .27, 1.345, 1.05), (.04, .04, .72), C.METAL_D))
    for z in (.65, 1.05, 1.45):
        P.append(C.block(f"win_hbar{z}", (-1.0, 1.345, z), (.62, .04, .04), C.METAL_D))
    P.append(C.block("win_sill", (-1.0, 1.36, .6), (.8, .1, .06), CONS))
    P.append(C.block("win_lintel", (-1.0, 1.345, 1.5), (.84, .07, .1), BRK_D))
    # -X end: a small window; -Y wall plain
    P.append(C.block("win2_g", (-1.9, .2, 1.1), (.03, .5, .6), INTERIOR))
    P.append(C.block("win2_frame", (-1.91, .2, 1.1), (.03, .6, .7), GRN_D))
    # timber upper floor: a pentagon prism (walls + gable), the roof shell on top
    P.append(prism_x("timber", -BX, BX, [(-BY, Z_FL), (BY, Z_FL), (BY, Z_EV), (0, Z_RG - .07), (-BY, Z_EV)], GRN))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.block(f"corner{sx}{sy}", (sx * (BX + .01), sy * (BY + .01), (Z_FL + Z_EV) / 2), (.1, .1, Z_EV - Z_FL), GRN_D))
    # window band on +Y: dark inside, six panes, frame, mullions, cracks
    x0, x1, zl, zh = -1.65, 1.55, 2.7, 3.75
    P.append(C.block("win_dark", ((x0 + x1) / 2, BY + .005, (zl + zh) / 2), (x1 - x0, .02, zh - zl), INTERIOR))
    for z in (zl - .04, zh + .04):
        P.append(C.block(f"frame_h{z}", ((x0 + x1) / 2, BY + .04, z), (x1 - x0 + .12, .07, .08), GRN_D))
    cw = (x1 - x0) / 6
    for k in range(7):
        P.append(C.block(f"mull{k}", (x0 + cw * k, BY + .04, (zl + zh) / 2), (.06, .07, zh - zl), GRN_D))
    P.append(C.block("transom", ((x0 + x1) / 2, BY + .04, (zl + zh) / 2 + .05), (x1 - x0, .05, .04), GRN_D))
    for k in range(6):
        uc = x0 + cw * (k + .5)
        if k == 3:
            continue                                                         # a pane gone: the dark inside
        P.append(C.block(f"pane{k}", (uc, BY + .02, (zl + zh) / 2), (cw - .08, .02, zh - zl - .1), GLASS_CRACKED if k in (1, 5) else GLASS))
        if k in (1, 5):
            for j, (du, dz) in enumerate(((.12, .3), (-.1, .26), (.1, -.28))):
                P.append(C.beam(f"crack{k}{j}", (uc, BY + .035, (zl + zh) / 2), (uc + du, BY + .035, (zl + zh) / 2 + dz), .012, .006, CRACK, up=(0, 1, 0)))
    P.append(C.block("sill_t", ((x0 + x1) / 2, BY + .06, zl - .09), (x1 - x0 + .2, .12, .05), GRN_D))
    # door on +X from the landing
    P.append(C.block("kdoor", (BX + .03, 0, Z_BR + .15 + .85), (.05, .9, 1.7), GRN_D))
    for sy in (-1, 1):
        P.append(C.block(f"kdoor_frame{sy}", (BX + .035, sy * .5, Z_BR + .15 + .9), (.06, .1, 1.8), GRN))
    P.append(C.block("kdoor_head", (BX + .035, 0, Z_BR + .15 + 1.8), (.06, 1.1, .1), GRN))
    # roof shell, ridge cap, barge boards, chimney, stovepipe
    P.append(prism_x("roof", -2.1, 2.1, [(-1.55, 3.946), (0, Z_RG), (1.55, 3.946), (1.55, 3.876), (0, Z_RG - .07), (-1.55, 3.876)], TILE))
    P.append(C.block("ridge", (0, 0, Z_RG + .02), (4.24, .16, .06), TILE))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.beam(f"barge{sx}{sy}", (sx * 2.12, sy * 1.55, 3.9), (sx * 2.12, 0, Z_RG - .04), .14, .05, GRN_D, up=(1, 0, 0)))
    P.append(C.block("chimney", (1.2, .62, 5.0), (.48, .48, 1.5), BRK))
    P.append(C.block("chimney_cap", (1.2, .62, 5.78), (.6, .6, .1), CONS))
    P.append(C.drum("stovepipe", (-.7, -.8, 4.3), (-.7, -.8, 5.5), .06, C.METAL_D, 6))
    P.append(lathe("stove_hat", [(.11, 5.5), (.11, 5.53), (.03, 5.62), (.012, 5.62)], 6, C.METAL_D, c=(-.7, -.8, 0)))
    P.append(C.drum("stove_collar", (-.7, -.8, 4.42), (-.7, -.8, 4.48), .08, C.RUST_D, 6))
    # outside stair + landing at +X
    LX0, LX1, W = BX + .02, 2.8, .45
    P.append(C.block("landing", ((LX0 + LX1) / 2, 0, Z_BR - .03), (LX1 - LX0, 1.0, .06), WOOD_S))
    for y in (-.45, .45):
        P.append(C.block(f"landing_leg{y}", (LX1 - .08, y, (Z_BR - .06) / 2), (.1, .1, Z_BR - .06), WOOD_S))
        P.append(C.beam(f"landing_brace{y}", (LX1 - .08, y, .35), (LX0 + .1, y, 1.2), .05, .05, WOOD_S, up=(0, 1, 0)))
    steps, foot, ZF = 10, 2.8 + 2.9, .16                                 # ten steps down to a foot tread at z = ZF
    ztop = lambda x: Z_BR + (ZF - Z_BR) * (x - LX1) / (foot - LX1)         # tread line
    for y in (-.4, .4):
        P.append(C.beam(f"stringer{y}", (LX1, y, Z_BR - .08), (foot, y, ZF - .08), .1, .06, WOOD_S, up=(0, 1, 0)))
    for k in range(steps):
        x = LX1 + (foot - LX1) * (k + .5) / steps
        P.append(C.block(f"tread{k}", (x, 0, Z_BR - (Z_BR - ZF) * (k + 1) / steps - .025), ((foot - LX1) / steps + .02, .88, .05), WOOD_G))
    for y in (-.45, .45):                                                    # handrail: sloped rails + posts, and the landing rail
        P.append(C.beam(f"hand{y}", (LX1, y, Z_BR + .95), (foot, y, ZF + .95), .05, .05, WOOD_S, up=(0, 1, 0)))
        P.append(C.beam(f"hand_mid{y}", (LX1, y, Z_BR + .5), (foot, y, ZF + .5), .04, .04, WOOD_S, up=(0, 1, 0)))
        P.append(C.beam(f"land_rail{y}", (LX0, y, Z_BR + .95), (LX1, y, Z_BR + .95), .05, .05, WOOD_S, up=(0, 1, 0)))
        for x in (LX1, (LX1 + foot) / 2, foot - .03):
            z0, z1 = max(0, ztop(x) - .1), ztop(x) + .95
            P.append(C.block(f"hpost{y}{x}", (x, y, (z0 + z1) / 2), (.07, .07, z1 - z0), WOOD_S))
        P.append(C.block(f"lpost{y}", (LX0 + .05, y, Z_BR + .45), (.07, .07, .95), WOOD_S))
    # lamp bracket on the +Y wall, cables on insulators at -X, a downpipe
    P.append(C.beam("lamp_arm", (1.6, BY + .02, 3.5), (1.6, BY + .55, 3.62), .05, .04, C.METAL_D, up=(1, 0, 0)))
    P.append(C.beam("lamp_curl", (1.6, BY + .02, 3.78), (1.6, BY + .5, 3.62), .035, .03, C.METAL_D, up=(1, 0, 0)))
    P.append(lathe("lamp", [(.01, 3.6), (.05, 3.58), (.1, 3.5), (.1, 3.45), (.04, 3.42)], 6, C.METAL_D, c=(1.6, BY + .55, 0)))
    P.append(C.block("lamp_bulb", (1.6, BY + .55, 3.43), (.05, .05, .04), C.WHITE_L))
    for k, z in enumerate((3.25, 3.5, 3.75)):
        P.append(C.block(f"arm{k}", (-BX - .1, .85, z), (.2, .05, .05), C.METAL_D))
        P.append(lathe(f"ins{k}", [(.04, 0), (.04, .02), (.025, .05), (.02, .08)], 4, CONS, c=(-BX - .2, .85, z - .02)))
        P.append(tube_path(f"wire{k}", [(-BX - .2, .85, z + .06), (-BX - 1.1, .85 + .1 * k, z - .12), (-BX - 1.6, .85 + .2 * k, z - .4)], .01, C.BLACK, 3))
    P.append(tube_path("downpipe", [(-1.72, BY + .15, 3.95), (-1.72, BY + .15, .45), (-1.72, BY + .27, .3), (-1.72, BY + .35, .22)], .05, C.METAL, 4))
    return C.join_all("signal_box", P)


# ================================================================ build
SKIN_OF = {
    "railcar_boxcar": {PLK_A: "tex_rc_plank_a", PLK_B: "tex_rc_plank_b", ROOF: "tex_rc_roof", STL: "tex_rc_steel", RST: "tex_rc_rust",
                       WDK: "tex_rc_wood_dark", WGR: "tex_rc_wood_grey"},
    "rail_platform": {CON: "tex_rc_conc", CONL: "tex_rc_conc_l", ASPH: "tex_rc_asphalt", PST: "tex_rc_paint_steel", ZINC: "tex_rc_zinc",
                      WOOD_P: "tex_rc_wood_dark", WOOD_G: "tex_rc_wood_grey", RUST_P: "tex_rc_rust"},
    "signal_box": {BRK: "tex_brick", BRK_D: "tex_brick", GRN: "tex_rc_green", GRN_D: "tex_rc_green_d", TILE: "tex_rc_tile", CONS: "tex_rc_conc",
                   WOOD_S: "tex_rc_wood_dark", WOOD_G: "tex_rc_wood_grey"},
}
SKIN_OF["railcar_boxcar_tipped"] = SKIN_OF["railcar_boxcar"]
MODELS = {"railcar_boxcar": boxcar_derailed, "railcar_boxcar_tipped": boxcar_tipped, "rail_platform": rail_platform, "signal_box": signal_box}
HERO = (1.0, 1.3, .7)
VIEWS = (("left", (0, 1, 0)), ("front", (-1, 0, 0)), ("top", (0, -.001, 1)), ("hero", HERO), ("hero2", (-1.0, -1.3, .7)))


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    if short.startswith("railcar"):
        reuv_planar(ob, "tex_rc_roof")
    if short == "signal_box":
        reuv_vertical(ob, "tex_rc_green")
        sh = Vector((0, 0, 0))
    else:
        sh = settle(ob)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=HERO)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in VIEWS:
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
