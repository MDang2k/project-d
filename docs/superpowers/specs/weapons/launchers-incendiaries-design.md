# Launchers and incendiaries

Date: 2026-12-02

Status: approved design, not implemented. Decisions from the brainstorm of 2026-11-29 to 2026-12-02. Numbers marked **(tune)**; item stats belong in the catalog (designer's xlsx), the numbers here are proposals for those rows. Choices not stated by the designer are marked **(Claude's call)**. Companion to the Wächter spec (`docs/superpowers/specs/ai/waechter-design.md`): this spec holds the fire weapons that counter them, and the fire damage numbers the Hüter's kill cost depends on. All items are Post-slice and belong to no GDD milestone yet: build when the designer asks (CLAUDE.md milestones).

## Intent

- Give each side real 1970-era fire and launcher weapons (designer): an incendiary rocket launcher, an incendiary hand grenade, and grenade launchers with several kinds of 40 mm rounds, incendiary among them.
- Useful against human squads before Act 3 and the answer to the Wächter in Act 3 (designer: unlock by trader level, incendiaries easier to buy in Act 3).
- Built as guns with a payload, not as a parallel system (designer picked approach A): they share sights, sway, recoil, the no-crosshair rule and reloading with every other weapon.

### Non-goals

- Rifle grenades (NATO 22 mm, catalog row `rifle_grenade`): same payload system, later.
- **AI with rocket launchers** (designer, option a): bots carry one weapon today; rocket-carrying elites wait for AI weapon switching. Until then M202s and RPOs come from traders and loot only.
- Trader stock limits and restocks (none exist).
- Vehicles and anti-vehicle use; wind (CLAUDE.md: none in the slice).
- Shotgun tube and bolt-action loading: the single-round loading built here is the base they reuse later.

### Anti-goals

- No launcher spam: launchers are heavy, ammunition is expensive and bulky, and 40 mm rounds do not arm up close.
- No ammo HUD: launcher load state is learned by checking, like every weapon (CLAUDE.md).
- No guessed stats: no item `.tres` with invented numbers; items wait for the designer's rows (CLAUDE.md).

## 0. Current state

| Exists | Where | In this design |
|---|---|---|
| Equipment slots Primary and Secondary (two long guns), Pistol, Melee | `EquipSlot` (`scripts/systems/CharacterInventory.cs` 7) | launchers go in Secondary (or Primary) |
| Magazine-fed weapons only; `WeaponData` (`MagazineCapacity`, `AllowsSemi`/`AllowsAuto`, recoil, sway, reload times); `FireControl` with `FireMode { Semi, Auto }`; fire mode key `fire_mode` (`Player.cs` 1376) | `scripts/weapons/WeaponData.cs`, `scripts/systems/FireControl.cs` | single-round loading, a launcher fire mode (sections 2, 3) |
| Magazines are filled by dragging a stack onto them (`MagazineLoader.CanLoad`); reload takes the fullest compatible magazine (`InventoryMagazineStore.TakeFullest`, `InventoryMagazineStore.cs` 26); quick action Unload exists | inventory code | 40 mm round choice (section 2) |
| `AmmoData` (`Damage`, `PenetrationTier`, `MuzzleVelocity`, `Dispersion`); no pellet fields; one projectile per shot; projectiles removed after `MaxLifetimeS = 4` | `scripts/weapons/AmmoData.cs` 8-17, `ProjectileManager.cs` 18, 185 | payload, pellets, per-ammo lifetime (section 4) |
| Weapon parts and slots: the AK's `underbarrel` slot accepts only the `klemmschiene` rail (`data/items/defs/ak_handguard_std.tres` 9-11); no AR-family weapon in data (`m16a1` is a Post-slice catalog row) | `WeaponSlotData.cs` 11, weapon modding v2 spec | underbarrel mount interface (section 3) |
| Explosions and effects: `GrenadeDetonation.Detonate`, `FirePatch` (molotov 3 m 15 s, thermite 1 m 20 s), `SmokeCloud`, thrown signal flare (`FlareLight`, red, 25 m, 60 s), `BurnStatus` (fixed 6 HP/s, 3 s linger), `HealthComponent.Ignite()` | throwables spec (built) | payloads hand off to these; `Ignite` gains duration and multiplier (section 5) |
| AI grenade logic: `AiGrenadeDecision`, `ThrowSolver`; bots carry and drop one weapon (`ResolvedLoadout`, `AiHuman.Loadout.cs` `SyncGearWithWeapon`); the loadout sheet has no Secondary slot | `scripts/systems/throwables/AiGrenade.cs`, `faction_loadouts.csv` | elite underbarrel use (section 7) |
| Trader levels list what each level sells (`TraderLevelSpec`, `TradeModels.cs` 18), no stock; no story act state in the profile | trade code | Act 3 listing rule (section 8) |
| Catalog: `underbarrel_grenade_launcher` (XM148, "Launcher part", AR family, Allied QM), `40_mm_he_round` (Allied QM), `thermite_grenade` (AN-M14, sold by the Engineer), `molotov_cocktail`, AP-incendiary rifle rounds | `grenades.csv`, `ammo.csv`, `data/traders/engineer.tres` 220 | kept; the XM148 row belongs with weapon parts (section 9) |
| Hüter kill cost: about 2 incendiary launcher rounds, or about 4 incendiary grenades or 40 mm incendiary rounds plus rifle fire into the melted weak point | Wächter spec section 3 | fire damage numbers set here (section 5) |

