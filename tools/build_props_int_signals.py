"""Builds the interior props of the designer's sheets catalog_e9_command_and_signals (radio_set, radio_rack, field_telephone,
switchboard, map_board, generator, battery_box, typewriter, desk_lamp; local references, git-excluded) and catalog_e10_church_fittings
(pew, pew_smashed, altar, pulpit, font, candle_stand, organ, cross; built in build_props_int_church.py). Two searchable pieces also
get a second state: radio_set_open, battery_box_open (lid raised) and organ_closed (front board fitted).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_int_signals.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.
The contact sheet comes from `python tools/int_signals_sheet.py` (PIL, run outside Blender).

Metres, Z up, origin at the floor centre of the main body, lowest point z = 0, +Y is the front (the radio panel, the switchboard
jacks, the typewriter keys, the board of the easel, the front of the field telephone). Leads, cords, a handset or the strap may
reach out of the body's footprint. No lettering, numerals, labels or insignia anywhere; dials, switches and keys are plain blocks.
Collision comes from the layout box.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402
from build_props_int_church import (  # noqa: E402
    group, ring_loft, wrap_loft, lathe_f, lathe_wrap, extrude_yz, bar, board, loop_tube, circ)
import build_props_int_church as CH  # noqa: E402  (registers the church skins, owns the church models)

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")

# ---------------------------------------------------------------- skins (low contrast, name prefix tex_ig_)
T.SKINS["tex_ig_olive"] = ((98, 102, 68), (
    ((110, 114, 78), 0.30, 3, 3, 0.20), ((82, 86, 56), 0.20, 4, 4, -0.20), ((130, 90, 58), 0.05, 8, 6, -0.50)))
T.SKINS["tex_ig_grey"] = ((100, 108, 104), (
    ((112, 120, 116), 0.30, 3, 3, 0.20), ((84, 92, 88), 0.20, 4, 4, -0.20), ((126, 92, 70), 0.04, 8, 6, -0.50)))
T.SKINS["tex_ig_steel"] = ((124, 130, 136), (
    ((136, 142, 148), 0.30, 3, 3, 0.20), ((104, 110, 116), 0.20, 4, 6, -0.20), ((136, 96, 70), 0.05, 6, 8, -0.50)))
T.SKINS["tex_ig_leather"] = ((112, 72, 46), (
    ((126, 84, 56), 0.30, 6, 6, 0.20), ((92, 58, 38), 0.22, 8, 8, -0.20), ((150, 110, 80), 0.04, 10, 10, -0.40)))
T.SKINS["tex_ig_pine"] = ((176, 140, 98), (
    ((190, 154, 110), 0.30, 2, 60, 0.30), ((144, 110, 76), 0.22, 3, 46, -0.35), ((112, 84, 58), 0.04, 6, 20, -0.60)))
T.SKINS["tex_ig_cork"] = ((158, 120, 80), (
    ((172, 134, 92), 0.30, 30, 30, 0.20), ((132, 98, 66), 0.25, 36, 36, -0.20), ((110, 82, 56), 0.06, 6, 6, -0.30)))

OLIVE, FIELD, STEEL, STEEL_D, STEEL_L = C.OLIVE, C.FIELD, C.STEEL, C.STEEL_D, C.STEEL_L
METAL, METAL_D, BLACK, RUBBER = C.METAL, C.METAL_D, C.BLACK, C.RUBBER
RED, RED_L, WAX, PAPER = C.RED, C.RED_L, C.WHITE, C.WHITE_L
WOOD, WOOD_D, WOOD_L = C.WOOD, C.WOOD_D, C.WOOD_L
LEATHER, KHAKI, BRASS, BRASS_L = C.TIMBER, C.KHAKI, (0, 3), C.BRASS_L
ROPE, ROPE_D = (13, 2), (13, 1)


def vec(*a):
    return Vector(a)


def helix(name, p0, p1, r, turns, per_turn, tube_r, color, sag=0.0, sides=3):
    """A coiled cord (a spring) from p0 to p1: a round bar winding round the straight line between them."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    ax = d.normalized()
    u = ax.cross(Vector((0, 0, 1)))
    if u.length < .1:
        u = ax.cross(Vector((1, 0, 0)))
    u.normalize()
    v = ax.cross(u)
    n = int(turns * per_turn)
    pts = []
    for i in range(n + 1):
        t = i / n
        a = 2 * math.pi * turns * t
        pts.append(p0 + d * t + (u * math.cos(a) + v * math.sin(a)) * r + Vector((0, 0, -sag * math.sin(math.pi * t))))
    return tube_path(name, pts, tube_r, color, sides)


def strap(name, pts, w, t, color):
    """A flat band along a path in the XZ plane, w wide across Y."""
    out = []
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        out.append(C.beam(f"{name}{i}", a, b, t, w, color, up=(0, 1, 0)))
    return out


def tilted(name, c, size, color, rot_x_deg):
    """A block centred at c turned about X (degrees)."""
    o = C.block(name, (0, 0, 0), size, color)
    o.data.transform(Euler((math.radians(rot_x_deg), 0, 0)).to_matrix().to_4x4())
    o.location = c
    return o


