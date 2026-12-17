"""Damage decals for the Border Strip kit buildings: procedural alpha-cutout atlas + flat quads in damage clusters.

Use from a building's own module or build script; nothing here needs editing:

    import kit_decals as DC

    def damage(p):                                   # p is a DC.Placer; Blender world metres (NOT plan p)
        p.wall("base_conc", "+y", 32.0, 10.0, 14.0, .16, 1.0)    # name, facing, plane, a0, a1, z0, z1
        p.crack("crack_a", "+y", 32.0, 12.7, 2.4, 1.6, -1.2)     # rooted at the corner (a, z), reaches da, dz
        p.flat("moss", 1.0, 8.0, .3, 2.8, 6.59, turn=0)          # flat on a roof: x0, x1, y0, y1, z

    DC.apply(vis, out_id, WORK, damage)              # instead of VC.apply(vis, out_id); vis = joined visual mesh

facing "+x" "-x" "+y" "-y" = the way the surface looks; plane = its coordinate on that axis; a = the other horizontal
axis (x for +-y, y for +-x). `blender -b -P tools/kit_decals_review.py -- <id> planes` lists a building's wall planes.
Every wall quad is ray-checked over its whole area (flat, same facing, a "tex_*" skin), so it never crosses a window,
frame, door or wall edge; a rejected one is printed and dropped. Common options: mirror=True, vflip=True,
skins=("tex_a", ...) (name prefixes; "" = any), check=False (behind a pipe or other metal that blocks the rays).
Overlapping quads are lifted 6 mm each. Keep a few big clusters with clean wall between, plus rust only under metal.

apply() first runs kit_vcol (calm walls, no streak columns, triangle budget = 8000 minus the decals), then adds one
material tex_kc_decals (glTF alphaMode MASK) with white vertex colour. Collision is never touched.

Atlas names (metres = a good quad size):
  base_brick base_conc   plaster fallen at a wall's foot, flat bottom edge (4 x 1)
  top_brick  top_conc    broken away under a coping, flat top edge (4 x 1)
  blob_brick blob_conc   free-standing hole (2 x 2)
  crack_a crack_b        hairline cracks, use p.crack (2.5 x 1.7)
  drips_w drips_g        dirt streaks under a ledge, for white render / pale green (3 x 1)
  rust_a rust_b          rust under a fixing at the top centre (0.5 x 1.4)
  rust_edge              rust beside a pipe clip on the left edge, mirror=True for the right (0.5 x 1.4)
  moss (dense edge = bottom / v0, 4 x 0.6), felt (roof repair strip, 5 x 1), stain_a stain_b stain_c (dried roof puddles)

Own variants (corrugated rust, rot, peeled paint ...): DC.apply(..., damage, extra={"rot": (256, 192, draw)}) then use
the name like any other. draw(c) paints a DC.Cell of w x h pixels: c.put(mask, rgb), c.disc(), c.stroke(), c.noise(),
pixel grids c.x / c.y, random c.rng; unpainted pixels stay see-through. Ready-made painters to reuse with other colours:
DC.drips(c, three_rgbs), DC.rust(c, k, colours=three_rgbs), DC.sill(c, three_rgbs) (rust under a window sill),
DC.stain(c, rgb), DC.peel(c, shape, brick).
"""
import math
import os
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import kit_vcol as VC

MAT = "tex_kc_decals"
ATLAS = 1024                # atlas width and base height; caller variants are packed underneath
LIFT = 0.012                # metres proud of the surface
LAYER = 0.006               # extra lift per decal already under this one
SAMPLE = 0.07               # spacing of the validation rays (m)

# base atlas rects (x, y from the top, width, height), shaped like the quads they go on so the drawing is not stretched
RECTS = {
    "base_brick": (0, 0, 512, 192), "base_conc": (512, 0, 512, 192),
    "top_brick": (0, 192, 512, 192), "top_conc": (512, 192, 512, 192),
    "blob_brick": (0, 384, 256, 256), "blob_conc": (256, 384, 256, 256),
    "crack_a": (512, 384, 256, 256), "crack_b": (768, 384, 256, 256),           # start at the bottom-left corner
    "drips_w": (0, 640, 320, 256), "drips_g": (320, 640, 320, 256),
    "rust_a": (640, 640, 128, 256), "rust_b": (768, 640, 128, 256),
    "rust_edge": (896, 640, 128, 256),
    "moss": (0, 896, 384, 128), "felt": (384, 896, 256, 128),
    "stain_a": (640, 896, 128, 128), "stain_b": (768, 896, 128, 128), "stain_c": (896, 896, 128, 128),
}


