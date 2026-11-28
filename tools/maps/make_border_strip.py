"""Builds data/maps/border_strip.layout.json from the approved 2D map (coordinates from map-border-strip-design.md s8)."""
import json
import math
import random
import sys

OUT = sys.argv[1]
W, D = 300.0, 400.0

zones, buildings, props, terrain, routes, markers = [], [], [], [], [], []


def r1(v):
    return round(float(v), 2)


def zone(i, t, rect, tier=""):
    z = {"id": i, "type": t, "rect": [r1(v) for v in rect]}
    if tier:
        z["lootTier"] = tier
    zones.append(z)


def op(wall, offset, kind="door", width=1.4, height=2.4, sill=0.0, floor=0):
    o = {"wall": wall, "kind": kind, "offset": r1(offset), "width": width, "height": height}
    if sill:
        o["sill"] = sill
    if floor:
        o["floor"] = floor
    return o


def building(i, x, y, w, d, floors=1, fh=3.0, enterable=True, doors="S", extra=None, walls=None, elev=0.0):
    b = {"id": i, "rect": [r1(x), r1(y), r1(w), r1(d)], "floors": floors, "floorHeight": fh, "enterable": enterable}
    if elev:
        b["elevation"] = elev
    if enterable:
        ops = []
        for wall in doors:
            length = w if wall in "NS" else d
            ops.append(op(wall, (length - 1.4) / 2))
        # two windows on the long walls, ground floor
        ops.append(op("N" if "N" not in doors else "S", w * 0.2, "window", 1.2, 1.2, 1.0))
        ops.append(op("E" if "E" not in doors else "W", d * 0.3, "window", 1.2, 1.2, 1.0))
        for f in range(1, floors):  # windows on every face of the upper floors
            for wall in "NESW":
                length = w if wall in "NS" else d
                ops.append(op(wall, (length - 1.2) / 2, "window", 1.2, 1.2, 1.0, f))
        if extra:
            ops += extra
        b["openings"] = ops
        if walls:
            b["interiorWalls"] = walls
        if floors > 1:
            b["stairs"] = [{"rect": [r1(x + 1.0), r1(y + 1.0), 5.0, 1.6], "dir": "E"}]
    buildings.append(b)


def prop(i, kind, x, y, size, rot=0, elev=0.0):
    p = {"id": i, "kind": kind, "pos": [r1(x), r1(y)], "size": [r1(s) for s in size]}
    if rot:
        p["rot"] = r1(rot)
    if elev:
        p["elevation"] = elev
    props.append(p)


def mk(i, t, x, y, h=0.0, **pr):
    m = {"id": i, "type": t, "pos": [r1(x), r1(y)]}
    if h:
        m["height"] = h
    if pr:
        m["props"] = {k: str(v) for k, v in pr.items()}
    markers.append(m)


def terr(i, kind, rect, h):
    terrain.append({"id": i, "kind": kind, "rect": [r1(v) for v in rect], "height": h})


# ------------------------------------------------------------------ zones
zone("z_strip", "transit", [130, 0, 50, 400], "low")
zone("z_crossing", "core", [98, 180, 124, 48], "high")
zone("z_allied_post", "poi", [28, 134, 76, 60], "mid")
zone("z_allied_barracks", "poi", [28, 232, 60, 36], "mid")
zone("z_water_tower", "poi", [92, 42, 16, 16], "mid")
zone("z_convoy", "poi", [60, 30, 54, 100], "mid")
zone("z_soviet_post", "poi", [210, 108, 80, 180], "mid")
zone("z_relay", "poi", [196, 30, 48, 60], "mid")
zone("z_rail_halt", "poi", [246, 34, 50, 86], "mid")
zone("z_heli", "poi", [90, 326, 30, 40], "high")
zone("z_village", "poi", [156, 322, 100, 56], "low")
zone("z_woods", "perimeter", [4, 34, 58, 94], "low")
zone("z_boss", "boss", [132, 90, 40, 140], "high")

# ------------------------------------------------------------------ terrain
terr("trench_north", "cut", [160, 118, 5, 58], 1.8)
terr("trench_south", "cut", [160, 316, 5, 70], 1.8)
terr("inspection_pit", "cut", [143, 196, 14, 12], 1.8)
terr("hill_base", "mound", [196, 30, 48, 60], 1.5)
terr("hill_mid", "mound", [203, 38, 34, 44], 3.0)
terr("hill_top", "mound", [210, 47, 20, 26], 4.5)