# ---------------------------------------------------------------- 1 radio set

def radio_unit(z0):
    """The radio on the case: a body 0.48 x 0.26 x 0.23 with a front plate (+Y): two meters, a big dial knob with a pointer, a row of five
    toggle switches, two small knobs, a handset socket and a lamp; two binding posts on top. Plain shapes, no lettering."""
    h = z0 + .115
    p = [C.block("unit", (0, 0, h), (.48, .26, .23), FIELD), C.block("plate", (0, .131, h), (.46, .012, .21), FIELD)]
    y = .137
    for k, x in enumerate((-.13, -.03)):
        p.append(C.drum(f"mbez{k}", (x, y, z0 + .165), (x, y + .012, z0 + .165), .036, BLACK, 6))
        p.append(C.drum(f"mface{k}", (x, y + .011, z0 + .165), (x, y + .016, z0 + .165), .028, WAX, 6))
        p.append(C.block(f"mneedle{k}", (x + .006, y + .018, z0 + .17), (.004, .004, .03), BLACK))
    p.append(C.drum("dial", (.14, y, z0 + .15), (.14, y + .02, z0 + .15), .04, METAL_D, 6))
    p.append(C.block("pointer", (.14, y + .022, z0 + .165), (.008, .006, .04), WAX))
    for k in range(5):
        p.append(C.block(f"toggle{k}", (-.15 + .045 * k, y + .008, z0 + .08), (.014, .02, .03), STEEL_L))
    for k, x in enumerate((.11, .16)):
        p.append(C.drum(f"knob{k}", (x, y, z0 + .06), (x, y + .018, z0 + .06), .015, BLACK, 5))
    p.append(C.drum("socket", (-.185, y, z0 + .045), (-.185, y + .02, z0 + .045), .019, STEEL_L, 6))
    p.append(C.block("lamp", (.19, y + .004, z0 + .195), (.014, .012, .014), RED))
    for k, x in enumerate((-.17, -.12)):
        p.append(C.drum(f"post{k}", (x, 0, z0 + .23), (x, 0, z0 + .26), .014, BRASS, 5))
    return p


def radio_set(open_=False):
    """Field radio set on a hard case 0.56 x 0.36 x 0.27 (olive, rivet-free, a body 0.48 wide on top): a lid band, front handle, two
    latches, end handles, corner bumpers, with the corded handset at the left (coiled cord to the socket). open_: the lid is raised
    at 110 degrees on its back edge, the radio sits in the tray."""
    p = []
    if not open_:
        p.append(C.block("case", (0, 0, .13), (.56, .36, .26), OLIVE))
        p.append(C.block("band", (0, 0, .14), (.566, .366, .012), STEEL_D))
        z0 = .26
    else:
        p.append(C.block("tray_floor", (0, 0, .015), (.56, .36, .03), OLIVE))
        for nm, c, sz in (("wf", (0, .17, .08), (.56, .02, .14)), ("wb", (0, -.17, .08), (.56, .02, .14)),
                          ("wl", (-.27, 0, .08), (.02, .32, .14)), ("wr", (.27, 0, .08), (.02, .32, .14))):
            p.append(C.block("tray" + nm, c, sz, OLIVE))
        p.append(C.block("foam", (0, 0, .035), (.52, .32, .02), METAL))
        lid = [C.block("lid_top", (0, .18, .105), (.56, .36, .02), OLIVE)]
        for nm, c, sz in (("f", (0, .35, .05), (.56, .02, .1)), ("b", (0, .01, .05), (.56, .02, .1)),
                          ("l", (-.27, .18, .05), (.02, .32, .1)), ("r", (.27, .18, .05), (.02, .32, .1))):
            lid.append(C.block("lid" + nm, c, sz, OLIVE))
        lid.append(C.block("lid_foam", (0, .18, .085), (.5, .3, .02), METAL))
        p.append(group(lid, "lid", pos=(0, -.18, .14), rot=(110, 0, 0)))
        z0 = .03
    p.append(C.block("handle", (0, .185, .07), (.16, .03, .025), STEEL_D))
    for s in (-1, 1):
        p.append(C.block(f"hpost{s}", (s * .07, .18, .06), (.02, .03, .05), STEEL_D))
        p.append(C.block(f"latch_lo{s}", (s * .2, .182, .09), (.05, .012, .04), STEEL_L))
        p.append(C.block(f"latch_hi{s}", (s * .2, .182, .19 if not open_ else .12), (.05, .012, .04), STEEL_L))
        p.append(C.block(f"hend{s}", (s * .29, 0, .17), (.025, .12, .03), STEEL_D))
        for sy in (-1, 1):
            p.append(C.block(f"bump{s}{sy}", (s * .275, sy * .175, .015), (.05, .05, .03), RUBBER))
    p += radio_unit(z0)
    hz = z0 + .115                                                                      # the handset leaning at the left
    hs = [C.block("hs_grip", (0, 0, 0), (.026, .026, .17), BLACK),
          C.drum("hs_ear", (0, 0, .105), (-.034, 0, .105), .036, BLACK, 6), C.drum("hs_mouth", (0, 0, -.105), (-.034, 0, -.105), .034, BLACK, 6)]
    p.append(group(hs, "handset", pos=(-.335, .09, hz), rot=(0, -9, 0)))
    p.append(helix("cord", (-.31, .09, hz - .09), (-.185, .15, z0 + .045), .02, 6, 3, .0055, BLACK, sag=.05, sides=3))
    return C.join_all("radio_set_open" if open_ else "radio_set", p)


