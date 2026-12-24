# Weapon, item and leftover prop reference prompts: one block per sheet

Date: 2026-12-25. For the designer's image model (Nano Banana), same workflow as `character-reference-prompts.md`, `prop-reference-prompts-ready.md` and `vegetation-ground-reference-prompts.md`. It covers every model made before the reference-sheet standard, so each can be drawn first and then modelled again from the sheet. 25 sheets.

- Each block is complete: paste it alone. Save the picture under its object id in `.superpowers/vehicle-ref/items/` (git-excluded; references are never committed).
- **Weapons take two sheets.** `_a` shows the weapon assembled, `_b` shows its parts. Generate `_a` first and attach it to the `_b` prompt.
- Keep the style the same across weapons: once the first weapon sheet is right, attach it to the next weapon's `_a` prompt and add "Match the drawing style of the attached image, but draw a different subject."
- **Reject a sheet that shows** real lettering or markings, two sides of a weapon that do not match, or a part missing in one view.
- When a model is finished, add "(done)" to its heading and update the table.

## What the game shows today (checked 2026-12-25)

| Group | In the game now | What to draw |
|---|---|---|
| Player | old smooth body (Allied), old box body (Soviet) | nothing: the new Allied and Soviet riflemen are built and can take over |
| Human bots | the new soldiers (13 of 17; the four holdouts have no bot type yet) | nothing |
| Bosses, Albrecht | not in raids | nothing: 12 new models are built |
| Worn helmets T1 and T2, flak vests T1 and T2 | new models | nothing |
| Weapons | `ak_type` and `fal_type`: old models. `em2`, `mg_type`, `pistol`: plain boxes, only their magazines have (old) models | section 1 |
| Weapon attachments | old models; `clamp_scope_base` is a box | section 2 |
| Grenades | old models; `throwable_bottle` and `throwable_rock` show as a small ball | section 3 |
| Hunting stand, crawl pipe, campfire | old models | section 4 |
| Beech, oak, Scots pine, spruce | old models | `vegetation-ground-reference-prompts.md`, "Old trees to remake" |
| Food, medical, ammunition, loot items | plain boxes; old models exist but nothing shows them | section 5, lowest priority |
| Vehicles, buildings, other props and plants, ground | new, made from sheets | nothing |

Needs code, not a sheet: the helicopter that lands at an extraction is made of boxes although `vehicle_helicopter_allied.glb` is finished, and dead bodies are boxes.

Never had a model, so not listed as old and no prompt yet: combat knife, entrenching tool, light and field rig, satchel, field pack, secure pouch and case, prototype vest T4, the two canisters, the Ewigstein shard, banknotes, keys and papers.

## Calls I made (change any)

- Sizes come from today's models, so parts, hands and sights keep fitting. The EM-2, the machine gun and the pistol have no model yet: their overall sizes are those of the real weapons, and the EM-2 is longer than its placeholder box (0.89 m instead of 0.70 m).
- EM-2: drawn with its built-in tube sight, without magnification. The parts spec lists a magnifying sight only as an idea.
- The barrel, grip and bolt are drawn as separate parts even where today's model has them fused to the body, so they can be swapped later. The machine gun's bipod is built in; it is drawn separately only so its legs can fold.
- The unused `makarov_pm` model gets no sheet: no weapon in the game uses it.
- Relic grenades carry no markings.

## 1. Weapons (in the game now)

Generate sheet `_a` first, then attach it to the `_b` prompt.


