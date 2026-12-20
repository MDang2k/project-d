# Terrain, ground and vegetation

Date: 2026-12-18

Status: approved design, not implemented. Decisions from the brainstorm of 2026-12-18. Numbers marked **(tune)**. Choices not stated by the designer are marked **(Claude's call)**. Follows the asset pipeline spec (`docs/superpowers/specs/art/asset-pipeline-art-direction-design.md`), the raid map standard (`docs/superpowers/specs/maps/raid-map-standard-design.md`) and the props common set (`docs/superpowers/specs/art/props-common-set-design.md`). Plant models are made by the model designer (`.claude/agents/model-designer.md`); ground textures come from the designer's reference images; the code is for the build session.

## Intent

- The maps still look like graybox between the props: one noise-tinted ground and cone trees. This spec gives every map real ground (dirt, cobbles, mud, gravel, forest floor) and plants (forests, bushes, grass, fields, reeds), so the zone looks lived-in and then abandoned.
- Plants and ground are **gameplay**, not just looks (designer picked C): tall grass and fields hide you by stance, plants rustle when you push through them, brambles slow you, and footsteps are louder or quieter depending on the ground (designer: yes). This serves the GDD's "information is earned": you read the terrain and listen.
- **Season (designer):** summer across the zone; **autumn near Ewigstein**. Leaves die early around the crystal, so orange and bare trees warn the player before they find a shard or a Wächter. The Hochwald frost-touched grove stays as written (frost on green leaves in summer).
- **Fields have gone wild (Claude's call, designer: your picks):** the zone was evacuated in 1965 and raids are in 1970; nobody farmed for five years. Fields are self-sown rye, thistles and saplings, not neat crops. Small Plünderer vegetable plots near their camps are the only tended ground.

### Non-goals

- Weather, snow, other seasons, day/night changes to plants (night raids only darken them).
- Destructible or cuttable plants; plants bending when walked through (beyond the wind sway).
- Water surfaces and rivers (the Kreuzdorf and Hochwald map specs own them; reeds only grow at their edges here).
- Interiors.

### Anti-goals

- **Hiding that disagrees with what you see.** Everything that hides, rustles or slows is read from the same painted data that draws it. A painted patch of tall grass that draws no grass, or grass that hides nothing, is a bug.
- **Hand painting lost to regeneration.** Once the designer paints a map, regenerating the layout never overwrites the terrain unless asked.
- No draw-call or VRAM blowout on the GTX 1060 target (budgets in section 6).
- No glow, no green on anything Ewigstein-touched (pipeline rule); autumn is orange, brown and bare.

## Approaches

| Option | How | Trade-off |
|---|---|---|
| A. Ground cut into areas | layout `ground[]` patches, one mesh and material each | simplest; hard straight seams, a draw call per patch, no hills |
| B. One ground-id image per map, own shader | generator draws areas into an id image; one blending shader; footsteps read the image | soft edges, one draw call, works for hills later; shader work up front |
| **C. Terrain3D addon (picked by the designer)** | the Terrain3D GDExtension: heights, 32 painted ground textures, GPU-instanced plants, collision, navigation | least code, hand painting in the editor, Hochwald's hills for free; a new addon, and editor painting must coexist with script-generated layouts |

Claude recommended B; the designer picked C and wants to paint the ground by hand. The coexistence problem is solved by the ownership rule (section 1).

## 0. Current state

| Exists | Where | In this design |
|---|---|---|
| Ground is graybox boxes split around cuts (`GrayboxBuilder.Ground`, `GrayboxBuilder.cs` 110-139); a cut's walls are the side faces of those ground boxes, `Terrain()` (141-150) adds only a floor box per cut and mounds as boxes on top; `MapDresser` tints the ground with triplanar noise, and `AddFarGround` (`MapDresser.cs` 290-320) sizes itself from the `Graybox/Geometry/Ground` bodies | `scripts/systems/maps/GrayboxBuilder.cs`, `scripts/world/MapDresser.cs` | the Terrain3D surface replaces the ground boxes; cuts get new wall boxes; the far ground sizes from the terrain (section 1) |
| Layout `terrain[]`: cuts (trenches, tunnels) and mounds with heights | raid map standard | mounds become terrain heights; cuts keep their graybox walls with a terrain hole above them (section 1) |
| `foliage` volumes (`FoliageVolume`, opacity per volume; opacities add up, `PerceptionEnvironment.cs` 17-18); AI sight reads one opacity per body hit and then skips that whole body (`AiHuman.cs` 563-576, used at 647) | `scripts/world/FoliageVolume.cs` | stay for bushes and thickets; bush volumes are also built from placed bushes (section 3) |
| `MapDresser` scatters one MultiMesh of bushes in foliage volumes | `MapDresser.cs` 216 | replaced by real bush models (section 3) |
| Player footsteps: a sound and a `NoiseBus` "footstep" event per step, radius by stance (`Player.cs` 1645-1660; `PlayerConfig` walk 7 m, sprint 16 m); one gravel sound set (`data/audio/sfx.json` "footstep"). **AI play no footstep sound** (their only sounds are shots and the grenade pin) | player code | radius and sound set per ground (section 4) |
| Movement speeds per stance (`MovementModel.cs` 25) | `scripts/systems/MovementModel.cs` | a ground speed multiplier (section 4) |
| Navigation mesh baked synchronously at raid start from the `Geometry` `NavigationRegion3D` (`RaidLevel.cs` 28, 151-160) | `scripts/raid/RaidLevel.cs` | the bake must include the terrain (section 1) |
| Trees: beech and oak (`_01`-`_03`, autumn leaves, each also `_summer`), Scots pine `_01`-`_03` (clump-card leaves with albedo and normal textures), spruce `pine_01`-`_03` (palette, low-poly) | `assets/models/props/vegetation`, `assets/textures/vegetation` | summer becomes the default; the autumn ones become the Ewigstein set (section 5) |
| Layout positions are all on a flat plane at y = 0: a prop's `elevation` and a marker's `height` are above that plane (`MapLayout.cs` 92-93); the Border Strip signals hill stacks props at 4.5 m on mound boxes | `MapLayout.cs` | layout objects keep their heights; the terrain is flattened under them (section 1) |
| Layout `routes` are walking paths for the validator, not roads; no route kind (`MapLayout.cs` 119-127) | layouts | a `surface` only on real roads (section 3) |
| No graphics quality settings exist (only `Benchmark.cs` mentions quality) | | the lightweight terrain shader is the default (section 6) |
| Layout `tree` props and the Border Strip model wiring (`maps/2026-12-18-border-strip-model-wiring-design.md`, in progress; "terrain art" is its non-goal) | layouts, `MapModelPlacer` | single and landmark trees stay layout props; forests are new (section 3) |

## 1. Terrain and who owns it

- **Addon (designer approved by picking C):** Terrain3D v1.1.0 or later (MIT, supports Godot 4.5-4.8, generated C# bindings), copied into `addons/terrain_3d`; entry in `assets/CREDITS.md`. C# uses the typed bindings (`using TokisanGames;`). Verify the bindings build without warnings under `net8.0` with nullable enabled; if they don't, wrap the calls in one thin `TerrainAccess` class (Claude's call).
- **One Terrain3D node per raid map**, under the hand scene, with its data in `data/maps/terrain/<mapId>/` (Claude's call). Vertex spacing 0.5 m **(tune)** (trench edges and paths need it on maps of 300-400 m).
- **Ownership (designer picked "script first pass, then I paint by hand"):**
  1. The generator writes a **first pass** from the layout: heights, ground ids, forest and bush placements, autumn areas (sections 2, 3, 5).
  2. The designer paints and sculpts over it in the editor (ground, plants, trees, heights).
  3. From then on the **Terrain3D data is the source of truth** for paint, sculpting and hand-placed plants. Regenerating the layout leaves those alone but **always re-syncs the layers that come from the layout** (Claude's call, after the builder check: the Border Strip layout is still changing):
     - terrain holes over cuts;
     - flat pads under layout objects (below);
     - removing plant instances inside layout boxes, cuts and building footprints, and within 2 m of routes and markers.
     New `ground`, `forest` and `autumn` markers apply on the first pass, or one at a time with `--terrain-marker <id>`. A full rewrite needs `--terrain`, which warns that hand edits will be lost and keeps a backup copy of the data folder.
  4. A map with no terrain data yet (Kreuzdorf, Hochwald today) gets the first pass on its first generation.
- **Heights (Claude's call, after the builder check):** layout positions stay on the flat y = 0 plane. The terrain is **flattened** to each layout object's base height under its footprint plus a 1 m blend **(tune)**: 0 under buildings, props, markers, routes and spawns; the mound height under mounds and anything standing on them, with sloped sides outside. The designer sculpts freely elsewhere. The validator checks that the terrain height under every layout object and marker matches within 0.1 m **(tune)**. Placing layout objects on sculpted ground (reading the terrain height) waits for Hochwald, whose hills need it; it is out of scope here.
- **Cuts:** trenches and tunnels keep their graybox floor box and get **new wall boxes** (today their walls are the ground boxes' sides, which go away); the generator paints a **terrain hole** over each cut so the walls stay sharp (Claude's call). The same goes for the river cuts.
- **Far ground:** `MapDresser.AddFarGround` sizes itself from the terrain's extent instead of the ground boxes.
- **Collision:** a mode that covers the whole map, not only around the camera (AI far from the player must stand on the ground). Expect Terrain3D's "Full / Game" mode **(verify memory cost at 0.5 m spacing)**.
- **Navigation:** the raid-start bake (synchronous today; expect a slower raid start, the builder may move it off the main thread) must include the terrain (Terrain3D's own navigation source geometry; the standard `NavigationRegion3D` bake does not see it). Everything walkable is marked navigable by the first pass; painting non-navigable ground is not used.
- **Validator:** keeps reading the layout (mounds, cuts, cover). It does not read painted data. A raid map with terrain data adds one check: every spawn, extract, loot and marker position has terrain under it (no hole, inside a region).

## 2. Ground types

One table of ground types, `data/world/ground_types.tres` (a `GroundTypeSet` resource; pure-logic record `GroundType` for tests) **(Claude's call)**. Each entry maps a Terrain3D texture id to its look and its rules:

| Column | Meaning |
|---|---|
| id, name | Terrain3D texture id (0-31) and a key |
| footstep loudness | multiplies the stance footstep radius (section 4) |
| footstep sound | sound set key in `data/audio/sfx.json` |
| rustle | extra noise radius when moving through (walk; scaled by stance like footsteps), 0 for none |
| speed | movement multiplier (1 = none) |
| hide | which stance it hides: none, prone, crouch (a crouch-hiding ground also hides prone) |
| hide visibility | AI visibility multiplier on a hidden target, still / moving |
| plants | which painted plant layer grows on it (section 3), if any |

### The ground list (designer: Claude's picks)

| # | Ground | Used for | Footstep (tune) | Rustle (tune) | Speed (tune) | Hides (tune) |
|---|---|---|---|---|---|---|
| 0 | meadow grass, green going yellow at the tips | the base nearly everywhere | 0.8 | — | 1 | — |
| 1 | worn grass with dirt patches | camps, yards, used ground | 0.9 | — | 1 | — |
| 2 | conifer forest floor: needles, cones | spruce and pine stands | 0.7 | — | 1 | — |
| 3 | broadleaf forest floor: leaf litter, moss | beech woods | 0.8 | — | 1 | — |
| 4 | bare packed earth | farmyards, footpaths, camps | 0.9 | — | 1 | — |
| 5 | mud with puddles and tyre ruts | tracks, banks, logging road | 1.1 | — | 0.9 | — |
| 6 | riverbank pebbles and gravel | Kreuzbach, Hochwald stream | 1.3 | — | 0.95 | — |
| 7 | quarry rock | Hochwald quarry | 1.1 | — | 1 | — |
| 8 | cracked asphalt with weeds | roads | 1.0 | — | 1 | — |
| 9 | cobblestones | Kreuzdorf streets | 1.2 | — | 1 | — |
| 10 | gravel and crushed stone | yards, car parks, rail ballast | 1.4 | — | 1 | — |
| 11 | perforated concrete slabs | the Kolonnenweg | 1.1 | — | 1 | — |
| 12 | raked sand, weeds coming through | the death strip | 0.7 | — | 0.95 | — |
| 13 | brick and plaster rubble | ruins | 1.4 | — | 0.95 | — |
| 14 | two-rut farm track, grass strip in the middle | tracks (painted along routes) | 0.9 | — | 1 | — |
| 15 | scorched ground with ash | burnt areas, around wrecks | 0.8 | — | 1 | — |
| 16 | autumn leaf carpet, orange and brown | near Ewigstein | 1.3 (dry leaves crunch) | — | 1 | — |
| 17 | frost-rimed grass | Hochwald grove, around Wächter | 1.2 (crunch) | — | 1 | — |
| 18 | tall grass | meadows gone wild, verges | 0.7 | 3 m | 1 | prone: 0.25 still / 0.5 moving |
| 19 | wild field: self-sown rye, thistles | Kreuzdorf's fields | 0.8 | 5 m | 0.9 | crouch: 0.3 / 0.55 |
| 20 | reed bed (wet ground) | river and pond edges | 1.1 | 5 m | 0.8 | crouch: 0.3 / 0.55 |
| 21 | bramble | forest edges, ruins | 1.0 | 6 m | 0.6 | prone: 0.4 / 0.7 |
| 22 | fern floor | forest clearings | 0.8 | 3 m | 0.95 | prone: 0.3 / 0.55 |
| 23 | tilled soil | Plünderer vegetable plots | 0.9 | — | 0.95 | — |

24 grounds of the 32 Terrain3D allows; 8 left for later maps.

- **Looks (designer approved the pictures):** a ground must not show a repeating pattern or straight borders.
  - The textures are never turned or shifted per tile: `detiling_rotation` and `detiling_shift` stay 0 on every Terrain3D texture. Where two turned tiles meet, height blending keeps the higher pixel, which leaves pale streaks. The repetition is broken in the texture itself (section 7), by broad patches of colour (`macro_variation_enabled`, colours and scales **(tune)**), by scattered patches of related grounds (section 3, first pass) and by the plants.
  - Grounds meet by height (Terrain3D's own blending, `blend_sharpness` 0.5 **(tune)**): stones stay on top, grass fills the gaps.
- **Which ground counts** at a position: Terrain3D's `get_texture_id` gives base id, overlay id and blend; the overlay counts when blend is 0.5 or more, else the base **(Claude's call)**. A hole or a position outside the terrain counts as "no ground" (graybox floors, buildings): rules fall back to today's values (loudness 1, no rustle, no hiding, speed 1).
- **Inside buildings and on floors** the character is not on terrain; the ground lookup is skipped when the character's floor is not the terrain (Claude's call: the floor collider under the feet is not the Terrain3D body).

## 3. Plants: what draws them

Three layers, each tied to data the designer can paint, so the rules always match the look.

### 3a. Painted plants (follow the ground paint)

- Grounds with a `plants` entry grow their plants wherever they are painted: grass blades on meadow (sparse) and tall grass (dense), rye and thistle clumps on wild field, reed clumps on reed bed, bramble clumps on bramble, ferns on fern floor, wildflowers mixed into meadow and tall grass, nettles on rubble, short dry tufts on autumn leaves, rimed tufts on frost grass, twigs and fallen branches on both forest floors, cabbage and potato rows on tilled soil.
- Drawn on the GPU around the camera from the control map (Terrain3D's particle approach is the expected base; the technique is the builder's), density by blend weight, no collision, no shadows on small plants **(tune)**.
- **Draw distance:** hiding plants (tall grass, wild field, reeds, bramble, fern) draw to about 100 m **(tune)**, thinning with distance; beyond that the ground texture carries the look. Short grass and flowers about 40 m **(tune)**. This is a tuning knob in the debug overlay.

### 3b. Placed plants (Terrain3D instancer)

- Forest trees, bushes, hedgerow sections, saplings, dead snags and fallen logs are **instancer meshes** (`Terrain3DMeshAsset`, one per model file), placed by the first pass and by the designer's hand painting. Up to 4 LODs each, shadows from LOD 0-1 only **(tune)**.
- **The instancer has no collision.** At raid start a `VegetationColliders` node reads every instance and builds trunk capsules (trees, snags, saplings over 3 m) and log boxes, one `StaticBody3D` with many shapes per 32 m cell **(Claude's call)**. Radius and height per mesh asset come from `data/world/vegetation_assets.tres` (Claude's call). Bushes, hedges and small saplings have no collision.
- **Bushes and hedges hide you:** the same node builds a hiding shape per bush or hedge instance (size from its asset entry, opacity per asset: bush 0.35, hedge 0.6, spruce thicket 0.6 **(tune)**), so hand-painted bushes hide like layout foliage volumes. Each instance must count **once, with its own opacity**, along a sight line: today's sight code counts one opacity per body hit, so either one body per instance or AI sight changes to read per-shape opacity and re-cast past each hit (builder's choice; it must be tested).
- **No double hiding (Claude's call):** bush instances standing inside a layout `foliage` volume are visual only; the volume is their hiding, tuned as today.
- Layout `tree` props (landmark trees, rows, the Border Strip wiring) stay layout props with their own collision; the forest first pass never puts an instance within 2 m of a layout box, route or marker **(tune)**.

### 3c. Layout props

- Hedgerows that must block sight on purpose, poplar rows along roads (landmarks for orientation), single big trees and the Plünderer vegetable plot's fence are layout props, placed by the layout passes like other props (props common set).

### First pass: layout areas

The generator's first pass reads new layout markers (raid map standard additions; parsed and validated like `foliage`):

| Marker | Fields | First pass does |
|---|---|---|
| `ground` | rect or polygon, `type` (a ground key), optional `edge` noise width (default 1.5 m **(tune)**) | paints that ground; later entries paint over earlier; default ground everywhere is meadow; routes are walking paths, not roads: a route gets a surface only if it carries an optional `surface` field (a ground key), painted along it at its width (Claude's call, after the builder check; e.g. the Border Strip's `r_patrol_road`, `r_crossing_road`, `r_w3_west_road`; Kreuzdorf's `r_road`, `r_ford_road`) |
| `forest` | rect or polygon, `mix` (`spruce_stand`, `beech_wood`, `mixed`, `birch_regrowth`, `orchard`, `willow_bank`), `density` | scatters instancer trees, bushes, logs and snags by the mix and the map seed; paints the matching forest floor underneath |
| `autumn` | rect or polygon, `falloff` metres | swaps deciduous trees and bushes inside to their autumn models, paints autumn leaf carpet in the middle and blends to the normal ground over the falloff (section 5) |

**How the first pass paints (designer approved the pictures), all widths (tune), all noise seeded:**
  - **Wandering edges:** every border between two grounds is moved in and out by noise, up to about 1 m for roads, the `edge` width for `ground` areas. No straight painted borders, except paving (cobbles, concrete slabs).
  - **Bands along roads:** from the road outward: road, bare packed earth (about 0.5 m), worn grass (about 1.5 m), meadow.
  - **Farm tracks** are two painted lanes of packed earth or gravel with a strip of worn grass between them, so they follow curves. `ground_14_farm_track` has straight ruts in the picture: only for straight stretches along the x axis and for hand painting. For the rules, each point counts as the ground painted there.
  - **Scattered patches:** large meadows get patches of worn grass and tall grass, a few metres wide, at random. Tall grass scattered this way is painted with a blend under 0.5, so it is only a look: it does not count as hiding ground (rule in section 2).
  - **Plants thin out** towards roads: full density on meadow, sparse on worn grass, none on the road and the earth band.

Mixes live in `data/world/forest_mixes.tres` (models, weights, spacing) **(Claude's call)**. Every existing `foliage` volume keeps working; the first pass also fills each one with bushes (visual only inside it, above).

## 4. Footsteps, rustle, slowdown, hiding (code)

All rules are pure logic (`GroundRules`, xUnit), fed by a ground lookup that the nodes call.

- **Footsteps (player):** each step's noise radius = stance radius x ground loudness; the step sound plays the ground's sound set. **AI footsteps (designer, new):** AI get footstep sounds, which they have none of today: a step every walk or sprint interval by their speed and stance, playing the ground's sound set at the stance volume (prone and crouch quieter, sprint louder, as the player's), so the player hears someone crossing gravel behind a wall. Sound only: AI steps make no `NoiseEvent` for other AI (Claude's call). Audio budget: steps of AI farther than the sound's max distance are not played; AI in a far tick band step on a coarser timer **(tune)**.
- **Rustle (player):** while moving on a ground with rustle, a "rustle" `NoiseEvent` every step with the ground's rustle radius x the stance factor (prone 0.4, crouch 0.6, walk 1, sprint 1.5 **(tune)**), plus a rustle sound. AI hear it like footsteps. Brushing through a bush or hedge instance rustles at the bush's radius 4 m **(tune)**.
- **Slowdown (player and AI):** movement speed x the ground's speed. AI navigation does not avoid slow ground (Claude's call; brambles are thin patches).
- **Hiding (AI seeing the player):** after today's visibility (light, distance, foliage volumes), if the player's stance is covered by the ground at the player's feet, visibility x the ground's still or moving value. "Moving" = horizontal speed over 0.3 m/s **(tune)**. Hiding stacks with foliage volumes. It does not apply to the player seeing AI (that is what you see on screen); AI hidden in grass beyond the plant draw distance is accepted as visible (Claude's call).
- **Debug:** the F1 menu shows the ground id and name under the player, and the hide factor applied, behind the existing debug flag.

## 5. Autumn near Ewigstein

- Placed by `autumn` layout areas (section 3) and by hand, not by shards: a shard picked up mid-raid does not change the leaves (Claude's call).
- Inside an area: deciduous trees and bushes use their `_autumn` models (orange, brown, half-bare); conifers stay as they are; the ground is autumn leaf carpet with dry tufts; the falloff ring mixes summer and autumn models.
- Areas go where the map specs put Ewigstein-heavy places (Cascade Site, labs, Wächter grounds, the Hochwald grove's edge) in each map's layout pass.

## 6. Budgets (GTX 1060 6 GB, 60 fps at 1080p lowest)

- Terrain3D: the `lightweight` shader variant is the default (no graphics settings exist yet; a settings menu may offer the full shader later) **(verify the look)**; ground textures 2048 px, BC3 with mipmaps: 256 MB of graphics memory for the 24 grounds (1024 px would be 64 MB; halve them if the GTX 1060 class target runs short) **(tune)**; world background none. The lightweight shader supports no detiling, projection or painted rotation and scale, which this design does not use; it keeps the broad colour patches.
- Plant draw calls: about 10 for painted plant layers, one per instancer mesh LOD per visible cell; target under 200 extra draw calls at the busiest viewpoint, measured with the `--perf` probe before and after **(tune)**.
- Trees, triangles by distance **(tune)**: LOD 0 up to 15,000, only within 15 m of the camera (designer: bent 6x6 branch cards); LOD 1 up to 2,500 to 35 m, built from the same cards as LOD 0 so the switch does not show; LOD 2 up to 600 to 70 m; then the impostor. LOD 0 casts no shadow itself, LOD 1 casts it. Bushes: LOD 0 up to 2,800, then up to 900 and 550. Hedge 3,600 / 1,200 / 720, spruce thicket (seven trees) 5,200 / 2,700 / 1,000, fallen log 2,800 / 1,500 / 800, saplings 1,300 / 450 / 250; same distances as the trees (designer approved LOD 0). Painted plants have two versions, near and far (designer): grasses, reeds and rye 32-48 / 10-14, fern, nettle and bramble 42-82 / 12-30, flowers 84-92 / 24-30, ivy 32-60 / 2-8; the few pieces of wood 400-650 / 150-210, the vegetable rows and the tilled end 190-810 / 40-270 **(tune)**. `snag_01` has no leaves and no LOD 0 above 1,500; `tree_dying_02` has no cards either and spends about 7,000 on its bare twigs.
- Measured in `scenes/maps/tree_range.tscn` (1,600 birches, RTX 4060 Laptop, 1080p): LOD 0 within 10, 15 or 25 m costs no measurable GPU time. Leaf overdraw and sun shadows are the cost of a wood, not triangles. Still to be measured on the GTX 1060 class target.

## 7. The model and texture list (designer: Claude's picks)

### Trees and big plants (instancer; `assets/models/props/vegetation/`)

| Id | What | Variants |
|---|---|---|
| `beech_02`, `_03`, `oak_02`, `_03` | the existing autumn trees' summer versions (done) | `_summer` (4 files; conifers need none) |
| `birch` | birch, white bark, light crown | `_01`, `_02`, each with `_autumn` (yellow) |
| `fruit_tree` | old apple or pear tree for orchards | `_01`, `_02`, each with `_autumn` |
| `willow` | riverbank willow | `_01`, `_autumn` |
| `poplar` | tall narrow poplar for road rows (layout prop) | `_01`, `_autumn` |
| `snag` | dead standing tree | `_01` |
| `log_fallen` | fallen trunk with branches, 6.2 m, the soil of the root plate outside the roots (designer); origin in the middle of the trunk | `_01` |
| `sapling` | young birch and young spruce (regrowth, death strip) | `_birch`, `_spruce` |
| `tree_dying` | half-bare dying deciduous tree (Ewigstein) | `_01`, `_02` |
| `bush` | broadleaf bush | `_s`, `_m`, `_l`, each with `_autumn` |
| `hedge` | hedgerow section, 4 m (origin in the middle), and its end, 4 m (origin at the flat side, runs along +X) | `_section`, `_end`, each with `_autumn` |
| `spruce_thicket` | dense young spruce clump | `_01` |

The spruce (`pine_01`-`_03`) and Scots pine already exist.

### Painted plant clumps (`assets/models/props/vegetation/plants/`)

Done, 18 files from `tools/ground_plants.py`: `grass_short`, `grass_tall` (0.9 m), `rye_thistle` (1.2 m), `reed` (1.8 m), `grass_dry` (autumn), `grass_rimed` (frost), `bramble`, `fern`, `nettle`, `poppy`, `cornflower`, `dandelion`, `twigs`, `branch_dead`, `cones_bark`, `cabbage_row`, `potato_row`, `tilled_end` (rows lie along x). All plants share one texture and the material `assets/materials/vegetation/ground_plants.tres`, so each layer is one draw call per version; wood, cones and soil have their own materials.

### Wall plants

Ivy patches for kit walls (done: `ivy_01` climbing 2 m, `ivy_02` hanging 1.4 m with its origin on the wall's top edge, `ivy_03` young tendrils 1.2 m; the wall is the plane z 0 in Godot, the leaves look to +z; material `ivy.tres`), placed as layout `object` props with no collision by building passes (Claude's call).

### Ground textures (`assets/textures/ground/`)

Done, 48 files from `tools/ground_textures.py`: two per ground, `<name>_albedo_height.png` (alpha = height) and `<name>_normal_rough.png` (OpenGL normal, alpha = roughness), already packed for Terrain3D, 2048 px. Made from the designer's reference images (top-down tileable swatches): each texture is sewn from irregular pieces of the swatch, cut where they differ least, and softened with a brush filter to match the painted plants. Cobbles and concrete slabs are only repeated; raked sand, farm track, wild field and tilled soil keep their rows, which run along the texture's x axis.

- **Size on the ground:** 8 m per repeat for quarry rock, asphalt, concrete slabs, raked sand and farm track (`uv_scale` 0.25), 4 m for all others (`uv_scale` 0.5). Terrain3D's shaders halve the value, so one repeat is 2 / `uv_scale` metres **(verify in the pinned Terrain3D version)**.
- **Import:** VRAM compressed with mipmaps. `<name>_normal_rough` must never be imported as a normal map (`compress/normal_map` stays 0 or 2): that drops the alpha, the roughness.
- `soil_tilled_albedo` / `_normal` in `assets/textures/vegetation/` are a 2 m cut of the tilled soil for the vegetable row models.

**Order for the model designer:** (1) the four summer versions (every map gets summer at once); (2) bush set and hedge; (3) birch, fruit tree, willow, poplar; (4) painted plant clumps; (5) snag, log, saplings, dying trees, spruce thicket; (6) autumn variants; (7) ivy. Plant models follow the existing trees' look so forests read as one style (Claude's call). The trees of `tools/build_trees.py` (birch, fruit, poplar, willow, dying) have one closed bark mesh for trunk and branches and bent cards with pictures of leafy branches; the beech, oak and pines keep their older clump cards. Bushes, hedges, saplings, thicket and log come from `tools/small_plants.py` (same cards, thin stems). Wind: leaves and grass sway gently in the shader; no wind gameplay.

**Reference prompts:** one block per sheet for the designer's image model, in `docs/art/vegetation-ground-reference-prompts.md` (four-view sheets for trees and plants, top-down tileable swatches for grounds), same format as `docs/art/prop-reference-prompts.md`.

## 8. Code pieces (build session)

| Piece | What |
|---|---|
| Terrain3D install | addon, CREDITS, C# bindings check, one terrain per raid map, full-map collision, nav bake includes terrain |
| First pass generator | `ground`, `forest`, `autumn` markers and route `surface`; writes flat pads and mound heights, cut walls and holes, control map, instancer placements; re-syncs the layout layers on every regeneration; `--terrain-marker <id>` and `--terrain` (with backup) |
| AI footsteps | step timer per AI by speed and stance, ground sound set, volume by stance, skipped beyond hearing distance |
| Ground lookup and `GroundRules` | lookup at a position (overlay rule, no-ground fallback, not on building floors); footstep radius and sound, rustle, speed, hiding |
| Painted plant layers | GPU plants from the control map per ground, draw distances as tuning values |
| `VegetationColliders` | trunk and log colliders per 32 m cell; bush hiding shapes that count once each with their own opacity (AI sight change if grouped); visual-only inside layout foliage volumes |
| Debug | ground and hide factor in the F1 menu |

Pure logic with xUnit: `GroundRules` (loudness, rustle by stance, speed, hide by stance and movement, fallbacks), overlay-or-base pick, first-pass painting order and edge noise (seeded), flat pads under layout objects, layout re-sync (holes, pads, instance clearance) leaving paint alone, forest scatter (spacing, clearance from layout boxes, routes and markers, stays in area), collider and volume building from a list of instances, a sight line through two bushes counting both opacities, no extra hiding inside layout foliage volumes. GUT smoke: a small test map with a terrain, one painted hiding ground and one tree instance loads, has ground under a test position and builds a trunk collider.

## 9. Build order

1. Terrain3D install and a test map: terrain, collision, navigation bake, ground lookup, player and AI footsteps by ground (the ground textures are ready: section 7).
2. First pass generator for the Border Strip and Kreuzdorf (ground areas, road surfaces, forests, flat pads, cut walls and holes) and the re-sync rules. Neither map has Ewigstein, so autumn is tested on the test map until the Cascade Site or Hochwald exist.
3. Rustle, slowdown and hiding; painted plant layers (the plant models are ready).
4. `VegetationColliders`; forests on the instancer with the existing trees.
5. Models and textures as they arrive; each lands on every map through the asset tables.
6. Designer paints each map by hand.

## Docs updated with this spec

- Raid map standard: the `ground`, `forest` and `autumn` markers, route `surface`, terrain data ownership.
- Pipeline spec: section 7 gets the vegetation and ground set; ground textures as a texture exception (tileable 2048 px).
- Hochwald spec: heights come from the terrain.
- CLAUDE.md approved addons: Terrain3D (with the build).
- README "Not built yet": a line for this spec.

## Decisions

1. Summer overall, autumn near Ewigstein (designer).
2. Tall grass and fields hide by stance, plants rustle, brambles slow (designer picked C).
3. Footsteps louder or quieter by ground (designer).
9. AI get footstep sounds by ground, so the player can hear them (designer, after the builder check).
4. Plant and ground lists: Claude's picks (designer).
5. Terrain3D addon (designer picked C over Claude's B).
6. Script first pass, then the designer paints by hand; painted data is the source of truth (designer).
7. Low plants are painted as ground types, so hiding, rustle, slowdown and looks come from one painted map (Claude's call).
8. Fields have gone wild; Plünderer plots are the only tended ground (Claude's call).

## Open items

- Footstep and rustle sound sets per ground (the audio packs may cover gravel, grass, dirt, mud, wood, concrete; anything missing stays on the nearest set until sourced).
- Water and river surfaces (map specs).
