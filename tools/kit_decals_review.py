"""Before/after review sheet of one kit building at player eye height (EEVEE, textured x vertex colour, cutout visible).

From the repo root (ids are full building ids, e.g. kit_border_customs_east):
  blender -b --factory-startup -P tools/kit_decals_review.py -- <id> before [views.json]   # BEFORE rebuilding the building
  blender -b --factory-startup -P tools/kit_decals_review.py -- <id> after  [views.json]   # after rebuilding it
  blender -b --factory-startup -P tools/kit_decals_review.py -- <id> planes                # wall planes, for a decal layout
"before" snapshots assets/source/kit/<id>.blend and renders it; both states (re)compose
.superpowers/vehicle-work/kit/decal_<id>.png (before left, after right, one row per view). Views are chosen from the
bounding box (front +Y, back -Y, both ends, two corners, aerial) unless views.json gives {"name": [[camera], [look_at]]}.
Work files: .superpowers/vehicle-work/kit/decal/<id>/.
"""
import json
import math
import os
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import kit_vcol_review as R  # noqa: E402

ROOT = os.getcwd()
WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "kit")
SOURCE = os.path.join(ROOT, "assets", "source", "kit")
TILE = (1280, 720)
EYE = 1.7


def auto_views(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector(min(c[i] for c in cs) for i in range(3))
    hi = Vector(max(c[i] for c in cs) for i in range(3))
    mid, size = (lo + hi) / 2, hi - lo
    d = max(6.0, min(15.0, max(size.x, size.y) * .35))
    aim = min(3.0, size.z * .45)
    s = max(size.x, size.y)
    return {
        "front": ((mid.x, hi.y + d, EYE), (mid.x, hi.y, aim)),
        "back": ((mid.x, lo.y - d, EYE), (mid.x, lo.y, aim)),
        "end_pos_x": ((hi.x + d, mid.y, EYE), (hi.x, mid.y, aim)),
        "end_neg_x": ((lo.x - d, mid.y, EYE), (lo.x, mid.y, aim)),
        "corner_a": ((hi.x + d * .55, hi.y + d * .55, EYE), (hi.x - 1, hi.y - 1, aim)),
        "corner_b": ((lo.x - d * .55, lo.y - d * .55, EYE), (lo.x + 1, lo.y + 1, aim)),
        "aerial": ((lo.x - s * .35, hi.y + s * .55, s * .75), (mid.x, mid.y, 0)),
    }


def light_for(pos, at):
    """The sun comes from the camera's side, off to one hand."""
    d = Vector((pos[0] - at[0], pos[1] - at[1], 0)).normalized()
    return (d + Vector((-d.y, d.x, 0)) * .45).normalized() + Vector((0, 0, .75))


def load(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    for im in bpy.data.images:                  # a snapshot keeps paths relative to assets/source/kit
        if im.filepath and not im.packed_file:
            im.filepath = bpy.path.abspath(im.filepath, start=SOURCE)
            im.reload()


def render(out_id, state, views):
    folder = os.path.join(WORK, "decal", out_id)
    os.makedirs(folder, exist_ok=True)
    built = os.path.join(SOURCE, out_id + ".blend")
    snapshot = os.path.join(folder, "before.blend")
    if state == "before":
        shutil.copyfile(built, snapshot)
    load(snapshot if state == "before" else built)
    ob = bpy.data.objects[out_id]
    for o in bpy.data.objects:
        if o.name.endswith("-colonly"):
            o.hide_render = True
    R.wire_materials(ob)
    sc, sun = R.setup_scene()
    sc.render.resolution_x, sc.render.resolution_y = TILE
    bpy.ops.mesh.primitive_plane_add(size=600, location=(ob.location.x, ob.location.y, -0.01))
    ground = bpy.data.materials.new("review_ground")
    ground.use_nodes = True
    bsdf = next(n for n in ground.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.15, 0.11, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    bpy.context.object.data.materials.append(ground)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 1000
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.angle = math.radians(75)
    views = views or auto_views(ob)
    for name, (pos, at) in views.items():
        cam.location = pos
        cam.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sun.rotation_euler = (-light_for(pos, at)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(folder, f"{state}_{name}.png")
        bpy.ops.render.render(write_still=True)
    return list(views)


def compose(out_id, names):
    folder = os.path.join(WORK, "decal", out_id)
    rows = []
    for name in names:
        pair = []
        for state in ("before", "after"):
            p = os.path.join(folder, f"{state}_{name}.png")
            pair.append(R.pixels(p) if os.path.exists(p) else np.zeros((TILE[1], TILE[0], 4), np.float32))
        gap = np.ones((TILE[1], 8, 4), np.float32)
        rows.append(np.concatenate([pair[0], gap, pair[1]], axis=1))
        rows.append(np.ones((8, TILE[0] * 2 + 8, 4), np.float32))
    R.save(os.path.join(WORK, f"decal_{out_id}.png"), np.concatenate(rows[:-1][::-1], axis=0))


def planes(out_id):
    """Prints the large flat planes of the visual mesh: facing, coordinate, area, extent along the wall and in z."""
    load(os.path.join(SOURCE, out_id + ".blend"))
    ob = bpy.data.objects[out_id]
    me = ob.data
    found = {}
    for f in me.polygons:
        n = f.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        if abs(n[axis]) < .99 or not me.materials[f.material_index].name.startswith("tex_"):
            continue
        key = (("+" if n[axis] > 0 else "-") + "xyz"[axis], round(f.center[axis], 2))
        area, pts = found.get(key, (0.0, []))
        found[key] = (area + f.area, pts + [me.vertices[i].co.copy() for i in f.vertices])
    for (face, d), (area, pts) in sorted(found.items(), key=lambda kv: -kv[1][0])[:30]:
        a = 1 if face[1] == "x" else 0
        b = 1 if face[1] == "z" else 2
        print(f"PLANE {face} d={d:7.2f} area={area:7.1f}  {'xy'[a]} {min(p[a] for p in pts):.2f}..{max(p[a] for p in pts):.2f}"
              f"  {'xyz'[b]} {min(p[b] for p in pts):.2f}..{max(p[b] for p in pts):.2f}")


def main(args):
    out_id, state = args[0], args[1]
    if state == "planes":
        return planes(out_id)
    views = None
    if len(args) > 2:
        with open(args[2]) as f:
            views = json.load(f)
    compose(out_id, render(out_id, state, views))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
