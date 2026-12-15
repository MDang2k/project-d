"""Stage 8 of the helicopters (build_helicopter.py): the same export as sedan_export.run (palette material plus the glass and
textured materials, one static mesh with the moving pieces as children at their pivots, then assets/source/vehicles/<id>.blend,
assets/models/vehicles/<id>.glb and the preview renders), with one difference: every Cam_ / Slot_ / Marker_ empty is kept
(sedan_export keeps only the car's Cam_, Slot_ and SteeringAxis)."""
import math

import bpy
from mathutils import Vector

import build_ak
import build_props_common as common
import build_vehicles as vehicles
import helicopter_common as H
from sedan_export import select, to_palette


def run(car_id, moving, root, loose=()):
    """moving: nodes that keep their own pivot (rotors, doors, loose wreck parts); everything else joins into the root."""
    B = H
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    objects = list(bpy.data.objects)
    meshes = [o for o in objects if o.type == "MESH" and o.name.startswith(B.PREFIX)]
    markers = [o for o in objects if o.type == "EMPTY" and any(k in o.name for k in ("Cam_", "Slot_", "Marker_"))]
    short = {o: o.name.removeprefix(B.PREFIX) for o in meshes}

    groups = {}
    for o in meshes:
        parent = o.parent and o.parent.name.removeprefix(B.PREFIX)
        key = short[o] if short[o] in moving else parent if parent in moving else root
        groups.setdefault(key, []).append(o)
    base = {key: next(o for o in group if short[o] == ("Body" if key == root else key)) for key, group in groups.items()}

    for o in meshes + markers:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = world
    for o in objects:
        if o not in meshes and o not in markers:
            bpy.data.objects.remove(o)
    for o in meshes + markers:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        scene.collection.objects.link(o)
        o.hide_set(False)
        o.hide_render = False

    palette = build_ak.material()
    for o in meshes:
        to_palette(o, B.CELLS, palette)
    for key, group in groups.items():
        select(group, base[key])
        if len(group) > 1:
            bpy.ops.object.join()
        ob = base[key]
        ob.name = ob.data.name = key
        bpy.ops.object.transform_apply(location=key == root, rotation=True, scale=True)
        for f in ob.data.polygons:
            f.use_smooth = True
        ob.data.set_sharp_from_angle(angle=math.radians(30))
    car = base[root]
    for o in [ob for key, ob in base.items() if key != root] + markers:
        o.name = o.name.removeprefix(B.PREFIX)
        world = o.matrix_world.copy()
        o.parent = car
        o.matrix_parent_inverse = car.matrix_world.inverted()
        o.matrix_world = world

    bpy.data.orphans_purge(do_recursive=True)
    palette.node_tree.nodes.active.image.name = "palette.png"
    print("IMAGES", [i.name for i in bpy.data.images])
    common.finish(car_id, "vehicles", vehicles.HERO)
    tris, lo, hi = common.stats()
    common.render(B.os.path.join(B.ROOT, "assets", "source", "vehicles", car_id + "_preview_low.png"), (1, 1.25, .1), (lo, hi))
