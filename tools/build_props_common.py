"""Builds the common prop set (docs/superpowers/specs/art/props-common-set-design.md).

Run from the repo root:  blender -b --python tools/build_props_common.py [-- id ...]
With no ids every model is built. Writes assets/source/<category>/<id>.blend, assets/models/<category>/<id>.glb and a
preview render <id>_preview.png next to the .blend. Rebuilding overwrites hand edits in the .blend files.

Props are modelled in metres, origin at the floor centre, +Y forward, Z up. Boxes named "...-colonly" are collision
(Godot turns them into a StaticBody3D and drops the mesh); they are hidden in the preview.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from build_ak import ROOT, empty, obj, skin  # noqa: E402

# palette cells (column, row): row 0 base, 1 dark, 2 light
OLIVE, FIELD, KHAKI, GREEN = (0, 0), (1, 0), (2, 0), (3, 0)
WOOD, WOOD_D, WOOD_L = (4, 0), (4, 1), (4, 2)
METAL, METAL_D = (5, 0), (5, 1)
STEEL, STEEL_D, STEEL_L = (6, 0), (6, 1), (6, 2)
TIMBER, TIMBER_D, TIMBER_L = (7, 0), (7, 1), (7, 2)
CONCRETE, CONCRETE_D, CONCRETE_L = (8, 0), (8, 1), (8, 2)
RUST, RUST_D = (9, 0), (9, 1)
WHITE, WHITE_D, WHITE_L = (10, 0), (10, 1), (10, 2)
RUBBER = (11, 0)
RED, RED_D, RED_L = (12, 0), (12, 1), (12, 2)
CANVAS = (13, 0)
BRASS_L = (0, 5)
BLACK = (15, 0)


# ---------------------------------------------------------------- shapes

def beam(name, a, b, w, t, color, up=(0, 0, 1), bevel=0.0):
    """A bar from point a to point b with a w x t cross-section (w along up x axis)."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(Vector(up))
    if side.length < 1e-4:
        side = axis.cross(Vector((0, 1, 0)))
    side.normalize()
    deep = axis.cross(side).normalized()
    ring = lambda p: [p + side * sx * w / 2 + deep * sy * t / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm = bmesh.new()
    skin(bm, [ring(a), ring(b)])
    return obj(name, bm, color, bevel=bevel)


def block(name, center, size, color, bevel=0.0):
    """An axis-aligned box given by its centre and (x, y, z) size."""
    c = Vector(center)
    h = Vector(size) / 2
    bm = bmesh.new()
    skin(bm, [[c + Vector((sx * h.x, sy * h.y, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
              for z in (-h.z, h.z)])
    return obj(name, bm, color, bevel=bevel)


def block_col(name, center, size):
    """A collision box (Godot: StaticBody3D from the node name)."""
    return block(name + "-colonly", center, size, BLACK)


def drum(name, a, b, r, color, sides=8):
    """A cylinder between two points."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    bm = bmesh.new()
    skin(bm, [[p + (u * math.cos(t) + v * math.sin(t)) * r
               for t in (2 * math.pi * (i + .5) / sides for i in range(sides))] for p in (a, b)])
    return obj(name, bm, color)


def cone(name, base, height, r, color, sides=6, tilt=(0, 0)):
    c = Vector(base)
    bm = bmesh.new()
    ring = [bm.verts.new(c + Vector((math.cos(t) * r, math.sin(t) * r, 0)))
            for t in (2 * math.pi * i / sides for i in range(sides))]
    tip = bm.verts.new(c + Vector((tilt[0], tilt[1], height)))
    for i in range(sides):
        bm.faces.new((ring[i], ring[(i + 1) % sides], tip))
    bm.faces.new(list(reversed(ring)))
    return obj(name, bm, color)


def stone(name, center, size, color, seed, sides=5):
    """A chunky stone: a frustum with every corner nudged."""
    rnd = random.Random(seed)
    c = Vector(center)
    bm = bmesh.new()
    rings = []
    for z, k in ((0.0, 1.0), (size * .6, 0.7)):
        rings.append([c + Vector((math.cos(t) * size * .95 * k * rnd.uniform(.85, 1.1),
                                  math.sin(t) * size * .95 * k * rnd.uniform(.85, 1.1), z - size * .3))
                      for t in (2 * math.pi * (i + rnd.uniform(-.12, .12)) / sides for i in range(sides))])
    skin(bm, rings)
    return obj(name, bm, color)


def tube(name, y0, y1, r_out, r_in, z, color, sides=16, inner=True):
    """A hollow round tube along Y (outer wall, inner wall and both end rings)."""
    bm = bmesh.new()
    ang = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    ring = lambda y, r: [bm.verts.new(Vector((math.cos(t) * r, y, z + math.sin(t) * r))) for t in ang]
    o0, o1, i0, i1 = ring(y0, r_out), ring(y1, r_out), ring(y0, r_in), ring(y1, r_in)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((o0[i], o0[j], o1[j], o1[i]))   # outer wall
        if inner:
            bm.faces.new((i1[i], i1[j], i0[j], i0[i]))   # inner wall, facing in
        bm.faces.new((o0[j], o0[i], i0[i], i0[j]))   # end ring at y0
        bm.faces.new((o1[i], o1[j], i1[j], i1[i]))   # end ring at y1
    return obj(name, bm, color)


# ---------------------------------------------------------------- the models

def hunting_stand():
    """Raised wooden hunting stand (Hochsitz): four leaning legs, a 4 m deck, rails, a leaning ladder at the back."""
    base, top, deck_z = 0.85, 0.70, 4.0
    parts = []
    corners = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    for i, (sx, sy) in enumerate(corners):
        parts.append(beam(f"leg{i}", (sx * base, sy * base, 0), (sx * top, sy * top, deck_z - .04), .12, .12, TIMBER, up=(0, 1, 0)))
    # ties and a diagonal on every side
    for side_i, (ax, ay) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        def at(t, s):
            r = base + (top - base) * t / deck_z
            return (ax * r if ax else s * r, ay * r if ay else s * r, t)
        for k, z in enumerate((1.4, 2.8)):
            parts.append(beam(f"tie{side_i}_{k}", at(z, -1), at(z, 1), .08, .06, TIMBER_D, up=(0, 0, 1)))
        parts.append(beam(f"brace{side_i}", at(.5, -1), at(3.4, 1), .07, .05, TIMBER_D, up=(0, 0, 1)))
    # deck, seat
    parts.append(block("deck", (0, 0, deck_z - .04), (1.56, 1.56, .08), TIMBER_L))
    parts.append(block("seat", (.5, .25, deck_z + .45), (.36, 1.0, .06), TIMBER_L))
    # rails 0.9 m: corner posts and two rails per side, a gap at the back for the hatch
    r = top
    for i, (sx, sy) in enumerate(corners):
        parts.append(block(f"post{i}", (sx * r, sy * r, deck_z + .45), (.08, .08, .9), TIMBER))
    parts.append(block("rail_front_top", (0, r, deck_z + .88), (2 * r, .16, .05), TIMBER_L))  # wide, restable
    for z in (.45, .88):
        for x in (-1, 1):
            parts.append(block(f"rail_x{x}_{int(z * 100)}", (x * r, 0, deck_z + z), (.06, 2 * r, .05), TIMBER_L))
    parts.append(block("rail_front_mid", (0, r, deck_z + .45), (2 * r, .06, .05), TIMBER_L))
    for x in (-1, 1):
        for z in (.45, .88):
            parts.append(block(f"rail_back_{x}_{int(z * 100)}", (x * (r + .34) / 2 + x * .0, -r, deck_z + z), (r - .34, .06, .05), TIMBER_L))
        parts.append(block(f"hatch_post{x}", (x * .34, -r, deck_z + .45), (.07, .07, .9), TIMBER))
    # ladder, leaning from the foot to the deck edge, with grab rails above the deck
    foot, head = (-1.15, 0.0), (-.82, deck_z)
    for x in (-.28, .28):
        parts.append(beam(f"ladder_rail{x}", (x, foot[0], 0), (x, foot[0] + (head[0] - foot[0]) * (deck_z + .75) / deck_z, deck_z + .75), .07, .045, TIMBER, up=(1, 0, 0)))
    for k in range(13):
        t = (k + .6) / 13.4
        parts.append(block(f"rung{k}", (0, foot[0] + (head[0] - foot[0]) * t, deck_z * t), (.56, .04, .04), TIMBER_L))
    stand = join_all("hunting_stand", parts)
    # collision: legs, deck, rails (low cover), the ladder slab
    cols = []
    for i, (sx, sy) in enumerate(corners):
        cols.append(beam(f"leg{i}-colonly", (sx * base, sy * base, 0), (sx * top, sy * top, deck_z - .04), .12, .12, BLACK, up=(0, 1, 0)))
    cols.append(block_col("deck", (0, 0, deck_z - .04), (1.56, 1.56, .08)))
    cols.append(block_col("rail_front", (0, r, deck_z + .45), (2 * r, .06, .9)))
    cols.append(block_col("rail_left", (-r, 0, deck_z + .45), (.06, 2 * r, .9)))
    cols.append(block_col("rail_right", (r, 0, deck_z + .45), (.06, 2 * r, .9)))
    for x in (-1, 1):
        cols.append(block_col(f"rail_back{x}", (x * (r + .34) / 2, -r, deck_z + .45), (r - .34, .06, .9)))
    cols.append(beam("ladder-colonly", (0, foot[0], 0), (0, head[0], deck_z), .06, .56, BLACK, up=(1, 0, 0)))
    empty("LadderBottom", (0, foot[0], 0))
    empty("LadderTop", (0, -.5, deck_z))
    return stand


def pipe_crawl():
    """One concrete drainage pipe, 4 m long, 1 m bore: prone only. The socket end is at the back."""
    r_out, r_in, z, sides = .65, .5, .68, 16
    parts = [tube("pipe", -2.0, 2.0, r_out, r_in, z, CONCRETE, sides),
             tube("socket", -2.0, -1.65, r_out + .03, r_out - .005, z, CONCRETE_L, sides, inner=False)]
    join_all("pipe_crawl", parts)
    # collision: eight boxes around the bore (inscribed radius 0.5, wall 0.15)
    side = 2 * r_in * math.tan(math.pi / 8) + 2 * .15 * math.tan(math.pi / 8)
    for i in range(8):
        a = 2 * math.pi * i / 8
        mid = r_in + .075
        c = Vector((math.cos(a) * mid, 0, z + math.sin(a) * mid))
        o = block_col(f"pipe_wall{i}", (0, 0, 0), (side, 4.0, .15))
        o.data.transform(__import__("mathutils").Matrix.Rotation(-(a + math.pi / 2), 4, "Y"))
        o.location = c
    return None


def campfire(lit):
    """A ring of stones round a patch of ash. Lit: logs and a small flame (no glow; light and fire come from code)."""
    parts = []
    for i in range(8):
        a = 2 * math.pi * i / 8 + .2
        parts.append(stone(f"stone{i}", (math.cos(a) * .44, math.sin(a) * .44, .07), .15 + .03 * ((i * 7) % 3) / 2,
                           CONCRETE if i % 3 else CONCRETE_D, 40 + i))
    parts.append(drum("ash", (0, 0, .008), (0, 0, .03), .33, RUBBER, 8))
    logs = ((.0, .0, 20), (.0, .0, 110), (.0, .0, 200)) if lit else ((.1, .05, 30), (-.12, -.06, 155))
    for k, (dx, dy, deg) in enumerate(logs):
        a = math.radians(deg)
        d = Vector((math.cos(a), math.sin(a), 0)) * .26
        parts.append(drum(f"log{k}", Vector((dx, dy, .1 if lit else .055)) - d, Vector((dx, dy, .16 if lit else .055)) + d,
                          .04, WOOD_D if lit else METAL_D, 6))
    if lit:
        # a cluster of thin tongues: (x, y, height, radius, colour, lean x, lean y)
        for k, (x, y, h, r, col, lx, ly) in enumerate((
                (.10, .02, .30, .075, RED, .04, .0), (-.08, .07, .36, .08, RED, -.03, .02), (-.02, -.10, .27, .07, RED, .0, -.04),
                (.03, .03, .30, .06, BRASS_L, -.02, .02), (-.05, -.03, .24, .055, BRASS_L, .03, -.01),
                (.0, .0, .17, .035, WHITE_L, .0, .0))):
            parts.append(cone(f"tongue{k}", (x, y, .13), h, r, col, 4, (lx, ly)))
    campfire_obj = join_all("campfire_lit" if lit else "campfire_cold", parts)
    empty("FireCenter", (0, 0, .12))
    return campfire_obj


MODELS = {
    "prop_common_hunting_stand": ("props/common", hunting_stand),
    "prop_common_pipe_crawl": ("props/common", pipe_crawl),
    "prop_common_campfire_cold": ("props/common", lambda: campfire(False)),
    "prop_common_campfire_lit": ("props/common", lambda: campfire(True)),
}


# ---------------------------------------------------------------- files

def join_all(name, parts):
    """Joins the visible pieces into one mesh (collision boxes stay separate)."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = parts[0]
    o.name = o.data.name = name
    o.data.set_sharp_from_angle(angle=math.radians(30))
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def stats():
    """(triangles of the visible meshes, bounds min, bounds max) ignoring collision boxes."""
    tris, lo, hi = 0, Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in bpy.context.scene.collection.all_objects:
        if o.type != "MESH" or o.name.endswith("-colonly"):
            continue
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            lo = Vector((min(lo[i], p[i]) for i in range(3)))
            hi = Vector((max(hi[i], p[i]) for i in range(3)))
    return tris, lo, hi


def render(path, direction, bounds):
    scene = bpy.context.scene
    lo, hi = bounds
    centre, size = (lo + hi) / 2, max((hi - lo).length, .5)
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


def finish(out_id, folder, hero=(1, -1.25, .65)):
    """Saves the .blend, exports the .glb, renders the preview, prints the asset note numbers."""
    src_dir = os.path.join(ROOT, "assets", "source", folder)
    out_dir = os.path.join(ROOT, "assets", "models", folder)
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(src_dir, out_id + ".blend"), relative_remap=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, out_id + ".glb"), export_format="GLB", export_apply=True,
                              export_extras=True, export_cameras=False, export_lights=False,
                              export_vertex_color="ACTIVE")   # only meshes with a colour attribute (kit_vcol) carry COLOR_0
    tris, lo, hi = stats()
    for o in bpy.data.objects:
        if o.name.endswith("-colonly"):
            o.hide_render = True
    render(os.path.join(src_dir, out_id + "_preview.png"), hero, (lo, hi))
    render(os.path.join(src_dir, out_id + "_preview_side.png"), (1, 0, 0), (lo, hi))
    size = hi - lo
    print("BUILT", out_id, "tris", tris, "footprint %.2f x %.2f x %.2f" % (size.x, size.y, size.z),
          "bounds", [round(c, 2) for c in lo], [round(c, 2) for c in hi])


def main(only):
    for out_id, (folder, build) in MODELS.items():
        if only and out_id not in only and out_id.replace("prop_common_", "") not in only:
            continue
        clear()
        build()
        finish(out_id, folder)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
