"""Workshop and store props of catalog E7 (docs/superpowers/specs/art/props-common-set-design.md, sheet catalog_e7_workshop_and_stores):
tool_chest_open/_closed, shelf_steel, tyre_rack, parts_cabinet_closed/_open, trolley_jack, gas_cylinders, fire_extinguisher,
ladder_step, engine_stand. Built by build_props_int_shop.py (the entry point); helpers in build_props_int_lib.py.

Metres, Z up, origin at the floor centre of the body, +Y front (the sheets' first view is seen from +Y, so image-left is +X).
"""
import math
import random

import bmesh
from mathutils import Vector

import build_props_int_lib as L
from build_props_int_lib import C, bx, carton, group, loft, lathe, obj, paint, skin, solid, tube_path

SK_CHEST = {C.FIELD: "tex_ip_chest"}
SK_STEEL = {C.STEEL: "tex_ip_steel", C.STEEL_D: "tex_ip_steel"}


# ---------------------------------------------------------------- 1 tool chest

def tool_chest(open_):
    """Rolling tool chest 0.68 x 0.45 x 0.93 on four casters: a dark carcass with painted side panels and lid, a lock band and
    six drawers (shallow ones above, tall below) with a pull bar each, a loop handle on the +X side. Open: the fourth drawer is
    pulled out 0.3 m (a tray with a spanner in it)."""
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * .27, sy * .17
            parts.append(C.drum(f"wh{sx}{sy}", (x, y - .018, .05), (x, y + .018, .05), .05, C.RUBBER, 8))
            parts.append(bx(f"fork{sx}{sy}", (x - .03, x + .03), (y - .03, y + .03), (.09, .125), C.STEEL_D))
    parts.append(bx("core", (-.33, .33), (-.21, .21), (.125, .88), C.METAL_D))
    for s in (-1, 1):
        parts.append(bx(f"side{s}", (s * .33, s * .345) if s > 0 else (s * .345, s * .33), (-.225, .21), (.13, .88), C.FIELD))
    parts.append(bx("back", (-.345, .345), (-.225, -.21), (.13, .88), C.FIELD))
    parts.append(bx("top", (-.35, .35), (-.235, .235), (.88, .93), C.FIELD))
    parts.append(bx("lock", (-.02, .02), (.225, .237), (.815, .84), C.BRASS_L))
    z, pulled = .855, 3
    for i, h in enumerate((.065, .065, .065, .12, .14, .17)):
        z0, z1 = z - h, z
        z = z0 - .012
        dy = .3 if (open_ and i == pulled) else 0.0
        parts.append(bx(f"front{i}", (-.325, .325), (.205 + dy, .225 + dy), (z0, z1), C.FIELD))
        parts.append(bx(f"pull{i}", (-.22, .22), (.225 + dy, .25 + dy), (z1 - .04, z1 - .02), C.STEEL_L))
        if open_ and i == pulled:
            parts.append(bx("tray_floor", (-.3, .3), (.2, .505), (z0 + .01, z0 + .022), C.STEEL_D))
            for s in (-1, 1):
                parts.append(bx(f"tray_side{s}", (s * .29, s * .3) if s > 0 else (s * .3, s * .29), (.2, .505), (z0 + .01, z1 - .012), C.STEEL_D))
            parts.append(C.beam("spanner", (.12, .3, z0 + .03), (-.12, .42, z0 + .03), .03, .008, C.STEEL_L, up=(0, 0, 1)))
            parts.append(bx("spanner_head", (-.15, -.1), (.4, .45), (z0 + .026, z0 + .034), C.STEEL_L))
    for sy in (-1, 1):                                                                    # the loop handle on +X
        parts.append(bx(f"hpost{sy}", (.345, .405), (sy * .15 - .015, sy * .15 + .015), (.82, .85), C.STEEL_L))
    parts.append(bx("hbar", (.39, .42), (-.165, .165), (.82, .85), C.STEEL_L))
    return C.join_all("tool_chest", parts)


# ---------------------------------------------------------------- 2 steel shelving