### `ak_type_a`: Eastern assault rifle, assembled
```
Object id: ak_type_a
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE firearm for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at the top with the muzzle pointing left, RIGHT SIDE VIEW large below it with the muzzle pointing right, TOP VIEW below that with the muzzle pointing left, FRONT VIEW and REAR VIEW small in a column on the right. All views drawn at the SAME scale, aligned on shared guide lines (thin dashed lines at the barrel axis, the bottom of the grip and the bottom of the magazine). Every part that sticks out (sights, bolt handle, levers, trigger, sling loops) clearly visible in at least two views. Small caption under each view in capital letters and nothing else written except the object id title. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: an Eastern assault rifle with a stamped steel receiver, 880 mm long in total, 45 mm wide at the receiver. Dark grey-black steel; reddish-brown wooden stock, pistol grip and two-piece handguard. Ribbed stamped dust cover on top of the receiver, gas tube above the barrel, a hooded front sight on a tall post near the muzzle, a notched rear sight in front of the dust cover, a long selector lever and the bolt handle on the right side, a cleaning rod under the barrel. Strongly curved ribbed steel magazine for 30 rounds, reaching about 190 mm below the receiver. The muzzle ends in a plain short threaded collar, no compensator, no bayonet, no sling, no scope.
```

### `ak_type_b`: Eastern assault rifle, parts
```
Object id: ak_type_b
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic parts sheet of ONE firearm for a video game, taken apart, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Same firearm, same colours and same scale as the attached sheet. Each part lies alone in its own cell of a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title. Draw each part twice at the same scale: SIDE VIEW with the muzzle end pointing left, and the END or TOP VIEW that shows its thickness best. Show the end where the part joins the weapon clearly, with nothing hidden. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Parts (7): 1) the weapon body: receiver with dust cover, bolt handle, trigger and barrel with front sight, WITHOUT stock, handguard, grip and magazine; 2) the wooden stock, 222 mm long, 105 mm tall at the butt, with a steel butt plate and a sling loop; 3) the wooden handguard, lower and upper half with the gas tube, 150 mm long; 4) the wooden pistol grip; 5) the curved 30-round magazine, 187 mm tall, with the top cartridge visible; 6) the barrel, 415 mm, with gas block, front sight and cleaning rod; 7) the bolt carrier with its handle.
```

### `fal_type_a`: Western battle rifle, assembled
```
Object id: fal_type_a
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE firearm for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at the top with the muzzle pointing left, RIGHT SIDE VIEW large below it with the muzzle pointing right, TOP VIEW below that with the muzzle pointing left, FRONT VIEW and REAR VIEW small in a column on the right. All views drawn at the SAME scale, aligned on shared guide lines (thin dashed lines at the barrel axis, the bottom of the grip and the bottom of the magazine). Every part that sticks out (sights, bolt handle, levers, trigger, sling loops) clearly visible in at least two views. Small caption under each view in capital letters and nothing else written except the object id title. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: a long Western battle rifle, 1090 mm long in total, 45 mm wide at the receiver. Dark grey-black steel; warm brown wooden stock, pistol grip and handguard. Slim machined receiver with a smooth rounded top cover, a folding carrying handle lying flat on the right side, the cocking handle on the left side, a long slim barrel with the gas tube above it, a front sight on a triangular post, a round peep rear sight, a long slotted flash hider. Straight box magazine for 20 rounds, 74 mm long, reaching about 115 mm below the receiver. No bayonet, no bipod, no sling, no scope.
```

### `fal_type_b`: Western battle rifle, parts
```
Object id: fal_type_b
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic parts sheet of ONE firearm for a video game, taken apart, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Same firearm, same colours and same scale as the attached sheet. Each part lies alone in its own cell of a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title. Draw each part twice at the same scale: SIDE VIEW with the muzzle end pointing left, and the END or TOP VIEW that shows its thickness best. Show the end where the part joins the weapon clearly, with nothing hidden. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Parts (8): 1) the weapon body: receiver, trigger and barrel, WITHOUT stock, handguard, grip and magazine; 2) the wooden stock, 234 mm long, 138 mm tall at the butt, with a dark butt plate; 3) the wooden handguard, 226 mm long, with a row of small round cooling holes on each side; 4) the pistol grip; 5) the straight 20-round magazine, 32 mm thick; 6) the smooth top cover, 230 mm long; 7) the barrel, 533 mm, with gas block, front sight and flash hider; 8) the bolt carrier with its bolt.
```

