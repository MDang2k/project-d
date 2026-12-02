"""Exports the smooth-limbed Allied character for the game.

    blender -b assets/source/characters/smooth_allied.blend --python-exit-code 1 --python tools/export_smooth.py

Writes assets/models/characters/smooth_body_allied.glb (Body_* and HeadMesh plus the palm markers) and, once the
file has Allied_* meshes, smooth_outfit_allied.glb. The .blend is never saved.
"""
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from palm import add_palm_markers  # noqa: E402

MODELS = os.path.join(ROOT, "assets", "models", "characters")

rig = bpy.data.objects["Rig"]
for pose_bone in rig.pose.bones:
    pose_bone.matrix_basis.identity()
rig.hide_set(False)
bpy.context.view_layer.update()


def export(kind, meshes, extras):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in [rig, *meshes, *extras]:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(MODELS, f"smooth_{kind}_allied.glb")
    # export_apply stays off: applying modifiers would drop the armature binding
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False,
                              export_skins=True, export_extras=True, export_yup=True, export_cameras=False,
                              export_lights=False, export_animations=False)
    for o in meshes:
        o.data.calc_loop_triangles()
    print("EXPORTED", os.path.basename(path), len(meshes), "meshes",
          sum(len(o.data.loop_triangles) for o in meshes), "tris")


all_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
markers = bpy.data.collections.new("MARKERS")
bpy.context.scene.collection.children.link(markers)
# the outfit file takes the gear (Allied_* and the cap, which the game hides like the head)
GEAR = ("Allied_", "Cap_")
# the palm point (the middle of what is held) sits halfway down the hand block and 2 cm out from its palm side,
# measured on the mesh so it follows the hand when its size is changed
bone = rig.data.bones["Hand_L"]
down = (bone.tail_local - bone.head_local).normalized()
through = down.cross(Vector((0, 1, 0))).normalized()
points = [v.co - bone.head_local for v in bpy.data.objects["Body_Hand_L"].data.vertices]
length = max(p.dot(down) for p in points)
block = [p.dot(through) for p in points if p.dot(down) > length / 2]  # not the wider wrist ring
along, depth = length / 2, (max(block) - min(block)) / 2 + .02
print("PALM along", round(along, 4), "depth", round(depth, 4))
export("body", [o for o in all_meshes if not o.name.startswith(GEAR)],
       add_palm_markers(rig, markers, along=along, depth=depth))
outfit = [o for o in all_meshes if o.name.startswith(GEAR)]
if outfit:
    export("outfit", outfit, [])
