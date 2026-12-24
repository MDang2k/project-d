# Vegetation and ground reference prompts: one block per sheet

Date: 2026-12-18. For the designer's image model (Nano Banana), same workflow as `prop-reference-prompts-ready.md`. List source: `docs/superpowers/specs/maps/terrain-vegetation-design.md` section 7.

- Each block is complete: paste it alone. Every variant is its own block. Trees, bushes and hedges are three-view sheets; small plants share catalog sheets; grounds are **tileable top-down swatches with no title** (text would spoil the texture: name the saved file after the block id).
- Autumn variants: generate the summer sheet first, then attach it to the autumn prompt and add: "Same tree as the attached image, same shape and branches, only the leaves change."
- If a ground swatch shows seams, ask the model: "Make it seamlessly tileable: the left edge must continue into the right edge and the top into the bottom." Save as `ground_<nn>_<name>.png`.
- Suggested folder (git-excluded like the other references): `.superpowers/vehicle-ref/vegetation/`.

## Status (2026-12-20)

The first 57 sheets are done; 18 sheets for the old trees were added on 2026-12-25 and are still to do. Done means: the model is in `assets/models/props/vegetation/` (textures: `assets/textures/ground/`) and imported into Godot. Finished sheets also carry "(done)" in their heading below. Update both when a model is finished.

| Group | Done | Still to do |
|---|---|---|
| Birch | `birch_01`, `birch_02`, both with `_autumn` | |
| Fruit trees | `fruit_tree_01` (apple), `fruit_tree_02` (pear), both with `_autumn` | |
| Willow, poplar | `willow_01`, `poplar_01`, both with `_autumn` | |
| Dead and dying trees | `snag_01`, `tree_dying_01`, `tree_dying_02` | |
| Beech and oak | old models in the game: `beech_01` to `_03`, `oak_01` to `_03`, all with `_summer` | all 12 sheets, see "Old trees to remake" |
| Conifers | old models in the game: spruce `pine_01` to `_03`, `scots_pine_01` to `_03` | all 6 sheets, see "Old trees to remake" |
| Saplings and thicket | `sapling_birch`, `sapling_spruce`, `spruce_thicket_01` | |
| Bushes | `bush_s`, `bush_m`, `bush_l`, each with `_autumn` | |
| Hedge | `hedge_section`, `hedge_end` (4 m long, as its picture shows), each with `_autumn` | |
| Fallen log | `log_fallen_01` (6.2 m long, as its picture shows) | |
| Small plants (in `plants/`; sizes from the prompts, the pictures are out of scale) | `catalog_plants_1_grasses`: `grass_short`, `grass_tall`, `rye_thistle`, `reed`, `grass_dry`, `grass_rimed`<br>`catalog_plants_2_undergrowth`: `bramble`, `fern`, `nettle`, `poppy`, `cornflower`, `dandelion`<br>`catalog_plants_3_floor_and_plots`: `twigs`, `branch_dead`, `cones_bark`, `cabbage_row`, `potato_row`, `tilled_end` | |
| Ivy | `catalog_ivy`: `ivy_01`, `ivy_02`, `ivy_03` | |
| Ground textures (in `assets/textures/ground/`, from `tools/ground_textures.py`) | all 24, `ground_00` to `ground_23` | optional: a new `ground_17_frost_grass` picture (its blades come out about 60 cm long) |

The reference pictures for all sheets are in.

## Trees, bushes and hedges

### `birch_01` (done)
```
Object id: birch_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature silver birch, about 16 m tall, crown 7 m wide: a slim white trunk with black horizontal marks and dark rough bark at the base, slender upward branches with thin hanging twigs, a light open oval crown of small bright green leaves in loose clumps, sky visible through it.
```

### `birch_01_autumn` (done)
```
Object id: birch_01_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature silver birch, about 16 m tall, crown 7 m wide: a slim white trunk with black horizontal marks, slender branches with thin hanging twigs, a light open oval crown in early autumn: leaves turned yellow and pale gold, a quarter of them already fallen, so the branches show more.
```

