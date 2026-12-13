"""Tyre tread baked into a texture, shared by the vehicle build scripts: chevron grooves in the colour and the normal
map instead of modelled blocks."""
import math

import bpy
import numpy as np

import sedan_burnt as wreck


def material(folder):
    """The tread, baked: chevron grooves, staggered left and right, round one centre groove. One tile is one pitch of
    the tyre (u) across its whole section (v); the grooves are dark in the colour and sunk in the normal map."""
    if "tex_tyre" in bpy.data.materials:
        return bpy.data.materials["tex_tyre"]
    n = wreck.SIZE
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    off = np.abs(v - 0.5)                                         # 0 on the crown, 0.5 at the bead

    def soft(d):                                                  # 1 inside (d > 0), with a short slope
        return np.clip(d / 0.012 + 0.5, 0, 1)
    phase = (u + off * 1.3 + np.where(v < 0.5, 0.5, 0.0)) % 1.0
    chevron = soft(0.15 - np.abs(phase - 0.5)) * soft(0.28 - off)
    groove = np.maximum(chevron, soft(0.020 - off))
    ridge = soft(0.012 - np.abs(off - 0.37))                      # moulded ring on the sidewall
    height = 1.0 - groove + ridge * 0.5
    rubber = np.array((58, 57, 55)) / 255                         # worn grey, so the grooves read (the palette rubber is black)
    shade = 1.0 - groove * 0.70 + soft(0.18 - off) * (1 - groove) * 0.30 + ridge * 0.25       # worn crown
    rgb = rubber * shade[..., None]
    dx, dy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) / 2 * 6.0 for k in (1, 0))
    dy[[0, -1]] = 0                                               # v does not wrap
    normal = np.dstack((-dx, -dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]

    m = bpy.data.materials.new("tex_tyre")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(x for x in nodes if x.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.9
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = wreck.image("tex_tyre", rgb, folder)
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    bumps = nodes.new("ShaderNodeTexImage")
    bumps.image = wreck.image("tex_tyre_normal", normal * 0.5 + 0.5, folder, data=True)
    to_normal = nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs["Color"], to_normal.inputs["Color"])
    links.new(to_normal.outputs["Normal"], shader.inputs["Normal"])
    nodes.active = tex
    for screen in bpy.data.screens:                               # so the opened .blend shows the tread
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.type = "MATERIAL"
    return m


def wrap(ob, s, section, section_v, pitches, folder):
    """Puts the tread on the "Rubber" faces of a wheel whose origin is its centre: u round the axle (x), v across the
    tyre. `section` is the tyre's lathe profile [(along the axle, radius)], `section_v` where each point sits across the
    texture, `s` the side the lathe axis points to."""
    mesh = ob.data
    slot = next(i for i, m in enumerate(mesh.materials) if m.name.split(".")[0] == "Rubber")
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    for f in mesh.polygons:
        if f.material_index != slot:
            continue
        us, vs = [], []
        for i in f.loop_indices:
            d = mesh.vertices[mesh.loops[i].vertex_index].co
            at = (d.x * s, math.hypot(d.y, d.z))
            vs.append(section_v[min(range(len(section)), key=lambda k: math.dist(section[k], at))])
            us.append(math.atan2(d.z, d.y) / math.tau * pitches)
        if max(us) - min(us) > pitches / 2:                       # the face across the seam
            us = [a + pitches if a < 0 else a for a in us]
        for i, a, b in zip(f.loop_indices, us, vs):
            uv.data[i].uv = (a, b)
    mesh.materials[slot] = material(folder)
