"""Skins of the eastern jeep (tools/build_jeep_east.py): faded olive paint with scuffs, chips and rust runs, khaki canvas,
dark webbing, khaki seat fabric and worn steel. Drawn with numpy into tiling PNGs (colour + normal map), as tyre_tread.py
and prop_textures.py do, as materials named tex_je_* (the glTF export keeps tex_ materials).

Mapping is a box projection in WORLD space (the dominant axis of each face's normal picks the plane), so a door, the fender
next to it and the cowl share one continuous texture; the paint tile is one wheelbase long (arches repeat) and 0.8 m tall
from the sill, so the rust runs and chips are placed by hand on the hinges, handles and edges of the model."""
import math
import os

import bpy
import numpy as np

PAINT_P, PAINT_H, PAINT_Z0 = 2.49, 0.8, 0.45          # paint tile: wheelbase long, 0.8 m tall starting at the sill
TILE = {"canvas": 1.0, "strap": 0.4, "fabric": 0.5, "steel": 0.5}
SKIN_OF = {"Paint": "paint", "Fade": "paint", "Rim": "paint", "Metal": "steel", "Chassis": "steel", "Axle": "steel",
           "Damper": "steel", "Canvas": "canvas", "CanvasD": "canvas", "Strap": "strap", "Seat": "fabric"}
VIEW = {"paint": (0.47, 0.48, 0.38), "canvas": (0.46, 0.44, 0.36), "strap": (0.26, 0.25, 0.19), "fabric": (0.52, 0.48, 0.38),
        "steel": (0.38, 0.36, 0.33)}
ROUGH = {"paint": 0.85, "canvas": 0.95, "strap": 0.95, "fabric": 0.95, "steel": 0.65}
RELIEF = {"paint": 2.5, "canvas": 3.0, "strap": 3.0, "fabric": 3.0, "steel": 3.0}
SIZES = {"paint": (512, 256), "canvas": (256, 256), "strap": (256, 256), "fabric": (256, 256), "steel": (256, 256)}

HINGES = ((0.634, 0.62), (0.634, 1.12), (-0.178, 0.62), (-0.178, 1.12))      # (y, z) on the doors, as modelled
HANDLES = ((0.0, 1.075), (-0.56, 1.075))
BOLTS = ((-0.178, 0.86), (0.634, 0.86), (-0.99, 1.14), (0.10, 0.66), (-1.50, 0.95), (-1.90, 0.98), (1.20, 1.10), (1.85, 0.98),
         (-0.99, 0.62), (-1.45, 1.10))
ARCH_Y, ARCH_Z, ARCH_R = 1.31, 0.37, 0.50            # wheel centre (both wheels land on the same u: wheelbase 2.49 m)


def fnoise(rng, cu, cv, w, h):
    """Seamless value noise 0..1 (h rows x w columns) with cu cells across and cv down."""
    grid = rng.random((cv, cu))
    ui, vi = np.arange(w) * cu / w, np.arange(h) * cv / h
    iu, iv = ui.astype(int), vi.astype(int)
    fu, fv = ui - iu, vi - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    iu1, iv1 = (iu + 1) % cu, (iv + 1) % cv
    a = grid[iv][:, iu] * (1 - fu) + grid[iv][:, iu1] * fu
    b = grid[iv1][:, iu] * (1 - fu) + grid[iv1][:, iu1] * fu
    return a * (1 - fv)[:, None] + b * fv[:, None]


def mix(rgb, colour, alpha):
    return rgb * (1 - alpha[..., None]) + np.array(colour, float) * alpha[..., None]


def stain(rng, rgb, height, w, h, colour, share, cu, cv, rise, soft=0.14, strength=0.9):
    n = sum(k * fnoise(rng, cu * m, cv * m, w, h) for m, k in ((1, 1.0), (2, 0.5), (4, 0.22)))
    past = n - np.quantile(n, 1 - share)
    a = np.clip(past / soft + 0.5, 0, 1) * strength
    height += rise * np.clip(past / 0.05 + 0.5, 0, 1)
    return mix(rgb, colour, a)