### `birch_02` (done)
```
Object id: birch_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a leaning twin-stemmed silver birch, about 13 m tall: two white trunks forking from one base at knee height and leaning apart, irregular narrow crown of small bright green leaves in loose clumps, a few dead lower twigs.
```

### `birch_02_autumn` (done)
```
Object id: birch_02_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a leaning twin-stemmed silver birch, about 13 m tall: two white trunks forking from one base at knee height and leaning apart, irregular narrow crown in autumn: yellow and gold leaves, a third already fallen.
```

### `fruit_tree_01` (done)
```
Object id: fruit_tree_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old unpruned apple tree from an abandoned village orchard, about 6 m tall, crown 6 m wide: short thick gnarled trunk that splits low into crooked branches, a wide rounded dense crown of dark green leaves with a few small green-red apples, water shoots sticking straight up from the branches because nobody pruned it for years.
```

### `fruit_tree_01_autumn` (done)
```
Object id: fruit_tree_01_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old unpruned apple tree, about 6 m tall, crown 6 m wide: short thick gnarled trunk splitting low into crooked branches, water shoots sticking up; leaves turned brown and dull orange, half fallen, a few shrivelled apples still hanging.
```

### `fruit_tree_02` (done)
```
Object id: fruit_tree_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old tall pear tree from an abandoned orchard, about 9 m tall, crown 5 m wide: straight dark furrowed trunk, upright narrow pyramid crown of glossy dark green leaves, one broken dead branch hanging down on one side.
```

### `fruit_tree_02_autumn` (done)
```
Object id: fruit_tree_02_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old tall pear tree, about 9 m tall, crown 5 m wide: straight dark furrowed trunk, upright narrow pyramid crown with leaves turned dark red and orange-brown, half fallen, one broken dead branch hanging down.
```

### `willow_01` (done)
```
Object id: willow_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature weeping willow (Trauerweide) on a riverbank, about 14 m tall and 14 m wide: a thick short trunk with grey to dark brown deeply furrowed bark, leaning slightly toward the water, splitting at 2.5 m into a few big arching limbs; from them hang long thin flexible branches in drooping curtains that reach almost to the ground all around, forming a dome you could stand inside. Leaves narrow and spear-shaped, light green with silvery undersides, in long hanging strands with gaps between the strands where the branches show. Not pruned for years: a few dead twigs and one broken limb.
```

### `willow_01_autumn` (done)
```
Object id: willow_01_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature weeping willow on a riverbank, about 14 m tall and 14 m wide: thick short trunk with furrowed grey-brown bark leaning slightly toward the water, a few big arching limbs, long drooping curtains of thin branches reaching almost to the ground; the narrow spear-shaped leaves turned golden-yellow, a third already fallen so the hanging branches show through the curtains.
```

### `poplar_01` (done)
```
Object id: poplar_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a tall Lombardy poplar, the kind planted in rows along country roads, about 24 m tall but only 4 m wide: a narrow column-shaped crown from near the ground to the top, branches pointing steeply upward hugging the trunk, small dark green leaves, grey ridged bark at the base.
```

### `poplar_01_autumn` (done)
```
Object id: poplar_01_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a tall Lombardy poplar, about 24 m tall and 4 m wide, narrow column-shaped crown with steep upward branches; leaves turned bright yellow and pale brown, the top third already bare.
```

### `snag_01` (done)
```
Object id: snag_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a dead standing tree (snag), about 10 m tall: a grey barkless trunk with peeling bark strips at the base, the top snapped off jaggedly, four or five thick bare dead branches pointing in different directions, woodpecker holes, a bracket fungus on the side. No leaves.
```

### `tree_dying_01` (done)
```
Object id: tree_dying_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a dying beech tree near something wrong, about 14 m tall: a smooth grey trunk, half of the crown bare dead twigs and the other half thin clumps of leaves turned orange and brown out of season, as if autumn came early to only this tree; some bark split open.
```

### `tree_dying_02` (done)
```
Object id: tree_dying_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a dying oak, about 12 m tall: a thick furrowed trunk, wide crooked branches, most of the crown bare, a few sparse clumps of brown and rust-orange dead leaves clinging on, dead twigs everywhere.
```

