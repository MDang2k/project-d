"""Canvas top and spare wheel of the eastern jeep (tools/build_jeep_east.py): the tarp as a thin sheet over the cabin and the
load area (light sag between the bows, a short drop over the doors and a full one behind them), seams, tie-down tabs, the
back panels with the rolled-up flap, and the upright spare on the tailgate. `B` is what build_jeep_east shares."""
import math

from mathutils import Matrix

import rings as R
import vehicle as V
import workshop as W

import sedan_body as S           # prism_on, sloped
import sedan_trim as T           # piece, built, face_y

THICK = 0.020
Z_FULL, Z_DOOR = 1.17, 1.755                    # lower edge of the tarp behind and over the doors
SIDE = [(0.0, 0.0), (0.60, 0.0), (0.70, -0.028), (0.752, -0.085), (0.775, -0.16), (0.790, -0.26), (0.805, -0.45),
        (0.815, -0.79)]                          # side curve: x, z below the top (top centre first); the full drop is 0.79
# stations (y, top z, lower edge z): front header, over the doors, the step behind the rear door, the load area, the back
STATIONS = [(0.385, 1.860, Z_DOOR), (0.300, 1.900, Z_DOOR), (0.150, 1.940, Z_DOOR), (-0.050, 1.952, Z_DOOR),
            (-0.200, 1.960, Z_DOOR), (-0.360, 1.935, Z_DOOR), (-0.520, 1.962, Z_DOOR), (-0.700, 1.964, Z_DOOR),
            (-0.860, 1.940, Z_DOOR), (-0.985, 1.962, Z_DOOR), (-1.040, 1.962, Z_FULL), (-1.200, 1.944, Z_FULL),
            (-1.350, 1.962, Z_FULL), (-1.500, 1.948, Z_FULL), (-1.650, 1.952, Z_FULL), (-1.760, 1.944, Z_FULL)]
BACK_Y0, BACK_Y1 = (-1.905, Z_FULL), (-1.757, 1.947)     # the leaning back plane: (y, z) bottom and top
OPENING = (0.51, 1.80)                                   # half width and top of the rear opening
SPARE_AT = (0.215, -2.032, 1.04)


def lean(y, z):
    """Back panel and the last stations lean back going down, following the back plane."""
    k = (BACK_Y1[0] - BACK_Y0[0]) / (BACK_Y1[1] - BACK_Y0[1])
    return y - k * (BACK_Y1[1] - z) * min(1.0, max(0.0, (-1.0 - y) / 0.75)) if y < -1.0 else y


def half_profile(top, low, n=7):
    """The side curve cut at the lower edge, n points from the top centre out to the lower edge (x, z)."""
    pts = [(x, top + dz) for x, dz in SIDE]
    cut_dz = low - top
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if b[1] - top <= cut_dz:                               # the curve reaches the lower edge inside this segment
            t = (a[1] - low) / (a[1] - b[1]) if a[1] != b[1] else 0.0
            out.append((a[0] + (b[0] - a[0]) * t, low))
            break
        out.append(b)
    # n points: keep the top flat points, thin or add the side points evenly by arc length
    lens = [0.0]
    for a, b in zip(out, out[1:]):
        lens.append(lens[-1] + math.dist(a, b))
    fixed = 3                                                   # top centre, top flat end, first corner point
    ts = [lens[i] for i in range(min(fixed, len(out)))]
    rest = n - len(ts)
    start, end = ts[-1], lens[-1]
    ts += [start + (end - start) * (k + 1) / rest for k in range(rest)]
    res = []
    for t in ts:
        for i in range(len(out) - 1):
            if t <= lens[i + 1] + 1e-9:
                u = (t - lens[i]) / (lens[i + 1] - lens[i]) if lens[i + 1] > lens[i] else 0.0
                res.append((out[i][0] + (out[i + 1][0] - out[i][0]) * u, out[i][1] + (out[i + 1][1] - out[i][1]) * u))
                break
    return res


def ring_outline(half):
    """Full outline from the lower left edge over the top to the lower right edge."""
    return [(-x, z) for x, z in reversed(half[1:])] + half


def inner_of(path):
    """The path moved THICK towards the inside (down on top, inwards on the sides), the same number of points."""
    out = []
    for i, (x, z) in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(tx, tz)
        out.append((x + tz / d * THICK, z - tx / d * THICK))
    return out


def surface_z(y):
    """Top height of the tarp at y (between stations), for seams laid on it."""
    for (y0, z0, _), (y1, z1, _) in zip(STATIONS, STATIONS[1:]):
        if y1 <= y <= y0:
            return z0 + (z1 - z0) * (y0 - y) / (y0 - y1)
    return STATIONS[-1][1]


