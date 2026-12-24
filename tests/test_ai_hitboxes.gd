extends GutTest

# A bot's hitboxes have to be where its body is seen, in every stance. A ray is shot through the middle of a visible
# part, straight down when lying and from the front otherwise; the first hitbox struck must be that part.

const BODIES: Array[String] = ["player_body", "boxes_body_soviet", "boss_vogt_boxy", "boss_mattes", "soldier_allied_rifleman", "soldier_bandenfuehrer"]


func _script(path: String) -> Script:
	return load(path) as Script


func _body(model: String, at: Vector3) -> Node3D:
	var bot: Node3D = Node3D.new()
	bot.position = at
	var health: Node = _script("res://scripts/health/HealthComponent.cs").call("new") as Node
	var rig: Node3D = _script("res://scripts/ai/AiBodyRig.cs").call("new") as Node3D
	var boxes: Node3D = Node3D.new()
	rig.name = "BodyVisual"
	bot.add_child(health)
	bot.add_child(rig)
	bot.add_child(boxes)
	rig.add_child((load("res://assets/models/characters/%s.glb" % model) as PackedScene).instantiate())
	rig.call("SetSkeleton", _skeleton(bot), Transform3D.IDENTITY, Transform3D.IDENTITY)
	add_child_autofree(bot)
	rig.call("BuildHitboxes", boxes, health)
	return bot


func _skeleton(bot: Node3D) -> Skeleton3D:
	return bot.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D


func _struck(at: Vector3, from: Vector3) -> String:
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(at + from, at - from)
	q.collide_with_areas = true
	q.collide_with_bodies = false
	var hit: Dictionary = get_tree().root.world_3d.direct_space_state.intersect_ray(q)
	return "nothing" if hit.is_empty() else str((hit["collider"] as Node).name)


func _joint(bot: Node3D, bone: String) -> Vector3:
	var skel: Skeleton3D = _skeleton(bot)
	return skel.global_transform * skel.get_bone_global_pose(skel.find_bone(bone)).origin


# where the middle of the head mesh is, carried by the head bone
func _head(bot: Node3D) -> Vector3:
	var skel: Skeleton3D = _skeleton(bot)
	var id: int = skel.find_bone("Head")
	var rest: Transform3D = skel.get_bone_global_rest(id)
	var middle: float = 1.71 if skel.find_bone("Neck") < 0 else rest.origin.y + 0.15
	return skel.global_transform * skel.get_bone_global_pose(id) * (rest.affine_inverse() * Vector3(0.0, middle, rest.origin.z))


func _check(bot: Node3D, stance: float, label: String) -> void:
	var from: Vector3 = Vector3.UP if stance < 0.5 else Vector3.FORWARD
	assert_string_starts_with(_struck(_head(bot), from), "HitboxHead")
	for side: String in ["Left", "Right"]:
		var s: String = side.left(1)
		var knee: Vector3 = _joint(bot, "Shin_" + s)
		var shin: String = _struck((knee + _joint(bot, "Foot_" + s)) * 0.5, from)
		assert_true(shin.begins_with("Hitbox%sLeg" % side), "%s, stance %.2f: %s shin struck %s" % [label, stance, side, shin])
		var thigh: String = _struck((knee + _joint(bot, "Thigh_" + s)) * 0.5, from)
		assert_true(thigh.begins_with("Hitbox%sLeg" % side), "%s, stance %.2f: %s thigh struck %s" % [label, stance, side, thigh])


func test_hitboxes_sit_on_the_visible_body() -> void:
	var bots: Array[Node3D] = []
	for i: int in BODIES.size():
		bots.append(_body(BODIES[i], Vector3(i * 4.0, 0.0, 0.0)))
	for stance: float in [1.0, 0.65, 0.35]:
		for i: int in 60:
			for bot: Node3D in bots:
				bot.get_node("BodyVisual").call("DebugStandStep", 1.0 / 60.0, stance)
			await get_tree().physics_frame
		await get_tree().process_frame
		await get_tree().physics_frame
		for i: int in bots.size():
			_check(bots[i], stance, BODIES[i])


func test_a_spawned_bot_gets_hitboxes_on_its_bones() -> void:
	var bot: Node3D = _script("res://scripts/ai/AiHuman.cs").call("new") as Node3D
	add_child_autofree(bot)
	bot.set_physics_process(false)
	for i: int in 60:
		bot.get_node("BodyVisual").call("DebugStandStep", 1.0 / 60.0, 0.35)
		await get_tree().physics_frame
	await get_tree().process_frame
	await get_tree().physics_frame
	_check(bot, 0.35, "looter")


# what other bots see and aim at, and what a grenade's cover check uses
func test_a_lying_bot_is_aimed_at_where_it_lies() -> void:
	var bot: Node3D = _script("res://scripts/ai/AiHuman.cs").call("new") as Node3D
	add_child_autofree(bot)
	bot.set_physics_process(false)
	for stance: float in [1.0, 0.35]:
		for i: int in 60:
			bot.get_node("BodyVisual").call("DebugStandStep", 1.0 / 60.0, stance)
			await get_tree().physics_frame
		await get_tree().process_frame
		await get_tree().physics_frame
		var points: PackedVector3Array = bot.call("BodyPoints") as PackedVector3Array
		assert_eq(points.size(), 3)
		assert_almost_eq(points[0], _head(bot), Vector3.ONE * 0.05, "stance %.2f: head" % stance)
		var torso: Vector3 = (_joint(bot, "Head") + _joint(bot, "Hips")) * 0.5
		assert_almost_eq(points[1], torso, Vector3.ONE * 0.15, "stance %.2f: torso" % stance)
		var knees: Vector3 = (_joint(bot, "Shin_L") + _joint(bot, "Shin_R")) * 0.5
		assert_almost_eq(points[2], knees, Vector3.ONE * 0.15, "stance %.2f: legs" % stance)
