"""Palm markers for a character rig, shared by export_characters.py and export_smooth.py.

Convention (pipeline spec, grip convention): in Godot space local +Y points out of the back of the hand, local -Z
runs from pinky to index (forward, the thumb side), X = Y x Z. With the arms hanging, the back of the hand faces
outward, so +Y is outward and +Z is backward. The point sits PALM_ALONG metres down the fingers and PALM_DEPTH
metres in from the back-of-hand axis, toward the palm.
"""
import os
import sys

import bpy
import mathutils

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slim import SLIM  # noqa: E402

PALM_ALONG = 0.064 * SLIM  # the hand is slimmed with the body
PALM_DEPTH = 0.045 * SLIM


def add_palm_markers(rig, collection, along=PALM_ALONG, depth=PALM_DEPTH):
    """Palm_L and Palm_R empties on the hand bones of a rig at rest. The defaults fit the box character."""
    markers = []
    for s, sign in (("L", -1.0), ("R", 1.0)):
        bone = rig.data.bones["Hand_" + s]
        rest = rig.matrix_world @ bone.matrix_local
        head = rest.translation
        fingers = (rest.to_3x3() @ mathutils.Vector((0, 1, 0))).normalized()
        sideways = mathutils.Vector((sign, 0, 0))
        outward = (sideways - fingers * fingers.dot(sideways)).normalized()
        back = mathutils.Vector((0, -1, 0))  # Blender -Y is Godot +Z
        x = outward.cross(back)
        # glTF export turns an empty's own axes too (Godot Y = Blender local Z, Godot Z = Blender local -Y),
        # so Blender's local Y and Z take -back and outward
        basis = mathutils.Matrix((x, -back, outward)).transposed()
        if "Palm_" + s in bpy.data.objects:  # a leftover marker would force the suffix .001 on the new one
            bpy.data.objects["Palm_" + s].name = "Palm_" + s + "__src"
        empty = bpy.data.objects.new("Palm_" + s, None)
        collection.objects.link(empty)
        empty.empty_display_type = "ARROWS"
        empty.empty_display_size = 0.03
        empty.parent = rig
        empty.parent_type = "BONE"
        empty.parent_bone = "Hand_" + s
        position = head + fingers * along - outward * depth
        empty.matrix_world = mathutils.Matrix.Translation(position) @ basis.to_4x4()
        markers.append(empty)
        bpy.context.view_layer.update()
    return markers