### `sapling_birch` (done)
```
Object id: sapling_birch
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a young self-sown birch sapling growing in an abandoned field, about 3 m tall: a thin white stem 4 cm thick, a few slender branches, a small loose crown of bright green leaves.
```

### `sapling_spruce` (done)
```
Object id: sapling_spruce
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a young self-sown spruce, about 2.2 m tall: a narrow cone of dense dark green needled branches in tiers down to the ground, a single upright leading shoot at the top.
```

### `spruce_thicket_01` (done)
```
Object id: spruce_thicket_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a dense thicket of about seven young spruces growing close together, each 1.8 to 3 m tall, the clump about 3.5 m wide: overlapping dark green needled cones reaching the ground with no gaps, impossible to see through, a few brown dead lower branches.
```

### `bush_s` (done)
```
Object id: bush_s
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a small wild broadleaf bush (young hazel), about 0.9 m tall and 1.1 m wide: a few thin stems from one base, rounded clumps of mid-green leaves.
```

### `bush_s_autumn` (done)
```
Object id: bush_s_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a small wild hazel bush, about 0.9 m tall and 1.1 m wide: a few thin stems, leaves turned yellow and brown, a third fallen.
```

### `bush_m` (done)
```
Object id: bush_m
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a medium wild broadleaf bush (hazel and elder), about 1.7 m tall and 2.2 m wide: many stems from the ground, dense rounded clumps of mid-green leaves, a few clusters of dark elderberries.
```

### `bush_m_autumn` (done)
```
Object id: bush_m_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a medium wild hazel and elder bush, about 1.7 m tall and 2.2 m wide: many stems, leaves turned yellow, orange and brown, a third fallen.
```

### `bush_l` (done)
```
Object id: bush_l
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a large overgrown wild bush (hawthorn and hazel), about 2.8 m tall and 3.5 m wide: dense tangled stems, a heavy rounded mass of dark green leaves down to the ground, a few white hawthorn flower clusters gone over.
```

### `bush_l_autumn` (done)
```
Object id: bush_l_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a large overgrown hawthorn and hazel bush, about 2.8 m tall and 3.5 m wide: dense tangled stems, leaves turned rust-orange and brown, many red haws, a third of the leaves fallen.
```

### `hedge_section` (done)
```
Object id: hedge_section
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: one straight 4 m section of an old untrimmed field hedgerow (hawthorn, hazel, blackthorn), about 1.9 m tall and 1.3 m deep: a dense continuous wall of leaves you cannot see through, uneven top with shoots sticking up because nobody has cut it for five years, both ends cut off flat so sections can join in a row.
```

### `hedge_section_autumn` (done)
```
Object id: hedge_section_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: one straight 4 m section of an untrimmed hedgerow, about 1.9 m tall and 1.3 m deep, uneven shooting top, both ends flat for joining; leaves turned rust, orange and brown, thinner so a few branches show.
```

### `hedge_end` (done)
```
Object id: hedge_end
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: the rounded end piece of an untrimmed field hedgerow, 2 m long, about 1.9 m tall and 1.3 m deep at the joining end (cut flat there) and tapering to a rounded low bush at the far end.
```

### `hedge_end_autumn` (done)
```
Object id: hedge_end_autumn
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: the rounded end piece of an untrimmed hedgerow, 2 m long, flat joining end 1.9 m tall tapering to a rounded low end; leaves rust, orange and brown, thinner.
```

### `log_fallen_01` (done)
```
Object id: log_fallen_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a fallen spruce trunk lying on the ground, about 12 m long and 0.5 m thick at the root end: torn root plate with soil and stones at one end standing 1.8 m tall, broken stubs of dead branches along the trunk, bark partly peeled, moss on top. Draw it as LEFT SIDE VIEW, TOP VIEW, and the root plate end view.
```

## Old trees to remake (added 2026-12-25)

These four kinds were built in November, before the reference sheets, and look coarser than the birch and fruit trees next to them. Sizes are today's, so the maps keep working. For beech and oak the plain id is the autumn version and `_summer` the summer one: generate `_summer` first, then attach it to the autumn prompt. The conifers have no autumn version.

