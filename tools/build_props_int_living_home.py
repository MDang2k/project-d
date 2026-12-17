"""Home furniture of catalog E6 for build_props_int_living.py: bed_wooden, wardrobe(+_closed), sideboard(+_closed), hutch(+_open),
range_kitchen(+_open), stove_tiled, sink_unit(+_open), crib_broken. Each builder returns the joined object; the carcases are
authored centred on x and y so the open and closed variants share one origin (+Y is the front)."""
import math

import build_props_common as C
from int_living_common import B, BRASS, D, GLASS, RB, door, glass_door, group, lathe, shell, tube_path

WOOD, WOOD_D, WOOD_L = C.WOOD, C.WOOD_D, C.WOOD_L
STEEL_L, METAL_D, WHITE, CANVAS, BLACK = C.STEEL_L, C.METAL_D, C.WHITE, C.CANVAS, C.BLACK
TILE = (3, 2)
_WOODS = {WOOD: "tex_il_wood_mid", WOOD_D: "tex_il_wood_dark", WOOD_L: "tex_il_wood_light"}
SKIN_OF = {
    "bed_wooden": {**_WOODS, WHITE: "tex_il_mattress"},
    "wardrobe": _WOODS, "wardrobe_closed": _WOODS, "sideboard": _WOODS, "sideboard_closed": _WOODS,
    "hutch": _WOODS, "hutch_open": _WOODS,
    "range_kitchen": {METAL_D: "tex_il_cast", STEEL_L: "tex_il_pipe"}, "range_kitchen_open": {METAL_D: "tex_il_cast", STEEL_L: "tex_il_pipe"},
    "stove_tiled": {TILE: "tex_il_tile", METAL_D: "tex_il_cast"},
    "sink_unit": {WHITE: "tex_il_enamel", CANVAS: "tex_il_paint"}, "sink_unit_open": {WHITE: "tex_il_enamel", CANVAS: "tex_il_paint"},
    "crib_broken": {**_WOODS, WHITE: "tex_il_mattress"},
}


# ---------------------------------------------------------------- 1 wooden bed

def bed_wooden():
    """Single wooden bed 0.95 x 2.0 x 0.95: a tall panelled headboard at the back (-Y), a low footboard at the front (+Y), side
    rails and a tufted mattress with eight buttons."""
    p = []
    for s in (-1, 1):
        p.append(B(s * .46 - .03, s * .46 + .03, -.99, -.93, 0, .95, WOOD_D))
        p.append(B(s * .46 - .03, s * .46 + .03, .93, .99, 0, .56, WOOD_D))
        p.append(B(s * .46 - .035, s * .46 + .035, -1.0, -.92, .95, .98, WOOD_D))
        p.append(B(s * .46 - .012, s * .46 + .012, -.93, .93, .24, .33, WOOD))
    p += [B(-.43, .43, -.99, -.93, .84, .92, WOOD_D), B(-.43, .43, -.99, -.93, .4, .5, WOOD_D),
          B(-.43, -.01, -.975, -.945, .5, .84, WOOD), B(.01, .43, -.975, -.945, .5, .84, WOOD),
          B(-.43, .43, .93, .99, .38, .5, WOOD_D), B(-.43, .43, .93, .99, .5, .56, WOOD)]
    p.append(B(-.43, .43, -.93, .93, .3, .34, WOOD_D))
    p.append(B(-.43, .43, -.93, .93, .34, .48, WHITE, bevel=.025))
    for x in (-.28, -.09, .09, .28):
        for y in (-.35, .3):
            p.append(D((x, y, .48), (x, y, .487), .012, WHITE, 4))
    return C.join_all("bed_wooden", p)


# ---------------------------------------------------------------- 2 wardrobe

