"""Procedural weathered skins (tex_ky_*) for the yard kit buildings: motor pool and rail station.

Each skin is a colour map plus a normal map. `ensure(names, folder)` creates the materials in bpy.data BEFORE T.apply runs, so
prop_textures.apply picks them up by name instead of looking in its own SKINS dict. Sizes and tile lengths differ per skin
(TILE_M, metres per texture repeat), `reuv` maps the faces of each skin with a rule from MAPS.
"""
import math
import os

import bpy
import numpy as np

import prop_textures as T

TILE_M = {}          # skin name -> metres per repeat
_CACHE = {}


def stained(rng, n, base, stains, edge=0.14, alpha=0.9):
    """Base colour with soft noise stains: (colour, share of the surface, cells u, cells v, height rise). Returns (rgb, height)."""
    rgb = np.ones((n, n, 3)) * np.array(base, float)
    h = np.zeros((n, n))
    for colour, share, cu, cv, rise in stains:
        nz = sum(w * T.noise(rng, cu * k, cv * k, n) for k, w in ((1, 1.0), (2, 0.5), (4, 0.22)))
        past = nz - np.quantile(nz, 1 - share)
        a = np.clip(past / edge + 0.5, 0, 1)[..., None] * alpha
        rgb = rgb * (1 - a) + np.array(colour) * a
        h += rise * np.clip(past / 0.05 + 0.5, 0, 1)
    return rgb, h


def ribs(n, rgb, h, per_tile, amp=0.8, shade=0.10):
    """Corrugation: sine ribs across u (columns), running along v."""
    u = np.arange(n) / n
    s = np.sin(2 * np.pi * per_tile * u)[None, :]
    return rgb * (1 + shade * s)[..., None], h + amp * s


def corrugated(rng, base, stains, per_tile=26, n=512, amp=0.8):
    rgb, h = stained(rng, n, base, stains, 0.24, 0.75)
    rgb, h = ribs(n, rgb, h, per_tile, amp)
    return rgb, h


def blocks(rng, n=512, courses=10, per_row=4):
    """Concrete blocks, per_row across and `courses` high per tile, mortar grooves."""
    rgb = np.ones((n, n, 3)) * np.array((150, 148, 140))
    h = np.zeros((n, n))
    tint = np.array([(172, 169, 159), (167, 164, 155), (175, 172, 162), (164, 161, 153), (170, 167, 156)])
    bw = n / per_row
    for r in range(courses):
        y0, y1 = int(r * n / courses) + 2, int((r + 1) * n / courses) - 1
        off = bw / 2 if r % 2 else 0
        for k in range(-1, per_row + 1):
            x0, x1 = int(k * bw + off) + 2, int((k + 1) * bw + off) - 1
            col = tint[rng.integers(0, len(tint))] * rng.uniform(0.97, 1.03)
            xs = np.arange(x0, x1) % n
            ys = np.arange(y0, y1)
            rgb[np.ix_(ys, xs)] = col
            h[np.ix_(ys, xs)] = 1.0
    return rgb, h * 1.3


def slate(rng, n=512, courses=20, per_row=12):
    """Dark slate roof tiles, staggered, calm (moss and missing tiles are decals). v up the roof."""
    rgb = np.ones((n, n, 3)) * np.array((58, 46, 38))             # the battens showing through
    h = np.zeros((n, n))
    tint = np.array([(122, 124, 128), (130, 132, 136), (114, 116, 120), (125, 125, 122), (133, 135, 137), (118, 121, 125)])
    tw = n / per_row
    for r in range(courses):
        y0, y1 = int(r * n / courses), int((r + 1) * n / courses)
        off = tw / 2 if r % 2 else 0
        for k in range(-1, per_row + 1):
            x0, x1 = int(k * tw + off) + 1, int((k + 1) * tw + off) - 1
            col = tint[rng.integers(0, len(tint))] * rng.uniform(0.92, 1.06)
            xs = np.arange(x0, x1) % n
            ys = np.arange(y0, y1)
            grad = np.linspace(0.78, 1.06, len(ys))[:, None, None]    # lower edge lit, upper edge in the shadow of the course above
            rgb[np.ix_(ys, xs)] = col[None, None, :] * grad
            h[np.ix_(ys, xs)] = np.linspace(0.2, 1.0, len(ys))[:, None]
    return rgb, h * 1.1


