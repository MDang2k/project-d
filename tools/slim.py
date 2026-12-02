"""Slims the box character at export time; the source .blend files keep their design size.

SLIM scales the cross-section of the torso, limbs and hands (designer, 2026-11-29: about 20% slimmer, same
height, head unchanged). Arms and legs move in with the narrower body, keeping their lengths and angles, so
reach and animations stay as they were. Used by export_characters.py, export_outfits.py and
build_hold_pose.py, so body, outfit pieces and the posing scene always match. SLIM = 1.0 turns it off.

Order matters: evaluate every mesh from the rig first, then slim_meshes, then slim_rig (moving bones first
would drag bone-parented source meshes along).
"""
import bpy
from mathutils import Vector

SLIM = 0.8
CENTRE_Y = -0.06  # the body's front-to-back centre line

ARM = ("Arm_", "Forearm_", "Hand_")
LEG = ("Thigh_", "Shin_", "Foot_")


def original_bones(rig):
    """Head and tail of every bone, in world space, before anything moves."""
    return {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones}


def shift(bone, bones):
    """How far a limb bone moves toward the middle: as far as its shoulder or hip joint."""
    side = -1 if bone.endswith("_L") else 1
    joint = "Arm_L" if bone.startswith(ARM) else "Thigh_L"
    return Vector((-side * (1 - SLIM) * abs(bones[joint][0].x), 0, 0))


def slim_point(p, bone, bones):
    """Where a point of the body or clothing on this bone ends up."""
    k = SLIM
    if bone in ("Hips", "Spine", "Chest", "Neck"):
        return Vector((p.x * k, CENTRE_Y + (p.y - CENTRE_Y) * k, p.z))
    if bone.startswith("Shoulder_"):
        head, tail = bones[bone]
        along = min(1.0, abs(p.x) / abs(tail.x))
        middle = head.z + (tail.z - head.z) * along
        return Vector((p.x * k, CENTRE_Y + (p.y - CENTRE_Y) * k, middle + (p.z - middle) * k))
    if bone.startswith("Hand_"):
        head = bones[bone][0]
        return head + (p - head) * k + shift(bone, bones)
    if bone.startswith("Foot_"):
        x = bones[bone][0].x
        return Vector((x + (p.x - x) * k, p.y, p.z)) + shift(bone, bones)
    if bone.startswith(ARM + LEG):
        head, tail = bones[bone]
        axis = (tail - head).normalized()
        on_axis = head + axis * (p - head).dot(axis)
        return on_axis + (p - on_axis) * k + shift(bone, bones)
    return p.copy()  # the head keeps its size


def slim_meshes(objects, bones):
    """Moves every vertex according to the one bone it is weighted to."""
    if SLIM == 1.0:
        return
    for o in objects:
        names = [g.name for g in o.vertex_groups]
        world, back = o.matrix_world.copy(), o.matrix_world.inverted()
        for v in o.data.vertices:
            group = max(v.groups, key=lambda g: g.weight)
            v.co = back @ slim_point(world @ v.co, names[group.group], bones)
        o.data.update()


def slim_rig(rig, bones):
    """Moves the joints to match: shoulders, arms and legs come in; heights do not change."""
    if SLIM == 1.0:
        return
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    back = rig.matrix_world.inverted()
    for edit in rig.data.edit_bones:
        head, tail = bones[edit.name]
        if edit.name.startswith(ARM + LEG):
            move = shift(edit.name, bones)
            edit.head, edit.tail = back @ (head + move), back @ (tail + move)
        elif edit.name.startswith("Shoulder_"):
            edit.head = back @ head
            edit.tail = back @ (tail + shift("Arm_" + edit.name[-1], bones))
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