def shelf_steel():
    """Industrial steel shelving 1.5 x 0.5 x 1.55: four angle posts, five shelf pans (a lip front and back) on side rails,
    cardboard boxes (two open) on three shelves, a coiled hose on the second and the top shelf bare."""
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(bx(f"post{sx}{sy}", (sx * .73 - .02, sx * .73 + .02), (sy * .23 - .02, sy * .23 + .02), (0, 1.55), C.STEEL))
    levels = [.10, .455, .81, 1.165, 1.52]
    for k, z in enumerate(levels):
        parts.append(bx(f"pan{k}", (-.72, .72), (-.24, .24), (z - .01, z + .01), C.STEEL_L))
        for s in (-1, 1):
            y0, y1 = (.238, .25) if s > 0 else (-.25, -.238)
            parts.append(bx(f"lip{k}{s}", (-.72, .72), (y0, y1), (z - .04, z + .02), C.STEEL_L))
            parts.append(bx(f"rail{k}{s}", (s * .715 - .01, s * .715 + .01), (-.23, .23), (z - .05, z - .01), C.STEEL))
    t = lambda k: levels[k] + .01
    parts += carton("b3a", -.5, 0, t(3), .3, .26, .16) + carton("b3b", -.2, 0, t(3), .22, .22, .1)       # top shelf stays bare
    parts += carton("b2a", .5, 0, t(2), .32, .28, .2, open_=True) + carton("b2b", .17, 0, t(2), .2, .2, .08, yaw=14)
    parts += carton("b0a", .52, 0, t(0), .32, .3, .22, open_=True) + carton("b0b", .2, 0, t(0), .28, .28, .16, yaw=6) \
        + carton("b0c", -.08, 0, t(0), .26, .24, .12, yaw=-8)
    pts = [(-.42 + math.cos(a) * r, math.sin(a) * r, t(1) + .02 + .033 * a / (2 * math.pi))
           for a, r in ((2 * math.pi * i / 7, .17 - .006 * i) for i in range(15))]
    parts.append(tube_path("hose", pts, .02, C.RUBBER, 4))
    parts.append(tube_path("hose_tail", [pts[-1], (-.24, .06, t(1) + .03), (-.2, .1, t(1) + .02)], .02, C.RUBBER, 4))
    return C.join_all("shelf_steel", parts)


# ---------------------------------------------------------------- 3 tyre rack

