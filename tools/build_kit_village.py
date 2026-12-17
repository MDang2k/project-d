"""Builds the three ruined Border Strip village houses: kit_border_house_ruin_a, _b and _c.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P tools/build_kit_village.py -- [a|b|c ...]
Writes assets/source/kit/<id>.blend + previews, assets/models/kit/<id>.glb and the review renders (left, front, rear, top,
hero, hero2, plan, inside, inside2, col_plan, col_hero) into .superpowers/vehicle-work/kit/ (git-excluded). Rebuilding
overwrites hand edits. Set VILLAGE_FAST=1 to skip the review cuts.

Metres, Z up, long axis along X, FRONT facade on +Y, origin on the footprint's minimum corner at floor level (plinth bottom
z = 0, floor top z = 0.15). One visual mesh (palette + tex_vh_* skins + decals) and one "<id>-colonly" mesh of boxes.
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import kit_village_lib as V  # noqa: E402


def run(short):
    mod = importlib.import_module("kit_village_" + short)
    out_id = "kit_border_house_ruin_" + short
    bounds = V.build(out_id, mod)
    if not os.environ.get("VILLAGE_FAST"):
        V.review(out_id, mod, bounds)


def main(only):
    for short in ("a", "b", "c"):
        if not only or short in only:
            run(short)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
