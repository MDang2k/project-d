extends GutTest


func test_smoke() -> void:
	assert_eq(1 + 1, 2)


func test_jolt_selected() -> void:
	var engine: String = ProjectSettings.get_setting("physics/3d/physics_engine")
	assert_eq(engine, "Jolt Physics")


# The arm IK places the wrist from each body's palm markers. The palm point lies on the palm side of the hand, so it
# must be offset away from the marker's own back-of-hand axis (+Y, pipeline spec grip convention).
func test_palm_markers_face_the_palm_side() -> void:
	for body: String in ["boxes_body_allied", "boxes_body_soviet", "player_body", "smooth_body_allied"]:
		var model: Node = (load("res://assets/models/characters/%s.glb" % body) as PackedScene).instantiate()
		for side: String in ["L", "R"]:
			var palm: Node3D = model.find_child("Palm_" + side, true, false) as Node3D
			assert_not_null(palm, "%s Palm_%s" % [body, side])
			if palm != null:
				var along_back: float = palm.transform.origin.dot(palm.transform.basis.y.normalized())
				assert_lt(along_back, -0.03, "%s Palm_%s offset along the back of the hand" % [body, side])
		model.free()


# The designer posed the hold in Blender (2026-11-29); these are the player settings that carry it.
func test_posed_hold_is_in_the_config() -> void:
	var config: Resource = load("res://data/player/player_config.tres")
	assert_almost_eq((config.get("HeldItemOffset") as Vector3).x, 0.111, 0.0005)
	assert_almost_eq(config.get("AdsEyeRelief") as float, 0.394, 0.0005)
	assert_eq(typeof(config.get("AdsGripHandTurn")), TYPE_QUATERNION, "AdsGripHandTurn")
	if typeof(config.get("AdsGripHandTurn")) == TYPE_QUATERNION:
		var turn: Quaternion = config.get("AdsGripHandTurn")
		assert_almost_eq(turn.z, 0.0819, 0.0005)
	# the left hand's aim offset from the designer's second posing (2026-12-02)
	assert_almost_eq((config.get("AdsSupportHandOffset") as Vector3).x, 0.0228, 0.0005)
	assert_almost_eq((config.get("AdsElbowHintLeft") as Vector3).y, -0.3535, 0.0005)
	# the smooth rig's hips rest 0.80 m under the 1.65 m eyes: feet on the floor when standing
	assert_almost_eq(config.get("TorsoToEyeHeight") as float, 0.85, 0.0005)
	# iron sights zoom a little while aiming
	assert_almost_eq(config.get("AdsIronZoom") as float, 1.2, 0.0005)

# --- character rebuild (design doc art/character-rebuild-design.md) ---

const SMOOTH_BODY: String = "res://assets/models/characters/smooth_body_allied.glb"

# the rebuilt Allied body is there, and every file the other sides and bots use still is
func test_player_body_files() -> void:
	assert_true(ResourceLoader.exists(SMOOTH_BODY), SMOOTH_BODY)
	for body: String in ["boxes_body_soviet", "boxes_outfit_soviet", "boxes_body_allied"]:
		assert_true(ResourceLoader.exists("res://assets/models/characters/%s.glb" % body), body)

# blended joints: at most two bones a vertex, weights summing to one, forearm twist bones, within budget
func test_smooth_body_weights() -> void:
	if not ResourceLoader.exists(SMOOTH_BODY):
		fail_test("no " + SMOOTH_BODY)
		return
	var model: Node = (load(SMOOTH_BODY) as PackedScene).instantiate()
	var triangles: int = 0
	var bad_sum: int = 0
	var too_many: int = 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for surface: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(surface)
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var per: int = weights.size() / points.size()
			triangles += indices.size() / 3
			for v: int in points.size():
				var total: float = 0.0
				var used: int = 0
				for i: int in per:
					total += weights[v * per + i]
					used += 1 if weights[v * per + i] > 0.001 else 0
				bad_sum += 1 if absf(total - 1.0) > 0.01 else 0
				too_many += 1 if used > 2 else 0
	assert_eq(bad_sum, 0, "vertices whose weights do not sum to 1")
	assert_eq(too_many, 0, "vertices with more than two bones")
	assert_between(triangles, 400, 3000, "triangles")
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	# the designer removed the forearm twist bones (2026-12-02): the hand takes the whole wrist roll
	assert_eq(skeleton.find_bone("ForearmTwist_L"), -1, "ForearmTwist_L")
	assert_eq(skeleton.find_bone("ForearmTwist_R"), -1, "ForearmTwist_R")
	model.free()

