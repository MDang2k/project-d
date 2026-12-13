"""Burnt-out sedan (build_sedan.py, variant "burnt"), from its four-view sheet: the same car on bare rims, no glass, no
left doors, seats burnt down to their frames, a hole through the roof, rust and soot all over. The car is built as usual
and then wrecked here. Rust is a painted texture, not palette colours."""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import sedan_body as S
import sedan_trim as T
import vehicle as V
import workshop as W

RIM_R = 0.255                           # bare rims, in place of the 0.305 tyres: the car sits this much lower
DROP = 0.305 - RIM_R
# palette cells of the burnt car, over build_sedan's
CELLS = {"Chassis": (5, 1), "Floor": (11, 0), "Axle": (4, 1), "Metal": (7, 1), "Engine": (7, 1), "Exhaust": (4, 0),
         "Tank": (5, 1), "Spring": (4, 0), "Damper": (7, 1), "Rim": (4, 0), "Hubcap": (7, 1), "Slot": (11, 0),
         "Chrome": (8, 1), "Trim": (11, 0), "Mirror": (11, 0), "Headlight": (11, 0), "Amber": (4, 2), "Red": (11, 0),
         "Reverse": (11, 0), "Plate": (7, 1), "Seat": (4, 1), "Dash": (7, 1), "Gauge": (11, 0), "Soot": (5, 1)}
# the roof burnt through over the front seats: ragged outline (x, y)
HOLE = [(-0.50, 0.40), (-0.17, 0.45), (0.12, 0.38), (0.46, 0.43), (0.50, 0.18), (0.43, 0.03), (0.49, -0.20),
        (0.29, -0.33), (0.11, -0.21), (-0.09, -0.36), (-0.29, -0.23), (-0.47, -0.32), (-0.50, 0.04), (-0.42, 0.21)]
# the rust textures: base colour, then stains (colour, share of the surface, feature size in cells across the tile)
TILE, SIZE = 4.6, 512                   # one tile covers the car length, so it never visibly repeats
RELIEF = 5.0                            # bump height in texels: how deep the normal map reads
SKINS = {"wreck_rust": ((116, 86, 66), (((136, 106, 82), 0.30, 9), ((70, 60, 53), 0.26, 7), ((134, 76, 46), 0.22, 11),
                                        ((46, 41, 39), 0.07, 13), ((158, 100, 60), 0.07, 23), ((138, 127, 112), 0.07, 17))),
         "wreck_metal": ((112, 104, 96), (((140, 132, 122), 0.30, 11), ((74, 66, 60), 0.25, 9),
                                          ((126, 78, 48), 0.22, 15), ((46, 40, 38), 0.08, 23)))}
# height of each stain in the bump map, same order as SKINS: flakes and blisters stand out, burns sink
RISE = {"wreck_rust": (0.25, -0.20, 0.45, -0.40, 0.55, 0.70), "wreck_metal": (0.40, -0.25, 0.50, -0.45)}
SKINS["wreck_wood"] = ((112, 80, 58), (((140, 102, 70), 0.25, 9), ((78, 58, 46), 0.30, 7), ((44, 39, 36), 0.24, 11),
                                       ((94, 88, 82), 0.10, 15), ((150, 106, 70), 0.06, 23)))
RISE["wreck_wood"] = (0.20, -0.20, -0.45, 0.35, 0.30)
ROUGH = {}                               # skin name: how much of the all-over bumpiness it keeps (1 = burnt metal)
STREAKS = {}                             # skin name: colour of the runs down it (vertical on upright faces)
SKIN_OF = {"Paint": "wreck_rust", "Rim": "wreck_rust", "Hubcap": "wreck_rust", "Chrome": "wreck_metal"}


