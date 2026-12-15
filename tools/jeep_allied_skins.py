"""Textures for the allied jeep: washed-out olive paint with chips, fade and rust drips, khaki canvas for the seats and
worn steel with rust spots, each with a normal map. Textured materials are named tex_ja_* (the glTF export keeps them).

Every face gets its own planar UV by its dominant normal axis (1 m per repeat, 512 px), so the big flat panels are never
stretched and no box shows a square seam. v starts at the lowest edge of the face, so the grime and rust band of the
tile sits on the lower edge of each panel and the drips run down from above it.
"""
import math
import os

import bpy
import numpy as np

import prop_textures as T
import tyre_tread

N = 512
TILE = 1.0                                       # metres per repeat

# builder material -> skin; anything else (rubber, glass, lenses, wood, dials, engine) keeps the palette
SKIN_OF = {"Paint": "tex_ja_paint", "Fade": "tex_ja_paint", "Rim": "tex_ja_paint", "PaintDark": "tex_ja_paint_dark",
           "Floor": "tex_ja_paint_dark", "Seat": "tex_ja_canvas", "SeatDark": "tex_ja_canvas",
           "Metal": "tex_ja_steel", "Axle": "tex_ja_steel", "Chassis": "tex_ja_steel", "Exhaust": "tex_ja_steel",
           "Can": "tex_ja_steel", "Chrome": "tex_ja_steel", "Hubcap": "tex_ja_steel"}

RUST = (np.array((152, 92, 58)), np.array((116, 70, 46)))


def fbm(rng, cu, cv=None):
    cv = cv or cu
    return sum(w * T.noise(rng, cu * k, cv * k, N) for k, w in ((1, 1.0), (2, 0.5), (4, 0.25))) / 1.75


def soft(x, width=0.12):
    return np.clip(x / width + 0.5, 0, 1)


def top(field, share):
    """Soft mask of the `share` highest part of a noise field."""
    return soft(field - np.quantile(field, 1 - share))


def scratches(rng, count):
    a = np.zeros((N, N))
    for _ in range(count):
        x0, y0 = rng.random(2) * N
        ang, ln = rng.uniform(0, math.pi), rng.integers(16, 70)
        t = np.arange(ln)
        a[(y0 + np.sin(ang) * t).astype(int) % N, (x0 + np.cos(ang) * t).astype(int) % N] = rng.uniform(0.4, 1.0)
    return a