# ---------------------------------------------------------------- 2 radio rack

def radio_rack():
    """Tall radio rack 0.52 x 0.45 x 0.7: a grey cabinet on four feet, three front panels (two meters and knobs on the top one, a meter
    and three knobs with lamps in the middle, a row of buttons, a window and two knobs at the bottom), louvres on both sides, and a
    bundle of four cables that leave a connector box on the rear of the top, arch over the cabinet and hang down the right side to
    trail out across the floor."""
    p = [C.block("cab", (0, 0, .35), (.52, .44, .63), STEEL)]
    for s in (-1, 1):
        for sy in (-1, 1):
            p.append(C.block(f"foot{s}{sy}", (s * .22, sy * .18, .018), (.06, .06, .036), BLACK))
    y = .222
    zc = (.55, .35, .15)
    for k, z in enumerate(zc):
        p.append(C.block(f"panel{k}", (0, .22, z), (.47, .012, .18), FIELD))
        p.append(C.block(f"rail{k}", (0, .22, z - .095), (.5, .014, .012), STEEL_D))
    for k, x in enumerate((-.12, .12)):                                                 # top panel
        p.append(C.drum(f"m1bez{k}", (x, y, zc[0] + .03), (x, y + .01, zc[0] + .03), .045, BLACK, 6))
        p.append(C.drum(f"m1face{k}", (x, y + .009, zc[0] + .03), (x, y + .014, zc[0] + .03), .036, WAX, 6))
    for k, x in enumerate((-.17, -.06, .06, .17)):
        p.append(C.drum(f"k1{k}", (x, y, zc[0] - .06), (x, y + .016, zc[0] - .06), .016, BLACK, 5))
    p.append(C.drum("m2bez", (-.14, y, zc[1] + .02), (-.14, y + .01, zc[1] + .02), .045, BLACK, 6))   # middle panel
    p.append(C.drum("m2face", (-.14, y + .009, zc[1] + .02), (-.14, y + .014, zc[1] + .02), .036, WAX, 6))
    for k, x in enumerate((-.0, .1, .19)):
        p.append(C.drum(f"k2{k}", (x, y, zc[1] + .02), (x, y + .018, zc[1] + .02), .02, METAL_D, 6))
    for k, x in enumerate((-.2, -.1, .0)):
        p.append(C.block(f"lamp{k}", (x, y + .004, zc[1] - .055), (.016, .012, .016), RED if k != 1 else PAPER))
    for k in range(5):                                                                  # bottom panel
        p.append(C.block(f"btn{k}", (-.19 + .045 * k, y + .006, zc[2] - .045), (.03, .014, .02), STEEL_L))
    p.append(C.block("window", (-.12, y + .003, zc[2] + .03), (.12, .008, .04), BLACK))
    for k, x in enumerate((.06, .15)):
        p.append(C.drum(f"k3{k}", (x, y, zc[2] + .03), (x, y + .018, zc[2] + .03), .02, METAL_D, 6))
    for s in (-1, 1):                                                                   # side louvres
        for k, z in enumerate((.5, .33, .16)):
            p.append(C.block(f"vent{s}{k}", (s * .262, 0, z), (.006, .2, .1), METAL))
            for j in (-1, 1):
                p.append(C.block(f"slat{s}{k}{j}", (s * .266, 0, z + j * .02), (.006, .2, .01), STEEL_L))
    p.append(C.block("conn", (.13, -.15, .67), (.14, .12, .06), METAL_D))
    cab = (.4, .5, .6, .7)
    for k in range(4):
        y0 = -.185 + k * .024
        x0 = .09 + k * .018
        pts = [(x0, y0, .70), (x0, y0, .80), (x0 + .08, y0, .87), (.29 + k * .01, y0, .80), (.32 + k * .012, y0, .55), (.335 + k * .01, y0, .2),
               (.33 + k * .01, y0 + .0, .02), (.42 + k * .02, y0 + .04, .012), (.58, y0 + .02 * (k - 1.5), .011)]
        p.append(tube_path(f"cable{k}", pts, .012, BLACK, 3))
    p.append(C.block("clamp", (.16, -.15, .82), (.1, .09, .02), STEEL_D))
    return C.join_all("radio_rack", p)


# ---------------------------------------------------------------- 3 field telephone

