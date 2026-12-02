# Allied Character Rebuild Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Allied player's rigid boxes with smooth, blended limbs, block hands and a rebuilt outfit, approved by the designer step by step.

**Architecture:** A build script makes `smooth_allied.blend` from today's rig (joints at their slimmed positions, plus forearm twist bones); parts are replaced one task at a time, with today's slimmed boxes standing in for the rest, so the game always has a whole character. An exporter writes `smooth_body_allied.glb` / `smooth_outfit_allied.glb`, which `PlayerBody` prefers over the box files. Every task ends with a picture sheet taken in the game.

**Tech Stack:** Blender 5.3 Python (`D:/SteamLibrary/steamapps/common/Blender/blender.exe`), Godot 4.7.2 C# (`D:/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe`), GUT.

**Spec:** `docs/superpowers/specs/art/character-rebuild-design.md`

## Global Constraints

- Approach B: each arm and leg is one surface with blended elbow and knee; the shoulder and hip are hidden overlaps, not blends.
- Joints, height, head and palm markers stay exactly where today's slimmed export puts them.
- Hands are plain blocks, no thumb, rigid on the hand bone.
- Every vertex: weights sum to 1, at most two bones. Body 1,500-3,000 triangles; body plus outfit at most 10,000.
- Only the Allied player changes. Soviet player, AI bodies, outfit pieces and looters keep today's files.
- Each task ends with a check sheet and **stops for the designer's approval** before the next one.
- If the designer has edited a file in the open Blender window: check `bpy.data.is_dirty`, save a copy, carry the edit into the build script, then rebuild.
- Commit only when the designer asks. No new addons.
- After any Godot-visible change: `dotnet build "Project D.csproj"` without warnings, xUnit and GUT pass.

## Review Focus

- Elbow bent past 120 degrees (prone, reload): the inside must not collapse or turn inside out. Pinned by the check sheet's prone and reload tiles and the weight test (Task 2).
- Hand rolled more than 60 degrees (the posed left hand): the wrist must not pinch to a waist. Pinned by the hip hold tiles (Task 2).
- Elbow swung far out while aiming: no hole between shoulder cap and upper arm. Pinned by the aim outside tiles (Task 3).
- Playing the Soviet side, and Allied PMC bots: unchanged and loading. Pinned by `test_player_body_files` (Task 2).
- Aiming and un-aiming, and reloading while aimed: both hands move smoothly, no jump. Pinned by the aim and reload tiles (Task 0).

## Files

| File | Responsibility |
|---|---|
| `tools/dev/check_sheet.gd` (new) | drive the player through the check states in game and write one picture sheet |
| `tools/build_smooth_body.py` (new) | build `assets/source/characters/smooth_allied.blend`: rig, body parts, later outfit |
| `tools/export_smooth.py` (new) | `smooth_allied.blend` to the two `.glb` files |
| `scripts/player/PlayerBody.cs` | prefer the smooth files |
| `scripts/player/Player.cs`, `PlayerConfig.cs`, `data/player/player_config.tres`, `tools/build_ak.py` | the newest pose |
| `tests/test_smoke.gd` | file, weight, bone and palm checks |

---

### Task 0: Newest posed hold into the game

**Files:**
- Modify: `data/player/player_config.tres`, `scripts/player/PlayerConfig.cs`, `scripts/player/Player.cs:1287-1289`, `tools/build_ak.py:520`
- Test: `tests/test_smoke.gd`

**Interfaces:**
- Produces: `[Export] public Quaternion AdsGripHandTurn { get; set; }` on `PlayerConfig`: the firing hand's turn from `GripRight` while aiming, weapon space.

Values (from `hold_pose_ak_slim.blend` as the designer saved it):

| Setting | Value |
|---|---|
| `HeldItemOffset` | `(0.111, -0.22, -0.177)` |
| `AdsEyeRelief` | `0.394` |
| `AdsSupportHandOffset` | `(-0.0237, -0.0026, 0.0072)` |
| `AdsSupportHandTurn` | `(-0.0288, -0.0083, 0.0707, 0.997)` |
| `AdsGripHandTurn` (new) | `(0.0583, -0.0181, 0.0819, 0.9948)` |
| `GRIP_R_ROT` in `build_ak.py` | `(pi/2, radians(-0.1), pi/2)` |