### `beech_01_summer`
```
Object id: beech_01_summer
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature European beech, about 20 m tall, crown 18 m wide: a straight smooth silver-grey trunk that is bare for the lower 5 m, strong branches rising at a steep angle, a full rounded dome crown. In summer: fresh mid-green leaves in clear layered clumps.
```

### `beech_01`
```
Object id: beech_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature European beech, about 20 m tall, crown 18 m wide: a straight smooth silver-grey trunk that is bare for the lower 5 m, strong branches rising at a steep angle, a full rounded dome crown. In autumn: copper-orange and golden-brown leaves in the same clumps, some already fallen so more branches show.
```

### `beech_02_summer`
```
Object id: beech_02_summer
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old European beech, about 22 m tall, crown 18 m wide: a smooth silver-grey trunk that splits into two main stems at about 4 m, a tall wide crown with one clear gap on one side where a limb broke off. In summer: fresh mid-green leaves in clear layered clumps.
```

### `beech_02`
```
Object id: beech_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old European beech, about 22 m tall, crown 18 m wide: a smooth silver-grey trunk that splits into two main stems at about 4 m, a tall wide crown with one clear gap on one side where a limb broke off. In autumn: copper-orange and golden-brown leaves in the same clumps, some already fallen so more branches show.
```

### `beech_03_summer`
```
Object id: beech_03_summer
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a slimmer European beech from inside a forest, about 19 m tall, crown 15 m wide: a tall smooth grey trunk bare for the lower 8 m, a high narrow oval crown. In summer: fresh mid-green leaves in clear layered clumps.
```

### `beech_03`
```
Object id: beech_03
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a slimmer European beech from inside a forest, about 19 m tall, crown 15 m wide: a tall smooth grey trunk bare for the lower 8 m, a high narrow oval crown. In autumn: copper-orange and golden-brown leaves in the same clumps, some already fallen so more branches show.
```

### `oak_01_summer`
```
Object id: oak_01_summer
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old solitary oak, about 19 m tall, crown 21 m wide: a very thick short trunk with deep ridged grey-brown bark and spreading roots, massive crooked limbs starting at 4 m, a broad uneven crown wider than it is tall. In summer: dark green lobed leaves in heavy separate clumps.
```

### `oak_01`
```
Object id: oak_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: an old solitary oak, about 19 m tall, crown 21 m wide: a very thick short trunk with deep ridged grey-brown bark and spreading roots, massive crooked limbs starting at 4 m, a broad uneven crown wider than it is tall. In autumn: dull yellow-brown and rust leaves in the same clumps, a few gaps where leaves have fallen.
```

### `oak_02_summer`
```
Object id: oak_02_summer
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature oak, about 21 m tall, crown 19 m wide: a thick straight trunk with ridged bark, crooked branches from 6 m up, a round heavy crown, one dead bare limb sticking out. In summer: dark green lobed leaves in heavy separate clumps.
```

### `oak_02`
```
Object id: oak_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a mature oak, about 21 m tall, crown 19 m wide: a thick straight trunk with ridged bark, crooked branches from 6 m up, a round heavy crown, one dead bare limb sticking out. In autumn: dull yellow-brown and rust leaves in the same clumps, a few gaps where leaves have fallen.
```

### `oak_03_summer`
```
Object id: oak_03_summer
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a wind-bent oak, about 19 m tall, crown 18 m wide: a thick trunk leaning slightly, gnarled limbs reaching to one side, an uneven lopsided crown. In summer: dark green lobed leaves in heavy separate clumps.
```

### `oak_03`
```
Object id: oak_03
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a wind-bent oak, about 19 m tall, crown 18 m wide: a thick trunk leaning slightly, gnarled limbs reaching to one side, an uneven lopsided crown. In autumn: dull yellow-brown and rust leaves in the same clumps, a few gaps where leaves have fallen.
```

### `pine_01`
```
Object id: pine_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a Norway spruce, about 11 m tall, 7 m wide: full, evenly tapering cone, dark reddish-brown scaly trunk, dense layers of drooping branches with dark blue-green needles drawn as clear overlapping fans, the lowest dead twigs bare.
```

