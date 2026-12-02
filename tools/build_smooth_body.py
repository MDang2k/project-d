"""Builds the smooth-limbed Allied character (design doc art/character-rebuild-design.md).

    blender -b assets/source/characters/outfit_allied_solidify.blend --python-exit-code 1 \
        --python tools/build_smooth_body.py

Writes assets/source/characters/smooth_allied.blend: today's rig with its joints moved to the reference proportions
and the body in flat colours. The head's pixel art is
assets/source/characters/head_allied.png. Rebuilding overwrites hand edits in that file.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT = os.getcwd()
CHARACTERS = os.path.join(ROOT, "assets", "source", "characters")
SHAPE = os.path.join(ROOT, "tools", "smooth_allied_shape.json")  # the designer's shaping (tools/carry_shape.py)
UNIFORM_PICTURE = os.path.join(CHARACTERS, "uniform_allied.png")  # painted by tools/paint_uniform.py
HEAD_PICTURE = os.path.join(CHARACTERS, "head_allied.png")  # pixel art, edit it in any paint program

# the reference proportions (design doc, "Revision: match the reference"), metres, Blender axes, +X side
CENTRE_Y = -0.06
SHOULDER = Vector((.27, CENTRE_Y, 1.37))
ARM_DIRECTION = Vector((.2925, 0, -.9563)).normalized()  # today's A-pose
UPPER_ARM_LENGTH, FOREARM_LENGTH, HAND_LENGTH = .33, .29, .19
HIP_X = .11
HEAD_WIDTH = .27

# cross-section half sizes (across, front to back)
UPPER_ARM = (.078, .082)
FOREARM = (.070, .074)
WRIST = (.058, .064)
HAND = (.065, .050)  # across (pinky to index), thick


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    mat.diffuse_color = (*rgb, 1)
    return mat


def section(a, b):
    """A box with chamfered corners: 8 corners as (across, deep) offsets, going round."""
    return [(a, .8 * b), (.8 * a, b), (-.8 * a, b), (-a, .8 * b), (-a, -.8 * b), (-.8 * a, -b), (.8 * a, -b),
            (a, -.8 * b)]


def finish(name, rig, collection, bm, weights, mat):
    """A bmesh and its per-vertex {bone: weight} as a skinned object."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.verts.index_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.set_sharp_from_angle(angle=math.radians(30))
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = rig
    groups = {}
    for index, weighting in enumerate(weights):
        for bone, weight in weighting.items():
            if weight <= 0:
                continue
            group = groups.get(bone) or groups.setdefault(bone, obj.vertex_groups.new(name=bone))
            group.add([index], weight, "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = rig
    return obj


def matched(hole, ring):
    """The hole's points, started and turned to run alongside the ring's, so the join does not twist."""
    turns = ([hole[(start + step * i) % len(hole)] for i in range(len(hole))]
             for start in range(len(hole)) for step in (1, -1))
    return min(turns, key=lambda turn: sum((point - corner).length for (point, _), corner in zip(turn, ring)))


def limb(name, rig, collection, rings, mat, hole=None, open_end=False):
    """A skinned tube. rings: (centre, across axis, deep axis, (a, b), {bone: weight}). Closed at both ends, or
    joined at its start to a hole of 8 (point, {bone: weight}), whose points and weights it repeats. With open_end the
    last ring stays open; either way it is returned in the same form, for the next part to join to."""
    corners = [([centre + across * x + deep * y for x, y in section(*size)], [weighting] * 8)
               for centre, across, deep, size, weighting in rings]
    if hole:
        turned = matched(hole, corners[0][0])
        corners.insert(0, ([point for point, _ in turned], [weighting for _, weighting in turned]))
    rim = [(point.copy(), weighting) for point, weighting in zip(*corners[-1])]
    bm = bmesh.new()
    loops, weights = [], []
    for points, weighting in corners:
        loops.append([bm.verts.new(point) for point in points])
        weights += weighting
    for lower, upper in zip(loops, loops[1:]):
        for i in range(8):
            bm.faces.new((lower[i], lower[(i + 1) % 8], upper[(i + 1) % 8], upper[i]))
    if not hole:
        bm.faces.new(loops[0])
    if not open_end:
        bm.faces.new(loops[-1])
    finish(name, rig, collection, bm, weights, mat)
    return rim


def upright(name, rig, collection, x, rings, mat, **join):
    """A tube standing on the world axes. rings: (z, y, (half width, half depth), {bone: weight})."""
    across, deep = Vector((1, 0, 0)), Vector((0, 1, 0))
    return limb(name, rig, collection, [(Vector((x, y, z)), across, deep, size, w) for z, y, size, w in rings], mat,
                **join)


# the torso's levels: height, half width, half depth, weights
TORSO = [
    (.76, .215, .120, {"Hips": 1}),
    (.79, .213, .119, {"Hips": .9, "Spine": .1}),
    (.85, .208, .118, {"Hips": .5, "Spine": .5}),
    (.91, .200, .116, {"Hips": .1, "Spine": .9}),
    (1.09, .208, .120, {"Spine": .9, "Chest": .1}),
    (1.15, .216, .125, {"Spine": .5, "Chest": .5}),
    (1.21, .220, .128, {"Spine": .1, "Chest": .9}),
    (1.27, .220, .126, {"Chest": 1}),
    (1.34, .220, .125, {"Chest": 1}),
    (1.45, .235, .123, {"Chest": 1}),  # square shoulders, almost level with the collar
    (1.465, .150, .100, {"Chest": 1}),
]
ARMHOLE = (7, 8, 9)  # the TORSO levels each arm grows out of
CROTCH = .735


def torso(rig, collection, mat):
    """Hips to the top of the shoulders, blended at the Spine and Chest joints, open where the arms and legs grow out
    of it. Returns the four holes ("arm_L", "leg_L", ...), each 8 (point, weights), for limb() to join to."""
    bm = bmesh.new()
    weights = []

    def vert(point, weighting):
        weights.append(weighting)
        return bm.verts.new(point)

    levels = [[vert(Vector((x, CENTRE_Y + y, z)), w) for x, y in section(a, b)] for z, a, b, w in TORSO]
    # extra points on some edges: {(level, edge): vertex between corners edge and edge + 1}
    middles = {}
    low, middle, high = ARMHOLE
    for level, edge in [(0, 1), (0, 3), (0, 5), (0, 7), (low, 3), (low, 7), (high, 3), (high, 7)]:
        a, b = levels[level][edge], levels[level][(edge + 1) % 8]
        middles[level, edge] = vert((a.co + b.co) / 2, TORSO[level][3])
    crotch = vert(Vector((0, CENTRE_Y, CROTCH)), TORSO[0][3])
    for k, (lower, upper) in enumerate(zip(levels, levels[1:])):
        for i in range(8):
            if i in (3, 7) and low <= k < high:
                continue  # the armhole
            j = (i + 1) % 8
            face = [lower[i]]
            if (k, i) in middles:
                face.append(middles[k, i])
            face += [lower[j], upper[j]]
            if (k + 1, i) in middles:
                face.append(middles[k + 1, i])
            face.append(upper[i])
            bm.faces.new(face)
    bm.faces.new(levels[-1])

    def side(edge, back, front):
        return [levels[low][back], middles[low, edge], levels[low][front], levels[middle][front],
                levels[high][front], middles[high, edge], levels[high][back], levels[middle][back]]

    p = levels[0]
    holes = {
        "arm_R": side(7, 7, 0),
        "arm_L": side(3, 4, 3),
        "leg_L": [middles[0, 1], p[2], p[3], middles[0, 3], p[4], p[5], middles[0, 5], crotch],
        "leg_R": [middles[0, 5], p[6], p[7], middles[0, 7], p[0], p[1], middles[0, 1], crotch],
    }
    bm.verts.index_update()
    holes = {name: [(v.co.copy(), weights[v.index]) for v in loop] for name, loop in holes.items()}
    finish("Body_Torso", rig, collection, bm, weights, mat)
    return holes


def leg(rig, collection, side, mat, hole):
    """Torso to above the ankle, blended at the hip and knee. Returns the open rim the boot continues from."""
    t, s = "Thigh_" + side, "Shin_" + side
    x, across, deep = rig.data.bones[t].head_local.x, Vector((1, 0, 0)), Vector((0, 1, 0))
    rings = [
        (.69, (.104, .110), {"Hips": .2, t: .8}),
        (.54, (.101, .108), {t: .9, s: .1}),
        (.47, (.097, .104), {t: .5, s: .5}),
        (.40, (.095, .101), {t: .1, s: .9}),
        (.20, (.092, .098), {s: 1}),  # trousers bloused over the boot
    ]
    return limb("Body_Leg_" + side, rig, collection,
                [(Vector((x, CENTRE_Y, z)), across, deep, size, w) for z, size, w in rings], mat, hole, open_end=True)


def boot(rig, collection, side, mat, hole):
    """The foot, grown out of the trouser leg and blended at the ankle."""
    f, s = "Foot_" + side, "Shin_" + side
    upright("Body_Boot_" + side, rig, collection, rig.data.bones[f].head_local.x, [
        (.185, -.063, (.082, .095), {s: 1}),
        (.14, -.052, (.084, .103), {s: .8, f: .2}),
        (.115, -.046, (.085, .108), {s: .5, f: .5}),
        (.08, -.011, (.085, .145), {s: .1, f: .9}),
        (0, -.011, (.085, .145), {f: 1}),
    ], mat, hole=hole)


def arm(rig, collection, side, mat, hole):
    """Torso to wrist as one surface: blended at the shoulder, elbow and wrist. Returns the
    open rim the hand continues from."""
    upper, fore = rig.data.bones["Arm_" + side], rig.data.bones["Forearm_" + side]
    shoulder, elbow, wrist = upper.head_local, fore.head_local, fore.tail_local
    across = upper.matrix_local.col[0].to_3d().normalized()
    deep = upper.matrix_local.col[2].to_3d().normalized()
    upper_dir, fore_dir = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
    length = (wrist - elbow).length
    a, f, h = "Arm_" + side, "Forearm_" + side, "Hand_" + side
    middle = tuple((u + v) / 2 for u, v in zip(UPPER_ARM, FOREARM))

    def taper(share):
        return tuple(u + (v - u) * share for u, v in zip(FOREARM, WRIST))

    outward = Vector((shoulder.x, 0, 0)).normalized()
    outward = (outward - upper_dir * outward.dot(upper_dir)).normalized()
    rings = [
        # the round of the shoulder, half with the chest: nudged out so its inner side stays clear of the torso
        (shoulder + upper_dir * .02 + outward * .008, (.073, UPPER_ARM[1]), {"Chest": .5, a: .5}),
        (shoulder + upper_dir * .10, UPPER_ARM, {a: 1}),
        (elbow - upper_dir * .07, UPPER_ARM, {a: .9, f: .1}),
        (elbow, middle, {a: .5, f: .5}),
        (elbow + fore_dir * .07, FOREARM, {a: .1, f: .9}),
        (elbow + fore_dir * length * .4, FOREARM, {f: 1}),
        (elbow + fore_dir * length * .6, taper(.35), {f: 1}),
        (elbow + fore_dir * length * .8, taper(.7), {f: 1}),
        # loops close together at the wrist, so the hand bends and rolls on a soft joint
        (wrist - fore_dir * .035, taper(.95), {f: 1}),
        (wrist - fore_dir * .015, WRIST, {f: .8, h: .2}),
        (wrist, WRIST, {f: .5, h: .5}),
    ]
    return limb("Body_Arm_" + side, rig, collection, [(c, across, deep, s, w) for c, s, w in rings], mat, hole,
                open_end=True)


def hand(rig, collection, side, mat, hole):
    """A block grown out of the wrist: 17 cm long, 13 across (front to back), 10 thick."""
    bone = rig.data.bones["Hand_" + side]
    along = (bone.tail_local - bone.head_local).normalized()
    across = Vector((0, 1, 0))
    thick = along.cross(across).normalized()
    own, forearm = "Hand_" + side, "Forearm_" + side
    rings = [
        (.015, .94, {forearm: .2, own: .8}),
        (.035, 1, {own: 1}),
        (.15, 1, {own: 1}),
        (.17, .87, {own: 1}),
    ]
    limb("Body_Hand_" + side, rig, collection,
         [(bone.head_local + along * d, across, thick, (HAND[0] * k, HAND[1] * k), w) for d, k, w in rings], mat, hole)


def neck(rig, collection, mat):
    return upright("Body_Neck", rig, collection, 0, [
        (1.43, CENTRE_Y, (.086, .086), {"Neck": 1}),
        (1.52, CENTRE_Y, (.072, .072), {"Neck": 1}),
    ], mat)


def edit_mode(rig):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")


def place_joints(rig):
    """Moves the arm and leg joints to the reference proportions. Heights of hips, knees and head do not change."""
    edit_mode(rig)
    bones = rig.data.edit_bones
    to_rig = rig.matrix_world.inverted()

    def put(name, head, tail):
        bones[name].head, bones[name].tail = to_rig @ head, to_rig @ tail

    for side, sign in (("L", -1), ("R", 1)):
        def mirrored(v):
            return Vector((v[0] * sign, v[1], v[2]))

        shoulder = mirrored(SHOULDER)
        direction = mirrored(ARM_DIRECTION)
        elbow = shoulder + direction * UPPER_ARM_LENGTH
        wrist = elbow + direction * FOREARM_LENGTH
        put("Shoulder_" + side, Vector((0, CENTRE_Y, 1.40)), shoulder)
        put("Arm_" + side, shoulder, elbow)
        put("Forearm_" + side, elbow, wrist)
        put("Hand_" + side, wrist, wrist + direction * HAND_LENGTH)
        x = HIP_X * sign
        put("Thigh_" + side, Vector((x, CENTRE_Y, .8)), Vector((x, CENTRE_Y, .47)))
        put("Shin_" + side, Vector((x, CENTRE_Y, .47)), Vector((x, CENTRE_Y, .105)))
        put("Foot_" + side, Vector((x, CENTRE_Y, .105)), Vector((x + .002 * sign, .115, .06)))
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


# the head's picture: four 24 px wide pictures side by side, each 28 rows from crown to chin: face, side (back of
# the head on its left), back of the head, hair from above (forehead at the top)
REGION, ROWS = 24, 28
FACE, SIDE, BACK, HAIR = 0, 24, 48, 72
ATLAS = 96
CHIN, CROWN = 1.50, 1.80
HEAD_HALF = (HEAD_WIDTH / 2, .130)  # half width, half depth
# height, half width, half depth, y shift
SKULL = [(CHIN, .108, .108, 0), (1.535, *HEAD_HALF, 0), (1.765, *HEAD_HALF, 0), (CROWN, .108, .105, 0)]


def texel(column, row):
    return (column / ATLAS, 1 - row / ROWS)


def painted(point, view):
    """Where a point of the head lands on the atlas, seen from the front, a side, the back or above."""
    x, y, z = point.x, point.y - CENTRE_Y, point.z
    half, deep = HEAD_HALF
    across = {FACE: (half - x) / (2 * half), BACK: (x + half) / (2 * half),
              SIDE: (y + .8 * deep) / (1.6 * deep), HAIR: (x + half) / (2 * half)}[view]
    down = (deep - y) / (2 * deep) if view == HAIR else (CROWN - z) / (CROWN - CHIN)
    inside = lambda share, size: min(max(share * size, .05), size - .05)
    return texel(view + inside(across, REGION), inside(down, ROWS))


def textured_loft(bm, uv, rings, view_of, cap_views):
    """Chamfered rings joined and capped, every face projected onto the atlas picture its side belongs to."""
    loops = [[bm.verts.new(Vector((x, CENTRE_Y + shift + y, z))) for x, y in section(a, b)]
             for z, a, b, shift in rings]
    faces = [([low[i], low[(i + 1) % 8], high[(i + 1) % 8], high[i]], view_of[i])
             for low, high in zip(loops, loops[1:]) for i in range(8)]
    faces += [(loops[0], cap_views[0]), (loops[-1], cap_views[1])]
    for verts, view in faces:
        for loop in bm.faces.new(verts).loops:
            # a single texel of beard under the chin
            loop[uv].uv = painted(loop.vert.co, view) if view is not None else texel(FACE + 12.5, 26.5)


def textured_box(bm, uv, centre, size, view):
    """A small block (an ear) that shows the part of the picture it stands in front of."""
    made = bmesh.ops.create_cube(bm, size=1)["verts"]
    for v in made:
        v.co = Vector(centre) + Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    for face in {f for v in made for f in v.link_faces}:
        for loop in face.loops:
            loop[uv].uv = painted(loop.vert.co, view)


def picture_material(name, path):
    """A material showing pixel art with hard pixel edges, the picture packed into the .blend."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(path)
    node.image.pack()
    node.interpolation = "Closest"
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.9
    mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    mat.node_tree.nodes.active = node  # what solid view's "Texture" shading shows
    return mat


def head(rig, collection):
    """A chamfered box with ears; face, nose and hair are painted on (designer: no nose bump or hair layer)."""
    mat = picture_material("head_allied", HEAD_PICTURE)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # section edges 0..2 face forward, 3 and 7 are the sides, 4..6 the back
    views = [FACE, FACE, FACE, SIDE, BACK, BACK, BACK, SIDE]
    textured_loft(bm, uv, SKULL, views, (None, HAIR))
    for sign in (-1, 1):
        textured_box(bm, uv, (sign * (HEAD_HALF[0] + .004), CENTRE_Y - .008, 1.626), (.012, .045, .058), SIDE)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("HeadMesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    o = bpy.data.objects.new("HeadMesh", mesh)
    collection.objects.link(o)
    o.parent = rig
    o.vertex_groups.new(name="Head").add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    o.modifiers.new("Armature", "ARMATURE").object = rig


def fit_wrists(rig, collection):
    """Puts the wrist joints (and the hand bone) where the shaped arm's wrist ring ended up, so a
    shortened or lengthened forearm still bends and turns at the wrist."""
    fits = {}
    for side in ("L", "R"):
        shoulder = rig.data.bones["Arm_" + side].head_local.copy()
        elbow = rig.data.bones["Forearm_" + side].head_local.copy()
        direction = (rig.data.bones["Forearm_" + side].tail_local - shoulder).normalized()
        rim = [v.co for v in collection.objects["Body_Arm_" + side].data.vertices][-8:]
        wrist = shoulder + direction * (sum(rim, Vector()) / 8 - shoulder).dot(direction)
        tip = max((v.co - wrist).dot(direction) for v in collection.objects["Body_Hand_" + side].data.vertices)
        fits[side] = (elbow, wrist, wrist + direction * tip * HAND_LENGTH / .17)
    edit_mode(rig)
    to_rig = rig.matrix_world.inverted()
    for side, (elbow, wrist, tip) in fits.items():
        forearm, hand_bone = (rig.data.edit_bones[n + side] for n in ("Forearm_", "Hand_"))
        forearm.tail = to_rig @ wrist
        hand_bone.head, hand_bone.tail = to_rig @ wrist, to_rig @ tip
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def shape(meshes):
    """Moves the vertices the designer shaped by hand. Every entry must still find its vertex, so a change to the
    numbers above cannot silently drop the shaping."""
    moves = [(Vector(was), Vector(now)) for was, now in json.load(open(SHAPE))]
    used = set()
    for o in meshes:
        for vertex in o.data.vertices:
            for index, (was, now) in enumerate(moves):
                if (vertex.co - was).length < 1e-3:
                    vertex.co = now
                    used.add(index)
                    break
        o.data.update()
    lost = [tuple(moves[i][0]) for i in range(len(moves)) if i not in used]
    assert not lost, f"{len(lost)} shaped vertices no longer exist, first at {lost[0]}"


def build():
    rig = bpy.data.objects["Rig"]
    if rig.animation_data:
        rig.animation_data.action = None
    for pose_bone in rig.pose.bones:
        pose_bone.matrix_basis.identity()
    rig.hide_viewport = False
    rig.hide_set(False)
    bpy.context.view_layer.update()
    # only the rig is kept
    for o in list(bpy.data.objects):
        if o != rig:
            bpy.data.objects.remove(o)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    if rig.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(rig)
    place_joints(rig)

    body = bpy.data.collections.new("Body")
    bpy.context.scene.collection.children.link(body)
    # the uniform picture replaces these on every part but the neck, at the end
    jacket = material("body_jacket", (.16, .17, .08))
    trousers = material("body_trousers", (.11, .12, .06))
    gloves = material("body_gloves", (.018, .018, .016))
    boots = material("body_boots", (.15, .09, .045))
    skin = material("skin_flat", (.644, .323, .188))  # the face texture's skin (210, 154, 120)
    head(rig, body)
    holes = torso(rig, body, jacket)
    neck(rig, body, skin)
    for side in ("L", "R"):
        wrist = arm(rig, body, side, jacket, holes["arm_" + side])
        hand(rig, body, side, gloves, wrist)
        ankle = leg(rig, body, side, trousers, holes["leg_" + side])
        boot(rig, body, side, boots, ankle)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from uniform_layout import parts, unwrap  # noqa: E402
    uniform = picture_material("uniform_allied", UNIFORM_PICTURE)
    for name, part in parts().items():
        o = body.objects[name]
        unwrap(o, part)  # before shaping, so the uniform stays on its vertices however they are moved
        o.data.materials[0] = uniform
    shape([o for o in body.objects if o.type == "MESH"])
    fit_wrists(rig, body)
    # the import leaves a helper collection behind; the bones stay thin and behind the mesh for looking at the model
    for leftover in [c for c in bpy.data.collections if c != body]:
        for o in list(leftover.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(leftover)
    rig.show_in_front = False
    rig.data.display_type = "STICK"
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CHARACTERS, "smooth_allied.blend"), relative_remap=True)
    meshes = [o for o in body.objects if o.type == "MESH"]
    for o in meshes:
        o.data.calc_loop_triangles()
    print("BUILT", len(meshes), "meshes", sum(len(o.data.loop_triangles) for o in meshes), "tris;", sorted(
        o.name for o in meshes))


if __name__ == "__main__":
    build()
