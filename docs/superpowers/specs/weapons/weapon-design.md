# Weapon design

Date: 2026-11-28

Status: **draft, waiting for the designer's approval.** The general rules for every weapon and weapon part. One part document per weapon family sits in `parts/`.

## Where things live

| What | Where |
|---|---|
| How modding works (slot tree, interfaces, clearance, 0-100 ratings, workshop, in-raid swaps) | `weapon-modding-v2-design.md` (approved, mostly built); not repeated here |
| Which weapons and parts exist, and their numbers | `docs/design/item_catalog.xlsx`, exported to `docs/design/catalog/*.csv` |
| Who sells a part and at which trader level | `data/traders/*.tres` |
| Balance and progression rules | this document |
| What each weapon family gets, and its build order | `parts/<family>.md` |

No document here invents item stats. A number that the catalog does not have is an open decision until the designer sets it.

## Intent

The player builds their own weapon. Parts differ enough to make a build feel chosen, and raising trader levels opens better parts, so progress shows in how the weapon handles.

## Balance rules

1. **Standard parts are the baseline:** no stat points.
2. **Role parts** (barrels, stocks, magazines, handguards, muzzle devices, optics, grips for the support hand): each gains something and loses something. The loss may be a stat or an ability (for example, no bipod). A higher level adds a play style, not a strictly better weapon.
3. **Quality parts:** a small gain with little or no loss. Level 3 or 4 only, and priced above the standard part they replace. Proposed limit: at most 8 points of total gain **(tune)**.
4. **Barrels:** a long barrel gives less recoil, more stability and more bullet speed, and is slower to aim; a short barrel does the opposite (designer decision 2026-11-28).
5. **No build is best at everything.**
6. **Every fitted part shows on the weapon.** No part changes stats while looking like nothing, and no part is sold that cannot be mounted.

Check against today's catalog (78 parts): only three non-vital parts gain stats with no stat loss. `target_pistol_grip` is a quality part; `polymer_handguard_ns67` costs the bipod; `ar_low_profile_gas_block` makes room for other parts and needs a separate front sight. The rules fit the catalog without changing its numbers.

## Progression

| Level | What it opens |
|---|---|
| 1 | standard parts and the basic accessories |
| 2 | role parts that change how the weapon plays |
| 3 | specialist role parts and the first quality part |
| 4 | the heaviest or rarest role parts and the remaining quality parts |

- Everything sold at a level stays on sale at every higher level.
- Sellers follow the catalog "Sold by" column. The other side's quartermaster stays locked until the player unlocks them, as today.
- Prices are catalog base value times the trader's level multiplier, as today.

## Models

Built by a script under `tools/`, shared palette only, markers and triangle budgets from the asset pipeline spec (weapon 2,000-5,000, part 100-1,500). The designer approves the look in Blender before it is committed.

## Foundation work (before any family's parts)

1. **Bug:** each trader level has its own sell list, and levels 2-4 do not repeat the level 1 weapon parts. Raising the Engineer to level 2 (quest `q04_recon`) removes AK, FAL and other parts from the shop; the quartermasters do the same after `q03_bandits`. Fix, with a test that each level's list contains the one below.
2. Magazine stats count toward the weapon (magazines are not parts today, so their catalog stats are ignored).
3. With more than one magazine per caliber, the standard magazine stays the default for AI, starting kit and visuals (today the first match by caliber wins).
4. A dev setting for trader level, for testing.
5. A part model per weapon: one catalog row can fit several guns (barrels, the accurized handguard) but today each part id has one model file.

## Weapons and part documents

Slice guns, with their catalog base ratings:

| Weapon | VRC | HRC | Stability | Hip fire | Ergonomics | Part document |
|---|---|---|---|---|---|---|
| AKM (`ak_type`) | 45 | 50 | 50 | 45 | 60 | `parts/ak.md` (draft) |
| FN FAL (`fal_type`) | 30 | 40 | 55 | 35 | 45 | `parts/fal.md` (draft) |
| EM-2 (`em2`) | 45 | 50 | 50 | 45 | 60 | `parts/em2.md` (draft) |
| MG3 type (`mg_type`) | 35 | 35 | 60 | 15 | 20 | `parts/mg3.md` (draft) |
| Walther P1 (`pistol`) | 45 | 55 | 35 | 60 | 85 | `parts/p1.md` (draft) |

The EM-2 has the same ratings as the AKM in the catalog; check whether that is intended.

Parts that fit several families (optics, mounts, rails, bipods, lights, foregrips) go once in `parts/shared.md` (draft); family documents point to it.

The catalog has 64 weapons, 58 with a slot tree, in families beyond these (HK roller-delayed, M14, AR, Stoner 63, Soviet 7.62x54R, standalone guns). Their documents are written when the weapons are scheduled. Melee weapons have no parts.

### What a part document contains

Intent for the family; what the weapon model and data can mount today; a parts table (level, kind, seller, catalog stats); conflicts; what is left out; catalog changes needed; build order.

## Open decisions (designer)

1. **Levels 3 and 4 cannot be reached:** no quest raises any trader past 2, and nothing raises the Smuggler. Proposed: keep the placement and design the quests separately. Alternative: use levels 1 and 2 only for now.
2. **Suppressor quietness** has no catalog number. Proposed: gunshot noise radius -60% **(tune)**.
3. **Quality part limit** (rule 3): 8 points is a proposal.