# ------------------------------------------------------------------ buildings
# crossing: halls open to the road side as well
building("customs_west", 98, 182, 30, 44, 2, 3.2, doors="SE", extra=[op("E", 20)])
building("customs_east", 190, 182, 32, 44, 2, 3.2, doors="SW", extra=[op("W", 20)])
building("kiosk", 149, 180, 8, 7, doors="S")
# Allied side
building("allied_tower", 91, 140, 9, 9, 3, 3.0, doors="S")
building("water_tower", 96, 46, 8, 8, 3, 3.5, doors="S")
for n, (x, y) in enumerate([(35, 165), (50, 165), (35, 179), (50, 179)], 1):
    building(f"tent_{n}", x, y, 10, 8, doors="S")
building("allied_barracks", 30, 236, 34, 14, doors="SE")
building("fuel_point", 72, 252, 10, 10, enterable=False)
# Soviet side
building("east_tower_1", 226, 112, 12, 12, 3, 3.0, doors="W")
building("east_tower_2", 245, 250, 10, 10, 3, 3.0, doors="W")
building("command_post", 245, 160, 28, 18, doors="W",
         walls=[[262, 160, 262, 166], [262, 169, 262, 178]])  # radio room at the east end, door gap at y 166-169
building("soviet_barracks_1", 215, 215, 40, 13, doors="NS")
building("soviet_barracks_2", 215, 234, 40, 13, doors="NS")
building("kennels", 270, 125, 14, 9, doors="W")
building("motor_pool", 225, 262, 38, 22, doors="NS", extra=[op("S", 28, "door", 4.0, 3.2)])
# north
building("relay_hut", 216, 55, 10, 8, doors="S", elev=4.5)
building("rail_station", 248, 38, 22, 16, doors="W")
building("signal_box", 278, 70, 7, 8, doors="W")
# village ruins
for n, (x, y, w, d) in enumerate([(158, 350, 14, 10), (190, 336, 13, 10), (206, 326, 13, 10), (222, 346, 13, 10), (196, 360, 14, 10)], 1):
    building(f"house_{n}", x, y, w, d, doors="N")
building("church", 240, 330, 10, 16, 2, 4.0, doors="N")

# ------------------------------------------------------------------ props
for i in range(5):
    x = 42 + 11 * i
    truck = i in (1, 3)
    prop(f"queue_w_{i}", "vehicle", x, 203, [7, 2.5, 3.0] if truck else [4.5, 2.0, 1.6])
    x2 = 232 + 11 * i
    prop(f"queue_e_{i}", "vehicle", x2, 203, [7, 2.5, 3.0] if truck else [4.5, 2.0, 1.6])
for n, (x, y) in enumerate([(120, 194), (120, 212), (164, 194), (164, 212), (208, 194), (208, 212)]):
    prop(f"canopy_column_{n}", "column", x, y, [1.0, 1.0, 5.5])
prop("gate_west", "barrier", 128.5, 203, [0.3, 8, 1.0])
prop("gate_east", "barrier", 180, 203, [0.3, 8, 1.0])
# fences along the strip with gaps so it stays walkable
n = 0
for y in range(8, 400, 16):
    if 176 < y < 230:
        continue
    prop(f"fence_west_{n}", "fence", 134, y, [0.3, 12, 1.6])
    prop(f"fence_signal_{n}", "fence", 176, y, [0.3, 12, 1.6])
    n += 1
# convoy
for n, (x, y, rot) in enumerate([(67, 35, 8), (71, 55, -12), (81, 79, 20), (91, 101, 5)], 1):
    prop(f"convoy_truck_{n}", "vehicle", x, y, [10, 3.2, 3.2], rot)
prop("convoy_apc", "wreck", 104, 124, [12, 4.5, 2.8], -10)
prop("convoy_crates_1", "crateStack", 76, 66, [2.4, 1.6, 1.4])
prop("convoy_crates_2", "crateStack", 96, 112, [2.4, 1.6, 1.4], 30)
# helicopter crash
prop("heli_fuselage", "wreck", 106, 346, [10, 3, 3.0], -10)
prop("heli_tail", "wreck", 113, 343, [6, 0.8, 3.4], -15)
for n, (x, y) in enumerate([(98, 352), (114, 352), (100, 338), (116, 336)], 1):
    prop(f"heli_debris_{n}", "rubble", x, y, [2.2, 1.6, 1.0], n * 40)
