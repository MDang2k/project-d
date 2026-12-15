"""Shared numbers and helpers of the allied utility helicopter (build_helicopter.py, helicopter_hull.py, helicopter_gear.py,
helicopter_wreck.py). Metres, Z up, +Y forward (Godot -Z), pilot at -X, origin on the ground at the middle of the length
(nose to tail rotor).

The numbers are read off the designer's four-view sheet (.superpowers/vehicle-ref/vehicle_helicopter_allied.webp): the side
view is 59.6 px per metre, so Y(px) / Z(px) turn a sheet pixel of the side view into metres.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sedan as base  # noqa: E402  (puts vehicle_lib on the path; palette, camera and render helpers)
import vehicle as V  # noqa: E402
import workshop as W  # noqa: E402
import sedan_trim as T  # noqa: E402  (the one glass material)

STAGE = base.STAGE
WRECK = len(base.ARGS) > 1 and base.ARGS[1] == "wreck"
ROOT = os.getcwd()
PREFIX, COLLECTION = "HEL_", "Vehicle Helicopter"
OUT = os.path.join(ROOT, ".superpowers", "vehicle-work", "helicopter_wreck" if WRECK else "helicopter")
base.VARIANT = "burnt"                                   # the review renders show textures

PX = 59.6
X0, GROUND = 479.5, 392.0                                # sheet pixel of the model's middle and of the ground


def Y(px):
    return (X0 - px) / PX


def Z(py):
    return (GROUND - py) / PX


CELLS = dict(base.CELLS, Paint=(0, 0), PaintDark=(0, 1), Fade=(0, 2), Seat=(2, 0), SeatDark=(13, 1), Floor=(0, 1),
             Black=(11, 0), Gauge=(10, 2), Lens=(14, 2), Red=(12, 0), Rubber=(15, 0), Rust=(4, 0), Brown=(7, 0),
             Soot=(11, 0), Grass=(3, 2), GrassDark=(3, 0), Engine=(1, 2), Metal=(6, 0), Chassis=(5, 1))

HULL_NOSE, HULL_TAIL = Y(119), Y(478)                    # 6.05 .. 0.02
MAST = (0.0, Y(333), 3.52)                               # mast top = pivot of the main rotor
HUMP_TOP = 2.86
BLADE_R = 6.75                                           # main rotor 13.5 m
TAIL_HUB = (-0.20, -5.25, 3.40)
TAIL_R = 1.18
CUT_Y = -0.50                                            # where the boom is built in two pieces (the wreck snaps there)
SKID_X = 1.52
MOVING = ("MainRotor", "TailRotor", "Door_L", "Door_R", "Searchlight")
PIECES = []


def mats(*names):
    return [(n, base.pal(*CELLS[n])) for n in names]


def shop(*names):
    return W.Workshop(mats(*names), 31)


def piece(w, name, origin=None):
    ob, r = w.build(PREFIX + name, COLLECTION)
    if origin:
        V.set_origin(ob, origin)
    PIECES.append((ob, r))
    return ob


def half(hw, zb, zt, e=0.35, n=6):
    """Half cross-section (x, z) from the bottom centre to the top centre on +X: a boxy superellipse, flat sides."""
    zm, hz = (zb + zt) / 2, (zt - zb) / 2
    pts = [(0.0, zb)]
    for k in range(1, n + 1):
        a = math.radians(-90 + k * 180 / (n + 1))
        c, s = math.cos(a), math.sin(a)
        pts.append((hw * c ** e, zm + hz * math.copysign(abs(s) ** e, s)))
    return pts + [(0.0, zt)]


def lofted(w, stations, e=0.35, n=6):
    """Closed solid through stations [(y, hw, zb, zt)] (any order along Y) in the workshop; returns the rings."""
    rings, _, _ = V.loft(w.bm, [(y, half(hw, zb, zt, e, n)) for y, hw, zb, zt in stations])
    return rings


def frame(n, up=(0, 0, 1)):
    """Right-handed frame (columns across, out, up) with out = n: turns box axes x, y, z into those directions."""
    n = Vector(n).normalized()
    r = n.cross(Vector(up)).normalized()
    u = r.cross(n)
    return Matrix(((r.x, n.x, u.x), (r.y, n.y, u.y), (r.z, n.z, u.z)))


def place(vs, M, centre):
    for v in vs:
        v.co = M @ v.co + Vector(centre)
    return vs


def pane(name, M, centre, size, parent=None):
    """A flat glass pane (the one glass material), size (across, thickness, up), oriented by the frame M."""
    g = W.Workshop([("glass", "#9EC7DB")], 62)
    place(g.box((0, 0, 0), size, "glass"), M, centre)
    ob, r = g.build(PREFIX + "Glass_" + name, COLLECTION)
    ob.data.materials[0] = T.glass_material()
    if parent:
        V.parent_keep(ob, parent)
    PIECES.append((ob, r))
    return ob