# ---------------------------------------------------------------- painting
def _noise(rng, cu, cv, w, h):
    """Value noise, cu x cv cells over a w x h image, 0..1."""
    g = rng.random((cv, cu))
    y, x = np.meshgrid(np.arange(h) * cv / h, np.arange(w) * cu / w, indexing="ij")
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x1, y1 = (x0 + 1) % cu, (y0 + 1) % cv
    return (g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x1] * fx * (1 - fy) +
            g[y1, x0] * (1 - fx) * fy + g[y1, x1] * fx * fy)


class Cell:
    def __init__(self, rng, w, h):
        self.rng, self.w, self.h = rng, w, h
        self.rgb = np.zeros((h, w, 3))
        self.a = np.zeros((h, w), bool)
        self.y, self.x = np.mgrid[0:h, 0:w].astype(float)

    def noise(self, px, py=None):
        """Noise with features px x py pixels."""
        return _noise(self.rng, max(1, round(self.w / px)), max(1, round(self.h / (py or px))), self.w, self.h)

    def put(self, mask, colour):
        self.rgb[mask] = colour
        self.a |= mask

    def disc(self, x, y, r, colour):
        self.put((self.x - x) ** 2 + (self.y - y) ** 2 <= r * r, colour)

    def stroke(self, pts, widths, colour):
        for (x0, y0), (x1, y1), w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
            d = np.hypot(self.x - x0 - t * dx, self.y - y0 - t * dy)
            self.put(d <= (w0 + (w1 - w0) * t) / 2, colour)