# a hand rolled as far as the posed aim (144 degrees) must not pinch the forearm: linear blending shrinks a ring by
# cos(half the angle between its two bones), so the roll has to be shared out along elbow, forearm and wrist
func test_rolled_hand_does_not_pinch_the_forearm() -> void:
	var model: Node3D = (load(SMOOTH_BODY) as PackedScene).instantiate() as Node3D
	add_child_autofree(model)
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var hand: int = skeleton.find_bone("Hand_L")
	var elbow: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone("Forearm_L")).origin
	var wrist: Vector3 = skeleton.get_bone_global_rest(hand).origin
	var rolled: Basis = Basis((wrist - elbow).normalized(), deg_to_rad(144.0)) * skeleton.get_bone_global_rest(hand).basis
	var target: Node3D = Node3D.new()
	add_child_autofree(target)
	target.global_transform = skeleton.global_transform * Transform3D(rolled, wrist)
	var script: Resource = load("res://scripts/player/HandPoseModifier.cs")
	var made: Variant = script.call("new")
	var hands: Node = made
	skeleton.add_child(hands)
	hands.set("ForearmTwistShare", (load("res://data/player/player_config.tres").get("ForearmTwistShare")))
	var roll_share: Variant = load("res://data/player/player_config.tres").get("ForearmRollShare")
	if typeof(roll_share) == TYPE_FLOAT:
		hands.set("ForearmRollShare", roll_share)
	hands.call("Setup", skeleton, null)
	hands.set("TargetLeft", target)
	var parts: Array[MeshInstance3D] = []
	var binds: Array[Array] = []
	for part: String in ["Body_Arm_L", "Body_Hand_L"]:
		var mesh: MeshInstance3D = model.find_child(part, true, false) as MeshInstance3D
		var attachments: Array[BoneAttachment3D] = []
		for bind: int in mesh.skin.get_bind_count():
			var attachment: BoneAttachment3D = BoneAttachment3D.new()
			var named: String = mesh.skin.get_bind_name(bind)
			attachment.bone_name = named if named != "" else skeleton.get_bone_name(mesh.skin.get_bind_bone(bind))
			skeleton.add_child(attachment)
			attachments.append(attachment)
		parts.append(mesh)
		binds.append(attachments)
	await wait_process_frames(3)
	var rest: PackedVector3Array = PackedVector3Array()
	var posed: PackedVector3Array = PackedVector3Array()
	var inverse: Transform3D = skeleton.global_transform.affine_inverse()
	for p: int in parts.size():
		var arrays: Array = parts[p].mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var per: int = weights.size() / points.size()
		for v: int in points.size():
			var point: Vector3 = Vector3.ZERO
			for i: int in per:
				var weight: float = weights[v * per + i]
				if weight > 0.0:
					var bind: int = bones[v * per + i]
					var attachment: BoneAttachment3D = binds[p][bind]
					point += (inverse * attachment.global_transform * parts[p].skin.get_bind_pose(bind) * points[v]) * weight
			rest.append(points[v])
			posed.append(point)
	var shoulder: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone("Arm_L")).origin
	var along: Vector3 = (wrist - shoulder).normalized()
	var rings: Dictionary = {}
	for v: int in rest.size():
		var key: int = roundi((rest[v] - shoulder).dot(along) * 100.0)
		if not rings.has(key):
			rings[key] = []
		(rings[key] as Array).append(v)
	var thinnest: float = 9.0
	for key: int in rings:
		var list: Array = rings[key]
		if key < 5 or list.size() < 8:
			continue  # the join to the torso is not a ring
		var was: Vector3 = Vector3.ZERO
		var now: Vector3 = Vector3.ZERO
		for v: int in list:
			was += rest[v]
			now += posed[v]
		was /= list.size()
		now /= list.size()
		var before: float = 0.0
		var after: float = 0.0
		for v: int in list:
			before += rest[v].distance_to(was)
			after += posed[v].distance_to(now)
		thinnest = minf(thinnest, after / before)
	# without twist bones the wrist ring takes the whole roll (cos of half the angle: 0.31 at 144 degrees); this only
	# guards against it collapsing further
	assert_gt(thinnest, 0.25, "thinnest ring of the rolled arm, as a share of its rest width")

