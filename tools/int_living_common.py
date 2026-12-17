"""Shared helpers of the interior-living props (barracks fittings and home furniture): box / cylinder shorthands, hinged doors,
hollow carcases, the tex_il_* skins (low contrast, with normal maps) and the glazed-tile skin of the tiled stove.

Imported by build_props_int_living.py and build_props_int_living_home.py. Metres, Z up, +Y front.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
from build_ak import ROOT, obj, skin  # noqa: E402
from build_props_road import lathe, solid, tube_path  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")
BRASS = (0, 3)
GLASS = (14, 0)
GLASS_L = (14, 2)

# ---------------------------------------------------------------- skins (name prefix tex_il_)
_wood = lambda base, hi, lo: (base, ((hi, 0.30, 2, 60, 0.30), (lo, 0.22, 3, 46, -0.45), (tuple(int(c * .8) for c in lo), 0.04, 6, 20, -0.40)))
T.SKINS["tex_il_wood_dark"] = _wood((128, 90, 58), (140, 100, 66), (106, 74, 48))
T.SKINS["tex_il_wood_mid"] = _wood((152, 108, 68), (166, 122, 80), (126, 88, 56))
T.SKINS["tex_il_wood_light"] = _wood((178, 138, 94), (192, 152, 108), (150, 114, 76))
T.SKINS["tex_il_wood_grey"] = _wood((150, 138, 114), (164, 152, 126), (116, 104, 82))
T.SKINS["tex_il_bedframe"] = ((102, 110, 96), (
    ((114, 122, 108), 0.30, 3, 3, 0.20), ((84, 92, 80), 0.20, 4, 4, -0.20), ((140, 96, 66), 0.05, 5, 8, -0.50)))
T.SKINS["tex_il_zinc"] = ((158, 164, 162), (
    ((176, 182, 180), 0.30, 3, 3, 0.20), ((132, 138, 136), 0.20, 4, 6, -0.20), ((140, 100, 72), 0.06, 5, 8, -0.50)))
T.SKINS["tex_il_pipe"] = ((118, 124, 122), (
    ((130, 136, 134), 0.30, 3, 3, 0.20), ((96, 102, 100), 0.20, 4, 6, -0.20), ((130, 92, 66), 0.05, 5, 8, -0.50)))
T.SKINS["tex_il_cast"] = ((64, 60, 58), (
    ((76, 72, 70), 0.30, 3, 3, 0.20), ((48, 44, 42), 0.20, 4, 4, -0.20), ((120, 80, 58), 0.08, 5, 5, -0.50)))
T.SKINS["tex_il_ticking"] = ((206, 202, 190), (
    ((150, 162, 176), 0.35, 2, 40, 0.0), ((228, 224, 212), 0.30, 3, 22, 0.20), ((176, 150, 112), 0.05, 4, 4, -0.20)))
T.SKINS["tex_il_mattress"] = ((210, 198, 170), (
    ((230, 218, 190), 0.30, 4, 4, 0.25), ((176, 150, 112), 0.12, 3, 3, -0.40), ((150, 120, 84), 0.03, 4, 4, -0.40)))
T.SKINS["tex_il_blanket"] = ((122, 118, 100), (
    ((138, 134, 114), 0.30, 20, 20, 0.20), ((98, 94, 80), 0.20, 24, 24, -0.20)))
T.SKINS["tex_il_canvas"] = ((144, 142, 98), (
    ((158, 156, 110), 0.30, 26, 26, 0.15), ((120, 118, 80), 0.25, 34, 34, -0.15), ((100, 92, 60), 0.05, 4, 4, -0.20)))
T.SKINS["tex_il_cork"] = ((172, 130, 84), (
    ((190, 146, 96), 0.30, 40, 40, 0.30), ((138, 100, 62), 0.30, 36, 36, -0.35)))
T.SKINS["tex_il_paper"] = ((222, 216, 196), (
    ((236, 230, 212), 0.30, 4, 4, 0.20), ((190, 180, 150), 0.10, 5, 8, -0.30)))
T.SKINS["tex_il_enamel"] = ((226, 224, 214), (
    ((240, 238, 230), 0.30, 3, 3, 0.20), ((200, 170, 140), 0.02, 5, 5, -0.30), ((208, 206, 196), 0.12, 4, 4, -0.15)))
T.SKINS["tex_il_paint"] = ((214, 204, 176), (
    ((230, 222, 198), 0.30, 3, 3, 0.25), ((180, 150, 112), 0.06, 4, 10, -0.40), ((196, 188, 162), 0.14, 4, 4, -0.15)))


def tiles(rng):
    """Glazed tiles on a 16 px grid (0.125 m when a 2 m span fills the texture): a few colour shades with a lighter middle, thin
    pale joints, patches where tiles fell off (plaster showing) and crack lines. Returns (rgb, height)."""
    s, cell = T.SIZE, 16
    rgb, h = np.zeros((s, s, 3)), np.zeros((s, s))
    shade = np.array([(168, 168, 96), (160, 162, 90), (176, 174, 104), (164, 168, 84)])
    for r in range(s // cell):
        for c in range(s // cell):
            y0, x0 = r * cell, c * cell
            col = shade[rng.integers(0, len(shade))] * rng.uniform(.94, 1.05)
            rgb[y0:y0 + cell, x0:x0 + cell] = col
            rgb[y0 + 3:y0 + cell - 3, x0 + 3:x0 + cell - 3] = col * 1.05
            h[y0 + 1:y0 + cell, x0 + 1:x0 + cell] = 1.0
    rgb[h == 0] = (126, 124, 84)
    for r, c, wc, hc in ((4, 9, 2, 2), (8, 3, 1, 2), (7, 6, 1, 1), (12, 12, 2, 2)):
        y0, x0 = r * cell, c * cell
        rgb[y0 + 1:y0 + hc * cell, x0 + 1:x0 + wc * cell] = (186, 176, 150)
        h[y0 + 1:y0 + hc * cell, x0 + 1:x0 + wc * cell] = .15
    for _ in range(9):
        x, y, a = rng.random() * s, rng.random() * s, rng.uniform(0, 6.28)
        for _ in range(rng.integers(30, 60)):
            a += rng.normal(0, .35)
            x, y = x + math.cos(a), y + math.sin(a)
            xi, yi = int(x) % s, int(y) % s
            rgb[yi:yi + 2, xi:xi + 1] = (58, 54, 36)
            h[yi:yi + 2, xi:xi + 1] -= .7
    return rgb, h * 1.2


_orig_skin = T.skin


def _il_skin(name, folder):
    """T.skin plus the tile skin drawn by tiles()."""
    if name != "tex_il_tile":
        return _orig_skin(name, folder)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(sum(map(ord, name)))
    rgb, height = tiles(rng)
    grain = T.noise(rng, T.SIZE // 3, T.SIZE // 3) - 0.5
    rgb = rgb + grain[..., None] * 10
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * T.RELIEF for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.55
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = T.image(name, rgb / 255, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = T.image(name + "_normal", normal * 0.5 + 0.5, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m


T.skin = _il_skin


def reuv(ob, fns):
    """After T.apply: faces of the textured material fns[name] get planar UVs fn(point, face normal)."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        fn = fns.get(mesh.materials[f.material_index].name)
        if fn:
            for i in f.loop_indices:
                uv[i].uv = fn(mesh.vertices[mesh.loops[i].vertex_index].co, f.normal)