### `pine_02`
```
Object id: pine_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a Norway spruce, about 10 m tall, 7 m wide: slim narrow cone with short branches, dark reddish-brown scaly trunk, dense layers of drooping branches with dark blue-green needles drawn as clear overlapping fans, the lowest dead twigs bare.
```

### `pine_03`
```
Object id: pine_03
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a Norway spruce, about 12 m tall, 8 m wide: old wide cone with drooping lower branches and a few gaps, dark reddish-brown scaly trunk, dense layers of drooping branches with dark blue-green needles drawn as clear overlapping fans, the lowest dead twigs bare.
```

### `scots_pine_01`
```
Object id: scots_pine_01
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a Scots pine, about 24 m tall, 18 m wide: tall straight trunk, layered flat crown pads up to a pointed top, bark grey-brown and cracked at the base turning bright orange-brown higher up, blue-green needles in separate cloud-like pads with sky between them.
```

### `scots_pine_02`
```
Object id: scots_pine_02
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a Scots pine, about 26 m tall, 17 m wide: wide irregular crown with long side branches, bark grey-brown and cracked at the base turning bright orange-brown higher up, blue-green needles in separate cloud-like pads with sky between them.
```

### `scots_pine_03`
```
Object id: scots_pine_03
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic reference sheet of ONE plant, made for a 3D modeler building a low-poly game asset. 4:3 landscape. Plain light grey-blue background. Layout: FRONT VIEW large on the left, SIDE VIEW (turned 90 degrees) large in the middle, TOP VIEW of the crown smaller on the right. Strictly orthographic: no perspective, no cast shadows, no 3/4 views. All views drawn at the SAME scale on a shared thin ground line, with a plain grey vertical bar exactly 1.8 m tall standing beside the front view as a size reference, and thin dashed guide lines at the crown base and the top. Clean game-concept illustration: crisp dark outlines, muted natural colours, simple readable shapes. Draw the foliage as distinct clumps with gaps between them where the branches show, so the branch structure is readable; trunk and main branches clearly drawn. Small caption under each view in capital letters ("FRONT VIEW", "SIDE VIEW", "TOP VIEW") and nothing else written except the object id title at the top. No people, no animals, no logos, no scenery, no ground plants around the base. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Object: a Scots pine, about 22 m tall, 19 m wide: slim trunk leaning slightly, a small high crown, dead stubs below it, bark grey-brown and cracked at the base turning bright orange-brown higher up, blue-green needles in separate cloud-like pads with sky between them.
```

## Small plants (catalog sheets)

### `catalog_plants_1_grasses` (done)
```
Object id: catalog_plants_1_grasses
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate plants, made for a 3D modeler building low-poly game assets (each will become a few crossed cards or a small mesh). 4:3 landscape. Plain light grey-blue background. Each plant gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the plant twice at the same scale: a SIDE VIEW and a TOP VIEW beside it, on a thin ground line. All cells use the SAME scale, with a plain grey bar 0.5 m tall in the first cell as a size reference. Strictly orthographic: no perspective, no cast shadows. Clean game-concept illustration: crisp outlines, muted natural colours, simple readable silhouettes. No people, no logos, no scenery. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Items: 1. short meadow grass tuft, 25 cm, green going yellow at the tips. 2. tall wild grass clump, 90 cm, seed heads, green and straw. 3. self-sown rye and thistle clump, 1.2 m, pale gold rye ears and purple thistle heads. 4. reed clump, 1.8 m, tall stiff green-grey stalks with brown feathery tops. 5. dry dead grass tuft, 30 cm, brown and orange (autumn). 6. frost-rimed grass tuft, 30 cm, green blades coated in thick white frost crystals (no glow, no blue light).
```

### `catalog_plants_2_undergrowth` (done)
```
Object id: catalog_plants_2_undergrowth
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate plants, made for a 3D modeler building low-poly game assets (each will become a few crossed cards or a small mesh). 4:3 landscape. Plain light grey-blue background. Each plant gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the plant twice at the same scale: a SIDE VIEW and a TOP VIEW beside it, on a thin ground line. All cells use the SAME scale, with a plain grey bar 0.5 m tall in the first cell as a size reference. Strictly orthographic: no perspective, no cast shadows. Clean game-concept illustration: crisp outlines, muted natural colours, simple readable silhouettes. No people, no logos, no scenery. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Items: 1. bramble clump, 0.8 m tall and 1.5 m wide, arching thorny red-brown stems, dark green leaves, a few blackberries. 2. bracken fern, 70 cm, several large fronds. 3. stinging nettle patch, 80 cm, upright stems with saw-toothed leaves. 4. wild red poppies, 50 cm, a small cluster. 5. blue cornflowers, 50 cm, a small cluster. 6. dandelions and dandelion clocks, 20 cm, a small cluster.
```

