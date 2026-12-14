"""Small seamless textures for the props (hay, stone, weathered wood), each with a normal map.

Used by build_props_rural.py. Each texture is 256 px for 1 m, drawn with value noise stretched along the grain. A
finished prop keeps its palette material for iron, rope and the rest, and the faces painted in a "skin" palette cell
are switched to the matching textured material (named tex_*, which the glTF export keeps).
"""
import math
import os

import bmesh  # noqa: F401  (kept so the module can be run standalone inside Blender)
import bpy
import numpy as np
from mathutils import Vector

SIZE = 256
TILE = 1.0                       # metres per texture repeat
RELIEF = 3.0
AROUND = {"tex_poster": 0.6}          # skins wrapped round the Z axis, with the radius that sets the tiling                     # how deep the normal map reads

# name: base colour, stains (colour, share of the surface, cells along u, cells along v, height rise)
SKINS = {
    "tex_hay": ((222, 190, 114), (
        ((248, 226, 158), 0.36, 3, 48, 0.30), ((168, 132, 74), 0.16, 4, 30, -0.35), ((186, 158, 104), 0.12, 3, 5, 0.0),
        ((255, 238, 178), 0.08, 6, 60, 0.25))),
    "tex_concrete": ((152, 150, 142), (
        ((124, 122, 114), 0.30, 3, 3, -0.30), ((176, 174, 166), 0.22, 4, 4, 0.20), ((96, 92, 84), 0.07, 2, 14, -0.45),
        ((132, 142, 118), 0.012, 5, 5, 0.0))),
    "tex_pole": ((86, 68, 52), (
        ((62, 48, 36), 0.30, 2, 50, -0.50), ((116, 96, 74), 0.18, 3, 40, 0.30), ((36, 28, 20), 0.05, 5, 30, -0.80),
        ((120, 116, 98), 0.06, 4, 6, 0.0))),
    "tex_paint_green": ((60, 92, 70), (
        ((130, 84, 54), 0.12, 4, 4, -0.50), ((84, 118, 88), 0.30, 3, 3, 0.20), ((48, 66, 52), 0.20, 4, 6, -0.20))),
    "tex_paint_pale": ((172, 196, 172), (
        ((208, 220, 200), 0.28, 3, 3, 0.30), ((146, 136, 112), 0.12, 3, 10, -0.70), ((112, 120, 98), 0.05, 5, 5, -0.30))),
    "tex_wood_grey": ((156, 150, 124), (
        ((170, 162, 134), 0.30, 2, 60, 0.30), ((94, 88, 68), 0.22, 3, 46, -0.45), ((104, 118, 86), 0.08, 3, 5, 0.0),
        ((70, 62, 46), 0.04, 6, 20, -0.70))),
    "tex_paint_yellow": ((214, 172, 56), (
        ((234, 200, 92), 0.30, 3, 3, 0.25), ((178, 120, 54), 0.08, 6, 10, -0.50), ((198, 152, 60), 0.12, 4, 4, -0.20))),
    "tex_paint_cream": ((214, 208, 184), (
        ((230, 226, 206), 0.30, 3, 3, 0.25), ((176, 120, 84), 0.06, 6, 8, -0.50), ((190, 184, 160), 0.14, 4, 4, -0.15))),
    "tex_paint_darkgreen": ((62, 92, 68), (
        ((78, 108, 82), 0.30, 3, 3, 0.20), ((50, 72, 54), 0.20, 4, 4, -0.20), ((126, 84, 56), 0.04, 6, 6, -0.50))),
    "tex_iron_green": ((60, 72, 58), (
        ((140, 86, 50), 0.22, 4, 5, -0.55), ((84, 100, 78), 0.18, 3, 3, 0.2), ((38, 44, 36), 0.14, 3, 4, -0.2))),
    "tex_paint_flaked": ((74, 104, 70), (
        ((160, 150, 122), 0.30, 3, 14, -0.45), ((98, 126, 90), 0.22, 4, 6, 0.20), ((56, 76, 54), 0.12, 4, 8, -0.20),
        ((130, 90, 60), 0.04, 6, 10, -0.50))),
    "tex_rust_red": ((150, 72, 52), (
        ((184, 100, 60), 0.28, 6, 6, 0.2), ((110, 62, 44), 0.20, 6, 10, -0.45), ((200, 180, 150), 0.05, 8, 8, 0.0),
        ((60, 44, 38), 0.05, 8, 8, -0.7))),
    "tex_door_sage": ((178, 202, 176), (
        ((200, 216, 194), 0.28, 5, 5, 0.25), ((158, 148, 120), 0.08, 8, 12, -0.6), ((120, 132, 108), 0.05, 8, 8, -0.3))),
    "tex_door_sage_p": ((116, 146, 120), (
        ((138, 166, 140), 0.30, 5, 5, 0.2), ((92, 84, 64), 0.06, 8, 10, -0.5))),
    "tex_door_cream_p": ((172, 162, 134), (
        ((190, 180, 152), 0.30, 5, 5, 0.2), ((120, 90, 62), 0.06, 8, 10, -0.5))),
    "tex_wood_warm": ((152, 106, 66), (
        ((174, 128, 84), 0.30, 2, 50, 0.30), ((108, 72, 44), 0.22, 3, 40, -0.45), ((84, 56, 36), 0.05, 6, 20, -0.70))),
    "tex_plaster": ((218, 210, 190), (
        ((232, 226, 208), 0.30, 3, 3, 0.25), ((176, 164, 140), 0.12, 4, 6, -0.4), ((140, 128, 108), 0.03, 6, 6, -0.6))),
    "tex_brick": ((150, 80, 58), ()),          # drawn by bricks(): courses of bricks with pale mortar
    "tex_wallpaper": ((206, 196, 134), ()),    # drawn by wallpaper(): an olive diamond lattice on cream
    "tex_poster": ((196, 186, 160), ()),       # drawn by posters(): torn paper patches in muted colours
    "tex_stone": ((138, 132, 120), ()),        # drawn by stones(): rounded stones with dark gaps and moss
    "tex_wood": ((120, 96, 68), (
        ((150, 124, 90), 0.30, 2, 60, 0.30), ((76, 60, 44), 0.24, 3, 46, -0.45), ((142, 134, 118), 0.16, 3, 9, 0.10),
        ((54, 42, 32), 0.05, 6, 20, -0.70), ((98, 112, 72), 0.05, 3, 5, 0.0))),
}