# the designer's BattleBit-style reference, scaled to 1.80 m (character-rebuild design, revision section)
func test_reference_proportions() -> void:
	var model: Node3D = (load(SMOOTH_BODY) as PackedScene).instantiate() as Node3D
	add_child_autofree(model)
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var at: Callable = func(bone: String) -> Vector3: return skeleton.get_bone_global_rest(skeleton.find_bone(bone)).origin
	var shoulder: Vector3 = at.call("Arm_L")
	var elbow: Vector3 = at.call("Forearm_L")
	var wrist: Vector3 = at.call("Hand_L")
	assert_almost_eq(absf(shoulder.x), 0.27, 0.005, "shoulder joint from the middle")
	assert_almost_eq(shoulder.distance_to(elbow) + elbow.distance_to(wrist), 0.567, 0.008, "arm length")
	var widths: Dictionary = {"Body_Torso": 0.47, "Body_Leg_L": 0.21, "Body_Boot_L": 0.173, "HeadMesh": 0.29}
	for part: String in widths:
		var mesh: MeshInstance3D = model.find_child(part, true, false) as MeshInstance3D
		assert_not_null(mesh, part)
		if mesh != null:
			assert_almost_eq(mesh.mesh.get_aabb().size.x, widths[part] as float, 0.012, part + " width")
	var hand: MeshInstance3D = model.find_child("Body_Hand_L", true, false) as MeshInstance3D
	assert_not_null(hand, "Body_Hand_L")
	if hand != null:
		assert_almost_eq(hand.mesh.get_aabb().size.z, 0.10, 0.008, "hand across")

# the designer: arms and legs are joined to the torso, hands to arms, feet to legs. Welded by position the nine parts
# must be one closed surface,
# and a seam vertex must carry the same weights on both sides so no pose can open it
func test_limbs_are_joined_to_the_torso() -> void:
	var model: Node = (load(SMOOTH_BODY) as PackedScene).instantiate()
	var parent: Dictionary = {}
	var edges: Dictionary = {}
	var weighting: Dictionary = {}
	var torn: int = 0
	var root: Callable = func(key: Vector3) -> Vector3:
		while parent[key] != key:
			key = parent[key]
		return key
	for part: String in ["Body_Torso", "Body_Arm_L", "Body_Arm_R", "Body_Leg_L", "Body_Leg_R", "Body_Hand_L",
			"Body_Hand_R", "Body_Boot_L", "Body_Boot_R"]:
		var mesh: MeshInstance3D = model.find_child(part, true, false) as MeshInstance3D
		var skin: Skin = mesh.skin
		var arrays: Array = mesh.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var per: int = weights.size() / points.size()
		var keys: Array[Vector3] = []
		for v: int in points.size():
			var key: Vector3 = points[v].snapped(Vector3.ONE * 0.0005)
			keys.append(key)
			if not parent.has(key):
				parent[key] = key
			var named: Dictionary = {}
			for i: int in per:
				if weights[v * per + i] > 0.001:
					named[skin.get_bind_name(bones[v * per + i])] = snappedf(weights[v * per + i], 0.01)
			if weighting.has(key) and weighting[key] != named:
				torn += 1
			weighting[key] = named
		for t: int in range(0, indices.size(), 3):
			for i: int in 3:
				var a: Vector3 = keys[indices[t + i]]
				var b: Vector3 = keys[indices[t + (i + 1) % 3]]
				var edge: String = str(a) + str(b) if str(a) < str(b) else str(b) + str(a)
				edges[edge] = (edges.get(edge, 0) as int) + 1
				parent[root.call(a)] = root.call(b)
	var pieces: Dictionary = {}
	for key: Vector3 in parent:
		pieces[root.call(key)] = true
	assert_eq(pieces.size(), 1, "separate pieces")
	assert_eq(edges.values().filter(func(uses: int) -> bool: return uses != 2).size(), 0, "open edges")
	assert_eq(torn, 0, "seam vertices weighted differently on the two sides")
	model.free()