### `em2_a`: prototype bullpup rifle, assembled
```
Object id: em2_a
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE firearm for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at the top with the muzzle pointing left, RIGHT SIDE VIEW large below it with the muzzle pointing right, TOP VIEW below that with the muzzle pointing left, FRONT VIEW and REAR VIEW small in a column on the right. All views drawn at the SAME scale, aligned on shared guide lines (thin dashed lines at the barrel axis, the bottom of the grip and the bottom of the magazine). Every part that sticks out (sights, bolt handle, levers, trigger, sling loops) clearly visible in at least two views. Small caption under each view in capital letters and nothing else written except the object id title. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: a rare prototype bullpup rifle from the early 1950s, 890 mm long in total, 55 mm wide. The magazine sits BEHIND the pistol grip, inside the stock. Dark grey-black steel body; warm brown wooden handguard, pistol grip, cheek piece and butt. A carrying handle on top holds a short built-in tube sight without magnification, with small folding iron sights beside it. The cocking handle is on top of the front half, the ejection port on the right side above the magazine. Long slim barrel with a short slotted flash hider. Slightly curved box magazine for 20 rounds. One compact piece, nothing can be swapped except the magazine. No bayonet, no sling.
```

### `em2_b`: prototype bullpup rifle, parts
```
Object id: em2_b
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic parts sheet of ONE firearm for a video game, taken apart, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Same firearm, same colours and same scale as the attached sheet. Each part lies alone in its own cell of a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title. Draw each part twice at the same scale: SIDE VIEW with the muzzle end pointing left, and the END or TOP VIEW that shows its thickness best. Show the end where the part joins the weapon clearly, with nothing hidden. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Parts (3): 1) the complete rifle WITHOUT its magazine, with the empty magazine opening clearly visible from the side and from below; 2) the 20-round magazine, 183 mm tall, 89 mm long, 30 mm thick, with the top cartridge visible; 3) the carrying handle with the built-in tube sight, seen from the side, the front and the rear.
```

### `mg_type_a`: belt-fed machine gun, assembled
```
Object id: mg_type_a
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE firearm for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at the top with the muzzle pointing left, RIGHT SIDE VIEW large below it with the muzzle pointing right, TOP VIEW below that with the muzzle pointing left, FRONT VIEW and REAR VIEW small in a column on the right. All views drawn at the SAME scale, aligned on shared guide lines (thin dashed lines at the barrel axis, the bottom of the grip and the bottom of the magazine). Every part that sticks out (sights, bolt handle, levers, trigger, sling loops) clearly visible in at least two views. Small caption under each view in capital letters and nothing else written except the object id title. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: a belt-fed general-purpose machine gun, 1220 mm long in total, 11.5 kg, 70 mm wide at the receiver. Dark grey-black stamped steel, dark brown butt stock. Long square barrel housing with a row of elongated oval cooling holes on each side, a cone-shaped muzzle booster, a flat hinged feed cover on top, a cocking handle on the right side, a pistol grip with trigger under the rear of the receiver, a low flip-up rear sight and a front sight on the barrel housing. A folding bipod under the front end, drawn folded back along the housing. A round steel belt drum for 50 rounds hangs on the LEFT side of the feed cover, a few brass cartridges of the belt visible going in. No tripod, no scope, no sling.
```

### `mg_type_b`: belt-fed machine gun, parts
```
Object id: mg_type_b
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic parts sheet of ONE firearm for a video game, taken apart, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Same firearm, same colours and same scale as the attached sheet. Each part lies alone in its own cell of a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title. Draw each part twice at the same scale: SIDE VIEW with the muzzle end pointing left, and the END or TOP VIEW that shows its thickness best. Show the end where the part joins the weapon clearly, with nothing hidden. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Parts (7): 1) the weapon body: receiver, barrel housing, sights and butt stock, WITHOUT barrel, belt drum, grip and bipod; 2) the barrel, 565 mm, alone; 3) the pistol grip with trigger housing; 4) the round belt drum, 210 mm tall with its handle, 175 mm wide, 125 mm deep, with a short piece of cartridge belt coming out; 5) the bipod with the legs open; 6) the feed cover drawn closed and drawn open; 7) the bolt.
```

