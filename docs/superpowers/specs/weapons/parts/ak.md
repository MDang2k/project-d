# AK parts

Date: 2026-11-28

Status: **draft, waiting for the designer's approval. Nothing built.** Follows `../weapon-design.md`.

## Intent

An AK can be turned toward close fighting (short barrel, underfolder, foregrip, drum), toward distance (long barrel, scope, bipod) or toward better handling (quality grip and handguard).

## What exists today

- The model has a separate handguard, stock and magazine. Barrel, pistol grip and dust cover are inside the body model, and the barrel and grip slots have no attach point, so a swapped barrel or grip would not show.
- The compensator, side mount, both 4x scopes, bipod and flashlight have models (2026-11-29, `tools/build_ak_parts.py`), not yet approved by the designer.
- The side mount accepts no slice scope: the western 4x needs more rail than it gives.

## Parts

Stats are catalog points: VRC and HRC (vertical and horizontal recoil control, higher is less recoil), STB stability, HIP hip fire, ERG ergonomics (aim speed and handling).

| Level | Part | Kind | Seller | VRC | HRC | STB | HIP | ERG | Other |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `slant_compensator` | role | Soviet QM | +6 | +2 | | | -1 | on sale today |
| 1 | `side_dovetail_mount` | role | as today | | | | | -2 | NS-67 rail on the side; 6 steps, too short for the western 4x |
| 2 | `carbine_barrel_short` | role | Engineer | -2 | -1 | -4 | +3 | +8 | bullet speed -8% |
| 2 | `dmr_barrel_long` | role | Engineer | +2 | +1 | +10 | -2 | -8 | bullet speed +4% |
| 2 | `ak_underfolder_stock` | role | Soviet QM | -5 | -3 | -6 | +2 | +6 | |
| 2 | `ak_mag_40` | role | Soviet QM | | | +1 | | -4 | 40 rounds |
| 3 | `polymer_handguard_ns67` | role | Engineer | | | | | +3 | NS-67 rail below; cannot take the bipod |
| 3 | `target_pistol_grip` | quality | Engineer | | +1 | +2 | | +4 | |
| 3 | `suppressor_east` | role | Smuggler | +8 | +3 | +2 | | -12 | bullet speed -2%, much quieter |
| 4 | `receiver_cover_ns67` | role | Engineer | | | +1 | | -1 | top rail for the western scope |
| 4 | `ak_drum_75` | role | Soviet QM | | | +2 | -2 | -14 | 75 rounds |
| 4 | `wooden_handguard_accurized` | quality | Engineer | | | +3 | | -1 | |

Optics, bipod, foregrip, light and rail segments: see `shared.md`.

An Allied player reaches the Soviet quartermaster's parts only after unlocking the opposite quartermaster.

## Left out

- Ideas with no catalog row: Romanian foregrip handguard, cheek stock, side-folding wire stock, Bakelite grip and handguard set, looter set.
- A folding action for the underfolder: it is a fixed unfolded model.
- Planka-70 plate, quick-detach muzzle chain, rail segments: the plate's second bar would hold nothing (its only light is a night-raid part).
- FAL and HK versions of the two barrels.
- Armour and damage rules, reload time per magazine size, AI loadouts, loot tables, workshop redesign.

## Catalog changes (need the designer's approval, made in the xlsx)

- `receiver_cover_ns67`: remove the zone `sight_line`. The western scope claims the same zone, so today the rule would refuse the scope on the rail made for it.
- Set `Phase` to `Slice` for the new parts in the table above.

## Build order

After the foundation work in `../weapon-design.md`. Each step is playable on its own.

1. **Swappable barrel, grip and cover.** `ak_barrel_std` (barrel, front sight, cleaning rod) and `ak_grip_std` become their own models with attach markers; the muzzle point and muzzle devices follow the fitted barrel; the AK gets a receiver cover slot, and the built-in dust cover hides when a railed cover is fitted. Sight height does not change between barrels. Existing saves keep working.
2. **Models for the slice parts** that are boxes today. (built 2026-11-29, awaiting approval)
3. **Level 2 parts:** data, models, trader lists.
4. **Level 3 parts.**
5. **Level 4 parts.**

## Tests

xUnit: each part fits its slot and the listed conflicts are refused; the western scope mounts on the railed cover; magazine stats change the rating; the standard magazine is still the default; a save with an older AK build loads unchanged. In the engine (screenshots): each part sits on its marker and the muzzle moves with the barrel.

## Builder's call

Marker names for the new attach points, how the cover and flash hider hide, script layout for the part models.
