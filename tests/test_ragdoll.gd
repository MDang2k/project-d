extends GutTest

# A dead character has to end up lying on the floor in a pose a person could be in: hips down, nothing under the
# ground, knees and elbows bent only the way they go, and no physics left running.

const BODIES: Array[String] = ["soldier_looter_work", "soldier_allied_rifleman", "soldier_bandenfuehrer", "boss_vogt_boxy", "player_body"]
const PARTS: Array[String] = ["Head", "Chest", "Hips", "Hand_L", "Hand_R", "Shin_L", "Shin_R", "Foot_L", "Foot_R"]


# the knees and the tipping are rolled: the same rolls every run
func before_each() -> void:
	seed(7)


func _script(path: String) -> Script:
	return load(path) as Script


func _floor() -> void:
	var ground: StaticBody3D = StaticBody3D.new()
	var shape: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(60.0, 1.0, 60.0)
	shape.shape = box
	ground.add_child(shape)
	ground.position = Vector3(0.0, -0.5, 0.0)
	add_child_autofree(ground)


func _drop(model: String, at: Vector3, bullet: Vector3, simulate: bool, crouched: bool = false) -> Node3D:
	var visual: Node3D = (load("res://assets/models/characters/%s.glb" % model) as PackedScene).instantiate() as Node3D
	visual.position = at
	add_child_autofree(visual)
	if crouched:
		var skel: Skeleton3D = visual.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
		for side: String in ["L", "R"]:
			_turn(skel, "Thigh_" + side, 80.0)
			_turn(skel, "Shin_" + side, -110.0)
	var maker: Node = _script("res://scripts/world/RagdollBody.cs").call("new") as Node
	autofree(maker)
	var body: Node3D = maker.call("DebugDrop", self, visual, bullet, simulate) as Node3D
	autofree(body)
	visual.visible = false
	return body


# bends a bone about the standing body's sideways axis
func _turn(skel: Skeleton3D, bone: String, degrees: float) -> void:
	var id: int = skel.find_bone(bone)
	var parent: Quaternion = skel.get_bone_global_rest(skel.get_bone_parent(id)).basis.get_rotation_quaternion()
	var rest: Quaternion = skel.get_bone_rest(id).basis.get_rotation_quaternion()
	skel.set_bone_pose_rotation(id, parent.inverse() * Quaternion(Vector3.RIGHT, deg_to_rad(degrees)) * parent * rest)


# a propped body is nudged on twice at most, so a fall ends within three time limits
func _rest(bodies: Array[Node3D]) -> void:
	for f: int in 25:
		await wait_physics_frames(30)
		if not bodies.any(func(b: Node3D) -> bool: return b.get("Active") as bool):
			return


func _bone(body: Node3D, bone: String) -> Transform3D:
	var skel: Skeleton3D = body.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	return skel.global_transform * skel.get_bone_global_pose(skel.find_bone(bone))


# how far a joint is closed from its rest: positive the way it bends, negative when it is bent backwards
func _closed(body: Node3D, upper: String, lower: String, toward: Vector3) -> float:
	var skel: Skeleton3D = body.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var u: int = skel.find_bone(upper)
	var l: int = skel.find_bone(lower)
	var rest_turn: Quaternion = (skel.get_bone_global_rest(u).basis.inverse() * skel.get_bone_global_rest(l).basis).get_rotation_quaternion()
	var turn: Quaternion = (skel.get_bone_global_pose(u).basis.inverse() * skel.get_bone_global_pose(l).basis).get_rotation_quaternion()
	var limb: Vector3 = skel.get_bone_global_rest(l).basis.y.normalized()
	var axis: Vector3 = (skel.get_bone_global_rest(u).basis.inverse() * limb.cross(toward)).normalized()
	var delta: Quaternion = (turn * rest_turn.inverse()).normalized()
	if delta.w < 0.0:
		delta = -delta
	return rad_to_deg(2.0 * atan2(Vector3(delta.x, delta.y, delta.z).dot(axis), delta.w))


func _check(body: Node3D, label: String) -> void:
	assert_false(body.get("Active") as bool, label + " came to rest")
	assert_eq(body.find_children("*", "RigidBody3D", true, false).filter(func(n: Node) -> bool: return not n.is_queued_for_deletion()).size(), 0, label + " has no physics left")
	assert_lt(_bone(body, "Hips").origin.y, 0.6, label + " hips are down") # standing they are at 0.8
	assert_lt(_bone(body, "Head").origin.y, 0.7, label + " head is down")
	for part: String in PARTS:
		assert_gt(_bone(body, part).origin.y, -0.06, "%s %s is above the floor" % [label, part])
	for s: String in ["L", "R"]:
		assert_between(_closed(body, "Thigh_" + s, "Shin_" + s, Vector3.BACK), -12.0, 150.0, "%s knee %s" % [label, s])
		assert_between(_closed(body, "Arm_" + s, "Forearm_" + s, Vector3.FORWARD), -12.0, 155.0, "%s elbow %s" % [label, s])


func test_shot_bodies_fall_and_lie_still() -> void:
	_floor()
	var bodies: Array[Node3D] = []
	for i: int in BODIES.size():
		bodies.append(_drop(BODIES[i], Vector3(i * 4.0, 0.0, 0.0), Vector3(0.0, 0.0, 800.0), true))
	bodies.append(_drop(BODIES[0], Vector3(0.0, 0.0, 8.0), Vector3(700.0, 0.0, 0.0), true, true))
	bodies.append(_drop(BODIES[1], Vector3(8.0, 0.0, 8.0), Vector3.ZERO, true))
	await _rest(bodies)
	for i: int in bodies.size():
		_check(bodies[i], (BODIES[i] if i < BODIES.size() else ["crouched", "bled out"][i - BODIES.size()]) as String)
	# shot from the front, a body falls backwards, away from the shooter
	assert_gt(_bone(bodies[0], "Chest").origin.z, 0.2, "it fell away from the shot")


func test_a_body_beyond_the_limit_lies_down_at_once() -> void:
	_floor()
	var body: Node3D = _drop(BODIES[0], Vector3.ZERO, Vector3(0.0, 0.0, 800.0), false)
	await wait_physics_frames(2)
	_check(body, "slumped")


func test_a_placeholder_capsule_tips_over() -> void:
	_floor()
	var visual: Node3D = Node3D.new()
	var mesh: MeshInstance3D = MeshInstance3D.new()
	mesh.mesh = CapsuleMesh.new()
	mesh.position.y = 0.85
	visual.add_child(mesh)
	add_child_autofree(visual)
	var maker: Node = _script("res://scripts/world/RagdollBody.cs").call("new") as Node
	autofree(maker)
	var body: Node3D = maker.call("DebugDrop", self, visual, Vector3.ZERO, true) as Node3D
	autofree(body)
	await _rest([body])
	assert_false(body.get("Active") as bool, "came to rest")
	assert_lt((body.get("Chest") as Vector3).y, 0.4, "lies on its side")
	assert_eq(body.find_children("*", "MeshInstance3D", true, false).size(), 1, "keeps its mesh")
