"""Long-abandoned half-track (build_halftrack.py, variant "old"): the same vehicle, whole, with its sand paint bleached
and grimy, rust breaking through and running down the plates, moss and dirt settled on what faces the sky, and the
tracks and metal rusted. Textures only: the shape is untouched."""
import bpy

import sedan_burnt as wreck
import vehicle as V

CELLS = {"Lens": (8, 0), "Red": (9, 0)}                       # over build_halftrack's: lamps gone dull
# base colour, stains (colour, share of the surface, feature size) and their height in the bump map
SKINS = {"wreck_old_paint": ((160, 143, 106), (((176, 163, 130), 0.30, 5), ((132, 118, 90), 0.30, 7),
                                               ((134, 88, 54), 0.13, 19), ((94, 58, 38), 0.06, 29),
                                               ((112, 104, 94), 0.02, 41)), (0.04, -0.03, 0.12, -0.16, -0.20)),
         "wreck_old_top": ((146, 132, 98), (((116, 104, 78), 0.35, 7), ((122, 82, 50), 0.14, 17),
                                            ((100, 102, 64), 0.16, 13), ((72, 80, 48), 0.07, 23),
                                            ((172, 162, 132), 0.08, 31)), (-0.04, 0.10, 0.18, 0.24, 0.04)),
         "wreck_old_inner": ((108, 95, 70), (((84, 74, 56), 0.30, 7), ((118, 76, 46), 0.18, 17), ((62, 50, 38), 0.12, 19),
                                             ((136, 123, 94), 0.12, 5)), (-0.05, 0.12, -0.10, 0.05)),
         "wreck_old_seat": ((104, 84, 64), (((70, 58, 46), 0.30, 9), ((136, 116, 92), 0.14, 15), ((50, 44, 38), 0.12, 13),
                                            ((96, 100, 66), 0.08, 7)), (-0.12, 0.10, -0.22, 0.15))}
for name, (colour, stains, rise) in SKINS.items():
    wreck.SKINS[name] = (colour, stains)
    wreck.RISE[name] = rise
    wreck.ROUGH[name] = 0.3                                   # weathered, not blistered by fire
wreck.STREAKS["wreck_old_paint"] = (112, 66, 38)              # rust washed down the plates by rain
SKIN_OF = {"Paint": "wreck_old_paint", "Inner": "wreck_old_inner", "Seat": "wreck_old_seat", "Wood": "wreck_wood",
           "Under": "wreck_rust", "Track": "wreck_rust", "Pad": "wreck_rust", "Metal": "wreck_metal",
           "Gun": "wreck_metal", "Engine": "wreck_metal"}


def finish(B):
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES}
    wreck.textured(B, pieces, SKIN_OF)
    top = wreck.skin("wreck_old_top", B.OUT)
    for ob in pieces.values():                                # dirt and moss where the sky reaches
        slots = [m.name for m in ob.data.materials]
        if "wreck_old_paint" not in slots:
            continue
        paint, turn = slots.index("wreck_old_paint"), ob.matrix_world.to_3x3()
        up = [f for f in ob.data.polygons if f.material_index == paint and (turn @ f.normal).z > 0.75]
        if up:
            ob.data.materials.append(top)
            for f in up:
                f.material_index = len(slots)
    return [(o, V.check_object(o)) for o in pieces.values()]