def wardrobe(deg=70):
    """Tall wardrobe 1.3 x 0.6 x 2.0 (cornice 1.38 x 0.66): a hollow carcase on bracket feet with a cornice, a shelf and a hanging
    rail inside and two panelled doors with brass knobs. Drawn state: the +X door ajar (the left one seen from the front), the -X one closed."""
    p = shell(-.65, .65, -.3, .3, .12, 1.92, .025, WOOD_D)
    p.append(B(-.625, .625, -.275, .275, 1.55, 1.575, WOOD_D))
    p.append(D((-.62, -.05, 1.72), (.62, -.05, 1.72), .012, METAL_D, 6))
    for x in (-.58, .58):
        for y in (-.24, .24):
            p.append(B(x - .05, x + .05, y - .05, y + .05, 0, .12, WOOD_D))
    p += [B(-.6, .6, .26, .3, .05, .13, WOOD_D), B(-.69, .69, -.33, .33, 1.92, 1.95, WOOD_D), B(-.66, .66, -.32, .32, 1.95, 2.0, WOOD)]
    p.append(door(-.65, .275, .125, 1.915, .65, .028, 1, 0, WOOD, ((.05, .46), (.52, .95)), knob=.52))
    p.append(door(.65, .275, .125, 1.915, .65, .028, -1, deg, WOOD, ((.05, .46), (.52, .95)), knob=.52))
    return C.join_all("wardrobe", p)


# ---------------------------------------------------------------- 3 sideboard

def sideboard(pulled=True):
    """Sideboard 1.6 x 0.5 x 0.9: a worktop with a small overhang on a carcase with bracket feet, a panelled cupboard door at each
    end and three drawers in the middle. Drawn state: the middle drawer pulled out 0.28 m (an open box, the slot behind it dark)."""
    p = [B(-.81, .81, -.26, .27, .85, .9, WOOD), B(-.77, .77, -.23, .2, .1, .85, WOOD_D), B(-.77, .77, .18, .21, .06, .13, WOOD_D)]
    for x in (-.74, .74):
        for y in (-.2, .17):
            p.append(B(x - .04, x + .04, y - .04, y + .04, 0, .1, WOOD_D))
    for s in (-1, 1):
        p.append(door(s * .78, .2, .12, .83, .38, .03, -s, 0, WOOD, ((.1, .9),), knob=.5, inset=.05))
    zs = ((.12, .35), (.37, .59), (.61, .83))
    for k, (za, zb) in enumerate(zs):
        if pulled and k == 1:
            p.append(B(-.37, .37, .2, .212, za, zb, BLACK))
            y0, y1 = .22, .5
            p += [B(-.37, .37, y1, y1 + .03, za, zb, WOOD), B(-.35, -.33, y0, y1, za + .02, zb - .03, WOOD_D), B(.33, .35, y0, y1, za + .02, zb - .03, WOOD_D),
                  B(-.35, .35, y0, y1, za + .02, za + .035, WOOD_D), B(-.35, .35, y0, y0 + .015, za + .02, zb - .03, WOOD_D)]
            p.append(RB((-.05, y1 + .03, (za + zb) / 2), (.05, y1 + .03, (za + zb) / 2), .016, .016, BRASS))
            p.append(B(-.04, .04, y1 + .03, y1 + .05, (za + zb) / 2 - .008, (za + zb) / 2 + .008, BRASS))
        else:
            p.append(B(-.37, .37, .2, .23, za, zb, WOOD))
            p.append(B(-.3, .3, .23, .238, za + .03, zb - .03, WOOD))
            p.append(B(-.04, .04, .23, .25, (za + zb) / 2 - .008, (za + zb) / 2 + .008, BRASS))
    return C.join_all("sideboard", p)


# ---------------------------------------------------------------- 4 hutch

BAD_L = {(0, 0): "broken", (1, 1): "missing", (1, 2): "broken"}
BAD_R = {(0, 1): "missing", (1, 0): "broken", (0, 2): "broken"}