def drips(rng, count):
    """Rust running down from a bolt or a hinge: a blob and a thin streak that fades towards the bottom."""
    a = np.zeros((N, N))
    gy, gx = np.mgrid[0:N, 0:N]
    for _ in range(count):
        u0, v0 = rng.integers(0, N), int(rng.uniform(0.25, 0.95) * N)
        ln, width, drift = int(rng.uniform(0.08, 0.30) * N), rng.integers(2, 5), rng.normal(0, 0.12)
        for k in range(min(ln, v0 + 1)):
            u = int(u0 + drift * k + 1.5 * math.sin(k * 0.17))
            a[v0 - k, [(u + d) % N for d in range(-(width // 2), width // 2 + 1)]] = 0.30 + 0.45 * (1 - k / ln)
        r = rng.integers(3, 7)
        a = np.maximum(a, np.clip(1 - np.hypot((gx - u0 + N / 2) % N - N / 2, gy - v0) / r, 0, 1) * 0.8)
    return a


def paint(rng, base, dark=False):
    rgb = np.ones((N, N, 3)) * base * (1 + (fbm(rng, 3) - 0.5) * 0.22)[..., None]
    for colour, share, cu, a in (((142, 143, 116), 0.26, 3, 0.55), ((78, 78, 60), 0.14, 4, 0.40)):    # chalky fade, dirt
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + (np.array(colour) * (0.6 if dark else 1.0)) * m
    s = scratches(rng, 36)[..., None] * 0.5
    rgb = rgb * (1 - s) + np.array((170, 168, 142)) * s
    gy = (np.arange(N) / N)[:, None] * np.ones((1, N))
    band = np.clip(1 - gy / 0.11, 0, 1)                                  # the lower edge of the panel
    tone = np.clip(fbm(rng, 12, 3), 0, 1)[..., None]
    rust_col = RUST[0] * (1 - tone) + RUST[1] * tone
    rust = np.maximum.reduce([top(fbm(rng, 5), 0.05) * 0.5,           # blotches
                              band * top(fbm(rng, 24, 4), 0.45) * 0.5,   # rust along the lower edge
                              drips(rng, 9) * 0.75])
    chips = np.maximum(top(fbm(rng, 40), 0.012), band * top(fbm(rng, 60, 20), 0.08)) * 0.8
    rgb = rgb * (1 - chips[..., None] * 0.8) + np.array((112, 100, 88)) * chips[..., None] * 0.8     # bare metal under the paint
    rgb = rgb * (1 - rust[..., None]) + rust_col * rust[..., None]
    grain = T.noise(rng, N // 3, N // 3, N) - 0.5
    rgb += grain[..., None] * 12
    height = grain * 0.2 - chips * 0.5 + rust * 0.25 - s[..., 0] * 0.3
    print("RUST share", round(float((rust > 0.3).mean()), 3), "chips", round(float((chips > 0.3).mean()), 3))
    return rgb, height


def canvas(rng):
    gy, gx = np.mgrid[0:N, 0:N]
    weave = (((gx // 2) + (gy // 2)) % 2) * 2.0 - 1.0
    rgb = np.ones((N, N, 3)) * np.array((176, 164, 124)) * (1 + (fbm(rng, 3) - 0.5) * 0.12)[..., None]
    for colour, share, cu, a in (((168, 158, 122), 0.25, 3, 0.35), ((118, 108, 80), 0.12, 4, 0.35)):
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + np.array(colour) * m
    rgb += weave[..., None] * 6 + (T.noise(rng, N // 2, N // 2, N) - 0.5)[..., None] * 14
    return rgb, weave * 0.25 + (fbm(rng, 6) - 0.5) * 0.5


def steel(rng):
    gy = (np.arange(N) / N)[:, None] * np.ones((1, N))
    rgb = np.ones((N, N, 3)) * np.array((100, 94, 84)) * (1 + (T.noise(rng, 6, 160, N) - 0.5) * 0.2)[..., None]
    for colour, share, cu, a in (((128, 122, 110), 0.12, 6, 0.5), ((66, 62, 56), 0.14, 4, 0.5)):
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + np.array(colour) * m
    tone = np.clip(fbm(rng, 10), 0, 1)[..., None]
    rust_col = RUST[0] * (1 - tone) + RUST[1] * tone
    rust = np.maximum.reduce([top(fbm(rng, 9), 0.06) * 0.7, top(fbm(rng, 100), 0.02) * 0.7,
                              np.clip(1 - gy / 0.1, 0, 1) * top(fbm(rng, 20, 4), 0.2) * 0.6, drips(rng, 4) * 0.55])
    rgb = rgb * (1 - rust[..., None]) + rust_col * rust[..., None]
    grain = T.noise(rng, N // 2, N // 2, N) - 0.5
    rgb += grain[..., None] * 12
    return rgb, grain * 0.3 + rust * 0.3


def image(name, pixels, folder, data=False):
    rgba = np.ones((N, N, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1)
    img = bpy.data.images.new(name, N, N, alpha=False)
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    img.use_fake_user = True
    return img


def material(name, folder):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    rng = np.random.default_rng(sum(map(ord, name)))
    if name == "tex_ja_paint":
        rgb, height = paint(rng, np.array((114, 114, 86)))
    elif name == "tex_ja_paint_dark":
        rgb, height = paint(rng, np.array((74, 76, 58)), dark=True)
    elif name == "tex_ja_canvas":
        rgb, height = canvas(rng)
    else:
        rgb, height = steel(rng)
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * 3.0 for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(x for x in nodes if x.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.8 if "steel" in name else 0.9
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


def dusty_tyre(folder):
    """tex_tyre from tyre_tread, a touch greyer and dustier (the shared one is nearly black)."""
    mat = tyre_tread.material(folder)
    img = mat.node_tree.nodes.active.image
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    rgba = px.reshape(-1, 4)
    rgba[:, :3] = rgba[:, :3] * 1.35 + 0.35 * (np.array((0.50, 0.47, 0.42)) - rgba[:, :3]) * 0.4 + 0.015
    img.pixels.foreach_set(rgba.ravel())
    img.save()
    img.pack()


def apply(pieces, folder):
    """Switches the faces of the listed objects that use a builder material of SKIN_OF to the textured skins."""
    bpy.context.view_layer.update()
    for ob in pieces:
        mesh = ob.data
        names = [m.name.split(".")[0] for m in mesh.materials]
        uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        slot = {}
        M = ob.matrix_world
        R = M.to_3x3()
        for f in mesh.polygons:
            skin = SKIN_OF.get(names[f.material_index])
            if not skin:
                continue
            if skin not in slot:
                slot[skin] = len(mesh.materials)
                mesh.materials.append(material(skin, folder))
            n = R @ f.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            keep = (1, 2) if ax == 0 else (0, 2) if ax == 1 else (0, 1)
            pts = [M @ mesh.vertices[mesh.loops[i].vertex_index].co for i in f.loop_indices]
            c = sum(pts, pts[0] * 0) / len(pts)
            shift = ((c.x * 12.9898 + c.y * 78.233 + c.z * 37.719) * 43.758) % 1.0       # no two panels repeat alike
            v0 = min(p[keep[1]] for p in pts)
            for i, p in zip(f.loop_indices, pts):
                uv.data[i].uv = (p[keep[0]] / TILE + shift, (p[keep[1]] - v0) / TILE)
            f.material_index = slot[skin]
