extends SceneTree

# Writes how the player holds the starting weapon, at the hip and aiming, for tools/build_hold_pose.py.
#   godot --path . -s res://tools/dev/dump_hold_pose.gd -- --nosave --out=<file.json>

var frame: int = 0
var player: Node3D
var skeleton: Skeleton3D
var attachments: Array[BoneAttachment3D] = []
var result: Dictionary = {}

func _initialize() -> void:
	var world: Node3D = Node3D.new()
	root.add_child(world)
	var floor_body: StaticBody3D = StaticBody3D.new()
	var shape: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(40, 1, 40)
	shape.shape = box
	floor_body.add_child(shape)
	floor_body.position = Vector3(0, -0.5, 0)
	world.add_child(floor_body)
	player = (load("res://scenes/player/player.tscn") as PackedScene).instantiate() as Node3D
	world.add_child(player)

func _first(node: Node, type: String, wanted: String) -> Node:
	if node.is_class(type) and (wanted == "" or node.name == wanted):
		return node
	for child: Node in node.get_children():
		var found: Node = _first(child, type, wanted)
		if found != null:
			return found
	return null

func _numbers(t: Transform3D) -> Array[float]:
	# rows of the 3x4 matrix
	return [t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x,
		t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y,
		t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z]

func _snapshot() -> Dictionary:
	var camera: Camera3D = root.get_camera_3d()
	var weapon: Node3D = (_first(player, "Marker3D", "LeftHandAction") as Node3D).get_parent() as Node3D
	var bones: Dictionary = {}
	for attachment: BoneAttachment3D in attachments:
		bones[attachment.bone_name] = _numbers(attachment.global_transform)
	return {
		"bones": bones,
		"skeleton": _numbers(skeleton.global_transform),
		"camera": _numbers(camera.global_transform),
		"fov": camera.fov,
		"weapon": _numbers(weapon.global_transform),
		"grip_right": _numbers((weapon.get_node("RightHandAction") as Node3D).transform),
		"grip_left": _numbers((weapon.get_node("LeftHandAction") as Node3D).transform),
		"elbow_right": _numbers((_first(player, "Marker3D", "ElbowHintRight") as Node3D).global_transform),
		"elbow_left": _numbers((_first(player, "Marker3D", "ElbowHintLeft") as Node3D).global_transform),
	}

func _process(_delta: float) -> bool:
	frame += 1
	if frame == 30:
		skeleton = _first(player, "Skeleton3D", "") as Skeleton3D
		var rest: Dictionary = {}
		for index: int in skeleton.get_bone_count():
			var attachment: BoneAttachment3D = BoneAttachment3D.new()
			attachment.bone_name = skeleton.get_bone_name(index)
			skeleton.add_child(attachment)
			attachments.append(attachment)
			rest[skeleton.get_bone_name(index)] = _numbers(skeleton.get_bone_global_rest(index))
		result["rest"] = rest
		result["palm_left"] = _numbers((skeleton.find_child("Palm_L", true, false) as Node3D).transform)
		result["palm_right"] = _numbers((skeleton.find_child("Palm_R", true, false) as Node3D).transform)
	elif frame == 120:
		result["hip"] = _snapshot()
		Input.action_press("aim")
	elif frame == 220:
		result["aim"] = _snapshot()
		var out: String = ""
		for argument: String in OS.get_cmdline_user_args():
			if argument.begins_with("--out="):
				out = argument.substr(6)
		var file: FileAccess = FileAccess.open(out, FileAccess.WRITE)
		file.store_string(JSON.stringify(result))
		file.close()
		root.get_texture().get_image().save_png(out.get_basename() + "_aim.png")
		print("DUMPED ", out)
		return true
	if frame == 119:
		var out_path: String = ""
		for argument: String in OS.get_cmdline_user_args():
			if argument.begins_with("--out="):
				out_path = argument.substr(6)
		root.get_texture().get_image().save_png(out_path.get_basename() + "_hip.png")
	return false