def tarp(B):
    w = W.Workshop(B.mats("Canvas", "CanvasD", "Strap"), 16)
    rings = []
    for y, top, low in STATIONS:
        half = half_profile(top, low)
        outer = ring_outline(half)
        inner = inner_of(outer)
        loop = outer + inner[::-1]
        rings.append([w.bm.verts.new((x, lean(y, z), z)) for x, z in loop])
    for a, b in zip(rings, rings[1:]):
        R.bridge(w.bm, a, b)
    w.bm.faces.new(rings[0][::-1])
    w.bm.faces.new(rings[-1])
    # back panels: the corners of the tarp round the rear, with the opening between them (one polygon, notched)
    outline = ring_outline(half_profile(STATIONS[-1][1], Z_FULL))
    poly = [(OPENING[0], Z_FULL)] + outline[::-1] + [(-OPENING[0], Z_FULL), (-OPENING[0], OPENING[1]), (OPENING[0], OPENING[1])]
    S.prism_on(w, "Canvas", poly, S.sloped(BACK_Y0, BACK_Y1, -1), -THICK * 0.5, THICK * 0.5)
    return w


def straps(B):
    """Tie-down tabs along the lower edge of the tarp behind the doors, a strap pair on each side of the back."""
    w = W.Workshop(B.mats("Strap", "Metal", "Canvas"), 18)
    for s in (-1, 1):
        for y in (-1.07, -1.30, -1.54, -1.73):
            x = 0.818
            w.box((s * x, lean(y, 1.22), 1.235), (0.010, 0.050, 0.150), "Strap")
    return w


def seams(B):
    """Raised seams over the three panels: across at the bows, along at the sides of the flat top."""
    w = W.Workshop(B.mats("CanvasD",), 19)
    for y in (-0.31, -0.78, -1.28):
        z = surface_z(y)
        w.box((0, y, z - 0.004), (1.20, 0.022, 0.016), "CanvasD", chamfer=0.0)
    for s in (-1, 1):
        pts = [(y, z) for y, z, _ in STATIONS if y < 0.3][::3]
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            w.bar((s * 0.46, y0, z0 - 0.004), (s * 0.46, y1, z1 - 0.004), (0.020, 0.014), "CanvasD", chamfer=0.0, extra=0.004)
    return w


def flap(B):
    """The rear flap rolled up over the opening, tied with two straps; its roll is part of the tarp (static)."""
    w = W.Workshop(B.mats("Canvas", "CanvasD", "Strap"), 20)
    yc, zc = lean(-1.80, 1.878) - 0.022, 1.878
    w.cylinder((0, yc, zc), 0.085, 2 * OPENING[0] + 0.12, "Canvas", sides=10, rot=(0, 90, 0))
    for x in (-0.30, 0.30):
        w.box((x, yc, zc), (0.050, 0.196, 0.196), "Strap", chamfer=0.012)
    return w


def spare(B):
    """Upright spare on the tailgate: tyre and steel wheel (the tread texture of the wheels) and its bracket plate."""
    w = W.Workshop(B.mats("Rubber", "Rim", "Hubcap", "Metal", "Chassis"), 52)
    B.wheel_parts(w, (0, 0, 0), (0, 90, 0))
    ob, r = B.piece(w, "Spare", origin=(0, 0, 0))
    B.tyre_tread.wrap(ob, 1, B.TYRE, B.TYRE_V, B.SIDES, B.OUT)
    ob.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Z"))               # the wheel's outer face to the back
    ob.location = SPARE_AT
    m = W.Workshop(B.mats("Chassis", "Metal"), 53)
    m.box((SPARE_AT[0], -1.924, SPARE_AT[2]), (0.26, 0.050, 0.26), "Chassis", chamfer=0.02)       # mounting plate
    m.cylinder((SPARE_AT[0], -1.962, SPARE_AT[2]), 0.05, 0.05, "Metal", sides=8, rot=(90, 0, 0))
    m.box((SPARE_AT[0] + 0.205, -1.930, SPARE_AT[2] - 0.02), (0.07, 0.07, 0.40), "Chassis", chamfer=0.01)  # bracket arm
    m.box((SPARE_AT[0] + 0.205, -1.955, SPARE_AT[2] + 0.30), (0.08, 0.05, 0.05), "Metal")
    return [(ob, r), T.built(B, m, B.PREFIX + "SpareMount")]


def build(B):
    parts = []
    for name, shop in (("Tarp", tarp(B)), ("TarpStraps", straps(B)), ("TarpSeams", seams(B)), ("TarpFlap", flap(B))):
        ob, r = shop.build(B.PREFIX + name, B.COLLECTION)
        parts.append((ob, r))
    parts += spare(B)
    return parts