def tyre(name, cx, cy, cz, tilt, n=11, ro=.31, ri=.19, hw=.1):
    """A tyre standing on edge, axle along X (0.62 across, 0.2 wide): a 6-point section round n segments, leaning by `tilt` degrees
    about Y; the tread faces alternate two blacks so the tread reads."""
    prof = [(ri, -hw + .005), (ro - .035, -hw), (ro, -hw * .62), (ro, hw * .62), (ro - .035, hw), (ri, hw - .005)]
    th = math.radians(tilt)
    bm = bmesh.new()
    rings = []
    for r, w in prof + [prof[0]]:
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            x, z = w, r * math.sin(a)
            ring.append(Vector((x * math.cos(th) + z * math.sin(th) + cx, r * math.cos(a) + cy, -x * math.sin(th) + z * math.cos(th) + cz)))
        rings.append(ring)
    skin(bm, rings, caps=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    ob = obj(name, bm, C.RUBBER)
    paint(ob, lambda f: L.RUBBER_L if 2 * n <= f.index < 3 * n and f.index % 2 else None)
    return ob


def tyre_rack():
    """Tyre rack 1.2 x 0.72 x 1.9: four posts, a top and a middle level of rails and a floor of cross rails, a diagonal brace in
    each upper side frame; three tyres standing leaning at the bottom and one on the middle level."""
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(bx(f"post{sx}{sy}", (sx * .58 - .025, sx * .58 + .025), (sy * .33 - .025, sy * .33 + .025), (0, 1.9), C.STEEL_D))
    for sy in (-1, 1):
        for z0, z1 in ((1.85, 1.9), (1.0, 1.05)):
            parts.append(bx(f"xr{sy}{z0}", (-.58, .58), (sy * .33 - .02, sy * .33 + .02), (z0, z1), C.STEEL_D))
    for sx in (-1, 1):
        parts.append(bx(f"ytop{sx}", (sx * .58 - .02, sx * .58 + .02), (-.33, .33), (1.85, 1.9), C.STEEL_D))
        parts.append(C.beam(f"brace{sx}", (sx * .58, -.33, 1.05), (sx * .58, .33, 1.85), .04, .03, C.STEEL_D, up=(1, 0, 0)))
    for x in (-.58, -.25, .58):
        parts.append(bx(f"ymid{x}", (x - .02, x + .02), (-.33, .33), (1.0, 1.05), C.STEEL_D))
    for sy in (-1, 1):
        parts.append(bx(f"xfloor{sy}", (-.58, .58), (sy * .33 - .02, sy * .33 + .02), (.0, .04), C.STEEL_D))
    for x in (-.58, -.3, .0, .3, .58):
        parts.append(bx(f"yfloor{x}", (x - .02, x + .02), (-.33, .33), (.0, .04), C.STEEL_D))
    for i, (x, tilt) in enumerate(((.38, 16), (.14, 3), (-.1, -4))):
        parts.append(tyre(f"tyre{i}", x, 0, .04 + .31, tilt))
    parts.append(tyre("tyre_top", -.25, .0, 1.05 + .31, -5))
    return C.join_all("tyre_rack", parts)


# ---------------------------------------------------------------- 4 small-parts cabinet

def parts_cabinet(open_):
    """Small-parts drawer cabinet 0.5 x 0.29 x 0.62 on four feet: a dark carcass with painted side and back panels, 4 x 6 tiny
    drawers each with a pull knob. Open: three of them (one in the middle, two lower) are pulled out 0.14 m as small trays."""
    parts = [bx("core", (-.235, .235), (-.135, .135), (.04, .62), C.METAL_D)]
    for s in (-1, 1):
        parts.append(bx(f"side{s}", (s * .235, s * .25) if s > 0 else (s * .25, s * .235), (-.145, .135), (.04, .62), C.FIELD))
        for sy in (-1, 1):
            parts.append(bx(f"foot{s}{sy}", (s * .2 - .025, s * .2 + .025), (sy * .1 - .025, sy * .1 + .025), (0, .04), C.STEEL_D))
    parts.append(bx("back", (-.25, .25), (-.145, -.13), (.04, .62), C.FIELD))
    parts.append(bx("top", (-.255, .255), (-.15, .14), (.62, .635), C.FIELD))
    out = {(1, 2), (2, 4), (0, 5)} if open_ else set()                                    # (column, row from the top)
    for r in range(6):
        for c in range(4):
            x, zt = -.1725 + c * .115, .612 - r * .098
            dy = .14 if (c, r) in out else 0.0
            parts.append(bx(f"d{c}{r}", (x - .052, x + .052), (.13 + dy, .148 + dy), (zt - .088, zt), C.FIELD))
            parts.append(bx(f"k{c}{r}", (x - .022, x + .022), (.148 + dy, .162 + dy), (zt - .05, zt - .038), C.STEEL_L))
            if dy:                                                                       # the visible part of the tray
                parts.append(bx(f"t{c}{r}", (x - .048, x + .048), (.13, .13 + dy), (zt - .084, zt - .076), C.STEEL_D))
                for sx in (-1, 1):
                    parts.append(bx(f"tw{c}{r}{sx}", (x + sx * .046 - .003, x + sx * .046 + .003), (.13, .13 + dy), (zt - .084, zt - .04), C.STEEL_D))
    return C.join_all("parts_cabinet", parts)


# ---------------------------------------------------------------- 5 trolley jack

def trolley_jack():
    """Trolley jack, 1.1 long (X) x 0.29: two big front wheels at +X, the saddle on two lift arms, a low chassis with the pump
    housing, two small rear casters at -X and the pump handle rising 38 degrees from the back."""
    X = lambda u: -u
    parts = []
    for s in (-1, 1):
        parts.append(C.drum(f"fw{s}", (X(.075), s * .13 - .018, .045), (X(.075), s * .13 + .018, .045), .05, C.RUBBER, 8))
        parts.append(C.drum(f"rw{s}", (X(.66), s * .125 - .014, .035), (X(.66), s * .125 + .014, .035), .035, C.RUBBER, 6))
        parts.append(bx(f"fork{s}", (X(.69), X(.63)), (s * .125 - .02, s * .125 + .02), (.05, .11), C.STEEL_D))
        parts.append(bx(f"rail{s}", (X(.66), X(.12)), (s * .105 - .01, s * .105 + .01), (.06, .13), C.STEEL_D))
        parts.append(C.beam(f"arm{s}", (X(.22), s * .075, .1), (X(.07), s * .075, .2), .06, .025, C.STEEL_D, up=(0, 1, 0)))
    parts.append(C.drum("axle", (X(.075), -.145, .045), (X(.075), .145, .045), .012, C.STEEL_L, 5))
    parts.append(bx("cross", (X(.2), X(.12)), (-.115, .115), (.07, .13), C.STEEL_D))
    parts.append(bx("housing", (X(.52), X(.22)), (-.095, .095), (.13, .22), C.STEEL_D))
    parts.append(C.drum("pump", (X(.42), 0, .22), (X(.42), 0, .32), .035, C.STEEL_L, 6))
    parts.append(bx("post", (X(.095), X(.055)), (-.02, .02), (.2, .235), C.STEEL_D))
    parts.append(C.drum("pad", (X(.075), 0, .235), (X(.075), 0, .26), .05, C.METAL, 8))
    parts.append(bx("socket", (X(.68), X(.5)), (-.03, .03), (.1, .16), C.STEEL_D))
    tip = (X(.66 + .6 * math.cos(math.radians(38))), 0, .13 + .6 * math.sin(math.radians(38)))
    mid = (X(.66 + .45 * math.cos(math.radians(38))), 0, .13 + .45 * math.sin(math.radians(38)))
    parts.append(C.drum("handle", (X(.66), 0, .13), mid, .016, C.STEEL_L, 6))
    parts.append(C.drum("grip", mid, tip, .021, C.RUBBER, 6))
    return C.join_all("trolley_jack", parts)


# ---------------------------------------------------------------- 6 gas cylinders

def cylinder(name, cx, regulator):
    prof = [(.10, 0), (.115, .01), (.116, .05), (.116, .86), (.108, .94), (.085, 1.0), (.05, 1.04), (.04, 1.06)]
    parts = [lathe(name + "_body", prof, 10, C.GREEN, c=(cx, 0, 0)),
             C.drum(name + "_neck", (cx, 0, 1.055), (cx, 0, 1.1), .03, C.BRASS_L, 6)]
    if regulator:
        parts.append(bx(name + "_valve", (cx - .028, cx + .028), (-.028, .028), (1.1, 1.15), C.BRASS_L))
        parts.append(C.drum(name + "_wheel", (cx, 0, 1.15), (cx, 0, 1.165), .04, C.STEEL, 8))
        parts.append(C.drum(name + "_reg", (cx, .0, 1.125), (cx, .075, 1.125), .032, C.BRASS_L, 8))
        parts.append(C.drum(name + "_gauge", (cx, .075, 1.125), (cx, .09, 1.125), .046, C.STEEL_D, 8))
        parts.append(C.drum(name + "_face", (cx, .09, 1.125), (cx, .094, 1.125), .034, C.WHITE_L, 8))
        parts.append(C.beam(name + "_out", (cx, 0, 1.105), (cx + .1, 0, 1.105), .022, .022, C.BRASS_L, up=(0, 0, 1)))
    else:
        parts.append(lathe(name + "_cap", [(.072, 1.04), (.08, 1.09), (.072, 1.15), (.045, 1.19), (.022, 1.2)], 8, C.STEEL_L, c=(cx, 0, 0)))
    return parts


def gas_cylinders():
    """Two gas cylinders (0.23 across, 1.2 tall with the fittings) side by side, a strap round both: the +X one with a valve,
    hand wheel and a pressure gauge on the front, the -X one under a domed protective cap."""
    parts = cylinder("a", .135, True) + cylinder("b", -.135, False)
    parts.append(bx("strap_b", (-.263, .263), (-.128, -.116), (.7, .74), C.STEEL_D))
    parts.append(bx("strap_f", (-.263, .263), (.116, .128), (.7, .74), C.STEEL_D))
    for sx in (-1, 1):
        parts.append(bx(f"strap_s{sx}", (sx * .257 - .006, sx * .257 + .006), (-.12, .12), (.7, .74), C.STEEL_D))
    return C.join_all("gas_cylinders", parts)


# ---------------------------------------------------------------- 7 fire extinguisher

def fire_extinguisher():
    """Wall-mounted extinguisher: back plate on y = -0.1 and a cylinder 0.16 across, 0.5 tall, hung with its foot at z = 0.55: domed
    ends, two black straps, a blank pale label on the front, the valve head with a lever and a squeeze handle, a black hose looping
    down the +X side to a nozzle clipped near the foot."""
    cy = -.1 + .012 + .08
    prof = [(.045, .56), (.072, .575), (.08, .63), (.08, .95), (.07, 1.0), (.045, 1.03)]
    parts = [lathe("body", prof, 8, C.RED, c=(0, cy, 0)),
             bx("plate", (-.045, .045), (-.1, -.088), (.64, .96), C.STEEL_D),
             C.drum("neck", (0, cy, 1.03), (0, cy, 1.07), .03, C.METAL, 6),
             bx("head", (-.03, .03), (cy - .045, cy + .075), (1.06, 1.1), C.METAL),
             C.beam("lever", (.0, cy + .075, 1.08), (-.02, cy - .02, 1.13), .03, .012, C.RED_D, up=(1, 0, 0)),
             C.beam("squeeze", (.0, cy - .045, 1.075), (.0, cy + .1, 1.1), .03, .012, C.RED_D, up=(1, 0, 0)),
             bx("label", (-.05, .05), (cy + .078, cy + .084), (.74, .92), C.WHITE_L)]
    for k, z in enumerate((.69, .9)):
        parts.append(C.drum(f"strap{k}", (0, cy, z - .02), (0, cy, z + .02), .085, C.RUBBER, 8))
        parts.append(bx(f"arm{k}", (-.02, .02), (-.1, cy - .06), (z - .02, z + .02), C.STEEL_D))
    path = [(.03, cy + .02, 1.08), (.1, cy + .01, 1.06), (.115, cy, .95), (.115, cy, .78), (.1, cy, .66), (.07, cy + .035, .62)]
    parts.append(tube_path("hose", path, .014, C.RUBBER, 4))
    parts.append(C.drum("nozzle", (.07, cy + .035, .6), (.06, cy + .045, .66), .022, C.METAL, 6))
    return C.join_all("fire_extinguisher", parts)


# ---------------------------------------------------------------- 8 step ladder

def ladder_step():
    """Wooden step ladder 0.5 wide, 0.75 deep at the foot, 1.05 tall: two front rails with four treads, two back rails with
    rungs and an X brace, a top deck and a steel spreader on each side."""
    parts = []
    fy, ty = .375, .09                                                                     # foot and top y of the front legs
    for s in (-1, 1):
        x = s * .235
        parts.append(C.beam(f"fl{s}", (x, fy, 0), (x, ty, 1.04), .05, .035, C.WOOD, up=(0, 1, 0)))
        parts.append(C.beam(f"bl{s}", (x, -fy, 0), (x, -ty, 1.04), .045, .03, C.WOOD, up=(0, 1, 0)))
        yz = fy - (fy - ty) * .47 / 1.04
        parts.append(C.beam(f"sp{s}", (x, yz, .47), (x, -yz, .47), .03, .012, C.STEEL, up=(1, 0, 0)))
    for k, z in enumerate((.24, .47, .7, .92)):
        y = fy - (fy - ty) * z / 1.04
        parts.append(bx(f"tread{k}", (-.25, .25), (y - .08, y + .08), (z - .014, z + .014), C.WOOD_L))
    for k, z in enumerate((.3, .8)):
        y = -(fy - (fy - ty) * z / 1.04)
        parts.append(bx(f"rung{k}", (-.235, .235), (y - .02, y + .02), (z - .02, z + .02), C.WOOD))
    parts.append(C.beam("xa", (-.23, -fy + (fy - ty) * .1, .1), (.23, -fy + (fy - ty) * .75, .78), .04, .014, C.WOOD_D, up=(0, 1, 0)))
    parts.append(C.beam("xb", (.23, -fy + (fy - ty) * .1, .1), (-.23, -fy + (fy - ty) * .75, .78), .04, .014, C.WOOD_D, up=(0, 1, 0)))
    parts.append(bx("deck", (-.26, .26), (-.13, .13), (1.04, 1.07), C.WOOD_L))
    return C.join_all("ladder_step", parts)


# ---------------------------------------------------------------- 9 engine on a stand

def engine_stand():
    """V8 block on a rolling engine stand (1.0 x 0.6 x 0.95): an H frame on four casters, a post at +X carrying a round mounting
    plate with a crank, the block bolted to the plate through its bell housing: crankcase, two banks of four bare bores in a V, an
    oil pan, and a lifting chain hanging down the -X end."""
    parts = []
    for s in (-1, 1):
        parts.append(bx(f"rail{s}", (-.5, .42), (s * .25 - .03, s * .25 + .03), (.09, .15), C.STEEL_D))
        for x in (-.46, .38):
            parts.append(C.drum(f"wh{x}{s}", (x, s * .25 - .018, .045), (x, s * .25 + .018, .045), .045, C.RUBBER, 6))
            parts.append(bx(f"fk{x}{s}", (x - .025, x + .025), (s * .25 - .035, s * .25 + .035), (.07, .09), C.STEEL_D))
        parts.append(C.beam(f"gus{s}", (.38, s * .25, .15), (.38, s * .06, .5), .05, .03, C.STEEL_D, up=(1, 0, 0)))
    parts.append(bx("cross", (.33, .43), (-.28, .28), (.09, .15), C.STEEL_D))
    parts.append(bx("post", (.33, .43), (-.05, .05), (.15, .64), C.STEEL_D))
    parts.append(C.drum("plate", (.3, 0, .62), (.34, 0, .62), .17, C.STEEL, 8))
    parts.append(C.drum("hub", (.34, 0, .62), (.46, 0, .62), .04, C.STEEL_L, 6))
    parts.append(C.beam("crank", (.46, -.1, .62), (.46, .1, .62), .03, .03, C.STEEL_L, up=(1, 0, 0)))
    parts.append(C.drum("bell", (.2, 0, .62), (.3, 0, .62), .15, C.TIMBER, 8))
    parts.append(bx("case", (-.3, .2), (-.185, .185), (.46, .63), C.TIMBER))
    for s in (-1, 1):
        bank = [bx(f"bank{s}", (-.28, .24), (-.085, .085), (-.095, .095), C.TIMBER)]
        for i in range(4):
            bank.append(bx(f"bore{s}{i}", (-.2 + i * .115 - .033, -.2 + i * .115 + .033), (-.04, .04), (.094, .1), C.BLACK))
        parts.append(group(bank, f"bankg{s}", pos=(-.04, s * .115, .69), rot=(-s * 30, 0, 0)))
    parts.append(bx("pan", (-.26, .18), (-.15, .15), (.33, .46), C.TIMBER_D))
    parts.append(bx("sump", (-.14, .08), (-.12, .12), (.27, .33), C.TIMBER_D))
    chain = [(-.27, .08, .84), (-.33, .15, .78), (-.345, .22, .66), (-.345, .24, .52), (-.345, .24, .4), (-.345, .24, .3)]
    pts = [Vector(c) for c in chain]
    for a, b in zip(pts, pts[1:]):                                                         # four links on every leg of the path
        for j in range(3):
            p, q = a.lerp(b, j / 3), a.lerp(b, (j + 1) / 3)
            parts.append(C.beam(f"lk{len(parts)}", p, q, .03 if j % 2 else .018, .018 if j % 2 else .03, C.STEEL_L, up=(1, 0, 0)))
    return C.join_all("engine_stand", parts)


MODELS = {
    "tool_chest_open": (lambda: tool_chest(True), SK_CHEST, {}),
    "tool_chest_closed": (lambda: tool_chest(False), SK_CHEST, {}),
    "shelf_steel": (shelf_steel, {**SK_STEEL, L.CARD: "tex_ip_card"}, {}),
    "tyre_rack": (tyre_rack, SK_STEEL, {}),
    "parts_cabinet_closed": (lambda: parts_cabinet(False), SK_CHEST, {}),
    "parts_cabinet_open": (lambda: parts_cabinet(True), SK_CHEST, {}),
    "trolley_jack": (trolley_jack, SK_STEEL, {"centre": True}),
    "gas_cylinders": (gas_cylinders, {C.GREEN: "tex_ip_cyl"}, {}),
    "fire_extinguisher": (fire_extinguisher, {C.RED: "tex_ip_red"}, {"lift": False}),
    "ladder_step": (ladder_step, {C.WOOD: "tex_ip_pine", C.WOOD_L: "tex_ip_pine"}, {}),
    "engine_stand": (engine_stand, {**SK_STEEL, C.TIMBER: "tex_ip_engine"}, {"centre": True}),
}
