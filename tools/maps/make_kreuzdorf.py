"""Builds data/maps/kreuzdorf.layout.json from the spec (docs/superpowers/specs/maps/map-kreuzdorf-design.md).

    python tools/maps/make_kreuzdorf.py

All positions and counts are a first pass to tune against the validator and playtests. x east, y south, metres.
"""
import random
from pathlib import Path

from maplib import Map, op

ROOT = Path(__file__).resolve().parent.parent.parent
m = Map("kreuzdorf", 280.0, 280.0, "medium", 25,
        ["questZone", "knowledgeSpot", "lock", "bossRoute", "foliage", "transit", "arrival"])

# ------------------------------------------------------------------ zones
m.zone("z_river", "transit", [0, 0, 44, 280], "low")
m.zone("z_road", "transit", [86, 0, 20, 280], "low")
m.zone("z_village", "poi", [86, 80, 96, 140], "mid")
m.zone("z_square", "core", [108, 82, 62, 56], "high")
m.zone("z_klinik", "core", [172, 44, 52, 44], "high")
m.zone("z_farm_north", "perimeter", [214, 52, 56, 44], "low")
m.zone("z_farm_east", "perimeter", [214, 172, 56, 40], "low")
m.zone("z_woods", "perimeter", [186, 212, 90, 64], "low")
m.zone("z_pharmacy", "poi", [114, 124, 16, 14], "mid")
m.zone("z_boss", "boss", [108, 40, 130, 120], "high")

# ------------------------------------------------------------------ terrain: the Kreuzbach, with a shallow ford
m.terr("river_north", "cut", [14, 0, 16, 190], 0.9)
m.terr("river_ford", "cut", [14, 190, 16, 20], 0.3)
m.terr("river_south", "cut", [14, 210, 16, 70], 0.9)
m.terr("millpond", "cut", [44, 74, 18, 12], 0.5)

# ------------------------------------------------------------------ the core: Landklinik
# two floors, wards along a corridor, the pharmacy vault at the east end behind a door gap at y 62-65
m.building("klinik", 178, 52, 38, 24, 2, 3.2, doors="SW",
           walls=[[190, 52, 190, 60], [190, 66, 190, 76], [204, 52, 204, 62], [204, 65, 204, 76], [190, 64, 197, 64]],
           extra=[op("N", 6)])
m.building("ambulance_bay", 180, 80, 12, 8, doors="S")

# ------------------------------------------------------------------ the core: village square
m.building("church", 118, 88, 14, 22, 1, 6.0, doors="SE")
m.building("church_tower", 118, 80, 7, 7, 4, 3.0, doors="E")
m.building("rathaus", 148, 90, 16, 14, 2, 3.2, doors="SW")
# POI: village houses, school, Gasthaus, bakery, drug stores
m.building("pharmacy", 116, 126, 12, 10, 1, 3.0, doors="N", walls=[[122, 126, 122, 130], [122, 133, 122, 136]])
m.building("gasthaus", 150, 124, 16, 12, 2, 3.0, doors="NW")
m.building("bakery", 134, 142, 10, 9, doors="W")
m.building("drogerie", 106, 164, 10, 9, doors="W")
m.building("school", 130, 172, 24, 12, 1, 3.4, doors="NW")
m.building("petrol_shop", 108, 214, 10, 8, doors="W")
for n, (x, y, w, d, floors) in enumerate([
        (112, 56, 10, 9, 2), (132, 54, 9, 9, 1), (152, 62, 11, 9, 2), (150, 44, 9, 8, 1), (170, 100, 10, 9, 1),
        (170, 120, 10, 10, 2), (170, 148, 11, 9, 1), (152, 152, 10, 9, 1), (130, 192, 10, 9, 2), (152, 194, 11, 9, 1),
        (116, 190, 9, 8, 1), (168, 176, 10, 10, 1)], 1):
    m.building(f"house_{n}", x, y, w, d, floors, 3.0, enterable=n not in (3, 8, 11), doors="S" if n % 2 else "W")

# ------------------------------------------------------------------ the river side: water mill and boat
m.building("water_mill", 34, 52, 14, 16, 2, 3.2, doors="SE")
m.prop("mill_wheel", "wreck", 31.5, 60, [2.0, 5.0, 3.0])
m.prop("bridge_stub_west", "platform", 11, 132, [6, 5, 0.6])
m.prop("bridge_stub_east", "platform", 33, 132, [6, 5, 0.6])

# ------------------------------------------------------------------ farms
m.building("farm_north_house", 222, 60, 14, 10, 2, 3.0, doors="S")
m.building("barn_north", 242, 66, 20, 14, doors="SW", extra=[op("W", 4, "door", 4.0, 3.2)])
m.prop("silo_north", "tower", 236, 88, [6, 6, 14.0])
m.building("farm_east_house", 220, 182, 14, 10, doors="N")
m.building("barn_east", 240, 188, 20, 14, doors="NW", extra=[op("W", 4, "door", 4.0, 3.2)])
for n, (x, y) in enumerate([(224, 100), (230, 110), (252, 98), (226, 166), (250, 170), (262, 182), (212, 196)]):
    m.prop(f"hay_{n}", "crateStack", x, y, [2.6, 1.6, 1.4], n * 25)

