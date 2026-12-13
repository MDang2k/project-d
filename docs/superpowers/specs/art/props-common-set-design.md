# Props: the common set

Date: 2026-12-02

Status: approved design, not implemented. Decisions from the brainstorm of 2026-12-02. Numbers marked **(tune)**. Choices not stated by the designer are marked **(Claude's call)**. Follows the asset pipeline spec (`docs/superpowers/specs/art/asset-pipeline-art-direction-design.md`) and the raid map standard (`docs/superpowers/specs/maps/raid-map-standard-design.md`). Models are made by the model designer (`.claude/agents/model-designer.md`); the code parts are for the build session.

## Intent

- The maps feel empty **between buildings** (designer): open ground with nothing to look at or hide behind. This first batch fills that space.
- A **common set** that fits anywhere in 1970 rural Germany after Event 65 (designer): every map gets better at once, the Border Strip and Kreuzdorf included. A Border Strip set comes second.
- Props tell what happened: people fled, contractors and Plünderer camped, the zone emptied.

### Non-goals

- Houses and building kit pieces, and interiors (later batches).
- The Border Strip set and the map 1 kit (second batch; the map 1 kit reuses this set's drums, crates, truck and wrecks).
- Frost-touched Ewigstein variants (a later decal pass).
- Destructible props.

### Anti-goals

- No brand names, logos or real company markings on vehicles or signs; vehicle shapes are period-like, not replicas (Claude's call).
- No real Nazi symbols anywhere (catalog rule).
- No draw-call blowout: small clutter is batched (section 2).
- No stretched models: a model is never scaled non-uniformly to fill a box.

## 0. Current state

| Exists | Where | In this design |
|---|---|---|
| Two raid layouts, both **written by scripts**: `tools/maps/make_border_strip.py`, `make_kreuzdorf.py` (with `maplib.py`) → `data/maps/<id>.layout.json` → generated graybox. Map 1 has no layout yet (map 1 revision not built). Kreuzdorf's layout, graybox, scene and raid config exist | raid map standard, Kreuzdorf spec | layout passes edit the scripts, not the JSON (section 7) |
| `props[]` entries: kind, position, rotation, size; prop kinds in use: tree, fence, vehicle, mast, rubble, sandbags, lowWall, crateStack, column, wall, wreck, platform, tower, barrier | `MapLayout.cs`, layouts | props get a `model` and a `collision` option (section 1) |
| Existing kinds cover very different sizes: `mast` 12-18 m pylons and an 8 m petrol sign; `tower` Kreuzdorf's 14 m silo and its 5 m `deer_stand`; `vehicle` 10 m trucks and 4.5 m cars; `wreck` boxcars, a helicopter and an APC | layouts | models are picked by footprint, not kind alone (section 1) |
| The validator decides cover by prop height for every kind (`MapValidator.cs` 210) and treats props 1.8 m or taller as blocking sight (`MapValidator.cs` 33) | validator | `object` needs no new cover rule |
| `MapDresser` fakes props from primitives **by node-name prefix** (`tree`, `pylon`, `relay_mast`, `queue`, `boxcar`, `car_`, `convoy`, `heli_fuselage`; `MapDresser.cs` 127-138); the generated scene does not record a prop's kind (`GrayboxTscn.cs` 104-106); its seed is hard-coded 7 (`MapDresser.cs` 21); bushes scatter in `foliage` volumes as one MultiMesh | `scripts/world/MapDresser.cs` | kind, size and model written into the scene; runtime picking; zone scatter (sections 1, 2) |
| Tree models: beech, oak, pine, Scots pine (`pine_01-03`, `scots_pine_01-03`), **unused**; the dresser still builds trees from cones | `assets/models/props/vegetation` | trees use them (section 6) |
| Pipeline rules: prop 50-800 triangles, vehicle 2,000-6,000, no auto LOD under 600, small props cast no shadows, origin at floor centre, `-col`/`-colonly` collision meshes for kit pieces, categories include `props` and `vehicles` | pipeline spec sections 1, 2, 4, 5, 6 | all apply; sign texture (section 5) |
| Border Strip draw calls went from 779 to about 1,180 with the dresser | Border Strip spec | the scatter budget (section 2) |
| No ladders or climbing; mantling exists; prone capsule 0.6 m, minimum crouch capsule 1.4 m (`MovementModel.cs` 26); no fall damage | player code | hunting stand climb, prone-only pipe (section 4) |
| Fire patches and burning, `fire_crackle` sound; Wächter frost and heat thaw (not built) | throwables spec, Wächter spec section 5 | lit campfire (section 4) |

## 1. Big props: placed in the layout (designer picked A for big props)

- Every `props[]` entry may carry a **`model`** id and a **`collision`** option: `box` (default: the layout box is the collider, box colliders only) or `model` (the model's own `-colonly` boxes, the kit pieces' convention, for props you can stand on, walk under or shoot through).
- A new kind **`object`** covers props with no matching kind (Claude's call). The validator's height rule already decides whether it is cover.
- **Who places models (Claude's call):** the generator writes each prop's kind, size and `model` (if named) into the scene as node metadata; `MapDresser` places the models at runtime. A new model delivery therefore dresses every map at once, with no regeneration.
- **Picking when an entry names no model:** `MapDresser` picks, by the map's seed, among the models of that kind whose **footprint fits the box within 25% on each axis** **(tune)**; a picked model may be scaled **uniformly** by up to ±10% **(tune)**, never stretched. If no model fits, the entry keeps today's primitive fake (or a plain box). So existing layouts improve where a fitting model exists and stay as today elsewhere; layout passes (section 7) add exact `model` ids where it matters.
- **Seed (Claude's call):** fixed per map (a `seed` field in the layout, default a hash of the map id), so a map looks the same every raid and players learn it.
- **Footprints:** each model's asset note reports its footprint (width x depth x height in metres); a small data file `data/maps/prop_models.json` lists model id, kinds and footprint for the picker **(Claude's call)**.

## 2. Small clutter: scattered by zone (designer picked C for small props)

- New marker type **`dressing`**: an area (like `foliage`: position plus `size`) and a **zone** property: `roadside`, `farmyard`, `ruin`, `camp`, `verge`, `forest_edge`, `evacuation`.
- `MapDresser` scatters the zone's props inside the area by the map's seed, on the ground, randomly rotated, at a density per zone (about one prop per 8-15 m² **(tune)**).
- **Kept clear (Claude's call):** nothing within 1.5 m **(tune)** of a `routes[]` polyline, of a door or wall opening, or of any layout box or marker position.
- **No collision** on scatter props; decoration only. Anything that should block or cover goes in the layout instead.
- **Batching:** one MultiMesh per prop file per map (one draw call each); budget about 30 extra draw calls per map **(tune)**. Shadows off.

### Zone tables (Claude's call; weights tune; data in `data/maps/dressing_zones.json`)

| Zone | Props |
|---|---|
| roadside | fallen road sign, kilometre stone, tyre, loose drum, jerrycan, suitcase, fallen bicycle, newspapers, wayside shrine (rare) |
| farmyard | bucket, milk can, wheelbarrow, firewood bundle, sacks, plank pile, tyre, sawhorse |
| ruin | bricks, plank pile, broken chair, newspapers, tin cans, bottles, broken crate |
| camp | bedroll, cooking pot on tripod, tin cans, bottles, jerrycan, closed crate, tarp, junk pile |
| verge | tree stump, sacks, tyre, bottles |
| forest_edge | tree stump, firewood bundle, sawhorse, plank pile |
| evacuation | suitcase (closed and open), pram, newspapers, fallen bicycle, bottles, small hazard sign |

## 3. The list

**Naming and folders (Claude's call, following the pipeline's categories):** vehicles are `vehicle_<name>` in `assets/models/vehicles/`; everything else is `prop_common_<name>` in `assets/models/props/common/`; sources under `assets/source/<category>/`. Variants are separate files on other palette swatches (`_a`, `_b`) or states (`_burnt`, `_broken`); no new materials except the sign texture (section 5) and vehicle glass (see Vehicles).

### Vehicles (layout, box collision)

**Vehicle construction (designer, 2026-12-03):** one connected frame (pillars, belt and roof rails, roof) with a separate transparent pane per window, an open interior (floor, seats, dash, steering wheel) and a visible underbody (floor pan, chassis rails, axles, differential, driveshaft, exhaust, tank, springs). Glass is the one non-palette material: a single `glass` material, alpha blended (glTF `BLEND`), shared by every pane. Vehicles are built by `tools/build_vehicles.py` and `tools/vehicle_parts.py`; previews are Cycles renders (`_preview`, `_preview_side`, `_preview_low`).

**Vehicle rebuild with the vehicle-modeling method (designer, 2026-12-09):** each vehicle is rebuilt from a designer reference (four-view sheet or photos), one stage at a time with approval (platform, axles, suspension, wheels, hollow body shell cut by boolean cutters, finish, interior). Real proportions (no toy caricature). Moving pieces stay separate nodes in the `.glb` with origins at their pivots (wheels, doors, hood, trunk, steering wheel). Budget up to about 6,000 triangles per car (replaces the car budgets in the table below). Project conventions win over the method's defaults: Blender +Y forward, glTF export, palette material plus the glass material, left-hand drive (driver at -X). The sedan (designer, 2026-12-10) goes up to about 10,000 triangles, keeps doors, hood, trunk, wheels and steering wheel as separate nodes with pivots, and has floors in the engine bay and trunk. `vehicle_car_sedan_a` (sage green), `_b` (khaki), `_loaded` (grey khaki, a roof rack with suitcases, a bedroll and a duffel, all static) and `_burnt` (the wreck: bare rims, no glass, no left doors, rust textures with a normal map) are built by `tools/build_sedan.py -- 8 a`, `-- 8 b`, `-- 8 loaded` and `-- 8 burnt`. The small car follows the same rules (about 10,000 triangles at most, two doors, a front trunk lid and a rear engine lid with floors under both) and the proportions of its reference sheet, about 3.4 x 1.45 x 1.5 m (designer, 2026-12-10); `vehicle_car_small_a` (olive), `_b` (brick red) and `_burnt` (the wreck: no glass, holes in the roof and left side, rust textures with a normal map) are built by `tools/build_small.py -- 8 a`, `-- 8 b` and `-- 8 burnt`. The East German-style car is a two-door estate with the same budget, a front engine under the bonnet, a tailgate over a flat load floor and the proportions of its sheet, about 3.5 x 1.5 x 1.44 m; `vehicle_car_east_a` is built by `tools/build_east.py -- 8`. The box van is a forward-control van about 4.6 x 1.9 x 2.0 m with two cab doors, a sliding door on each side, two rear doors, an engine cover between the seats and a flat load floor; `vehicle_van_box_a` is built by `tools/build_van.py -- 8`. The cargo truck is a six-wheel truck about 7.0 x 3.0 x 3.3 m (mirrors and exhaust stack included) with twin rear tyres, two cab doors, a lifting hood, a tailboard and a canvas back flap: `vehicle_truck_cargo_a` is closed, `vehicle_truck_cargo_b` has the flap rolled up and the tailboard down (`tools/build_truck.py -- 8 a` and `-- 8 b`). The evacuation bus is a rear-engined bus about 9.1 x 3.0 x 3.2 m (mirrors included) with a driver door on the left, a two-leaf passenger door at the right rear, four luggage lockers, an engine lid and a seated interior (`tools/build_bus.py -- 8`). The tractor is a single-cylinder farm tractor about 3.05 x 1.85 x 2.05 m with a flywheel on each side, an exhaust stack, a sprung bucket seat and separate wheels, flywheels and steering wheel (`tools/build_tractor.py -- 8`).

| Id | What | Kind | Variants | Budget (tris) |
|---|---|---|---|---|
| `vehicle_car_small` | small two-door car, Beetle-like shape | vehicle | `_a`, `_b`, `_burnt` (kind wreck) | 2,000-3,000 |
| `vehicle_car_east` | small East German-style car, Trabant-like shape | vehicle | `_a`, `_burnt` | 2,000-3,000 |
| `vehicle_car_sedan` | four-door sedan | vehicle | `_a`, `_b`, `_burnt`, `_loaded` (mattress and luggage tied on the roof) | 2,000-3,500 |
| `vehicle_van_box` | box van, Barkas-like | vehicle | `_a` | 2,000-3,500 |
| `vehicle_truck_cargo` | medium cargo truck with canvas back | vehicle | `_a`, `_wreck` (kind wreck) | 3,000-5,000 |
| `vehicle_bus_evac` | abandoned evacuation bus | vehicle | `_a` | 3,000-5,000 |
| `vehicle_tractor` | old single-cylinder farm tractor | vehicle | `_a` | 1,500-2,500 |

### Big props (layout)

| Id (`prop_common_…`) | What | Kind | Collision | Variants | Budget (tris) |
|---|---|---|---|---|---|
| `wagon_hay` | hay wagon | object | box | — | 400-800 |
| `cart_broken` | broken horse cart | wreck | box | — | 300-700 |
| `handcart_loaded` | handcart piled with belongings | object | box | — | 300-700 |
| `barrier_concrete` | concrete road barrier | barrier | box | — | 50-150 |
| `rubble` | rubble pile | rubble | box | `_s`, `_m`, `_l` | 100-600 |
| `wall_chunk` | collapsed wall chunk | rubble | box | — | 100-400 |
| `stone_wall` | low field stone wall section, 0.9 m (restable) | lowWall | box | `_broken` | 100-400 |
| `barricade` | improvised barricade: doors, furniture, a car bonnet | barrier | box | — | 300-800 |
| `fence_field` | wooden post-and-rail field fence section | fence | model | `_broken` | 50-200 |
| `pole_telegraph` | telegraph pole with crossarm | mast | box | `_leaning` (sagging wires) | 100-300 |
| `pole_siren` | civil defence siren on a pole | mast | box | — | 200-500 |
| `street_lamp` | village street lamp | mast | box | — | 100-300 |
| `woodpile` | large stacked woodpile | crateStack | box | — | 200-600 |
| `log_pile` | stacked felled logs | crateStack | box | — | 200-600 |
| `trunks_felled` | felled trunks on the ground | object | box | — | 150-400 |
| `hay_round` | round hay bale | object | box | single, `_stack` | 100-300 |
| `hay_square` | square hay bales | crateStack | box | single, `_stack` | 50-200 |
| `pallet_euro`, `pallet_block`, `pallet_plain`, `pallet_broken`, `pallet_half`, `pallet_tilted` | single pallets in different types (designer, 2026-12-13: replace `pallet_stack`; place several, stacked by the map where wanted) | object | box | — | 50-200 |
| `ammo_crate_rifle`, `_long`, `ammo_can`, `ammo_crate_shell`, `_grenade`, `_open`, `_broken` | single ammunition containers in different types (designer, 2026-12-13: replace `ammo_crate_stack`) | object | box | — | 50-200 |
| `pipe_stack` | concrete drainage pipe sections, stacked | object | box | — | 300-700 |
| `pipe_crawl` | one concrete pipe section you can crawl through (section 4) | object | model | — | 200-500 |
| `crate_para` | air-dropped supply crate with its parachute | object | box | — | 300-700 |
| `bus_shelter` | rural bus stop shelter | object | model | — | 200-600 |
| `sign_cluster` | road sign post with several signs | mast | box | — | 100-300 |
| `sign_board_hazard` | large warning board: "Sperrgebiet — Betreten verboten" and both sides' warnings | object | box | `_a` (German), `_b` (English/Russian) | 50-200 |
| `trough_water` | water trough | object | box | — | 50-200 |
| `pump_hand` | cast-iron hand water pump | object | box | — | 150-400 |
| `hunting_stand` | raised hunting stand (Hochsitz), climbable (section 4) | tower | model | — | 300-800 |
| `column_ad` | advertising column (Litfaßsäule) with faded posters | object | box | — | 200-500 |
| `phone_box` | phone box | object | box | `_west` (yellow), `_east` (grey-cream) | 200-600 |
| `bench_park` | park bench | object | box | — | 100-300 |
| `post_box` | post box on a pole | object | box | — | 50-200 |
| `plough` | plough left in a field | object | box | — | 200-500 |
| `harrow` | field harrow | object | box | — | 200-500 |
| `boulder` | boulder | object | box | `_s`, `_l` | 50-300 |
| `lean_to` | Plünderer tarp lean-to | object | model | — | 100-400 |
| `campfire` | stone campfire ring (section 4) | object | box (low) | `_cold`, `_lit` | 100-300 |

Small items such as the post box and column use `object` rather than `mast`/`column`, so the picker never puts them on a pylon or a canopy column.

### Small clutter (scatter, no collision)

Ids `prop_common_<name>`; budget 50-300 triangles each unless noted.

| Id | What |
|---|---|
| `drum` | loose oil drum in separate colours (`drum_red`, `_blue`, `_green`, `_grey`, `_yellow`, `_black`; designer, 2026-12-13: replaces `drum_stack` so drums can be placed around; tipped over by rotating it in the map, plus an open-top and a crushed one) |
| `jerrycan` | jerrycan |
| `crate` | wooden crate (`_closed`, `_broken`) |
| `bucket` | bucket |
| `milk_can` | milk can |
| `tin_cans` | a few tin cans |
| `bottles` | a few bottles |
| `suitcase` | suitcase (`_closed`, `_open`) |
| `laundry_line` | short laundry line on two posts with clothes (up to 400) |
| `wheelbarrow` | wheelbarrow |
| `firewood` | firewood bundle |
| `tyre` | tyre (single, `_stack`) |
| `planks` | plank pile |
| `sacks` | sacks |
| `sign_fallen` | fallen road sign |
| `km_stone` | kilometre stone |
| `shrine` | wayside shrine (Bildstock) (up to 400) |
| `chair_broken` | broken chair |
| `bicycle_fallen` | fallen bicycle (up to 400) |
| `newspapers` | newspaper sheets |
| `bricks` | scattered bricks |
| `tarp` | crumpled tarp |
| `pram` | abandoned pram (up to 400) |
| `bedroll` | bedroll |
| `pot_tripod` | cooking pot on a tripod |
| `junk_pile` | scavenged junk pile (up to 400) |
| `stump` | tree stump |
| `sawhorse` | sawhorse |
| `sign_hazard_small` | small hazard or quarantine sign on a stake |

7 vehicles, 38 big props and 29 small, about 85 files with variants.

## 4. The three gameplay props (designer: included)

### Hunting stand (`prop_common_hunting_stand`)

- A raised wooden stand on four legs, platform at 4 m **(tune)**, a ladder, a waist-high rail around the platform (0.9 m, restable for weapon resting).
- **Collision from the model:** legs, ladder, platform and rail as `-colonly` boxes; the space under the platform stays open, the rail is low cover only.
- **Climbing (Claude's call):** at the ladder foot, the interact key climbs up in 2 s **(tune)**; at the ladder top, interact climbs down. A scripted move along the ladder, from any stance (the player ends standing). The weapon is lowered during the climb; damage does **not** interrupt it (the player is exposed for 2 s, that is the cost). No new input.
- Markers on the model: `LadderBottom`, `LadderTop`.
- AI do not use it (no navigation link); the Hollowed and Wächter cannot climb it: height is safety (Hollowed spec).
- Kreuzdorf's `deer_stand` tower entry becomes this model.

### Crawl-through pipe (`prop_common_pipe_crawl`)

- One concrete drainage pipe section about 4 m long **(tune)**, inner diameter 1 m: prone only (prone capsule 0.6 m, minimum crouch capsule 1.4 m).
- Collision from the model: the pipe wall as boxes around the open bore.
- AI path through it only if prone navigation exists; otherwise they go around.

### Campfire (`prop_common_campfire`)

- `_cold`: a ring of stones with ash.
- `_lit`: the same with a small fire: flickering warm light (about 8 m **(tune)**), the `fire_crackle` sound, smoke.
  - Stepping into it (0.6 m radius **(tune)**) applies burning (throwables spec), like a small permanent fire patch.
  - A heat source for Wächter frost: within 2 m it thaws like a fire patch's edge (Wächter spec section 5), once frost exists.
  - Visible from far at dusk and night; lit campfires mark Plünderer camps (placed with camp layouts).
- Marker: `FireCenter`.

## 5. Model designer brief

- Follow the pipeline spec (palette, budgets, smooth shading with sharp edges, origin at floor centre, transforms applied, auto LOD off under 600 triangles, no shadows on small props, preview render, asset note). Props with collision `model` carry `-colonly` box meshes, as kit pieces do.
- **Order:**
  1. The three gameplay props (`hunting_stand`, `pipe_crawl`, `campfire`) so the code can be built against them.
  2. Vehicles (`vehicle_car_sedan`, `vehicle_car_small`, `vehicle_truck_cargo` first; then the rest and their variants).
  3. The other big props, grouped by look: rural (hay, wood, plough, harrow, trough, pump, fence, stone wall), road and village (barrier, poles, signs, bus shelter, column, phone boxes, bench, post box, lamp), aftermath (rubble, wall chunk, barricade, handcart, hazard boards, siren), camp and supply (lean-to, crates, drums, pallets, pipes, para crate), boulders.
  4. Small clutter.
- **Asset note per model:** footprint in metres (width x depth x height), triangle count, variants, markers, collision kind, anything uncertain.
- **Scale references:** door 1 x 2.1 m, window sill 0.9 m, a standing person 1.8 m; period vehicles at their real sizes.
- **Signs and text (Claude's call):** one shared sign texture `assets/textures/props/signs.png` (256 px, nearest filtering) for lettering on signs, boards, the advertising column's posters and the phone boxes, as a second material on those props only. German text is fine ("Sperrgebiet", "Betreten verboten", place names); no brand names or logos.

## 6. Code (build session)

| Piece | What |
|---|---|
| Layout `model`, `collision`, `object` kind, `seed` | parser and validator; the generator writes kind, size, model and collision into the scene as node metadata |
| Runtime placement and picking | `MapDresser` places named models and picks fitting ones by footprint (`data/maps/prop_models.json`), uniform scale ±10%, falls back to today's fake |
| Model collision | the generator (or dresser) uses the model's `-colonly` boxes when `collision` is `model` |
| `dressing` marker and zone scatter | scatter per zone from `data/maps/dressing_zones.json`, clear of routes, openings, boxes and markers; MultiMesh per prop file |
| Trees | the `tree` kind uses the existing beech, oak and pine models instead of cones (picked by footprint like other props) |
| Hunting stand climb | interact at the markers, scripted 2 s move, weapon lowered, not interrupted |
| Lit campfire | light, sound, small fire area applying burning, heat source hook |

Pure logic with xUnit: model pick (fits within tolerance, uniform scale, fallback), scatter placement (seeded, density, clear distances, stays in area), climb state (start, finish, stance). GUT smoke: a map with one of each gameplay prop loads.

## 7. Build order

1. Code for layout metadata, runtime placement and picking, `dressing` zones; trees on their models (quick win).
2. The three gameplay props and their code.
3. Remaining models as the model designer delivers them; each delivery dresses every map where a box fits it.
4. Layout passes: add `dressing` zones, exact `model` ids and the `seed` to the Border Strip and Kreuzdorf layouts **by editing `tools/maps/make_border_strip.py` and `make_kreuzdorf.py`** (the JSON is generated); map 1 when its layout exists.

## Docs updated with this spec

- Pipeline spec: section 1 gets the sign texture exception; section 5's "shared pieces … common family" points here; section 7 gets the common set (designer's request, before the map 1 kit).
- Raid map standard: the `model` and `collision` fields, the `object` kind, the `seed` field and the `dressing` marker.
- README "Not built yet": a line for this spec.

## Decisions

1. First batch: outdoor props between buildings (designer).
2. A common set for every map first; the Border Strip set second (designer).
3. Big props in the layout with a `model` on their box (or model collision where needed); small clutter scattered by zone with no collision (designer picked A plus C).
4. The list: Claude's starred picks (designer), about 85 files.
5. Three gameplay props included: climbable hunting stand, crawl-through pipe, lit campfire that burns and warms (designer).
6. Models picked by footprint and placed at runtime, never stretched; fixed seed per map (Claude's call).
7. No brand names; one shared sign texture for lettering (Claude's call).

## Open items

- Layout passes for the Border Strip, Kreuzdorf and (later) map 1.
- Second batch: the Border Strip set.
