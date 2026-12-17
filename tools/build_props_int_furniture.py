"""Builds the interior furniture of the designer's catalog sheets E3 (desks and tables) and E4 (seating), Border Strip interiors.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_int_furniture.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.
The contact sheet of the hero renders:  python tools/build_props_int_furniture.py --sheet [hero|hero2]   (needs PIL, no Blender)

Metres, Z up, origin at the floor centre, lowest point z = 0, +Y is the front (the seating side, the drawer face, the shop
counter's customer side). Pieces whose open drawer or lid is part of the picture keep their body centred on x = y = 0 and the
drawer / lid sticks out beyond it. Collision comes from the layout box.
"""
import os
import sys

if "--sheet" in sys.argv:                                                     # contact sheet: plain python + PIL, no Blender
    from PIL import Image, ImageDraw
    work = os.path.join(os.getcwd(), ".superpowers", "vehicle-work", "props")
    import re
    src = open(__file__, encoding="utf-8").read()
    tag = sys.argv[sys.argv.index("--sheet") + 1] if len(sys.argv) > sys.argv.index("--sheet") + 1 else "hero"   # hero (back-left) | hero2 (front-right)
    names = [n for n in re.findall(r'^    "(\w+)": \(', src, re.M) if os.path.exists(os.path.join(work, n + "_" + tag + ".png"))]
    cols, tile = 5, 360
    sheet = Image.new("RGB", (cols * tile, ((len(names) + cols - 1) // cols) * (tile + 24)), (40, 44, 48))
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(names):
        im = Image.open(os.path.join(work, n + "_" + tag + ".png")).convert("RGB").resize((tile, tile))
        x, y = (i % cols) * tile, (i // cols) * (tile + 24)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + tile + 5), n, fill=(230, 230, 230))
    sheet.save(os.path.join(work, "int_furniture_sheet.png" if tag == "hero" else "int_furniture_sheet_front.png"))
    print("SHEET", len(names), "tiles")
    sys.exit(0)

import math

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import build_props_catalog as K  # noqa: E402  (shared helpers: group, lathe_f, ring_loft, rr_ring; also the small-prop renderer)
import prop_textures as T  # noqa: E402
from build_ak import ROOT  # noqa: E402
from build_props_road import solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")


def _skin(name, base, a, b, c=None, long=True):
    """Low-contrast skin: a lighter and a darker stain, optionally a third; long = grain streaks along the face's long edge."""
    cu, cv = (2, 50) if long else (7, 7)
    soft = lambda col, k=.55: tuple(int(base[i] + (col[i] - base[i]) * k) for i in range(3))          # pull a stain colour towards the base
    stains = [(soft(a), 0.30, cu, cv, 0.25), (soft(b), 0.24, cu + 1, int(cv * .8), -0.35)]
    if c:
        stains.append((soft(c, .5), 0.025, 6, 10, -0.4))
    T.SKINS[name] = (base, tuple(stains))


# new skins: prefix tex_if_
_skin("tex_if_oak", (134, 98, 62), (146, 108, 70), (106, 76, 48), (80, 58, 38))
_skin("tex_if_oak_dark", (96, 70, 46), (108, 80, 54), (76, 54, 36), (56, 40, 28))
_skin("tex_if_oak_pale", (166, 134, 96), (178, 146, 106), (140, 110, 78), (110, 86, 60))
_skin("tex_if_plank", (142, 124, 94), (154, 136, 104), (108, 92, 70), (84, 72, 54))
_skin("tex_if_plank_dark", (104, 86, 64), (116, 98, 72), (80, 66, 48), (60, 48, 36))
_skin("tex_if_plank_pale", (170, 148, 112), (182, 160, 124), (138, 118, 88), (110, 92, 68))
_skin("tex_if_steel", (88, 92, 90), (98, 102, 100), (72, 76, 74), (128, 92, 68), long=False)
_skin("tex_if_steel_light", (132, 136, 130), (144, 148, 142), (112, 116, 110), (140, 100, 72), long=False)
_skin("tex_if_iron", (46, 48, 48), (56, 58, 58), (36, 38, 38), (92, 66, 50), long=False)
_skin("tex_if_olive", (86, 96, 68), (98, 108, 78), (70, 78, 54), (124, 96, 64), long=False)
_skin("tex_if_tan", (176, 156, 116), (188, 168, 128), (150, 130, 96), (120, 92, 64), long=False)
_skin("tex_if_vinyl", (50, 48, 46), (60, 58, 54), (38, 36, 34), (130, 108, 60), long=False)
_skin("tex_if_ochre", (152, 118, 62), (164, 130, 72), (126, 96, 50), (100, 74, 42), long=False)
_skin("tex_if_beige", (170, 152, 118), (182, 164, 130), (146, 128, 96), (116, 98, 72), long=False)
_skin("tex_if_beige_light", (184, 166, 132), (194, 178, 144), (160, 142, 110), (130, 112, 84), long=False)

OAK = {C.WOOD: "tex_if_oak", C.WOOD_D: "tex_if_oak_dark", C.WOOD_L: "tex_if_oak_pale"}
PLK = {C.TIMBER: "tex_if_plank", C.TIMBER_D: "tex_if_plank_dark", C.TIMBER_L: "tex_if_plank_pale"}
WD, WDD, WDL = C.WOOD, C.WOOD_D, C.WOOD_L
TB, TBD, TBL = C.TIMBER, C.TIMBER_D, C.TIMBER_L
PAINT, FIELD, FABRIC, FABRIC_L, SEAT = C.KHAKI, C.OLIVE, (3, 0), (13, 0), (13, 2)
BLK, DK, IRON, STL, STEEL_FRAME = C.BLACK, C.METAL_D, C.METAL, C.STEEL_L, C.STEEL_D


# ---------------------------------------------------------------- helpers

def box(x0, x1, y0, y1, z0, z1, col):
    """An axis-aligned box from its extents."""
    return C.block("p", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), col)


def bar(a, b, w, t, col, up=(0, 0, 1)):
    return C.beam("p", a, b, w, t, col, up=up)


def pillow(c, size, col, ch=.03, axis=2, lean=0.0):
    """A chamfered, soft-edged box (upholstery): 4 rings stacked along `axis`; `lean` shifts the top ring along Y (a leaning back)."""
    h = [s / 2 for s in size]
    a1, a2 = [i for i in range(3) if i != axis]
    rings = []
    for t, k in ((-h[axis], ch), (-h[axis] + ch, 0), (h[axis] - ch, 0), (h[axis], ch)):
        ring = []
        for p in K.rr_ring(h[a1] - k, h[a2] - k, 0, ch * .8):
            v = [0.0, 0.0, 0.0]
            v[a1], v[a2], v[axis] = p.x, p.y, t
            v[1] += lean * (t + h[axis]) / (2 * h[axis])
            ring.append(Vector(c) + Vector(v))
        rings.append(ring)
    return K.ring_loft("pillow", rings, col)


def join(name, parts):
    return C.join_all(name, parts)


# ---------------------------------------------------------------- E3: desks and tables

def desk_office(open_=True):
    """Cell E3-1. Steel office desk 1.4 x 0.7 x 0.75: a tan top, an open kneehole with a modesty panel on the left, a three-drawer
    pedestal on the right (the middle drawer pulled out and hanging a little crooked), a shallow centre drawer."""
    P = [box(-.7, .7, -.35, .35, .72, .75, WDL)]
    for y0 in (-.32, .285):
        P.append(box(-.685, -.65, y0, y0 + .035, 0, .72, STEEL_FRAME))                     # the left steel legs
    P.append(box(-.685, -.67, -.30, .30, .12, .70, PAINT))                                  # left side panel
    P.append(box(-.67, .255, -.31, -.29, .25, .70, PAINT))                                  # modesty panel
    P.append(box(-.65, .255, .29, .32, .66, .72, PAINT))                                    # front apron
    P.append(box(-.5, -.05, .32, .335, .67, .71, PAINT))                                    # shallow centre drawer
    P.append(box(-.30, -.25, .335, .345, .68, .69, STL))
    for x0 in (.25, .635):
        for y0 in (-.32, .285):
            P.append(box(x0, x0 + .035, y0, y0 + .035, 0, .10, STEEL_FRAME))                # pedestal feet
    P.append(box(.255, .665, -.31, .30, .10, .30, PAINT))                                   # lower drawer box
    P.append(box(.255, .665, -.31, .30, .50, .72, PAINT))                                   # upper drawer box
    for x0 in (.255, .645):
        P.append(box(x0, x0 + .02, -.31, .30, .30, .50, PAINT))                             # the middle slot: walls ...
    P.append(box(.255, .665, -.31, -.30, .30, .50, PAINT))                                  # ... a back and a dark liner inside
    P.append(box(.275, .645, -.30, -.29, .30, .50, DK))
    for z0, z1 in ((.115, .29), (.51, .69)):
        P.append(box(.265, .655, .30, .32, z0, z1, PAINT))                                  # drawer fronts
        P.append(box(.38, .54, .32, .335, (z0 + z1) / 2 - .008, (z0 + z1) / 2 + .008, STL))
    d = [box(-.19, .19, 0, .02, 0, .17, PAINT), box(-.07, .07, .02, .035, .08, .095, STL),   # the pulled drawer, built round its front
         box(-.17, .17, -.44, 0, 0, .012, PAINT), box(-.17, -.155, -.44, 0, 0, .13, PAINT),
         box(.155, .17, -.44, 0, 0, .13, PAINT), box(-.17, .17, -.44, -.425, 0, .13, PAINT)]
    P.append(K.group(d, "drawer", pos=(.46, .30 + (.26 if open_ else 0), .31), rot=(-5, 0, 6) if open_ else (0, 0, 0)))
    return join("desk_office", P)


def table_writing():
    """Cell E3-2. Small writing table 1.0 x 0.55 x 0.75: a thin top, four tapering legs, an apron with two drawers with bar handles."""
    P = [box(-.5, .5, -.275, .275, .72, .75, WD)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(solid("leg", (sx * .45, sy * .21, .36), (.032, .032, .72), WDD, taper=1.55))
    P.append(box(-.43, .43, .195, .225, .62, .72, WD))                                      # front and back apron
    P.append(box(-.43, .43, -.225, -.195, .62, .72, WD))
    for sx in (-1, 1):
        P.append(box(sx * .45 - .015, sx * .45 + .015, -.2, .2, .62, .72, WD))               # side aprons
    for x0, x1 in ((-.40, -.03), (.03, .40)):
        P.append(box(x0, x1, .225, .238, .645, .695, WDL))                                  # drawer fronts
        P.append(box((x0 + x1) / 2 - .045, (x0 + x1) / 2 + .045, .238, .25, .662, .676, DK))
    return join("table_writing", P)


def counter_shop(open_=True):
    """Cell E3-3. Shop counter 2.0 x 0.68 x 1.06: a plinth, vertical plank panels, a top, and at the right end a hatch (a hinged
    lid section 0.6 wide, hinged at the back; shown open at 100 degrees with a stay), the bin below it visible."""
    P = [box(-1.02, 1.02, -.34, .34, 0, .10, TBD)]
    P.append(box(-.98, .98, -.31, -.29, .10, 1.03, TB))                                     # back
    P.append(box(-.98, .98, .29, .31, .10, 1.03, TBD))                                      # front core (grooves show it)
    for sx in (-1, 1):
        P.append(box(sx * .97 - .01, sx * .97 + .01, -.31, .31, .10, 1.03, TBD))            # ends
    P.append(box(.33, .35, -.31, .31, .10, 1.03, TBD))                                      # the hatch divider
    P.append(box(.35, .96, -.31, .31, .18, .20, TBD))                                       # bin floor
    for k in range(11):                                                                     # front planks
        x = -.89 + .178 * k
        P.append(box(x - .084, x + .084, .31, .325, .11, 1.02, TBL if k % 3 else TB))
    for sx in (-1, 1):
        for k in range(3):                                                                  # end planks
            y = -.2 + .2 * k
            P.append(box(sx * .98 - .0075 + sx * .0075, sx * .98 + sx * .015, y - .095, y + .095, .11, 1.02, TBL if k == 1 else TB))
    P.append(box(-1.0, .35, -.34, .34, 1.03, 1.06, TBL))                                    # top, solid part
    P.append(box(.35, 1.0, .30, .34, 1.03, 1.06, TBL))                                      # top round the hatch
    P.append(box(.35, 1.0, -.34, -.30, 1.03, 1.06, TBL))
    P.append(box(.97, 1.0, -.34, .34, 1.03, 1.06, TBL))
    lid = [box(-.30, .30, 0, .60, -.03, 0, TB), box(-.30, .30, .08, .14, 0, .02, TBD), box(-.30, .30, .46, .52, 0, .02, TBD)]
    for sx in (-1, 1):
        lid.append(box(sx * .2 - .03, sx * .2 + .03, -.03, .04, -.045, .012, DK))           # hinges
    ang = 100 if open_ else 0
    hinge = Vector((.66, -.31, 1.06))
    P.append(K.group(lid, "lid", pos=tuple(hinge), rot=(ang, 0, 0)))
    if open_:                                                                               # the stay from the lid to the top rim
        a = math.radians(ang)
        p0 = hinge + Vector((.27, .40 * math.cos(a), .40 * math.sin(a)))
        P.append(bar(tuple(p0), (.93, .14, 1.06), .025, .015, DK, up=(1, 0, 0)))
    return join("counter_shop", P)


def table_plank_shelf():
    """Cell E3-4. Long plank table 1.6 x 0.8 x 0.8 with a framed top and a slatted shelf between low stretchers."""
    P = [box(-.8, .8, -.4, .4, .76, .80, TB)]
    for sy in (-1, 1):
        P.append(box(-.8, .8, sy * .385 - .015, sy * .385 + .015, .80, .815, TBL))          # the top's rim
    for sx in (-1, 1):
        P.append(box(sx * .785 - .015, sx * .785 + .015, -.37, .37, .80, .815, TBL))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(box(sx * .73 - .04, sx * .73 + .04, sy * .33 - .04, sy * .33 + .04, 0, .76, TBD))   # legs
    for sy in (-1, 1):
        P.append(box(-.73, .73, sy * .33 - .015, sy * .33 + .015, .66, .76, TB))            # long aprons
        P.append(box(-.73, .73, sy * .33 - .02, sy * .33 + .02, .17, .23, TB))              # lower long stretchers
    for sx in (-1, 1):
        P.append(box(sx * .73 - .015, sx * .73 + .015, -.33, .33, .66, .76, TB))            # end aprons
        P.append(box(sx * .73 - .02, sx * .73 + .02, -.33, .33, .14, .20, TB))              # lower end stretchers
    for k in range(10):                                                                     # shelf slats along Y
        x = -.64 + k * .142
        P.append(box(x - .055, x + .055, -.35, .35, .23, .25, TBL if k % 2 else TB))
    return join("table_plank_shelf", P)


def table_field_folding():
    """Cell E3-5. Folding field table 1.2 x 0.6 x 0.75: an olive rounded top, steel X-legs at each end (rail under the top, foot pads),
    a cross tube and a stay bar."""
    rr = lambda z: K.rr_ring(.6, .3, z, .07)
    P = [K.ring_loft("top", [rr(.715), rr(.75)], FIELD)]
    for sx in (-1, 1):
        x = sx * .5
        P.append(bar((x, -.26, .02), (x, .20, .70), .03, .026, STEEL_FRAME, up=(1, 0, 0)))
        P.append(bar((x, .26, .02), (x, -.20, .70), .03, .026, STEEL_FRAME, up=(1, 0, 0)))
        P.append(box(x - .015, x + .015, -.22, .22, .685, .715, STEEL_FRAME))               # rail under the top
        for sy in (-1, 1):
            P.append(box(x - .02, x + .02, sy * .26 - .025, sy * .26 + .025, 0, .03, BLK))   # foot pads
        P.append(bar((sx * .38, 0, .69), (x, 0, .46), .025, .02, STEEL_FRAME, up=(0, 1, 0)))  # the stay
    P.append(box(-.5, .5, -.015, .015, .355, .385, STEEL_FRAME))                            # cross tube at the X
    return join("table_field_folding", P)


def table_kitchen():
    """Cell E3-6. Kitchen table 1.1 x 0.7 x 0.76: turned legs (square block under the apron, bobbins, a tapering foot), an apron
    and a front drawer with a brass bar handle."""
    prof = [(.02, 0), (.03, .04), (.022, .09), (.034, .15), (.022, .22), (.025, .30), (.037, .36), (.027, .42), (.037, .46)]
    P = [box(-.55, .55, -.35, .35, .72, .76, WDL)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * .48, sy * .29, 0)
            P.append(K.lathe_f("leg", prof, 6, WD, c=c))
            P.append(box(c[0] - .03, c[0] + .03, c[1] - .03, c[1] + .03, .46, .72, WD))
    P.append(box(-.45, .45, .27, .30, .62, .72, WD))
    P.append(box(-.45, .45, -.30, -.27, .62, .72, WD))
    for sx in (-1, 1):
        P.append(box(sx * .48 - .015, sx * .48 + .015, -.27, .27, .62, .72, WD))
    P.append(box(-.25, .25, .30, .318, .63, .69, WDL))                                      # drawer front
    P.append(box(-.07, .07, .318, .33, .652, .664, C.BRASS_L))
    return join("table_kitchen", P)


def vise(x, s, ztop):
    """An iron bench vice on the front edge: body under the top, fixed jaw rising above it, moving jaw, screw and a cross handle."""
    return [box(x - .07 * s, x + .07 * s, .15, .35, ztop - .14, ztop - .06, IRON),
            box(x - .09 * s, x + .09 * s, .34, .40, ztop - .10, ztop + .10 * s, IRON),
            box(x - .09 * s, x + .09 * s, .43, .48, ztop - .06, ztop + .10 * s, IRON),
            C.drum("screw", (x, .48, ztop + .03 * s), (x, .66 * s + .1, ztop + .03 * s), .011 * s, STL, 6),
            box(x - .12 * s, x + .12 * s, .64 * s + .1, .66 * s + .1, ztop + .02 * s, ztop + .04 * s, STL),
            box(x - .135 * s, x - .115 * s, .63 * s + .1, .67 * s + .1, ztop + .01 * s, ztop + .05 * s, IRON),
            box(x + .115 * s, x + .135 * s, .63 * s + .1, .67 * s + .1, ztop + .01 * s, ztop + .05 * s, IRON)]


def workbench():
    """Cell E3-7. Workbench 1.8 x 0.7 x 0.9 (backboard to 1.28): a two-plank top, four thick legs with stretchers and a low shelf, two
    iron vices on the front edge (the screw handles point out front), a backboard on end posts with a chisel rack, a saw, a hammer."""
    P = [box(-.9, .9, -.35, -.005, .84, .90, TBL), box(-.9, .9, .005, .35, .84, .90, TBL)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(box(sx * .8 - .045, sx * .8 + .045, sy * .3 - .045, sy * .3 + .045, 0, .84, TB))
    for sy in (-1, 1):
        P.append(box(-.8, .8, sy * .3 - .015, sy * .3 + .015, .70, .84, TB))                # aprons
        P.append(box(-.8, .8, sy * .3 - .02, sy * .3 + .02, .15, .23, TB))                  # lower stretchers
    for sx in (-1, 1):
        P.append(box(sx * .8 - .02, sx * .8 + .02, -.3, .3, .68, .76, TB))                  # end rails
        P.append(box(sx * .8 - .02, sx * .8 + .02, -.3, .3, .15, .23, TB))
    P.append(box(-.78, .78, -.29, .29, .23, .255, TBL))                                     # low shelf
    P.append(box(-.88, .88, -.38, -.35, .90, 1.28, TB))                                     # backboard
    for sx in (-1, 1):
        P.append(box(sx * .84 - .04, sx * .84 + .04, -.39, -.31, .84, 1.28, TBD))           # its end posts
    P.append(box(-.88, .88, -.36, -.31, 1.26, 1.29, TBL))                                   # top ledge
    P.append(box(.0, .7, -.35, -.31, 1.0, 1.04, TBD))                                       # chisel rack
    for k in range(5):
        x = .08 + .13 * k
        P.append(box(x - .014, x + .014, -.345, -.315, 1.04, 1.14, TBD if k % 2 else TBL))
        P.append(box(x - .012, x + .012, -.343, -.317, 1.04, 1.06, STL))
    P.append(box(-.8, -.42, -.35, -.34, 1.0, 1.16, STL))                                    # saw blade
    P.append(box(-.42, -.32, -.352, -.33, 1.04, 1.14, TBD))                                 # saw handle
    P.append(box(.52, .54, -.352, -.332, 1.05, 1.22, TBD))                                  # hammer
    P.append(box(.47, .59, -.355, -.325, 1.20, 1.25, IRON))
    P.append(box(-.25, .2, -.35, -.34, 1.16, 1.18, STL))                                    # a steel rule
    P += vise(-.76, 1.0, .90) + vise(.62, .8, .90)
    return join("workbench", P)


def table_trestle():
    """Cell E3-8. Trestle table 1.9 x 0.7 x 0.75: three top planks on end cleats, an X of two legs at each end, a long stretcher between."""
    P = []
    for k, y in enumerate((-.225, 0, .225)):
        P.append(box(-.95, .95, y - .11, y + .11, .71, .75, TBL if k == 1 else TB))
    for sx in (-1, 1):
        x = sx * .7
        P.append(box(x - .035, x + .035, -.33, .33, .67, .71, TBD))                         # cleat
        P.append(bar((x - .026, -.29, 0), (x - .026, .27, .68), .07, .05, TB, up=(1, 0, 0)))
        P.append(bar((x + .026, .29, 0), (x + .026, -.27, .68), .07, .05, TB, up=(1, 0, 0)))
    P.append(box(-.7, .7, -.025, .025, .38, .45, TBD))                                      # stretcher
    return join("table_trestle", P)


# ---------------------------------------------------------------- E4: seating

def chair_wood_parts():
    """Cell E4-1 parts. Wooden chair, seat 0.45 high, 0.88 overall, 0.44 wide: a tapering plank seat, four legs, rails, rear posts
    leaning back, a top rail and three back slats."""
    lean = lambda z: -.19 - .065 * (z - .43) / .45
    rings = [[Vector((x, y, z)) for x, y in ((-.19, -.21), (.19, -.21), (.22, .21), (-.22, .21))] for z in (.425, .45)]
    P = [K.ring_loft("seat", rings, WDL)]
    for sx in (-1, 1):
        x = sx * .185
        P.append(bar((x, .18, 0), (x, .18, .43), .04, .04, WD, up=(0, 1, 0)))               # front legs
        P.append(bar((x, -.17, 0), (x, -.19, .43), .04, .04, WD, up=(0, 1, 0)))             # rear legs
        P.append(bar((x, -.19, .43), (x, lean(.88), .88), .04, .035, WD, up=(0, 1, 0)))     # posts
        P.append(box(x - .012, x + .012, -.17, .18, .16, .19, WD))                           # side rails
    P.append(box(-.17, .17, .167, .193, .20, .23, WD))
    P.append(box(-.17, .17, -.20, -.175, .20, .23, WD))
    P.append(solid("toprail", (0, lean(.83), .83), (.38, .03, .09), WDL, rot=(8.2, 0, 0)))
    P.append(solid("midrail", (0, lean(.54), .54), (.38, .025, .045), WD, rot=(8.2, 0, 0)))
    for x in (-.075, 0, .075):
        P.append(bar((x, lean(.56), .56), (x, lean(.79), .79), .045, .016, WD, up=(0, 1, 0)))
    return P


def chair_wood():
    return join("chair_wood", chair_wood_parts())


def chair_fallen():
    """Cell E4-9. The wooden chair toppled onto its side, a little turned."""
    return K.group(chair_wood_parts(), "chair_fallen", pos=(0, 0, .5), rot=(0, 90, 12))


def chair_swivel():
    """Cell E4-2. Office swivel chair: five-star base on casters, a gas column, a worn black seat pad, a bent stem and a round-cornered
    back pad, two small lever stubs under the seat. Seat 0.5 high, 0.9 overall."""
    P = [C.drum("column", (0, 0, .11), (0, 0, .44), .028, STL, 8), C.drum("collar", (0, 0, .11), (0, 0, .25), .04, IRON, 8),
         C.drum("hub", (0, 0, .085), (0, 0, .13), .06, IRON, 8)]
    for k in range(5):
        a = math.radians(90 + 72 * k)
        c, s = math.cos(a), math.sin(a)
        tip = (c * .3, s * .3)
        P.append(bar((0, 0, .115), (tip[0], tip[1], .095), .045, .022, IRON))
        P.append(box(tip[0] - .012, tip[0] + .012, tip[1] - .012, tip[1] + .012, .03, .095, IRON))
        P.append(C.drum("wheel", (tip[0] - s * .014, tip[1] + c * .014, .03), (tip[0] + s * .014, tip[1] - c * .014, .03), .03, BLK, 6))
    P.append(box(-.1, .1, -.1, .1, .425, .455, IRON))                                       # tilt box under the seat
    seat = [K.rr_ring(.2, .19, .45, .06), K.rr_ring(.23, .22, .47, .06), K.rr_ring(.23, .22, .51, .06), K.rr_ring(.21, .2, .525, .06)]
    P.append(K.ring_loft("seat", seat, C.RUBBER))
    P.append(bar((0, -.2, .45), (0, -.27, .60), .05, .022, IRON, up=(1, 0, 0)))             # the stem
    P.append(bar((0, -.27, .60), (0, -.285, .64), .05, .022, IRON, up=(1, 0, 0)))
    rings = []
    for z, k in ((.60, .06), (.62, 0), (.88, 0), (.9, .06)):
        rings.append([Vector((p.x, -.30 - .04 * (z - .6) / .3 + p.y, z)) for p in K.rr_ring(.21 - k, .035 - k * .3, 0, .03)])
    P.append(K.ring_loft("back", rings, C.RUBBER))
    for sx in (-1, 1):
        P.append(bar((sx * .1, 0, .43), (sx * .28, .02, .435), .018, .014, BLK))            # lever stubs
    return join("chair_swivel", P)


def chair_folding():
    """Cell E4-3. Folding metal chair 0.44 wide, 0.86 high, seat 0.45: tube legs (rear pair rising into the back frame, front pair
    splaying forward), a pressed seat pan with a rim, a pressed back panel in a tube frame."""
    P = []
    for sx in (-1, 1):
        x = sx * .21
        P.append(bar((x, -.17, 0), (x, -.20, .45), .022, .022, STEEL_FRAME, up=(0, 1, 0)))
        P.append(bar((x, -.20, .45), (x, -.25, .86), .022, .022, STEEL_FRAME, up=(0, 1, 0)))
        P.append(bar((x, .02, .44), (x, .21, 0), .022, .022, STEEL_FRAME, up=(0, 1, 0)))
        P.append(box(x - .018, x + .018, .19, .23, 0, .02, BLK))                            # feet
        P.append(box(x - .018, x + .018, -.19, -.15, 0, .02, BLK))
    P.append(box(-.21, .21, -.19, .02, .43, .445, STEEL_FRAME))                             # hinge bar between the leg pairs
    P.append(box(-.2, .2, -.22, .2, .445, .46, STEEL_FRAME))            # seat pan
    for sy, w in ((-.22, .02), (.2, .02)):
        P.append(box(-.2, .2, sy - w / 2, sy + w / 2, .46, .475, STEEL_FRAME))              # rim lips
    for sx in (-1, 1):
        P.append(box(sx * .19 - .01, sx * .19 + .01, -.22, .2, .46, .475, STEEL_FRAME))
    for k in range(3):
        P.append(box(-.12 + k * .12 - .012, -.12 + k * .12 + .012, -.14, .12, .46, .468, STEEL_FRAME))   # pressed ribs
    P.append(solid("back", (0, -.235, .70), (.39, .018, .26), STEEL_FRAME, rot=(8, 0, 0)))
    P.append(solid("backrim", (0, -.245, .84), (.42, .025, .045), STEEL_FRAME, rot=(8, 0, 0)))
    return join("chair_folding", P)


def stool_round():
    """Cell E4-4. Round wooden stool 0.36 across and 0.52 high: a thick round seat with three wedge keys, three splayed legs (one at
    the back) joined by a triangle of rails."""
    P = [K.lathe_f("seat", [(.15, .47), (.18, .485), (.18, .51), (.165, .52)], 10, WDL)]
    pts = []
    for a in (-90, 30, 150):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        top, foot = (c * .10, s * .10, .47), (c * .18, s * .18, .0)
        P.append(C.drum("leg", foot, top, .024, WD, 6))
        pts.append((c * .1 + (c * .18 - c * .1) * .4, s * .1 + (s * .18 - s * .1) * .4, .21))
        P.append(box(c * .1 - .02, c * .1 + .02, s * .1 - .02, s * .1 + .02, .52, .53, WDD))   # wedge keys on top
    for i in range(3):
        P.append(bar(pts[i], pts[(i + 1) % 3], .026, .024, WD, up=(0, 0, 1)))
    return join("stool_round", P)


def bench_iron_slat():
    """Cell E4-5. Park bench 1.8 x 0.62 x 0.87 with cast-iron ends: front and back legs, a seat support, an arm with a scroll under
    it; four seat slats, five back slats leaning back, a centre leg and a back stay."""
    P = []
    paths = [[(.26, 0), (.2, .12), (.2, .3), (.22, .44), (.25, .52), (.27, .60)],          # front leg up into the arm
             [(.27, .60), (.2, .645), (.05, .645), (-.1, .625), (-.22, .60)],               # arm
             [(-.25, 0), (-.2, .2), (-.17, .4), (-.2, .6), (-.27, .86)],                    # back leg up the back
             [(.2, .43), (.0, .415), (-.17, .40)]]                                          # seat support
    scroll = [(.09 + r * math.cos(math.radians(a)), .52 + r * math.sin(math.radians(a)))
              for a, r in ((200, .11), (240, .105), (290, .09), (340, .075), (30, .06), (80, .048), (130, .038), (190, .03))]
    for sx in (-1, 1):
        x = sx * .81
        for pth in paths + [scroll]:
            P.append(tube_path("iron", [(x, y, z) for y, z in pth], .02, IRON, 4))
        P.append(box(x - .02, x + .02, .2, .3, 0, .02, IRON))
        P.append(box(x - .02, x + .02, -.31, -.2, 0, .02, IRON))
    P.append(tube_path("centre", [(0, .02, 0), (0, .02, .41)], .02, IRON, 4))
    P.append(tube_path("stay", [(0, -.17, .4), (0, -.19, .6), (0, -.27, .86)], .016, IRON, 4))
    for k, y in enumerate((-.15, -.05, .05, .15)):
        P.append(box(-.82, .82, y - .045, y + .045, .42, .45, WD if k % 2 else WDL))
    for k in range(5):
        z = .52 + .085 * k
        P.append(solid("slat", (0, -.2 - (z - .5) * .22, z), (1.64, .02, .07), WD if k % 2 else WDL, rot=(12, 0, 0)))
    return join("bench_iron_slat", P)


def bench_plank():
    """Cell E4-6. Plain plank bench 1.9 x 0.4 x 0.45: three planks on two notched end boards (two feet each), a long stretcher
    through the ends with key wedges."""
    P = []
    for yc in (-.13, 0, .13):
        P.append(box(-.95, .95, yc - .062, yc + .062, .405, .45, TBL if yc == 0 else TB))
    for sx in (-1, 1):
        x = sx * .78
        P.append(box(x - .03, x + .03, -.17, .17, .30, .405, TBD))
        for sy in (-1, 1):
            P.append(box(x - .03, x + .03, sy * .09 if sy > 0 else -.17, .17 if sy > 0 else -.09, 0, .30, TBD))
        P.append(box(x + sx * .03, x + sx * .06, -.02, .02, .19, .27, TBD))                 # stretcher end through the board
        P.append(box(x + sx * .045 - .01, x + sx * .045 + .01, -.03, .03, .15, .31, TB))   # key wedge
    P.append(box(-.78, .78, -.02, .02, .19, .27, TBD))
    return join("bench_plank", P)


def armchair():
    """Cell E4-7. Upholstered armchair 0.88 x 0.8 x 0.85: four short tapered feet, a base, a seat cushion, rolled arms and a tall
    back leaning back."""
    P = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(solid("foot", (sx * .35, sy * .3, .05), (.05, .05, .1), WDD, taper=1.4))
    P.append(pillow((0, 0, .21), (.88, .80, .22), FABRIC, .04))                              # base
    P.append(pillow((0, .06, .385), (.52, .62, .14), FABRIC_L, .05))                         # seat cushion
    for sx in (-1, 1):
        P.append(pillow((sx * .355, .0, .36), (.17, .80, .52), FABRIC, .06))                # arms
    P.append(pillow((0, -.28, .50), (.88, .24, .70), FABRIC, .06, lean=-.09))                # back
    return join("armchair", P)


def sofa_two():
    """Cell E4-8. Two-seat sofa 1.7 x 0.85 x 0.85: tapered feet, a base, two seat cushions, two rolled arms, a back and two back cushions."""
    P = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(solid("foot", (sx * .76, sy * .3, .05), (.05, .05, .1), WDD, taper=1.4))
    P.append(pillow((0, 0, .21), (1.7, .85, .22), FABRIC_L, .04))
    for sx in (-1, 1):
        P.append(pillow((sx * .33, .08, .385), (.64, .62, .14), SEAT, .05))                  # seat cushions
        P.append(pillow((sx * .765, 0, .36), (.17, .85, .52), FABRIC_L, .06))                # arms
        P.append(pillow((sx * .33, -.2, .62), (.62, .22, .42), SEAT, .06, lean=-.05))        # back cushions
    P.append(pillow((0, -.34, .45), (1.7, .17, .70), FABRIC_L, .05, lean=-.06))              # back
    return join("sofa_two", P)


# ---------------------------------------------------------------- build

ZONLY = {"desk_office", "desk_office_closed", "counter_shop", "counter_shop_closed"}          # body is designed centred: lift only
MODELS = {
    "desk_office": (desk_office, {**OAK, PAINT: "tex_if_tan", STEEL_FRAME: "tex_if_steel"}),
    "desk_office_closed": (lambda: desk_office(False), {**OAK, PAINT: "tex_if_tan", STEEL_FRAME: "tex_if_steel"}),
    "table_writing": (table_writing, OAK),
    "counter_shop": (counter_shop, PLK),
    "counter_shop_closed": (lambda: counter_shop(False), PLK),
    "table_plank_shelf": (table_plank_shelf, PLK),
    "table_field_folding": (table_field_folding, {FIELD: "tex_if_olive", STEEL_FRAME: "tex_if_steel"}),
    "table_kitchen": (table_kitchen, OAK),
    "workbench": (workbench, {**PLK, IRON: "tex_if_iron", STL: "tex_if_steel_light"}),
    "table_trestle": (table_trestle, PLK),
    "chair_wood": (chair_wood, OAK),
    "chair_fallen": (chair_fallen, OAK),
    "chair_swivel": (chair_swivel, {C.RUBBER: "tex_if_vinyl", IRON: "tex_if_steel"}),
    "chair_folding": (chair_folding, {STEEL_FRAME: "tex_if_steel_light"}),
    "stool_round": (stool_round, OAK),
    "bench_iron_slat": (bench_iron_slat, {**OAK, IRON: "tex_if_iron"}),
    "bench_plank": (bench_plank, PLK),
    "armchair": (armchair, {FABRIC: "tex_if_ochre", FABRIC_L: "tex_if_ochre", WDD: "tex_if_oak_dark"}),
    "sofa_two": (sofa_two, {FABRIC_L: "tex_if_beige", SEAT: "tex_if_beige_light", WDD: "tex_if_oak_dark"}),
}
# seen from the front (+Y) the cell's right is -X: the pedestal, the shop hatch and the big vice are drawn on the cell's right/left, so mirror them
MIRROR = {"desk_office", "desk_office_closed", "counter_shop", "counter_shop_closed", "workbench"}
HERO = (-1.0, -1.3, .7)


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    func, skin_of = MODELS[short]
    ob = func()
    ob.name = ob.data.name = out_id
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    dx, dy = (0, 0) if short in ZONLY else (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2)
    ob.data.transform(Matrix.Translation((dx, dy, -lo.z)))
    if short in MIRROR:
        ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        ob.data.flip_normals()
    ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, skin_of, WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=HERO)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", HERO), ("hero2", (-HERO[0], -HERO[1], HERO[2]))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
