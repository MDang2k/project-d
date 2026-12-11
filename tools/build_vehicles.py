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
from build_props_common import (BLACK, BRASS_L, CONCRETE_D, METAL, METAL_D, OLIVE, RED, RED_D,  # noqa: E402
                                RED_L, RUBBER, RUST_D, STEEL, STEEL_D, STEEL_L, TIMBER, WHITE,
                                WHITE_L, WOOD, beam, block, clear, drum, finish, join_all)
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


# ---------------------------------------------------------------- East car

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


# ---------------------------------------------------------------- cargo truck

MODELS = {
    # vehicle_car_sedan_a is built by tools/build_sedan.py (-- 8)
    # vehicle_car_sedan_b is built by tools/build_sedan.py (-- 8 b)
    # vehicle_car_sedan_loaded is built by tools/build_sedan.py (-- 8 loaded)
    # vehicle_car_small_a, _b and _burnt are built by tools/build_small.py (-- 8 a, -- 8 b, -- 8 burnt)
    # vehicle_car_east_a and _burnt are built by tools/build_east.py (-- 8, -- 8 burnt)
    # vehicle_van_box_a is built by tools/build_van.py (-- 8)
    # vehicle_bus_evac_a is built by tools/build_bus.py -- 8
    # vehicle_tractor_a is built by tools/build_tractor.py -- 8
    # vehicle_truck_cargo_a and _b and _wreck are built by tools/build_truck.py (-- 8 a, b, burnt)
}


def main(only):
    for out_id, build in MODELS.items():
        if only and out_id not in only and not any(out_id.startswith("vehicle_" + o) for o in only):
            continue
        build_one(out_id, build)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
