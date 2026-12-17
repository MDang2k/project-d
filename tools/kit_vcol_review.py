"""Review renders for the baked vertex colours: before (texture only) | after (texture x Col), EEVEE.

  blender -b --factory-startup -P tools/kit_vcol_review.py -- [ids ...]      (ids: customs_west ... ; none = all eight)
Reads assets/source/kit/kit_border_<id>.blend (built with kit_vcol.apply), writes .superpowers/vehicle-work/kit/vcol_<id>.png
(rows: hero, hero2, inside cut-away; columns: before | after | Col only, stretched) and vcol_sheet.png (hero of every building: previous version / new / new Col view).
"""
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.getcwd()
WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "kit")
IDS = ("customs_west", "customs_east", "kiosk", "barracks_allied", "barracks_soviet", "command_post", "motor_pool", "rail_station")
TILE = (720, 520)
STATES = ("before", "after", "col")
ROOF, FLOOR, CEIL, SOFFT, WALL_E = 1, 3, 4, 5, 6


def add_view_attribute(ob):
    """ColView = Col stretched (c - 0.35) / 0.65, so the Col-only view shows the variation clearly."""
    me = ob.data
    n = len(me.attributes["Col"].data)
    a = np.zeros(n * 4, dtype=np.float32)
    me.attributes["Col"].data.foreach_get("color", a)
    a = np.clip((a.reshape(-1, 4) - 0.35) / 0.65, 0, 1)
    a[:, 3] = 1
    view = me.color_attributes.new("ColView", "FLOAT_COLOR", "CORNER")
    view.data.foreach_set("color", a.reshape(-1))


def wire_materials(ob):
    """Base colour x Col (Mix node factor is switched per render)."""
    mixes = []
    for m in ob.data.materials:
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        inp = bsdf.inputs["Base Color"]
        src = inp.links[0].from_socket if inp.links else None
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        attr = nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        if src is not None:
            nt.links.new(src, mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = inp.default_value
        nt.links.new(attr.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], inp)
        mixes.append((mix, src, nt, attr))
        m.use_backface_culling = True
    return mixes


def set_state(mixes, state):
    """before: texture only; after: texture x Col; col: Col only (white base)."""
    for mix, src, nt, attr in mixes:
        attr.layer_name = "ColView" if state == "col" else "Col"
        mix.inputs["Factor"].default_value = 0.0 if state == "before" else 1.0
        for lk in [l for l in nt.links if l.to_node == mix and l.to_socket.name == "A"]:
            nt.links.remove(lk)
        if state == "col":
            mix.inputs["A"].default_value = (0.3, 0.3, 0.3, 1)
        elif src is not None:
            nt.links.new(src, mix.inputs["A"])


def setup_scene():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = TILE
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.68, 0.76, 1)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    sun.data.angle = 0.2
    sc.collection.objects.link(sun)
    return sc, sun


def shoot(sc, sun, path, direction, lo, hi, cut_to=None):
    centre, size = (lo + hi) / 2, max((hi - lo).length, .5)
    d = Vector(direction).normalized()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.location = centre + d * (size * 2 + 3)
    cam.data.clip_end = size * 6 + 40
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    m = cam.rotation_euler.to_matrix()
    right, up = m @ Vector((1, 0, 0)), m @ Vector((0, 1, 0))
    pts = [Vector((x, y, z)) - centre for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    cam.data.ortho_scale = 2 * max(max(abs(p.dot(right)) for p in pts) * 1.0, max(abs(p.dot(up)) for p in pts) * TILE[0] / TILE[1]) * 1.04
    sc.camera = cam
    sun.rotation_euler = (-(d + Vector((0.35, -0.2, 0.5)))).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def cutaway(ob, direction):
    """Drops roof, ceilings, eave undersides and the exterior wall faces that look at the camera."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    cl = bm.faces.layers.int.get("vcol_class")
    d = Vector(direction).normalized()
    roofs = [f.calc_center_median().z for f in bm.faces if f[cl] == ROOF and f.calc_area() > 20]
    zs = [v.co.z for v in bm.verts]
    zc = (min(roofs) - 0.1) if roofs else min(zs) + 0.65 * (max(zs) - min(zs))
    kill = [f for f in bm.faces if min(v.co.z for v in f.verts) >= zc or f[cl] in (ROOF, CEIL, SOFFT)
            or (f[cl] == FLOOR and min(v.co.z for v in f.verts) > 2.5)
            or (f[cl] == WALL_E and f.normal.dot(d) > 0.2)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


def pixels(path):
    im = bpy.data.images.load(path)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return a


def save(path, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("out", w, h, alpha=False)
    im.pixels = arr.reshape(-1).tolist()
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    bpy.data.images.remove(im)


def review(i):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "assets", "source", "kit", f"kit_border_{i}.blend"))
    ob = bpy.data.objects[f"kit_border_{i}"]
    for o in bpy.data.objects:
        if o.name.endswith("-colonly"):
            o.hide_render = True
    add_view_attribute(ob)
    mixes = wire_materials(ob)
    sc, sun = setup_scene()
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector((min(v[k] for v in vs) for k in range(3)))
    hi = Vector((max(v[k] for v in vs) for k in range(3)))
    views = (("hero", (-1, 1.3, .7)), ("hero2", (1, -1.3, .7)), ("inside", (-.45, 1, 1.1)))
    tmp = os.path.join(WORK, "_tmp_vcol.png")
    rows = {}
    for tag, d in views:
        if tag == "inside":
            cutaway(ob, d)              # last view: the mesh stays cut
        for state in STATES:
            set_state(mixes, state)
            shoot(sc, sun, tmp, d, lo, hi)
            rows[(tag, state)] = pixels(tmp)
    return rows


def main(ids):
    os.makedirs(WORK, exist_ok=True)
    heroes = []
    for i in ids:
        rows = review(i)
        tiles = [np.concatenate([rows[(t, st)] for st in STATES], axis=1) for t in ("hero", "hero2", "inside")]
        save(os.path.join(WORK, f"vcol_{i}.png"), np.concatenate(tiles[::-1], axis=0))
        prev = os.path.join(WORK, f"vcol_v1_{i}.png")        # the previous version's hero tile, if it was kept
        heroes.append((pixels(prev) if os.path.exists(prev) else rows[("hero", "before")], rows[("hero", "after")], rows[("hero", "col")]))
    if len(ids) == len(IDS):
        cols = 4
        grid = []                                              # per group of 4: previous version, new version, new Col view
        for r in range(0, len(heroes), cols):
            for sel in (0, 1, 2):
                grid.append(np.concatenate([h[sel] for h in heroes[r:r + cols]], axis=1))
        save(os.path.join(WORK, "vcol_sheet.png"), np.concatenate(grid[::-1], axis=0))
    tmp = os.path.join(WORK, "_tmp_vcol.png")
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main((sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or IDS)