`HeldItemOffset` and `AdsEyeRelief` apply to every weapon; say so when reporting.

- [ ] **Step 1: Write the failing test**

```gdscript
func test_posed_hold_is_in_the_config() -> void:
	var config: Resource = load("res://data/player/player_config.tres")
	assert_almost_eq((config.get("HeldItemOffset") as Vector3).x, 0.111, 0.0005)
	assert_almost_eq(config.get("AdsEyeRelief") as float, 0.394, 0.0005)
	assert_almost_eq((config.get("AdsGripHandTurn") as Quaternion).z, 0.0819, 0.0005)
```

- [ ] **Step 2: Run GUT, expect this test to fail**

Run: `godot --headless --path . -s addons/gut/gut_cmdln.gd -gdir=res://tests -ginclude_subdirs -gexit`
Expected: FAIL in `test_posed_hold_is_in_the_config`

- [ ] **Step 3: Set the values; blend `AdsGripHandTurn` onto `RightHandAction`**

Same blend as the support hand: `Quaternion.Identity.Slerp(turn.Normalized(), support) * weapon.GripRight.Quaternion`, only when no reload clip drives the hand.

- [ ] **Step 4: Rebuild the AK body, import, run all tests**

Run: `blender -b --python tools/build_ak.py -- body`, `godot --headless --path . --import`, then build, xUnit, GUT. Expected: all pass.

- [ ] **Step 5: Confirm in game**

Run `tools/dev/dump_hold_pose.gd` and compare: gun in camera space `(0.111, -0.22, -0.177)` at the hip and eye distance `0.394` aiming, each within 2 mm.

### Task 1: Check sheet from inside the game

**Files:**
- Create: `tools/dev/check_sheet.gd`

**Interfaces:**
- Produces: `godot --path . --resolution 640x360 -s res://tools/dev/check_sheet.gd -- --nosave --out=<png>`; prints `SHEET <tiles> <path>`. Sheets go to `assets/source/characters/checks/<nn>_<name>.png` (not committed).

Tiles, each labelled:

| Group | Tiles |
|---|---|
| Hold | first person hip, first person aim, left and right side hip, left and right side aim |
| Motion (seen from front-left) | idle, walk, sprint, crouch, crouch moving, prone |
| Poses | looking down 60, looking up 60, lean left, reload mid-way |

Drive it with the input actions (`aim`, `move_forward`, `sprint`, `reload`, `lean_left`) and `DebugSetStance(0|1|2)`, `DebugSetPitchDeg(deg)`; for outside tiles call the body's `ShowHead(true)` and use a second camera. Compose tiles with `Image.blit_rect`.

- [ ] **Step 1: Write the script**
- [ ] **Step 2: Run it**: expected output `SHEET 16 ...`
- [ ] **Step 3: Save `00_boxes.png`** as the "before", send it to the designer.

### Task 2: New body file and the left arm

**Files:**
- Create: `tools/build_smooth_body.py`, `tools/export_smooth.py`
- Modify: `scripts/player/PlayerBody.cs` (`LoadModelSkeleton`)
- Test: `tests/test_smoke.gd`