def field_telephone():
    """Leather-cased field telephone 0.26 x 0.13 x 0.16: a lid band with two metal latches on the front, a cradle on top holding the
    corded handset (a bar with an earpiece and a mouthpiece), a hand crank on the right side (boss, arm, long grip) and a leather
    strap from the left end that droops to the floor."""
    p = [C.block("case", (0, 0, .08), (.26, .13, .16), LEATHER), C.block("band", (0, 0, .105), (.266, .136, .012), STEEL_D)]
    for s in (-1, 1):
        p.append(C.block(f"latch_lo{s}", (s * .075, .067, .085), (.045, .01, .04), STEEL_L))
        p.append(C.block(f"latch_hi{s}", (s * .075, .067, .13), (.045, .01, .04), STEEL_L))
        p.append(C.block(f"lug{s}", (s * .07, 0, .17), (.03, .05, .03), STEEL_D))
        for sy in (-1, 1):
            p.append(C.block(f"foot{s}{sy}", (s * .1, sy * .045, .006), (.04, .03, .012), RUBBER))
    p.append(C.block("cradle", (0, 0, .175), (.05, .04, .03), STEEL_D))
    p.append(C.block("hs_grip", (0, 0, .205), (.2, .026, .026), BLACK))
    p.append(C.drum("hs_ear", (-.115, 0, .225), (-.115, 0, .17), .034, BLACK, 6))
    p.append(C.cone("hs_mouth", (.115, 0, .17), .06, .032, BLACK, 6))
    p.append(C.drum("boss", (.13, 0, .08), (.16, 0, .08), .022, STEEL_D, 6))
    p.append(C.block("crank_arm", (.16, 0, .06), (.014, .014, .05), STEEL_D))
    p.append(C.drum("crank_grip", (.15, 0, .035), (.245, 0, .035), .012, BLACK, 5))
    p.append(C.block("strap_lug", (-.135, 0, .12), (.012, .03, .03), STEEL_D))
    p += strap("strap", [(-.14, 0, .12), (-.185, 0, .115), (-.205, 0, .06), (-.205, 0, .008), (-.26, .02, .006)], .03, .007, LEATHER)
    return C.join_all("field_telephone", p)


# ---------------------------------------------------------------- 4 switchboard

SW_PROF = [(-.22, 0), (.24, 0), (.24, .09), (.14, .12), (-.10, .51), (-.22, .51)]
SW_Z0 = .02
SW_ANG = math.degrees(math.atan2(.24, .39))                                   # the slope of the jack field from vertical


def switchboard():
    """Manual telephone switchboard 0.6 x 0.46 x 0.53 in olive-grey: a cabinet with a steep sloping front, a dark jack field with three rows
    of six brass jacks, five patch cords looping between jacks with red plugs, and a key shelf on the front (+Y) with seven keys and
    seven lamps. Plain blocks and tubes, no lettering."""
    d = Vector((-.24, .39)).normalized()                                        # (dy, dz) up the slope
    n = Vector((.39, .24)).normalized()                                         # outward normal (ny, nz)
    base = Vector((.14, .12 + SW_Z0))

    def P(x, s, off):
        q = base + d * s + n * off
        return Vector((x, q.x, q.y))

    p = [extrude_yz("shell", [(y, z + SW_Z0) for y, z in SW_PROF], -.3, .3, FIELD)]
    for s in (-1, 1):
        for sy in (-1, 1):
            p.append(C.block(f"foot{s}{sy}", (s * .25, sy * .18, .01), (.05, .05, .02), RUBBER))
    plate = solid("plate", (0, 0, 0), (.54, .008, .36), METAL, rot=(SW_ANG, 0, 0))
    plate.location = P(0, .235, .004)
    p.append(plate)
    rows = (.12, .21, .30)
    xs = [-.2 + .08 * k for k in range(6)]
    for r, s in enumerate(rows):
        for k, x in enumerate(xs):
            j = solid(f"jack{r}{k}", (0, 0, 0), (.028, .012, .028), BRASS, rot=(SW_ANG, 0, 0))
            j.location = P(x, s, .012)
            p.append(j)
    cords = [(0, 2, 1, 0), (1, 2, 3, 1), (2, 1, 4, 0), (3, 2, 5, 1), (4, 1, 2, 0)]      # (col a, row a, col b, row b)
    for k, (ca, ra, cb, rb) in enumerate(cords):
        sa, sb = rows[ra], rows[rb]
        xa, xb = xs[ca], xs[cb]
        pts = [P(xa, sa, .014), P(xa, sa - .03, .05), P((xa + xb) / 2, min(sa, sb) - .06, .085), P(xb, sb - .03, .05), P(xb, sb, .014)]
        p.append(tube_path(f"cord{k}", pts, .005, ROPE if k % 2 else ROPE_D, 3))
        for nm, x, s in (("a", xa, sa), ("b", xb, sb)):
            p.append(C.drum(f"plug{k}{nm}", P(x, s, .014), P(x, s, .042), .0085, RED if nm == "a" else RED_L, 4))
    for k in range(7):
        x = -.18 + .06 * k
        p.append(C.block(f"key{k}", (x, .195, .14), (.028, .05, .026), STEEL_L))
        p.append(C.block(f"lamp{k}", (x, .146, .155), (.016, .016, .012), RED if k % 2 else PAPER))
    return C.join_all("switchboard", p)


# ---------------------------------------------------------------- 5 map board