# rail halt
prop("rail_platform", "platform", 279, 47, [14, 22, 1.0])
prop("boxcar_1", "wreck", 288, 90, [3.2, 14, 3.4], 10)
prop("boxcar_2", "wreck", 290, 106, [3.2, 12, 3.4], -8)
# signals relay
prop("relay_mast", "mast", 224, 48, [0.8, 0.8, 18.0], elev=4.5)
# woods: trunks (same random walk as the 2D map)
rnd = random.Random(7)
trees = []
while len(trees) < 46:
    tx, ty = rnd.uniform(4, 62), rnd.uniform(34, 128)
    if all((tx - ox) ** 2 + (ty - oy) ** 2 > 36 for ox, oy in trees):
        trees.append((tx, ty))

# ------------------------------------------------------------------ markers
SPAWNS = {
    "W1": (22, 40, "west"), "W2": (20, 165, "west"), "W3": (40, 300, "west"),
    "E1": (268, 10, "east"), "E2": (274, 150, "east"), "E3": (274, 330, "east"),
}
for k, (x, y, side) in SPAWNS.items():
    mk(f"spawn_{k.lower()}", "playerSpawn", x, y, side=side)
trees = [t for t in trees if all(math.hypot(t[0] - s[0], t[1] - s[1]) > 3 for s in SPAWNS.values())]
for n, (x, y) in enumerate(trees):
    prop(f"tree_{n}", "tree", x, y, [0.8, 0.8, 9.0])

# foliage: woods clumps on a jittered grid, plus thickets round the spawns
rf = random.Random(11)
n = 0
for gx in range(5):
    for gy in range(8):
        x = 4 + 58 / 5 * (gx + 0.5) + rf.uniform(-2, 2)
        y = 34 + 94 / 8 * (gy + 0.5) + rf.uniform(-2, 2)
        mk(f"fol_wood_{n}", "foliage", x, y, size="9,3,9")
        n += 1
for k, pts in {"w2": [(14, 160), (26, 172)], "w3": [(34, 296), (46, 304)], "e1": [(262, 8), (274, 14)],
               "e2": [(268, 144), (280, 156)], "e3": [(268, 324), (280, 336)]}.items():
    for j, (x, y) in enumerate(pts):
        mk(f"fol_thicket_{k}_{j}", "foliage", x, y, size="10,2.6,10")

# extracts
mk("ext_west_road", "extract", 6, 215, kind="open", side="west", size="6,3,12")
mk("ext_east_siding", "extract", 292, 235, kind="open", side="east", size="6,3,12")
mk("tunnel_west", "tunnel", 66, 247, pair="tunnel_east", cost=3000, seconds=4, side="west", size="4,3,4")
mk("tunnel_east", "tunnel", 228, 274, pair="tunnel_west", cost=3000, seconds=4, side="east", size="4,3,4")
mk("ext_flare_lz", "extract", 150, 14, kind="flare", seconds=8, size="12,4,12")
# transits (free south-west to Kreuzdorf, paid handcar south-east to Rail Yard) and where arrivals appear
mk("transit_kreuzdorf", "transit", 18, 392, to="kreuzdorf", cost=0, size="8,3,8")
mk("transit_rail_yard", "transit", 290, 385, to="rail_yard", cost=2000, size="8,3,8")
mk("arrival_kreuzdorf", "arrival", 30, 380, **{"from": "kreuzdorf"})
mk("arrival_rail_yard", "arrival", 278, 372, **{"from": "rail_yard"})

# loot
for i, (x, y, h) in enumerate([(113, 208, 0), (206, 208, 0), (104, 346, 0), (258, 168, 0)]):
    mk(f"loot_high_{i}", "loot", x, y, h, tier="high")
mid = [(100, 52, 3.5), (78, 100, 0), (40, 169, 0), (235, 222, 0), (240, 270, 0), (70, 258, 0), (120, 330, 0),
       (221, 59, 4.5), (259, 47, 0), (286, 100, 0)]
for i, (x, y, h) in enumerate(mid):
    extra = {"gives": "radio_room_key"} if i == 3 else {}
    mk(f"loot_mid_{i}", "loot", x, y, h, tier="mid", **extra)