# ------------------------------------------------------------------ woods: huts, deer stand, trees
m.building("hunter_hut_1", 204, 238, 8, 7, doors="N")
m.building("hunter_hut_2", 244, 222, 8, 7, doors="W")
m.prop("deer_stand", "tower", 228, 250, [2.2, 2.2, 5.0])

# petrol station canopy, pumps and sign
for n, (x, y) in enumerate([(92, 212), (92, 226), (102, 212), (102, 226)]):
    m.prop(f"canopy_column_{n}", "column", x, y, [0.6, 0.6, 4.5])
m.prop("petrol_pump_1", "crateStack", 97, 216, [0.8, 0.6, 1.4])
m.prop("petrol_pump_2", "crateStack", 97, 222, [0.8, 0.6, 1.4])
m.prop("petrol_sign", "mast", 90, 204, [0.5, 0.5, 8.0])

# cemetery: low walls and rows of stones beside the church
for n, (x, y, w, d) in enumerate([(138, 76, 14, 0.5), (138, 90, 14, 0.5), (131, 83, 0.5, 12)]):
    m.prop(f"cemetery_wall_{n}", "lowWall", x, y, [w, d, 1.1])
for n, (x, y) in enumerate([(134, 79), (138, 79), (142, 79), (134, 84), (138, 84), (142, 84)]):
    m.prop(f"grave_{n}", "lowWall", x, y, [0.8, 0.3, 0.9])
# village square: fountain, parked and wrecked cars, fences between gardens
m.prop("fountain", "lowWall", 140, 114, [4.0, 4.0, 0.9])
for n, (x, y, rot) in enumerate([(100, 90, 85), (100, 128, 92), (96, 160, 80), (140, 112, 20), (178, 82, 5), (96, 190, 90)]):
    m.prop(f"car_{n}", "vehicle", x + (8 if n == 3 else 0), y, [4.4, 1.9, 1.6], rot)
for n, (x, y, w, d) in enumerate([(128, 62, 0.3, 10), (148, 76, 12, 0.3), (166, 136, 0.3, 12), (148, 166, 14, 0.3), (146, 206, 12, 0.3)]):
    m.prop(f"fence_garden_{n}", "fence", x, y, [w, d, 1.4])

# ------------------------------------------------------------------ vegetation
rng = random.Random(21)
trees = []
while len(trees) < 42:  # the woods
    x, y = rng.uniform(190, 274), rng.uniform(214, 274)
    if all((x - ox) ** 2 + (y - oy) ** 2 > 40 for ox, oy in trees) and not m.inside_building(x, y, 3):
        trees.append((x, y))
orchard = [(218 + 8 * i, 120 + 9 * j) for i in range(6) for j in range(3)]
riverbank = [(38, y) for y in (12, 30, 98, 116, 150, 168, 232, 250)]

# ------------------------------------------------------------------ player spawns: field edges and woods
for key, (x, y) in {"n": (150, 12), "ne": (272, 24), "e": (270, 140), "se": (264, 266), "s": (148, 272), "sw": (34, 262)}.items():
    m.spawn(key, x, y)
all_trees = [t for t in trees + orchard + riverbank if all((t[0] - s[0]) ** 2 + (t[1] - s[1]) ** 2 > 12 for s in m.spawns.values())]
for n, (x, y) in enumerate(all_trees):
    m.prop(f"tree_{n}", "tree", x, y, [0.8, 0.8, 8.0 if y > 200 else 5.0])

n = 0
for gx in range(5):
    for gy in range(3):
        m.mk(f"fol_wood_{n}", "foliage", 196 + 18 * gx + rng.uniform(-3, 3), 220 + 20 * gy + rng.uniform(-3, 3), size="9,3,9")
        n += 1
for i, (x, y) in enumerate([(222, 124), (240, 134), (258, 122), (40, 20), (40, 108), (40, 160), (40, 240),
                            (142, 20), (160, 22), (266, 36), (262, 134), (262, 150), (140, 262), (158, 264), (44, 254),
                            (80, 46), (74, 140), (72, 236), (196, 140), (200, 164)]):
    m.mk(f"fol_hedge_{i}", "foliage", x, y, size="10,2.4,5")

# ------------------------------------------------------------------ extracts and transits
m.mk("ext_north_road", "extract", 96, 5, kind="open", size="10,3,6")
m.mk("ext_river_ford", "extract", 4, 200, kind="open", size="6,3,14")
m.mk("ext_mill_boat", "extract", 22, 52, kind="paid", cost=3000, seconds=6, size="8,3,8")
m.mk("ext_farm_track", "extract", 275, 158, kind="open", size="6,3,12")
m.mk("transit_border_strip", "transit", 52, 6, to="border_strip", cost=0, size="8,3,8")
m.mk("transit_hochwald", "transit", 274, 244, to="hochwald", cost=0, size="8,3,10")
m.mk("arrival_border_strip", "arrival", 62, 20, **{"from": "border_strip"})
m.mk("arrival_hochwald", "arrival", 260, 244, **{"from": "hochwald"})