def map_board():
    """Map board on a wooden easel, 1.1 x 0.62 x 1.5: a plank frame round a cork field with a blank cream map sheet pinned with two red
    pins (torn at the lower left), on a ledge; two front legs joined by a cross bar, a centre mast with a top clamp bar, a leaning
    back leg and a chain between the mast and the back leg. The board faces +Y and leans back 12 degrees."""
    th = math.atan2(.27, 1.25)
    bw, bh = 1.1, .78
    bd = []
    for nm, c, sz in (("fr_t", (0, 0, bh / 2 - .025), (bw, .04, .05)), ("fr_b", (0, 0, -bh / 2 + .025), (bw, .04, .05)),
                      ("fr_l", (-bw / 2 + .025, 0, 0), (.05, .04, bh)), ("fr_r", (bw / 2 - .025, 0, 0), (.05, .04, bh))):
        bd.append(C.block(nm, c, sz, WOOD))
    bd.append(C.block("cork", (0, -.004, 0), (bw - .1, .026, bh - .1), KHAKI))
    bd.append(C.block("ledge", (0, .04, -bh / 2 - .025), (bw + .06, .08, .035), WOOD))
    outline = [(-.34, -.24), (.08, -.27), (.36, -.23), (.37, .0), (.35, .26), (.0, .28), (-.36, .25), (-.37, .02), (-.30, -.08)]
    bd.append(ring_loft("sheet", [[Vector((x, .010, z)) for x, z in outline], [Vector((x, .0135, z)) for x, z in outline]], PAPER))
    for k, (x, z) in enumerate(((-.33, .24), (.33, .24))):
        bd.append(C.drum(f"pin{k}", (x, .0135, z), (x, .026, z), .009, RED, 5))
    zc = .55 + bh / 2 * math.cos(th)
    yc = .34 - .27 * zc / 1.25 + .025 + .02 + .03
    p = [group(bd, "board", pos=(0, yc, zc), rot=(math.degrees(th), 0, 0))]
    for s in (-1, 1):
        p.append(C.beam(f"leg{s}", (s * .42, .34, 0), (s * .40, .07, 1.25), .06, .045, WOOD, up=(0, 1, 0)))
    p.append(C.block("xbar2", (0, .23, .42), (.84, .035, .06), WOOD))
    p.append(C.beam("mast", (0, .28, .38), (0, .06, 1.49), .07, .045, WOOD, up=(0, 1, 0)))
    p.append(C.block("clamp", (0, .1, 1.45), (.2, .06, .05), WOOD_L))
    p.append(C.beam("back", (0, -.36, 0), (0, .05, 1.38), .06, .05, WOOD, up=(1, 0, 0)))
    p.append(C.block("hinge", (0, .02, 1.32), (.1, .09, .06), METAL_D))
    p.append(tube_path("chain", [(0, -.16, .72), (0, .06, .5), (0, .2, .44)], .008, METAL_D, 3))
    return C.join_all("map_board", p)


# ---------------------------------------------------------------- 6 generator

def generator():
    """Petrol generator 0.7 x 0.5 x 0.55 in a tubular olive frame: two end loops joined by four rails on rubber feet, a fuel tank with a cap
    across the top, a recoil starter housing with a red grip at the left end, the engine with an air cleaner and a carburettor on the
    front, a ribbed alternator with a darker end cap at the right, a control panel with two sockets and a breaker on the front, a
    muffler at the back."""
    p = []
    zb, zt, hy = .045, .52, .23
    loop = [(-hy + .05, zb), (hy - .05, zb), (hy, zb + .05), (hy, zt - .05), (hy - .05, zt), (-hy + .05, zt), (-hy, zt - .05), (-hy, zb + .05)]
    for s in (-1, 1):
        p.append(loop_tube(f"loop{s}", [(s * .335, y, z) for y, z in loop], .014, 4, OLIVE))
    for sy in (-1, 1):
        for z in (zb, zt):
            p.append(C.beam(f"rail{sy}{z}", (-.335, sy * hy * .87, z), (.335, sy * hy * .87, z), .028, .028, OLIVE, up=(0, 0, 1)))
        for sx in (-1, 1):
            p.append(C.block(f"foot{sx}{sy}", (sx * .28, sy * .18, .015), (.07, .07, .03), RUBBER))
    rr = lambda hx, hyy, z: [Vector((-.14 + x, y, z)) for x, y in ((-hx + .04, -hyy), (hx - .04, -hyy), (hx, -hyy + .04), (hx, hyy - .04),
                                                                  (hx - .04, hyy), (-hx + .04, hyy), (-hx, hyy - .04), (-hx, -hyy + .04))]
    p.append(ring_loft("tank", [rr(.165, .185, .36), rr(.175, .195, .375), rr(.175, .195, .46), rr(.16, .18, .5)], OLIVE))
    p.append(C.drum("cap", (-.18, 0, .5), (-.18, 0, .535), .03, STEEL_L, 6))
    p.append(C.block("cap_tab", (-.18, 0, .545), (.07, .015, .015), STEEL_L))
    p.append(C.drum("recoil", (-.33, 0, .26), (-.265, 0, .26), .11, OLIVE, 8))
    p.append(C.drum("grip_cord", (-.345, 0, .26), (-.33, 0, .26), .02, RED, 5))
    p.append(C.block("grip", (-.37, 0, .26), (.03, .08, .035), RED))
    p.append(C.block("engine", (-.165, 0, .22), (.21, .26, .21), OLIVE))
    for k in range(4):
        p.append(C.block(f"fin{k}", (-.235 + .047 * k, 0, .335), (.012, .24, .06), STEEL_D))
    p.append(C.block("carb", (-.12, .16, .26), (.06, .06, .06), STEEL))
    p.append(C.drum("aircl", (-.12, .19, .26), (-.12, .235, .26), .045, OLIVE, 8))
    p.append(C.drum("alt", (-.03, 0, .25), (.265, 0, .25), .105, STEEL_L, 8))
    for k, x in enumerate((.0, .09, .18)):
        p.append(C.drum(f"alt_rib{k}", (x, 0, .25), (x + .014, 0, .25), .112, STEEL_D, 8))
    p.append(C.drum("alt_cap", (.265, 0, .25), (.305, 0, .25), .085, STEEL, 8))
    p.append(C.block("panel", (.17, .13, .385), (.2, .1, .1), METAL))
    for k, x in enumerate((.12, .22)):
        p.append(C.drum(f"outlet{k}", (x, .18, .385), (x, .2, .385), .02, STEEL_L, 6))
    p.append(C.block("breaker", (.07, .185, .385), (.025, .02, .04), RED))
    p.append(C.drum("muffler", (.07, -.15, .14), (.29, -.15, .14), .055, METAL_D, 8))
    p.append(bar("exhaust", (-.1, -.12, .16), (.07, -.15, .14), .014, METAL_D, 4))
    return C.join_all("generator", p)