def hutch(deg=0):
    """Glass-fronted dresser 1.2 x 0.5 x 1.9: a base (two drawers over a two-door cupboard) with a worktop, an open plate niche
    and a narrower upper cabinet with two glazed doors (2 x 3 panes each, three panes broken out and three cracked), a cornice.
    deg = how far the four doors stand open (0 closed)."""
    p = shell(-.58, .58, -.24, .24, .1, .88, .02, WOOD_D)
    p.append(B(-.56, .56, -.22, .22, .38, .4, WOOD_D))
    p.append(B(-.57, .57, -.2, .22, .6, .87, WOOD_D))
    p.append(B(-.62, .62, -.27, .28, .88, .92, WOOD))
    for x in (-.55, .55):
        for y in (-.2, .2):
            p.append(B(x - .04, x + .04, y - .04, y + .04, 0, .1, WOOD_D))
    p.append(B(-.57, .57, .21, .24, .06, .13, WOOD_D))
    for k, x in enumerate((-.285, .285)):
        p.append(B(x - .275, x + .275, .215, .24, .63, .86, WOOD))
        p.append(B(x - .06, x + .06, .24, .26, .735, .755, BRASS))
    p.append(door(-.58, .215, .13, .6, .58, .025, 1, deg, WOOD, ((.08, .92),), knob=.5, inset=.05))
    p.append(door(.58, .215, .13, .6, .58, .025, -1, deg, WOOD, ((.08, .92),), knob=.5, inset=.05))
    for x in (-.58, .56):
        p.append(B(x, x + .02, -.24, .07, .92, 1.2, WOOD_D))
    p += [B(-.58, .58, -.24, -.22, .92, 1.2, WOOD_D), B(-.58, .58, .05, .07, 1.14, 1.2, WOOD_D), B(-.3, .3, .05, .07, 1.1, 1.14, WOOD_D)]
    p += shell(-.58, .58, -.24, .07, 1.2, 1.82, .02, WOOD_D)
    for z in (1.42, 1.62):
        p.append(B(-.56, .56, -.22, .05, z, z + .018, WOOD_D))
    p.append(glass_door(-.58, .05, 1.22, 1.8, .58, .026, 1, deg, WOOD, BAD_L))
    p.append(glass_door(.58, .05, 1.22, 1.8, .58, .026, -1, deg, WOOD, BAD_R))
    p += [B(-.62, .62, -.27, .1, 1.82, 1.86, WOOD), B(-.6, .6, -.26, .09, 1.86, 1.9, WOOD_D)]
    return C.join_all("hutch", p)


# ---------------------------------------------------------------- 5 range

def range_kitchen(oven_deg=0):
    """Iron kitchen range 1.0 x 0.62 x 0.9 (pipe to 1.55): a hollow iron carcase on four legs, a top plate with four round hobs and
    the chimney collar at the rear right, a firebox door and an ash door at the left, a large oven door (hinged at its bottom edge)
    over a warming drawer at the right, and a rail round three sides. oven_deg = how far the oven door is folded down (0 closed)."""
    p = shell(-.5, .5, -.31, .29, .12, .85, .02, METAL_D)
    for x in (-.46, .46):
        for y in (-.27, .25):
            p.append(B(x - .035, x + .035, y - .035, y + .035, 0, .12, METAL_D))
    p.append(B(-.5, .5, -.31, .31, .85, .875, METAL_D))
    for x in (-.32, -.1):
        for y in (-.1, .14):
            p.append(D((x, y, .875), (x, y, .883), .085, METAL_D, 8))
            p.append(D((x, y, .883), (x, y, .889), .05, METAL_D, 8))
    p.append(B(.2, .46, .05, .25, .875, .884, METAL_D))
    p.append(D((.36, -.2, .875), (.36, -.2, 1.55), .06, METAL_D, 8))
    p.append(D((.36, -.2, .875), (.36, -.2, .93), .075, METAL_D, 8))
    p += [B(-.5, -.02, .27, .29, .12, .85, METAL_D), B(-.02, .02, .27, .29, .12, .85, METAL_D), B(.46, .5, .27, .29, .12, .85, METAL_D),
          B(.02, .46, .27, .29, .12, .34, METAL_D), B(.02, .46, .27, .29, .78, .85, METAL_D)]
    p += [B(-.46, -.2, .29, .3, .52, .8, METAL_D), B(-.46, -.2, .29, .3, .2, .42, METAL_D), B(.04, .44, .29, .3, .16, .3, METAL_D)]
    p.append(RB((-.45, .3, .66), (-.2, .3, .66), .014, .014, STEEL_L))
    p.append(RB((-.38, .3, .31), (-.28, .3, .31), .014, .014, STEEL_L))
    p.append(D((-.1, .29, .68), (-.1, .32, .68), .018, METAL_D, 6))
    p.append(RB((.1, .35, .3), (.38, .35, .3), .016, .016, STEEL_L))
    p += [B(.04, .08, .3, .35, .27, .3, STEEL_L), B(.4, .44, .3, .35, .27, .3, STEEL_L)]
    p += [B(.02, .46, -.28, -.26, .36, .78, BLACK), B(.03, .45, -.26, .27, .34, .35, METAL_D)]
    rail = [(.57, -.28, .66), (.57, .36, .66), (-.57, .36, .66), (-.57, -.28, .66)]
    p.append(tube_path("rail", rail, .012, STEEL_L, 4))
    for x in (-.57, .57):
        p.append(RB((x, -.2, .66), (x * .88, -.2, .8), .02, .02, STEEL_L))
        p.append(RB((x, .26, .66), (x * .88, .26, .8), .02, .02, STEEL_L))
    p.append(RB((-.2, .36, .66), (-.2, .3, .83), .02, .02, STEEL_L))
    p.append(RB((.2, .36, .66), (.2, .3, .83), .02, .02, STEEL_L))
    od = [B(-.22, .22, 0, .03, 0, .46, METAL_D)]
    od.append(B(-.2, .2, .03, .036, .04, .42, METAL_D))
    od.append(RB((-.14, .05, .39), (.14, .05, .39), .016, .016, STEEL_L))
    for x in (-.14, .14):
        od.append(B(x - .01, x + .01, .03, .05, .385, .395, STEEL_L))
    p.append(group(od, "oven_door", pos=(.24, .29, .33), rot=(-oven_deg, 0, 0)))
    return C.join_all("range_kitchen", p)