### `pistol_a`: Western service pistol, assembled
```
Object id: pistol_a
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE firearm for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at the top with the muzzle pointing left, RIGHT SIDE VIEW large below it with the muzzle pointing right, TOP VIEW below that with the muzzle pointing left, FRONT VIEW and REAR VIEW small in a column on the right. All views drawn at the SAME scale, aligned on shared guide lines (thin dashed lines at the barrel axis, the bottom of the grip and the bottom of the magazine). Every part that sticks out (sights, bolt handle, levers, trigger, sling loops) clearly visible in at least two views. Small caption under each view in capital letters and nothing else written except the object id title. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: a Western service pistol, 216 mm long, 140 mm tall, 35 mm wide. Dark grey-black metal with black ribbed plastic grip panels. The front half of the barrel is exposed: the slide is open on top and the barrel sticks out in front of it. Rounded slide with grooves at the rear, an external hammer, a safety lever on the left side of the slide, a small blade front sight on the barrel's front ring, a notched rear sight, a round trigger guard, a slim slightly slanted grip with a small lanyard loop at the heel. The magazine sits flush inside the grip.
```

### `pistol_b`: Western service pistol, parts
```
Object id: pistol_b
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic parts sheet of ONE firearm for a video game, taken apart, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Same firearm, same colours and same scale as the attached sheet. Each part lies alone in its own cell of a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title. Draw each part twice at the same scale: SIDE VIEW with the muzzle end pointing left, and the END or TOP VIEW that shows its thickness best. Show the end where the part joins the weapon clearly, with nothing hidden. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Parts (5): 1) the frame with trigger, hammer and grip, WITHOUT slide, barrel and grip panels; 2) the slide with its open top and rear grooves; 3) the barrel, 125 mm, with the front sight; 4) the left and right black grip panels; 5) the 8-round magazine, 114 mm tall, 42 mm long, 15 mm thick, with the top cartridge visible.
```

## 2. Weapon attachments (in the game now)


### `catalog_w1_optics_and_mounts`: scopes and scope mounts
```
Object id: catalog_w1_optics_and_mounts
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (4): 1) `scope_4x_east`: an Eastern 4x rifle scope, 342 mm long, dark grey, with a rubber eye cup at the rear, two adjustment drums, and its own side bracket with a clamping lever hanging down on one side, 124 mm tall in total; 2) `scope_4x_west`: a slim Western 4x rifle scope, 217 mm long, 46 mm wide, black tube with a wider front bell, two small adjustment caps, and two low clamp feet underneath; 3) `side_dovetail_mount`: a black steel side bracket, 112 mm long, 65 mm tall, that clamps to the left side of a receiver with a lever and carries a short ribbed rail on top; 4) `clamp_scope_base`: a black steel top cover with a short ribbed rail on it, 230 mm long, 40 mm wide, with two clamp screws at the side.
```

### `catalog_w2_muzzle_and_underbarrel`: muzzle, bipod, light
```
Object id: catalog_w2_muzzle_and_underbarrel
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct; draw this sheet large, the parts are small. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (3): 1) `slant_compensator`: a small steel muzzle compensator, 42 mm long, 24 mm diameter, its front cut off at an angle like a spoon; 2) `clamp_on_bipod`: a light steel bipod, 234 mm long folded, with a clamp for the barrel and small feet; draw it folded and also with the legs open; 3) `weapon_flashlight_clamp`: a round metal flashlight, 180 mm long, 44 mm wide at the head, held by two steel clamps and black tape for fixing under a rifle barrel.
```

## 3. Grenades and throwables (in the game now)


