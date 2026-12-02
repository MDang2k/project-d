extends SceneTree

# One picture of the player in every state the character rebuild is checked in (design doc "Checks at every step").
#   godot --path . --resolution 640x360 -s res://tools/dev/check_sheet.gd -- --nosave --out=<sheet.png> [--close]
# --close frames the left elbow and shoulder instead of the whole figure.

const COLUMNS: int = 4
const LEFT: Vector3 = Vector3(-2.9, 1.35, -0.3)
const RIGHT: Vector3 = Vector3(2.9, 1.35, -0.3)
const FRONT_LEFT: Vector3 = Vector3(-2.2, 1.5, -2.3)

# [label, view ("eyes" or a camera offset), held input actions, stance, pitch degrees, frames to wait]
var steps: Array = [
	["hold hip", "eyes", [], 0, 0.0, 60],
	["hold aim", "eyes", ["aim"], 0, 0.0, 60],
	["hip left side", LEFT, [], 0, 0.0, 60],
	["hip right side", RIGHT, [], 0, 0.0, 20],
	["aim left side", LEFT, ["aim"], 0, 0.0, 60],
	["aim right side", RIGHT, ["aim"], 0, 0.0, 20],
	["idle", FRONT_LEFT, [], 0, 0.0, 60],
	["walk", FRONT_LEFT, ["move_forward"], 0, 0.0, 55],
	["sprint", FRONT_LEFT, ["move_forward", "sprint"], 0, 0.0, 60],
	["crouch", FRONT_LEFT, [], 1, 0.0, 90],
	["crouch moving", FRONT_LEFT, ["move_forward"], 1, 0.0, 70],
	["prone", FRONT_LEFT, [], 2, 0.0, 150],
	["looking down 60", "eyes", [], 0, -60.0, 120],
	["looking up 60", FRONT_LEFT, [], 0, 60.0, 60],
	["lean left", FRONT_LEFT, ["lean_left"], 0, 0.0, 60],
	["reload", LEFT, ["reload"], 0, 0.0, 70],
]

# close-ups: the view is the offset from the left elbow
var close_steps: Array = [
	["hip, from outside", Vector3(-0.85, 0.15, -0.35), [], 0, 0.0, 60],
	["hip, from front", Vector3(-0.25, 0.05, -0.95), [], 0, 0.0, 20],
	["aim, from outside", Vector3(-0.85, 0.15, -0.35), ["aim"], 0, 0.0, 60],
	["aim, from behind", Vector3(-0.45, 0.35, 0.8), ["aim"], 0, 0.0, 20],
	["reload", Vector3(-0.85, 0.15, -0.35), ["reload"], 0, 0.0, 70],
	["looking up 60", Vector3(-0.85, 0.15, -0.35), [], 0, 60.0, 90],
	["prone", Vector3(-0.8, 0.5, -0.5), [], 2, 0.0, 150],
	["crouch", Vector3(-0.85, 0.15, -0.35), [], 1, 0.0, 90],
]
var elbow: BoneAttachment3D
var player: Node3D
var body: Node
var eyes: Camera3D
var outside: Camera3D
var label: Label
var tiles: Array[Image] = []
var index: int = -1
var waited: int = 0
var out: String = ""

func _initialize() -> void:
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--out="):
			out = argument.substr(6)
		elif argument == "--close":
			steps = close_steps
	var world: Node3D = Node3D.new()
	root.add_child(world)
	var env: WorldEnvironment = WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.55, 0.6, 0.66)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.85, 0.85, 0.9)
	env.environment.ambient_light_energy = 0.8
	world.add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, 140, 0)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	world.add_child(sun)
	var floor_body: StaticBody3D = StaticBody3D.new()
	var shape: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(80, 1, 80)
	shape.shape = box
	floor_body.add_child(shape)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: BoxMesh = BoxMesh.new()
	plane.size = box.size
	ground.mesh = plane
	var paint: StandardMaterial3D = StandardMaterial3D.new()
	paint.albedo_color = Color(0.32, 0.34, 0.3)
	ground.material_override = paint
	floor_body.add_child(ground)
	floor_body.position = Vector3(0, -0.5, 0)
	world.add_child(floor_body)
	player = (load("res://scenes/player/player.tscn") as PackedScene).instantiate() as Node3D
	world.add_child(player)
	outside = Camera3D.new()
	outside.fov = 45
	world.add_child(outside)
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 100
	root.add_child(layer)
	label = Label.new()
	label.position = Vector2(8, 4)
	label.add_theme_font_size_override("font_size", 22)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 6)
	layer.add_child(label)

func _release() -> void:
	for action: String in ["aim", "move_forward", "sprint", "lean_left", "reload", "crouch", "prone"]:
		# releasing a key that is not down still counts as a release, and releasing crouch toggles it
		if Input.is_action_pressed(action):
			Input.action_release(action)

# the character is judged, not the HUD
func _hide_layers(node: Node) -> void:
	if node is CanvasLayer and (node as CanvasLayer) != label.get_parent():
		(node as CanvasLayer).visible = false
	for child: Node in node.get_children():
		_hide_layers(child)

func _begin() -> void:
	var step: Array = steps[index]
	_release()
	player.call("DebugTeleport", Vector3(0, 0.02, 0))
	# stand up, then crouch or go prone the way the keys do it (see _process)
	player.call("DebugSetStance", 0)
	player.call("DebugSetPitchDeg", step[4])
	for action: String in step[2]:
		Input.action_press(action)
	label.text = step[0]
	var from_eyes: bool = step[1] is String
	body.call("ShowHead", not from_eyes)
	if from_eyes:
		eyes.current = true
	else:
		outside.current = true

func _process(_delta: float) -> bool:
	if body == null:
		waited += 1
		if waited < 20:
			return false
		body = player.get_node("Body")
		elbow = BoneAttachment3D.new()
		elbow.bone_name = "Forearm_L"
		(player.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D).add_child(elbow)
		eyes = root.get_camera_3d()
		index = 0
		waited = 0
		_begin()
		return false
	var step: Array = steps[index]
	var frames: int = step[5]
	var wanted: int = step[3]
	if wanted != 0 and waited == 1:
		Input.action_press("crouch" if wanted == 1 else "prone")
	elif wanted != 0 and waited == 3:
		Input.action_release("crouch" if wanted == 1 else "prone")
	_hide_layers(root)
	if not (step[1] is String):
		var stance: int = step[3]
		var offset: Vector3 = step[1]
		var middle: Vector3 = player.global_position + Vector3(0, 1.0 if stance == 0 else 0.6, 0)
		var from: Vector3 = player.global_position + player.global_basis * offset
		if steps == close_steps:
			middle = elbow.global_position
			from = middle + player.global_basis * offset
		outside.look_at_from_position(from, middle, Vector3.UP)
	waited += 1
	if waited < frames:
		return false
	tiles.append(root.get_texture().get_image())
	index += 1
	waited = 0
	if index < steps.size():
		_begin()
		return false
	_release()
	var size: Vector2i = tiles[0].get_size()
	var rows: int = ceili(float(tiles.size()) / COLUMNS)
	var sheet: Image = Image.create(size.x * COLUMNS, size.y * rows, false, tiles[0].get_format())
	for i: int in tiles.size():
		sheet.blit_rect(tiles[i], Rect2i(Vector2i.ZERO, size), Vector2i(size.x * (i % COLUMNS), size.y * (i / COLUMNS)))
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	sheet.save_png(out)
	print("SHEET ", tiles.size(), " ", out)
	return true
