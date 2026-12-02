# Die Wächter: hunters, Hüter and frost wounds

Date: 2026-11-29

Status: approved design, not implemented. Answers the GDD §21 open question "Alien design" and fills GDD §3's "Aliens (late story): TBD". Decisions from the brainstorm on 2026-11-27 to 2026-11-29. **Spoilers.** Numbers marked **(tune)**. Choices not stated by the designer are marked **(Claude's call)**. Names as in the story names spec (Die Wächter, Der Gefangene, Abteilung Ewig, the Hollowed).

**Terms.** The story specs call Die Wächter as a whole "the Wardens". This spec keeps that: "the Wardens" = all Wächter. The two kinds are the **hunter** and the **Hüter** ("keeper", the tall one) **(Claude's call: internal working names; the player-facing names are open, designer)**.

## Intent

- The Wächter are the prison's builders, returning in Act 3 to reseal it (story core truth). They must feel alien and cold, not like soldiers with odd guns, and keep the game's creeping horror.
- Two kinds (designer, direction D): **hunters** you fight and loot, so the extraction loop keeps working in Act 3, and the **Hüter** you mostly flee, so the dread stays.
- Ewigstein is the lure (designer, idea E): what you carry decides how hard they come. Your loot is your danger.
- Their hits freeze instead of cut (designer, idea I), and fire is the counter. **Frost never kills** (designer): it cripples, the Wächter finish.
- They fight everyone (designer, idea M): Act 3 raids become three-way fights.
- They bring silence (designer, idea N): the opposite of Der Gefangene's noise.

### Non-goals

- Closing extracts or sealing the map (designer rejected idea J: too frustrating).
- The fire weapons themselves: the incendiary launchers (Allied M202 FLASH, Soviet RPO "Rys"), the incendiary grenades per side, the grenade launchers and their ammunition go in a separate spec (launchers and incendiaries, next). This spec only says how fire affects the Wächter.
- The endings' scripts (story endings spec) and story mission 8's script (story mission framework); this spec gives them the AI and hooks.
- Der Gefangene is never shown (story core truth).
- A general injury-penalty path for human AI (fractures, destroyed limbs): only frost reaches AI here (section 4).

### Anti-goals

- No glow, no green, no neon (GDD §3, art direction): Wächter read by shape, frost and silence.
- No early sightings: nothing Wächter appears before Act 3 or mission 8 (GDD §3).
- A Hüter must never become routine to kill: it costs the heaviest weapons in the game.
- No death from frost alone (designer): a player never dies without a hit landing.

## 0. Current state

| Exists | Where | In this design |
|---|---|---|
| Story: Wächter built the prison, return in Act 3, hostile to all humans; mission 8 "First Contact" in The Labs; the Seal ending makes them stop; after ending 3 they withdraw | story core truth, story arc missions (Act 3 at lock <= 40 or mission 8 done), story endings §3 | this spec is their gameplay |
| Art rule: smooth, non-human geometry, kept out of early assets | asset pipeline spec section 1 | section 9 |
| The Hollowed: separate simple AI (`AiHollowed`), body-part health, spawn markers with lock thresholds, dev field `HollowedLevel`, human AI rules for fighting a non-human enemy, Hollowed-only lure channel for carried shards, armor turning their hits into blunt damage, door fallback (only `LockedDoor` blocks until doors exist) | `docs/superpowers/specs/ai/hollowed-design.md` (not built) | the pattern this spec follows; build after it |
| Fire: `FirePatch` (molotov 3 m 15 s, thermite 1 m 20 s); AI flee fire patches (`AiHuman.Grenades.cs` 172); signal flare (thrown red light, 60 s) | throwables spec (built) | fire hurts, repels and thaws (sections 3, 4, 5) |
| Burning: `BurnStatus` with fixed constants (6 HP/s, 3 s linger, legs plus thorax plus stomach); `HealthComponent.Ignite()` takes no duration or multiplier | `scripts/systems/throwables/GrenadeEffects.cs` 31-63, `HealthComponent.cs` 58 | gets a duration and a damage multiplier (section 3) |
| Status effects in `StatusEffects`: bleeding, fracture (arm: sway x1.4; no reload penalty), destroyed arm (reload x1.6), pain; per-arm and per-leg penalties multiply; `ComputePenalties` is called only for the player (`Player.cs` 421) | `scripts/systems/StatusEffects.cs` 235-258 | new per-part **frost** (section 4) |
| HUD status tags (BURNING, FRACTURE, TEAR GAS…) | `PlayerHud.DrawTags` (`scripts/ui/PlayerHud.cs` 285-313); `HudRules.HealthShown` (`scripts/systems/HudRules.cs` 20) gates the body silhouette | FROZEN tag and frost in both (section 4) |
| Ewigstein shards; canisters shield by `ItemCategory.Canister` (counted as 0 in `EwigsteinRules.CountUnshielded`); `ExposureModel` | `scripts/systems/ExposureModel.cs` 71-76 (M8e, built; the M8e spec's name `ShieldsContents` does not exist in code) | the lure needs a shielded-shard count too (section 2) |
| Wächter fragments: Scientist buys them, lore and money only, Late | Cascade Site spec | dropped by Wächter (section 8) |
| AP-incendiary rifle rounds (`ammo_7_62x39_ap_incendiary`, `ammo_7_62x54r_ap_incendiary`), Post-slice, already in Bandit and Soviet PMC loadouts | catalog `ammo.csv`, `faction_loadouts.csv` | small ignite chance on hunters (section 3) |
| Faction table | faction rules spec (`FactionInfo`, issue #4) | new faction `waechter` (section 7) |

## 1. Two kinds

| | Hunter | Hüter |
|---|---|---|
| Look | low, long-limbed, on all fours; smooth glazed-stone shapes, pale frost colours | about 2.6 m **(tune)**, upright, slow; a smooth frost shell over a darker body |
| Group | packs of 2-3 **(tune)** | one, alone |
| Speed | fast: sprint about 8 m/s **(tune)**, quick sideways bursts | slow walk about 1.6 m/s **(tune)**, never runs |
| Attack | lunge from up to 4 m: 12 damage plus 35 frost on the part hit **(tune)**; 1.2 s between lunges | frost aura (section 4) and a close slam: 40 damage plus 50 frost **(tune)**, 3 s wind-up you can see and hear |
| Weapons | none: they never shoot | none |
| Health | about 120 HP over head, core and four limbs **(tune)**; no armor | shell plus body (section 3) |
| Drop | small Wächter fragment | large Wächter fragment |

Actor ids `waechter_hunter` and `waechter_hueter` **(Claude's call)**.

### How their hits land (Claude's call)

- **Part hit:** a hunter lunge hits a leg (60%) or an arm (40%) **(tune)**: it goes for the limbs. A Hüter slam hits the thorax (50%), the stomach (25%) or an arm (25%) **(tune)**; it never hits the head, so a slam is never a one-shot.
- **Armor:** both attacks are penetration tier 2 **(tune)** through the normal armor rules (`ReceiveDamage(part, damage, tier)`): armor that stops the hit turns it into blunt damage, as the Hollowed spec does. **Frost goes through armor** (cold is not stopped by a vest).
- **No bleeding** from Wächter hits. The normal fracture roll applies to the slam only.

## 2. Senses and behaviour (Claude's call)

One new node class `AiWaechter`, separate from the human AI and from `AiHollowed` (designer picked approach A), with two pure brains.

### Hunters (`HunterBrain`)

- **States:** Roam (between open routes in the map's Wächter area) → Track (head for the strongest lure) → Circle (stay at 8-15 m **(tune)**, moving sideways, out of the target's aim line) → Lunge (one member at a time from the flank or behind) → back to Circle → Withdraw (to Roam when the lure is gone for 20 s, or when the pack drops to one).
- **The lure (designer, idea E):** carried Ewigstein is sensed through walls at **40 m per unshielded shard, up to 100 m** **(tune)**; a shard in a canister counts at **25%** (the Hollowed spec's rule). Needs a shielded-shard count next to `EwigsteinRules.CountUnshielded`. The lure goes through the Hollowed-only channel, extended to Wächter (one non-`NoiseBus` channel for non-human lures). **Any carrier** lures them: the player and AI carrying shards (Abteilung Ewig, PMCs on shard runs). The more shards a target carries, the more packs pick it.
- **Without a lure:** sight (wide 200° cone to 50 m **(tune)**) and normal `NoiseBus` hearing; they attack any human or Hollowed they find.
- **Pack:** members share one target; only one lunges at a time, the others circle opposite sides (flanking without cover use).
- **Fire:** a hunter never steps into a fire patch; it paths around or waits 3 m from its edge. A burning hunter breaks off and withdraws until the fire on it ends.
- **Doors:** they cannot open doors; they claw a closed wooden door open in 10 s **(tune)**; metal doors hold (the doors spec). Until the doors spec is built, only `LockedDoor`s block them and they do not break those (the Hollowed spec's fallback).

### Hüter (`HueterBrain`)

- **States:** Walk (a slow route through the map's Wächter area) → Pursue (the strongest lure, or any human or Hollowed in sight within 40 m) → Slam (target within 2.5 m) → Recoil (after a fire hit, section 3: steps back 3-5 m for 4 s) → Pursue.
- Never runs, never loses interest while a lure is within 60 m; otherwise returns to Walk after 30 s without a target.
- Forces any door except blast doors (5 s, loud) **(tune)**; until the doors spec is built, it is blocked by nothing but walls (it walks through `LockedDoor`s' frames only where the door is open) **(Claude's call)**.
- Walks through fire patches (the shell hisses and melts, section 3); thermite or a launcher hit makes it recoil.

### Endgame hooks

- **Keystone lure:** the keystone counts as 10 unshielded shards for the lure, whatever it is carried in **(Claude's call)**, so the Wächter hunt its carrier in endings 1 and 4.
- **Spare flag:** a story flag `waechter_spare_keystone`: while set, every Wächter ignores the keystone carrier and the mission NPCs escorting it (Weiss in ending 3) **(Claude's call)**. The endings spec sets it; this AI only honours it.
- **After an ending:** ending 3 (the Seal): no Wächter spawn (story endings §3: they withdraw). Other endings: the Act 3 rules stay **(Claude's call)**; the endings spec may override.

## 3. Health and fire (designer, with Claude's calls marked)

### Hunters

- Body-part health on their own layout: head, core, four limbs. Death at head or core destroyed. One leg destroyed: half speed; two legs: crawl-lunge only.
- Hard to hit by speed and size, not by armor.
- No pain, no bleeding, no frost on themselves: the `HealthComponent` switch the Hollowed spec adds turns status effects off, except burning.
- **Burning does double damage** to hunters (designer pick) **(tune)**: `Ignite` gains a damage multiplier per target.
- **AP-incendiary rounds:** each hit has a 15% chance **(tune)** to set the hunter burning for 2 s: `Ignite` gains a duration.

### Hüter: what reaches its HP

| Source | Shell frozen | Shell melted |
|---|---|---|
| Bullets, weak point | 5% | 100% |
| Bullets, elsewhere | 5% | 5% |
| Direct fire damage (incendiary launcher round, incendiary grenade or 40 mm incendiary burst) | 100% of the round's fire damage, and melts the shell | 100% |
| Fire patches and burning (molotov, thermite, lingering fire) | no damage; melts the shell while it stands in them (the Hüter does not burn) | no damage |
| Frag fragments, blast | 25% | 25% |
| Melee | 5% | 5% |

**(tune, Claude's call on the factors)**

- **Melting:** any fire hit or fire contact melts the shell for **6 s** **(tune)** and opens the weak point (a dark seam across the chest). The shell refreezes when the 6 s end; damage taken stays.
- **Kill cost (designer accepted):** about **2 incendiary launcher rounds** alone, or about **4 incendiary grenades or 40 mm incendiary rounds** with rifle fire into the weak point between them **(tune)**. So the Hüter's HP is twice the launcher round's fire damage; the launchers spec sets the round's damage and an incendiary grenade's at about a quarter of the HP or less, so grenades alone never kill.
- **Thermite:** its landing burst counts as direct fire damage (launchers and incendiaries spec section 5); its lingering fire patch only melts the shell and makes it recoil.
- The frost shell is not an armor tier and never wears down.

## 4. Frost wounds (designer, with Claude's calls marked)

A new per-part status in `StatusEffects` for the player and human AI (not for the Hollowed or the Wächter).

- **Frost 0-100 per body part.** Hunter lunges and Hüter slams add frost to the part hit (section 1). The **Hüter aura** adds 6 frost/s **(tune)** to the **arms and legs only** of anyone within 6 m **(tune)** with line of sight to the Hüter; head and torso frost come from direct hits only (designer decision a: frost never kills).
- **Effects at full frost (scaled by frost):**

| Part | Effect at full frost |
|---|---|
| Arm | sway x1.6, reload x1.5 **(tune)** |
| Leg | move speed x0.6, no sprint **(tune)** |
| Thorax, stomach | stamina regeneration x0.3 **(tune)** |
| Head | vision frosts at the edges (a screen effect like pain blur) |

- **Stacking per region, not per limb (Claude's call):** the arm effect uses the higher-frosted arm, the leg effect the higher-frosted leg; frost does not multiply across both arms or both legs (fractures still do).
- **Frostbite never kills (designer):** a part at 100 frost takes 1 HP/s **(tune)** until its frost drops below 80, but frostbite never takes a part below 1 HP and never destroys it.
- **Frost does not bleed** and does not cause fractures.
- **Wears off by itself (designer):** from 100 to 0 in **4 min** (the designer's 3-5 min, middle value) **(tune)**, linear.
- **HUD:** a FROZEN tag in `PlayerHud.DrawTags` while any part is above 20 **(tune)**; `HudRules.HealthShown` also shows the body silhouette when frozen; the health panel shows frost per part.
- **Human AI (Claude's call):** frost only, through a small frost penalty read by `AiHuman`: leg frost scales move speed, arm frost scales aim error (x1.6 at full). No stamina (AI have none). Fractures and destroyed limbs stay as they are for AI (non-goal).

## 5. Heat (designer pick, with Claude's calls marked)

- **Near fire, not in it:** standing within 2 m **(tune)** outside a fire patch's edge thaws every part by **10 frost/s** **(tune)**. Inside the patch you burn (throwables spec).
- **Burning flare:** a signal flare on the ground warms within 1 m for its 60 s.
- **Esbit stove (new item):** the German solid-fuel tablet stove. Set it down (use from a quick-use slot or the inventory, 2 s), it burns 60 s **(tune)**, warms within 1.5 m, lights a small area and makes a soft noise (5 m) **(tune)**. Used up when it burns out. Catalog row by the designer.
- Burning yourself also clears frost on the burning parts.

## 6. Silence (designer pick, idea N; Claude's call on numbers)

- Within 20 m of a Hüter (10 m of a hunter) **(tune)**: the Ewigstein hum stops, radio static stops, and every other sound is muffled for the player (a low-pass on the master bus scaled by the nearest Wächter's distance, the audio spec's ducking path).
- **Player only:** `NoiseBus` hearing for AI is unchanged; gunfire near a Hüter still carries to AI.
- Their own sounds are few and soft: a dry scrape, ice settling, a sharp crack before a lunge or slam (the warning the player learns).
- Silence is the first sign: a player who notices the hum stop near a deposit has a few seconds.

## 7. Factions and progression (Claude's call)

- **Faction:** new faction id `waechter` (`FactionInfo` row from the faction rules refactor): hostile to every human faction and to the Hollowed, and they to it. Excluded from reputation and friendly fire.
- **Human AI against them:** the Hollowed spec's rules for non-human enemies (shoot from where they stand, keep distance, retreat when outnumbered by archetype), extended: humans run from a Hüter at 30 m **(tune)** and throw fire at it if their loadout has any (bosses and Abteilung Ewig by their rows).
- **The Hollowed against them:** `HollowedBrain` gets a Wächter target rule: a Hollowed attacks a Wächter within 6 m or that touches it (Wächter are nearly silent and the Hollowed see poorly); Wächter attack Hollowed on sight.

| System | Wächter kills |
|---|---|
| Quests | only objectives that name the `waechter` faction or an actor |
| Skill XP | yes (normal training sources) |
| Raid result summary | yes, listed separately |
| Nemesis | no |
| Reputation, friendly fire | no |

## 8. Where and when (Claude's call, inside the story's rules)

| Condition | Wächter |
|---|---|
| Before Act 3 | none, anywhere (GDD §3) |
| Story mission 8, First Contact (The Labs) | the scripted first meeting (story mission framework); this AI with mission-placed spawns |
| Act 3 (lock <= 40 or mission 8 done) | hunter packs on inner and core maps (The Labs, Cascade Site, Hochwald, Rail Yard, Falkenberg) **(tune)**; outer maps rarely |
| Act 3, per raid | at most **one Hüter**, arriving after the raid's midpoint with a chance of 25% plus 10% per unshielded shard the player carries **(tune)** |
| After ending 3 | none (section 2, endgame hooks) |

- **Placement:** maps author `WaechterSpawn` markers (area, kind, pack size) in the layout JSON (raid map standard addendum, like `HollowedSpawn`); a Hüter arrives at a marker out of the player's sight.
- **Dev:** until the lock meter exists, raid config dev field `WaechterLevel` (none, hunters, hunters_and_hueter) and AI range flag `--waechter=hunter|hueter`.
- **Loot:** small fragment per hunter, large fragment per Hüter; catalog rows by the designer (Cascade Site spec's "Wächter fragments", Late phase). Bought by the Scientist; lore and money only.
- Only map 1 and the Border Strip exist today; other maps get markers when built.

## 9. Look, animation and sound

- **Shape language (art spec):** smooth, rounded, non-human geometry on low poly counts, pale frost colours from the palette with darker cores; no emissive anywhere. Hunters and Hüter share materials so they read as one people.
- Own rigs, not the human 19-bone body: a quadruped rig for hunters, a tall biped rig for the Hüter **(Claude's call)**. Movement is smooth and unhurried for the Hüter, darting and sudden for hunters, never the Hollowed's jerks.
- Frost on surfaces they pass: decals that fade after 30 s **(tune)**.
- Sounds: section 6.
- Models by the designer or the model designer (brief with the art task).

## 10. Performance

- Up to 6 hunters and 1 Hüter active per map **(tune)**, using the AI tick bands with a cheap think (no cover sweeps, no aim model; one sight ray).
- The silence effect is one bus filter driven by the nearest Wächter's distance.

## 11. Pure logic and tests

| Class | Covers |
|---|---|
| `HunterBrain` | state transitions, lure choice by shard count and canister, any carrier, one lunger at a time, fire avoidance, withdraw |
| `HueterBrain` | pursue, slam timing, recoil on a fire hit, lure memory, spare flag, keystone lure |
| `FrostModel` (inside `StatusEffects`) | adding frost, aura on limbs only, natural thaw over 4 min, heat thaw, frostbite floor at 1 HP, per-region effects, burning clears frost |
| `HueterShell` | frozen and melted windows, the damage table, weak point, fire patch melting without damage |
| `WaechterSpawnRules` | act, mission and ending gates, Hüter chance by shards, one per raid |

xUnit for each, including "frost alone never kills" (a player standing in the aura for 10 minutes ends with every part above 0 HP). GUT smoke spawns one hunter and one Hüter in the AI range.

## 12. Build order

1. The Hollowed (its non-human AI integration: looting, kill events, spawner, the non-`NoiseBus` lure channel, the status-effect switch).
2. The lock meter and acts (story mission framework), or the dev field until then.
3. The launchers and incendiaries spec (the Hüter killers, the per-side incendiary grenades, `Ignite` with duration and multiplier).
4. This spec: frost wounds and heat first (testable with a debug "add frost" key), then hunters, then the Hüter, then spawns and silence.

## Docs updated with this spec

- GDD §3 factions table: "Aliens (late story): TBD" points here; GDD §21: "Alien design" resolved.
- README "Not built yet": a line for this spec.
- `GLOSSARY.md`: Wächter, Hunter, Hüter, Frost.

## Decisions

1. Two kinds: killable hunter packs and the rare Hüter (designer, direction D).
2. Hunters home in on carried Ewigstein, from any carrier; canisters reduce it (designer, idea E).
3. Their hits put frost on body parts; frost wears off by itself in 3-5 min, faster near heat (designer).
4. Frost never kills: frostbite floors at 1 HP, the aura reaches limbs only (designer, option a).
5. Fire is the counter: hunters avoid fire and take double burn damage; fire melts the Hüter's shell for its weak point (designer picks).
6. A Hüter is killable at about 2 launcher rounds or 4 incendiary grenades or 40 mm rounds plus rifle fire (designer accepted).
7. They fight every human faction and the Hollowed (designer, idea M); human AI treat them as hostile.
8. Silence around them, for the player only (designer, idea N).
9. No extract closing (designer rejected idea J).
10. Separate `AiWaechter` class with two pure brains, built after the Hollowed (designer picked approach A).
11. Act 3 and mission 8 only; at most one Hüter per raid; none after the Seal ending.

## Open items

- Player-facing names for the two kinds (designer).
- Catalog rows: small and large Wächter fragments, Esbit stove (designer, xlsx).
- The launchers and incendiaries spec (next).