# ------------------------------------------------------------------ loot
for i, (x, y, h) in enumerate([(210, 70, 0),        # Landklinik pharmacy vault
                               (196, 56, 3.2),      # operating theatre (upper floor)
                               (210, 56, 0),        # hospital pharmacy store
                               (121, 94, 0),        # church sacristy
                               (160, 94, 3.2)]):    # Rathaus safe
    m.mk(f"loot_high_{i}", "loot", x, y, h, tier="high")
mid = [(125, 131, 0), (111, 168, 0), (113, 218, 0), (160, 128, 0), (144, 178, 0), (117, 60, 3.0), (175, 125, 3.0),
       (231, 65, 0), (230, 187, 0), (208, 242, 0), (42, 60, 3.2), (134, 196, 3.0)]
for i, (x, y, h) in enumerate(mid):
    extra = {"gives": "pharmacy_key"} if i == 3 else {}
    m.mk(f"loot_mid_{i}", "loot", x, y, h, tier="mid", **extra)
low = [(140, 146), (175, 104), (175, 152), (156, 156), (157, 198), (172, 181), (136, 58), (252, 72), (250, 194),
       (248, 226), (226, 256), (96, 214), (44, 58), (155, 48), (184, 84), (120, 194)]
for i, (x, y) in enumerate(low):
    m.mk(f"loot_low_{i}", "loot", x, y, tier="low")

# ------------------------------------------------------------------ locks, knowledge, quests, landmarks, boss
m.mk("lock_pharmacy", "lock", 122, 131.5, key="pharmacy_key", title="pharmacy_room", size="0.3,2.6,3")
m.mk("loot_pharmacy_room", "loot", 126, 131, tier="mid")
m.mk("lock_klinik_vault", "lock", 204, 63.5, code="lock.kreuzdorf_vault", title="klinik_vault", size="0.3,2.6,3")
m.mk("know_physician_diary", "knowledgeSpot", 172, 104, id="physician_diary")
m.mk("know_priest_diary", "knowledgeSpot", 126, 106, id="priest_diary")
m.mk("know_patient_log", "knowledgeSpot", 182, 70, id="patient_log")
m.mk("quest_church_tower", "questZone", 121.5, 83.5, 9.0, size="5,3,5")
m.mk("quest_water_mill", "questZone", 41, 60, size="12,4,12")
m.mk("quest_operating_theatre", "questZone", 197, 58, 3.2, size="10,3,8")
for name, x, y in [("church_tower", 121.5, 78), ("klinik", 197, 48), ("water_mill", 41, 49), ("silo", 236, 92), ("petrol_sign", 90, 202)]:
    m.mk(f"landmark_{name}", "landmark", x, y, name=f"landmark.{name}")
for i, (x, y) in enumerate([(234, 84), (200, 92), (170, 112), (136, 118), (100, 110), (66, 70)]):
    m.mk(f"boss_route_{i}", "bossRoute", x, y, squad="mattes", order=i)

# ------------------------------------------------------------------ AI: weak, mostly looters
for i, (x, y) in enumerate([(122, 70), (146, 116), (166, 168), (140, 206), (96, 222), (232, 96), (238, 204), (216, 246)]):
    m.mk(f"ai_looter_{i}", "aiSpawn", x, y, preset="looter", patrolRadius=12, rollGroup="looters", rollMin=5, rollMax=7)
for i, (x, y) in enumerate([(196, 96), (60, 70), (250, 130)]):
    m.mk(f"ai_bandit_{i}", "aiSpawn", x, y, preset="bandit", patrolRadius=16)

# ------------------------------------------------------------------ routes
m.route("r_road", [(96, 4), (96, 80), (96, 150), (96, 214), (96, 276)])
m.route("r_n_square", [(150, 12), (140, 40), (122, 72), (136, 112)])
m.route("r_ne_klinik", [(272, 24), (230, 40), (200, 90), (184, 90)])
m.route("r_ne_farm", [(272, 24), (262, 56), (240, 86), (232, 118)])
m.route("r_e_klinik", [(270, 140), (232, 140), (200, 104), (184, 92)])
m.route("r_e_track", [(270, 140), (275, 158)])
m.route("r_square_klinik", [(140, 114), (168, 114), (184, 92)])
m.route("r_square_drug", [(140, 114), (130, 140), (118, 170), (112, 212)])
m.route("r_se_woods", [(264, 266), (236, 240), (208, 232), (180, 200), (166, 170)])
m.route("r_s_village", [(148, 272), (140, 232), (124, 206), (120, 180)])
m.route("r_sw_ford", [(34, 262), (40, 230), (34, 200)])
m.route("r_ford_road", [(34, 200), (62, 204), (92, 210)])
m.route("r_mill", [(96, 80), (70, 66), (50, 62)])
m.route("r_north_checkpoint", [(96, 10), (70, 10), (52, 8)])
m.route("r_farm_east", [(270, 140), (250, 170), (232, 194)])
m.route("r_meadow", [(62, 100), (70, 160), (62, 204)], True)

m.finish(ROOT / "data" / "maps" / "kreuzdorf.layout.json")