def peel(c, shape, brick):
    """Fallen plaster. shape "base": flat bottom edge, "top": flat top edge, "blob": free. Shows brick or concrete."""
    rng, W, H = c.rng, c.w, c.h
    rough = (c.noise(46) - .5) * .5 + (c.noise(15) - .5) * .22
    if shape == "blob":
        field = 1 - np.hypot((c.x - W / 2) / (W * .43), (c.y - H / 2) / (H * .43)) + rough * 1.3
    else:
        bell = np.clip(1 - np.abs(c.x / W * 2 - 1) ** 3, 0, 1)
        top = H - H * bell * (.5 + .55 * _noise(rng, 5, 1, W, H))
        field = (c.y - top) / (H * .5) + rough * 1.5
    inside = (c.x > 3) & (c.x < W - 4)
    if shape == "blob":
        inside &= (c.y > 3) & (c.y < H - 4)
    hole = (field > .07) & inside
    rim = (field > -.04) & inside & ~hole
    if shape == "top":
        hole, rim = hole[::-1], rim[::-1]
    c.put(rim, (196, 192, 178))                                                     # broken plaster lip
    if brick:
        bw, bh = (46, 18) if shape != "blob" else (42, 15)
        row = (c.y // bh).astype(int)
        col = ((c.x + (row % 2) * (bw // 2)) // bw).astype(int)
        shade = rng.random((19, 23))[row % 19, col % 23]
        face = np.array((134, 88, 70)) + (shade[..., None] - .5) * np.array((60, 36, 28))
        mortar = (c.y % bh < 3) | ((c.x + (row % 2) * (bw // 2)) % bw < 3)
        face[mortar] = (164, 154, 136)
        face += ((c.noise(24) - .5) * 30)[..., None]
        c.rgb[hole] = face[hole]
        c.a |= hole
        c.put(hole & (c.noise(34) > .7), (158, 148, 132))                           # mortar still stuck on the brick
    else:
        c.put(hole, (146, 142, 132))
        c.put(hole & (c.noise(13) > .66), (134, 130, 120))
        c.put(hole & (c.noise(9) > .76), (160, 156, 146))
    shadow = hole & ~np.roll(hole, 8, 0)                                            # the plaster thickness shades the top
    c.rgb[shadow] *= .55
    ys, xs = np.nonzero(rim)
    for i in rng.integers(0, len(xs), 16):                                          # loose chips round the edge
        x, y = xs[i] + rng.uniform(-16, 16), ys[i] + rng.uniform(-16, 16)
        if 8 < x < W - 8 and 8 < y < H - 8:
            c.disc(x, y, rng.uniform(2, 5.5), (160, 152, 136))


def _zigzag(rng, start, end, steps, amp):
    (x0, y0), (x1, y1) = start, end
    length = math.hypot(x1 - x0, y1 - y0)
    nx, ny = (y0 - y1) / length, (x1 - x0) / length
    pts = []
    for i, t in enumerate([0.0, *np.sort(rng.random(steps)), 1.0]):
        off = rng.uniform(-amp, amp) if 0 < i <= steps else 0.0
        pts.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
    return pts


def crack(c, start, end):
    """A hairline from a window corner: one stepped path tapering 3.4 to 1.5 px and a single short offshoot."""
    rng = c.rng
    size = math.hypot(end[0] - start[0], end[1] - start[1])
    main = _zigzag(rng, start, end, 16, size * .028)
    x, y = main[8]
    ang = math.atan2(end[1] - start[1], end[0] - start[0]) + .6
    tip = (min(c.w - 4, x + math.cos(ang) * size * .2), min(c.h - 4, max(4, y + math.sin(ang) * size * .2)))
    for pts, w0, w1 in ((main, 3.4, 1.5), (_zigzag(rng, (x, y), tip, 5, size * .015), 2.2, 1.4)):
        c.stroke(pts, np.linspace(w0, w1, len(pts)), (134, 124, 108))
    c.stroke(main[:4], [4.5, 4.0, 3.5, 3.0], (118, 108, 94))                     # widest at the corner it starts from


def drips(c, colours):
    """A dirty water wash under a ledge: wide overlapping runs that break into hairlines. Use colours close to the wall."""
    rng, W, H = c.rng, c.w, c.h
    grain = _noise(rng, W // 3, H // 28, W, H)                  # vertical hairs, so a fading run frays instead of pointing
    for i, x in enumerate(np.linspace(30, W - 30, 15) + rng.uniform(-12, 12, 15)):
        length = max(14, rng.uniform(0, 1) ** 1.6 * (H - 6))
        half = rng.uniform(7, 17)
        d = np.abs(c.x - x - (c.noise(10, 50) - .5) * 8) / half
        density = np.clip(1 - c.y / length, 0, 1) ** .45 * np.clip(1.35 - d * d, 0, 1)
        c.put((c.x > 2) & (c.x < W - 3) & (grain < density * .92), colours[i % len(colours)])


def rust(c, k, edge=False, colours=((152, 86, 44), (116, 62, 34), (170, 108, 64))):
    """Rust bleeding from a metal fixing just above (edge: the fixing is on the left edge, a pipe clip)."""
    rng, W, H = c.rng, c.w, c.h
    cx = 6 if edge else W / 2
    blot = np.hypot((c.x - cx) / (W * (.55 if edge else .34)), (c.y - 14) / (44 if edge else 18)) + (c.noise(20) - .5) * .9
    c.put((blot < 1.0) & (c.y > 1), colours[1])
    for i in range(11 + k * 2):
        x = abs(rng.normal(0, W * .24)) + 6 if edge else W / 2 + rng.uniform(-W * .3, W * .3)
        length = rng.uniform(.4, 1.0) * (H - 6) * (1 - .45 * min(1, abs(x - cx) / (W * .8)))
        pts = [(min(W - 6, x) + rng.uniform(-1.5, 1.5), y) for y in np.linspace(rng.uniform(4, 16), max(50, length), 7)]
        c.stroke(pts, np.linspace(rng.uniform(10, 24), 5, 7), colours[i % 3])
    c.a &= ~(c.noise(5, 10) > 1.08 - .5 * c.y / H)
    if edge:                                        # starts at the clip and drops away from it: no flat top beside the pipe
        c.a &= c.y > 2 + .75 * c.x + (c.noise(12) - .5) * 16


def sill(c, colours=((146, 100, 66), (124, 84, 58), (160, 118, 82))):
    """Rust runs under a window sill: narrow streaks, heaviest below the two ends (bar fixings)."""
    rng, W, H = c.rng, c.w, c.h
    for i in range(9):
        end = i < 6
        x = W * (.12 if i % 2 else .88) + rng.normal(0, W * .05) if end else W * rng.uniform(.25, .75)
        x = min(W - 9, max(9, x))
        length = rng.uniform(.45, 1.0) * (H - 6) * (1 if end else .5)
        pts = [(x + rng.uniform(-1.5, 1.5), y) for y in np.linspace(1, length, 6)]
        c.stroke(pts, np.linspace(rng.uniform(7, 14), 3.5, 6), colours[i % 3])
    c.a &= ~(c.noise(4, 14) > 1.06 - .55 * c.y / H)


def moss(c):
    """A low crust of moss and dirt: ragged solid core along the bottom edge, speckles above it."""
    rng, W, H = c.rng, c.w, c.h
    bell = np.clip(1 - np.abs(c.x / W * 2 - 1) ** 5, 0, 1)
    top = H - 6 - bell * (H * .08 + H * .5 * _noise(rng, 9, 1, W, H) ** 2 + 30 * (c.noise(14) - .5))
    core = (c.y > top) & (c.y < H - 5) & (bell > .05)
    c.put(core, (90, 84, 62))
    c.put(core & (c.noise(18) > .42), (76, 92, 50))
    c.put(core & (c.noise(8) > .66), (112, 122, 68))
    for colour, n, r in (((98, 90, 70), 220, 5), ((78, 94, 50), 300, 4.5), ((122, 132, 76), 110, 3.5)):
        for _ in range(n):
            x = int(W / 2 + max(-1, min(1, rng.normal(0, .5))) * (W / 2 - 12))
            y = min(H - 7, top[0, x] + rng.normal(6, 14))
            if y > 6:
                c.disc(x, y, rng.uniform(.45, 1.0) * r, colour)


def felt(c):
    """A roofing felt repair strip (long side along u), darker than the roof so it reads from the air."""
    W, H = c.w, c.h
    wob = (c.noise(60) - .5) * 5
    outer = (c.x + wob > 5) & (c.x + wob < W - 5) & (c.y + wob > 8) & (c.y + wob < H - 8)
    inner = (c.x + wob > 12) & (c.x + wob < W - 12) & (c.y + wob > 16) & (c.y + wob < H - 16)
    c.put(outer, (52, 56, 56))
    c.put(inner, (78, 82, 80))
    c.put(inner & (c.noise(30, 14) > .62), (90, 94, 90))
    c.put(inner & (np.abs(c.x - W * .57 - wob) < 3), (58, 62, 62))


def stain(c, colour=(100, 105, 101)):
    """A dried puddle on a roof: a few merged lobes with a stippled edge, no outline. Every call is a different shape."""
    rng, W, H = c.rng, c.w, c.h
    f = np.full((H, W), 9.0)
    for i in range(int(rng.integers(3, 6))):
        grow = 1.0 if i else 1.5
        x = W / 2 + (rng.uniform(-.24, .24) * W if i else 0)
        y = H / 2 + (rng.uniform(-.24, .24) * H if i else 0)
        f = np.minimum(f, np.hypot((c.x - x) / (rng.uniform(.15, .29) * W * grow), (c.y - y) / (rng.uniform(.13, .26) * H * grow)))
    f += (c.noise(W / 4) - .5) * .6 + (c.noise(W / 11) - .5) * .35
    f[(c.x < 3) | (c.x > W - 4) | (c.y < 3) | (c.y > H - 4)] = 9
    c.put(f < .9 + (c.noise(4) - .5) * 1.0, colour)
    c.put((f < .6) & (c.noise(W / 3) > .52), [v - 7 for v in colour])


PAINT = {
    "base_brick": lambda c: peel(c, "base", True), "base_conc": lambda c: peel(c, "base", False),
    "top_brick": lambda c: peel(c, "top", True), "top_conc": lambda c: peel(c, "top", False),
    "blob_brick": lambda c: peel(c, "blob", True), "blob_conc": lambda c: peel(c, "blob", False),
    "crack_a": lambda c: crack(c, (1, c.h - 2), (c.w * .9, c.h * .12)),
    "crack_b": lambda c: crack(c, (1, c.h - 2), (c.w * .86, c.h * .3)),
    "drips_w": lambda c: drips(c, ((188, 183, 168), (196, 191, 176), (179, 174, 159))),
    "drips_g": lambda c: drips(c, ((146, 176, 150), (152, 182, 156), (139, 168, 143))),
    "rust_a": lambda c: rust(c, 0), "rust_b": lambda c: rust(c, 1), "rust_edge": lambda c: rust(c, 1, edge=True),
    "moss": moss, "felt": felt, "stain_a": stain, "stain_b": stain, "stain_c": stain,
}


def _pack(extra):
    """Base rects plus the caller's variants in shelves underneath: ({name: rect}, {name: painter}, atlas height)."""
    rects, paint = dict(RECTS), dict(PAINT)
    x, y, row = 0, ATLAS, 0
    for name, (w, h, draw) in extra.items():
        assert name not in rects and w <= ATLAS, f"bad decal variant {name}"
        if x + w > ATLAS:
            x, y, row = 0, y + row, 0
        rects[name], paint[name] = (x, y, w, h), draw
        x, row = x + w, max(row, h)
    return rects, paint, -(-(y + row) // 256) * 256


def atlas(folder, seed, rects, paint, height):
    rng = np.random.default_rng(seed)
    img = np.zeros((height, ATLAS, 4))
    for name, (x, y, w, h) in rects.items():
        c = Cell(rng, w, h)
        paint[name](c)
        c.rgb += ((c.noise(4) - .5) * 20 + (c.noise(28) - .5) * 14)[..., None]     # grain
        c.rgb[~c.a] = c.rgb[c.a].mean(axis=0)                # bleed: no dark fringe in the mipmaps
        tile = img[y:y + h, x:x + w]
        tile[..., :3] = np.clip(c.rgb / 255, 0, 1)
        tile[..., 3] = c.a
    out = bpy.data.images.new(MAT, ATLAS, height, alpha=True)
    out.pixels = img[::-1].astype(np.float32).ravel().tolist()
    os.makedirs(folder, exist_ok=True)
    out.filepath_raw, out.file_format = os.path.join(folder, MAT + ".png"), "PNG"
    out.save()
    out.pack()
    return out


def material(image):
    """Image colour + alpha through (alpha > 0.5): the glTF exporter writes that as alphaMode MASK."""
    m = bpy.data.materials.new(MAT)
    m.use_nodes = True
    m.use_backface_culling = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.9
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    clip = nodes.new("ShaderNodeMath")
    clip.operation = "GREATER_THAN"
    clip.inputs[1].default_value = 0.5
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    links.new(tex.outputs["Alpha"], clip.inputs[0])
    links.new(clip.outputs[0], shader.inputs["Alpha"])
    return m


# ---------------------------------------------------------------- placement
class Placer:
    def __init__(self, mesh, names):
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.normal_update()
        self.tree = BVHTree.FromBMesh(bm)
        self.skin = [mesh.materials[f.material_index].name for f in bm.faces]
        bm.free()
        self.names = names
        self.quads = []          # (centre, n, u, v, w, h, atlas name, mirror, vflip, lift)
        self.rejected = []

    def valid(self, c, n, u, v, w, h, skins):
        nu, nv = max(2, math.ceil(w / SAMPLE)), max(2, math.ceil(h / SAMPLE))
        for i in range(nu + 1):
            for j in range(nv + 1):
                p = c + u * ((i / nu - .5) * w) + v * ((j / nv - .5) * h)
                hit, hn, idx, dist = self.tree.ray_cast(p + n * .35, -n, .5)
                if hit is None or abs(dist - .35) > .004 or hn.dot(n) < .99 or not self.skin[idx].startswith(skins):
                    return False
        return True

    def add(self, c, n, u, v, w, h, name, mirror=False, vflip=False, skins="tex_", check=True):
        assert name in self.names, f"unknown decal {name}"
        if check and not self.valid(c, n, u, v, w, h, skins):
            self.rejected.append((name, [round(x, 2) for x in c], round(w, 2), round(h, 2)))
            return
        under = [q[9] for q in self.quads
                 if q[1].dot(n) > .99 and abs((q[0] - c).dot(n)) < .001
                 and abs((q[0] - c).dot(u)) < (w + abs(q[2].dot(u)) * q[4] + abs(q[3].dot(u)) * q[5]) / 2
                 and abs((q[0] - c).dot(v)) < (h + abs(q[2].dot(v)) * q[4] + abs(q[3].dot(v)) * q[5]) / 2]
        lift = max(under) + LAYER if under else LIFT
        self.quads.append((c, n, u, v, w, h, name, mirror, vflip, lift))

    def wall(self, name, face, plane, a0, a1, z0, z1, **kw):
        """A decal on the wall that looks towards `face` at coordinate `plane`; a0..a1 along the wall, z0..z1 up."""
        sign = 1 if face[0] == "+" else -1
        along_x = face[1] == "y"
        n = Vector((0, sign, 0)) if along_x else Vector((sign, 0, 0))
        a, z = (a0 + a1) / 2, (z0 + z1) / 2
        c = Vector((a, plane, z)) if along_x else Vector((plane, a, z))
        v = Vector((0, 0, 1))
        self.add(c, n, v.cross(n), v, a1 - a0, z1 - z0, name, **kw)

    def crack(self, name, face, plane, a, z, da, dz, **kw):
        """A crack rooted at the corner (a, z), reaching da along the wall and dz up (negative = down)."""
        u_runs_with_a = face in ("-y", "+x")
        self.wall(name, face, plane, min(a, a + da), max(a, a + da), min(z, z + dz), max(z, z + dz),
                  mirror=(da > 0) != u_runs_with_a, vflip=dz < 0, **kw)

    def flat(self, name, x0, x1, y0, y1, z, turn=0, **kw):
        """A decal on a flat roof at height z; turn = quarter turns of its u axis from +X (moss: dense edge is v0)."""
        u = Vector([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)][turn])
        n = Vector((0, 0, 1))
        w, h = (x1 - x0, y1 - y0) if turn % 2 == 0 else (y1 - y0, x1 - x0)
        self.add(Vector(((x0 + x1) / 2, (y0 + y1) / 2, z)), n, u, n.cross(u), w, h, name, **kw)


def apply(ob, seed, folder, layout, extra=None, verbose=True, **vcol):
    """Vertex colour + the decal quads of layout(placer) on the visual mesh `ob`. Returns the number of decals.
    extra: {name: (width_px, height_px, draw(cell))}. vcol: overrides for kit_vcol.apply."""
    assert not ob.name.endswith("-colonly")
    rects, paint, height = _pack(extra or {})
    placer = Placer(ob.data, rects)
    layout(placer)
    options = dict(streaks=False, calm_walls=True, max_tris=VC.MAX_TRIS)
    options.update(vcol)
    options["max_tris"] -= 2 * len(placer.quads)
    VC.apply(ob, seed, **options)

    mesh = ob.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    slot = len(mesh.materials)
    image = atlas(os.path.join(folder, "decals", ob.name),
                  zlib.crc32(f"{seed}:decals".encode()) & 0x7FFFFFFF, rects, paint, height)
    mesh.materials.append(material(image))
    uvl = bm.loops.layers.uv["UVMap"]
    col = bm.loops.layers.float_color["Col"]
    for c, n, u, v, w, h, name, mirror, vflip, lift in placer.quads:
        c = c + n * lift
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        f = bm.faces.new([bm.verts.new(c + u * (sx * w / 2) + v * (sy * h / 2)) for sx, sy in corners])
        f.material_index = slot
        f.smooth = False
        x, y, cw, ch = rects[name]
        u0, u1 = (x + 1.5) / ATLAS, (x + cw - 1.5) / ATLAS
        v0, v1 = 1 - (y + ch - 1.5) / height, 1 - (y + 1.5) / height
        if mirror:
            u0, u1 = u1, u0
        if vflip:
            v0, v1 = v1, v0
        for loop, (sx, sy) in zip(f.loops, corners):
            loop[uvl].uv = (u0 if sx < 0 else u1, v0 if sy < 0 else v1)
            loop[col] = (1, 1, 1, 1)
    bm.to_mesh(mesh)
    bm.free()
    mesh.color_attributes.active_color = mesh.color_attributes["Col"]
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Col")
    mesh.update()
    mesh.calc_loop_triangles()
    if verbose:
        print("KITDECALS", ob.name, "decals", len(placer.quads), "tris", len(mesh.loop_triangles),
              "max lift", round(max((q[9] for q in placer.quads), default=0), 3), "rejected", len(placer.rejected))
        for r in placer.rejected:
            print("KITDECALS rejected", r)
    if len(mesh.loop_triangles) > VC.MAX_TRIS:
        print("KITDECALS WARNING over", VC.MAX_TRIS, "tris")
    return len(placer.quads)
