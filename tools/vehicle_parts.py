"""Shared pieces for the vehicle builders (tools/build_vehicles.py): lofts, wheels, seats, a connected glasshouse with
separate transparent panes, an open interior and a visible underbody.

Metres, Z up, the vehicle faces +Y. Glass is the only non-palette material: one "glass" material with alpha blending.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from build_ak import obj, skin  # noqa: E402
from build_props_common import BLACK, METAL, METAL_D, RUBBER, RUST_D, STEEL, STEEL_D, STEEL_L, beam, block, drum, tube  # noqa: E402

GLASS = (1, 1)
SEAT = (2, 1)
CHAR, CHAR_D = (11, 0), (15, 1)


# ---------------------------------------------------------------- shapes

def loft(name, stations, color):
    """Cross-sections along Y: (y, half profile [(x, z) bottom to top]); mirrored into full rings."""
    rings = []
    for y, half in stations:
        rings.append([Vector((x, y, z)) for x, z in half] + [Vector((-x, y, z)) for x, z in reversed(half)])
    bm = bmesh.new()
    skin(bm, rings)
    return obj(name, bm, color)


def boxy(w, zb, zt):
    """A chamfered box cross-section, half profile."""
    return [(w * .94, zb), (w, zb + .1), (w, zt - .1), (w * .92, zt), (w * .55, zt)]


def round_ring(w, zb, zt, n=6, e=.62):
    """A rounded cross-section (superellipse), half profile from the bottom to the top."""
    zm, hz = (zb + zt) / 2, (zt - zb) / 2
    out = []
    for k in range(n):
        a = math.radians(-90 + (k + .5) * 180 / n)
        c, s = math.cos(a), math.sin(a)
        out.append((w * math.copysign(abs(c) ** e, c), zm + hz * math.copysign(abs(s) ** e, s)))
    return out


def wheel(name, x, y, z, r, width, tyre=RUBBER, rim=STEEL, sides=14, rim_r=None, bare=False):
    """Tyre and hub on the X axis; outward is the sign of x. bare: a burnt wheel, rim only."""
    out = x / abs(x)
    parts = []
    if not bare:
        parts.append(drum(name + "_tyre", (x - out * width / 2, y, z), (x + out * width / 2, y, z), r, tyre, sides))
    parts.append(drum(name + "_hub", (x - out * width * .3, y, z), (x + out * width * .56, y, z), rim_r or r * .55, rim, 6))
    return parts


def seat_row(x_list, y, z, color=SEAT):
    """Bench cushions and backs, z is the floor they stand on."""
    parts = []
    for i, x in enumerate(x_list):
        parts.append(block(f"seat{y}_{i}", (x, y, z + .06), (.52, .5, .12), color))
        parts.append(block(f"seatback{y}_{i}", (x, y - .26, z + .22), (.52, .1, .42), color))
    return parts


# ---------------------------------------------------------------- glass

def glass_material():
    mat = bpy.data.materials.get("glass")
    if mat:
        return mat
    mat = bpy.data.materials.new("glass")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (.62, .78, .86, 1)
    bsdf.inputs["Alpha"].default_value = .22
    bsdf.inputs["Roughness"].default_value = .05
    mat.surface_render_method = "BLENDED"
    mat.diffuse_color = (.62, .78, .86, .22)
    return mat


def slab(name, pts, t=.012, glass=True, color=GLASS):
    """A thin panel through four corner points (in order around the panel), t thick, centred on the plane."""
    p = [Vector(q) for q in pts]
    n = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
    bm = bmesh.new()
    a = [bm.verts.new(q - n * t / 2) for q in p]
    b = [bm.verts.new(q + n * t / 2) for q in p]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(4):
        bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    o = obj(name, bm, color)
    if glass:
        o.data.materials[0] = glass_material()
    return o


# ---------------------------------------------------------------- the connected glasshouse

def glasshouse(parts, belt, roof, wb, wr, front, rear, mids, body, dark, burnt=False, gap=.04, t=.065,
               rear_glass=True, roof_slab=True):
    """Frame and panes of a car cabin standing on a beltline at z=belt.

    wb, wr: half width of the cabin at the belt and at the roof. front / rear: (y at the belt, y at the roof) of the
    windscreen / rear window. mids: pillars between the side windows, each (y at the belt, y at the roof), front to rear.
    The A pillar, mids and C pillar, the belt rail, the roof rails, both headers and the roof slab all overlap, so it
    is one connected frame; each window is its own pane. Burnt: frame only.
    """
    xz = lambda z: wb + (wr - wb) * (z - belt) / (roof - belt)
    yz = lambda d, z: d[0] + (d[1] - d[0]) * (z - belt) / (roof - belt)
    pillars = [front] + list(mids) + [rear]
    for s in (-1, 1):
        for i, d in enumerate(pillars):
            w = t * (1.6 if i == len(pillars) - 1 else 1.0)
            parts.append(beam("pillar", (s * xz(belt), d[0], belt - .02), (s * xz(roof), d[1], roof + .01), w, t, dark, up=(0, 0, 1)))
        parts.append(beam("belt_rail", (s * wb, front[0], belt), (s * wb, rear[0], belt), .07, .05, dark))
        parts.append(beam("roof_rail", (s * xz(roof), front[1], roof), (s * xz(roof), rear[1], roof), .07, .05, dark))
    parts.append(block("header_front", (0, front[1], roof), (2 * xz(roof), .07, .06), dark))
    parts.append(block("header_rear", (0, rear[1], roof), (2 * xz(roof), .07, .06), dark))
    ymid = (front[1] + rear[1]) / 2
    if roof_slab:
        parts.append(block("roof", (0, ymid, roof + .035), (2 * xz(roof) + .06, front[1] - rear[1] + .1, .05), body, bevel=.012))
    if burnt:
        return
    zb, zt = belt + .03, roof - .03
    # windscreen and rear window: one pane each between the pillars
    for name, d in (("windscreen", front), ("rear_window", rear)):
        if name == "rear_window" and not rear_glass:
            continue
        parts.append(slab(name, [(-(xz(zb) - gap), yz(d, zb), zb), ((xz(zb) - gap), yz(d, zb), zb),
                                 ((xz(zt) - gap), yz(d, zt), zt), (-(xz(zt) - gap), yz(d, zt), zt)]))
    # side windows: one pane per bay between neighbouring pillars
    for s in (-1, 1):
        for a, b in zip(pillars, pillars[1:]):
            pts = [(s * xz(z), yz(d, z) + sg * gap * 1.2, z)
                   for z, d, sg in ((zb, a, -1), (zb, b, 1), (zt, b, 1), (zt, a, -1))]
            parts.append(slab("window", pts))


def interior(parts, belt, wb, y_front, y_rear, rows, floor, burnt=False, wheel_x=-.4, shelf=True):
    """Seats, dash, rear shelf and steering wheel seen through the windows. rows: [(xs, y)] seat rows on the floor."""
    for xs, y in rows:
        parts += seat_row(xs, y, floor + .025, color=CHAR_D if burnt else SEAT)
    if burnt:
        return
    inner = 2 * (wb - .06)
    parts.append(block("dash", (0, y_front - .13, belt - .14), (inner, .26, .28), SEAT))
    if shelf:
        parts.append(block("rear_shelf", (0, y_rear + .12, belt - .07), (inner, .24, .1), SEAT))
    parts.append(beam("column", (wheel_x, y_front - .15, belt - .2), (wheel_x, y_front - .42, belt - .1), .05, .05, METAL_D))
    ring = tube("steering", y_front - .45, y_front - .41, .19, .15, belt - .08, METAL_D, 8)
    ring.location.x = wheel_x
    parts.append(ring)


# ---------------------------------------------------------------- underbody

def underbody(parts, y0, y1, w, floor, wheel_z, front_y, rear_y, track, burnt=False):
    """Floor pan, chassis rails, axles, differential, driveshaft, engine sump, gearbox, exhaust, tank and springs.

    y0 / y1: rear and front extent, w: body half width, floor: z of the floor pan, wheel_z: axle height.
    """
    L = y1 - y0
    ym = (y0 + y1) / 2
    parts.append(block("floor_pan", (0, ym, floor), (2 * w - .2, L - .2, .05), METAL_D))
    for s in (-1, 1):
        parts.append(block("rail", (s * (w - .4), ym, floor - .09), (.09, L - .3, .12), STEEL_D))
    for y in (y1 - .45, (front_y + rear_y) / 2, y0 + .45):
        parts.append(block("cross", (0, y, floor - .08), (2 * (w - .4), .1, .09), STEEL_D))
    for y in (front_y, rear_y):
        parts.append(drum("axle", (-track, y, wheel_z), (track, y, wheel_z), .04, METAL_D, 6))
    parts.append(block("diff", (0, rear_y, wheel_z), (.3, .28, .26), STEEL_D))
    parts.append(drum("driveshaft", (0, rear_y, wheel_z + .04), (0, front_y - .35, floor - .1), .035, METAL, 6))
    parts.append(block("sump", (0, front_y + .1, floor - .1), (.5, .55, .14), STEEL_D))
    parts.append(block("gearbox", (0, front_y - .35, floor - .08), (.34, .5, .2), METAL_D))
    ex = .3 * w
    parts.append(drum("exhaust", (ex, front_y + .2, floor - .2), (ex, y0 - .05, floor - .2), .035, RUST_D, 6))
    parts.append(drum("muffler", (ex, rear_y - .15, floor - .19), (ex, rear_y - .7, floor - .19), .09, RUST_D, 8))
    parts.append(block("tank", (-.25 * w, rear_y - .6, floor - .14), (.7 * w, .55, .2), METAL))
    for s in (-1, 1):
        for y in (front_y, rear_y):
            parts.append(block("spring", (s * (track - .16), y, wheel_z + .08), (.05, .9, .03), STEEL_D))
            parts.append(block("hanger", (s * (track - .16), y, wheel_z + .03), (.03, .04, .1), STEEL_D))
