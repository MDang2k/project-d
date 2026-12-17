"""Builds the yard kit buildings of the "Border Strip" map: kit_border_motor_pool and kit_border_rail_station.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P tools/build_kit_yard.py -- [motor_pool] [rail_station]
With no ids both are built. Writes assets/models/kit/<id>.glb, assets/source/kit/<id>.blend + previews and the review renders
(left, front, rear, top, hero, hero2, plan, inside, col) into .superpowers/vehicle-work/kit/ (git-excluded). Rebuilding overwrites
hand edits. Geometry lives in tools/kit_yard_motor.py and tools/kit_yard_station.py, skins (tex_ky_*) in tools/kit_yard_skins.py, damage decals
at the end of each geometry module (kit_decals).

Metres, Z up, long axis X, front on +Y, origin at the minimum-X, minimum-Y corner at ground level.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import kit_yard_common as K  # noqa: E402


def main(only):
    if not only or "motor_pool" in only:
        import kit_yard_motor as M
        K.run("motor_pool", M.build, M.SKIN_OF, M.UV_RULES, M.damage, M.DECALS)
    if not only or "rail_station" in only:
        import kit_yard_station as R
        K.run("rail_station", R.build, R.SKIN_OF, R.UV_RULES, R.damage, R.DECALS)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
