# FN FAL parts (`fal_type`)

Date: 2026-11-29

Status: **draft, waiting for the designer's approval. Nothing built.** Follows `../weapon-design.md`.

## Intent

The FAL starts heavy to handle and hard to hold down (catalog ratings VRC 30, HRC 40, ergonomics 45). Parts either tame it or make it quicker.

## What exists today

- Model with separate handguard, stock and magazine. Barrel and pistol grip are inside the body model and their slots have no attach point.
- Slots: barrel (gives the muzzle slot), bolt, gas, grip, handguard (gives bipod/foregrip and light places), stock, scope base.

## Parts

| Level | Part | Kind | Seller | VRC | HRC | STB | HIP | ERG | Other |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `clamp_scope_base` | role | Allied QM | | | | | -1 | 8-step NS-67 rail for western optics |
| 2 | `carbine_barrel_short` | role | Engineer | -2 | -1 | -4 | +3 | +8 | bullet speed -8% |
| 2 | `dmr_barrel_long` | role | Engineer | +2 | +1 | +10 | -2 | -8 | bullet speed +4% |
| 2 | `fal_para_stock` | role | Allied QM | -5 | -3 | -6 | +2 | +6 | fixed unfolded model |
| 2 | `fal_mag_30` | role | Allied QM | | | +1 | | -4 | 30 rounds |
| 3 | `muzzle_brake_fal` | role | Allied QM | +10 | +4 | | | -3 | louder |
| 4 | `wooden_handguard_accurized` | quality | Engineer | | | +3 | | -1 | |

Optics, bipod, foregrip and light: see `shared.md`.

The FAL gets no quality grip: `target_pistol_grip` fits AK and HK only.

## Catalog changes (need the designer's approval)

- Set `Phase` to `Slice` for `fal_para_stock`, `fal_mag_30`, `muzzle_brake_fal`, and the barrels and handguard shared with the AK.
- The muzzle thread is marked "verify" in the catalog (`fal.thread`).
- `muzzle_brake_fal` says "louder" with no number. Proposed: gunshot noise radius +25% **(tune)**.

## Build order

1. Barrel and grip become their own models (same method as the AK); muzzle follows the barrel.
2. Level 2 parts, then 3, then 4.

## Builder's call

Whether the existing `fal_upper_std` model (a top cover with no catalog row) is merged into the body.
