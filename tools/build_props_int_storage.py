"""Builds the interior storage props of catalog sheets E1 (lockers and cases) and E2 (office storage):
locker_single, locker_single_open, locker_double, locker_double_open, chest_wood, chest_wood_open, case_hard, case_hard_open,
duffel_bag, duffel_bag_open, rifle_rack (E1) and filing_cabinet, filing_cabinet_open, cabinet_steel, cabinet_steel_open, bookcase,
safe_floor, safe_floor_open, cash_box, cash_box_open, plan_chest, plan_chest_open (E2).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_props_int_storage.py -- [id ...]
With no ids every model is built. Ids may be given with or without the prop_common_ prefix. Writes
assets/source/props/common/<id>.blend + previews, assets/models/props/common/<id>.glb and review renders
(left, front, top, hero, hero2) into .superpowers/vehicle-work/props/ (git-excluded). Rebuilding overwrites hand edits.
The models live in int_storage_e1.py / int_storage_e2.py, helpers and skins in int_storage_lib.py.

Metres, Z up, +Y is the front (the face with the doors, drawers or opening), origin at the floor centre of the CLOSED body: the open
states keep that body where it is, so a swapped state lines up (a swung door or a pulled drawer reaches outside the footprint).
Lowest point on z = 0. Collision comes from the layout box. Hinged doors, lids and drawers are part of the single mesh.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import bpy  # noqa: E402,F401
from mathutils import Matrix  # noqa: E402

import build_props_common as C  # noqa: E402
import prop_textures as T  # noqa: E402
import int_storage_e1 as E1  # noqa: E402
import int_storage_e2 as E2  # noqa: E402
from build_ak import ROOT  # noqa: E402
from int_storage_lib import ground  # noqa: E402

WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")
MODELS = {**E1.MODELS, **E2.MODELS}
SKIN_OF = {**E1.SKIN_OF, **E2.SKIN_OF}
HERO = (1.0, 1.3, .8)                                                                           # front, right
VIEWS = (("left", (-1, 0, 0)), ("front", (0, 1, 0)), ("top", (0, -.001, 1)), ("hero", HERO), ("hero2", (-1.0, -1.3, .8)))


def build(short):
    out_id = "prop_common_" + short
    C.clear()
    ob = MODELS[short]()
    ob.name = ob.data.name = out_id
    ground(ob)
    ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))                                           # the parts are built as the sheet's front view shows
    ob.data.flip_normals()                                                                      # them (x to the viewer's right); the viewer's right is -x
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    if SKIN_OF.get(short):
        T.apply(ob, SKIN_OF[short], WORK)
    tris, lo, hi = C.stats()
    C.finish(out_id, "props/common", hero=HERO)
    os.makedirs(WORK, exist_ok=True)
    for tag, d in VIEWS:
        C.render(os.path.join(WORK, f"{short}_{tag}.png"), d, (lo, hi))


def main(only):
    for short in MODELS:
        if only and short not in only and "prop_common_" + short not in only:
            continue
        build(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