def stones(rng, cells=64, aspect=1.7):
    """Rounded stones separated by dark gaps (a voronoi pattern, wider than tall), some mossy. Returns (rgb, height)."""
    pts = rng.random((cells, 2))
    tint = np.array([(172, 164, 150), (188, 178, 160), (156, 152, 144), (182, 168, 148), (164, 168, 156), (196, 188, 172)])
    cell_col = tint[rng.integers(0, len(tint), cells)] + rng.normal(0, 7, (cells, 1))
    gx, gy = np.meshgrid(np.arange(SIZE) / SIZE, np.arange(SIZE) / SIZE)
    d1 = np.full((SIZE, SIZE), 9.0)
    d2 = np.full((SIZE, SIZE), 9.0)
    idx = np.zeros((SIZE, SIZE), int)
    for k, (px, py) in enumerate(pts):
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                d = np.hypot(gx - (px + ox), (gy - (py + oy)) * aspect)
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                idx = np.where(closer, k, idx)
                d1 = np.where(closer, d, d1)
    edge = d2 - d1
    rgb = cell_col[idx]
    rgb = rgb * (1.08 - 0.3 * np.clip(d1 * 6, 0, 1))[..., None]                     # domed: brighter in the middle
    gap = np.clip(1 - edge / 0.028, 0, 1)
    rgb = rgb * (1 - gap[..., None] * 0.55) + np.array((84, 80, 72)) * gap[..., None] * 0.55
    moss = np.clip((noise(rng, 5, 5) + 0.5 * noise(rng, 12, 12) - 0.95) / 0.12, 0, 1) * (0.35 + 0.65 * gap)
    rgb = rgb * (1 - moss[..., None] * 0.75) + np.array((106, 124, 74)) * moss[..., None] * 0.75
    height = np.clip(edge / 0.03, 0, 1) * 0.9 + (noise(rng, 9, 9) - 0.5) * 0.25 - gap * 0.3
    return rgb, height * 2.0


