extends GutTest

# Bots of different kinds share one map, and their skeletons are not built alike: the looter's hips are unturned and his
# legs longer, the PMC and boss hips are turned half round. Each must stand and crouch on its own legs, whoever came first.

const BODIES: Array[String] = ["player_body", "boxes_body_soviet", "boss_vogt_boxy", "player_body"]
const WALK: float = 1.6
const SPRINT: float = 5.0


func _rig(body: String) -> Node3D:
	var rig: Node3D = (load("res://scripts/ai/AiBodyRig.cs") as Script).call("new") as Node3D
	var model: Node = (load("res://assets/models/characters/%s.glb" % body) as PackedScene).instantiate()
	rig.add_child(model)
	rig.call("SetSkeleton", _skeleton(rig), Transform3D.IDENTITY, Transform3D.IDENTITY)
	add_child_autofree(rig)
	return rig


func _skeleton(rig: Node3D) -> Skeleton3D:
	return rig.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D


func _pose(rigs: Array[Node3D], stance: float) -> void:
	for i: int in 40:
		for rig: Node3D in rigs:
			rig.call("Animate", 1.0 / 60.0, Vector3.ZERO, WALK, SPRINT, stance, false, 0.0, 0.0, 0.0)
		await get_tree().physics_frame


# direction from one bone to the next in the body's frame (-Z is forward)
func _along(rig: Node3D, from: String, to: String) -> Vector3:
	var skel: Skeleton3D = _skeleton(rig)
	var a: Vector3 = skel.get_bone_global_pose(skel.find_bone(from)).origin
	return a.direction_to(skel.get_bone_global_pose(skel.find_bone(to)).origin)


func test_every_body_stands_and_crouches_on_its_own_legs() -> void:
	var rigs: Array[Node3D] = []
	for body: String in BODIES:
		rigs.append(_rig(body))
	await _pose(rigs, 1.0)
	for i: int in rigs.size():
		for side: String in ["L", "R"]:
			assert_lt(_along(rigs[i], "Thigh_" + side, "Shin_" + side).y, -0.95, "%s stands: thigh %s hangs down" % [BODIES[i], side])
			assert_lt(_along(rigs[i], "Shin_" + side, "Foot_" + side).y, -0.9, "%s stands: shin %s hangs down" % [BODIES[i], side])
		var skel: Skeleton3D = _skeleton(rigs[i])
		# clips baked for another skeleton leave the leg hanging but twisted half round its own length
		for bone: String in ["Thigh_L", "Shin_L", "Thigh_R", "Shin_R"]:
			var id: int = skel.find_bone(bone)
			var turn: float = skel.get_bone_global_pose(id).basis.get_rotation_quaternion().angle_to(skel.get_bone_global_rest(id).basis.get_rotation_quaternion())
			assert_lt(rad_to_deg(turn), 30.0, "%s stands: %s not twisted" % [BODIES[i], bone])
		var ankle: int = skel.find_bone("Foot_L")
		assert_almost_eq(skel.get_bone_global_pose(ankle).origin.y, skel.get_bone_global_rest(ankle).origin.y, 0.03,
			"%s stands: feet on the floor" % BODIES[i])
	await _pose(rigs, 0.65)
	for i: int in rigs.size():
		for side: String in ["L", "R"]:
			assert_lt(_along(rigs[i], "Thigh_" + side, "Shin_" + side).z, -0.8, "%s crouches: knee %s forward" % [BODIES[i], side])
			assert_lt(_along(rigs[i], "Shin_" + side, "Foot_" + side).y, -0.8, "%s crouches: shin %s down" % [BODIES[i], side])