### `catalog_plants_3_floor_and_plots` (done)
```
Object id: catalog_plants_3_floor_and_plots
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate plants, made for a 3D modeler building low-poly game assets (each will become a few crossed cards or a small mesh). 4:3 landscape. Plain light grey-blue background. Each plant gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the plant twice at the same scale: a SIDE VIEW and a TOP VIEW beside it, on a thin ground line. All cells use the SAME scale, with a plain grey bar 0.5 m tall in the first cell as a size reference. Strictly orthographic: no perspective, no cast shadows. Clean game-concept illustration: crisp outlines, muted natural colours, simple readable silhouettes. No people, no logos, no scenery. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Items: 1. a scatter of small dry twigs, 60 cm across. 2. a fallen dead branch with side twigs, 2 m long. 3. a few pine cones and a broken bark piece. 4. a short row of five cabbages, 2 m long, some leaves eaten by pests. 5. a short row of potato plants, 2 m long, bushy green tops. 6. a tilled-soil strip end with a stick marker, 1 m.
```

### `catalog_ivy` (done)
```
Object id: catalog_ivy
Write this exact id as a title in small capital letters at the top centre of the image, above the drawings, and do not change its spelling.

Orthographic catalog sheet of several small separate plants, made for a 3D modeler building low-poly game assets (each will become a few crossed cards or a small mesh). 4:3 landscape. Plain light grey-blue background. Each plant gets its own cell in a tidy grid with a small number under it (1, 2, 3...) and no other text except the object id title at the top. In each cell draw the plant twice at the same scale: a SIDE VIEW and a TOP VIEW beside it, on a thin ground line. All cells use the SAME scale, with a plain grey bar 0.5 m tall in the first cell as a size reference. Strictly orthographic: no perspective, no cast shadows. Clean game-concept illustration: crisp outlines, muted natural colours, simple readable silhouettes. No people, no logos, no scenery. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Items: draw each ivy patch FLAT against an invisible wall, as a FRONT VIEW only (no top view), these become flat cards on walls. 1. ivy patch climbing from the ground, 2 m tall and 1.5 m wide, dense dark green leaves, woody stems at the base. 2. ivy patch hanging down from a wall top, 1.5 m tall and 2.5 m wide. 3. sparse young ivy tendrils, 1.2 m tall and 1 m wide, gaps between the leaves.
```

## Ground swatches (no title)

### `ground_00_meadow` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: short unmown meadow grass seen from above, green going yellow and straw at the tips, a few clover patches and tiny wildflowers, small glimpses of dark soil between the blades.
```

### `ground_01_worn_grass` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: trampled worn grass with bare brown dirt patches showing through in irregular blotches, flattened blades, a few small stones.
```

### `ground_02_conifer_floor` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: spruce forest floor: a carpet of brown and rust fallen needles, a few spruce cones, small twigs, dark soil showing in places, a little green moss.
```

### `ground_03_broadleaf_floor` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: beech wood floor in summer: last year's brown fallen leaves pressed flat, patches of green moss, small twigs, beech nut husks, dark soil.
```

### `ground_04_packed_earth` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: bare hard-packed brown earth of a farmyard or footpath, dry and slightly cracked, small embedded pebbles, a few flattened grass blades at random.
```

### `ground_05_mud` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: wet dark brown mud of a forest track, small shallow puddles reflecting grey sky, churned with boot prints, a few stones and bits of straw.
```

### `ground_06_pebbles` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: riverbank of rounded pebbles and coarse gravel, 1 to 8 cm, grey, beige and brown, some sand between them, dry.
```

### `ground_07_quarry_rock` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 4 m x 4 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: bare grey quarry rock floor, flat broken stone slabs with cracks, rock dust and chips, a few rust-coloured stains.
```