def bricks(rng):
    """Courses of bricks, 4 to the metre across and 16 courses to the metre, with pale mortar lines recessed. Returns (rgb, height)."""
    rgb = np.ones((SIZE, SIZE, 3)) * np.array((196, 186, 166))
    height = np.zeros((SIZE, SIZE))
    tint = np.array([(156, 78, 56), (170, 92, 62), (138, 68, 50), (178, 108, 74), (126, 70, 56), (148, 84, 60)])
    bw, bh = 64, 16
    for row in range(SIZE // bh):
        off = bw // 2 if row % 2 else 0
        for k in range(-1, SIZE // bw + 1):
            x0, y0 = k * bw + off, row * bh
            col = tint[rng.integers(0, len(tint))] * rng.uniform(.9, 1.08)
            xs = np.arange(x0 + 2, x0 + bw - 1) % SIZE
            ys = np.arange(y0 + 2, y0 + bh - 1)
            rgb[np.ix_(ys, xs)] = col
            height[np.ix_(ys, xs)] = 1.0
    return rgb, height * 1.2


def wallpaper(rng):
    """An olive diamond lattice with ochre rings on cream (period 64 px). Returns (rgb, height)."""
    gx, gy = np.meshgrid(np.arange(SIZE), np.arange(SIZE))
    d = np.abs(gx % 64 - 32) + np.abs(gy % 64 - 32)
    rgb = np.ones((SIZE, SIZE, 3)) * np.array((214, 204, 148))
    rgb[d < 20] = (128, 138, 84)
    rgb[(d >= 26) & (d < 30)] = (196, 150, 74)
    return rgb, np.zeros((SIZE, SIZE))


def posters(rng, count=24):
    """A wall of pasted, faded, torn posters: coloured rectangles with dark text bars on aged paper. Returns (rgb, height)."""
    rgb = np.ones((SIZE, SIZE, 3)) * np.array((200, 190, 164))
    height = np.zeros((SIZE, SIZE))
    paints = np.array([(200, 168, 96), (110, 136, 160), (166, 96, 84), (122, 146, 110), (214, 206, 182), (150, 126, 142), (206, 192, 150)])
    for _ in range(count):
        w, h = rng.integers(40, 110), rng.integers(60, 150)
        x0, y0 = rng.integers(0, SIZE - w), rng.integers(0, SIZE - h)
        col = paints[rng.integers(0, len(paints))] * rng.uniform(.85, 1.0)
        rgb[y0:y0 + h, x0:x0 + w] = col
        height[y0:y0 + h, x0:x0 + w] += .6
        rgb[y0:y0 + max(6, h // 5), x0:x0 + w] = col * .75                          # the banner of the poster
        for k in range(3, h // 8):                                                    # text bars
            bw = int(w * rng.uniform(.4, .85))
            ys = y0 + k * 8 + 6
            if ys + 3 < y0 + h:
                rgb[ys:ys + 3, x0 + 5:x0 + 5 + bw] = col * .55
        edge = rng.integers(2, 7)                                                     # a torn, curled corner
        rgb[y0:y0 + edge * 2, x0 + w - edge * 3:x0 + w] = (214, 206, 180)
        height[y0:y0 + h, x0] -= .8
    return rgb, height * 1.5


def straw(rng, rgb, height, strokes=1500):
    """Short straw strokes, mostly along u but wandering, wrapped round the tile (changes rgb and height in place)."""
    light, dark = np.array((252, 232, 164)), np.array((150, 112, 58))
    for _ in range(strokes):
        x0, y0 = rng.random(2) * SIZE
        a = rng.normal(0, 0.55)
        ln = rng.integers(14, 46)
        t = np.arange(ln)
        xs = ((x0 + np.cos(a) * t).astype(int)) % SIZE
        ys = ((y0 + np.sin(a) * t).astype(int)) % SIZE
        is_light = rng.random() < 0.62
        tone, rise = (light, 0.5) if is_light else (dark, -0.55)
        rgb[ys, xs] = rgb[ys, xs] * 0.4 + tone * 0.6
        height[ys, xs] += rise


def noise(rng, cu, cv, n=SIZE):
    """Seamless value noise, 0..1, n x n, with cu cells along u (columns) and cv along v (rows)."""
    grid = rng.random((cv, cu))
    ui, vi = np.arange(n) * cu / n, np.arange(n) * cv / n
    iu, iv = ui.astype(int), vi.astype(int)
    fu, fv = ui - iu, vi - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    iu1, iv1 = (iu + 1) % cu, (iv + 1) % cv
    a = grid[iv][:, iu] * (1 - fu) + grid[iv][:, iu1] * fu
    b = grid[iv1][:, iu] * (1 - fu) + grid[iv1][:, iu1] * fu
    return a * (1 - fv)[:, None] + b * fv[:, None]


def image(name, pixels, folder, data=False):
    rgba = np.ones((SIZE, SIZE, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1) if pixels.ndim == 3 else np.clip(pixels, 0, 1)[..., None]
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    img.use_fake_user = True
    return img


def skin(name, folder):
    """The textured material `name` (colour + normal map)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(sum(map(ord, name)))
    base, stains = SKINS[name]
    rgb = np.ones((SIZE, SIZE, 3)) * base
    height = np.zeros((SIZE, SIZE))
    if name == "tex_stone":
        rgb, height = stones(rng)
    if name == "tex_poster":
        rgb, height = posters(rng)
    if name == "tex_brick":
        rgb, height = bricks(rng)
    if name == "tex_wallpaper":
        rgb, height = wallpaper(rng)
    for colour, share, cu, cv, rise in stains:
        n = sum(w * noise(rng, cu * k, cv * k) for k, w in ((1, 1.0), (2, 0.5), (4, 0.22)))
        past = n - np.quantile(n, 1 - share)
        a = np.clip(past / 0.14 + 0.5, 0, 1)[..., None] * 0.9
        rgb = rgb * (1 - a) + np.array(colour) * a
        height += rise * np.clip(past / 0.05 + 0.5, 0, 1)
    if name == "tex_hay":
        straw(rng, rgb, height)
    grain = noise(rng, SIZE // 3, SIZE // 3) - 0.5
    rgb += grain[..., None] * 16
    height += grain * 0.2
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * RELIEF for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]

    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image(name, rgb / 255, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = image(name + "_normal", normal * 0.5 + 0.5, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m


def apply(ob, skin_of, folder):
    """Switches every face painted in a palette cell of `skin_of` ({(col, row): skin name}) to that textured material.
    UVs run along each face's longest edge, so grain and straw follow the length of a plank or a bale."""
    mesh = ob.data
    uv = mesh.uv_layers["UVMap"].data
    slot = {}
    for name in dict.fromkeys(skin_of.values()):
        slot[name] = len(mesh.materials)
        mesh.materials.append(skin(name, folder))
    for f in mesh.polygons:
        u, v = uv[f.loop_start].uv
        cell = (int(u * 16), int((1 - v) * 16))
        name = skin_of.get(cell)
        if not name:
            continue
        pts = [mesh.vertices[mesh.loops[i].vertex_index].co for i in f.loop_indices]
        edges = [(pts[(k + 1) % len(pts)] - pts[k]) for k in range(len(pts))]
        e1 = max(edges, key=lambda e: e.length).normalized()
        e2 = f.normal.cross(e1).normalized()
        shift = (cell[0] * 0.37 + cell[1] * 0.61) % 1.0
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            if name in AROUND:                       # wrapped round a vertical column: u along the circumference
                ang = (math.atan2(p.y, p.x) + math.pi / 2) % (2 * math.pi)      # the seam sits at -Y (behind the door)
                uv[i].uv = (ang * AROUND[name] / TILE, p.z / TILE)
            else:
                uv[i].uv = (p.dot(e1) / TILE + shift, p.dot(e2) / TILE + shift * 0.7)
        f.material_index = slot[name]