# ==== wheels ==========================================================================================================
def wheel(B, w, s, y):
    """Steel rim without a tyre: barrel, dish with its slots, hub and bolts."""
    pos, turn = (s * B.TRACK / 2, y, B.WHEEL_Z), (0, 90 * s, 0)
    k = RIM_R / max(r for _, r in B.RIM)
    w.lathe([(-0.080, RIM_R), (-0.065, RIM_R * 0.88), (0.070, RIM_R * 0.88), (0.085, RIM_R * 0.80)], "Rim",
            sides=B.SIDES, rot=turn, pos=pos)
    dish = [(a, r * k) for a, r in B.RIM]
    mark = w.mark()
    w.lathe(dish, "Rim", sides=B.SIDES)
    verts, faces = w.since(mark)
    step = 2 * math.pi / B.SIDES
    for f in faces:
        c = f.calc_center_median()
        if dish[-1][1] < math.hypot(c.x, c.y) < dish[-2][1] and round(math.atan2(c.y, c.x) / step) % 2 == 0:
            w.paint([f], "Slot")
    w.move(verts, turn, pos)
    w.lathe([(0.085, 0.100), (0.118, 0.085), (0.125, 0.0)], "Hubcap", sides=B.SIDES, rot=turn, pos=pos)
    for n in range(5):
        a = 2 * math.pi * n / 5
        w.cylinder((s * (B.TRACK / 2 + 0.122), y + 0.058 * math.cos(a), B.WHEEL_Z + 0.058 * math.sin(a)), 0.012, 0.016,
                   "Slot", sides=5, rot=(0, 90, 0))


# ==== seats ===========================================================================================================
def frame(w, a, b, c, d, across, along):
    """A sprung seat without its upholstery: tube frame a-b-c-d with `across` wires from side ad to side bc and
    `along` wires from side ab to side dc."""
    a, b, c, d = (Vector(p) for p in (a, b, c, d))
    for p, q in ((a, b), (b, c), (c, d), (d, a)):
        w.bar(p, q, (0.034, 0.034), "Seat", chamfer=0.006, extra=0.02)
    for k in range(1, across + 1):
        t = k / (across + 1)
        w.bar(a.lerp(d, t), b.lerp(c, t), (0.012, 0.012), "Seat", chamfer=0.0)
    for k in range(1, along + 1):
        t = k / (along + 1)
        w.bar(a.lerp(b, t), d.lerp(c, t), (0.012, 0.012), "Seat", chamfer=0.0)