low = [(210, 342), (190, 365), (160, 356), (20, 335), (150, 60), (150, 340), (260, 380), (60, 380), (30, 95), (270, 300)]
for i, (x, y) in enumerate(low):
    mk(f"loot_low_{i}", "loot", x, y, tier="low")

# lock, knowledge, quests, landmarks, boss route, minefields
mk("loot_tower_cache", "loot", 96, 142, tier="mid", requires="stash.tower_cache")
mk("lock_radio_room", "lock", 262, 167.5, key="radio_room_key", title="radio_room", size="0.3,2.6,3", code="lock.bunker_side_room")
mk("loot_radio_room", "loot", 268, 169, tier="high")
mk("know_tunnel_note", "knowledgeSpot", 47, 243, id="tunnel_note", item="german_lab_note_probe_7")
mk("know_guard_diary", "knowledgeSpot", 153, 176, id="guard_diary", item="guard_s_diary_march_1965")
mk("know_minefield_map", "knowledgeSpot", 235, 240, id="minefield_map", item="minefield_map")
mk("know_evac_order", "knowledgeSpot", 162, 147, id="evac_order", item="evacuation_order_1965")
mk("know_door_code", "knowledgeSpot", 258, 176, id="door_code", item="bunker_side_room_door_code")
mk("know_tower_note", "knowledgeSpot", 245, 316, id="tower_note", item="tower_cache_note")
mk("know_radio_log", "knowledgeSpot", 224, 50, id="radio_log", item="radio_log_with_frequency")
mk("quest_heli", "questZone", 104, 330, size="12,4,12")
mk("quest_east_tower", "questZone", 232, 118, 7.5, size="8,3,8")
mk("quest_customs", "questZone", 115, 218, size="12,4,12")
for i, (nm, x, y) in enumerate([("canopy", 150, 172), ("east_tower", 232, 108), ("heli_tail", 113, 338), ("convoy_apc", 104, 114),
                               ("water_tower", 100, 42), ("relay_mast", 224, 42), ("church", 245, 324), ("allied_tower", 95, 134)]):
    mk(f"landmark_{nm}", "landmark", x, y, name=f"landmark.{nm}")
for i, (x, y) in enumerate([(72, 45), (110, 100), (138, 150), (150, 200), (146, 265), (124, 325)]):
    mk(f"boss_route_{i}", "bossRoute", x, y, squad="deserters", order=i)
mk("minefield_north", "minefield", 151, 70, size="38,2,80")
mk("minefield_south", "minefield", 151, 276, size="38,2,72")
for lane, pts in {"north": [(141, 30), (141, 60), (158, 80), (158, 110)], "south": [(141, 240), (141, 270), (160, 290), (160, 312)]}.items():
    for i, (x, y) in enumerate(pts):
        mk(f"safe_lane_{lane}_{i}", "safeLane", x, y, lane=lane, order=i)

# AI: friendly patrols, ambient bandits, looters
for i, (x, y) in enumerate([(88, 152), (62, 176), (100, 62), (110, 232)]):
    mk(f"ai_allied_{i}", "aiSpawn", x, y, preset="allied_pmc", patrolRadius=14, side="west")
for i, (x, y) in enumerate([(232, 128), (255, 182), (238, 224), (244, 272)]):
    mk(f"ai_soviet_{i}", "aiSpawn", x, y, preset="soviet_pmc", patrolRadius=14, side="east")
for i, (x, y) in enumerate([(80, 90), (112, 352), (200, 350)]):
    mk(f"ai_bandit_{i}", "aiSpawn", x, y, preset="bandit", patrolRadius=18)
for i, (x, y) in enumerate([(45, 95), (80, 62), (118, 328), (205, 338), (246, 350), (70, 222), (252, 224), (290, 120)]):
    mk(f"ai_looter_{i}", "aiSpawn", x, y, preset="looter", patrolRadius=12, rollGroup="looters", rollMin=4, rollMax=6)
# waves
mk("wave_patrol_west", "waveSpawn", 60, 140, wave="patrol", atMin=8, preset="allied_pmc", count=3, side="west")
mk("wave_patrol_east", "waveSpawn", 268, 108, wave="patrol", atMin=8, preset="soviet_pmc", count=3, side="east")
mk("wave_bandit_north", "waveSpawn", 190, 4, wave="bandit", atMin="8,16,24", preset="bandit", count=4)
mk("wave_bandit_south", "waveSpawn", 175, 394, wave="bandit", atMin="8,16,24", preset="bandit", count=4)