# ---------------------------------------------------------------- 6 tiled stove

def _tile_uv(p, n):
    """Planar UVs on a 2 m span, the joint grid lined up with the stove edges; every face gets another stretch of the texture."""
    if abs(n.y) > .5:
        return ((p.x + .3125) / 2 + (0 if n.y > 0 else .375), (p.z - .25) / 2)
    if abs(n.x) > .5:
        return ((p.y + .3125) / 2 + (.1875 if n.x > 0 else .5625), (p.z - .25) / 2)
    return ((p.x + .3125) / 2, (p.y + .3125) / 2 + .125)


UV_FIX = {"stove_tiled": {"tex_il_tile": _tile_uv}}
KEEP_XY = {"wardrobe", "wardrobe_closed", "sideboard", "sideboard_closed", "hutch", "hutch_open", "range_kitchen", "range_kitchen_open",
           "sink_unit", "sink_unit_open"}


def stove_tiled():
    """Tiled stove (Kachelofen) 0.65 x 0.65 x 2.0: a square tower of glazed tiles (5 across, a 0.125 m grid, a few cracked and fallen
    off, drawn by the texture) with a stepped cornice and a plinth band, an iron firebox door over an ash door on the front (+Y)."""
    p = [B(-.3125, .3125, -.3125, .3125, 0, 1.875, TILE), B(-.34, .34, -.34, .34, 1.875, 1.95, TILE), B(-.325, .325, -.325, .325, 1.95, 2.0, TILE),
         B(-.33, .33, -.33, .33, 0, .06, TILE)]
    p += [B(-.115, .115, .3125, .335, .5, .74, METAL_D), B(-.09, .09, .335, .345, .53, .71, METAL_D), B(-.045, .045, .345, .36, .6, .64, METAL_D),
          B(-.1, .1, .3125, .33, .26, .38, METAL_D)]
    p.append(D((.07, .345, .57), (.07, .37, .57), .012, METAL_D, 5))
    for k in range(4):
        p.append(B(-.07, .07, .33, .338, .285 + k * .024, .297 + k * .024, METAL_D))
    return C.join_all("stove_tiled", p)


# ---------------------------------------------------------------- 7 sink unit

