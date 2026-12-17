"""Builds the two Border Strip customs halls: kit_border_customs_west and kit_border_customs_east.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P tools/build_kit_customs.py -- [west|east ...]
Writes assets/source/kit/<id>.blend + previews, assets/models/kit/<id>.glb and the review renders (left, front, rear, top,
hero, hero2, plan, inside) into .superpowers/vehicle-work/kit/ (git-excluded). Rebuilding overwrites hand edits.

Metres, Z up, the long axis along X, FRONT facade on +Y, origin on the footprint's minimum corner at floor level (plinth
bottom z = 0, floor top z = 0.15). The sheet's floor plan is turned 180 degrees about Z to get that (see kit_customs_lib).
One visual mesh (palette + tex_kc_* skins) and one "<id>-colonly" mesh made of boxes.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import bpy  # noqa: E402,F401
from mathutils import Vector  # noqa: E402
import kit_customs_lib as K  # noqa: E402
import prop_textures as T  # noqa: E402

# skins: name -> (base rgb, ((stain rgb, share, cells u, cells v, rise), ...))
# west only, kept calm (no repeated blobs or streaks): its damage comes from the kit_decals clusters
T.SKINS["tex_kc_plaster"] = ((220, 216, 204), (((223, 219, 207), 0.30, 2, 2, 0.02), ((217, 213, 201), 0.25, 3, 2, -0.02)))
T.SKINS["tex_kc_int"] = ((216, 216, 202), (
    ((226, 226, 212), 0.28, 3, 3, 0.20), ((196, 198, 182), 0.12, 4, 6, -0.40), ((150, 154, 138), 0.03, 6, 6, -0.50)))
T.SKINS["tex_kc_conc"] = ((176, 174, 166), (((180, 178, 170), 0.30, 2, 2, 0.03), ((172, 170, 162), 0.25, 3, 3, -0.03)))
T.SKINS["tex_kc_band"] = ((170, 202, 172), (((173, 205, 175), 0.30, 2, 2, 0.02), ((167, 199, 169), 0.25, 3, 2, -0.02)))
T.SKINS["tex_kc_roof"] = ((128, 132, 130), (((124, 128, 126), 0.30, 18, 1, 0.12), ((112, 116, 114), 0.18, 9, 1, -0.12)))
T.SKINS["tex_kc_wood"] = ((142, 110, 72), (
    ((166, 130, 88), 0.30, 2, 50, 0.30), ((100, 74, 48), 0.22, 3, 40, -0.45), ((70, 52, 36), 0.04, 6, 20, -0.70)))
T.SKINS["tex_kc_ply"] = ((176, 142, 88), (
    ((196, 160, 102), 0.30, 3, 30, 0.25), ((128, 100, 62), 0.22, 4, 20, -0.35), ((96, 78, 52), 0.05, 6, 12, -0.60)))
T.SKINS["tex_kc_steel"] = ((78, 84, 80), (
    ((92, 98, 94), 0.30, 3, 12, 0.20), ((58, 64, 60), 0.22, 4, 10, -0.20), ((140, 96, 68), 0.04, 6, 16, -0.45)))
T.SKINS["tex_kc_rust"] = ((138, 84, 58), (
    ((160, 100, 64), 0.22, 4, 12, 0.20), ((90, 58, 46), 0.22, 4, 8, -0.40), ((176, 116, 72), 0.05, 6, 20, -0.30)))

# east, kept calm like the west ones; rust and dirt come from the decals
T.SKINS["tex_kc_conc_e"] = ((164, 162, 154), (((168, 166, 158), 0.30, 2, 2, 0.03), ((160, 158, 150), 0.25, 3, 3, -0.03)))
T.SKINS["tex_kc_gband"] = ((112, 130, 106), (((115, 133, 109), 0.30, 2, 2, 0.02), ((109, 127, 103), 0.25, 3, 2, -0.02)))
T.SKINS["tex_kc_roof_e"] = ((108, 112, 108), (((104, 108, 104), 0.30, 14, 1, 0.12), ((95, 99, 95), 0.18, 7, 1, -0.12)))
T.SKINS["tex_kc_inte"] = ((192, 192, 180), (
    ((206, 206, 194), 0.28, 3, 3, 0.20), ((170, 172, 158), 0.14, 4, 6, -0.40), ((128, 130, 118), 0.03, 6, 6, -0.50)))

VIEWS = (("left", (1, 0, 0)), ("front", (0, 1, 0)), ("rear", (0, -1, 0)), ("top", (0, .001, 1)),
         ("hero", (-1, 1.3, .7)), ("hero2", (1, -1.3, .7)))


def run(short):
    import importlib
    mod = importlib.import_module("kit_customs_" + short)
    out_id = "kit_border_customs_" + short
    pp = dict(pre=mod.PRE, post=mod.POST)
    bounds = K.build(out_id, mod.make, mod.SKIN_OF, (-1, 1.3, .7), VIEWS, damage=mod.damage,
                     decals=getattr(mod, "DECALS", None), **pp)
    K.review_cut(out_id, mod.make, mod.SKIN_OF, "plan", {"roof", "upper", "frontup", "plan"}, (0, .001, 1), bounds, **pp)
    K.review_cut(out_id, mod.make, mod.SKIN_OF, "inside", {"roof", "front", "frontup"}, (-.45, 1, 1.1), bounds, **pp)
    K.review_col(out_id, mod.make, "col_plan", (0, .001, 1), bounds, hidden={"colupper"})
    K.review_col(out_id, mod.make, "col_hero", (-1, 1.3, .7), bounds)
    ent = tuple(Vector(v) for v in mod.ENTRY)
    K.review_cut(out_id, mod.make, mod.SKIN_OF, "entry", set(), (-.5, 1, .3), ent, **pp)
    K.review_cut(out_id, mod.make, mod.SKIN_OF, "inside0", {"roof", "upper", "front", "frontup"}, (-.45, 1, 1.1), bounds, **pp)


def main(only):
    for short in ("west", "east"):
        if not only or short in only:
            run(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
