"""Stage 8 of the sedan (see build_sedan.py): palette material, one static mesh plus the moving pieces, then the
props export (assets/source/vehicles/<id>.blend, assets/models/vehicles/<id>.glb, preview renders).

Root node "sedan" is the static car. Its children: Door_FL/FR/RL/RR, Hood, Trunk, Wheel_FL/FR/RL/RR and SteeringWheel
(each with its pivot), and the markers Cam_Driver, SteeringAxis and Slot_*. No collision: it comes from the layout box.
"""
import math

import bpy
from mathutils import Vector

import build_ak
import build_props_common as common
import build_vehicles as vehicles      # also swaps in the cycles preview render, which shows the glass

ID = "vehicle_car_sedan_a"
MOVING = ("Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood", "Trunk", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR",
          "SteeringWheel")


def select(objects, active):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def to_palette(ob, cells, palette):
    """Builder materials (one per part) become the shared palette material with UVs on the part's cell; glass stays."""
    mesh = ob.data
    names = [m.name.split(".")[0] for m in mesh.materials]
    glass = next((m for m in mesh.materials if m.name.startswith("glass")), None)
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    is_glass = [names[f.material_index] == "glass" for f in mesh.polygons]
    for f, clear in zip(mesh.polygons, is_glass):
        if not clear:
            col, row = cells[names[f.material_index]]
            for i in f.loop_indices:
                uv.data[i].uv = ((col * 16 + 8) / 256, 1 - (row * 16 + 8) / 256)
    mesh.materials.clear()
    mesh.materials.append(palette)
    if any(is_glass):
        mesh.materials.append(glass)
    for f, clear in zip(mesh.polygons, is_glass):
        f.material_index = 1 if clear else 0


def run(B, car_id=ID, moving=MOVING, root="sedan", flat=()):
    """Also the export of the small car (build_small.py), with its own id, moving parts and root name. Faces on the `flat` cells keep hard edges (folds in canvas)."""
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    objects = list(bpy.data.objects)
    meshes = [o for o in objects if o.type == "MESH" and o.name.startswith(B.PREFIX)]
    markers = [o for o in objects if o.type == "EMPTY" and any(k in o.name for k in ("Cam_", "Slot_", "SteeringAxis"))]
    short = {o: o.name.removeprefix(B.PREFIX) for o in meshes}

    groups = {}
    for o in meshes:                                   # a door's glass goes with its door, all static parts together
        parent = o.parent and o.parent.name.removeprefix(B.PREFIX)
        key = short[o] if short[o] in moving else parent if parent in moving else root        # glass goes with its panel
        groups.setdefault(key, []).append(o)
    base = {key: next(o for o in group if short[o] == ("Body" if key == root else key)) for key, group in groups.items()}

    for o in meshes + markers:                         # free every object, keeping where it is
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = world
    for o in objects:
        if o not in meshes and o not in markers:
            bpy.data.objects.remove(o)
    for o in meshes + markers:                         # into the scene collection, visible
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
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        for f in ob.data.polygons:
            f.use_smooth = True
        ob.data.set_sharp_from_angle(angle=math.radians(30))   # pipeline spec: smooth by angle

    hard = [((B.CELLS[n][0] * 16 + 8) / 256, 1 - (B.CELLS[n][1] * 16 + 8) / 256) for n in flat]
    for ob in base.values():
        uv = ob.data.uv_layers["UVMap"].data
        for f in ob.data.polygons:
            if any((uv[f.loop_start].uv - Vector(h)).length < 1e-4 for h in hard):
                f.use_smooth = False
    car = base[root]
    for o in [ob for key, ob in base.items() if key != root] + markers:
        o.name = o.name.removeprefix(B.PREFIX)
        world = o.matrix_world.copy()
        o.parent = car
        o.matrix_parent_inverse = car.matrix_world.inverted()
        o.matrix_world = world

    bpy.data.orphans_purge(do_recursive=True)          # drops the local reference image before the .blend is saved
    palette.node_tree.nodes.active.image.name = "palette.png"
    print("IMAGES", [i.name for i in bpy.data.images])
    common.finish(car_id, "vehicles", vehicles.HERO)
    tris, lo, hi = common.stats()
    common.render(B.os.path.join(B.ROOT, "assets", "source", "vehicles", car_id + "_preview_low.png"), (1, 1.25, .1), (lo, hi))
