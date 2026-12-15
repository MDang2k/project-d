"""Engine hump, tail boom with fin and stabiliser, rotors, skids, steps, rails, antennas, searchlight and markers of the allied
helicopter (tools/build_helicopter.py). Metres, +Y forward, pilot at -X."""
import math

from mathutils import Matrix, Vector

import helicopter_common as H
import sedan_body as S
import vehicle as V
from helicopter_common import CUT_Y, MAST, PIECES, Y, Z

HUMP = [(285, .45, 2.47, 2.55), (305, .55, 2.47, 2.68), (330, .70, 2.47, 2.85), (360, .75, 2.47, 2.87), (420, .76, 2.47, 2.84),
        (450, .66, 2.47, 2.76), (472, .52, 2.47, 2.62)]
BOOM = [(470, .53, .97, 2.14), (482, .50, 1.00, 2.11), (560, .43, 1.17, 2.18), (640, .36, 1.53, 2.26), (700, .30, 1.71, 2.29),
        (770, .21, 1.91, 2.35), (788, .17, 1.96, 2.35)]
FIN = [(-3.85, 2.20), (-5.30, 3.44), (-5.56, 3.40), (-5.56, 3.10), (-5.05, 2.14)]
SKID_PATH = [(4.99, .40), (4.96, .24), (4.82, .125), (4.60, .075), (4.20, .075), (1.90, .075), (1.45, .085), (1.28, .17)]