# ------------------------------------------------------------------ routes
def route(i, pts, exposed=False):
    r = {"id": i, "points": [[r1(x), r1(y)] for x, y in pts]}
    if exposed:
        r["exposed"] = True
    routes.append(r)


route("r_w1_water_tower", [(22, 40), (60, 50), (98, 56)])
route("r_w1_post", [(22, 40), (40, 100), (70, 125), (92, 148)])
route("r_w2_crossing", [(20, 165), (60, 172), (95, 160), (100, 198), (113, 203)])
route("r_post_strip", [(95, 160), (125, 176), (150, 172)])
route("r_w3_heli", [(40, 300), (80, 320), (104, 335)])
route("r_w3_west_road", [(40, 300), (30, 250), (10, 215)])
route("r_w2_tunnel", [(20, 165), (45, 230), (66, 247)])
route("r_heli_crossing", [(104, 335), (110, 280), (113, 230)])
route("r_crossing_road", [(60, 203), (128, 203), (150, 203), (180, 203), (250, 203)])
route("r_e1_relay", [(268, 10), (248, 40), (222, 58)])
route("r_e1_post", [(268, 10), (270, 60), (262, 110), (240, 122)])
route("r_e2_command", [(274, 150), (262, 168), (250, 175)])
route("r_e2_siding", [(274, 150), (285, 200), (290, 235)])
route("r_e3_village", [(274, 330), (240, 335), (205, 340)])
route("r_e3_siding", [(274, 330), (285, 280), (290, 240)])
route("r_e2_crossing", [(274, 150), (240, 190), (222, 203)])
route("r_village_tunnel", [(205, 340), (228, 300), (228, 274)])
route("r_village_heli", [(205, 345), (160, 350), (112, 345)])
route("r_strip_north", [(150, 20), (150, 170)], True)
route("r_strip_south", [(150, 232), (150, 390)], True)
route("r_patrol_road", [(186, 1), (186, 399)], True)


# ------------------------------------------------------------------ auto cover and spawn screens
def rect_of(p):
    return (p["pos"][0] - p["size"][0] / 2, p["pos"][1] - p["size"][1] / 2, p["size"][0], p["size"][1])


def seg_hits(a, b, r):
    t0, t1 = 0.0, 1.0
    for axis in (0, 1):
        o, dlt = a[axis], b[axis] - a[axis]
        lo, hi = r[axis], r[axis] + r[2 + axis]
        if abs(dlt) < 1e-6:
            if o < lo or o > hi:
                return False
            continue
        n_, f_ = (lo - o) / dlt, (hi - o) / dlt
        if n_ > f_:
            n_, f_ = f_, n_
        t0, t1 = max(t0, n_), min(t1, f_)
        if t0 > t1:
            return False
    return True


def blockers():
    out = [tuple(b["rect"]) for b in buildings]
    out += [tuple(t["rect"]) for t in terrain if t["kind"] == "mound" and t["height"] >= 2]
    out += [rect_of(p) for p in props if p["size"][2] >= 1.8]
    return out


def los(a, b):
    return not any(seg_hits(a, b, r) for r in blockers())


high = [(m["pos"][0], m["pos"][1]) for m in markers if m["type"] == "loot" and m["props"]["tier"] == "high"]
spawn_pts = {k: (v[0], v[1]) for k, v in SPAWNS.items()}
screen_n = 0
for _ in range(6):
    changed = False
    for k, s in spawn_pts.items():
        targets = [p for kk, p in spawn_pts.items() if kk != k] + high
        for t in targets:
            if los(s, t):
                d = math.hypot(t[0] - s[0], t[1] - s[1])
                ux, uy = (t[0] - s[0]) / d, (t[1] - s[1]) / d
                x, y = s[0] + ux * 7, s[1] + uy * 7
                x, y = min(max(x, 2), W - 2), min(max(y, 2), D - 2)
                prop(f"spawn_screen_{screen_n}", "wall", x, y, [7.0, 0.6, 2.4], math.degrees(math.atan2(-ux, -uy)) * -1 + 90 if False else -math.degrees(math.atan2(uy, ux)) + 90)
                screen_n += 1
                changed = True
    if not changed:
        break

