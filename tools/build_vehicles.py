"""Builds the vehicles of the props common set (docs/superpowers/specs/art/props-common-set-design.md, section 3).

Run from the repo root:  blender -b --python tools/build_vehicles.py [-- id ...]
With no ids every vehicle is built. Writes assets/source/vehicles/<id>.blend, assets/models/vehicles/<id>.glb and
preview renders. Rebuilding overwrites hand edits in the .blend files.

Metres, origin at the floor centre, the vehicle faces Blender +Y (Godot -Z), Z up. Vehicles have box collision from
the layout, so no collision meshes are exported. No brand names, badges or real markings: period-like shapes only.

Every vehicle is one connected frame (pillars, belt and roof rails, roof) with a separate transparent pane per window,
an open interior and a visible underbody. Glass is the only non-palette material (alpha blended).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as common  # noqa: E402
from build_props_common import (BLACK, BRASS_L, CANVAS, CONCRETE_D, GREEN, KHAKI, METAL, METAL_D, OLIVE, RED, RED_D,  # noqa: E402
                                RED_L, RUBBER, RUST, RUST_D, STEEL, STEEL_D, STEEL_L, TIMBER, TIMBER_D, WHITE, WHITE_D,
                                WHITE_L, WOOD, beam, block, clear, drum, finish, join_all, tube)
from vehicle_parts import (CHAR, CHAR_D, GLASS, SEAT, boxy, glasshouse, interior, loft, round_ring, seat_row, slab,  # noqa: E402
                           underbody, wheel)

HERO = (1, 1.25, .65)


# ---------------------------------------------------------------- previews (cycles, so the glass shows)

def render(path, direction, bounds):
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .5)
    if "ground-colonly" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -.002))
        ground = bpy.context.active_object
        ground.name = "ground-colonly"
        mat = bpy.data.materials.new("ground")
        mat.diffuse_color = (.34, .37, .41, 1)
        ground.data.materials.append(mat)
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 2.4
        sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(32))
        scene.collection.objects.link(sun)
        scene.world = bpy.data.worlds.new("w")
        scene.world.use_nodes = True
        bg = scene.world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (.62, .68, .75, 1)
        bg.inputs["Strength"].default_value = 1.1
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size * 1.05
    cam.location = centre + d * (size * 2 + 3)
    cam.data.clip_end = size * 6 + 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


common.render = render


def build_one(out_id, build):
    clear()
    build()
    finish(out_id, "vehicles", HERO)
    tris, lo, hi = common.stats()                       # a low three-quarter view for the underbody
    render(os.path.join(common.ROOT, "assets", "source", "vehicles", out_id + "_preview_low.png"), (1, 1.25, .1), (lo, hi))


# ---------------------------------------------------------------- shared car pieces

def car_shell(parts, body, w, belt, floor, hood, trunk, y_door, doors_z=.30):
    """Hood and trunk lofts plus door slabs between them: the cabin in between stays open."""
    parts.append(loft("hood", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in hood], body))
    parts.append(loft("trunk", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in trunk], body))
    y_f, y_r = y_door
    for s in (-1, 1):
        parts.append(block("door", (s * (w - .03), (y_f + y_r) / 2, (doors_z + belt) / 2), (.06, y_f - y_r, belt - doors_z), body))
    parts.append(block("firewall", (0, y_f - .02, (floor + belt) / 2), (2 * w - .1, .05, belt - floor), body))
    parts.append(block("rear_bulkhead", (0, y_r + .02, (floor + belt) / 2), (2 * w - .1, .05, belt - floor), body))


def wheels(parts, ys, x, r, width, arch_x, bare=False, sides=12, arch_r=None, arch_c=BLACK):
    for s in (-1, 1):
        for y in ys:
            parts.append(drum("arch", (s * (arch_x - .015), y, r + .03), (s * (arch_x + .005), y, r + .03), arch_r or r + .03, arch_c, 12))
            parts += wheel("wheel", s * x, y, r, r, width, bare=bare, sides=sides)


# ---------------------------------------------------------------- sedan

def sedan(body, dark, light, burnt=False, loaded=False):
    """Four-door sedan, 4.5 x 1.78 x 1.46 m, period-like (no marque)."""
    w, belt, roof, floor = .89, .95, 1.40, .38
    parts = []
    car_shell(parts, body, w, belt, floor,
              [(2.25, .86, .40, .70), (2.12, w, .34, .78), (1.6, w, .34, .90), (.95, w, .34, belt)],
              [(-1.1, w, .34, .98), (-1.9, w, .34, .95), (-2.15, .88, .34, .85), (-2.25, .85, .38, .78)],
              (.95, -1.1))
    glasshouse(parts, belt, roof, .86, .66, (.9, .33), (-1.1, -.62), [(-.15, -.15)], body, dark if not burnt else CHAR, burnt)
    interior(parts, belt, .86, .9, -1.1, [((-.4, .4), .45), ((-.5, 0, .5), -.7)], floor, burnt)
    underbody(parts, -2.15, 2.1, w, floor, .31, 1.35, -1.35, .8)
    wheels(parts, (1.35, -1.35), .8, .31, .21, w, burnt)
    for s in (-1, 1):
        for y in (.82, -.15, -1.0):                       # door seams
            parts.append(block("seam", (s * .897, y, .62), (.012, .014, .52), BLACK))
        for y in (.3, -.5):                                # handles
            parts.append(block("handle", (s * .9, y, .86), (.014, .13, .03), STEEL_L))
        parts.append(block("mirror", (s * .96, .78, 1.0), (.1, .06, .08), dark))
        parts.append(block("headlight", (s * .6, 2.255, .6), (.24, .05, .15), WHITE_L))
        parts.append(block("taillight", (s * .62, -2.255, .62), (.22, .04, .1), RED))
        parts.append(block("indicator", (s * .74, 2.25, .5), (.1, .05, .06), BRASS_L))
    if not burnt:
        for x in (-.35, .15):                               # wipers on the glass
            parts.append(beam("wiper", (x, .86, 1.0), (x + .3, .62, 1.2), .025, .015, BLACK, up=(0, 1, 0)))
    parts.append(block("fuel_cap", (.9, -1.3, .9), (.02, .1, .1), STEEL_L))
    parts.append(block("grille", (0, 2.26, .55), (.8, .04, .17), BLACK))
    parts.append(block("bumper_front", (0, 2.3, .42), (1.82, .12, .1), STEEL))
    parts.append(block("bumper_rear", (0, -2.3, .42), (1.82, .12, .1), STEEL))
    parts.append(block("plate_front", (0, 2.34, .42), (.5, .02, .11), WHITE))
    parts.append(block("plate_rear", (0, -2.34, .55), (.5, .02, .11), WHITE))
    if loaded:
        parts += luggage(roof + .06)
    return join_all("sedan", parts)


def luggage(top):
    """A mattress and cases tied on the roof."""
    parts = [block("mattress", (0, -.1, top + .13), (1.35, 1.85, .22), WHITE_D),
             block("mattress_stripe", (0, -.1, top + .245), (1.1, 1.6, .02), WHITE),
             block("case_a", (-.35, .0, top + .42), (.7, .45, .3), TIMBER),
             block("case_b", (.3, -.4, top + .4), (.6, .4, .26), TIMBER_D),
             block("bundle", (.2, .35, top + .4), (.5, .4, .28), CANVAS)]
    for y in (.65, -.15, -.85):                              # ropes over the load and down the sides
        parts.append(block("rope_top", (0, y, top + .27), (1.4, .04, .03), WOOD))
        for s in (-1, 1):
            parts.append(block("rope_side", (s * .7, y, top + .15), (.03, .04, .3), WOOD))
    return parts


# ---------------------------------------------------------------- small car

def car_small(body, dark, light, burnt=False):
    """Small rounded two-door car, 4.0 x 1.55 x 1.5 m, period-like (no marque)."""
    w, belt, roof, floor = .8, .86, 1.40, .36
    parts = []
    parts.append(loft("hood", [(y, round_ring(ww, zb, zt)) for y, ww, zb, zt in
                               [(2.02, .52, .40, .62), (1.85, .68, .36, .74), (1.5, .84, .34, .80), (1.0, .79, .34, .84), (.75, .78, .34, belt)]], body))
    parts.append(loft("trunk", [(y, round_ring(ww, zb, zt)) for y, ww, zb, zt in
                                [(-1.15, .79, .34, belt), (-1.3, .83, .34, .84), (-1.7, .72, .34, .78), (-1.95, .56, .38, .66)]], body))
    for s in (-1, 1):
        parts.append(block("door", (s * (w - .03), -.2, (.30 + belt) / 2), (.06, 1.9, belt - .30), body))
    parts.append(block("firewall", (0, .73, (floor + belt) / 2), (2 * w - .1, .05, belt - floor), body))
    parts.append(block("rear_bulkhead", (0, -1.13, (floor + belt) / 2), (2 * w - .1, .05, belt - floor), body))
    glasshouse(parts, belt, roof, .76, .52, (.75, .2), (-1.15, -.7), [(-.55, -.45)], body if not burnt else CHAR,
               dark if not burnt else CHAR, burnt)
    interior(parts, belt, .76, .75, -1.15, [((-.3, .3), .2), ((-.3, .3), -.65)], floor, burnt, wheel_x=-.3)
    underbody(parts, -1.95, 2.0, w, floor, .3, 1.3, -1.25, .74)
    wheels(parts, (1.3, -1.25), .74, .3, .2, .83, burnt, arch_r=.33)
    for s in (-1, 1):
        for y in (.3, -.7):
            parts.append(block("seam", (s * .83, y, .62), (.012, .014, .5), BLACK))
        parts.append(block("handle", (s * .83, .2, .8), (.014, .12, .03), STEEL_L))
        parts.append(drum("headlight", (s * .5, 1.78, .66), (s * .5, 1.88, .66), .1, WHITE_L, 8))
        parts.append(block("taillight", (s * .45, -1.95, .62), (.16, .06, .1), RED))
        parts.append(block("running_board", (s * .86, .0, .26), (.12, 1.7, .04), METAL_D))
    parts.append(block("bumper_front", (0, 2.0, .38), (1.4, .1, .09), STEEL))
    parts.append(block("bumper_rear", (0, -1.98, .38), (1.4, .1, .09), STEEL))
    parts.append(block("plate_rear", (0, -1.99, .56), (.42, .02, .1), WHITE))
    if not burnt:
        for x in (-.28, .12):
            parts.append(beam("wiper", (x, .68, .92), (x + .28, .5, 1.12), .025, .015, BLACK, up=(0, 1, 0)))
    parts.append(block("hood_ridge", (0, 1.45, .83), (.08, 1.2, .03), dark))
    return join_all("car_small", parts)


# ---------------------------------------------------------------- East car

def car_east(body, dark, burnt=False):
    """Small boxy estate car from the east, 3.55 x 1.5 x 1.4 m, period-like (no marque)."""
    w, belt, roof, floor = .75, .90, 1.33, .35
    parts = []
    car_shell(parts, body, w, belt, floor,
              [(1.78, .70, .42, .72), (1.7, .73, .36, .80), (1.3, w, .34, .86), (.75, w, .34, belt)],
              [(-1.62, .73, .34, belt), (-1.78, .70, .40, .82)], (.75, -1.62))
    glasshouse(parts, belt, roof, .71, .57, (.7, .35), (-1.62, -1.35), [(-.45, -.45), (-1.15, -1.05)], body,
               dark if not burnt else CHAR, burnt)
    interior(parts, belt, .71, .7, -1.62, [((-.28, .28), .2), ((-.28, .28), -.7)], floor, burnt, wheel_x=-.28)
    underbody(parts, -1.78, 1.8, w, floor, .26, 1.1, -1.1, .68)
    wheels(parts, (1.1, -1.1), .68, .26, .17, w, burnt, arch_r=.3)
    for s in (-1, 1):
        for y in (.65, -.45, -1.2):
            parts.append(block("seam", (s * .757, y, .62), (.012, .014, .52), BLACK))
        parts.append(block("handle", (s * .76, .25, .84), (.014, .12, .03), STEEL_L))
        parts.append(drum("headlight", (s * .45, 1.8, .62), (s * .45, 1.87, .62), .09, WHITE_L, 8))
        parts.append(block("taillight", (s * .52, -1.8, .66), (.14, .04, .1), RED))
    parts.append(block("bumper_front", (0, 1.84, .4), (1.4, .08, .07), STEEL))
    parts.append(block("bumper_rear", (0, -1.84, .4), (1.4, .08, .07), STEEL))
    parts.append(block("plate_rear", (0, -1.83, .58), (.4, .02, .1), WHITE))
    parts.append(block("grille", (0, 1.8, .55), (.5, .03, .12), BLACK))
    if not burnt:
        for x in (-.35, .15):
            parts.append(beam("wiper", (x, .66, .96), (x + .26, .5, 1.16), .025, .015, BLACK, up=(0, 1, 0)))
    return join_all("car_east", parts)


# ---------------------------------------------------------------- box van

def van_box(body, dark, burnt=False):
    """Box van, 4.6 x 1.9 x 2.0 m, cab over the engine, period-like (no marque)."""
    w, belt, roof, floor = .95, 1.0, 1.9, .4
    parts = [loft("nose", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in [(2.3, .88, .40, belt), (2.2, w, .34, belt), (2.0, w, .34, belt)]], body),
             loft("box", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in [(.95, w, .34, 2.0), (-2.2, w, .34, 2.0), (-2.3, .93, .38, 1.95)]], body)]
    for s in (-1, 1):
        parts.append(block("door", (s * (w - .03), 1.5, (.32 + belt) / 2), (.06, 1.1, belt - .32), body))
    parts.append(block("cab_floor", (0, 1.5, floor), (2 * w - .1, 1.3, .06), METAL_D))
    glasshouse(parts, belt, roof, .93, .9, (2.28, 2.1), (.95, .95), [], body, dark if not burnt else CHAR, burnt, t=.08,
               rear_glass=False)
    interior(parts, belt, .93, 2.28, .95, [((-.4, .4), 1.55)], floor, burnt, shelf=False)
    underbody(parts, -2.3, 2.3, w, floor, .33, 1.45, -1.4, .86)
    wheels(parts, (1.45, -1.4), .86, .33, .22, w, burnt, arch_r=.36)
    if not burnt:
        for x in (-.4, .4):                                 # rear door windows
            parts.append(slab("rear_window", [(x - .3, -2.318, 1.35), (x + .3, -2.318, 1.35), (x + .3, -2.318, 1.8), (x - .3, -2.318, 1.8)]))
    for s in (-1, 1):
        parts.append(block("seam_door", (s * (w + .004), .95, 1.35), (.012, .014, 1.2), BLACK))
        parts.append(block("seam_slide", (s * (w + .004), -.3, 1.0), (.012, .014, 1.3), BLACK))
        parts.append(block("handle", (s * (w + .01), .6, 1.0), (.014, .12, .03), STEEL_L))
        parts.append(block("handle", (s * (w + .01), -.1, 1.0), (.014, .2, .03), STEEL_L))
        parts.append(block("mirror", (s * 1.06, 2.0, 1.5), (.08, .05, .3), dark))
        parts.append(drum("headlight", (s * .6, 2.3, .78), (s * .6, 2.37, .78), .1, WHITE_L, 8))
        parts.append(block("taillight", (s * .75, -2.32, .8), (.12, .04, .3), RED))
        parts.append(block("roof_rib", (s * .45, 0, 2.02), (.14, 4.0, .04), dark))
    parts.append(block("grille", (0, 2.32, .55), (.8, .04, .22), BLACK))
    parts.append(block("bumper_front", (0, 2.36, .42), (1.9, .1, .09), STEEL))
    parts.append(block("bumper_rear", (0, -2.36, .42), (1.9, .1, .09), STEEL))
    parts.append(block("rear_seam", (0, -2.31, 1.1), (.014, .012, 1.0), BLACK))
    return join_all("van_box", parts)


# ---------------------------------------------------------------- evacuation bus

def bus_evac(body, stripe):
    """Abandoned evacuation bus, 9 x 2.5 x 3.0 m, glass door at the front right, period-like (no marque)."""
    w, belt, roof, floor = 1.25, 1.5, 2.5, .62
    parts = []
    ys = [4.4, 3.5, 2.5, 1.5, .5, -.5, -1.5, -2.5, -3.5, -4.4]
    # lower body: side panels (the right one stops short of the door), end panels
    parts.append(block("side_left", (-(w - .03), -.05, (.45 + belt) / 2), (.06, 8.9, belt - .45), body))
    parts.append(block("side_right", (w - .03, -.45, (.45 + belt) / 2), (.06, 8.1, belt - .45), body))
    parts.append(loft("front_panel", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in [(4.55, 1.12, .5, belt), (4.4, 1.24, .42, belt), (4.2, 1.24, .42, belt)]], body))
    parts.append(loft("rear_panel", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in [(-4.2, 1.24, .42, belt), (-4.4, 1.24, .45, belt), (-4.55, 1.14, .5, belt)]], body))
    parts.append(block("bus_floor", (0, 0, floor), (2 * w - .1, 8.6, .08), METAL_D))
    glasshouse(parts, belt, roof, 1.22, 1.22, (4.4, 4.4), (-4.4, -4.4), [(y, y) for y in ys[1:-1]], body, body, False, t=.1,
               gap=.05, roof_slab=False)
    half = lambda k: [(1.25 * k, roof - .05), (1.25 * k, roof + .3), (1.0 * k, roof + .45), (.5 * k, roof + .52)]
    parts.append(loft("roof", [(4.55, half(.9)), (4.4, half(1)), (-4.4, half(1)), (-4.55, half(.9))], body))
    parts.append(slab("door_glass", [(w - .005, 4.35, .85), (w - .005, 3.55, .85), (w - .005, 3.55, belt), (w - .005, 4.35, belt)]))
    parts.append(block("door_frame", (w, 3.52, belt / 2 + .35), (.07, .1, belt - .7), METAL_D))
    interior(parts, belt, 1.22, 4.4, -4.4, [((-.62,), 3.7), ((-.8, -.27, .27, .8), -3.9)], floor, shelf=False, wheel_x=-.62)
    for y in ys[1:-1]:
        if abs(y) < 4:
            parts += seat_row((-.62, .62), y - .22, floor + .04)
    underbody(parts, -4.4, 4.4, 1.2, floor - .04, .5, 2.9, -2.4, 1.1)
    for s in (-1, 1):
        parts.append(block("stripe", (s * (w + .004), -.05, 1.3), (.012, 8.3, .13), stripe))
        parts.append(block("sill", (s * (w + .006), -.05, .5), (.012, 8.2, .02), BLACK))
        parts.append(beam("mirror_arm", (s * 1.2, 4.3, 2.2), (s * 1.55, 4.3, 2.3), .05, .04, METAL_D, up=(0, 1, 0)))
        parts.append(block("mirror", (s * 1.58, 4.3, 2.3), (.06, .1, .45), METAL_D))
        parts.append(drum("headlight", (s * .8, 4.5, .85), (s * .8, 4.58, .85), .12, WHITE_L, 8))
        parts.append(block("taillight", (s * .9, -4.56, .9), (.2, .05, .16), RED))
        for y in (2.9, -2.4):
            parts.append(drum("arch", (s * (w - .02), y, .53), (s * (w + .005), y, .53), .53, BLACK, 12))
            parts += wheel("wheel", s * 1.1, y, .5, .5, .3, sides=14, rim_r=.3)
    parts.append(block("destination", (0, 4.52, 2.72), (1.5, .05, .22), WHITE_L))
    parts.append(block("bumper_front", (0, 4.62, .5), (2.5, .14, .14), METAL_D))
    parts.append(block("bumper_rear", (0, -4.62, .5), (2.5, .14, .14), METAL_D))
    parts.append(block("roof_hatch", (0, -.5, roof + .52), (.9, .9, .05), WHITE_D))
    parts.append(block("grille", (0, 4.58, .75), (1.2, .05, .3), BLACK))
    return join_all("bus_evac", parts)


# ---------------------------------------------------------------- cargo truck

def truck_cargo(body, dark, canvas, canvas_d, burnt=False, wreck=False):
    """Medium cargo truck with a canvas back, 7.1 x 2.4 x 3.1 m, period-like (no marque). wreck: burnt out, bows only."""
    w, belt, roof, floor = 1.1, 1.78, 2.6, 1.02
    parts = []
    # chassis rails, cross bars, axles, springs, driveshaft
    for s in (-1, 1):
        parts.append(block("rail", (s * .6, -.05, .88), (.14, 7.0, .2), METAL_D))
    for y in (3.2, 1.8, .3, -1.9, -3.3):
        parts.append(block("cross", (0, y, .86), (1.3, .12, .12), METAL_D))
    for y in (2.5, -1.2, -2.6):
        parts.append(drum("axle", (-.98, y, .55), (.98, y, .55), .06, METAL_D, 6))
        for s in (-1, 1):
            parts.append(block("spring", (s * .78, y, .72), (.08, 1.1, .05), STEEL_D))
    for y in (-1.2, -2.6):
        parts.append(block("diff", (0, y, .55), (.44, .4, .38), STEEL_D))
    parts.append(drum("driveshaft", (0, -1.2, .62), (0, 2.0, .75), .045, METAL, 6))
    parts.append(block("engine_sump", (0, 2.9, .8), (.7, .8, .26), STEEL_D))
    # hood, cab shell: the cab stays open inside
    hood = [(3.5, .98, 1.02, 1.5), (3.4, 1.02, .95, 1.72), (2.0, w, .95, belt)]
    parts.append(loft("hood", [(y, boxy(ww, zb, zt)) for y, ww, zb, zt in hood], body))
    for s in (-1, 1):
        parts.append(block("door", (s * (w - .03), 1.27, (.95 + belt) / 2), (.06, 1.45, belt - .95), body))
    parts.append(block("cab_floor", (0, 1.27, floor - .03), (2 * w - .1, 1.45, .06), METAL_D))
    parts.append(block("cab_back_low", (0, .55, (floor + belt) / 2), (2 * w - .1, .06, belt - floor), body))
    glasshouse(parts, belt, roof, 1.04, .96, (1.95, 1.55), (.55, .55), [], body, dark if not burnt else CHAR, burnt, t=.1,
               rear_glass=False)
    for s in (-1, 1):                                       # cab back wall above the belt: two strips and a window
        parts.append(block("cab_back_strip", (s * .78, .55, (belt + roof) / 2), (.4, .06, roof - belt), body if not burnt else CHAR))
    if not burnt:
        parts.append(slab("rear_window", [(-.55, .55, 1.95), (.55, .55, 1.95), (.55, .55, 2.5), (-.55, .55, 2.5)]))
    interior(parts, belt, 1.04, 1.95, .55, [((-.3, .3), 1.2)], floor, burnt, wheel_x=-.4, shelf=False)
    for s in (-1, 1):
        parts.append(block("seam", (s * 1.108, 1.3, 1.35), (.012, .016, .8), BLACK))
        parts.append(block("handle", (s * 1.115, 1.0, 1.55), (.016, .16, .04), STEEL_L))
        parts.append(block("step", (s * 1.12, 1.25, .62), (.22, .6, .05), METAL_D))
        parts.append(beam("mirror_arm", (s * 1.1, 1.75, 2.0), (s * 1.42, 1.75, 2.15), .05, .04, METAL_D, up=(0, 1, 0)))
        parts.append(block("mirror", (s * 1.45, 1.75, 2.1), (.06, .1, .4), dark))
        parts.append(block("fender", (s * 1.12, 2.5, 1.14), (.46, 1.1, .08), body))
        parts.append(drum("headlight", (s * .72, 3.5, 1.28), (s * .72, 3.58, 1.28), .11, WHITE_L, 8))
        parts.append(block("blinker", (s * .98, 3.48, 1.05), (.12, .06, .08), BRASS_L))
        parts.append(block("taillight", (s * .95, -3.52, 1.0), (.2, .05, .14), RED))
        for y in (2.5, -1.2, -2.6):
            parts.append(drum("arch", (s * 1.08, y, .55), (s * 1.1, y, .55), .55, BLACK, 12))
            parts += wheel("wheel", s * .98, y, .55, .55, .32, bare=wreck and (y == -2.6 and s == 1 or y == 2.5 and s == -1),
                           sides=14, rim_r=.3)
    parts.append(block("grille", (0, 3.52, 1.28), (1.0, .06, .5), BLACK))
    for x in (-.3, 0, .3):
        parts.append(block("grille_bar", (x, 3.56, 1.28), (.04, .03, .46), STEEL))
    parts.append(block("bumper", (0, 3.62, .82), (2.3, .16, .16), METAL_D))
    parts.append(drum("tow_hook", (.0, 3.7, .8), (.0, 3.55, .8), .035, STEEL, 6))
    parts.append(drum("exhaust", (.95, 1.2, .95), (.95, 1.2, 2.5), .05, METAL_D, 6))
    parts.append(drum("fuel_tank", (-.75, -.3, .85), (-.75, .7, .85), .3, METAL, 10))
    # bed: floor, boards, tailgate
    parts.append(block("floor", (0, -1.55, 1.12), (2.3, 3.9, .1), TIMBER))
    for s in (-1, 1):
        parts.append(block("side_board", (s * 1.12, -1.55, 1.4), (.06, 3.9, .5), WOOD))
    parts.append(block("front_board", (0, .38, 1.4), (2.3, .06, .5), WOOD))
    parts.append(block("tailgate", (0, -3.5, 1.36), (2.3, .06, .42), WOOD))
    for y in (-.4, -1.55, -2.7):
        parts.append(block("bed_support", (0, y, .98), (2.0, .1, .1), METAL_D))
    # canvas over the bed: bows, and the tarp unless wrecked
    arch = lambda k, lift=0.0: [(1.06 * k, 1.4), (1.1 * k, 2.2 + lift), (.9 * k, 2.85 + lift), (.5 * k, 3.1 + lift), (.2 * k, 3.12 + lift)]
    bows = (.25, -.85, -1.95, -3.05)
    if not wreck:
        parts.append(loft("canvas", [(.3, arch(.98)), (-3.4, arch(.98))], canvas))
        for y in bows:
            parts.append(loft("bow", [(y + .04, arch(1.0, .015)), (y - .04, arch(1.0, .015))], canvas_d))
    else:
        for y in bows:                                       # burnt-out bows: arch frames, no tarp
            pts = [(-x, z) for x, z in reversed(arch(1.0))] + [(x, z) for x, z in arch(1.0)]
            for (xa, za), (xb, zb) in zip(pts, pts[1:]):
                parts.append(beam("bow", (xa, y, za), (xb, y, zb), .06, .05, CHAR_D, up=(0, 1, 0)))
        for s in (-1, 1):
            parts.append(beam("bow_rail", (s * 1.1, .3, 2.2), (s * 1.1, -3.4, 2.2), .05, .05, CHAR_D, up=(1, 0, 0)))
    return join_all("truck_cargo", parts)


# ---------------------------------------------------------------- tractor

def tractor(body, wheel_c):
    """Old single-cylinder farm tractor, 3.0 x 1.6 x 2.1 m: big rear wheels, horizontal engine, flywheel, exhaust."""
    parts = []
    for s in (-1, 1):
        parts += wheel("rear", s * .75, -.7, .75, .75, .32, sides=14, rim_r=.45, rim=wheel_c)
        parts += wheel("front", s * .5, 1.05, .38, .38, .14, sides=12, rim_r=.22, rim=wheel_c)
        parts.append(block("fender", (s * .75, -.7, 1.58), (.4, 1.5, .06), body))
        parts.append(beam("fender_stay", (s * .5, -.7, .85), (s * .72, -.7, 1.56), .06, .05, METAL_D, up=(0, 1, 0)))
        parts.append(beam("fender_stay_b", (s * .5, -.35, .85), (s * .72, -.35, 1.56), .06, .05, METAL_D, up=(0, 1, 0)))
    parts.append(drum("engine", (0, .1, .95), (0, 1.55, .95), .32, body, 10))
    parts.append(block("block", (0, -.3, .92), (.6, 1.3, .6), STEEL_D))
    parts.append(block("gearbox", (0, -1.0, .9), (.55, .8, .55), METAL_D))
    parts.append(drum("front_axle", (-.55, 1.05, .5), (.55, 1.05, .5), .05, METAL_D, 6))
    parts.append(block("front_pivot", (0, 1.05, .66), (.22, .3, .34), METAL_D))
    parts.append(drum("rear_axle", (-.75, -.7, .75), (.75, -.7, .75), .07, METAL_D, 6))
    parts.append(drum("flywheel", (.28, .0, 1.1), (.5, .0, 1.1), .4, STEEL_D, 12))
    parts.append(drum("fuel_tank", (0, .4, 1.38), (0, 1.0, 1.38), .2, wheel_c, 8))
    parts.append(drum("exhaust", (-.1, 1.5, 1.2), (-.1, 1.5, 2.1), .045, METAL_D, 6))
    parts.append(drum("exhaust_cap", (-.1, 1.5, 2.08), (-.1, 1.5, 2.14), .08, METAL_D, 6))
    parts.append(block("radiator", (0, 1.62, .95), (.5, .06, .5), STEEL))
    parts.append(drum("headlight", (0, 1.65, 1.4), (0, 1.72, 1.4), .09, WHITE_L, 8))
    parts.append(block("seat", (0, -.95, 1.72), (.42, .36, .08), TIMBER))
    parts.append(beam("seat_post", (0, -.95, 1.15), (0, -.95, 1.72), .06, .06, METAL_D, up=(1, 0, 0)))
    parts.append(beam("column", (0, .15, 1.1), (0, -.5, 1.75), .05, .05, METAL_D, up=(1, 0, 0)))
    parts.append(tube("steering", -.55, -.52, .22, .19, 1.8, METAL_D, 8))
    parts.append(block("drawbar", (0, -1.7, .7), (.1, .7, .08), METAL_D))
    parts.append(block("footplate", (.0, -.6, .62), (1.0, .5, .04), METAL_D))
    return join_all("tractor", parts)


MODELS = {
    # vehicle_car_sedan_a is built by tools/build_sedan.py (-- 8)
    "vehicle_car_sedan_b": lambda: sedan(KHAKI, (2, 1), (2, 2)),
    "vehicle_car_sedan_burnt": lambda: sedan(RUST_D, CHAR, CHAR, burnt=True),
    "vehicle_car_sedan_loaded": lambda: sedan(CANVAS, (13, 1), (13, 2), loaded=True),
    "vehicle_car_small_a": lambda: car_small(OLIVE, (0, 1), (0, 2)),
    "vehicle_car_small_b": lambda: car_small(RED, RED_D, RED_L),
    "vehicle_car_small_burnt": lambda: car_small(RUST_D, CHAR, CHAR, burnt=True),
    "vehicle_car_east_a": lambda: car_east(WHITE_D, (10, 1)),
    "vehicle_car_east_burnt": lambda: car_east(RUST_D, CHAR, burnt=True),
    "vehicle_van_box_a": lambda: van_box(KHAKI, METAL_D),
    "vehicle_bus_evac_a": lambda: bus_evac(WHITE_D, RED_D),
    "vehicle_tractor_a": lambda: tractor(GREEN, RUST),
    "vehicle_truck_cargo_a": lambda: truck_cargo(OLIVE, (0, 1), CANVAS, (13, 1)),
    "vehicle_truck_cargo_wreck": lambda: truck_cargo(RUST_D, CHAR, CHAR, CHAR_D, burnt=True, wreck=True),
}


def main(only):
    for out_id, build in MODELS.items():
        if only and out_id not in only and not any(out_id.startswith("vehicle_" + o) for o in only):
            continue
        build_one(out_id, build)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
