# Shared parts

Date: 2026-11-29

Status: **draft, waiting for the designer's approval.** Follows `../weapon-design.md`. Parts that fit more than one weapon through a common interface (optics, rails, support-hand parts, lights). Weapon documents point here and do not repeat them.

Stats are catalog points: VRC and HRC (vertical and horizontal recoil control), STB stability, HIP hip fire, ERG ergonomics.

## In this batch

| Level | Part | Kind | Seller | VRC | HRC | STB | HIP | ERG | Mounts on (slice guns) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `scope_4x_west` | role | as today | | | +8 | | -6 | NS-67 rail: FAL (scope base), AK (railed cover only: the side mount's rail is too short) |
| 1 | `scope_4x_east` | role | as today | | | +8 | | -6 | AK side dovetail |
| 1 | `clamp_on_bipod` | role | as today | | | +6 | | -4 | FAL bipod lug, Klemmschiene |
| 1 | `weapon_flashlight_clamp` | role | as today | | | | +1 | -2 | Klemmschiene, NS-67 (lights arrive with night raids) |
| 2 | `wooden_foregrip` | role | Engineer | +3 | +3 | | +4 | -1 | AK, FAL handguards (not with the bipod) |
| 2 | `klemmschiene_short` | role | Engineer | | | | | -1 | clamps to a Klemmschiene surface; gives a 4-step NS-67 rail |
| 3 | `collimator_sight_prototype` | role | Smuggler | | | +2 | +4 | -2 | NS-67 rails |
| 4 | `ranging_telescope` | role | Allied QM | | | +10 | | -9 | NS-67 rails (10 steps) |

The four slice parts have AK-fitted models (2026-11-29, `tools/build_ak_parts.py`).

## Left out

- `klemmschiene_long`: 8 steps, longer than the 6-step surface on the AK and FAL handguards, so it mounts on no slice gun.
- `starlight_night_scope`, `active_ir_night_sight`, `ir_illuminator_lamp`, `ir_laser_prototype`: night raids (M9).
- `improvised_suppressor`: it wears out, and wear is not built.
- Parts for guns outside the slice (`pu_scope`, `old_pattern_scope`, claw mount, AR handle base).

## To check when built

- Found 2026-11-29: `scope_4x_west` needs 8 rail steps and the AK side dovetail mount gives 6, so the game refuses it. Shorter scope, longer rail, or intended: the designer's call.
- Found 2026-11-29: the bipod (4 steps) and the flashlight (3 steps) do not both fit the AK handguard's 6-step surface.
- The collimator's catalog note says its low mount conflicts with tall fixed rear sights. No AK or FAL part claims the sight line today, so nothing would be refused.
- The 10-step ranging telescope fits the railed cover (10 steps) but not the AK side mount (6) or the FAL scope base (8). Intended or not is the designer's call; the rule gives this result with no extra work.

## Catalog changes (need the designer's approval)

Set `Phase` to `Slice` for `wooden_foregrip`, `klemmschiene_short`, `collimator_sight_prototype`, `ranging_telescope`.

## Build order

1. Models and attach markers for the four slice parts.
2. Foregrip and short rail.
3. Collimator, then ranging telescope (the telescope needs a zoom range the optic code may not have).