def seats(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.38
        w.box((x, 0.20, 0.385), (0.40, 0.36, 0.10), "Dash")                                            # runners
        frame(w, (x - 0.23, -0.02, 0.52), (x + 0.23, -0.02, 0.52), (x + 0.23, 0.45, 0.55), (x - 0.23, 0.45, 0.55), 3, 3)
        frame(w, (x - 0.22, -0.03, 0.55), (x + 0.22, -0.03, 0.55), (x + 0.21, -0.15, 1.08), (x - 0.21, -0.15, 1.08), 4, 2)
        for dx in (-0.17, 0.17):
            for y in (0.05, 0.36):
                w.bar((x + dx, y, 0.42), (x + dx, y, 0.53), (0.024, 0.024), "Seat", chamfer=0.0)       # legs
    w.box((0, -0.80, 0.45), (1.22, 0.40, 0.22), "Dash")                                                # rear riser
    frame(w, (-0.68, -1.02, 0.60), (0.68, -1.02, 0.60), (0.68, -0.58, 0.64), (-0.68, -0.58, 0.64), 3, 7)
    frame(w, (-0.68, -1.04, 0.62), (0.68, -1.04, 0.62), (0.66, -1.15, 1.07), (-0.66, -1.15, 1.07), 3, 7)
    return w.build(B.PREFIX + "Seats", B.COLLECTION)


# ==== the wreck =======================================================================================================
def drop_parts(ob, gone):
    """Deletes the loose parts of ob whose bounding box (low, high) satisfies gone."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, doomed = set(), []
    for start in bm.verts:
        if start in seen:
            continue
        part, todo = [], [start]
        seen.add(start)
        while todo:
            v = todo.pop()
            part.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o not in seen:
                    seen.add(o)
                    todo.append(o)
        pts = [ob.matrix_world @ v.co for v in part]
        low, high = (Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max))
        if gone(low, high):
            doomed += part
    bmesh.ops.delete(bm, geom=doomed, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def material_slot(B, ob, name):
    """Index of material `name` on ob, added if it is not there yet."""
    for i, m in enumerate(ob.data.materials):
        if m.name.split(".")[0] == name:
            return i
    ob.data.materials.append(W.material(name, B.pal(*B.CELLS[name])))
    return len(ob.data.materials) - 1


def burn(B, ob, cutter):
    """Burns the cutter's shape out of ob; the raw edges go sooty."""
    V.boolean(ob, cutter, "DIFFERENCE")
    soot = material_slot(B, ob, "Soot")
    for f in ob.data.polygons:
        if ob.data.materials[f.material_index].name.startswith(V.CUTTER_MAT[0]):
            f.material_index = soot


def burn_roof(B, body):
    w = V.cutter_workshop()
    low = [w.bm.verts.new((x, y, 1.30)) for x, y in HOLE]
    high = [w.bm.verts.new((x, y, 1.62)) for x, y in HOLE]
    for i in range(len(HOLE)):
        j = (i + 1) % len(HOLE)
        w.bm.faces.new((low[i], low[j], high[j], high[i]))
    w.bm.faces.new(low)
    w.bm.faces.new(high[::-1])
    bmesh.ops.recalc_face_normals(w.bm, faces=w.bm.faces[:])
    burn(B, body, V.finish_cutter(w, B.PREFIX + "Cutter_Burn", B.COLLECTION))


def tile_noise(rng, cells):
    """Smooth noise that repeats across the tile, 0..1, SIZE x SIZE."""
    grid = rng.random((cells, cells))
    t = np.arange(SIZE) * cells / SIZE
    i, f = t.astype(int), t - t.astype(int)
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    rows = grid[i] * (1 - f[:, None]) + grid[j] * f[:, None]
    return rows[:, i] * (1 - f) + rows[:, j] * f


def image(name, pixels, folder, data=False):
    """SIZE x SIZE image from 0..1 values (grey or RGB), saved as <folder>/<name>.png and packed into the .blend."""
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
    """The textured material `name`: stains with ragged soft edges over the base colour, plus grain. The same stains
    give the bump (height) map and from it the normal map, which is what the game uses."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    rng = np.random.default_rng(len(name))
    base, stains = SKINS[name]
    rgb = np.ones((SIZE, SIZE, 3)) * base
    height = np.zeros((SIZE, SIZE))
    for (colour, share, cells), rise in zip(stains, RISE[name]):
        n = sum(w * tile_noise(rng, cells * k) for k, w in ((1, 1.0), (3, 0.45), (8, 0.20)))
        past = n - np.quantile(n, 1 - share)
        a = np.clip(past / 0.16 + 0.5, 0, 1)[..., None] * 0.9
        rgb = rgb * (1 - a) + np.array(colour) * a
        height += rise * np.clip(past / 0.05 + 0.5, 0, 1)                   # crisper edge than the colour
    if name in STREAKS:                                                     # one profile across, faded in patches
        runs = tile_noise(rng, 64)[0]
        a = np.clip((runs - np.quantile(runs, 0.80)) / 0.12, 0, 1)[None, :, None]
        a = a * np.clip((tile_noise(rng, 6) - 0.36) / 0.22, 0, 1)[..., None] * 0.72
        rgb = rgb * (1 - a) + np.array(STREAKS[name]) * a
    grain = tile_noise(rng, SIZE // 3) - 0.5
    rgb += grain[..., None] * 22
    height += (grain * 0.25 + (tile_noise(rng, SIZE // 8) - 0.5) * 0.30) * ROUGH.get(name, 1.0)
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * RELIEF for k in (1, 0))     # rows go up: +Y normals
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]

    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.75
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image(name, rgb / 255, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    image(name + "_bump", (height - height.min()) / np.ptp(height), folder, data=True)
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = image(name + "_normal", normal * 0.5 + 0.5, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex                                                      # the one solid view shows
    return m


def texturize(ob, folder, skin_of=SKIN_OF):
    """Swaps the paint and metal materials of ob for the rust textures, with box-projected UVs in world space."""
    mesh = ob.data
    names = [m.name.split(".")[0] for m in mesh.materials]
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    turn = ob.matrix_world.to_3x3()
    for f in mesh.polygons:
        if names[f.material_index] not in skin_of:
            continue
        n = turn @ f.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        a, b = ((1, 2), (0, 2), (0, 1))[axis]
        shift = 0.31 * axis + (0.5 if n[axis] < 0 else 0.0)          # so the two sides do not match
        for i in f.loop_indices:
            p = ob.matrix_world @ mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv = (p[a] / TILE + shift, p[b] / TILE + shift * 0.5)
    for i, name in enumerate(names):
        if name in skin_of:
            mesh.materials[i] = skin(skin_of[name], folder)


def shards(B, name, plane, outlines):
    """Glass left in the corners of a window frame."""
    w = W.Workshop([("glass", "#9EC7DB")], 63)
    for outline in outlines:
        S.prism_on(w, "glass", outline, plane, -0.028, -0.022)
    ob, r = w.build(B.PREFIX + name, B.COLLECTION)
    ob.data.materials[0] = T.glass_material()
    return ob, r


def finish(B, checks):
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in checks}
    gone = [n for n in pieces if n.startswith("Glass") or n in ("Door_FL", "Door_RL", "Seats")]
    for name in gone:
        V.remove(pieces.pop(name))
    pieces["Seats"] = seats(B)[0]

    drop_parts(pieces["Door_FR"], lambda lo, hi: lo.x > 0.82 and 0.65 < lo.y and hi.y < 0.76 and lo.z > 0.93)  # mirror
    drop_parts(pieces["Trim_Front"], lambda lo, hi: hi.x - lo.x > 0.9 and hi.z - lo.z < 0.02)       # grille bars
    drop_parts(pieces["Trim_Front"], lambda lo, hi: hi.z < 0.40)                                      # number plate
    w = W.Workshop(B.mats("Chrome", "Headlight"), 64)
    for s in (-1, 1):
        w.box((s * 0.26, T.NOSE_Y + 0.012, 0.70), (0.045, 0.022, 0.19), "Chrome", chamfer=0.006)      # grille posts
        w.cylinder((s * 0.635, T.NOSE_Y + 0.036, 0.70), 0.062, 0.014, "Chrome", sides=10, rot=(90, 0, 0))   # lamp bowl
        w.cylinder((s * 0.635, T.NOSE_Y + 0.046, 0.70), 0.045, 0.010, "Headlight", sides=10, rot=(90, 0, 0))
    pieces["Sockets"] = w.build(B.PREFIX + "Sockets", B.COLLECTION)[0]

    burn_roof(B, pieces["Body"])
    pieces["Shards_Front"] = shards(B, "Shards_Front", S.FRONT_PLANE, (
        [(-0.60, 1.388), (-0.40, 1.388), (-0.57, 1.27)], [(0.60, 1.388), (0.27, 1.388), (0.44, 1.35), (0.56, 1.31)],
        [(-0.72, 1.058), (-0.50, 1.058), (-0.68, 1.15)], [(0.72, 1.058), (0.60, 1.058), (0.69, 1.12)]))[0]
    pieces["Shards_Rear"] = shards(B, "Shards_Rear", S.REAR_PLANE, (
        [(-0.59, 1.396), (-0.30, 1.396), (-0.52, 1.33)], [(0.59, 1.396), (0.45, 1.396), (0.57, 1.28)],
        [(0.69, 1.07), (0.38, 1.07), (0.62, 1.14)]))[0]
    return textured(B, pieces)


def textured(B, pieces, skin_of=SKIN_OF):
    """The end of every wreck: rust on the bodywork, and the mesh checks."""
    for ob in pieces.values():
        texturize(ob, B.OUT, skin_of)
    for screen in bpy.data.screens:                                   # so the opened .blend shows the rust
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.type = "MATERIAL"                 # solid mode hides normal maps
                area.spaces.active.shading.color_type = "TEXTURE"
    return [(o, V.check_object(o)) for o in pieces.values()]


def settle(B):
    """Lowers the finished car until the bare rims stand on the ground."""
    for o in bpy.data.objects:
        if o.parent is None and "Gauge" not in o.name:
            o.matrix_world = Matrix.Translation((0, 0, -DROP)) @ o.matrix_world
    bpy.context.view_layer.update()
