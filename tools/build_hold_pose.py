"""Builds a Blender scene of the player holding a weapon exactly as in game, for judging and posing by hand.

    godot --path . -s res://tools/dev/dump_hold_pose.gd -- --nosave --out=<dump.json>
    blender -b assets/source/characters/smooth_allied.blend --python tools/build_hold_pose.py -- <dump.json> <out.blend>

Three figures on a floor at the game's ground height: REST (A-pose, standing on the floor), HIP and AIM as the game
poses them (including where they sit above the floor), the last two with their first-person cameras. The controls are
the game's own settings, so a posed file can be read back: <TAG>_gun (HeldItemOffset), <TAG>_hand_left/right (the
weapon's grip markers), <TAG>_elbow_left/right (ElbowHint*). Heads are in their own collections (hide them to look
through a camera).
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

dump_path, out_path = sys.argv[sys.argv.index("--") + 1:][:2]
dump = json.load(open(dump_path))
ROOT = os.getcwd()
B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Godot (Y up) to Blender (Z up)
SPOTS = {"REST": Vector((-1.8, 0, 0)), "HIP": Vector((0, 0, 0)), "AIM": Vector((1.8, 0, 0))}


def mat(rows):
    return Matrix((rows[0:4], rows[4:8], rows[8:12], (0, 0, 0, 1)))


scene = bpy.context.scene
source_rig = bpy.data.objects["Rig"]
source_rig.hide_set(False)
for pose_bone in source_rig.pose.bones:
    pose_bone.matrix_basis.identity()
bpy.context.view_layer.update()
source_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == source_rig]

# constant frame difference between a Godot bone and the same Blender bone, from the rest poses
K, worst = {}, 0.0
for bone in source_rig.data.bones:
    rest_blender = source_rig.matrix_world @ bone.matrix_local
    rest_godot = B @ mat(dump["rest"][bone.name])
    K[bone.name] = rest_godot.inverted() @ rest_blender
    worst = max(worst, (rest_godot.translation - rest_blender.translation).length)
print("CHECK rest joints differ from the game's by at most", round(worst * 1000, 2), "mm")


def collection(name, parent=None):
    coll = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(coll)
    return coll


def empty(name, coll, display, size, parent=None, local=None, world=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = display
    e.empty_display_size = size
    e.show_in_front = True
    coll.objects.link(e)
    if parent:
        e.parent = parent
        e.matrix_basis = local
    else:
        e.matrix_world = world
    return e


def append_gun(coll, holder):
    """The AK with its standard handguard, stock and magazine, hung under the gun control."""
    weapons = os.path.join(ROOT, "assets", "source", "weapons", "ak_type.blend")
    with bpy.data.libraries.load(weapons, link=False) as (src, dst):
        dst.objects = list(src.objects)
    markers = {o.name.split(".")[0]: o.location.copy() for o in dst.objects if o.type == "EMPTY"}
    pieces = [(o, Vector((0, 0, 0))) for o in dst.objects if o.type == "MESH"]
    for part, marker in (("ak_handguard_std", "Handguard"), ("ak_stock_std", "Stock"), ("ak_mag", "MagWell")):
        path = os.path.join(ROOT, "assets", "source", "parts", part + ".blend")
        with bpy.data.libraries.load(path, link=False) as (src, more):
            more.objects = list(src.objects)
        pieces += [(o, markers[marker]) for o in more.objects if o.type == "MESH"]
    for o, at in pieces:
        coll.objects.link(o)
        local = Matrix.Translation(at + o.location) @ o.rotation_euler.to_matrix().to_4x4()
        o.parent = holder
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = local
        o.hide_select = True


def figure(tag, world):
    """A copy of the character: its own rig at `world`, meshes bound to it, the head in its own collection."""
    group = collection(tag)
    body = collection(tag + "_body", group)
    head = collection(tag + "_head", group)
    rig = source_rig.copy()
    rig.data = source_rig.data.copy()
    rig.name = tag + "_rig"
    body.objects.link(rig)
    rig.matrix_world = world
    rig.data.display_type = "STICK"
    rig.show_in_front = False
    rig.lock_location = rig.lock_rotation = rig.lock_scale = (True, True, True)
    for source in source_meshes:
        o = source.copy()
        name = source.name
        (head if name == "HeadMesh" or name.startswith("Cap_") else body).objects.link(o)
        o.name = tag + "_" + name
        o.parent = rig
        for modifier in o.modifiers:
            if modifier.type == "ARMATURE":
                modifier.object = rig
        o.hide_select = False  # the body can be selected and edited; the three figures share its mesh data
    bpy.context.view_layer.update()
    return group, rig


def elbow_side_off(rig, side, gun, pole):
    """Degrees between where the elbow sticks out and where its control is, with the gun pulled 8 cm toward the
    shoulder so the arm has to bend. The gun is put back. 999 if the arm stays straight."""
    def at(name):
        return (rig.matrix_world @ rig.pose.bones[name + side].matrix).translation.copy()

    home = gun.location.copy()
    bpy.context.view_layer.update()
    gun.location = home + (at("Arm_") - at("Hand_")).normalized() * .08
    bpy.context.view_layer.update()
    shoulder, elbow, wrist = at("Arm_"), at("Forearm_"), at("Hand_")
    line = (wrist - shoulder).normalized()
    out = elbow - shoulder - line * (elbow - shoulder).dot(line)
    want = pole.matrix_world.translation - shoulder - line * (pole.matrix_world.translation - shoulder).dot(line)
    gun.location = home
    bpy.context.view_layer.update()
    return math.degrees(out.angle(want)) if out.length > .02 else 999


def unstick(tag, side, rig, ik, forearm, gun, wrist, elbow, controls, shoulder_at):
    """A straight arm in the game's pose: Blender's solver never bends a chain that starts straight, and while it is
    straight the pole angle sets the upper arm's roll instead of the elbow's side. So the forearm gets a small bend to
    start from, and a driver takes the pole angle from the value that matches the game's roll (straight) to the one
    that puts the elbow toward its control (bent), over the first 3 cm of slack."""
    straight = ik.pole_angle
    forearm.matrix_basis = forearm.matrix_basis @ Matrix.Rotation(math.radians(8), 4, "X")

    def off(angle):
        ik.pole_angle = angle
        return elbow_side_off(rig, side, gun, elbow)

    bent = min((math.radians(d) for d in range(-180, 180, 2)), key=off)
    turn = (bent - straight + math.pi) % (2 * math.pi) - math.pi
    ik.pole_angle = straight
    shoulder = empty(f"{tag}_shoulder_{side}", controls, "PLAIN_AXES", 0.02, world=Matrix.Translation(shoulder_at))
    shoulder.hide_set(True)
    reach = rig.data.bones["Arm_" + side].length + rig.data.bones["Forearm_" + side].length
    driver = ik.driver_add("pole_angle").driver
    distance = driver.variables.new()
    distance.name, distance.type = "d", "LOC_DIFF"
    distance.targets[0].id, distance.targets[1].id = shoulder, wrist
    driver.expression = f"{straight:.5f} + {turn:.5f} * min(1.0, max(0.0, ({reach:.5f} - d) / 0.03))"
    bpy.context.view_layer.update()
    print("CHECK", tag, side, "straight arm: bends toward its control to within",
          round(elbow_side_off(rig, side, gun, elbow)), "deg")


def posed(tag):
    pose = dump[tag.lower()]
    offset = Matrix.Translation(SPOTS[tag])
    group, rig = figure(tag, offset @ B @ mat(pose["skeleton"]) @ B.inverted())
    controls = collection(tag + "_CONTROLS", group)

    inverse = rig.matrix_world.inverted()
    for bone in rig.data.bones:  # stored parents first
        rig.pose.bones[bone.name].matrix = inverse @ offset @ B @ mat(pose["bones"][bone.name]) @ K[bone.name]
        bpy.context.view_layer.update()

    gun = empty(tag + "_gun", controls, "CUBE", 0.03, world=offset @ B @ mat(pose["weapon"]) @ B.inverted())
    append_gun(collection(tag + "_weapon", group), gun)

    report = {}
    for side, word in (("L", "left"), ("R", "right")):
        grip = mat(pose["grip_" + word])
        palm = mat(dump["palm_" + word])
        hand = empty(f"{tag}_hand_{word}", controls, "ARROWS", 0.07, parent=gun, local=B @ grip @ B.inverted())
        wrist = empty(f"{tag}_wrist_{word}", controls, "PLAIN_AXES", 0.02, parent=hand,
                      local=B @ palm.inverted() @ K["Hand_" + side])
        wrist.hide_set(True)
        elbow_world = offset @ B @ mat(pose["elbow_" + word])
        elbow = empty(f"{tag}_elbow_{word}", controls, "SPHERE", 0.05,
                      world=Matrix.Translation(elbow_world.translation))

        forearm = rig.pose.bones["Forearm_" + side]
        ik = forearm.constraints.new("IK")
        ik.target, ik.chain_count, ik.use_stretch = wrist, 2, False
        ik.pole_target = elbow
        turn = rig.pose.bones["Hand_" + side].constraints.new("COPY_ROTATION")
        turn.target = wrist

        # the pole angle that puts the elbow where the game has it
        wanted = (offset @ B @ mat(pose["bones"]["Forearm_" + side])).translation

        upper_game = (offset @ B @ mat(pose["bones"]["Arm_" + side]) @ K["Arm_" + side]).to_quaternion()

        # By elbow place to the millimetre, then by the upper arm's turn: on a (nearly) straight arm every pole angle
        # puts the elbow in the same place, and Blender's solver then takes the upper arm's roll from the pole angle
        # alone, ignoring the bone's own.
        def miss(angle):
            ik.pole_angle = angle
            bpy.context.view_layer.update()
            elbow_off = ((rig.matrix_world @ forearm.matrix).translation - wanted).length
            have = (rig.matrix_world @ rig.pose.bones["Arm_" + side].matrix).to_quaternion()
            turn_off = math.degrees(have.rotation_difference(upper_game).angle) % 360
            return round(elbow_off * 1000), min(turn_off, 360 - turn_off)

        best = min((math.radians(d) for d in range(-180, 180, 5)), key=miss)
        best = min((best + math.radians(d / 4) for d in range(-20, 21)), key=miss)
        miss(best)
        elbow_miss = ((rig.matrix_world @ forearm.matrix).translation - wanted).length

        # the solver picks its own roll: turn each arm bone about its length until it matches the game's
        for name in ("Arm_" + side, "Forearm_" + side):
            bone = rig.pose.bones[name]
            game = (offset @ B @ mat(pose["bones"][name]) @ K[name]).to_quaternion()

            def off():
                bpy.context.view_layer.update()
                return math.degrees((rig.matrix_world @ bone.matrix).to_quaternion().rotation_difference(game).angle) % 360

            start = bone.matrix_basis.copy()
            before = min(off(), 360 - off())
            if before < 1:
                continue
            for sign in (1, -1):
                bone.matrix_basis = start @ Matrix.Rotation(sign * math.radians(before), 4, "Y")
                if min(off(), 360 - off()) < 1:
                    break
            else:
                bone.matrix_basis = start
        bpy.context.view_layer.update()
        shoulder_at = (rig.matrix_world @ rig.pose.bones["Arm_" + side].matrix).translation.copy()
        if (wanted - shoulder_at).angle(
                (offset @ B @ mat(pose["bones"]["Hand_" + side])).translation - wanted) < math.radians(5):
            unstick(tag, side, rig, ik, forearm, gun, wrist, elbow, controls, shoulder_at)
        hand_now = rig.matrix_world @ rig.pose.bones["Hand_" + side].matrix
        hand_game = offset @ B @ mat(pose["bones"]["Hand_" + side])
        forearm_now = (rig.matrix_world @ forearm.matrix).to_quaternion()
        forearm_game = (offset @ B @ mat(pose["bones"]["Forearm_" + side]) @ K["Forearm_" + side]).to_quaternion()
        turned = math.degrees(forearm_now.rotation_difference(forearm_game).angle) % 360
        upper_now = (rig.matrix_world @ rig.pose.bones["Arm_" + side].matrix).to_quaternion()
        upper_game = (offset @ B @ mat(pose["bones"]["Arm_" + side]) @ K["Arm_" + side]).to_quaternion()
        upper = math.degrees(upper_now.rotation_difference(upper_game).angle) % 360
        report[side] = (round(elbow_miss * 1000, 1), round((hand_now.translation - hand_game.translation).length * 1000, 1),
                        round(min(turned, 360 - turned), 1), round(min(upper, 360 - upper), 1))
    for side, word in (("L", "left"), ("R", "right")):
        off = elbow_side_off(rig, side, gun, controls.objects[f"{tag}_elbow_{word}"])
        assert off < 5, f"{tag} {side}: pulling the gun in does not bend the arm toward its elbow control ({off:.0f})"
    print("CHECK", tag, "elbow mm / hand mm / forearm turn deg / upper arm turn deg off the game's pose:", report)
    wrong = {side: values for side, values in report.items() if max(values[2], values[3]) > 2}
    assert not wrong, f"{tag}: the figure's arm is not turned as the game turns it: {wrong}"

    data = bpy.data.cameras.new(tag + "_camera")
    data.sensor_fit = "VERTICAL"
    data.angle_y = math.radians(pose["fov"])
    data.clip_start = 0.02
    data.display_size = 0.05
    camera = bpy.data.objects.new(tag + "_camera", data)
    controls.objects.link(camera)
    camera.matrix_world = offset @ B @ mat(pose["camera"])
    camera.lock_location = camera.lock_rotation = camera.lock_scale = (True, True, True)
    for control in controls.objects:
        control.show_name = control.type == "EMPTY" and "_wrist_" not in control.name
    return camera, rig


def floor():
    mesh = bpy.data.meshes.new("floor")
    bm = bmesh.new()
    corners = [bm.verts.new((x, y, -0.001)) for x, y in ((-3, -1.2), (3, -1.2), (3, 1.6), (-3, 1.6))]
    bm.faces.new(corners)
    bm.to_mesh(mesh)
    bm.free()
    grey = bpy.data.materials.new("floor_grey")
    grey.diffuse_color = (0.18, 0.18, 0.18, 1)
    mesh.materials.append(grey)
    o = bpy.data.objects.new("FLOOR (game ground height)", mesh)
    scene.collection.objects.link(o)
    o.hide_select = True


# the resting figure faces the same way as the posed ones, standing with its soles on the floor
rest_facing = (B @ mat(dump["hip"]["skeleton"]) @ B.inverted()).to_quaternion().to_matrix().to_4x4()
_, rest_rig = figure("REST", Matrix.Translation(SPOTS["REST"]) @ rest_facing)
hip_camera, hip_rig = posed("HIP")
aim_camera, _ = posed("AIM")
floor()

for o in [*source_meshes, source_rig]:
    bpy.data.objects.remove(o)
for coll in [c for c in bpy.data.collections if not c.objects and not c.children]:
    bpy.data.collections.remove(coll)
bpy.context.view_layer.update()


def lowest(tag):
    dg = bpy.context.evaluated_depsgraph_get()
    low = 9.0
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(tag + "_"):
            shape = o.evaluated_get(dg)
            mesh = shape.to_mesh()
            low = min(low, *(( o.matrix_world @ v.co).z for v in mesh.vertices))
            shape.to_mesh_clear()
    return round(low * 100, 1)


print("CHECK lowest point above the floor, cm:", {tag: lowest(tag) for tag in SPOTS})
scene.camera = hip_camera
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
bpy.ops.wm.save_as_mainfile(filepath=out_path, relative_remap=True)

# an outside picture, to check the scene before anyone opens it
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "MATERIAL"
scene.view_settings.view_transform = "Standard"
view = bpy.data.objects.new("view", bpy.data.cameras.new("view"))
scene.collection.objects.link(view)
view.data.type, view.data.ortho_scale = "ORTHO", 5.8
facing = (hip_rig.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
side = facing.orthogonal()
towards = (Vector((facing.x, facing.y, 0)).normalized() + Vector((-0.8, 0, 0.12))).normalized()
view.location = Vector((0, 0, 1.0)) + towards * 6
view.rotation_euler = (-towards).to_track_quat("-Z", "Y").to_euler()
scene.camera = view
scene.render.resolution_x, scene.render.resolution_y = 1600, 800
scene.render.filepath = os.path.splitext(dump_path)[0] + "_scene.png"
bpy.ops.render.render(write_still=True)
print("SAVED", out_path)
