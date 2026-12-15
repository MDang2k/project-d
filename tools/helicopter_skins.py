"""Textures of the allied helicopter (names tex_hl_*, each with a normal map; the glTF export keeps them): dusty chalky olive
paint, worn steel, canvas, and for the wreck the blotched olive-and-brown paint, soot, rust and rotted canvas.

Every face gets its own planar UV by its dominant normal axis (1 m per repeat, 512 px), like the jeeps (jeep_allied_skins.py,
whose noise helpers are reused): big flat panels are never stretched, and the grime and rust band of the tile sits on the
lower edge of each panel so the drips run down from above it.
"""
import math

import bpy
import numpy as np

import jeep_allied_skins as J
import prop_textures as T

N, TILE = J.N, 1.0
fbm, top, soft, scratches, drips = J.fbm, J.top, J.soft, J.scratches, J.drips

# builder material -> skin; anything else (rubber, glass, lenses, dials, grass) keeps the palette
SKIN_OF = {"Paint": "tex_hl_paint", "Fade": "tex_hl_paint", "PaintDark": "tex_hl_paint_dark", "Floor": "tex_hl_paint_dark",
           "Seat": "tex_hl_canvas", "SeatDark": "tex_hl_canvas", "Metal": "tex_hl_steel", "Chassis": "tex_hl_steel",
           "Engine": "tex_hl_steel"}
SKIN_OF_WRECK = {"Paint": "tex_hl_wreck_camo", "Fade": "tex_hl_wreck_camo", "PaintDark": "tex_hl_wreck_dark",
                 "Floor": "tex_hl_wreck_dark", "Seat": "tex_hl_wreck_canvas", "SeatDark": "tex_hl_wreck_canvas",
                 "Metal": "tex_hl_wreck_rust", "Chassis": "tex_hl_wreck_rust", "Engine": "tex_hl_wreck_rust",
                 "Soot": "tex_hl_wreck_soot", "Rust": "tex_hl_wreck_rust"}

RUST = (np.array((152, 92, 58)), np.array((116, 70, 46)))