def at(table, y):
    """(hw, zb, zt) of the boom table at metre y."""
    pts = [(Y(px), hw, zb, zt) for px, hw, zb, zt in table]
    for a, b in zip(pts, pts[1:]):
        if b[0] <= y <= a[0]:
            t = (a[0] - y) / (a[0] - b[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return pts[0][1:] if y > pts[0][0] else pts[-1][1:]


# ==== hump, exhaust ==================================================================================================
def hump(wreck=False):
    """The engine hump (a loft) and its trim: intake grille, inspection panels, exhaust, beacon. wreck: no grille."""
    w = H.shop("Paint", "Black")
    H.lofted(w, [(Y(px), hw, zb, zt) for px, hw, zb, zt in HUMP], e=0.5)
    out = [H.piece(w, "Hump")]
    w = H.shop("Paint", "Black", "Metal", "Red", "PaintDark")
    if not wreck:
        w.box((0, 1.78, 2.868), (0.62, 0.60, 0.03), "Black")                                    # intake grille
        for k in range(4):
            w.box((0, 1.56 + 0.14 * k, 2.89), (0.62, 0.035, 0.02), "PaintDark")
    for s in (-1, 1):                                                                       # inspection panels
        for y0, y1 in ((1.2, 0.85), (0.7, 0.35)):
            ym = (y0 + y1) / 2
            w.box((s * (at(HUMP, ym)[0] * 0.985), ym, 2.66), (0.03, y0 - y1, 0.15), "Black")
    w.lathe([(-0.26, 0.255), (0.0, 0.265), (0.26, 0.225)], "Metal", sides=8, rot=(90, 0, 0), pos=(0, 0.16, 2.38))   # exhaust
    w.lathe([(0.0, 0.17), (0.03, 0.17)], "Black", sides=8, rot=(90, 0, 0), pos=(0, -0.085, 2.38))
    if not wreck:
        w.cylinder((0, 0.46, 2.77), 0.055, 0.06, "Red", sides=8)                            # beacon
    out.append(H.piece(w, "HumpTrim"))
    return out


# ==== tail ===========================================================================================================
def boom_stations(y0, y1):
    ys = [Y(px) for px, *_ in BOOM]
    inner = [y for y in ys if y1 < y < y0]
    return [(y, *at(BOOM, y)) for y in [y0] + inner + [y1]]


def boom(name, y0, y1, overlap=0.0):
    """A boom piece between y0 and y1; overlap > 0 starts it that far inside the piece in front, a hair smaller."""
    st = boom_stations(y0 + overlap, y1)
    if overlap:
        y, hw, zb, zt = st[0]
        st[0] = (y, hw * 0.96, zb + 0.015, zt - 0.015)
    w = H.shop("Paint", "PaintDark")
    H.lofted(w, st, e=0.75)
    return H.piece(w, name)


def tail_fittings(name="Fin"):
    """Fin, stabiliser, tail gearbox and bumper (all behind the cut)."""
    w = H.shop("Paint", "Metal", "PaintDark", "Black")
    w.prism(FIN, -0.05, 0.05, "Paint")
    w.prism([(-3.62, 2.26), (-3.7, 2.2), (-3.82, 2.22), (-3.78, 2.3)], -0.06, 0.06, "PaintDark")           # fin root fairing
    w.cylinder((-0.04, H.TAIL_HUB[1], H.TAIL_HUB[2]), 0.115, 0.30, "Metal", sides=8, rot=(0, 90, 0))      # gearbox
    w.prism([(-2.55, 1.80), (-2.75, 1.865), (-3.10, 1.845), (-3.20, 1.79), (-3.10, 1.725), (-2.75, 1.745)], -1.50, 1.50,
            "Paint")                                                                                  # stabiliser
    for s in (-1, 1):
        w.box((s * 1.50, -2.875, 1.795), (0.025, 0.66, 0.20), "PaintDark")
    w.tube([(0, -4.55, 1.97), (0, -5.05, 1.80), (0, -5.38, 1.78), (0, -5.46, 1.88)], 0.024, "Metal", sides=4)  # tail skid
    return H.piece(w, name)


def tail_rotor():
    w = H.shop("Black", "Metal", "Paint")
    m = w.mark()
    w.cylinder((0, 0, 0), 0.075, 0.14, "Metal", sides=8, rot=(0, 90, 0))
    for sgn in (-1, 1):
        w.box((0, 0, sgn * 0.66), (0.035, 0.20, 1.06), "Black", chamfer=0.01, rot=(0, 0, sgn * 14))
        w.box((0.04, 0, sgn * 0.17), (0.06, 0.07, 0.12), "Metal")
        w.box((0, 0, sgn * 1.17), (0.036, 0.19, 0.08), "Paint")
    vs, _ = w.since(m)
    w.move(vs, rot=(-32, 0, 0), pos=H.TAIL_HUB)
    return H.piece(w, "TailRotor", origin=H.TAIL_HUB)


# ==== main rotor =====================================================================================================
def mast():
    """The static mast, swashplate and control rods (the rotor above turns on its top)."""
    x, y, z = MAST
    w = H.shop("Metal", "PaintDark")
    w.cylinder((x, y, (H.HUMP_TOP + z) / 2), 0.095, z - H.HUMP_TOP + 0.02, "Metal", sides=8)
    w.cylinder((x, y, H.HUMP_TOP + 0.05), 0.20, 0.12, "PaintDark", sides=8)
    w.cylinder((x, y, 3.10), 0.25, 0.05, "Metal", sides=10)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        w.tube([(x + 0.21 * math.cos(r), y + 0.21 * math.sin(r), 3.12), (x + 0.21 * math.cos(r), y + 0.21 * math.sin(r), z)],
               0.014, "Metal", sides=4)
    return H.piece(w, "Mast")


ROTOR_YAW = 74.0                                    # the sheet draws the blades nearly fore and aft, a little off the axis


def turn(w, vs, deg):
    """Turns the vertices about the mast axis."""
    c = Vector(MAST)
    w.move(vs, pos=-c)
    w.move(vs, rot=(0, 0, deg))
    w.move(vs, pos=c)


def blade(w, sgn, length, tip="Paint", ragged=False):
    """One main rotor blade along sgn * X from the grip, a tapering plate with a painted tip. ragged: a snapped stump."""
    x, y, z = MAST
    r0, r1 = 0.62, 0.62 + length
    zb = z + 0.18
    for a, b, mat in ((r0, r1 - 0.40, "Black"), (r1 - 0.45, r1, tip)):
        ca = 0.215 - 0.03 * (a / H.BLADE_R)
        cb = 0.215 - 0.03 * (b / H.BLADE_R)
        pts = [(a, -ca), (b, -cb), (b, cb), (a, ca)]
        if ragged and mat == tip:
            pts = [(a, -ca), (b - 0.05, -cb), (b + 0.10, -0.11), (b - 0.12, -0.04), (b + 0.06, 0.03), (b - 0.14, 0.09),
                   (b + 0.02, cb), (a, ca)]
        pts = [(sgn * px + x, y + py) for px, py in pts]
        if sgn < 0:
            pts = pts[::-1]
        S.prism_on(w, mat, pts, lambda u, v, d: (u, v, d), zb - 0.02, zb + 0.02)
    w.cylinder((x + sgn * 0.40, y, zb), 0.075, 0.46, "Metal", sides=8, rot=(0, 90, 0))              # grip


def rotor_head(w):
    """Hub, stabiliser bar and paddles, pitch horns (everything that turns except the blades)."""
    x, y, z = MAST
    w.box((x, y, z + 0.14), (0.40, 0.40, 0.28), "Metal", chamfer=0.04)
    w.cylinder((x, y, z + 0.34), 0.04, 0.26, "Metal", sides=6)
    w.box((x, y, z + 0.47), (0.10, 0.10, 0.06), "Metal")
    w.bar((x, y - 1.15, z + 0.47), (x, y + 1.15, z + 0.47), (0.04, 0.04), "Metal", chamfer=0.0)
    for s in (-1, 1):
        w.box((x, y + s * 1.12, z + 0.47), (0.30, 0.24, 0.03), "Black", chamfer=0.01)
        w.box((x + s * 0.38, y + 0.09, z + 0.17), (0.04, 0.14, 0.03), "Metal")                       # pitch horn


def main_rotor(wreck=False):
    """The spinning rotor, pivot at the mast top. wreck: the head with one snapped stump and a bare grip (a static node,
    placed by helicopter_wreck.py)."""
    w = H.shop("Black", "Metal", "Paint")
    m = w.mark()
    rotor_head(w)
    if wreck:
        blade(w, 1, 1.25, tip="Black", ragged=True)
        blade(w, -1, 0.62, tip="Black", ragged=True)
    else:
        blade(w, 1, H.BLADE_R - 0.62)
        blade(w, -1, H.BLADE_R - 0.62)
    vs, _ = w.since(m)
    turn(w, vs, ROTOR_YAW)
    return H.piece(w, "RotorHead" if wreck else "MainRotor", origin=MAST)


# ==== skids and steps ================================================================================================
def skids():
    out = []
    for s in (-1, 1):
        x = s * H.SKID_X
        w = H.shop("PaintDark", "Metal")
        w.tube([(x, y, z) for y, z in SKID_PATH], 0.075, "PaintDark", sides=8, smooth=2)
        for yc, zc in ((4.05, 0.70), (1.55, 0.62)):
            pts = [(1.52, 0.12), (1.51, 0.28), (1.40, 0.46), (1.12, 0.60), (0.70, zc), (0.15, zc)]
            w.tube([(s * px, yc, pz) for px, pz in pts], 0.045, "PaintDark", sides=6, smooth=3)
            w.box((x, yc, 0.13), (0.14, 0.20, 0.10), "Metal")                                        # saddle
        ob = H.piece(w, "Skid_" + ("L" if s < 0 else "R"))
        lo = min(v.co.z for v in ob.data.vertices)                        # the curve overshoots a few mm: stand on z = 0
        ob.data.transform(Matrix.Translation((0, 0, -lo)))
        out.append(ob)
    return out


def steps():
    w = H.shop("Metal", "PaintDark")
    for s in (-1, 1):
        w.box((s * 1.36, 2.22, 0.40), (0.24, 0.95, 0.03), "Metal")
        for y in (1.85, 2.60):
            w.bar((s * 1.36, y, 0.40), (s * 1.22, y, 0.90), (0.03, 0.03), "PaintDark", chamfer=0.0)
    return H.piece(w, "Steps")


def rails():
    """The door rails along the side (the sliding doors ride on them) and the grab handles."""
    w = H.shop("Metal", "PaintDark")
    for s in (-1, 1):
        w.box((s * 1.20, 1.75, 2.215), (0.08, 3.40, 0.05), "Metal")
        w.box((s * 1.21, 1.75, 0.885), (0.09, 3.40, 0.04), "Metal")
    return H.piece(w, "Rails")


# ==== details ========================================================================================================
def details():
    w = H.shop("Metal", "Black", "PaintDark", "Paint", "Rubber")
    w.tube([(0.30, 3.98, 2.48), (0.30, 4.00, 2.95), (0.30, 3.25, 3.02)], 0.013, "Black", sides=4)           # antenna
    w.prism([(4.65, 2.48), (4.35, 2.48), (4.42, 2.90), (4.60, 2.90)], 0.24, 0.28, "Black")                  # roof blade
    w.prism([(4.74, 2.46), (4.66, 2.49), (5.17, 2.92), (5.20, 2.88)], -0.015, 0.015, "Metal")             # wire cutter, roof
    w.prism([(5.38, 0.82), (5.50, 0.80), (5.64, 0.42), (5.57, 0.40)], -0.015, 0.015, "Metal")             # wire cutter, chin
    w.tube([(-0.30, 5.88, 1.28), (-0.30, 6.22, 1.26)], 0.012, "Metal", sides=4)                            # pitot
    return H.piece(w, "Details")


def searchlight():
    p = (0.0, 5.78, 0.74)
    w = H.shop("Metal", "PaintDark", "Lens")
    w.box((0, 5.78, 0.70), (0.10, 0.10, 0.12), "Metal")
    w.cylinder((0, 5.84, 0.50), 0.18, 0.30, "PaintDark", sides=8, rot=(90, 0, 0))
    w.cylinder((0, 5.995, 0.50), 0.14, 0.03, "Lens", sides=8, rot=(90, 0, 0))
    return H.piece(w, "Searchlight", origin=p)


def markers():
    c = H.COLLECTION
    V.empty("Cam_Pilot", (-0.46, 4.40, 1.92), collection_name=c)
    for name, p in (("Slot_Seat_Pilot", (-0.46, 4.42, 1.20)), ("Slot_Seat_Copilot", (0.46, 4.42, 1.20)),
                    ("Slot_Cabin_1", (-0.62, 2.12, 1.28)), ("Slot_Cabin_2", (0.0, 2.12, 1.28)),
                    ("Slot_Cabin_3", (0.62, 2.12, 1.28))):
        V.empty(name, p, collection_name=c, kind="CUBE", size=0.07)
    V.empty("Marker_Rotor_Top", (MAST[0], MAST[1], 4.0), collection_name=c, size=0.1)