## 1. The weapons (designer, with Claude's calls marked)

| Weapon | Side | Kind | Slot | Load | Notes |
|---|---|---|---|---|---|
| **M202 FLASH** | Allied | incendiary rocket launcher, four tubes | Secondary | a sealed four-rocket clip, used up on reload | fires one tube per trigger pull; about 12 kg **(tune)** |
| **RPO "Rys"** | Soviet | incendiary rocket launcher, one tube | Secondary | one sealed rocket container (single-round) | slower to refire, lighter than the M202 |
| **M79** | Allied | standalone 40 mm grenade launcher, break-open | Secondary | single-round | the "blooper" |
| **XM148** | Allied | 40 mm underbarrel, part for the AR family | part on the host rifle | single-round | already in the catalog; needs an AR host (section 3) |
| **Soviet 40 mm underbarrel prototype** | Soviet | underbarrel part for the AK family, in the spirit of the GP-25 (real one 1978) | part on the host rifle | single-round | alt-history prototype; name by the designer |
| **AN-M14** | Allied | incendiary (thermite) hand grenade | quick-use | — | already built; gains a landing burst (section 5) |
| **Soviet incendiary hand grenade** | Soviet | incendiary hand grenade | quick-use | — | real basis chosen by the designer; a wider, shorter fire than thermite: 2 m for 12 s **(tune, Claude's call)** so the sides differ |

Both rocket launchers are prototypes in 1970 (the M202 in development in the late 1960s, the RPO around the same time), which fits the GDD's Cold War prototypes.

**M202 clip (Claude's call):** the clip is a sealed ammo item (four incendiary rockets) consumed by the reload; the empty clip is discarded. A half-fired M202 keeps its remaining rockets in the tubes; reloading it discards them with the old clip (the real weapon reloads the whole clip).

## 2. Single-round loading (Claude's call)

- `WeaponData` gets a feed kind: **magazine** (today) or **single** (a round goes straight into the tube or chamber, capacity 1).
- **Reload on a single-feed weapon:** opens the weapon (break-open M79, the RPO's container swap, the underbarrel's tube), loads one round, closes it. Time per weapon in its row (M79 about 2.5 s, RPO about 6 s **(tune)**).
- **Which round (no new input):**
  - Reload on an empty tube loads the **last type used** with that weapon if the player carries it, otherwise the first type carried in the order HE, incendiary, buckshot, smoke, illumination.
  - Reload on a **loaded** tube swaps to the **next type** carried in that order (the loaded round goes back to the inventory). Pressing reload repeatedly cycles through what the player carries.
  - In the inventory, dragging a round onto the weapon loads that type (the existing drag-to-load gesture used for magazines).
  - Unload: the existing Unload quick action on the weapon.
- **Checking (no ammo HUD):** the chamber check on a single-feed weapon opens it and shows whether a round is in and which kind, as a UI prompt. The M202 uses the mag check: it shows how many tubes are still loaded.
- This loading mode is the base for later shotguns and bolt-actions; only launchers use it now.

## 3. Underbarrel launchers (Claude's call)

- The XM148 and the Soviet prototype are weapon parts in the host's `underbarrel` slot that add a **second barrel** to the host rifle, with its own single-round tube, ammo, sight and recoil.
- **Mount:** a new interface `gl_mount` that the host's standard handguard's `underbarrel` slot accepts next to `klemmschiene` (the launcher clamps to the barrel and handguard, not to a rail). Adding it to `ak_handguard_std` makes the Soviet prototype work on today's `ak_type`.
- **XM148:** needs an AR-family host. No AR weapon exists in data; the XM148 waits for the M16A1 (catalog row `m16a1`, Post-slice) to be built through the weapon modding pipeline. The Soviet prototype is therefore the first underbarrel built and tested.
- **Switching:** the `fire_mode` key cycles the host rifle's modes and then the launcher (for example semi → auto → launcher → semi). No new input action (CLAUDE.md). The fire mode indicator that appears briefly on a change shows "GL".
- **Fire, reload and check** act on the launcher while it is selected.
- **Sights:** the launcher's own leaf sight; aiming down sights with the launcher selected uses it.
- The part adds weight and lowers ergonomics like any part (its row's points).

## 4. Payloads (Claude's call)

`AmmoData` gets a **payload** (what happens on impact), an **arming distance**, a **lifetime** (replacing the fixed 4 s for that ammo; default 4 s) and, for buckshot, **pellets** and **damage per pellet**. Bullets keep payload none.

| Payload | What it does |
|---|---|
| None | today's bullet |
| HE (40 mm) | on impact: `GrenadeDetonation.Detonate` with the round's blast radius and fragments |
| Incendiary (40 mm, rockets) | on impact: a **fire burst** (section 5) and a `FirePatch` |
| Buckshot (40 mm, M576) | at the muzzle: fires the row's pellets in a cone, each a projectile with damage per pellet (new: more than one projectile per shot) |
| Smoke (40 mm) | on impact: a `SmokeCloud` |
| Illumination (40 mm, M583) | at the apex of its flight: opens a parachute flare that falls slowly for 40 s **(tune)**, a white light lighting about 80 m **(tune)** (the flare light with new colour and range values) |

- **Arming distance:** HE and incendiary 40 mm rounds arm after **15 m** of flight **(tune)**; before that they hit as a dud (blunt damage on whatever they strike, no payload). Rockets arm after 10 m **(tune)**.
- **Flight:** the projectile simulation with gravity drop; 40 mm about 76 m/s, rockets about 115-125 m/s **(tune, from the rows)**; lifetime long enough for a full-range arc (40 mm 12 s, rockets 8 s **(tune)**). Rockets fly with no drop for their motor burn (first 50 m **(tune)**), then drop.
- **Range by eye:** no crosshair, no rangefinder. The M79's flip-up leaf sight and the rocket launchers' optical sights have range marks on their models; the player learns the drop.

## 5. Fire damage and the Hüter (Claude's call, inside the designer's kill cost)

- **Fire burst:** an incendiary impact deals its burst damage **once, flat, to everything within the burst radius** (no falloff inside the radius), spread over the body parts facing it, ignites them, and leaves a fire patch.

| Source | Burst radius | Burst damage | Fire patch |
|---|---|---|---|
| M202 / RPO rocket | 3 m | 300 | 4 m for 20 s |
| 40 mm incendiary | 1.5 m | 100 | 2 m for 12 s |
| AN-M14 thermite (built; burst new) | 1 m | 100 | 1 m for 20 s (as built) |
| Soviet incendiary grenade | 2 m | 100 | 2 m for 12 s |

**(all tune; the designer puts the final values in the catalog rows)**

- **Hüter HP: 600 (tune)** = twice a rocket's burst damage, so two rockets kill it (Wächter spec). Four 40 mm incendiary rounds or incendiary grenades deal 400 and melt the shell each time; rifle fire into the weak point during the 6 s windows does the rest (about four to six full-power rifle hits).
- **Thermite's burst counts** as direct fire damage against the Hüter; its lingering fire patch only melts the shell and makes it recoil (the Wächter spec is updated to match).
- **Hunters:** burst damage at 100%, then burning at double damage (Wächter spec).
- **Humans:** the burst plus burning; a direct rocket hit is lethal. Thermite landing at someone's feet now also bursts.
- **`Ignite(durationS, damageMultiplier)`:** `HealthComponent.Ignite` and `BurnStatus` take a duration (default 3 s linger as today) and a damage multiplier (default 1). The Wächter spec uses both.

## 6. Rocket backblast (designer accepted the proposal; numbers Claude's call)

- Firing a rocket launches a backblast: a cone 60° wide, 6 m long **(tune)** behind the launcher.
- Anyone in the cone takes blast damage (30 at 1 m, falling to 0 at 6 m **(tune)**) and a short stun.
- **Wall behind the shooter:** if a wall or obstacle is within 2 m **(tune)** behind, the blast reflects: the shooter takes 25 damage and a 2 s stun **(tune)**. Firing from small rooms hurts.
- Loud: a 200 m noise event **(tune)**; a dust cloud at the backblast for 2 s gives the position away.

## 7. AI use: elite underbarrels (designer, option a)

- **Who:** bosses, Abteilung Ewig and some high-tier PMCs, by their loadout rows: the rifle in their Primary slot comes with an underbarrel launcher part and a few 40 mm rounds in the rig. One weapon, as today; the part and rounds drop as loot with it.
- **When (built on `AiGrenadeDecision`):**
  - 40 mm HE: at a group of two or more targets within 4 m of each other, 20-150 m away **(tune)**, with a clear arc and no squadmate within 8 m of the impact; at most one shot per 30 s **(tune)**; at a Hüter or a hunter pack whenever in range.
  - 40 mm incendiary (when carried, Act 3 loadouts): at Wächter first, otherwise as HE.
  - 40 mm smoke: in place of a smoke grenade, for the same reasons (crossing, retreat).
  - Never inside 25 m (arming).
- **Aim:** `ThrowSolver`'s arc solution with the round's velocity, and the archetype's error radius.
- **Dodging:** bots that see a launcher round land within 10 m react as to a grenade (existing dodge rule).
- **Rockets:** no AI uses them (non-goal) until AI weapon switching exists.

## 8. Availability (designer: by trader level; incendiaries easier in Act 3)

- **By trader level (designer sets the levels):** Allied QM sells the M79, XM148, M202 and 40 mm rounds; the Soviet QM sells the underbarrel prototype, the RPO, 40 mm rounds and the Soviet incendiary grenade; the Engineer keeps the AN-M14. Proposal: launchers at the highest QM level, 40 mm HE and buckshot one level below **(tune)**.
- **Act 3 rule (Claude's call, no stock system):** incendiary rockets, 40 mm incendiary rounds and both incendiary grenades are listed one trader level lower once Act 3 starts. Act state comes from the story mission framework's lock meter and acts; until that exists, a dev flag `ForceAct3` in the hub's debug menu.
- Smoke and illumination rounds are listed one level below HE.
- **Loot:** launcher ammunition is rare in containers; elites drop what they carry.

## 9. Catalog rows (designer, xlsx)

New or changed rows, with the columns this spec needs:

- **Weapons sheet:** `m202_flash`, `rpo_rys`, `m79` (class Launcher **(Claude's call)**): feed kind (magazine or single), reload time, weight, grid size, recoil, sway, value, sold by, phase.
- **Weapon parts sheet:** move `underbarrel_grenade_launcher` (XM148) here from the grenades sheet; add the Soviet underbarrel prototype (AK family), interface `gl_mount`; launcher reload time.
- **Ammo (or grenades) sheet:** 40 mm HE (exists), 40 mm incendiary, 40 mm buckshot (pellets, damage per pellet), 40 mm smoke, 40 mm illumination; M202 rocket clip (four incendiary rockets, sealed); RPO incendiary container. New columns: payload, arming distance, lifetime, burst radius, burst damage, fire patch radius and time.
- **Grenades sheet:** the Soviet incendiary hand grenade (real basis by the designer); burst damage for the AN-M14.
- **Faction loadouts sheet:** underbarrel parts and 40 mm rounds on the elite rows.
- Phase: Post-slice.

## 10. Pure logic and tests

| Class | Covers |
|---|---|
| `SingleFeed` (in `WeaponController`) | load, unload, last-used type, reload-to-cycle on a loaded tube, chamber check result |
| `FireControl` | the launcher mode in the cycle for a rifle with an underbarrel |
| `PayloadRules` | arming distance (dud before), which effect each payload starts, flat burst inside the radius, pellets per shot |
| `Backblast` | cone hits, wall reflection on the shooter |
| `AiLauncherDecision` | group, range, arc, squadmate, cooldown and Wächter rules |
| `BurnStatus` | duration and multiplier |
| Trade listing | Act 3 lowers incendiary listing levels by one |

xUnit for each; GUT smoke fires an underbarrel HE round from the AK in the AI range (and the M79 and M202 once their rows exist).

## 11. Build order

1. Single-round loading, payloads, per-ammo lifetime, pellets.
2. The Soviet underbarrel on `ak_type` (the `gl_mount` interface, the launcher fire mode); the 40 mm rounds.
3. Fire burst, `Ignite` with duration and multiplier, the AN-M14 burst, the Soviet incendiary grenade.
4. The M79, the M202 (sealed clip) and the RPO, and backblast.
5. AI elite underbarrel use; the Act 3 listing rule.
6. The XM148, when the M16A1 is built.

Every step that adds an item waits for the designer's catalog rows; pure logic and its tests can come first.

## Docs updated with this spec

- Throwables spec: launchers "come with the weapons that carry them" now point here.
- Wächter spec section 3: thermite's landing burst counts as direct fire damage.
- README "Not built yet": a line for this spec.

## Decisions

1. Each side gets an incendiary rocket launcher (M202 FLASH, RPO "Rys"), an incendiary hand grenade and 40 mm grenade launchers with HE, incendiary, buckshot, smoke and illumination rounds (designer).
2. Unlocked by trader level; incendiaries listed one level lower in Act 3 (designer; listing rule Claude's call).
3. Elite AI use 40 mm underbarrels only; rocket-carrying AI wait for AI weapon switching (designer, option a).
4. Launchers are guns with a payload: single-round loading, payloads handing off to the throwables' effects, underbarrels as a second barrel on the fire mode key (designer picked approach A).
5. Reload cycles 40 mm round types on a loaded tube; no new input (Claude's call).
6. 40 mm rounds arm at 15 m; rockets have backblast that punishes small rooms (designer accepted).
7. Flat fire burst inside its radius; numbers set so two rockets kill a Hüter and four incendiaries plus rifle fire do; thermite gains a landing burst.

## Open items

- Catalog rows and stats (designer, xlsx), including the Soviet incendiary grenade's real basis and the Soviet underbarrel's name.
- Which trader levels unlock what (designer).
- The M16A1 (host for the XM148).
