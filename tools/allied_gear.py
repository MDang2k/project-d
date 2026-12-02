"""The Allied character's placeholder gear. NOT BUILT at present: the designer took it off (2026-11-30), gear is
made separately. To try it again, call add_gear(rig, body) in build_smooth_body.py after shape().

Period kit (about 1970) with the bulk of the designer's reference: flak vest with four magazine pouches, web belt
with buckle and side pouch, and a field cap (knee pads, soles and armband are painted on the uniform). Flat colours
until the gear textures step. Cap_ meshes are hidden from the first-person camera by the game, like the head.
"""
import bmesh
import bpy

from build_smooth_body import CENTRE_Y, material, upright


def join(name, parts):
    bpy.context.view_layer.update()  # freshly made objects are not selectable before this
    for o in bpy.context.view_layer.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name


def block(name, rig, collection, x, y, bottom, top, half_width, half_depth, mat, low, high=None):
    """A chamfered block; low and high are the weights of its bottom and top."""
    upright(name, rig, collection, x, [(bottom, y, (half_width, half_depth), low),
                                       (top, y, (half_width, half_depth), high or low)], mat)
    return collection.objects[name]


def shell(source, name, keep, offset, mat, collection):
    """The designer's method: the body faces copied and pushed outward. Keeps the body's weights."""
    o = source.copy()
    o.data = source.data.copy()
    o.name = o.data.name = name
    collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    bm.normal_update()
    normals = {tuple(v.co): v.normal.copy() for v in bm.verts}
    extruded = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])["geom"]
    for v in [g for g in extruded if isinstance(g, bmesh.types.BMVert)]:
        v.co += normals[tuple(v.co)] * offset
    for face in bm.faces:
        face.material_index = 0
        face.smooth = True
    bm.to_mesh(o.data)
    bm.free()
    o.data.set_sharp_from_angle(angle=.52)
    o.data.materials.clear()
    o.data.materials.append(mat)
    return o


def add_gear(rig, collection):
    vest = material("gear_vest", (.062, .074, .03))
    pouch = material("gear_pouch", (.038, .046, .02))
    web = material("gear_web", (.075, .068, .032))
    metal = material("gear_metal", (.02, .02, .018))
    cap = material("gear_cap", (.115, .125, .055))
    torso = collection.objects["Body_Torso"]
    lower = {"Spine": .9, "Chest": .1}
    upper = {"Spine": .1, "Chest": .9}

    parts = [shell(torso, "Allied_Vest", lambda c: .93 < c.z < 1.455, .022, vest, collection)]
    for number, x in enumerate((-.141, -.047, .047, .141)):
        parts.append(block(f"pouch_{number}", rig, collection, x, .104, 1.07, 1.205, .040, .026, pouch, lower, upper))
        parts.append(block(f"flap_{number}", rig, collection, x, .108, 1.18, 1.222, .043, .030, vest, upper))
    join("Allied_Vest", parts)

    hips = {"Hips": .5, "Spine": .5}
    waist = {"Hips": .1, "Spine": .9}
    join("Allied_Belt", [
        shell(torso, "Allied_Belt", lambda c: .85 < c.z < .91, .016, web, collection),
        block("buckle", rig, collection, 0, .081, .853, .907, .036, .012, metal, hips, waist),
        block("side_pouch", rig, collection, -.243, CENTRE_Y, .76, .885, .030, .062, pouch, {"Hips": 1}),
    ])

    head = {"Head": 1}
    upright("Cap_Allied", rig, collection, 0, [
        (1.742, CENTRE_Y, (.142, .137), head),
        (1.80, CENTRE_Y, (.142, .137), head),
        (1.83, CENTRE_Y - .004, (.118, .113), head),
    ], cap)
    join("Cap_Allied", [
        collection.objects["Cap_Allied"],
        block("peak", rig, collection, 0, CENTRE_Y + .162, 1.740, 1.756, .096, .040, cap, head),
    ])
