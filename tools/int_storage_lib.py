"""Shared helpers and skins of the interior storage props (lockers, cases, chests, office storage), used by
build_props_int_storage.py, int_storage_e1.py and int_storage_e2.py. Not run on its own.

Parts are built in world coordinates in their CLOSED position; swing() turns a group of parts about a hinge line.
Skins: low-contrast, name prefix tex_is_ (see SKIN_OF in build_props_int_storage.py)."""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import obj, skin  # noqa: E402
from build_props_catalog import group, paint, ring_loft, rr_ring  # noqa: E402  (also routes C.render to the small-prop renderer)
from build_props_road import solid, tube_path  # noqa: E402

# ---------------------------------------------------------------- skins (u runs along the longest face edge)
def _mix(c, d, k):
    return tuple(int(c[i] * (1 - k) + d[i] * k) for i in range(3))


def _paint(base, rust=.03):
    """Painted sheet metal: fine low-contrast mottling and a few small rusty chips."""
    return (base, (((base[0] + 8, base[1] + 8, base[2] + 8), .30, 6, 6, .15), ((base[0] - 12, base[1] - 12, base[2] - 12), .22, 8, 8, -.15),
                   (_mix(base, (140, 96, 70), .5), rust, 12, 14, -.45)))


def _wood(base, grain_light=14, grain_dark=30):
    """Planks: grain streaks along u."""
    return (base, (((base[0] + grain_light, base[1] + grain_light, base[2] + grain_light), .30, 2, 60, .25),
                   ((base[0] - grain_dark, base[1] - grain_dark, base[2] - grain_dark), .24, 3, 46, -.35),
                   ((base[0] - 54, base[1] - 50, base[2] - 40), .03, 6, 20, -.55)))


T.SKINS["tex_is_locker"] = _paint((112, 128, 100))
T.SKINS["tex_is_locker_in"] = _paint((66, 78, 62), .02)
T.SKINS["tex_is_steel"] = _paint((118, 128, 122))
T.SKINS["tex_is_steel_in"] = _paint((86, 94, 90), .02)
T.SKINS["tex_is_safe"] = _paint((78, 80, 78))
T.SKINS["tex_is_case"] = _paint((112, 122, 112))
T.SKINS["tex_is_cashbox"] = _paint((82, 104, 84))
T.SKINS["tex_is_chest"] = _wood((100, 110, 74))
T.SKINS["tex_is_chest_d"] = _wood((58, 64, 44), 8, 14)
T.SKINS["tex_is_wood_raw"] = _wood((160, 130, 92))
T.SKINS["tex_is_wood_old"] = _wood((124, 112, 92))
T.SKINS["tex_is_oak"] = _wood((142, 108, 72))
T.SKINS["tex_is_canvas"] = ((122, 120, 82), (
    ((130, 128, 90), 0.30, 26, 26, 0.15), ((110, 108, 74), 0.25, 34, 34, -0.15), ((104, 100, 70), 0.05, 5, 5, -0.10)))

# palette cells (see build_props_common)
ROPE, PAPER, PAPER_D = (13, 3), C.WHITE_L, C.WHITE
DARK = (15, 0)


# ---------------------------------------------------------------- shapes
def B(x0, x1, y0, y1, z0, z1, col):
    """A box from min/max coordinates (either order)."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return C.block("b", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), col)


def foot(cx, cy, z0, z1, r0, r1, col):
    """A square tapering foot, half width r0 at z0 and r1 at z1."""
    ring = lambda z, r: [Vector((cx + sx * r, cy + sy * r, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm = bmesh.new()
    skin(bm, [ring(z0, r0), ring(z1, r1)])
    return obj("foot", bm, col)


def swing(parts, name, hinge, rot):
    """Joins parts built in their closed place and turns them (Euler degrees) about the point `hinge`."""
    h = Vector(hinge)
    for p in parts:
        p.data.transform(Matrix.Translation(-h))
    return group(parts, name, pos=h, rot=rot)


def shift(parts, dy):
    """Moves parts along y (a drawer pulled out) and hands them back."""
    for p in parts:
        p.data.transform(Matrix.Translation((0, dy, 0)))
    return parts


def paint_in(ob, cav, col, k=.5):
    """Faces looking towards the cavity centre `cav` take the palette cell `col` (the inside of a shell)."""
    cav = Vector(cav)
    paint(ob, lambda f: col if (cav - f.center).dot(f.normal) > k * (cav - f.center).length else None)
    return ob


def louvers(x0, x1, z0, z1, y, n, col, back):
    """Pressed vent slats on a door whose outer face is at y: a dark backing and n tilted slats (poke out on both sides)."""
    parts = [B(x0, x1, y - .003, y + .002, z0, z1, back)]
    pitch = (z1 - z0) / n
    for k in range(n):
        parts.append(solid("slat", ((x0 + x1) / 2, y - .004, z0 + pitch * (k + .5)), (x1 - x0 - .02, .042, pitch * .5), col, rot=(-32, 0, 0)))
    return parts


def padlock(x, y, z):
    """A brass padlock hanging from a hasp (z = the top of its body)."""
    return [B(x - .024, x + .024, y - .012, y + .012, z - .05, z, C.BRASS_L),
            tube_path("shackle", [(x - .014, y, z - .004), (x - .014, y, z + .02), (x, y, z + .03), (x + .014, y, z + .02), (x + .014, y, z - .004)], .005, C.STEEL_L, 4)]


def cup(hx, hy, zb, zr, ch, t, fl, col):
    """A hollow rounded-box shell, closed at zb and open at zr (works either way up): outer wall, rim, inner wall, floor."""
    zf = zb + (fl if zr > zb else -fl)
    return ring_loft("cup", [rr_ring(hx, hy, zb, ch), rr_ring(hx, hy, zr, ch), rr_ring(hx - t, hy - t, zr, ch * .6),
                             rr_ring(hx - t, hy - t, zf, ch * .6)], col)


def ground(ob):
    """Lowest point on z = 0; x and y are left as built (the closed body stays centred in every state)."""
    lo = min(v.co.z for v in ob.data.vertices)
    ob.data.transform(Matrix.Translation((0, 0, -lo)))
    ob.data.update()