### `catalog_g1_frag_grenades`: fragmentation grenades
```
Object id: catalog_g1_frag_grenades
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct; the pin with its ring and the safety lever are separate parts and must be clearly visible. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (5): 1) `defensive_frag_grenade`: an Eastern defensive grenade, 122 mm tall, 55 mm body, dull olive cast-iron body cut into chunky square segments, thin fuse on top with ring and lever; 2) `offensive_frag_grenade`: an Eastern offensive grenade, 111 mm tall, 57 mm body, smooth dark green egg shape with one seam around the middle, thin fuse with ring and lever; 3) `frag_grenade`: a Western round grenade, 93 mm tall, 64 mm ball, smooth olive green, yellow band near the top, wide curved lever, ring; 4) `egg_grenade`: an old relic grenade, 103 mm tall, 60 mm smooth dark grey egg shape, a seam around the middle, a small domed pull cap on top, no lever, chipped paint; 5) `stick_grenade`: an old relic stick grenade, 370 mm long, 70 mm dark grey steel head on a long brown wooden handle with a metal screw cap at the end, no markings.
```

### `catalog_g2_special_grenades`: smoke, gas, stun, fire
```
Object id: catalog_g2_special_grenades
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct; the pin with its ring and the safety lever are separate parts and must be clearly visible. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (6): 1) `concussion_grenade`: a black cylinder, 128 mm tall, 54 mm wide, yellow band, ring and lever; 2) `smoke_grenade_east`: a slim cardboard tube, 225 mm tall, 47 mm wide, tan with a dark cap at each end and one grey band, no lever; 3) `smoke_grenade_west`: an olive cylinder, 138 mm tall, 60 mm wide, a coloured dull red band at the top, small holes in the lid, ring and lever; 4) `tear_gas_grenade`: a grey cylinder, 133 mm tall, 60 mm wide, two dull red bands, ring and lever; 5) `stun_grenade_prototype`: an experimental grenade, 118 mm tall, 53 mm wide, dark steel tube with a row of tall slots around the middle and brass-coloured end rings, ring and lever; 6) `thermite_grenade`: a grey cylinder, 143 mm tall, 63 mm wide, one wide dull red band, ring and lever.
```

### `catalog_g3_flare_and_bottles`: flare, bottles, rock
```
Object id: catalog_g3_flare_and_bottles
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (4): 1) `signal_flare`: a hand flare, 220 mm tall, 38 mm wide, dull red tube with a black cap and a brass-coloured base; 2) `molotov_cocktail`: a dark green glass bottle, 285 mm tall, half full of brown liquid, a dirty rag stuffed in the neck and hanging down; 3) `throwable_bottle`: an empty brown glass bottle, 210 mm tall, 60 mm wide, with a worn blank paper label; 4) `throwable_rock`: an angular grey fieldstone, 90 mm wide, 60 mm tall, with a few large flat faces.
```

## 4. Props built without a sheet (in the game now)


### `prop_common_hunting_stand`
```
Object id: prop_common_hunting_stand
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic four-view reference sheet of ONE object, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at top, TOP VIEW large below it, FRONT VIEW and REAR VIEW smaller in a column on the right, all at the SAME scale on a shared thin ground line with thin dashed guide lines at key heights. Small caption under each view in capital letters and nothing else written except the object id title at the top. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: a raised wooden hunting stand, 1.8 m wide, 2.1 m deep, 4.9 m tall. Four slightly splayed timber legs with diagonal braces, an open plank platform 4.0 m above the ground, a waist-high rail 0.9 m tall around it with a gap where the ladder arrives, no roof and no walls. A straight ladder with square rungs leads up the front to that gap; the ladder and the gap stay clear, because the player climbs there. The space under the platform is open. Grey weathered wood, a little moss, one loose board.
```

### `prop_common_pipe_crawl`
```
Object id: prop_common_pipe_crawl
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic four-view reference sheet of ONE object, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at top, TOP VIEW large below it, FRONT VIEW and REAR VIEW smaller in a column on the right, all at the SAME scale on a shared thin ground line with thin dashed guide lines at key heights. Small caption under each view in capital letters and nothing else written except the object id title at the top. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: one large concrete drainage pipe section lying on its side, 4.0 m long, 1.33 m outside and 1.0 m inside diameter, wide open at both ends so a person can crawl through. One end has a thicker collar. Pale grey concrete, chipped rims with a little rusty steel showing, a crack, moss and dirt along the bottom. The inside is smooth, dark and empty.
```

