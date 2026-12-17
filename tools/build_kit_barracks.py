"""Builds the two Border Strip barracks kit pieces: kit_border_barracks_allied and kit_border_barracks_soviet.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P tools/build_kit_barracks.py -- [allied|soviet ...]
With no ids both are built. Writes assets/source/kit/<id>.blend + _preview*.png, assets/models/kit/<id>.glb and the review renders
(left, front, rear, top, hero, hero2, plan, inside) into .superpowers/vehicle-work/kit/ (git-excluded). Rebuilding overwrites hand edits.

Hollow shells, metres, Z up, long axis X, front facade (porch / entrance) at +Y, origin = min-X/min-Y corner of the footprint at
ground level. One visual mesh (several material slots) plus one `<id>-colonly` mesh of boxes. Layout notes are in the module
docstrings of kit_barracks_allied.py / kit_barracks_soviet.py; shared helpers in kit_barracks_common.py, skins in kit_barracks_skins.py.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402
import kit_barracks_common as K  # noqa: E402
import kit_decals as DC  # noqa: E402
import kit_barracks_allied as ALLIED  # noqa: E402

MODELS = {"allied": ALLIED}
try:
    import kit_barracks_soviet as SOVIET  # noqa: E402
    MODELS["soviet"] = SOVIET
except ImportError:
    pass


def build(short):
    mod = MODELS[short]
    out_id = "kit_border_barracks_" + short
    C.clear()
    K.reset()
    mod.build()
    objs = K.seal(mod.SKIN_OF, mod.PLANAR, mod.VERT)
    tris, lo, hi = C.stats()
    ncol = len(K.COLS)
    K.collision(out_id).hide_render = True
    K.review(out_id, objs, out_id, (lo, hi), mod.HERO)
    for o in objs.values():
        o.hide_render = False
    os.makedirs(os.path.join(K.ROOT, "assets", "source", "kit"), exist_ok=True)
    gd = os.path.join(K.ROOT, "assets", "source", "kit", ".gdignore")
    if not os.path.exists(gd):
        open(gd, "w").close()
    vis = C.join_all(out_id, list(objs.values()))
    vis.data.polygons.foreach_set("use_smooth", [True] * len(vis.data.polygons))
    DC.apply(vis, out_id, K.WORK, mod.damage, extra=mod.DECALS)
    C.finish(out_id, "kit", hero=mod.HERO)
    print("COLBOXES", out_id, ncol, "materials", [m.name for m in vis.data.materials])


def main(only):
    for short in MODELS:
        if only and short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
