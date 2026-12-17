"""Weathered skins of the two Border Strip barracks (prefix tex_kb_): painters, registration and a skin() that knows them.

Importing this module registers the skins in prop_textures.SKINS and replaces prop_textures.skin so that T.apply builds the
painted ones (siding boards, corrugated roof sheets, cracked plaster, brick); plain stain skins go through the original.
All textures are 256 px for 1 m (u along the grain / the sheet, v across it) with a normal map.
"""
import os

import bpy
import numpy as np

import prop_textures as T

PAINT = {}
_orig_skin = T.skin


def reg(name, base, stains=(), painter=None):
    T.SKINS[name] = (base, tuple(stains))
    if painter:
        PAINT[name] = painter


def siding(base, tones, rows=4, seam=.66):
    """Lapped boards running along u: a faint per-board tint and a dark seam under every board. No flakes or streaks: the tile
    repeats every metre, so the damage is all decals."""
    def paint(rng):
        n = T.SIZE
        bh = n // rows
        rgb = np.ones((n, n, 3)) * np.array(base, float)
        height = np.zeros((n, n))
        for r in range(rows):
            y0 = r * bh
            tone = np.array(tones[rng.integers(0, len(tones))], float)
            k = rng.uniform(0, .3)
            rgb[y0:y0 + bh] = (np.array(base, float) * (1 - k) + tone * k) * rng.uniform(.96, 1.04)
            height[y0:y0 + bh] = np.linspace(.15, 1.0, bh)[:, None]
            rgb[y0 + bh - 3:y0 + bh] *= seam
            height[y0 + bh - 3:y0 + bh] = -.6
        rgb *= (.94 + .12 * T.noise(rng, 3, 70))[..., None]
        return rgb, height * 1.6
    return paint


def corrugated(base, ridges=32, dark=.55):
    """Corrugated sheets: `ridges` waves across u (columns) and a darker lap line per tile; rust is decals."""
    def paint(rng):
        n = T.SIZE
        wave = np.sin(2 * np.pi * np.arange(n) * ridges / n)
        rgb = np.ones((n, n, 3)) * np.array(base, float)
        rgb *= (1 + .16 * wave)[None, :, None]
        for i in range(8):                                              # sheets (a quarter of the tile wide): a tint each
            rgb[:, i * n // 8:(i + 1) * n // 8] *= rng.uniform(.96, 1.04)
        lap = np.zeros((n, n))
        lap[:4] = 1
        rgb *= (1 - lap[..., None] * dark * .6)
        height = np.ones((n, n)) * wave[None, :] * .55 - lap * .7
        return rgb, height
    return paint


def plaster(base):
    """Plaster (4 m tile) with faint mottling only: fallen patches and cracks are decals, so they do not repeat."""
    def paint(rng):
        n = T.SIZE
        rgb = np.ones((n, n, 3)) * np.array(base, float)
        for col, share, cu, cv, k in (((214, 209, 192), .3, 3, 3, .3), ((164, 156, 136), .2, 4, 6, .22)):
            q = T.noise(rng, cu, cv) + .5 * T.noise(rng, cu * 2, cv * 2)
            a = np.clip((q - np.quantile(q, 1 - share)) / .3 + .5, 0, 1)[..., None] * k
            rgb = rgb * (1 - a) + np.array(col, float) * a
        height = T.noise(rng, 24, 24) * .25
        return rgb, height * 1.8
    return paint


def brick(sooty=.92):
    def paint(rng):
        rgb, h = T.bricks(rng)
        return rgb * sooty, h
    return paint


def skin(name, folder):
    """T.skin plus the painters above (same material layout: colour + normal map)."""
    if name not in PAINT:
        return _orig_skin(name, folder)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(sum(map(ord, name)))
    rgb, height = PAINT[name](rng)
    for colour, share, cu, cv, rise in T.SKINS[name][1]:
        n = sum(w * T.noise(rng, cu * k, cv * k) for k, w in ((1, 1.0), (2, 0.5), (4, 0.22)))
        past = n - np.quantile(n, 1 - share)
        a = np.clip(past / 0.14 + 0.5, 0, 1)[..., None] * 0.9
        rgb = rgb * (1 - a) + np.array(colour) * a
        height += rise * np.clip(past / 0.05 + 0.5, 0, 1)
    grain = T.noise(rng, T.SIZE // 3, T.SIZE // 3) - 0.5
    rgb = rgb + grain[..., None] * 12
    height = height + grain * 0.2
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * T.RELIEF for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(nd for nd in nodes if nd.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.85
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


T.skin = skin

# ---- allied: weathered green-grey boards, rusty zinc-grey roof sheets
reg("tex_kb_siding", (120, 132, 118), painter=siding((120, 132, 118), ((104, 118, 106), (130, 140, 126), (112, 116, 102))))
reg("tex_kb_siding_v", (120, 132, 118), painter=siding((120, 132, 118), ((104, 118, 106), (130, 140, 126), (112, 116, 102)), rows=5))
reg("tex_kb_roof", (138, 148, 150), painter=corrugated((138, 148, 150)))
reg("tex_kb_trim", (98, 90, 72), (
    ((106, 98, 80), .25, 2, 50, .25), ((80, 72, 58), .2, 3, 40, -.35)))
reg("tex_kb_shutter", (96, 118, 108), (
    ((168, 160, 138), .16, 3, 30, -.5), ((110, 132, 120), .26, 2, 40, .2), ((70, 86, 78), .2, 3, 30, -.2)))
reg("tex_kb_door", (112, 90, 62), (
    ((132, 108, 78), .30, 2, 50, .30), ((74, 58, 40), .24, 3, 40, -.45), ((52, 40, 30), .04, 6, 20, -.7)))
reg("tex_kb_floor", (98, 76, 54), (
    ((116, 92, 66), .30, 2, 60, .25), ((62, 46, 34), .26, 3, 46, -.45), ((132, 120, 100), .06, 4, 12, 0)))
reg("tex_kb_deck", (132, 122, 98), (
    ((150, 140, 114), .30, 2, 60, .3), ((94, 86, 66), .22, 3, 46, -.45), ((76, 70, 54), .04, 6, 20, -.7)))
reg("tex_kb_inner", (158, 164, 146), (
    ((176, 178, 158), .30, 3, 3, .2), ((120, 124, 108), .20, 3, 40, -.3), ((92, 90, 76), .04, 6, 10, -.5)))
reg("tex_kb_conc", (150, 148, 140), (
    ((140, 138, 130), .25, 6, 6, -.2), ((160, 158, 150), .2, 8, 8, .15)))
reg("tex_kb_brick", (150, 80, 58), painter=brick())

# ---- soviet: cracked plaster over red brick, dark rusty roof sheets
reg("tex_kb_plaster", (196, 190, 170), painter=plaster((196, 190, 170)))
reg("tex_kb_roof_dark", (88, 92, 96), painter=corrugated((88, 92, 96), dark=.7))
reg("tex_kb_plaster_in", (186, 184, 166), (
    ((204, 202, 184), .30, 3, 3, .2), ((136, 134, 116), .20, 3, 9, -.3), ((98, 92, 78), .05, 6, 9, -.5)))
reg("tex_kb_dado", (96, 112, 100), (
    ((120, 134, 120), .26, 3, 3, .2), ((66, 78, 70), .22, 3, 8, -.3), ((176, 168, 140), .12, 4, 14, -.5)))
reg("tex_kb_board", (120, 102, 78), (
    ((140, 122, 94), .30, 2, 60, .3), ((82, 68, 52), .24, 3, 46, -.45), ((60, 48, 36), .05, 6, 20, -.7)))