# landmarks: every spawn must see 3; add radio pylons near the spawns that do not
pyl = 0
for k, s0 in spawn_pts.items():
    def seen():
        return sum(1 for m in markers if m["type"] == "landmark" and los(s0, tuple(m["pos"])))
    for dist in (30, 40, 50, 60):
        for ang in range(0, 360, 30):
            if seen() >= 3:
                break
            x = s0[0] + dist * math.cos(math.radians(ang))
            y = s0[1] + dist * math.sin(math.radians(ang))
            if not (6 < x < W - 6 and 6 < y < D - 6):
                continue
            if any(b["rect"][0] - 3 < x < b["rect"][0] + b["rect"][2] + 3 and b["rect"][1] - 3 < y < b["rect"][1] + b["rect"][3] + 3 for b in buildings):
                continue
            if not los(s0, (x, y)):
                continue
            prop(f"pylon_{pyl}", "mast", x, y, [0.8, 0.8, 14.0])
            mk(f"landmark_pylon_{pyl}", "landmark", x + 1.5, y, name="landmark.pylon")
            pyl += 1
        if seen() >= 3:
            break

# cover on the main routes: a piece every time an open stretch passes 22 m
cover_n = 0
kinds = ["lowWall", "sandbags", "rubble", "crateStack"]
for rt in routes:
    if rt.get("exposed"):
        continue
    pts = rt["points"]
    cover_rects = [(b["rect"][0] - 2.5, b["rect"][1] - 2.5, b["rect"][2] + 5, b["rect"][3] + 5) for b in buildings] + \
                  [(rect_of(p)[0] - 2.5, rect_of(p)[1] - 2.5, rect_of(p)[2] + 5, rect_of(p)[3] + 5) for p in props if p["size"][2] >= 0.5] + \
                  [(t["rect"][0] - 2.5, t["rect"][1] - 2.5, t["rect"][2] + 5, t["rect"][3] + 5) for t in terrain if t["kind"] == "mound"]
    open_len = 0.0
    for a, b in zip(pts, pts[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(1, math.ceil(length))
        for s in range(steps):
            t = (s + 0.5) / steps
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if any(r[0] <= px <= r[0] + r[2] and r[1] <= py <= r[1] + r[3] for r in cover_rects):
                open_len = 0.0
                continue
            open_len += length / steps
            if open_len > 20.0:
                heading = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
                x, y = px + nx * 1.8, py + ny * 1.8
                p = {"id": f"cover_{cover_n}", "kind": kinds[cover_n % 4], "pos": [r1(x), r1(y)], "size": [3.0, 0.9, 1.1]}
                p["rot"] = r1(-heading)
                props.append(p)
                cover_rects.append((x - 1.5 - 2.5, y - 0.45 - 2.5, 3 + 5, 0.9 + 5))
                cover_n += 1
                open_len = 0.0

layout = {
    "id": "border_strip", "size": [W, D], "sizeClass": "medium", "raidMinutes": 30,
    "requiredMarkers": ["waveSpawn", "questZone", "knowledgeSpot", "lock", "bossRoute", "minefield", "safeLane", "foliage", "transit", "arrival"],
    "zones": zones, "buildings": buildings, "props": props, "terrain": terrain, "routes": routes, "markers": markers,
}


def dump(d):
    out = ["{"]
    keys = list(d)
    for ki, k in enumerate(keys):
        v = d[k]
        comma = "," if ki < len(keys) - 1 else ""
        if isinstance(v, list) and v and isinstance(v[0], dict):
            out.append(f'  "{k}": [')
            for i, item in enumerate(v):
                out.append("    " + json.dumps(item, separators=(", ", ": ")) + ("," if i < len(v) - 1 else ""))
            out.append("  ]" + comma)
        else:
            out.append(f'  "{k}": ' + json.dumps(v, separators=(", ", ": ")) + comma)
    out.append("}")
    return "\n".join(out) + "\n"


open(OUT, "w", encoding="utf-8").write(dump(layout))
print(f"zones={len(zones)} buildings={len(buildings)} props={len(props)} (screens={screen_n}, cover={cover_n}) terrain={len(terrain)} routes={len(routes)} markers={len(markers)}")