def streak(U, V, u0, v0, length, width, rng, w, h):
    """A run of rust down from (u0, v0): thin, ragged along its length, fading out."""
    du = ((U - u0 + 0.5) % 1.0 - 0.5) * PAINT_P
    jit = (np.roll(fnoise(rng, 1, 14, w, h), int(rng.integers(0, h)), 0) - 0.5) * 0.02
    t = (v0 - V) * PAINT_H
    side = np.clip(1 - np.abs(du + jit) / width, 0, 1) ** 0.8
    fall = np.clip(t / 0.012, 0, 1) * np.clip(1 - t / length, 0, 1) ** 1.3
    return side * fall * (t >= 0)


def paint(rng):
    w, h = SIZES["paint"]
    rgb = np.ones((h, w, 3)) * (114, 116, 90)                    # washed-out dusty olive
    height = np.zeros((h, w))
    for args in (((127, 128, 104), 0.30, 3, 2, 0.15), ((104, 107, 83), 0.22, 4, 3, -0.15), ((142, 143, 123), 0.10, 8, 4, 0.10),
                 ((120, 122, 98), 0.20, 5, 2, 0.0)):
        rgb = stain(rng, rgb, height, w, h, *args, soft=0.30, strength=0.8)
    U, V = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    rgb = mix(rgb, (134, 116, 88), np.clip(1 - V / 0.45, 0, 1) ** 1.6 * (0.25 + 0.35 * fnoise(rng, 6, 3, w, h)))   # road dust and mud
    for y, z in HANDLES:                                         # paint worn pale round the handles
        du = ((U - (y / PAINT_P) % 1.0 + 0.5) % 1.0 - 0.5) * PAINT_P
        r = np.hypot(du, (V - (z - PAINT_Z0) / PAINT_H) * PAINT_H)
        rgb = mix(rgb, (166, 164, 146), np.clip(1 - r / 0.10, 0, 1) ** 1.5 * 0.5)
    speck = fnoise(rng, 160, 80, w, h) * 0.6 + fnoise(rng, 320, 160, w, h) * 0.4          # fine scuffs
    rgb = mix(rgb, (172, 170, 152), np.clip((speck - np.quantile(speck, 0.955)) / 0.04, 0, 1) * 0.6)

    # rust: runs from hinges, handles and bolts, chips along sill, belt and wheel arches, scattered spots
    runs = np.zeros((h, w))
    for (y, z), (lo, hi, k) in [(p, (0.14, 0.34, 1.0)) for p in HINGES] + [(p, (0.06, 0.16, 0.8)) for p in HANDLES] + \
            [(p, (0.05, 0.14, 0.6)) for p in BOLTS]:
        for _ in range(int(rng.integers(2, 4))):
            u0 = (y / PAINT_P) % 1.0 + rng.normal(0, 0.003)
            runs = np.maximum(runs, k * rng.uniform(0.55, 1.0) *
                              streak(U, V, u0, (z - PAINT_Z0) / PAINT_H, rng.uniform(lo, hi), rng.uniform(0.004, 0.010), rng, w, h))
    du = ((U - (ARCH_Y / PAINT_P) % 1.0 + 0.5) % 1.0 - 0.5) * PAINT_P
    r = np.hypot(du, (V - (ARCH_Z - PAINT_Z0) / PAINT_H) * PAINT_H)
    band = np.maximum.reduce([np.clip(1 - V / 0.07, 0, 1), np.exp(-((V - 0.885) / 0.02) ** 2) * 0.6,
                              np.exp(-((r - ARCH_R) / 0.05) ** 2) * 0.62])
    s = 0.6 * fnoise(rng, 96, 48, w, h) + 0.4 * fnoise(rng, 192, 96, w, h) + band * 0.55
    chip = np.clip((s - 0.95) / 0.04, 0, 1)
    fringe = np.clip((s - 0.88) / 0.05, 0, 1) * (1 - chip)
    spots = fnoise(rng, 40, 20, w, h) * 0.65 + fnoise(rng, 90, 45, w, h) * 0.35
    spots = np.clip((spots - np.quantile(spots, 0.985)) / 0.03, 0, 1)
    rust = np.clip(runs * 0.85 + fringe * 0.75 + spots * 0.7, 0, 1)
    rgb = mix(rgb, (146, 86, 50), rust * 0.85)
    rgb = mix(rgb, (110, 101, 90), chip * 0.9)                         # bare brown-grey metal in the chips
    height += -0.7 * chip + 0.25 * rust
    print("PAINT rust share %.3f chips %.3f" % ((rust > 0.3).mean(), (chip > 0.3).mean()))
    return rgb, height


