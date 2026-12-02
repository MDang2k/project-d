# Character rebuild: smooth limbs

Date: 2026-11-29

Status: **body, head and uniform texture built and approved by the designer (2026-11-30). Gear is made separately; the first-person hold is still to do. Not committed.** Build plan: `docs/superpowers/plans/2026-11-29-character-rebuild-allied.md`. Follows asset pipeline decision 9 (`asset-pipeline-art-direction-design.md`).

> **Revised 2026-11-29:** the designer chose to match a BattleBit character and first-person hold. Where this document and the section "Revision: match the reference" at the end disagree, the revision holds.

## Intent

The characters should look like the designer's BattleBit-style reference: connected joints and limbs that bend smoothly, while staying low-poly and blocky. The stiff overlapping boxes gap at the shoulder and elbow in the gun hold.

## Goals

- Each arm is one surface from the shoulder to the wrist, each leg one from the hip to the ankle, with weights blended at the elbow and knee.
- No gap, collapse or pinch at elbow, wrist or knee in any check picture; the shoulder and hip overlaps stay hidden in the check pictures.
- The designer's posed gun hold keeps working unchanged.
- The Allied character is approved before any other character is touched.

## Non-goals

- Vests, helmets, visors and pouches (a later pass).
- Finger bones, new animations, a new face, hitbox changes.
- Weapon model changes.

## Anti-goals

- A smoother character that loses the blocky BattleBit look (rounded blobs, tube limbs).
- A step approved from a Blender still alone that then fails in motion in the game.

## Approaches

| Approach | Trade-off | |
|---|---|---|
| A. One continuous body | Closest to the reference, including the shoulder; shoulders are the hardest to weight and may fold badly in extreme gun poses. | Not picked |
| **B. Smooth limbs on a separate torso** | Elbows and knees bend smoothly and nothing folds badly; the shoulder and hip are hidden overlaps, not blends. | **Picked by the designer** |
| C. Rounder boxes with joint fillers | No blending, which was asked for. | Dropped |

## Decided with the designer

- Blended joints replace the rigid-box rule (2026-11-29).
- Approach B.
- Allied first; every other body and outfit is rebuilt afterwards.
- Every step is checked with the gun hold and with animation.

## Design (Claude's calls; correct any)

- **Shape:** limbs have a rounded-square cross-section (8 sides) and keep today's slim proportions, joint positions and height. Elbow and knee get three edge loops each, weighted to the two bones either side. Body about 1,500-3,000 triangles; body plus outfit within the 6,000-10,000 budget.
- **Joints stay where they are today**, so the posed gun hold, the grip markers and the palm points carry over without re-posing.
- **Shoulder:** the shoulder cap belongs to the torso side (shoulder bone), the upper arm has a rounded top that sits inside it. The hip works the same way with the pelvis.
- **Forearm twist:** one twist bone per forearm so a turned wrist does not pinch. The game's hand code already drives it.
- **Hands (designer decision 2026-11-29):** a plain block, with no separate thumb or curl. Rigid on the hand bone; gloves are the same block, thickened.
- **Head:** unchanged; only the neck join is redone.
- **Sources:** the new body is modelled slim in its own `.blend`; export-time slimming (`tools/slim.py`) stays only for files not yet rebuilt and is removed when the last one is.
- **Outfits:** the designer's method stays: copy the body faces, thicken them. Copies carry the body's weights.
- **Textures:** the new mesh needs a new layout, so body and outfit pixel-art textures are repainted in the same style.

## Checks at every step

A sheet of pictures taken **in the game**, compared with the previous step:

1. Posed gun hold, hip and aim: first person and from both sides.
2. Idle, walk, sprint, crouch (still and moving), prone.
3. Looking up and down, leaning, a reload.

Plus automatic checks: every vertex's weights sum to 1 with at most two bones; triangle count; the palm marker test. A step is done when the designer approves its sheet.

## Build order

0. Put the designer's newest pose into the game (gun position, eye distance when aiming, right-hand angles) and take the first sheet with today's boxes as the "before". Gun position and eye distance are player settings, so they change for every weapon; the hand angles are the AK's.
1. Left arm: smooth limb, elbow blend, forearm twist.
2. Right arm and both shoulders.
3. Hands.
4. Legs and hips, then torso and neck.
5. Body textures.
6. Allied outfit (jacket, trousers, boots, gloves, armband).
7. Designer approves the Allied character.
8. Rollout to the Soviet player outfit, the AI outfit pieces and the looters: planned separately after step 7. Until then those keep the boxes.

Steps 1-4 are judged on shape and movement in flat colour.

## Left to the builder

Vertex placement and weights, how the check sheet is produced, script layout.

## Revision: match the reference (designer decision 2026-11-29)

The designer showed a BattleBit character (front view) and a first-person hold, and chose to match them, replacing the 20% slimming.

**Proportions**, measured off the front view with the figure scaled to 1.80 m (approximate):

| Part | Size |
|---|---|
| Torso width / depth | 44 cm at the chest, 47 cm across the shoulders / 25 cm |
| Shoulder joints | 27 cm each side of the middle |
| Arm (shoulder to wrist) | 62 cm; upper 16 cm thick, forearm 14 cm |
| Hand | a block 17 cm long, 13 cm across, 10 cm thick |
| Leg | thigh 21 cm wide, shin 19 cm; hips 11 cm each side |
| Boot | 17 cm wide, 19 cm tall |
| Head | 27 cm wide, height as before |