# the designer's choice of head: a chamfered box (no sharp corner at any side) with face and hair painted flat on
# it, no nose bump and no hair layer
func test_head_is_chamfered_and_textured() -> void:
	var model: Node = (load(SMOOTH_BODY) as PackedScene).instantiate()
	var head: MeshInstance3D = model.find_child("HeadMesh", true, false) as MeshInstance3D
	var corners: int = 0
	var box: AABB = head.mesh.get_aabb()
	assert_almost_eq(box.position.z, -0.07, 0.002, "nothing sticks out of the face")
	assert_almost_eq(box.end.y, 1.80, 0.002, "nothing sits on top of the head")
	for surface: int in head.mesh.get_surface_count():
		var material: BaseMaterial3D = head.mesh.surface_get_material(surface) as BaseMaterial3D
		assert_not_null(material.albedo_texture, "head texture")
		for point: Vector3 in (head.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
			corners += 1 if absf(point.x) > 0.125 and absf(point.z - 0.06) > 0.12 else 0
	assert_eq(corners, 0, "square corners on the head")
	model.free()

# the body file holds the body and nothing else: gear is made separately, as outfit files
func test_body_file_holds_only_the_body() -> void:
	var body: Node = (load(SMOOTH_BODY) as PackedScene).instantiate()
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		assert_true(str(node.name).begins_with("Body_") or node.name == &"HeadMesh", "in the body file: " + str(node.name))
	body.free()

# the uniform is a texture on the body: every body part below the neck shows the one uniform picture
func test_body_wears_the_uniform_texture() -> void:
	var model: Node = (load(SMOOTH_BODY) as PackedScene).instantiate()
	for part: String in ["Body_Torso", "Body_Arm_L", "Body_Arm_R", "Body_Hand_L", "Body_Hand_R", "Body_Leg_L",
			"Body_Leg_R", "Body_Boot_L", "Body_Boot_R"]:
		var mesh: MeshInstance3D = model.find_child(part, true, false) as MeshInstance3D
		var material: BaseMaterial3D = mesh.mesh.surface_get_material(0) as BaseMaterial3D
		assert_not_null(material.albedo_texture, part)
		if material.albedo_texture != null:
			assert_string_contains(material.albedo_texture.resource_path, "uniform_allied")
		var outside: int = 0
		for uv: Vector2 in (mesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV] as PackedVector2Array):
			outside += 1 if uv.x < 0.0 or uv.x > 1.0 or uv.y < 0.0 or uv.y > 1.0 else 0
		assert_eq(outside, 0, part + " texture coordinates off the picture")
	model.free()


# worn helmets and vests name a model (ItemData.WornModel) that is skinned to the bodies' bones
func test_worn_gear_models() -> void:
	var skeleton: Skeleton3D = (load("res://assets/models/characters/boxes_body_soviet.glb") as PackedScene).instantiate().find_children("*", "Skeleton3D", true, false)[0]
	autofree(skeleton.owner)
	for id: String in ["steel_helmet_t1", "steel_helmet_t2", "flak_vest_t1", "flak_vest_t2"]:
		var worn: String = load("res://data/items/defs/%s.tres" % id).get("WornModel")
		var path: String = "res://assets/models/gear/%s.glb" % worn
		assert_true(ResourceLoader.exists(path), "%s: %s" % [id, path])
		if not ResourceLoader.exists(path):
			continue
		var model: Node = (load(path) as PackedScene).instantiate()
		for node: Node in model.find_children("*", "MeshInstance3D", true, false):
			var skin: Skin = (node as MeshInstance3D).skin
			for bind: int in skin.get_bind_count():
				assert_true(skeleton.find_bone(skin.get_bind_name(bind)) >= 0, "%s bone %s" % [id, skin.get_bind_name(bind)])
		model.free()