def weave(w, h, n, amp):
    U, V = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    return np.sin(2 * math.pi * n * U) * np.sin(2 * math.pi * n * V) * amp + (np.sin(2 * math.pi * n * U) + np.sin(2 * math.pi * n * V)) * amp * 0.4


def canvas(rng):
    w, h = SIZES["canvas"]
    rgb = np.ones((h, w, 3)) * (124, 117, 93)
    height = np.zeros((h, w))
    wv = weave(w, h, 64, 0.05)
    folds = (fnoise(rng, 2, 9, w, h) - 0.5) * 0.18 + (fnoise(rng, 7, 3, w, h) - 0.5) * 0.12
    rgb = stain(rng, rgb, height, w, h, (134, 130, 110), 0.22, 3, 3, 0.10, soft=0.30, strength=0.45)
    rgb = stain(rng, rgb, height, w, h, (100, 94, 76), 0.10, 5, 5, -0.10, soft=0.30, strength=0.45)       # dirt
    n = fnoise(rng, 3, 3, w, h) + 0.4 * fnoise(rng, 7, 7, w, h)
    q = np.quantile(n, 0.82)                                      # water stains with a darker tide mark on the edge
    rgb = mix(rgb, (110, 100, 78), np.clip((n - q) / 0.08, 0, 1) * 0.28)
    rgb = mix(rgb, (88, 78, 58), np.clip(1 - np.abs(n - q) / 0.012, 0, 1) * 0.35)
    shade = 1 + wv + folds
    rgb = rgb * shade[..., None]
    height += wv * 6 + folds * 3
    seam = np.zeros((h, w))                                       # stitched seams on the tile edge
    for k in (0, 1):
        seam[k, ::1] = 1
        seam[::1, k] = 1
    stitch = (np.arange(w) % 8 < 5)[None, :] | (np.arange(h) % 8 < 5)[:, None]
    seam = seam * stitch
    rgb = mix(rgb, (84, 80, 64), seam * 0.65)
    height -= seam * 0.6
    return rgb, height


def strap(rng):
    w, h = SIZES["strap"]
    rgb = np.ones((h, w, 3)) * (64, 62, 46)
    height = np.zeros((h, w))
    rgb = stain(rng, rgb, height, w, h, (84, 80, 62), 0.30, 3, 3, 0.1)
    rgb = stain(rng, rgb, height, w, h, (48, 46, 34), 0.20, 5, 5, -0.1)
    wv = weave(w, h, 40, 0.07)
    return rgb * (1 + wv)[..., None], height + wv * 5


def fabric(rng):
    w, h = SIZES["fabric"]
    rgb = np.ones((h, w, 3)) * (136, 126, 98)                    # faded khaki
    height = np.zeros((h, w))
    rgb = stain(rng, rgb, height, w, h, (158, 148, 118), 0.28, 4, 4, 0.1)
    rgb = stain(rng, rgb, height, w, h, (100, 90, 68), 0.16, 5, 5, -0.1)
    rgb = stain(rng, rgb, height, w, h, (176, 166, 136), 0.04, 12, 12, 0.0, strength=0.6)    # worn patches
    wv = weave(w, h, 48, 0.06)
    return rgb * (1 + wv)[..., None], height + wv * 5


