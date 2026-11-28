"""Helpers for the map layout scripts (data/maps/<id>.layout.json, raid map standard).

Coordinates are map metres: x east, y south. A script appends zones, buildings, props, terrain, routes and markers and
calls finish(), which adds the spawn screens, the landmark pylons and the route cover the validator asks for, then
writes the file.
"""
import json
import math


class Map:
    def __init__(self, map_id, width, depth, size_class, raid_minutes, required):
        self.id, self.W, self.D = map_id, width, depth
        self.size_class, self.raid_minutes, self.required = size_class, raid_minutes, required
        self.zones, self.buildings, self.props = [], [], []
        self.terrain, self.routes, self.markers = [], [], []
        self.spawns = {}

    def zone(self, i, kind, rect, tier=""):
        z = {"id": i, "type": kind, "rect": [r1(v) for v in rect]}
        if tier:
            z["lootTier"] = tier
        self.zones.append(z)

    def building(self, i, x, y, w, d, floors=1, fh=3.0, enterable=True, doors="S", extra=None, walls=None, elev=0.0):
        b = {"id": i, "rect": [r1(x), r1(y), r1(w), r1(d)], "floors": floors, "floorHeight": fh, "enterable": enterable}
        if elev:
            b["elevation"] = elev
        if enterable:
            ops = [op(wall, ((w if wall in "NS" else d) - 1.4) / 2) for wall in doors]
            # two ground-floor windows on walls without a door, then windows on every face of the upper floors
            ops.append(op("N" if "N" not in doors else "S", w * 0.15, "window", 1.2, 1.2, 1.0))
            ops.append(op("E" if "E" not in doors else "W", d * 0.2, "window", 1.2, 1.2, 1.0))
            for f in range(1, floors):
                for wall in "NESW":
                    length = w if wall in "NS" else d
                    ops.append(op(wall, (length - 1.2) / 2, "window", 1.2, 1.2, 1.0, f))
            b["openings"] = ops + (extra or [])
            if walls:
                b["interiorWalls"] = walls
            if floors > 1:
                run = min(5.0, w - 2.0)
                b["stairs"] = [{"rect": [r1(x + 1.0), r1(y + 1.0), r1(run), 1.6], "dir": "E"}]
        self.buildings.append(b)

    def prop(self, i, kind, x, y, size, rot=0, elev=0.0):
        p = {"id": i, "kind": kind, "pos": [r1(x), r1(y)], "size": [r1(s) for s in size]}
        if rot:
            p["rot"] = r1(rot)
        if elev:
            p["elevation"] = elev
        self.props.append(p)

    def mk(self, i, marker_type, x, y, h=0.0, **pr):
        m = {"id": i, "type": marker_type, "pos": [r1(x), r1(y)]}
        if h:
            m["height"] = h
        if pr:
            m["props"] = {k: str(v) for k, v in pr.items()}
        self.markers.append(m)

    def terr(self, i, kind, rect, h):
        self.terrain.append({"id": i, "kind": kind, "rect": [r1(v) for v in rect], "height": h})

    def route(self, i, pts, exposed=False):
        r = {"id": i, "points": [[r1(x), r1(y)] for x, y in pts]}
        if exposed:
            r["exposed"] = True
        self.routes.append(r)

    def spawn(self, key, x, y, **pr):
        self.spawns[key] = (x, y)
        self.mk(f"spawn_{key}", "playerSpawn", x, y, **pr)

    # ---- sight geometry (same rule as the validator's GeometryQueries)

    def blockers(self):
        out = [tuple(b["rect"]) for b in self.buildings]
        out += [tuple(t["rect"]) for t in self.terrain if t["kind"] == "mound" and t["height"] >= 2]
        out += [rect_of(p) for p in self.props if p["size"][2] >= 1.8]
        return out

    def sees(self, a, b):
        return not any(seg_hits(a, b, r) for r in self.blockers())

    def inside_building(self, x, y, grow=0.0):
        return any(b["rect"][0] - grow < x < b["rect"][0] + b["rect"][2] + grow
                   and b["rect"][1] - grow < y < b["rect"][1] + b["rect"][3] + grow for b in self.buildings)

    # ---- the validator's rules, satisfied automatically

    def screen_spawns(self):
        """Walls that keep spawns from seeing each other or high-tier loot."""
        high = [(m["pos"][0], m["pos"][1]) for m in self.markers if m["type"] == "loot" and m["props"]["tier"] == "high"]
        n = 0
        for _ in range(8):
            changed = False
            for k, s in self.spawns.items():
                for t in [p for kk, p in self.spawns.items() if kk != k] + high:
                    if self.sees(s, t):
                        d = math.hypot(t[0] - s[0], t[1] - s[1])
                        ux, uy = (t[0] - s[0]) / d, (t[1] - s[1]) / d
                        x = min(max(s[0] + ux * 7, 2), self.W - 2)
                        y = min(max(s[1] + uy * 7, 2), self.D - 2)
                        self.prop(f"spawn_screen_{n}", "wall", x, y, [7.0, 0.6, 2.4], -math.degrees(math.atan2(uy, ux)) + 90)
                        n += 1
                        changed = True
            if not changed:
                break
        return n

    def pylons_for_landmarks(self):
        """Every spawn must see three landmarks; add telephone pylons near the ones that do not."""
        n = 0
        for s in self.spawns.values():
            def seen():
                return sum(1 for m in self.markers if m["type"] == "landmark" and self.sees(s, tuple(m["pos"])))
            for dist in (30, 40, 50, 60, 20, 75, 90):
                for ang in range(0, 360, 30):
                    if seen() >= 3:
                        break
                    x = s[0] + dist * math.cos(math.radians(ang))
                    y = s[1] + dist * math.sin(math.radians(ang))
                    if not (6 < x < self.W - 6 and 6 < y < self.D - 6) or self.inside_building(x, y, 3) or not self.sees(s, (x, y)):
                        continue
                    self.prop(f"pylon_{n}", "mast", x, y, [0.8, 0.8, 12.0])
                    self.mk(f"landmark_pylon_{n}", "landmark", x + 1.5, y, name="landmark.pylon")
                    n += 1
                if seen() >= 3:
                    break
        return n

    def cover_routes(self, kinds=("lowWall", "sandbags", "rubble", "crateStack"), every=20.0):
        """A piece of cover on every non-exposed route once an open stretch passes `every` metres."""
        def grown(r, g=2.5):
            return (r[0] - g, r[1] - g, r[2] + 2 * g, r[3] + 2 * g)
        rects = [grown(b["rect"]) for b in self.buildings]
        rects += [grown(rect_of(p)) for p in self.props if p["size"][2] >= 0.5]
        rects += [grown(t["rect"]) for t in self.terrain if t["kind"] == "mound"]
        n = 0
        for rt in self.routes:
            if rt.get("exposed"):
                continue
            open_len = 0.0
            for a, b in zip(rt["points"], rt["points"][1:]):
                length = math.hypot(b[0] - a[0], b[1] - a[1])
                steps = max(1, math.ceil(length))
                for s in range(steps):
                    t = (s + 0.5) / steps
                    px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    if any(r[0] <= px <= r[0] + r[2] and r[1] <= py <= r[1] + r[3] for r in rects):
                        open_len = 0.0
                        continue
                    open_len += length / steps
                    if open_len > every:
                        heading = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                        nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
                        x, y = px + nx * 1.8, py + ny * 1.8
                        self.props.append({"id": f"cover_{n}", "kind": kinds[n % len(kinds)], "pos": [r1(x), r1(y)],
                                           "size": [3.0, 0.9, 1.1], "rot": r1(-heading)})
                        rects.append((x - 4.0, y - 2.95, 8.0, 5.9))
                        n += 1
                        open_len = 0.0
        return n

    def finish(self, out):
        screens = self.screen_spawns()
        pylons = self.pylons_for_landmarks()
        screens += self.screen_spawns()  # a pylon can open or block a line; settle again
        cover = self.cover_routes()
        layout = {
            "id": self.id, "size": [self.W, self.D], "sizeClass": self.size_class, "raidMinutes": self.raid_minutes,
            "requiredMarkers": self.required, "zones": self.zones, "buildings": self.buildings, "props": self.props,
            "terrain": self.terrain, "routes": self.routes, "markers": self.markers,
        }
        open(out, "w", encoding="utf-8", newline="\n").write(dump(layout))
        print(f"zones={len(self.zones)} buildings={len(self.buildings)} props={len(self.props)} "
              f"(screens={screens}, pylons={pylons}, cover={cover}) markers={len(self.markers)}")


def r1(v):
    return round(float(v), 2)


def op(wall, offset, kind="door", width=1.4, height=2.4, sill=0.0, floor=0):
    o = {"wall": wall, "kind": kind, "offset": r1(offset), "width": width, "height": height}
    if sill:
        o["sill"] = sill
    if floor:
        o["floor"] = floor
    return o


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


def dump(d):
    out = ["{"]
    keys = list(d)
    for ki, k in enumerate(keys):
        v = d[k]
        comma = "," if ki < len(keys) - 1 else ""
        if isinstance(v, list) and v and isinstance(v[0], dict):
            out.append(f'  "{k}": [')
            out += ["    " + json.dumps(item, separators=(", ", ": ")) + ("," if i < len(v) - 1 else "") for i, item in enumerate(v)]
            out.append("  ]" + comma)
        else:
            out.append(f'  "{k}": ' + json.dumps(v, separators=(", ", ": ")) + comma)
    out.append("}")
    return "\n".join(out) + "\n"