# ---------------------------------------------------------------- 7 battery box

def battery_box(open_=False):
    """Wooden blasting / battery box 0.46 x 0.27 x 0.26 of pale pine planks: three planks on each long side, corner cleats, steel corner
    plates and two lid straps, two terminal posts with nuts and wing nuts on the lid, a rope handle on each end and two black leads
    that run from the posts over the front and out across the floor, ending in bare copper. open_: the lid stands open at 110 degrees,
    two cells and a coil sit in the tray, no leads."""
    p = []
    for k, z in enumerate((.044, .13, .216)):
        for sy in (-1, 1):
            p.append(C.block(f"pl{k}{sy}", (0, sy * .1275, z), (.44, .015, .082), WOOD_L))
    for s in (-1, 1):
        for sy in (-1, 1):
            p.append(C.block(f"cleat{s}{sy}", (s * .2175, sy * .1275, .13), (.03, .015, .26), WOOD))
        for k, z in enumerate((.07, .19)):
            p.append(C.block(f"endpl{s}{k}", (s * .2275, 0, z), (.015, .24, .1), WOOD_L))
    if not open_:
        p.append(C.block("core", (0, 0, .13), (.43, .24, .24), WOOD_D))
        lid_z = .26
        for k, y in enumerate((-.085, 0, .085)):
            p.append(C.block(f"lid{k}", (0, y, lid_z), (.46, .082, .02), WOOD_L))
        for s in (-1, 1):
            p.append(C.block(f"strap{s}", (s * .15, 0, lid_z + .0125), (.04, .27, .006), STEEL_D))
        for k, (x, col) in enumerate(((-.12, BRASS), (.12, BRASS))):
            p.append(C.drum(f"post{k}", (x, 0, lid_z + .01), (x, 0, lid_z + .062), .016, STEEL_L, 6))
            p.append(C.drum(f"nut{k}", (x, 0, lid_z + .05), (x, 0, lid_z + .062), .024, col, 6))
            p.append(C.block(f"wing{k}", (x, 0, lid_z + .074), (.05, .014, .016), STEEL_L))
        for sx in (-1, 1):
            for sy in (-1, 1):
                p.append(C.block(f"corner{sx}{sy}", (sx * .22, sy * .125, lid_z + .0), (.04, .04, .024), STEEL_D))
        for k, x in enumerate((-.12, .12)):
            sx = -1 if k == 0 else 1
            y0 = .015 * sx
            pts = [(x, y0, lid_z + .07), (x, y0 + .02, lid_z + .085), (x, .11, lid_z + .07), (x, .15, lid_z + .0), (x + sx * .0, .158, .12),
                   (x + sx * .0, .165, .02), (x + .05 * sx, .26, .008), (x + .12 * sx, .36, .007), (x + .17 * sx, .45, .007)]
            p.append(tube_path(f"lead{k}", pts, .007, BLACK, 4))
            p.append(C.block(f"bare{k}", (x + .185 * sx, .47, .007), (.012, .04, .012), BRASS_L))
    else:
        p.append(C.block("floor", (0, 0, .02), (.43, .24, .03), WOOD_D))
        for nm, c, sz in (("wl", (-.205, 0, .13), (.02, .24, .22)), ("wr", (.205, 0, .13), (.02, .24, .22)),
                          ("wf", (0, .115, .13), (.4, .02, .22)), ("wb", (0, -.115, .13), (.4, .02, .22))):
            p.append(C.block("in" + nm, c, sz, WOOD_D))
        for k, x in enumerate((-.1, .1)):
            p.append(C.block(f"cell{k}", (x, 0, .11), (.12, .19, .16), METAL_D))
            p.append(C.drum(f"term{k}", (x, 0, .19), (x, 0, .225), .014, BRASS, 5))
        p.append(C.drum("coil", (0, .05, .17), (0, .05, .2), .045, ROPE_D, 8))
        lid = []
        for k, y in enumerate((.085, .17, .255)):
            lid.append(C.block(f"lid{k}", (0, y, .01), (.46, .082, .02), WOOD_L))
        for s in (-1, 1):
            lid.append(C.block(f"strap{s}", (s * .15, .135, .0225), (.04, .27, .006), STEEL_D))
        for k, x in enumerate((-.12, .12)):
            lid.append(C.drum(f"post{k}", (x, .135, .02), (x, .135, .072), .016, STEEL_L, 6))
            lid.append(C.block(f"wing{k}", (x, .135, .084), (.05, .014, .016), STEEL_L))
        p.append(group(lid, "lid", pos=(0, -.135, .25), rot=(110, 0, 0)))
    for s in (-1, 1):                                                                   # the rope handles
        x0 = s * .2275
        pts = [(x0, -.05, .19), (x0 + s * .03, -.05, .2), (x0 + s * .05, -.02, .205), (x0 + s * .05, .02, .205), (x0 + s * .03, .05, .2), (x0, .05, .19)]
        p.append(tube_path(f"rope{s}", pts, .011, ROPE, 4))
    return C.join_all("battery_box_open" if open_ else "battery_box", p)