# ---------------------------------------------------------------- shapes

def B(x0, x1, y0, y1, z0, z1, col, bevel=0.0):
    """A box from min/max coordinates (any order)."""
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    return C.block("b", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), col, bevel=bevel)


def D(a, b, r, col, sides=6):
    return C.drum("d", a, b, r, col, sides)


def RB(a, b, w, t, col, up=(0, 0, 1)):
    return C.beam("r", a, b, w, t, col, up=up)


def tri(a, b, c, t, col, n=(0, 1, 0)):
    """A thin triangular prism (a glass shard): corners a, b, c pushed t along n."""
    off = Vector(n).normalized() * t
    bm = bmesh.new()
    skin(bm, [[Vector(a), Vector(b), Vector(c)], [Vector(a) + off, Vector(b) + off, Vector(c) + off]])
    return obj("tri", bm, col)


def group(parts, name, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Joins parts built round a local origin, then turns the lot (Euler degrees) and moves it to pos."""
    ob = C.join_all(name, parts)
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.location = pos
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return ob


def shell(x0, x1, y0, y1, z0, z1, t, col, back=True, top=True, bottom=True):
    """A hollow carcase open at the front (+Y): two sides, back, top, bottom boards of thickness t."""
    p = [B(x0, x0 + t, y0, y1, z0, z1, col), B(x1 - t, x1, y0, y1, z0, z1, col)]
    if back:
        p.append(B(x0 + t, x1 - t, y0, y0 + t, z0, z1, col))
    if top:
        p.append(B(x0 + t, x1 - t, y0 + t, y1, z1 - t, z1, col))
    if bottom:
        p.append(B(x0 + t, x1 - t, y0 + t, y1, z0, z0 + t, col))
    return p


def door(hx, hy, z0, z1, w, t, side, deg, col, panels=((.06, .48), (.54, .94)), knob=.5, inset=.06, kcol=BRASS):
    """A panelled door: hinge edge at (hx, hy) (its back face on y = hy), the leaf reaches side*w along x, swings out (+Y) by deg."""
    h = z1 - z0
    p = [B(0, side * w, 0, t, 0, h, col)]
    for a, b in panels:
        p.append(B(side * inset, side * (w - inset), t, t + .008, a * h, b * h, col))
    if knob is not None:
        kx = side * (w - .07)
        p.append(D((kx, t, h * knob), (kx, t + .035, h * knob), .016, kcol, 5))
    return group(p, "door", pos=(hx, hy, z0), rot=(0, 0, side * deg))


def glass_door(hx, hy, z0, z1, w, t, side, deg, col, bad=None, cols=2, rows=3, fs=.045, ms=.016):
    """A glazed door: frame, one vertical and rows-1 horizontal muntins, a pane in every cell. bad = {(col, row): "broken" | "missing"}
    (row 0 is the top): a broken pane keeps two jagged shards in its corners, a missing one is an empty hole."""
    bad = bad or {}
    h = z1 - z0
    p = [B(0, side * fs, 0, t, 0, h, col), B(side * (w - fs), side * w, 0, t, 0, h, col),
         B(side * fs, side * (w - fs), 0, t, 0, fs, col), B(side * fs, side * (w - fs), 0, t, h - fs, h, col)]
    iw, ih = w - 2 * fs, h - 2 * fs
    cw, ch = (iw - (cols - 1) * ms) / cols, (ih - (rows - 1) * ms) / rows
    for k in range(1, cols):
        x = fs + k * cw + (k - .5) * ms
        p.append(B(side * (x - ms / 2), side * (x + ms / 2), 0, t * .7, fs, h - fs, col))
    for k in range(1, rows):
        z = fs + k * ch + (k - .5) * ms
        p.append(B(side * fs, side * (w - fs), 0, t * .7, z - ms / 2, z + ms / 2, col))
    for c in range(cols):
        for r in range(rows):
            xa = fs + c * (cw + ms)
            za = fs + (rows - 1 - r) * (ch + ms)
            kind = bad.get((c, r))
            ya = t * .3
            if kind is None:
                p.append(B(side * xa, side * (xa + cw), ya, ya + .004, za, za + ch, GLASS))
            elif kind == "broken":
                p.append(tri((side * xa, ya, za), (side * (xa + cw * .6), ya, za), (side * xa, ya, za + ch * .55), .004, GLASS))
                p.append(tri((side * (xa + cw), ya, za + ch), (side * (xa + cw * .45), ya, za + ch), (side * (xa + cw), ya, za + ch * .35), .004, GLASS))
    return group(p, "gdoor", pos=(hx, hy, z0), rot=(0, 0, side * deg))