**Interfaces:**
- Consumes: `tools/slim.py` (`original_bones`, `slim_meshes`, `slim_rig`), source `outfit_allied_solidify.blend`.
- Produces: `assets/source/characters/smooth_allied.blend` with armature `Rig` (today's 19 bones at slimmed positions plus `ForearmTwist_L`, `ForearmTwist_R`: parent `Forearm_x`, head at mid-forearm, tail at the wrist, same roll), body meshes named `Body_<Part>` and `HeadMesh`, outfit meshes named `Allied_<Part>`; all skinned with vertex groups.
- Produces: `assets/models/characters/smooth_body_allied.glb` (with `Palm_L`, `Palm_R`) and, once outfit meshes exist, `smooth_outfit_allied.glb`.
- `PlayerBody` loads `smooth_body_<side>` when it exists, with `smooth_outfit_<side>` if that exists too (no outfit otherwise), else today's `boxes_*`, else the legacy files.

Arm construction (used again by Tasks 3 and 5):

- Cross-section: 8 vertices, half sizes `a`, `b`: `(±a, ±0.7b)`, `(±0.7a, ±b)`. `a` and `b` per segment are the largest extents across the bone of today's slimmed box for that segment.
- Elbow: three rings at -45, 0 and +45 mm along the limb from the joint, weights toward the forearm 0.1, 0.5, 0.9.
- Forearm: ring at the middle 1.0 `Forearm`, ring at three quarters 0.5 `Forearm` / 0.5 `ForearmTwist`, wrist ring 1.0 `ForearmTwist`.
- Everything not yet rebuilt: today's slimmed box, 1.0 on its bone.
- Flat colour until Task 6.

- [ ] **Step 1: Write the failing tests**

```gdscript
const SMOOTH_BODY: String = "res://assets/models/characters/smooth_body_allied.glb"

func test_player_body_files() -> void:
	assert_true(ResourceLoader.exists(SMOOTH_BODY))
	for name: String in ["boxes_body_soviet", "boxes_outfit_soviet", "boxes_body_allied"]:
		assert_true(ResourceLoader.exists("res://assets/models/characters/%s.glb" % name), name)

func test_smooth_body_weights() -> void:
	var model: Node = (load(SMOOTH_BODY) as PackedScene).instantiate()
	var triangles: int = 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: ArrayMesh = (node as MeshInstance3D).mesh as ArrayMesh
		for surface: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(surface)
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var vertices: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			var per: int = weights.size() / vertices
			triangles += (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			for v: int in vertices:
				var total: float = 0.0
				var used: int = 0
				for i: int in per:
					total += weights[v * per + i]
					used += 1 if weights[v * per + i] > 0.001 else 0
				assert_almost_eq(total, 1.0, 0.01)
				assert_lte(used, 2)
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	assert_gt(skeleton.find_bone("ForearmTwist_L"), -1)
	assert_gt(skeleton.find_bone("ForearmTwist_R"), -1)
	assert_between(triangles, 400, 3000)
	model.free()
```

Also add `"smooth_body_allied"` to the list in `test_palm_markers_face_the_palm_side`.

- [ ] **Step 2: Run GUT, expect both new tests to fail** (no file)
- [ ] **Step 3: Write `build_smooth_body.py` and `export_smooth.py`; change `PlayerBody`**
- [ ] **Step 4: Build, export, import, run all tests**: expected pass. Rest check: every joint within 1 mm of `boxes_body_allied.glb`'s.
- [ ] **Step 5: Check sheet `02_left_arm.png`**; open `smooth_allied.blend` in the designer's Blender window; **stop for approval**.

### Task 3: Right arm and shoulders

**Files:** Modify `tools/build_smooth_body.py`; re-export.

- Right arm built as the left, mirrored.
- Shoulder: a cap on each side of the torso, 1.0 on `Shoulder_x`; each upper arm gets a top ring 40 mm above the joint along the bone, scaled to 0.8, 1.0 on `Arm_x`, sitting inside the cap.

- [ ] **Step 1: Build, export, import, run all tests**
- [ ] **Step 2: Check sheet `03_arms.png`**; look for a hole at the shoulder in both aim outside tiles; **stop for approval**.

### Task 4: Block hands

**Files:** Modify `tools/build_smooth_body.py`; re-export.

- Each hand is one box, 1.0 on `Hand_x`: width and thickness of today's slimmed palm box without the thumb, from the wrist to today's fingertip.
- Palm markers unchanged.

- [ ] **Step 1: Build, export, import, run all tests** (the palm test must still pass)
- [ ] **Step 2: Check sheet `04_hands.png`**; **stop for approval**.

### Task 5: Legs, hips, torso and neck

**Files:** Modify `tools/build_smooth_body.py`; re-export.

- Legs: as the arm; knee rings at -45, 0, +45 mm with weights toward the shin 0.1, 0.5, 0.9; each thigh has a top ring 50 mm above the hip joint, 1.0 on `Thigh_x`, inside the pelvis.
- Torso: one surface from hips to chest, rings blended at the `Spine` and `Chest` joints (-60 mm, joint, +60 mm; weights toward the upper bone 0.1, 0.5, 0.9), rounded-square section from today's slimmed boxes.
- Neck 1.0 on `Neck`; head mesh unchanged.
- Feet: today's slimmed boxes.

- [ ] **Step 1: Build, export, import, run all tests**; raise the test's lower triangle bound to 1500
- [ ] **Step 2: Check sheet `05_body.png`** (watch walk, crouch, prone, foot placement); **stop for approval**.

### Task 6: Body textures

**Files:** Modify `tools/build_smooth_body.py` (UVs, painting with `tools/outfit_lib.py` helpers); create `assets/source/characters/smooth_allied_body_tex.png`; copy to `assets/textures/characters/`.

- About 110 texels per metre, nearest filtering. The head keeps today's face texture and UVs.

- [ ] **Step 1: Layout and paint; build, export, import, run all tests**
- [ ] **Step 2: Check sheet `06_textures.png`**; **stop for approval**.

### Task 7: Allied outfit

**Files:** Modify `tools/build_smooth_body.py` (outfit parts), `tools/export_smooth.py` (outfit file), `tests/test_smoke.gd`; create `smooth_allied_outfit_tex.png`.

- The designer's method: copy the body faces each garment covers, extrude hems, collar, cuffs and boot shafts, live 5 mm Solidify. Copies keep the body's weights.
- Parts as today: jacket with collar and sleeves, trousers, boots, gloves (block hands; body hands hidden), blue armband; pockets and seams painted.
- The weight test also covers `smooth_outfit_allied.glb`; body plus outfit at most 10,000 triangles.

- [ ] **Step 1: Extend the weight test to the outfit file, expect failure**
- [ ] **Step 2: Build, export, import, run all tests**
- [ ] **Step 3: Check sheet `07_outfit.png`**; look for body showing through at elbows, knees and shoulders; **stop for approval**.

### Task 8: Lock the Allied character

**Files:** Modify the spec (status), `asset-pipeline-art-direction-design.md` (as built), `README.md` (characters line).

- [ ] **Step 1: Designer playtests** (aim, reload, crouch, prone, look down, both sides of the F3 switch)
- [ ] **Step 2: Update the three documents with what was built and what is still boxes**
- [ ] **Step 3: Ask the designer whether to commit, then plan the rollout to the other characters separately**

---

## Revision 2026-11-29: match the reference (replaces Tasks 3-8)

Spec section "Revision: match the reference". Sheets, tests and approval stops work as above.

### Task R1: Proportions blockout
- `tools/build_smooth_body.py`: joints from an explicit table (no `slim`); meshes `Body_Torso` (one surface, blended at `Spine` and `Chest`), `Body_Neck`, `Body_Arm_L/R`, `Body_Hand_L/R`, `Body_Leg_L/R`, `Body_Boot_L/R`, `HeadMesh` (widened). Flat colours.
- `tools/palm.py`: `add_palm_markers(rig, collection, along, depth)`; smooth body uses along 0.085, depth 0.07.
- `tests/test_smoke.gd`: `test_reference_proportions`.
- Sheet `r1_proportions.png`, posed scene, **stop for approval**.

### Task R2: Gear blocks
Vest with pouches, belt, cap, knee pads, boot shape; flat colours. Sheet, **stop**.

### Task R3: First-person hold
Hand grips, elbows, gun position and eye distance toward the second reference, adjusted with the designer in the posed scene. Sheet, **stop**.

### Task R4: Textures
Period pixel camouflage, face, gear details; `smooth_outfit_allied.glb`. Sheet, **stop**.

### Task R5: Lock the Allied character
As Task 8 above.