### `prop_common_campfire`: both versions, cold and lit, on one sheet
```
Object id: prop_common_campfire
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic four-view reference sheet of ONE object, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Layout: LEFT SIDE VIEW large at top, TOP VIEW large below it, FRONT VIEW and REAR VIEW smaller in a column on the right, all at the SAME scale on a shared thin ground line with thin dashed guide lines at key heights. Small caption under each view in capital letters and nothing else written except the object id title at the top. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Object: a campfire ring, 1.15 m wide. A circle of eight to ten angular fieldstones about 12 cm tall, soot-blackened on the inside. Draw it twice, side by side, in every view: LEFT the cold version with grey ash and a few charred stubs, RIGHT the burning version with crossed logs stacked to about 45 cm tall, charred black with dull orange embers and four or five simple flat-sided flames in dull red, orange and yellow. No smoke.
```

## 5. Items made in the old look but not shown in the game yet

The models exist, but nothing in the game displays them: a dropped or lying item is a plain box. Lowest priority; do these when dropped items get their real models.


### `catalog_i1_ammunition`: cartridge boxes
```
Object id: catalog_i1_ammunition
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (6): 1) `ammo_7_62x39`: a tan cardboard box, 88 x 72 x 56 mm, with two short steel-grey cartridges beside it; 2) `ammo_7_62x51`: a brown cardboard box, 102 x 90 x 72 mm, with two long brass cartridges; 3) `ammo_7_62x51_sport`: a cream box with a dull red band, 102 x 90 x 72 mm, with two long brass cartridges; 4) `ammo_7_92x57`: a flat old worn tan box, 115 x 96 x 38 mm, with two long brass cartridges; 5) `ammo_280`: a narrow upright cream box, 56 x 120 x 68 mm, with two medium brass cartridges; 6) `ammo_9x19`: a small tan box, 61 x 100 x 44 mm, with two short pistol cartridges.
```

### `catalog_i2_medical`: medical
```
Object id: catalog_i2_medical
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (8): 1) `bandage`: a rolled white cloth bandage in a paper band, 100 x 54 mm; 2) `tourniquet`: a coiled olive strap with a wooden winding stick and steel buckle, 80 x 97 mm; 3) `splint`: two flat wooden splints strapped together, 226 x 101 mm; 4) `morphine`: a small white carton with a dull red band and a syringe tube, 85 x 34 mm; 5) `field_medkit`: an olive metal case, 204 x 115 x 72 mm, with a plain red cross on a white patch; 6) `surgery_kit`: a grey-green metal case with two latches and a handle, 300 x 224 x 89 mm, plain red cross on a white patch; 7) `potassium_iodide_tablets`: a small round tin, 51 mm wide, 23 mm tall; 8) `penicillin_vials`: five small glass vials with grey caps in a cardboard tray, 76 x 31 x 46 mm.
```

### `catalog_i3_cans`: cans
```
Object id: catalog_i3_cans
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (5): 1) `canned_food`: a can 78 mm wide, 110 mm tall, tan label with a red band; 2) `canned_stewed_meat`: a wide can 103 mm, 80 mm tall, bare greased metal with a small red band; 3) `canned_buckwheat_porridge_with_meat`: a wide can 103 mm, 90 mm tall, bare metal with a dark green band; 4) `canned_peaches`: a can 87 mm wide, 115 mm tall, faded orange label; 5) `canned_sardines`: a flat oval tin 113 x 60 x 26 mm with a rolled key on the lid.
```