**Changes to this design**

- Limbs have a squarer cross-section (corners only chamfered), still blended at elbow and knee.
- Joints move to the new proportions; the palm points move out with the thicker hand, and the hold is adjusted afterwards.
- Gear is now part of this work: flak vest with pouches, belt, cap, knee pads, boots, block gloves.
- Textures: pixel camouflage and a painted face. **Period kit (Claude's call, 1970 setting):** the reference's shapes and bulk, not its plate carrier or digital camouflage.
- The first-person hold is reframed toward the second reference (gun larger and closer, forearm in from the lower left).

**Order:** proportions in flat colour, then gear, then the first-person hold, then textures, then the designer's approval. Each step keeps the picture-sheet check.

**Arms and legs joined to the torso (designer decision 2026-11-30)**

Replaces approach B's hidden overlaps at shoulder and hip: each arm grows out of an armhole in the torso and each leg out of its underside. The seam points and their weights are the same on both sides, so no pose can open them. Shoulders blend half to the chest, hips mostly to the thigh. The parts stay separate meshes (`Body_Torso`, `Body_Arm_*`, `Body_Leg_*`).

**The designer's own shaping (2026-11-30, edited in Blender)**

Square, higher shoulders (the shoulder level raised 4 cm and widened 1.5 cm each side); boots set 3.6 cm further back; trouser ends 1 cm higher; neck thicker at the base (17 cm) and slightly narrower at the top.

**Head (designer decision 2026-11-30)**

A chamfered box (27 cm wide, 30 cm tall) with a textured face and hair, picked from five mock-ups (`checks/head_styles.png`). Built as: the box with all edges chamfered, plus ears. The designer then removed the nose bump and the raised hair layer (2026-11-30), so nose and hair are painted flat. The picture is its own file, `assets/source/characters/head_allied.png` (96 x 28: face, side, back, top), based on the box character's face. This replaces "Head: unchanged" above. Alternatives shown: the plain box (looked like a crate on a chamfered body), jaw and brow, faceted round, box with a field cap (the cap belongs to the gear step).

**Hands and feet joined (designer decision 2026-11-30)**

The hand (slimmed, then put back to its size the same day) grows out of the wrist, which has extra loops so it bends and rolls smoothly. The boot grows out of the trouser leg and blends at the ankle. With the arms and legs already joined, everything below the neck is one closed surface (kept as separate meshes with shared seam points).

**The designer's second shaping (2026-11-30, edited in Blender)**

Narrower legs and boots (about 1 cm less across, depth unchanged), upper arms drawn in toward the body at the shoulder, and a slightly slimmer forearm and hand (hand about 9 cm thick and 12 across). Vertex moves like these are kept in `tools/smooth_allied_shape.json`, written by `tools/carry_shape.py` and applied by the build script; they override the table above where they differ.

**Gear (built 2026-11-30, flat colours)**

`tools/allied_gear.py`, exported as `smooth_outfit_allied.glb`: flak vest (torso faces copied and pushed out) with four chest pouches; web belt with buckle and side pouch; knee pads with straps; boot soles; the Allied light-blue armband on the left arm; a field cap with a peak (hidden from the first-person camera like the head). Colours are Claude's call. Waiting for the designer's approval.

**Uniform texture; small gear painted in (designer decision 2026-11-30)**

Order changed: the body's uniform texture first, gear textures after. Knee pads, their straps, boot soles and the armband are painted on the body instead of being separate pieces; the vest, belt and cap stay modelled. The uniform (`assets/source/characters/uniform_allied.png`, 256 x 160, painted by `tools/paint_uniform.py`; layout in `tools/uniform_layout.py`): pixel-art ERDL camouflage (Claude's call for the period) with collar, placket, pockets, cuffs, armband, strapped knee pads, bloused trousers, laced black boots with soles and dark gloves.

**Approvals (designer, 2026-11-30)**

The body shape, the head and the uniform texture are approved. Gear (vest, belt, cap) is made separately and is not part of this rebuild any more. The flat blockout pieces were taken off the character (2026-11-30); `tools/allied_gear.py` is kept but not called, and there is no `smooth_outfit_allied.glb`.

**Smaller arms (designer, 2026-11-30, edited in Blender)**

Arms and hands scaled to about 80% in all directions, so the forearm is about 5 cm shorter (shoulder to wrist 56.7 cm) and the hand about 10 cm across; this replaces the arm and hand rows of the table. The build moves the wrist joint to the shaped wrist and measures the palm points from the hand, and lays the uniform on the shape before the designer's moves so the painting follows them.

**Hold, second posing (designer, 2026-12-02, posed by hand in Blender)**

Applied from the designer's posed scene (arm bones posed with `pose_by_hand`, then turned back into hand and elbow controls): `ElbowHintLeft`, `AdsElbowHintLeft`, `AdsSupportHandOffset`, `AdsSupportHandTurn` in `player_config.tres` and `PlayerConfig.cs`, and the AK's left grip marker (`GRIP_L_AT/ROT` in `tools/build_ak.py`, in the body and in the handguard part). Not applied: the hip right hand, which the designer's pose put 7.5 cm in front of the pistol grip (the game has one right-hand grip for hip and aim); the aim right elbow (one right elbow hint serves both). The left hand and elbow in game match the designer's pose within 1 cm (the arm is shorter than the pose needs by 7 mm).