# ---------------------------------------------------------------- 8 typewriter

TW_PROF = [(-.16, 0), (.16, 0), (.16, .035), (.04, .085), (-.03, .085), (-.04, .125), (-.16, .125)]


def typewriter():
    """Portable typewriter 0.34 x 0.34 x 0.25 in grey-green: a wedge body with the key bank on the front slope (three rows of eight round
    keys and a space bar), a fan of seven type bars, a platen across the back with a knob at each end, a carriage return lever on the
    left, two ribbon covers and a blank sheet of paper standing up behind the platen. No characters on the keys."""
    p = [extrude_yz("body", TW_PROF, -.17, .17, FIELD)]
    for s in (-1, 1):
        for sy in (-1, 1):
            p.append(C.block(f"foot{s}{sy}", (s * .14, sy * .12, .008), (.04, .04, .016), RUBBER))
    zl = lambda y: .035 + (.16 - y) * (.05 / .12)
    slope = -math.degrees(math.atan2(.05, .12))
    for r, y in enumerate((.135, .097, .06)):
        for k in range(8):
            x = -.112 + .032 * k + .008 * r
            p.append(tilted(f"key{r}{k}", (x, y, zl(y) + .009), (.022, .022, .014), STEEL_L, slope))
    p.append(tilted("space", (0, .155, zl(.155) + .008), (.14, .018, .01), STEEL_L, slope))
    p.append(C.drum("platen", (-.19, -.07, .15), (.19, -.07, .15), .03, RUBBER, 8))
    p.append(C.block("carriage", (0, -.07, .113), (.4, .03, .02), METAL_D))
    for s in (-1, 1):
        p.append(C.drum(f"knob{s}", (s * .19, -.07, .15), (s * .225, -.07, .15), .02, BLACK, 5))
        p.append(C.drum(f"knobcap{s}", (s * .225, -.07, .15), (s * .24, -.07, .15), .012, METAL_D, 5))
        p.append(C.drum(f"ribbon{s}", (s * .125, -.125, .125), (s * .125, -.125, .15), .022, METAL_D, 6))
    p.append(C.beam("lever", (-.19, -.065, .175), (-.255, .01, .195), .012, .008, METAL_D, up=(0, 0, 1)))
    p.append(C.drum("lever_knob", (-.255, .01, .195), (-.262, .02, .2), .01, BLACK, 5))
    tip = Vector((0, -.045, .125))
    for k in range(7):
        a = math.radians(-66 + 22 * k)
        p.append(C.beam(f"typebar{k}", tip, (math.sin(a) * .11, -.0 + math.cos(a) * .045 + .02, .098), .006, .004, STEEL_D, up=(0, 0, 1)))
    paper = C.block("paper", (0, 0, 0), (.2, .003, .13), PAPER)
    paper.data.transform(Euler((math.radians(10), 0, 0)).to_matrix().to_4x4())
    paper.location = (0, -.095, .215)
    p.append(paper)
    return C.join_all("typewriter", p)


# ---------------------------------------------------------------- 9 desk lamp