### `ground_08_asphalt` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 4 m x 4 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: old grey asphalt road surface from the 1960s, worn and faded, a network of cracks with grass and weeds growing in them, a few patched repairs, loose grit.
```

### `ground_09_cobbles` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: German village street of grey granite cobblestones (Kopfsteinpflaster), each stone about 10 to 12 cm, laid in arcs, dark joints with moss and small weeds, some stones sunk.
```

### `ground_10_gravel` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: crushed grey stone gravel and rail ballast, sharp-edged stones 2 to 5 cm, a few rust stains and weeds.
```

### `ground_11_concrete_slabs` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 4 m x 4 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: East German border patrol road of perforated concrete slabs (Lochplatten): rectangular grey slabs about 3 m x 1 m laid lengthwise across the image, each with a regular grid of rectangular holes about 10 cm wide, grass and dirt growing in the holes, cracked edges. The slab joints must line up at the image edges.
```

### `ground_12_raked_sand` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 4 m x 4 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: the raked control strip of a border: fine pale beige sand with faint parallel rake lines running left to right, softened by five years of rain, small weeds and tufts of grass poking through here and there.
```

### `ground_13_rubble` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: ground of a collapsed building: broken red bricks, chunks of grey plaster and mortar, splintered wood bits, dust, a few weeds.
```

### `ground_14_farm_track` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 4 m x 4 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: a country farm track running left to right across the whole image: two bare brown wheel ruts about 40 cm wide and 1.4 m apart, a strip of grass in the middle, grass on both outer edges. The track must continue seamlessly at the left and right edges.
```

### `ground_15_scorched` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: burnt ground: blackened earth and grey ash, charred grass stubble, small bits of charcoal, a few patches of brown singed grass at random.
```

### `ground_16_autumn_leaves` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: a thick carpet of freshly fallen autumn leaves (beech, oak, birch) in orange, rust, brown and yellow, dry and curled, a little dead grass showing through. Natural colours only, nothing glowing.
```

### `ground_17_frost_grass` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: green summer grass coated in thick white hoarfrost crystals, as if frozen overnight in July; white rime on every blade, darker green showing in between. Plain white frost: no blue light, no glow, no green tint.
```

### `ground_18_tall_grass` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: the soil level under a dense stand of tall wild grass, seen from above: dense green and straw grass blades, many flattened and dry at the bottom, dark shadows between the stems, seed heads.
```

### `ground_19_wild_field` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: an abandoned crop field gone wild, seen from above: pale gold self-sown rye stalks, thistle rosettes, weeds and grass, faint old plough furrows running left to right underneath.
```

### `ground_20_reed_bed` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: wet muddy ground of a reed bed at a riverbank, seen from above: dark wet mud, standing water in small patches, broken brown reed stalks lying flat, green shoots.
```

### `ground_21_bramble` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: the ground under a bramble patch seen from above: a tangle of thorny red-brown stems and dark green bramble leaves over dry leaf litter and soil.
```

### `ground_22_fern_floor` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: forest clearing floor full of bracken, seen from above: green fern fronds overlapping, brown dead fronds from last year, leaf litter and moss underneath.
```

### `ground_23_tilled_soil` (done)
```
Seamless tileable ground texture, square 1:1, seen straight down from directly above (orthographic, no perspective, no horizon). The image covers 2 m x 2 m of ground. Soft even overcast light from above: no directional shadows, no highlights, no vignette, no darker edges, so it repeats without visible seams. Lightly stylized game texture: readable shapes, muted natural colours, moderate detail, nothing that draws the eye or repeats obviously (no single big stone, puddle or leaf that would be spotted repeating). Fill the whole frame edge to edge with the surface. No text, no title, no labels, no border, no objects other than the surface itself. Setting: Central Germany, high summer 1970, inside an evacuated exclusion zone left alone for five years: unkept, overgrown, nobody tends anything.

Surface: freshly hoed garden soil in a small vegetable plot: dark brown loose crumbly earth in shallow rows running left to right, a few weeds and stones.
```
