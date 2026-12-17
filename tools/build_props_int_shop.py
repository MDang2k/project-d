"""Builds the interior props of two designer sheets (docs/superpowers/specs/art/props-common-set-design.md):
catalog E7 workshop and stores (build_props_int_workshop.py): tool_chest_open/_closed, shelf_steel, tyre_rack,
parts_cabinet_closed/_open, trolley_jack, gas_cylinders, fire_extinguisher, ladder_step, engine_stand;
catalog E8 shop and station (this file): shop_counter_closed/_open, shop_shelf_empty, shop_shelf_green, fridge_open/_closed,
freezer_open/_closed, cash_register_open/_closed, sack_truck, notice_case, litter_bin_open/_closed.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_int_shop.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero = front right, hero2 = back left) into .superpowers/vehicle-work/props/ (git-excluded).
Rebuilding overwrites hand edits. Contact sheet: python tools/int_shop_sheet.py.

Metres, Z up, +Y front (the face the sheet's first view shows, seen from +Y: image-left is +X), origin at the floor centre of
the body (the open states keep the closed footprint: a pulled drawer or an open door sticks out of it), lowest point z = 0. The
extinguisher hangs at its real height with its back plate on y = -0.1. Collision comes from the layout box. Glass is left as
open frames (cracked panes keep a few shards): the repo has no shared glass material.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from mathutils import Vector  # noqa: E402

import build_props_int_lib as L  # noqa: E402
import build_props_int_workshop as W  # noqa: E402
from build_props_int_lib import C, bx, group, lathe, loft, paint, plate, rr, shell, solid, tube_path  # noqa: E402

SK_STEEL = W.SK_STEEL


# ---------------------------------------------------------------- 1 shop counter

def shop_counter(open_):
    """Shop counter 1.8 x 0.62 x 1.0: a plinth, plaster-coloured panels, a cupboard at +X (door shut, or swung open 100 degrees
    on its +X hinge to show a shelf), a glass display front at -X (steel frame, two openings, the +X pane cracked with shards
    hanging on the frame, a shelf and a floor inside, two lower panels) and a worn wooden top with the till niche cut into
    the +X end, open to the back."""
    P, D = C.CANVAS, C.METAL_D
    parts = [bx("plinth", (-.88, .88), (-.29, .29), (0, .1), D),
             bx("back", (-.9, .9), (-.31, -.29), (.1, .93), P),
             bx("end_p", (.88, .9), (-.31, .31), (.1, .93), P), bx("end_n", (-.9, -.88), (-.31, .31), (.1, .93), P),
             bx("part", (.27, .29), (-.29, .31), (.1, .93), P),
             bx("bottom", (-.88, .88), (-.29, .29), (.1, .12), (13, 1)),
             bx("shelf", (.29, .88), (-.29, .29), (.46, .48), (13, 1)),
             bx("rail_lo", (.29, .88), (.29, .31), (.1, .14), P), bx("rail_hi", (.29, .88), (.29, .31), (.68, .72), P),
             bx("front_hi", (.29, .88), (.29, .31), (.72, .93), P)]
    parts += [bx("top_a", (-.92, .32), (-.33, .33), (.93, 1.0), C.WOOD), bx("top_b", (.8, .92), (-.33, .33), (.93, 1.0), C.WOOD),
              bx("top_c", (.32, .8), (.06, .33), (.93, 1.0), C.WOOD),
              bx("niche_floor", (.32, .8), (-.29, .06), (.7, .72), (13, 1)),
              bx("niche_w1", (.32, .345), (-.31, .06), (.72, .93), C.WOOD), bx("niche_w2", (.775, .8), (-.31, .06), (.72, .93), C.WOOD),
              bx("niche_w3", (.32, .8), (.06, .085), (.72, .93), C.WOOD)]
    # the glass display
    parts += [bx("low_a", (-.88, -.32), (.29, .31), (.1, .4), P), bx("low_b", (-.3, .27), (.29, .31), (.1, .4), P),
              bx("low_div", (-.32, -.3), (.285, .315), (.1, .42), C.STEEL_D),
              bx("frame_lo", (-.9, .29), (.27, .315), (.39, .42), C.STEEL_D), bx("frame_hi", (-.9, .29), (.27, .315), (.86, .9), C.STEEL_D),
              bx("head", (-.9, .29), (.29, .31), (.9, .93), P)]
    for k, (x0, x1) in enumerate(((-.9, -.86), (-.33, -.29), (.25, .29))):
        parts.append(bx(f"mull{k}", (x0, x1), (.27, .315), (.42, .86), C.STEEL_D))
    parts += [bx("disp_floor", (-.88, .27), (-.29, .27), (.42, .44), C.WHITE_L), bx("disp_shelf", (-.88, .27), (-.29, .2), (.62, .635), (14, 0))]
    for k, tri in enumerate((((-.29, .86), (-.12, .86), (-.27, .74)), ((.25, .86), (.08, .86), (.2, .78)), ((.25, .44), (.1, .44), (.22, .58)),
                             ((-.29, .44), (-.14, .44), (-.28, .56)), ((.25, .78), (.2, .78), (.25, .6)), ((.0, .86), (.05, .86), (.02, .78)))):
        parts.append(plate(f"shard{k}", [(x, .3, z) for x, z in tri], (0, 1, 0), .004, (14, 0)))
    door = [bx("door", (-.57, -.01), (-.01, .01), (.14, .68), P), bx("door_pull", (-.56, -.52), (.01, .035), (.35, .47), C.STEEL_L)]
    parts.append(group(door, "door_g", pos=(.87, .32, 0), rot=(0, 0, -100 if open_ else 0)))
    return C.join_all("shop_counter", parts)


# ---------------------------------------------------------------- 2 + 3 shop shelves

def shop_shelf_empty():
    """Pale shop shelf unit 1.2 x 0.45 x 1.8: back panel, two end panels with a row of slots each, a top cap, a kick plate and five shelves (the lowest
    one the base) each with a raised front lip and a small back lip."""
    P = C.WHITE
    parts = [bx("back", (-.6, .6), (-.225, -.205), (.1, 1.8), P), bx("top", (-.6, .6), (-.23, .23), (1.78, 1.82), P),
             bx("kick", (-.575, .575), (.2, .225), (0, .14), P)]
    for s in (-1, 1):
        parts.append(bx(f"end{s}", (s * .575, s * .6) if s > 0 else (s * .6, s * .575), (-.225, .225), (0, 1.78), P))
        for k in range(9):                                                                  # the slot row on the front edge of each end panel
            parts.append(bx(f"slot{s}{k}", (s * .5875 - .006, s * .5875 + .006), (.224, .23), (.2 + k * .18, .25 + k * .18), C.METAL_D))
    for k, z in enumerate((.14, .53, .92, 1.31, 1.7)):
        parts.append(bx(f"pan{k}", (-.575, .575), (-.2, .22), (z - .02, z), P))
        parts.append(bx(f"lip{k}", (-.575, .575), (.205, .225), (z - .035, z + .05), P))
        parts.append(bx(f"blip{k}", (-.575, .575), (-.205, -.19), (z, z + .03), P))
    return C.join_all("shop_shelf_empty", parts)


def can(name, x, y, z, band):
    ob = lathe(name, [(.04, 0), (.043, .006), (.043, .1), (.04, .108)], 8, C.STEEL_L, c=(x, y, z))
    return [ob, C.drum(name + "_band", (x, y, z + .03), (x, y, z + .075), .0445, band, 8)]


def shop_shelf_green():
    """Green shop gondola 1.2 x 0.7 x 1.4, shelves on both sides of a central panel: a base tray with lips, a thin centre
    panel with end posts, four shelves with a front lip on each side. A few tin cans are left on the second shelf (+Y side): two
    standing, one rolled over."""
    P = C.GREEN
    parts = [bx("base", (-.6, .6), (-.35, .35), (0, .08), P), bx("panel", (-.58, .58), (-.015, .015), (.08, 1.4), P),
             bx("cap", (-.6, .6), (-.03, .03), (1.4, 1.43), P)]
    for s in (-1, 1):
        parts.append(bx(f"post{s}", (s * .58 - .02, s * .58 + .02), (-.03, .03), (.08, 1.4), P))
        parts.append(bx(f"blip{s}", (-.6, .6), (s * .335, s * .35) if s > 0 else (s * .35, s * .335), (.08, .15), P))
        parts.append(bx(f"elip{s}", (s * .585, s * .6) if s > 0 else (s * .6, s * .585), (-.35, .35), (.08, .15), P))
        for k, z in enumerate((.22, .54, .86, 1.18)):
            y0, y1 = (.03, .3) if s > 0 else (-.3, -.03)
            parts.append(bx(f"pan{s}{k}", (-.58, .58), (y0, y1), (z - .014, z), P))
            parts.append(bx(f"lip{s}{k}", (-.58, .58), (s * .285, s * .3) if s > 0 else (s * .3, s * .285), (z - .03, z + .05), P))
    parts += can("can_a", .12, .16, .54, C.RED) + can("can_b", -.02, .15, .54, C.GREEN)
    parts.append(C.drum("can_c", (.27, .2, .585), (.37, .17, .585), .04, C.STEEL_L, 8))
    parts.append(C.drum("can_c_band", (.3, .19, .585), (.34, .18, .585), .0445, C.RED, 8))
    return C.join_all("shop_shelf_green", parts)


# ---------------------------------------------------------------- 4 refrigerator

def fridge(angle):
    """Old rounded refrigerator 0.65 x 0.7 x 1.5 on four feet: a hollow rounded shell (open at the front), a freezer box, three
    shelves and a crisper bin inside, and a rounded door on a +X hinge with a vertical bar handle and a pale liner, swung open
    by `angle` degrees (0 = shut)."""
    ctr = (0, .795)
    shell_p = shell("shell", rr(.325, .705, .075, ctr), rr(.285, .665, .04, ctr), -.325, .325, -.285, lambda a, b, t: Vector((a, t, b)), C.WHITE)
    parts = [shell_p, bx("freezer", (-.28, .28), (-.28, .2), (1.28, 1.46), (14, 0)), bx("crisper", (-.27, .27), (-.22, .25), (.14, .4), C.WHITE_D)]
    for k, z in enumerate((.62, .9, 1.18)):
        parts.append(bx(f"shelf{k}", (-.28, .28), (-.27, .27), (z, z + .012), C.WHITE_L))
        parts.append(bx(f"sbar{k}", (-.28, .28), (.255, .27), (z + .012, z + .03), C.WHITE_L))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(bx(f"foot{sx}{sy}", (sx * .25 - .03, sx * .25 + .03), (sy * .25 - .03, sy * .25 + .03), (0, .09), C.STEEL_D))
    ring = lambda y: [Vector((x - .325, y, z)) for x, z in rr(.315, .705, .075, (0, .795))]
    door = [loft("door", [ring(0), ring(.05)], C.WHITE),
            bx("liner", (-.6, -.05), (-.03, 0), (.2, 1.44), C.WHITE_L),
            bx("grip", (-.6, -.57), (.065, .08), (.78, 1.08), C.STEEL_L),
            bx("gp1", (-.6, -.57), (.05, .065), (.78, .82), C.STEEL_L), bx("gp2", (-.6, -.57), (.05, .065), (1.04, 1.08), C.STEEL_L)]
    for k, z in enumerate((.2, 1.35)):
        door.append(bx(f"hinge{k}", (-.02, .015), (-.01, .035), (z - .05, z + .05), C.STEEL_D))
    parts.append(group(door, "door_g", pos=(.325, .325, 0), rot=(0, 0, -angle)))
    return C.join_all("fridge", parts)


# ---------------------------------------------------------------- 5 chest freezer

def freezer(angle):
    """Chest freezer 1.2 x 0.62 x 0.85 on four feet: a hollow rounded tub, a control panel with two knobs low on the front at -X,
    a lid hinged at the back (two hinge blocks, a pale liner under it, a bar handle on the front edge) raised by `angle`
    degrees (0 = shut)."""
    tub = shell("tub", rr(.6, .31, .05), rr(.55, .265, .03), .08, .85, .16, lambda a, b, t: Vector((a, b, t)), C.WHITE)
    parts = [tub, bx("panel", (-.52, -.4), (.31, .325), (.15, .21), C.METAL), bx("knob1", (-.5, -.48), (.325, .34), (.17, .19), C.WHITE_L),
             bx("knob2", (-.46, -.44), (.325, .34), (.17, .19), C.WHITE_L), bx("hump", (-.55, .1), (-.265, -.15), (.16, .42), C.WHITE_D)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(bx(f"foot{sx}{sy}", (sx * .55 - .04, sx * .55 + .04), (sy * .25 - .04, sy * .25 + .04), (0, .08), C.STEEL_D))
    ring = lambda z: [Vector((x, y, z)) for x, y in rr(.6, .31, .05, (0, .31))]
    lid = [loft("lid", [ring(0), ring(.07)], C.WHITE), bx("liner", (-.55, .55), (.04, .58), (-.04, 0), C.WHITE_L),
           bx("bar", (-.16, .16), (.56, .59), (.1, .125), C.STEEL_L), bx("bp1", (-.16, -.13), (.56, .59), (.07, .1), C.STEEL_L),
           bx("bp2", (.13, .16), (.56, .59), (.07, .1), C.STEEL_L),
           bx("hinge1", (-.4, -.3), (-.01, .05), (-.02, .06), C.STEEL_D), bx("hinge2", (.3, .4), (-.01, .05), (-.02, .06), C.STEEL_D)]
    parts.append(group(lid, "lid_g", pos=(0, -.31, .855), rot=(angle, 0, 0)))
    return C.join_all("freezer", parts)


# ---------------------------------------------------------------- 6 cash register

def cash_register(open_):
    """Mechanical cash register 0.4 x 0.42 x 0.42: a case on a drawer base, a sloping key bank of 4 x 5 plain blocks, a display
    box with a dark window, a hand crank with a knob on the -X side. The drawer (coin tray with dividers, a keyhole on its
    front) sits shut, or is pulled out 0.26 m."""
    P, dy = C.CANVAS, (.26 if open_ else 0.0)
    parts = [bx("floor", (-.2, .2), (-.21, .21), (0, .02), (13, 1)), bx("back", (-.2, .2), (-.21, -.19), (.02, .12), P),
             bx("top", (-.2, .2), (-.21, .21), (.12, .15), P)]
    for s in (-1, 1):
        parts.append(bx(f"wall{s}", (s * .18, s * .2) if s > 0 else (s * .2, s * .18), (-.21, .21), (.02, .12), P))
    prof = [(-.21, .15), (.21, .15), (.21, .19), (.0, .27), (.0, .36), (-.21, .36)]
    parts.append(loft("case", [[Vector((x, y, z)) for y, z in prof] for x in (-.2, .2)], P))
    parts += [bx("display", (-.17, .17), (-.2, -.06), (.36, .42), P), bx("window", (-.12, .12), (-.062, -.058), (.375, .405), C.METAL_D)]
    # the drawer
    parts += [bx("tray", (-.17, .17), (-.19 + dy, .19 + dy), (.025, .035), (13, 1)), bx("tback", (-.17, .17), (-.19 + dy, -.18 + dy), (.035, .07), (13, 1)),
              bx("tfront", (-.19, .19), (.19 + dy, .21 + dy), (.02, .1), C.CANVAS),
              bx("tcross", (-.16, .16), (.0 + dy, .006 + dy), (.035, .06), (13, 1))]
    for s in (-1, 1):
        parts.append(bx(f"tside{s}", (s * .165 - .005, s * .165 + .005), (-.19 + dy, .19 + dy), (.035, .07), (13, 1)))
        parts.append(bx(f"tdiv{s}", (s * .055 - .003, s * .055 + .003), (-.18 + dy, .18 + dy), (.035, .065), (13, 1)))
    parts.append(C.drum("keyhole", (0, .21 + dy, .06), (0, .22 + dy, .06), .011, C.METAL, 6))
    keys = [bx(f"key{r}{c}", (c * .065 - .022, c * .065 + .022), (r * .055 - .022, r * .055 + .022), (0, .014), C.WHITE_D if (r + c) % 3 else C.RUBBER)
            for r in range(-2, 2) for c in range(-2, 3)]
    parts.append(group(keys, "keys_g", pos=(0, .105, .23), rot=(-20.9, 0, 0)))
    parts += [C.drum("boss", (-.2, 0, .3), (-.235, 0, .3), .03, C.STEEL_L, 8),
              C.beam("arm", (-.235, 0, .3), (-.235, -.07, .4), .02, .015, C.STEEL_L, up=(1, 0, 0)),
              C.drum("knob", (-.235, -.07, .4), (-.27, -.07, .4), .02, C.RUBBER, 6)]
    return C.join_all("cash_register", parts)


# ---------------------------------------------------------------- 7 sack truck

def sack_truck():
    """Two-wheel sack truck, 1.1 long (X, toe plate at +X) x 0.63 wide x 1.0 tall: two steel rails and seven slats on a slope
    from the toe plate up to the handle, three cross bars, a slatted toe plate lying on the floor, a rubber grip across the top,
    an axle and two 0.26 wheels with hub caps."""
    n = Vector((.78, 0, .63))                                                              # normal of the frame plane
    a, b = Vector((.28, 0, .02)), Vector((-.45, 0, .92))
    at = lambda s, y: a.lerp(b, s) + Vector((0, y, 0))
    parts = []
    for s in (-1, 1):
        parts.append(tube_path(f"rail{s}", [at(0, s * .21), at(1, s * .21), at(1, s * .21) + Vector((-.1, 0, .06))], .014, C.STEEL_D, 4))
    for k, y in enumerate((-.15, -.1, -.05, 0, .05, .1, .15)):
        parts.append(C.beam(f"slat{k}", at(.05, y), at(.96, y), .028, .012, C.STEEL_D, up=n))
    for k, t in enumerate((.1, .5, .9)):
        parts.append(C.beam(f"cross{k}", at(t, -.22), at(t, .22), .03, .016, C.STEEL, up=n))
    parts.append(C.drum("grip", at(1, -.25) + Vector((-.1, 0, .06)), at(1, .25) + Vector((-.1, 0, .06)), .02, C.RUBBER, 6))
    for k, y in enumerate((-.16, -.08, 0, .08, .16)):
        parts.append(bx(f"toe{k}", (.2, .58), (y - .02, y + .02), (0, .015), C.STEEL_D))
    for k, x in enumerate((.25, .54)):
        parts.append(bx(f"toe_r{k}", (x - .015, x + .015), (-.19, .19), (.015, .03), C.STEEL_D))
    parts.append(C.drum("axle", (.17, -.3, .13), (.17, .3, .13), .012, C.STEEL_L, 5))
    for s in (-1, 1):
        parts.append(C.drum(f"wheel{s}", (.17, s * .25 - .022, .13), (.17, s * .25 + .022, .13), .13, C.RUBBER, 10))
        parts.append(C.drum(f"hub{s}", (.17, s * .25 + .02 * s, .13), (.17, s * .25 + .06 * s, .13), .04, C.STEEL_L, 6))
    return C.join_all("sack_truck", parts)


# ---------------------------------------------------------------- 8 notice case

def notice_case():
    """Notice case 0.85 x 0.12 x 1.15 on two short wooden posts: a wooden frame 0.85 wide and 0.85 tall holding a dark board with
    five blank paper sheets pinned at slight angles, the glass opening left open with four shards on the frame (the pane is
    cracked), two hinges on the +X edge and a brass latch on -X."""
    W_ = C.WOOD
    parts = [bx("bottom", (-.425, .425), (-.05, .05), (.3, .36), W_), bx("topf", (-.425, .425), (-.05, .05), (1.09, 1.15), W_),
             bx("board", (-.365, .365), (-.05, -.035), (.36, 1.09), C.KHAKI)]
    for s in (-1, 1):
        parts.append(bx(f"side{s}", (s * .365, s * .425) if s > 0 else (s * .425, s * .365), (-.05, .05), (.3, 1.15), W_))
        parts.append(bx(f"post{s}", (s * .34 - .04, s * .34 + .04), (-.04, .04), (0, .34), W_))
    for k, (x, z, w, h, roll) in enumerate(((-.2, .92, .16, .22, -6), (.05, .9, .2, .14, 3), (.25, .78, .14, .2, 8),
                                            (-.15, .62, .2, .16, 5), (.18, .55, .15, .2, -4))):
        parts.append(solid(f"paper{k}", (x, -.03 + .001 * k, z), (w, .004, h), C.WHITE_L, rot=(0, roll, 0)))
    for k, tri in enumerate((((-.365, 1.09), (-.2, 1.09), (-.34, .95)), ((.365, .36), (.2, .36), (.34, .5)),
                             ((.365, 1.09), (.3, 1.09), (.365, .9)), ((-.365, .36), (-.28, .36), (-.365, .45)))):
        parts.append(plate(f"shard{k}", [(x, .04, z) for x, z in tri], (0, 1, 0), .004, (14, 0)))
    for k, z in enumerate((.45, .72, 1.0)):
        parts.append(bx(f"hinge{k}", (.415, .435), (.05, .065), (z - .04, z + .04), C.STEEL_D))
    parts.append(bx("latch", (-.44, -.415), (.05, .065), (.7, .76), C.BRASS_L))
    return C.join_all("notice_case", parts)


# ---------------------------------------------------------------- 9 litter bin

def litter_bin(angle):
    """Pole-mounted street litter bin 0.38 x 0.6 x 0.9: a base plate and a pole at the back, two clamps, a ribbed round bin with a
    dark open mouth against the pole at z 0.45 to 0.85 and a round lid with a grab handle hinged at the pole side, raised by `angle`
    degrees (0 = shut)."""
    parts = [C.drum("base", (0, -.2, 0), (0, -.2, .025), .1, C.STEEL_D, 8), C.drum("pole", (0, -.2, .02), (0, -.2, .9), .03, C.STEEL_D, 6)]
    for k, z in enumerate((.5, .78)):
        parts.append(C.drum(f"clamp{k}", (0, -.2, z - .03), (0, -.2, z + .03), .042, C.STEEL_D, 6))
        parts.append(bx(f"arm{k}", (-.02, .02), (-.2, -.15), (z - .02, z + .02), C.STEEL_D))
    prof = [(.14, .45), (.165, .46), (.172, .52), (.165, .58), (.172, .64), (.165, .7), (.176, .78), (.17, .85), (.16, .85), (.155, .8)]
    body = lathe("bin", prof, 10, C.STEEL_L, c=(0, 0, 0))
    paint(body, lambda f: C.BLACK if f.index == len(body.data.polygons) - 1 else None)
    parts.append(body)
    lid = [C.drum("disc", (0, .175, 0), (0, .175, .02), .19, C.STEEL_L, 8), bx("handle", (-.05, .05), (.145, .205), (.02, .045), C.STEEL_D),
           bx("hinge", (-.04, .04), (-.012, .03), (-.01, .03), C.STEEL_D)]
    parts.append(group(lid, "lid_g", pos=(0, -.175, .85), rot=(angle, 0, 0)))
    return C.join_all("litter_bin", parts)


# ---------------------------------------------------------------- build

SK_COUNTER = {C.WOOD: "tex_ip_counter_wood", C.CANVAS: "tex_ip_panel"}
MODELS = {**{k: v for k, v in W.MODELS.items()},
          "shop_counter_closed": (lambda: shop_counter(False), SK_COUNTER, {}),
          "shop_counter_open": (lambda: shop_counter(True), SK_COUNTER, {}),
          "shop_shelf_empty": (shop_shelf_empty, {C.WHITE: "tex_ip_shelf_pale"}, {}),
          "shop_shelf_green": (shop_shelf_green, {C.GREEN: "tex_ip_shelf_green"}, {}),
          "fridge_open": (lambda: fridge(70), {C.WHITE: "tex_ip_cream"}, {}),
          "fridge_closed": (lambda: fridge(0), {C.WHITE: "tex_ip_cream"}, {}),
          "freezer_open": (lambda: freezer(100), {C.WHITE: "tex_ip_white"}, {}),
          "freezer_closed": (lambda: freezer(0), {C.WHITE: "tex_ip_white"}, {}),
          "cash_register_open": (lambda: cash_register(True), {C.CANVAS: "tex_ip_beige"}, {}),
          "cash_register_closed": (lambda: cash_register(False), {C.CANVAS: "tex_ip_beige"}, {}),
          "sack_truck": (sack_truck, SK_STEEL, {"centre": True}),
          "notice_case": (notice_case, {C.WOOD: "tex_ip_plank"}, {}),
          "litter_bin_open": (lambda: litter_bin(105), {C.STEEL_L: "tex_ip_zinc", C.STEEL_D: "tex_ip_steel"}, {"centre": True}),
          "litter_bin_closed": (lambda: litter_bin(0), {C.STEEL_L: "tex_ip_zinc", C.STEEL_D: "tex_ip_steel"}, {"centre": True})}


def main(only):
    for short, (builder, skin_of, kw) in MODELS.items():
        if only and short not in only and "prop_common_" + short not in only:
            continue
        L.build(short, builder, skin_of, **kw)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