def paint(rng, base, dark=False, blotches=(), rust_k=1.0, soot=0.0):
    """Chalky weathered paint. blotches: extra camouflage patches (colour, share, cells, alpha); soot: share of black scorch."""
    rgb = np.ones((N, N, 3)) * base * (1 + (fbm(rng, 3) - 0.5) * 0.22)[..., None]
    for colour, share, cu, a in (((142, 143, 116), 0.26, 3, 0.55), ((78, 78, 60), 0.14, 4, 0.40)) + tuple(blotches):
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + (np.array(colour) * (0.6 if dark else 1.0)) * m
    s = scratches(rng, 36)[..., None] * 0.5
    rgb = rgb * (1 - s) + np.array((170, 168, 142)) * s
    gy = (np.arange(N) / N)[:, None] * np.ones((1, N))
    band = np.clip(1 - gy / 0.11, 0, 1)
    tone = np.clip(fbm(rng, 12, 3), 0, 1)[..., None]
    rust_col = RUST[0] * (1 - tone) + RUST[1] * tone
    rust = np.maximum.reduce([top(fbm(rng, 5), 0.05 * rust_k) * 0.5, band * top(fbm(rng, 24, 4), 0.45) * 0.5 * rust_k,
                              drips(rng, int(9 * rust_k)) * 0.75])
    chips = np.maximum(top(fbm(rng, 40), 0.012), band * top(fbm(rng, 60, 20), 0.08)) * 0.8
    rgb = rgb * (1 - chips[..., None] * 0.8) + np.array((112, 100, 88)) * chips[..., None] * 0.8
    rgb = rgb * (1 - rust[..., None]) + rust_col * rust[..., None]
    sootm = np.zeros((N, N))
    if soot:
        sootm = top(fbm(rng, 4), soot) * 0.85
        rgb = rgb * (1 - sootm[..., None]) + np.array((28, 26, 24)) * sootm[..., None]
    grain = T.noise(rng, N // 3, N // 3, N) - 0.5
    rgb += grain[..., None] * 12
    return rgb, grain * 0.2 - chips * 0.5 + rust * 0.25 - s[..., 0] * 0.3 - sootm * 0.1


def drab(rng, base):
    """Plain washed-out olive drab: soft large-scale mottling (a few % lightness), light panel-edge wear, a few small rust streaks."""
    mot = 1 + (fbm(rng, 3) - 0.5) * 0.06 + (fbm(rng, 9) - 0.5) * 0.03
    rgb = np.ones((N, N, 3)) * base * mot[..., None]
    gy = (np.arange(N) / N)[:, None] * np.ones((1, N))
    band = np.clip(1 - gy / 0.08, 0, 1)
    wear = band * top(fbm(rng, 40, 20), 0.25) * 0.35 + top(fbm(rng, 40), 0.004) * 0.5     # edge wear, a few chips
    s = scratches(rng, 14)[..., None] * 0.18
    rgb = rgb * (1 - s) + np.array((165, 163, 140)) * s
    rgb = rgb * (1 - wear[..., None]) + np.array((150, 146, 124)) * wear[..., None]
    rust = drips(rng, 3) * 0.45
    rgb = rgb * (1 - rust[..., None]) + RUST[0] * rust[..., None]
    grain = T.noise(rng, N // 3, N // 3, N) - 0.5
    rgb += grain[..., None] * 8
    return rgb, grain * 0.15 - wear * 0.3 + rust * 0.15 - s[..., 0] * 0.3


def rusty_steel(rng, rust_k=1.0, bare=False):
    """Worn steel, or for the wreck mostly rust with bare grey patches."""
    if not bare:
        return J.steel(rng)
    gy = (np.arange(N) / N)[:, None] * np.ones((1, N))
    tone = np.clip(fbm(rng, 10), 0, 1)[..., None]
    rgb = np.ones((N, N, 3)) * (RUST[0] * (1 - tone) + RUST[1] * tone) * (1 + (fbm(rng, 5) - 0.5) * 0.3)[..., None]
    for colour, share, cu, a in (((88, 82, 74), 0.22, 5, 0.6), ((50, 44, 40), 0.18, 4, 0.55), ((176, 112, 66), 0.12, 8, 0.4)):
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + np.array(colour) * m
    rgb += (T.noise(rng, N // 2, N // 2, N)[..., None] - 0.5) * 16
    h = (fbm(rng, 8) - 0.5) * 0.6 + top(fbm(rng, 5), 0.25) * 0.3
    return rgb, h


def soot_skin(rng):
    rgb = np.ones((N, N, 3)) * np.array((38, 34, 32)) * (1 + (fbm(rng, 6) - 0.5) * 0.5)[..., None]
    for colour, share, cu, a in (((82, 58, 44), 0.14, 5, 0.55), ((18, 17, 16), 0.30, 3, 0.6), ((104, 82, 64), 0.05, 9, 0.4)):
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + np.array(colour) * m
    rgb += (T.noise(rng, N // 3, N // 3, N)[..., None] - 0.5) * 14
    return rgb, (fbm(rng, 7) - 0.5) * 0.5


def rotted_canvas(rng):
    rgb, h = J.canvas(rng)
    rgb = rgb * 0.62
    for colour, share, cu, a in (((60, 48, 36), 0.22, 4, 0.6), ((30, 28, 24), 0.12, 5, 0.6), ((110, 100, 64), 0.1, 8, 0.4)):
        m = top(fbm(rng, cu), share)[..., None] * a
        rgb = rgb * (1 - m) + np.array(colour) * m
    return rgb, h - top(fbm(rng, 6), 0.08) * 0.4


CAMO = (((92, 66, 42), 0.34, 2, 0.80), ((56, 64, 46), 0.22, 3, 0.75), ((30, 30, 26), 0.10, 4, 0.55))
BUILD = {
    "tex_hl_paint": lambda r: drab(r, np.array((116, 118, 92))),
    "tex_hl_paint_dark": lambda r: drab(r, np.array((88, 90, 70))),
    "tex_hl_canvas": lambda r: J.canvas(r),
    "tex_hl_steel": lambda r: rusty_steel(r),
    "tex_hl_wreck_camo": lambda r: paint(r, np.array((104, 108, 78)), blotches=CAMO, rust_k=2.2, soot=0.12),
    "tex_hl_wreck_dark": lambda r: paint(r, np.array((64, 66, 50)), dark=True, rust_k=2.0, soot=0.2),
    "tex_hl_wreck_canvas": lambda r: rotted_canvas(r),
    "tex_hl_wreck_rust": lambda r: rusty_steel(r, bare=True),
    "tex_hl_wreck_soot": soot_skin,
}


def material(name, folder):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    rng = np.random.default_rng(sum(map(ord, name)))
    rgb, height = BUILD[name](rng)
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * 3.0 for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(x for x in nodes if x.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.8 if ("steel" in name or "rust" in name) else 0.9
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = J.image(name, rgb / 255, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = J.image(name + "_normal", normal * 0.5 + 0.5, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    return m


def apply(pieces, folder, skin_of):
    """Switches the faces of the listed objects that use a builder material of skin_of to the textured skins, with planar UVs."""
    bpy.context.view_layer.update()
    for ob in pieces:
        mesh = ob.data
        names = [m.name.split(".")[0] for m in mesh.materials]
        uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        slot = {}
        M = ob.matrix_world
        R = M.to_3x3()
        for f in mesh.polygons:
            skin = skin_of.get(names[f.material_index])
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
            shift = ((c.x * 12.9898 + c.y * 78.233 + c.z * 37.719) * 43.758) % 1.0
            v0 = min(p[keep[1]] for p in pts)
            for i, p in zip(f.loop_indices, pts):
                uv.data[i].uv = (p[keep[0]] / TILE + shift, (p[keep[1]] - v0) / TILE)
            f.material_index = slot[skin]
