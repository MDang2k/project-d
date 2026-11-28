# MG3-type parts (`mg_type`)

Date: 2026-11-29

Status: **draft, waiting for the designer's approval.** Follows `../weapon-design.md`.

## Intent

A fixed-purpose machine gun: customization is about how much it can fire before reloading.

## Parts

| Level | Part | Kind | Seller | VRC | HRC | STB | HIP | ERG | Other |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `mg3_barrel_std`, `mg3_bolt`, `mg3_trigger_grip` | standard | Engineer | | | | | | barrel swaps tool-free |
| 1 | `mg_belt` | standard | Engineer, Smuggler | | | | | | 50 rounds |
| 3 | `mg_belt_250` | role | Engineer | | | +3 | | -18 | 250 rounds |

The bipod is built in. No optic, muzzle, stock or handguard row fits it. The catalog slot tree names a stock, but there is no MG3 stock part and the game has no stock slot.

## Work needed

A weapon model with barrel, belt and sight markers. The belt model exists.

## Catalog changes (need the designer's approval)

Set `Phase` to `Slice` for `mg_belt_250`.

## Ideas, not planned (need catalog rows)

- A heavy barrel (longer bursts, slower to swap) once barrel heat exists.
- A tripod for defending one spot.

## Questions for the designer

Is there meant to be a stock part?