def desk_lamp():
    """Articulated desk lamp 0.45 reach x 0.5 tall in olive metal: a round weighted base, two arms of paired bars (0.27 and 0.31 long)
    joined by a knuckle at the elbow, a wrist pivot, a conical open shade that looks down and to the left (-X) with a bulb and a socket,
    and a thin cord trailing out of the base to the left."""
    P0, E, W = vec(0, 0, .06), vec(-.125, 0, .30), vec(.15, 0, .42)
    p = [C.drum("base", (0, 0, 0), (0, 0, .022), .09, OLIVE, 10), C.drum("base_top", (0, 0, .022), (0, 0, .05), .045, OLIVE, 8),
         C.drum("pivot", (0, -.025, .06), (0, .025, .06), .02, STEEL_D, 6),
         C.drum("elbow", (E.x, -.027, E.z), (E.x, .027, E.z), .02, STEEL_D, 6), C.drum("wrist", (W.x, -.024, W.z), (W.x, .024, W.z), .016, STEEL_D, 6)]
    for nm, a, b in (("lo", P0, E), ("hi", E, W)):
        for s in (-1, 1):
            p.append(tube_path(f"arm_{nm}{s}", [a + vec(0, s * .016, 0), b + vec(0, s * .016, 0)], .006, OLIVE, 4))
    for k, (c, w) in enumerate(((P0, .06), (E, .06), (W, .05))):
        p.append(C.block(f"plate{k}", (c.x, 0, c.z), (.012, w, .03), OLIVE))
    shade = wrap_loft_shade()
    p.append(group(shade, "shade", pos=tuple(W), rot=(0, 40, 0)))
    p.append(tube_path("cord", [(-.07, 0, .012), (-.16, .035, .007), (-.26, -.02, .006), (-.35, .02, .006), (-.42, .0, .006)], .005, BLACK, 4))
    return C.join_all("desk_lamp", p)


def wrap_loft_shade():
    """The conical shade built round a local origin at the neck, opening toward -Z (its axis is Z)."""
    prof = [(.07, -.13), (.078, -.13), (.03, -.01), (.016, .0), (.016, -.012), (.026, -.02), (.062, -.124)]
    return [lathe_wrap("shell", prof, 10, OLIVE), C.drum("bulb", (0, 0, -.1), (0, 0, -.03), .022, PAPER, 6),
            C.drum("socket", (0, 0, -.035), (0, 0, .02), .018, STEEL_D, 6)]


# ---------------------------------------------------------------- build

MODELS = {"radio_set": radio_set, "radio_set_open": lambda: radio_set(True), "radio_rack": radio_rack, "field_telephone": field_telephone,
          "switchboard": switchboard, "map_board": map_board, "generator": generator, "battery_box": battery_box,
          "battery_box_open": lambda: battery_box(True), "typewriter": typewriter, "desk_lamp": desk_lamp}
_METALS = {STEEL: "tex_ig_steel"}
SKIN_OF = {
    "radio_set": {OLIVE: "tex_ig_olive", FIELD: "tex_ig_grey"}, "radio_set_open": {OLIVE: "tex_ig_olive", FIELD: "tex_ig_grey"},
    "radio_rack": {STEEL: "tex_ig_steel", FIELD: "tex_ig_grey"}, "field_telephone": {LEATHER: "tex_ig_leather"},
    "switchboard": {FIELD: "tex_ig_grey"}, "map_board": {WOOD: "tex_ig_wood", WOOD_L: "tex_ig_wood_light", KHAKI: "tex_ig_cork"},
    "generator": {OLIVE: "tex_ig_olive", STEEL_L: "tex_ig_steel"},
    "battery_box": {WOOD_L: "tex_ig_pine", WOOD: "tex_ig_wood", WOOD_D: "tex_ig_wood_dark"},
    "battery_box_open": {WOOD_L: "tex_ig_pine", WOOD: "tex_ig_wood", WOOD_D: "tex_ig_wood_dark"},
    "typewriter": {FIELD: "tex_ig_grey"}, "desk_lamp": {OLIVE: "tex_ig_olive"},
}
HERO = {"radio_set": (-1.0, 1.3, .8), "radio_set_open": (-1.0, 1.3, .9), "map_board": (-1.0, 1.3, .4), "battery_box_open": (-1.0, 1.3, .9),
        "desk_lamp": (-.4, 1.3, .6), "radio_rack": (-1.0, 1.3, .6)}
MODELS.update(CH.MODELS)
SKIN_OF.update(CH.SKIN_OF)
HERO.update(CH.HERO)
DEFAULT_HERO = (-1.0, 1.3, .8)
# Left-right asymmetric props: the sheet's FRONT view is seen from +Y, where the object's +X is on the viewer's left, so the parts
# drawn on the left of the cell (the radio handset, the telephone strap, the lamp cord, the pulpit stair) end up at +X.
MIRROR_X = {"radio_set", "radio_set_open", "radio_rack", "field_telephone", "map_board", "generator", "battery_box", "battery_box_open",
            "typewriter", "desk_lamp", "pulpit"}


def small_render(path, direction, bounds):
    """C.render with a smaller minimum frame so small props fill the picture."""
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .15)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size * 1.05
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
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


C.render = small_render                                                                 # C.finish renders through this too


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ob.data.transform(Matrix.Translation((0, 0, -min(v.co.z for v in ob.data.vertices))))
    if short in MIRROR_X:                                           # built as seen from -Y; the sheet's front view is seen from +Y
        ob.data.transform(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
        ob.data.flip_normals()
    ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    tris, lo, hi = C.stats()
    hero = HERO.get(short, DEFAULT_HERO)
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