### `catalog_i4_dry_food`: bread, rations, coffee
```
Object id: catalog_i4_dry_food
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (7): 1) `army_bread_loaf`: a dark brown loaf, 220 x 100 x 89 mm, with cuts on top; 2) `crispbread_pack`: a flat square paper pack, 112 x 110 x 36 mm, dull red band; 3) `hardtack_crackers`: a small tan paper pack tied with string, 92 x 70 x 41 mm; 4) `chocolate_bar`: a brown wrapped bar with foil ends, 140 x 62 x 13 mm; 5) `ration_pack`: an olive pouch, 170 x 92 x 36 mm, grey band; 6) `nato_combat_ration`: a plain olive-brown carton, 200 x 110 x 71 mm; 7) `real_coffee_beans`: a dark brown paper bag with a folded top, 192 x 100 x 51 mm, plain cream label.
```

### `catalog_i5_drinks`: drinks
```
Object id: catalog_i5_drinks
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (4): 1) `water_canteen`: an olive metal canteen, 215 mm tall, 127 mm wide, 76 mm deep, black screw cap; 2) `bottled_mineral_water`: a green glass bottle, 242 mm tall, blank white label with a red band; 3) `eastern_cola`: a brown glass bottle, 212 mm tall, red cap, blank label; 4) `vodka_bottle`: a clear glass bottle with a long neck, 315 mm tall, blank white label with a red band.
```

### `catalog_i6_tools_and_parts`: tools and electronics
```
Object id: catalog_i6_tools_and_parts
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (9): 1) `wrench_set`: a rolled canvas pouch with wrench ends sticking out, 252 x 72 mm; 2) `bolt_cutters`: bolt cutters with dull red grips, 420 mm long; 3) `duct_tape`: a roll of grey tape, 100 mm wide, 48 mm tall; 4) `box_of_screws`: a small cardboard box of screws with the lid half open, 82 x 60 x 42 mm; 5) `copper_wire_spool`: a spool of copper wire, 100 mm wide, 74 mm tall; 6) `flashlight_bulbs`: a card with two small bulbs, 90 x 62 mm; 7) `vacuum_tubes`: four glass radio tubes standing in a grey carton, 81 x 81 x 120 mm; 8) `transistor_radio`: a brown portable radio with a speaker grille, a dial and an antenna, 200 mm wide, 55 mm deep, 130 mm tall without antenna; 9) `gas_mask_filter`: an olive metal filter can with a black screw neck, 102 mm wide, 98 mm tall.
```

### `catalog_i7_valuables`: valuables, cigarettes, brass
```
Object id: catalog_i7_valuables
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate objects for a video game, made for a 3D modeler. 4:3 landscape. Plain light grey-blue background. Each item gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the item twice at the same scale: a FRONT or SIDE VIEW and a TOP VIEW, on a thin ground line. All cells use the SAME scale so relative sizes are correct, except the ring and the tooth crown, which are drawn five times larger. Labels on packets and cans are plain coloured bands and blocks, never letters. Flat, clean game-concept illustration: crisp dark outlines, flat muted colours with light wear on edges and a little grime, simple chunky readable shapes that a low-poly game model can copy, no fine texture, no gradients. Strictly orthographic: no perspective, no foreshortening, no cast shadows, no 3/4 views. No people, no hands, no logos, no brand names, no readable text, no military or political symbols, no scenery. Setting: Central Europe, 1970.

Items (8): 1) `gold_wedding_ring`: a plain gold ring, 21 mm; 2) `gold_tooth_crown`: a gold tooth crown, 11 mm; 3) `silver_cigarette_case`: a flat silver case with engraved lines, 97 x 87 x 12 mm; 4) `pocket_watch`: a gold pocket watch with a plain dial, 48 mm, short ring on top; 5) `wristwatch`: a steel military watch with a black dial on an olive strap, 200 mm long laid flat; 6) `western_cigarettes`: a white and dull red pack, 85 x 56 x 23 mm; 7) `eastern_cigarettes`: a tan and dark blue pack, 80 x 60 x 21 mm; 8) `spent_brass`: an open cloth bag of empty brass cases, 190 x 129 x 153 mm, a few cases lying beside it.
```
