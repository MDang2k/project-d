# Prop reference sheet prompts (Nano Banana)

For: the designer, to generate the four-view reference sheets the props are modelled from (same workflow as the vehicles).
List source: `docs/superpowers/specs/art/props-common-set-design.md` (sections 3 and 4). Already built, so no prompt: the vehicles, `hunting_stand`, `pipe_crawl`, `campfire`.

> **Use `prop-reference-prompts-ready.md` for pasting** (designer's choice, 2026-12-13): one complete block per sheet, variants included. It is generated from this file with `python tools/gen_prop_refs.py --write-doc`. Edit prompts here, then regenerate. New props and variants from now on get the same one-block-per-sheet treatment. Every block starts with an `Object id: prop_common_<id>` line and tells the model to print that id as a title at the top of the sheet.

## How to use

1. Paste a **style block**, then ONE **prop line** under it. Big props use the *sheet* block, small clutter uses the *catalog* block.
2. If the look drifts, attach one of your earlier vehicle sheets and add: "Match the layout and drawing style of the attached image, but draw a different subject."
3. Save the result as a webp/png and send it with `/blender-object-bundle:vehicle-modeling` style request (name the prop id).
4. Lettering: image models garble text. Every prop with lettering says "placeholder bars". The real lettering comes from the shared sign texture (spec section 5), so do not worry about it.
5. Variants (`_broken`, `_burnt`, `_leaning`, `_s/_m/_l`, `_a/_b`) are separate sheets: re-run the prop line with the variant text given below it. Do the intact one first.

## Style block: sheet (one big prop)

```
Orthographic four-view reference sheet of ONE object, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at top, TOP VIEW large below it, FRONT VIEW and REAR VIEW smaller in a column on the right. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. All four views drawn at the SAME scale, aligned on shared centre lines and a shared thin ground line, thin dashed guide lines at key heights. Flat, clean game-concept illustration: crisp dark outlines, muted weathered colours, light surface wear and grime, simple readable shapes, every part that sticks out or hangs (handles, hinges, bolts, straps, legs) clearly visible in at least two views. Small caption under each view in capital letters ("LEFT SIDE VIEW", "TOP VIEW", "FRONT VIEW", "REAR VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no brand names, no scenery. Setting: abandoned rural Central Europe, 1960s to 1970s (former East/West Germany), long neglected.
```

## Style block: catalog (several small items on one sheet)

```
Orthographic catalog sheet of several small separate objects, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a SIDE VIEW and a TOP VIEW directly above or beside it, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. Flat, clean game-concept illustration: crisp dark outlines, muted weathered colours, light wear and grime, simple readable shapes. No people, no logos, no brand names, no scenery. Setting: abandoned rural Central Europe, 1960s to 1970s (former East/West Germany), long neglected.
```

---

# A. Rural (batch 1)

### `wagon_hay`: hay wagon
```
Object: a wooden two-axle hay wagon (Leiterwagen), about 5.0 m long, 2.0 m wide, 1.6 m tall without load. Four iron-rimmed wooden spoked wheels (rear wheels larger, about 1.1 m; front 0.8 m), a drawbar with a turning front axle, a flat plank bed with tall slatted ladder-style side racks front and rear, weathered grey-brown timber with a few faded green-painted boards. Empty, no hay, tilted slightly nose-down on its drawbar rest.
```

### `hay_round`: round hay bale
```
Object: a single round hay bale lying on its curved side, about 1.5 m diameter and 1.2 m wide, tied with two bands of rope twine, pale straw-yellow with a darker weathered top and a rotted, flattened patch where it touches the ground.
```
`_stack` variant: "Object: three round hay bales, two on the ground side by side and one on top between them, each 1.5 m diameter and 1.2 m wide, rope-tied, pale straw."

### `hay_square`: square hay bales
```
Object: a stack of 6 rectangular straw bales, each about 0.9 m x 0.45 m x 0.35 m with two twine ties, stacked in a staggered 3-2-1 pyramid, 1.1 m tall overall, pale straw with grey weathering.
```
Single variant: "Object: one rectangular straw bale, 0.9 m x 0.45 m x 0.35 m, two twine ties."

### `plough`: plough
```
Object: an old horse-drawn two-furrow plough left in a field, about 2.6 m long, 1.0 m wide, 1.1 m tall: two curved iron mouldboards and shares, a wooden beam, two long wooden handles, a small front wheel on an adjustable iron bracket and a rear skid. Rusted dark iron with weathered wood. Resting level on the ground.
```

### `harrow`: field harrow
```
Object: a wooden-frame field harrow, about 2.2 m wide and 1.6 m deep, only 0.35 m tall: a flat zig-zag frame of timber beams with about 24 downward iron tines, an iron drawbar triangle at the front. Rusted iron, grey timber, lying flat on the ground (tines pointing down, show them in the front and side views).
```

### `trough_water`: water trough
```
Object: a farm water trough, about 2.0 m long, 0.6 m wide, 0.65 m tall: a hollowed-out heavy plank box on two wooden trestle legs, iron corner straps, green algae stain and dark waterline inside, slightly sunken at one end.
```

### `pump_hand`: cast-iron hand pump
```
Object: a cast-iron hand water pump, 0.35 m x 0.7 m footprint on a square stone slab base 0.7 m x 0.7 m x 0.15 m, 1.5 m tall in total: a round fluted column, a long curved handle (raised halfway) with a counterweight ball, a spout at 0.8 m height. Dark green-black rusted iron paint, stone slab with moss.
```

### `fence_field`: post-and-rail field fence
```
Object: one section of a wooden post-and-rail field fence, 3.0 m long between two posts, 1.3 m tall: two round-split posts with pointed tops, three horizontal rails nailed on the front side with a slightly sagging middle rail, a diagonal brace between posts. Weathered grey timber, some rusty nails visible.
```
`_broken`: "Damaged: one post leaning 20 degrees, the middle rail snapped and hanging from one end, the top rail missing."

### `stone_wall`: low field stone wall
```
Object: a section of dry-stack field stone wall, 3.0 m long, 0.6 m thick, 0.9 m tall, made of irregular grey and brown fieldstones of mixed sizes (flat capping stones on top), small gaps, moss and weeds on top. Flat-ended section so it can tile.
```
`_broken`: "Damaged: the top third collapsed in the middle into a gap 1.2 m wide, fallen stones piled at the foot on both sides."

---

# B. Road and village

### `barrier_concrete`: concrete road barrier
```
Object: a precast concrete road barrier block, about 2.0 m long, 0.6 m wide at the base narrowing to 0.25 m at the top, 0.8 m tall, with the classic stepped/sloped profile, two lifting loops on top, chipped edges, rebar stub showing at one corner, grey with dirt and faint old white-and-red stripe remains.
```

### `pole_telegraph`: telegraph pole
```
Object: a wooden telegraph pole, 7.0 m tall, 0.25 m diameter at the base tapering to 0.18 m, with a double crossarm 1.2 m wide near the top carrying six white ceramic insulators, a short iron step spikes up one side, an iron guy brace, a few loose wire stubs. Weathered dark creosoted timber. Show the full height on one tall narrow view; the top view only needs the crossarm.
```
`_leaning`: "Variant: the pole leans 12 degrees, wires sagging in loose loops from the crossarm and trailing on the ground."

### `pole_siren`: civil defence siren on a pole
```
Object: a civil defence air-raid siren on a pole, about 7.5 m tall: a round tapered wooden or concrete pole, at the top a steel platform with a horizontal rotary siren with four flared horn bells pointing outward, a small grey control box on the pole at 2.5 m with a door, a conduit running up. Faded grey-green paint, rusty horns.
```

### `street_lamp`: village street lamp
```
Object: a village street lamp, 4.5 m tall: a slim round tapered steel pole with a curved arm 0.8 m long at the top holding a shallow enamel cone shade with a bulb, a small cast base collar, a service hatch at 0.8 m. Dark green paint flaking to rust, cracked shade.
```

### `bus_shelter`: rural bus stop shelter
```
Object: a rural bus stop shelter, about 3.0 m wide, 1.5 m deep, 2.5 m tall: a simple open-front shelter with a flat slightly sloped roof, three walls of painted timber planks with a bench along the back wall, a side wall with a small window frame (glass gone), a post in front. Peeling pale-green paint, missing planks, roof moss. A blank noticeboard on the side wall.
```

### `sign_cluster`: road sign post with several signs
```
Object: a roadside sign post, 3.2 m tall, a round galvanised steel pole with four signs mounted at different heights: a triangular warning sign (point up), a round sign, a rectangular direction sign (arrow shape pointing right) and a small rectangular plate under the round one. Signs are faded, dented, with rust runs; the lettering and pictograms are placeholder bars only.
```

### `sign_board_hazard`: large warning board
```
Object: a large quarantine warning board on two wooden posts: a rectangular board 2.0 m wide x 1.2 m tall, mounted 1.0 m above the ground on two square posts 0.12 m wide, white-painted plank face with a red border band and a red triangle pictogram at the top left, rest of the face covered by placeholder text bars (no real words). Weathered, flaking.
```
Both `_a` and `_b` have the same shape; only the text differs and that comes from the sign texture. Draw one sheet.

### `column_ad`: advertising column (Litfaßsäule)
```
Object: a cylindrical advertising column, 3.4 m tall, 1.2 m diameter: a stone-grey plinth 0.4 m high, a round drum 2.3 m tall wrapped in layers of torn faded posters (placeholder colour blocks, no real text), a rounded domed cap with a small finial, a door panel with a lock plate at the back. Show the poster drum as torn patches in muted colours.
```

### `phone_box`: phone box
```
Object: a public phone box, 1.0 m x 1.0 m footprint, 2.3 m tall: a rectangular kiosk with a flat slightly sloped roof, a door with a large glazed upper part divided into 6 panes (glass missing in most), a small illuminated sign box above the door, a coin-slot telephone visible inside, thick painted steel frame. Colour: chipped yellow with black trim.
```
`_east` variant: "Variant: same box but a rounded-corner roof and the paint is grey-cream with a dark green base band; a small rectangular sign above the door."

### `bench_park`: park bench
```
Object: a park bench, 1.8 m long, 0.6 m deep, 0.85 m tall: cast-iron side frames with curved armrests, a seat and backrest of five painted wooden slats (two slats missing), dark green paint flaking to rust and bare timber.
```

### `post_box`: post box on a pole
```
Object: a post box on a pole, 0.35 m wide, 0.28 m deep box mounted at 1.5 m height on a 2.0 m round wooden post: a rounded-top yellow letter box with a hinged flap, a small door below, a horn emblem shape placeholder (just a blank round plate), faded yellow paint, rust spots.
```

---

# C. Aftermath

### `rubble`: rubble pile
```
Object: a pile of collapsed masonry, about 3.0 m wide, 2.5 m deep, 1.0 m tall, a low heap of broken brick, plaster chunks, concrete slabs and a few splintered roof timbers sticking out at angles, one flat slab leaning on the pile. Grey, red-brown and dusty white. Since the shape is organic, show clear silhouettes in the side and front views.
```
Variants: `_s` "about 1.2 m wide, 0.4 m tall"; `_m` "about 2.0 m wide, 0.7 m tall"; `_l` "about 4.5 m wide, 1.5 m tall with a broken wall corner sticking out".

### `wall_chunk`: collapsed wall chunk
```
Object: a chunk of collapsed brick wall lying on its side, about 2.5 m long, 1.2 m wide, 0.8 m tall: a slab of plastered brickwork with a window opening hole in it, torn edges with exposed bricks, a bit of wallpaper pattern (placeholder colour block) on one face, and a window frame fragment.
```

### `barricade`: improvised barricade
```
Object: an improvised barricade, about 3.5 m wide, 1.2 m deep, 1.5 m tall: stacked and propped junk - two interior doors standing on edge side by side, a wardrobe laid on its back, a car bonnet leaned against it, bed frame, sandbags and planks wedged at the foot. Muted mixed colours, grime, a few scorch marks.
```

### `handcart_loaded`: handcart piled with belongings
```
Object: a two-wheeled wooden handcart (Handwagen) abandoned and piled high with belongings, about 2.2 m long (including handles), 1.1 m wide, 1.5 m tall with load: a plank bed on two spoked wheels, a long bent drawbar handle, side rails, on top a roped-down mattress, a suitcase, a bundled blanket and a chair.
```

### `cart_broken`: broken horse cart
```
Object: a broken horse cart, about 3.0 m long, 1.5 m wide, 1.4 m tall: a two-wheeled cart tipped on one side, one spoked wheel missing and lying nearby, the shafts splintered and the plank bed cracked, a loose rear board hanging. Weathered grey and brown timber, rusty iron tyre on the remaining wheel.
```

---

# D. Camp and supply

### `lean_to`: Plünderer tarp lean-to
```
Object: a scavenger's tarp lean-to shelter, about 3.0 m wide, 2.5 m deep, 2.0 m tall: a patched olive-green tarp stretched over a pole frame, two forked poles at the front, a horizontal ridge pole, lashed rope guy lines to stakes, open front and sides, one side weighted down with stones. A bedroll area floor of flattened ground.
```

(`drum_stack` was replaced by single drums in different colours, so they can be placed around: see Catalog 5.)

(`pallet_stack` and `ammo_crate_stack` were replaced by single items in several types, so they can be placed around: see Catalog 6 (pallets) and Catalog 7 (ammo crates).)

### `pipe_stack`: concrete drainage pipe sections stacked
```
Object: a stack of concrete drainage pipe sections, each 2.4 m long, 1.2 m outer diameter, 1.0 m inner, with a socket flange at one end, stacked in a pyramid of 3 on the bottom, 2 in the middle and 1 on top (the end faces show the bore). Grey concrete with stains and chipped lips. Overall 3.6 m x 2.4 m x 2.3 m.
```

### `crate_para`: air-dropped supply crate with its parachute
```
Object: an air-dropped supply crate: a wooden box 1.2 m x 1.0 m x 0.9 m with metal bands and rope handles on the sides, olive paint with a faded stripe, with its parachute collapsed in a crumpled fan of olive canopy panels and tangled suspension lines trailing 2 m away, one canopy corner draped over the crate top.
```

### `boulder`: boulder
```
Object: a large boulder, 2.0 m wide, 1.6 m deep, 1.3 m tall, rough grey granite with lichen patches, a flat sloped top, some cracks, half sunk in the ground. Simple faceted rock silhouette.
```
`_s`: "about 0.8 m wide, 0.6 m tall." `_l`: "about 3.5 m wide, 2.5 m tall, with a deep crack."

### `woodpile`: large stacked woodpile
```
Object: a large stacked woodpile of split logs, 3.0 m long, 0.8 m deep, 1.6 m tall: neat rows of split firewood 0.5 m long with the end grain facing front, held by two crossed-pair vertical stakes at each end and a short plank-and-sheet-metal roof on top overhanging 0.2 m. Weathered grey and brown wood.
```

### `log_pile`: stacked felled logs
```
Object: a stack of felled round logs, 4.0 m long, 2.0 m wide, 1.5 m tall: three layers of debarked pine logs (each about 0.3 m diameter) stacked in a pyramid on two bearer logs, held at the ends by wooden stakes, pale yellow-brown with dark cut ends and a few bark strips.
```

### `trunks_felled`: felled trunks on the ground
```
Object: three felled tree trunks lying on the ground, each about 5 m long and 0.4 m diameter, one crossing over the other two, branches trimmed to stubs, bark grey-brown, cut ends pale. Overall about 5.0 m x 2.0 m x 0.9 m.
```

---

# E. Single small props (one per sheet, use the *sheet* block)

### `wheelbarrow`
```
Object: a farm wheelbarrow, 1.5 m long, 0.6 m wide, 0.7 m tall: a rusted steel tray, wooden handles, one iron-rimmed wheel, two wooden legs, empty, tipped slightly forward.
```

### `bicycle_fallen`
```
Object: an old city bicycle lying on its side, 1.8 m long, 0.6 m wide (handlebar), 1.0 m tall when upright but shown lying flat on the ground in the TOP VIEW and upright in the SIDE VIEW (draw the upright bike, since the model will be tilted in game). Black frame, rusty chain and spokes, a rear carrier rack, a dynamo lamp, flat tyres.
```

### `pram`
```
Object: an abandoned old pram (Kinderwagen), 1.0 m long, 0.55 m wide, 1.0 m tall: a deep curved body shell, a folded hood, four large spoked wheels (rear 0.45 m, front 0.35 m), a curved push handle, chrome-less dark paint, rusted frame, a torn blanket inside.
```

### `shrine`: wayside shrine (Bildstock)
```
Object: a wayside shrine, 0.7 m x 0.7 m footprint, 2.4 m tall: a weathered stone pillar with a pitched stone roof on top, a small arched niche at the front holding a plain wooden cross and a faded small statue, a stepped base 1.0 m x 1.0 m x 0.2 m, moss and chipped corners. Grey and brown.
```

### `laundry_line`
```
Object: a short laundry line between two wooden posts, 4.0 m span: two 2.0 m tall posts with a diagonal brace each, a sagging rope line between them with six pieces of clothing and bed sheets pegged on, a few fallen on the ground, in faded muted colours. Show the line from the front and the side.
```

### `junk_pile`
```
Object: a scavenger's junk pile, about 2.0 m x 1.5 m x 1.0 m: a heap of rusty metal sheets, a broken stove pipe, a bent bed frame, a car wheel rim, wire coils and planks sloppily stacked. Keep clear silhouette in all four views.
```

### `pot_tripod`: cooking pot on a tripod
```
Object: a cooking pot hanging on a tripod over a cold fire spot, 1.4 m tall: three wooden poles lashed at the top with rope, a chain with an iron hook, a blackened cast-iron pot with a lid, a ring of ash and three stones on the ground 0.8 m across.
```

---

# F. Small clutter catalogs (use the *catalog* block)

For each: paste the catalog block, then the line below.

### Catalog 1: metal containers (`jerrycan`, `bucket`, `milk_can`, `tin_cans`)
```
Items (4): 1) a jerrycan 0.35 m x 0.17 m x 0.45 m with a handle, three-line pressed pattern, olive; 2) a galvanised bucket 0.3 m diameter, 0.3 m tall, bent rim, wire handle; 3) a milk can 0.35 m diameter at the base, 0.6 m tall with a narrow neck and lid, two side handles; 4) four tin cans, one crushed, 0.1 m diameter. Rusty, dented, faded paint.
```

### Catalog 2: wood and sacks (`crate`, `sacks`, `firewood`, `planks`, `sawhorse`)
```
Items (7): 1) a closed wooden crate 0.6 m x 0.4 m x 0.4 m with slatted sides; 2) a broken crate with two slats missing and one corner collapsed; 3) a pile of three jute sacks, slumped, one lying open, 0.9 m x 0.6 m x 0.35 m; 4) a firewood bundle of 12 split logs tied with two ropes, 0.5 m long, 0.4 m wide; 5) a plank pile, six planks 2.0 m long stacked 0.25 m high, ends crooked; 6) a wooden sawhorse 0.9 m wide, 0.5 m deep, 0.75 m tall, A-shaped legs with a crossbeam; 7) a tree stump 0.5 m diameter, 0.4 m tall with axe cut marks and root flare.
```

### Catalog 3: luggage and bedding (`suitcase`, `bedroll`, `tarp`, `tyre`, `bottles`)
```
Items (8): 1) a closed leather suitcase 0.65 m x 0.25 m x 0.4 m, two latches, a strap; 2) the same suitcase open flat with clothes spilling out; 3) a rolled bedroll 0.7 m long, 0.25 m diameter, tied with two straps, grey-green blanket; 4) a crumpled olive tarp 1.5 m x 1.2 m x 0.15 m, mostly flat with folds; 5) one car tyre 0.65 m diameter, 0.2 m wide, lying flat; 6) a stack of three tyres; 7) three glass bottles standing, 0.28 m tall; 8) two glass bottles lying, one broken.
```

### Catalog 4: roadside and ruin (`sign_fallen`, `km_stone`, `sign_hazard_small`, `chair_broken`, `newspapers`, `bricks`)
```
Items (6): 1) a fallen road sign lying flat: a round sign 0.6 m diameter on a 2.2 m galvanised pole, pole bent, sign face blank with placeholder bars; 2) a kilometre stone 0.25 m wide, 0.2 m deep, 0.8 m tall with a rounded top and a painted red-and-white band, number as placeholder bars; 3) a small hazard sign on a stake: a 0.4 m x 0.3 m yellow board with a black triangle on a 1.0 m wooden stake; 4) a broken wooden chair with one leg snapped, 0.4 m x 0.4 m x 0.8 m; 5) a few scattered newspaper sheets, flat, curled corners, placeholder text bars; 6) a scattering of 9 red bricks, some broken, 0.22 m x 0.1 m x 0.065 m each.
```

---

### Catalog 5: oil drums in different colours (`drum_red`, `drum_blue`, `drum_green`, `drum_grey`, `drum_yellow`, `drum_black`)
```
Items (10): ten separate steel oil drums, each 0.6 m diameter and 0.9 m tall, ribbed with two rolling rings, a bung cap on top, each in its own colour and wear: 1) rusty red with flaking paint; 2) faded blue; 3) olive green; 4) bare galvanised grey with rust streaks; 5) dull yellow with a black stripe; 6) black tar-stained; 7) the red drum tipped on its side; 8) the blue drum tipped on its side; 9) the green drum with its top open and empty, lid missing; 10) a dented, crushed grey drum. Every drum is clearly separate, no stacking, and all dented and weathered differently.
```

### Catalog 6: pallets of different types (`pallet_euro`, `pallet_block`, `pallet_plain`, `pallet_broken`, `pallet_half`, `pallet_tilted`)
```
Items (8): eight separate wooden pallets, each drawn lying flat in a SIDE VIEW and a TOP VIEW, weathered, no stacking: 1) a euro pallet 1.2 m x 0.8 m x 0.144 m, nine blocks, three bottom boards, grey timber; 2) a block pallet 1.2 m x 1.0 m x 0.15 m with nine square blocks and clean pale timber; 3) a plain two-way pallet 1.2 m x 1.0 m x 0.12 m with three long runners and top boards only; 4) a broken pallet with three top boards missing, one runner snapped and hanging; 5) a half pallet 0.8 m x 0.6 m x 0.14 m; 6) a pallet with dark stained, damp, mossy boards; 7) a pallet with a painted olive stencil band and the corners chipped; 8) a pallet tipped up on its long edge, leaning, shown standing. Every pallet clearly different in board count, colour and damage.
```

### Catalog 7: ammunition crates of different types (`ammo_crate_rifle`, `ammo_crate_long`, `ammo_can`, `ammo_crate_shell`, `ammo_crate_grenade`, `ammo_crate_open`, `ammo_crate_broken`)
```
Items (8): eight separate military ammunition containers, no stacking, olive-drab, grey-green or tan paint, stencil areas as plain blank rectangles (no text), worn paint and scuffs: 1) a wooden rifle ammunition crate 0.5 m x 0.3 m x 0.2 m with rope handles on the ends and a hinged lid; 2) a larger wooden crate 0.8 m x 0.4 m x 0.3 m with metal corner reinforcements, latch lid ajar; 3) a steel ammunition can 0.3 m x 0.15 m x 0.2 m with a folding handle and a latch lid; 4) a long wooden crate for mortar shells 1.0 m x 0.3 m x 0.25 m with two rope handles; 5) a small grenade box 0.35 m x 0.25 m x 0.2 m with a hinged lid and a wire catch; 6) a crate with the lid off, empty, the lid lying beside it; 7) a tall artillery shell crate 0.4 m x 0.4 m x 0.8 m with a lifting rope; 8) a broken crate with split slats and one end collapsed.
```

# Counts

35 big-prop sheets (9 rural, 11 road and village, 5 aftermath, 10 camp and supply), 7 single small props, 7 catalog sheets covering the other small items (the drums, pallets and ammo crates are catalogs 5, 6 and 7: one prop per type, no stacks), plus the variant lines. Tell me which sheet you generated and I run the modelling workflow for it (`/blender-object-bundle:vehicle-modeling` approach adapted to props, one prop at a time).