def sink_unit(deg=0):
    """Kitchen sink unit 1.1 x 0.6 x 1.2: a cream cupboard (hollow, one shelf, the waste pipe) with two panelled doors under a
    white enamel top: a deep basin at the left, a drainboard with grooves at the right, a splashback and a swan-neck tap.
    deg = how far the doors stand open (0 closed)."""
    p = shell(-.55, .55, -.28, .28, .06, .6, .02, CANVAS)
    p.append(B(-.52, .52, -.25, .25, 0, .06, CANVAS))
    p.append(B(0, .53, -.26, .26, .28, .3, CANVAS))
    p.append(D((-.18, 0, .66), (-.18, 0, .35), .02, STEEL_L, 6))
    p.append(D((-.18, 0, .35), (-.18, -.24, .35), .02, STEEL_L, 6))
    p.append(door(-.55, .255, .08, .58, .55, .026, 1, deg, CANVAS, ((.08, .92),), knob=.62, inset=.05))
    p.append(door(.55, .255, .08, .58, .55, .026, -1, deg, CANVAS, ((.08, .92),), knob=.62, inset=.05))
    p += [B(-.55, .55, -.3, .3, .6, .66, WHITE), B(-.55, .55, .2, .3, .66, .9, WHITE), B(-.55, -.47, -.3, .22, .66, .9, WHITE),
          B(.11, .17, -.3, .22, .66, .9, WHITE), B(.17, .55, -.3, .22, .84, .9, WHITE), B(-.55, .55, -.3, -.24, .9, 1.08, WHITE),
          B(-.55, .17, -.3, -.2, .66, .9, WHITE), D((-.18, .0, .66), (-.18, 0, .664), .03, BLACK, 8)]
    for k in range(5):
        p.append(B(.2, .52, -.17 + k * .07, -.15 + k * .07, .9, .905, STEEL_L))
    tap = [(-.18, -.24, .9), (-.18, -.24, 1.14), (-.18, -.2, 1.22), (-.18, -.1, 1.2), (-.18, -.07, 1.12)]
    p.append(tube_path("tap", tap, .015, STEEL_L, 6))
    for x in (-.28, -.08):
        p.append(B(x - .015, x + .015, -.24, -.2, 1.0, 1.04, STEEL_L))
    return C.join_all("sink_unit", p)


# ---------------------------------------------------------------- 8 crib

def crib_broken():
    """Wooden baby crib 1.25 x 0.65 x 1.0: four turned posts with finials, a top and a bottom rail on every side with spindles
    between them, a mattress. On the front long side (+Y) one spindle is gone, one is snapped off short and the loose piece lies
    on the mattress."""
    p = []
    for x in (-.6, .6):
        for y in (-.3, .3):
            p.append(D((x, y, 0), (x, y, .96), .03, WOOD_D, 6))
            p.append(D((x, y, .96), (x, y, 1.0), .038, WOOD_L, 6))
    for y in (-.3, .3):
        p.append(B(-.6, .6, y - .018, y + .018, .86, .91, WOOD))
        p.append(B(-.6, .6, y - .018, y + .018, .3, .34, WOOD))
        p.append(B(-.6, .6, y - .018, y + .018, .2, .24, WOOD))
    for x in (-.6, .6):
        p.append(B(x - .018, x + .018, -.3, .3, .86, .91, WOOD))
        p.append(B(x - .018, x + .018, -.3, .3, .3, .34, WOOD))
        p.append(B(x - .018, x + .018, -.3, .3, .2, .24, WOOD))
    for k in range(10):
        x = -.5 + k * .111
        for y in (-.3, .3):
            if y > 0 and k == 3:
                continue
            top = .56 if (y > 0 and k == 4) else .86
            p.append(D((x, y, .34), (x, y, top), .0125, WOOD, 4))
    for k in range(5):
        y = -.22 + k * .11
        for x in (-.6, .6):
            p.append(D((x, y, .34), (x, y, .86), .0125, WOOD, 4))
    p.append(B(-.57, .57, -.27, .27, .24, .3, WOOD_D))
    p.append(B(-.56, .56, -.26, .26, .3, .4, WHITE, bevel=.02))
    p.append(D((-.1, -.02, .415), (.2, .08, .415), .0125, WOOD, 4))
    return C.join_all("crib_broken", p)


MODELS = {
    "bed_wooden": bed_wooden, "wardrobe": wardrobe, "wardrobe_closed": lambda: wardrobe(0), "sideboard": sideboard,
    "sideboard_closed": lambda: sideboard(False), "hutch": hutch, "hutch_open": lambda: hutch(80), "range_kitchen": range_kitchen,
    "range_kitchen_open": lambda: range_kitchen(90), "stove_tiled": stove_tiled, "sink_unit": sink_unit,
    "sink_unit_open": lambda: sink_unit(85), "crib_broken": crib_broken,
}