def glaze(rng, n=256):
    """Dirty glass panels between metal bars (bars every 0.5 m across u, one cross bar per tile)."""
    rgb, h = stained(rng, n, (176, 196, 186), (
        ((188, 204, 195), 0.30, 3, 3, 0.1), ((160, 176, 167), 0.20, 3, 3, -0.1)), 0.2, 0.7)
    u = np.arange(n)
    bar = ((u % (n // 2)) < 4)[None, :] | ((np.arange(n)[:, None] % n) < 4)
    rgb[bar] = (74, 80, 76)
    h[bar] += 1.0
    return rgb, h


# name: (builder(rng) -> (rgb, height), pixels, metres per tile, normal relief, roughness)
def _plain(base, stains, n=256, edge=0.14, alpha=0.9):
    def f(rng):
        rgb, h = stained(rng, n, base, stains, edge, alpha)
        return rgb, h
    return f


BUILD = {
    # ---- motor pool
    "tex_ky_roof": (lambda r: corrugated(r, (172, 178, 173), (
        ((184, 189, 184), 0.28, 3, 3, 0.1), ((158, 165, 160), 0.24, 3, 4, -0.1))), 512, 2.0, 3.0),
    "tex_ky_roof_rust": (lambda r: corrugated(r, (148, 88, 58), (
        ((176, 112, 72), 0.30, 3, 3, 0.2), ((108, 64, 46), 0.26, 4, 6, -0.4), ((150, 156, 150), 0.08, 5, 5, 0.0),
        ((70, 48, 40), 0.05, 6, 6, -0.6))), 512, 2.0, 3.0),
    "tex_ky_wall": (lambda r: corrugated(r, (150, 158, 154), (
        ((158, 165, 161), 0.30, 3, 3, 0.1), ((140, 147, 144), 0.22, 3, 3, -0.1))), 512, 2.0, 3.0),
    "tex_ky_block": (blocks, 512, 2.0, 3.0),
    "tex_ky_steel_red": (_plain((126, 54, 44), (
        ((138, 62, 48), 0.30, 3, 6, 0.1), ((108, 48, 40), 0.22, 3, 5, -0.2))), 256, 1.0, 3.0),
    "tex_ky_floor": (_plain((162, 160, 152), (
        ((154, 152, 144), 0.30, 3, 3, -0.2), ((170, 168, 160), 0.25, 4, 4, 0.15)), 512, 0.32, 0.55), 512, 8.0, 2.0),
    "tex_ky_conc": (_plain((164, 161, 152), (
        ((154, 152, 143), 0.30, 3, 3, -0.15), ((172, 168, 159), 0.22, 3, 3, 0.1))), 256, 1.0, 3.0),
    # ---- rail station
    "tex_ky_brick": (lambda r: _with_stains(r, T.bricks(r), (
        ((134, 80, 62), 0.12, 3, 3, -0.1),)), 256, 1.0, 3.0),
    "tex_ky_plaster": (_plain((232, 224, 200), (
        ((239, 232, 211), 0.30, 3, 3, 0.15), ((221, 212, 188), 0.22, 3, 3, -0.15)), 512), 512, 4.0, 4.0),
    "tex_ky_slate": (slate, 512, 4.0, 3.0),
    "tex_ky_glaze": (glaze, 256, 1.0, 2.0),
    "tex_ky_wood": (_plain((112, 84, 60), (
        ((134, 104, 74), 0.30, 2, 50, 0.3), ((74, 56, 40), 0.24, 3, 40, -0.45), ((140, 130, 112), 0.12, 3, 9, 0.1),
        ((52, 40, 30), 0.05, 6, 20, -0.7))), 256, 1.0, 3.0),
    "tex_ky_wood_dark": (_plain((84, 64, 48), (
        ((100, 78, 58), 0.30, 2, 50, 0.3), ((58, 44, 34), 0.24, 3, 40, -0.45), ((120, 112, 94), 0.08, 3, 9, 0.1),
        ((40, 30, 24), 0.05, 6, 20, -0.7))), 256, 1.0, 3.0),
    "tex_ky_door_grey": (_plain((112, 124, 120), (
        ((130, 140, 134), 0.30, 3, 3, 0.15), ((80, 90, 86), 0.20, 4, 6, -0.2), ((140, 96, 66), 0.06, 6, 6, -0.4))), 256, 1.0, 3.0),
}


def _with_stains(rng, base_pair, stains):
    rgb, h = base_pair
    n = rgb.shape[0]
    for colour, share, cu, cv, rise in stains:
        nz = sum(w * T.noise(rng, cu * k, cv * k, n) for k, w in ((1, 1.0), (2, 0.5), (4, 0.22)))
        past = nz - np.quantile(nz, 1 - share)
        a = np.clip(past / 0.14 + 0.5, 0, 1)[..., None] * 0.7
        rgb = rgb * (1 - a) + np.array(colour) * a
        h = h + rise * np.clip(past / 0.05 + 0.5, 0, 1)
    return rgb, h


def _image(name, pixels, n, folder, data=False):
    rgba = np.ones((n, n, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1) if pixels.ndim == 3 else np.clip(pixels, 0, 1)[..., None]
    img = bpy.data.images.new(name, n, n, alpha=False)
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    img.use_fake_user = True
    return img


def make(name, folder):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    builder, n, tile, relief = BUILD[name]
    TILE_M[name] = tile
    if name not in _CACHE:
        rng = np.random.default_rng(sum(map(ord, name)))
        rgb, h = builder(rng)
        grain = T.noise(rng, n // 3, n // 3, n) - 0.5
        rgb = rgb + grain[..., None] * 14
        h = h + grain * 0.2
        dx, dy = ((np.roll(h, -1, k) - np.roll(h, 1, k)) / 2 * relief for k in (1, 0))
        nm = np.dstack((-dx, -dy, np.ones_like(dx)))
        nm /= np.linalg.norm(nm, axis=2)[..., None]
        _CACHE[name] = (rgb / 255, nm * 0.5 + 0.5)
    rgb, nm = _CACHE[name]
    os.makedirs(folder, exist_ok=True)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(nd for nd in nodes if nd.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = _image(name, rgb, n, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = _image(name + "_normal", nm, n, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m


def ensure(names, folder):
    for nme in dict.fromkeys(names):
        make(nme, folder)


# ---------------------------------------------------------------- UV rules (u, v from the vertex position p and face normal n)

def wall_uv(p, n):
    """Vertical ribs/courses: u runs along the wall, v up; flat faces (top/bottom) use plan coordinates."""
    if abs(n.z) > 0.7:
        return p.x, p.y
    return (p.y if abs(n.x) > abs(n.y) else p.x), p.z


def roof_uv(p, n):
    if abs(n.z) > 0.5:
        return p.x, p.y
    return p.x + p.y, p.z


def hip_uv(p, n):
    """Courses run along the eaves of each hip face; v up the slope."""
    if abs(n.z) > 0.95:
        return p.x, p.y
    return (p.x, p.y) if abs(n.y) >= abs(n.x) else (p.y, p.x)


def plan_uv(p, n):
    ax = max(range(3), key=lambda a: abs(n[a]))
    return (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)


def reuv(ob, rules):
    """After T.apply: {skin name: uv function} rewrites the UVs of the faces of that skin, scaled to the skin's tile length."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    for f in mesh.polygons:
        nm = mesh.materials[f.material_index].name
        fn = rules.get(nm)
        if not fn:
            continue
        k = 1.0 / TILE_M[nm]
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            u, v = fn(p, f.normal)
            uv[i].uv = (u * k, v * k)
