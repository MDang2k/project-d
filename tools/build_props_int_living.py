"""Builds the interior-living props from the designer's sheets (catalog E5 barracks fittings, catalog E6 home furniture):
E5: bunk_bed, cot_canvas, bunk_bed_broken, stove_potbelly, coat_rack_wall, washbasin_trough, shelf_wall, dustbin, notice_board.
E6 (build_props_int_living_home.py): bed_wooden, wardrobe(+_closed), sideboard(+_closed), hutch(+_open), range_kitchen(+_open),
stove_tiled, sink_unit(+_open), crib_broken.

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_int_living.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, +Y front (the long side of the bunk beds and the cot, the foot end of the wooden bed and the crib, doors, drawers,
hooks, taps), origin at the floor centre with the lowest point on z = 0. Wall pieces (hook board, shelf, notice board) have their
back face on y = -depth/2 and hang at the height they would hang. Pieces that open (wardrobe, sideboard, hutch, range, sink) are
centred on their closed carcase (the open doors and the pulled drawer overhang it), so the open and closed files swap in place.
Collision comes from the layout box.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from int_living_common import B, BRASS, D, RB, WORK, group, reuv, shell, solid, tube_path, lathe  # noqa: E402,F401
import build_props_int_living_home as H  # noqa: E402

STEEL, STEEL_L, METAL_D, WOOD, WOOD_D, WOOD_L = C.STEEL, C.STEEL_L, C.METAL_D, C.WOOD, C.WOOD_D, C.WOOD_L
WHITE, WHITE_L, KHAKI, CANVAS, BLACK = C.WHITE, C.WHITE_L, C.KHAKI, C.CANVAS, C.BLACK

SKIN_OF = {
    "bunk_bed": {STEEL: "tex_il_bedframe", WHITE: "tex_il_ticking", KHAKI: "tex_il_blanket", WOOD: "tex_il_wood_grey"},
    "bunk_bed_broken": {STEEL: "tex_il_bedframe", WHITE: "tex_il_ticking", KHAKI: "tex_il_blanket", WOOD: "tex_il_wood_grey"},
    "cot_canvas": {STEEL_L: "tex_il_zinc", CANVAS: "tex_il_canvas"},
    "stove_potbelly": {METAL_D: "tex_il_cast"},
    "coat_rack_wall": {WOOD: "tex_il_wood_mid", METAL_D: "tex_il_cast"},
    "washbasin_trough": {STEEL_L: "tex_il_zinc", STEEL: "tex_il_pipe"},
    "shelf_wall": {WOOD: "tex_il_wood_mid", METAL_D: "tex_il_cast"},
    "dustbin": {STEEL_L: "tex_il_zinc"},
    "notice_board": {WOOD_D: "tex_il_wood_dark", WOOD_L: "tex_il_cork", WHITE_L: "tex_il_paper"},
}
SKIN_OF.update(H.SKIN_OF)


# ---------------------------------------------------------------- 1 + 3 bunk beds

XE, YE = .97, .45                                   # end frames at x = +-XE, posts at y = +-YE
DECKS = (.40, 1.28)                                 # side-rail heights of the lower and the upper bunk


def bunk_frame(parts):
    """Two arched tubular end frames with rails, the side rails of both decks, the guard arch of the upper bunk and the ladder."""
    arch = [(-YE, 0), (-YE, 1.52), (-YE + .02, 1.66), (-YE + .09, 1.73), (-.2, 1.75), (.2, 1.75), (YE - .09, 1.73), (YE - .02, 1.66), (YE, 1.52), (YE, 0)]
    for s in (-1, 1):
        x = s * XE
        parts.append(tube_path("arch", [(x, y, z) for y, z in arch], .022, STEEL, 4))
        for z in DECKS:
            parts.append(RB((x, -YE, z), (x, YE, z), .05, .03, STEEL, up=(1, 0, 0)))
        parts.append(RB((x, -YE, .86), (x, YE, .86), .03, .02, STEEL, up=(1, 0, 0)))
    for z in DECKS:
        for y in (-YE, YE):
            parts.append(RB((-XE, y, z), (XE, y, z), .05, .03, STEEL, up=(0, 1, 0)))
    g = [(-.5, 1.43), (-.5, 1.6), (-.46, 1.66), (.46, 1.66), (.5, 1.6), (.5, 1.43)]
    parts.append(tube_path("guard", [(x, YE, z) for x, z in g], .016, STEEL, 4))
    for x in (-.63, -.87):                                                               # the ladder on the front
        parts.append(tube_path("lad", [(x, YE + .03, .05), (x, YE + .03, 1.4)], .014, STEEL, 4))
    for k in range(6):
        parts.append(RB((-.63, YE + .03, .3 + .2 * k), (-.87, YE + .03, .3 + .2 * k), .02, .02, STEEL))


def slats(parts, z, skip=(), stub=()):
    """Bare wooden slats across a deck (ten, 0.2 m apart) on two steel runners; skip = indices left out, stub = indices snapped short."""
    for y in (-.17, .17):
        parts.append(B(-.95, .95, y - .02, y + .02, z + .005, z + .025, STEEL))
    for k in range(10):
        if k in skip:
            continue
        x = -.9 + .2 * k
        parts.append(B(x - .045, x + .045, -.43, .0 if k in stub else .43, z + .025, z + .045, WOOD))


def bunk_bed():
    """Metal bunk bed 2.0 x 1.0 x 1.75: arched tubular end frames, a lower and an upper deck with a striped mattress and a rolled
    blanket each (at +X), a guard arch on the upper front and a ladder at the -X end of the front (+Y)."""
    p = []
    bunk_frame(p)
    for z in DECKS:
        p.append(B(-.94, .94, -.41, .41, z + .025, z + .145, WHITE, bevel=.015))
        p.append(D((.78, -.3, z + .23), (.78, .3, z + .23), .085, KHAKI, 8))
    return C.join_all("bunk_bed", p)


def bunk_bed_broken():
    """The wrecked bunk bed: same frame, no mattresses, bare slats; three slats gone from the lower deck (one hanging, one stub
    on the floor), two missing and one snapped on the upper deck, two slat pieces lying under the bed."""
    p = []
    bunk_frame(p)
    slats(p, DECKS[0], skip=(2, 3, 4))
    slats(p, DECKS[1], skip=(6, 7), stub=(2,))
    z = DECKS[0] + .035
    p.append(RB((-.3, .43, z), (-.34, .12, z - .16), .09, .02, WOOD))                      # hangs from the front rail
    p.append(RB((-.1, -.43, z), (-.1, -.12, z - .1), .09, .02, WOOD))                      # leans from the back rail
    p.append(RB((-.2, -.1, .02), (-.62, .2, .02), .09, .02, WOOD))
    p.append(RB((.35, .1, .02), (.05, .32, .02), .09, .02, WOOD))
    return C.join_all("bunk_bed_broken", p)


# ---------------------------------------------------------------- 2 cot

def cot_canvas():
    """Folding canvas cot 1.9 x 0.65 x 0.45: a canvas sheet sagging between two end bars, a scissor pair of legs under each end and
    a pair of straight legs in the middle, a plate at each end and one at the middle."""
    sag = lambda x: .44 - .035 * (1 - (x / .95) ** 2)
    rings = []
    for k in range(9):
        x = -.95 + k * .2375
        z = sag(x)
        rings.append([Vector((x, -.3, z - .008)), Vector((x, .3, z - .008)), Vector((x, .3, z)), Vector((x, -.3, z))])
    import bmesh
    from build_ak import obj, skin
    bm = bmesh.new()
    skin(bm, rings)
    p = [obj("canvas", bm, CANVAS)]
    for s in (-1, 1):
        p.append(RB((s * .95, -.31, .43), (s * .95, .31, .43), .035, .03, STEEL_L, up=(1, 0, 0)))
        xe = s * .84
        for y in (-.28, .28):
            p.append(tube_path("leg_a", [(xe - .12, y, .4), (xe + .1, y, .01)], .014, STEEL_L, 4))
            p.append(tube_path("leg_b", [(xe + .12, y, .4), (xe - .1, y, .01)], .014, STEEL_L, 4))
            p.append(D((xe, y - .02, .2), (xe, y + .02, .2), .012, STEEL_L, 4))
        p.append(B(s * .8 - .04, s * .8 + .04, -.06, .06, .435, .445, STEEL_L))
    for y in (-.28, .28):
        p.append(tube_path("mid", [(0, y, .0), (0, y, .4)], .014, STEEL_L, 4))
    p.append(RB((0, -.3, .395), (0, .3, .395), .03, .02, STEEL_L, up=(1, 0, 0)))
    p.append(B(-.07, .07, -.05, .05, .405, .412, STEEL_L))
    return C.join_all("cot_canvas", p)


# ---------------------------------------------------------------- 4 potbelly stove

def stove_potbelly():
    """Cast-iron pot-belly stove 0.55 x 0.55 x 1.75: a round belly on three splayed legs, a domed lid with a knob, a feed door
    over an ash door with vent bars on the front (+Y), a stovepipe with a joint collar rising from the rear of the top."""
    Z = lambda z: z if z <= .2 else .2 + (z - .2) * 1.3                                  # stretches the belly upwards
    k = 1.1
    prof = [(.15, .2), (.2, .22), (.225, .3), (.235, .42), (.225, .55), (.2, .63), (.19, .65), (.1, .68), (.03, .7)]
    p = [lathe("belly", [(r * k, Z(z)) for r, z in prof], 12, METAL_D)]
    p.append(D((0, 0, Z(.7)), (0, 0, Z(.7) + .03), .03, METAL_D, 6))
    for a in (90, 210, 330):
        r = math.radians(a)
        c, s = math.cos(r), math.sin(r)
        p.append(tube_path("leg", [(c * .14, s * .14, .26), (c * .2, s * .2, .1), (c * .25, s * .25, .0)], .022, METAL_D, 4))
        p.append(B(c * .25 - .035, c * .25 + .035, s * .25 - .035, s * .25 + .035, 0, .02, METAL_D))
    zt = Z(.68)
    p.append(D((0, -.13, zt - .05), (0, -.13, 1.75), .055, METAL_D, 8))
    p.append(D((0, -.13, 1.05), (0, -.13, 1.1), .068, METAL_D, 8))
    p.append(D((0, -.13, 1.7), (0, -.13, 1.75), .068, METAL_D, 8))
    p.append(D((0, -.13, zt - .06), (0, -.13, zt), .08, METAL_D, 8))
    for z0, z1 in ((.5, .7), (.3, .44)):                                                  # feed door, ash door
        p.append(B(-.08, .08, .235, .265, Z(z0), Z(z1), METAL_D, bevel=.006))
    p.append(B(-.05, .05, .265, .272, Z(.5) + .03, Z(.7) - .03, METAL_D))
    p.append(B(-.012, .012, .265, .29, Z(.6) - .05, Z(.6) + .05, METAL_D))
    for j in range(4):
        p.append(B(-.055, .055, .265, .272, Z(.3) + .03 + j * .035, Z(.3) + .045 + j * .035, METAL_D))
    return C.join_all("stove_potbelly", p)


# ---------------------------------------------------------------- 5 coat hook board

def coat_rack_wall():
    """Wall hook board 1.2 x 0.14 x 0.2: a plank carrying six iron double hooks and a narrow shelf on top, hung with the plank at
    1.58 to 1.75 m. Back face on y = -0.07."""
    yw, zc = -.07, 1.665
    p = [B(-.6, .6, yw, yw + .025, 1.58, 1.75, WOOD), B(-.6, .6, yw, yw + .1, 1.75, 1.778, WOOD)]
    for k in range(6):
        x = -.5 + k * .2
        p.append(B(x - .02, x + .02, yw + .025, yw + .033, zc - .045, zc + .045, METAL_D))
        p.append(RB((x, yw + .033, zc), (x, yw + .135, zc), .022, .02, METAL_D))
        p.append(RB((x, yw + .135, zc), (x, yw + .14, zc + .06), .022, .02, METAL_D))
        p.append(RB((x, yw + .135, zc), (x, yw + .14, zc - .045), .022, .02, METAL_D))
    return C.join_all("coat_rack_wall", p)


# ---------------------------------------------------------------- 6 washbasin

def washbasin_trough():
    """Three-tap trough washbasin 1.6 x 0.55 x 1.12 on a galvanised pipe frame: four legs with rails and a low stretcher, a pressed
    trough with a lip, a drain in the middle and a splashback along the back (-Y) carrying three taps, a pipe run to a trap under
    the drain."""
    p = []
    for x in (-.74, .74):
        for y in (-.22, .22):
            p.append(D((x, y, 0), (x, y, .8), .02, STEEL, 6))
    for y in (-.22, .22):
        p.append(RB((-.74, y, .78), (.74, y, .78), .04, .04, STEEL))
        p.append(RB((-.74, y, .3), (.74, y, .3), .03, .03, STEEL))
    for x in (-.74, .74):
        p.append(RB((x, -.22, .78), (x, .22, .78), .04, .04, STEEL))
        p.append(RB((x, -.22, .3), (x, .22, .3), .03, .03, STEEL))
    p += [B(-.8, .8, -.27, .27, .8, .83, STEEL_L), B(-.8, .8, .24, .27, .83, .9, STEEL_L), B(-.84, .84, .24, .29, .88, .9, STEEL_L),
          B(-.8, -.77, -.27, .27, .83, .9, STEEL_L), B(.77, .8, -.27, .27, .83, .9, STEEL_L), B(-.8, .8, -.28, -.25, .83, 1.05, STEEL_L),
          B(-.82, .82, -.28, -.24, 1.03, 1.06, STEEL_L), D((0, 0, .83), (0, 0, .835), .03, BLACK, 8)]
    for x in (-.5, 0, .5):
        p.append(D((x, -.23, 1.06), (x, -.23, 1.13), .016, STEEL, 6))
        p.append(RB((x, -.23, 1.11), (x, -.12, 1.09), .026, .022, STEEL))
        p.append(RB((x - .035, -.23, 1.14), (x + .035, -.23, 1.14), .016, .02, STEEL, up=(0, 1, 0)))
    p.append(D((0, 0, .8), (0, 0, .42), .018, STEEL, 6))
    p.append(D((0, 0, .42), (0, -.18, .42), .018, STEEL, 6))
    p.append(D((-.7, -.18, .42), (.7, -.18, .42), .02, STEEL, 6))
    p.append(D((0, .0, .42), (0, 0, .36), .026, STEEL, 6))
    return C.join_all("washbasin_trough", p)


# ---------------------------------------------------------------- 7 shelf

def shelf_wall():
    """Wall plank shelf 1.0 x 0.22 x 0.3 on two iron L brackets (a wall arm, a shelf arm and a diagonal brace), the plank 4 cm
    thick at 1.4 m. Back face on y = -0.11."""
    p = [solid("plank", (0, 0, 1.42), (1.0, .22, .04), WOOD, jit=.003, seed=3)]
    for x in (-.35, .35):
        p.append(B(x - .014, x + .014, -.11, -.095, 1.12, 1.4, METAL_D))
        p.append(B(x - .014, x + .014, -.11, .07, 1.385, 1.4, METAL_D))
        p.append(RB((x, -.095, 1.2), (x, .065, 1.385), .028, .016, METAL_D))
        for z in (1.2, 1.32):
            p.append(D((x, -.11, z), (x, -.09, z), .01, METAL_D, 5))
    return C.join_all("shelf_wall", p)


# ---------------------------------------------------------------- 8 dustbin

def dustbin():
    """Galvanised dustbin 0.52 x 0.41 x 0.7: a flared corrugated body with three pressed bands, a loop handle on each side and a
    domed lid with a bar handle."""
    f = lambda z: .17 + .04 * z / .6
    prof = [(f(0), 0), (f(.02) + .006, .02)]
    for zc in (.12, .3, .46):
        prof += [(f(zc - .012), zc - .012), (f(zc) + .011, zc), (f(zc + .012), zc + .012)]
    prof += [(f(.6), .6), (f(.6) - .01, .59)]
    p = [lathe("body", prof, 16, STEEL_L)]
    p.append(lathe("lid", [(.205, .595), (.205, .625), (.19, .632), (.16, .655), (.1, .672), (.03, .678)], 16, STEEL_L))
    for x in (-.04, .04):
        p.append(B(x - .01, x + .01, -.01, .01, .676, .705, STEEL_L))
    p.append(B(-.06, .06, -.011, .011, .7, .72, STEEL_L))
    for s in (-1, 1):
        p.append(tube_path("handle", [(s * .205, -.06, .46), (s * .25, -.06, .46), (s * .25, .06, .46), (s * .205, .06, .46)], .011, STEEL_L, 4))
    return C.join_all("dustbin", p)


# ---------------------------------------------------------------- 9 notice board

def notice_board():
    """Cork notice board 0.96 x 0.6 in a dark wooden frame, hung at 1.2 to 1.8 m: six blank sheets of paper at slight angles
    held by round pins in three colours. Back face on y = -depth/2."""
    z0, z1 = 1.2, 1.8
    p = [B(-.48, .48, -.03, -.004, z0 + .04, z1 - .04, WOOD_L)]
    p += [B(-.48, .48, -.03, .005, z1 - .04, z1, WOOD_D), B(-.48, .48, -.03, .005, z0, z0 + .04, WOOD_D),
          B(-.48, -.44, -.03, .005, z0 + .04, z1 - .04, WOOD_D), B(.44, .48, -.03, .005, z0 + .04, z1 - .04, WOOD_D)]
    sheets = ((-.3, 1.62, .2, .26, 6), (-.08, 1.45, .17, .22, -5), (.18, 1.64, .17, .2, 8), (.33, 1.5, .18, .24, -4), (-.35, 1.33, .12, .15, 10), (.05, 1.3, .2, .24, -6))
    pins = (C.RED_L, C.GREEN, BRASS)
    for k, (x, z, w, h, rot) in enumerate(sheets):
        p.append(solid(f"sheet{k}", (x, -.004 + .0015 + .0007 * k, z), (w, .003, h), WHITE_L, rot=(0, rot, 0)))
        p.append(D((x, -.004, z + h * .4), (x, .016, z + h * .4), .008, pins[k % 3], 5))
    return C.join_all("notice_board", p)


# ---------------------------------------------------------------- build

MODELS = {"bunk_bed": bunk_bed, "cot_canvas": cot_canvas, "bunk_bed_broken": bunk_bed_broken, "stove_potbelly": stove_potbelly,
          "coat_rack_wall": coat_rack_wall, "washbasin_trough": washbasin_trough, "shelf_wall": shelf_wall, "dustbin": dustbin,
          "notice_board": notice_board}
MODELS.update(H.MODELS)
KEEP_XY = H.KEEP_XY                                       # carcase pieces keep their x/y origin (open parts overhang)
UV_FIX = H.UV_FIX
HERO = {"bunk_bed": (.9, 1.5, .55), "bunk_bed_broken": (.9, 1.5, .55)}


MIRROR = {"range_kitchen", "range_kitchen_open", "sink_unit", "sink_unit_open"}   # authored the other way round, flipped in x to match the sheet
HANG = {"coat_rack_wall", "shelf_wall", "notice_board"}      # wall pieces keep the height they hang at


def recentre(ob, keep_xy, hang=False):
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    cx, cy = (0, 0) if keep_xy else ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2)
    ob.data.transform(Matrix.Translation((-cx, -cy, 0 if hang else -lo.z)))
    ob.data.update()


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    if short in MIRROR:
        ob.data.transform(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
        ob.data.flip_normals()
    recentre(ob, short in KEEP_XY, short in HANG)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    T.apply(ob, SKIN_OF[short], WORK)
    if short in UV_FIX:
        reuv(ob, UV_FIX[short])
    tris, lo, hi = C.stats()
    hero = HERO.get(short, (.9, 1.3, .75))
    C.finish(out_id, "props/common", hero=hero)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", hero), ("hero2", (-hero[0], -hero[1], hero[2]))):
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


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


C.render = small_render                                    # C.finish renders through this too


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