def steel(rng):
    w, h = SIZES["steel"]
    rgb = np.ones((h, w, 3)) * (98, 93, 84)                      # worn grey-brown steel
    height = np.zeros((h, w))
    rgb = stain(rng, rgb, height, w, h, (122, 118, 108), 0.30, 4, 4, 0.15)
    rgb = stain(rng, rgb, height, w, h, (80, 76, 70), 0.22, 5, 5, -0.15)
    rgb = stain(rng, rgb, height, w, h, (142, 86, 50), 0.12, 10, 10, 0.2, soft=0.14, strength=0.7)     # rust spots
    rgb = stain(rng, rgb, height, w, h, (172, 110, 62), 0.035, 14, 14, 0.3, soft=0.08, strength=0.8)
    scratch = fnoise(rng, 6, 96, w, h)
    rgb = mix(rgb, (150, 146, 136), np.clip((scratch - np.quantile(scratch, 0.97)) / 0.03, 0, 1) * 0.4)
    return rgb, height


MAKERS = {"paint": paint, "canvas": canvas, "strap": strap, "fabric": fabric, "steel": steel}


def image(name, pixels, folder, data=False):
    h, w = pixels.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1)
    img = bpy.data.images.new(name, w, h, alpha=False)
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    img.use_fake_user = True
    return img


def material(kind, folder):
    name = "tex_je_" + kind
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    rng = np.random.default_rng(sum(map(ord, name)))
    rgb, height = MAKERS[kind](rng)
    rgb = rgb + (fnoise(rng, 128, 128, *SIZES[kind]) - 0.5)[..., None] * 8        # grain
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * RELIEF[kind] for k in (1, 0))
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*VIEW[kind], 1)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = ROUGH[kind]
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


def project(kind, p, n):
    """World position and normal to a texture coordinate: the plane facing most of the normal."""
    ax = max(range(3), key=lambda i: abs(n[i]))
    if kind == "paint":
        if ax == 0:
            return p.y / PAINT_P, (p.z - PAINT_Z0) / PAINT_H
        if ax == 1:
            return p.x / PAINT_P + 0.5, (p.z - PAINT_Z0) / PAINT_H
        return p.y / PAINT_P + 0.5, 0.5 + p.x / 2.0           # shifted along: the arch chips stay off the hood
    t = TILE[kind]
    return ((p.y, p.z), (p.x, p.z), (p.x, p.y))[ax][0] / t, ((p.y, p.z), (p.x, p.z), (p.x, p.y))[ax][1] / t


def dust_tyre(folder):
    """The shared tread texture, a touch greyer and dustier."""
    img = bpy.data.images.get("tex_tyre")
    if img is None or img.get("je_dust"):
        return
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
    px[:, :3] = px[:, :3] * 0.78 + np.array((100, 96, 88), np.float32) / 255 * 0.22
    img.pixels.foreach_set(px.ravel())
    img["je_dust"] = 1
    img.save()
    img.pack()


def apply(B, folder):
    """Switches the faces of every jeep mesh that wear a painted/canvas/steel/fabric builder material to its skin."""
    bpy.context.view_layer.update()
    dust_tyre(folder)
    mats = {k: material(k, folder) for k in MAKERS}
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith(B.PREFIX):
            continue
        mesh = ob.data
        kind_of = {i: SKIN_OF[m.name.split(".")[0]] for i, m in enumerate(mesh.materials) if m.name.split(".")[0] in SKIN_OF}
        if not kind_of:
            continue
        slot = {}
        for kind in dict.fromkeys(kind_of.values()):
            slot[kind] = len(mesh.materials)
            mesh.materials.append(mats[kind])
        uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        rot = ob.matrix_world.to_3x3()
        for f in mesh.polygons:
            kind = kind_of.get(f.material_index)
            if not kind:
                continue
            n = rot @ f.normal
            for i in f.loop_indices:
                p = ob.matrix_world @ mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = project(kind, p, n)
            f.material_index = slot[kind]
