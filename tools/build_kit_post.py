"""Builds the two Border Strip "post" buildings: kit_border_kiosk and kit_border_command_post (skin prefix tex_kp_).

Run from the repo root:  blender -b --factory-startup --python-exit-code 1 -P tools/build_kit_post.py -- [kiosk] [command_post]
With no ids both are built. Each id is one enterable hollow shell: front on +Y, long axis along X, origin = the footprint's min-X, min-Y
corner at floor level. Writes assets/models/kit/<id>.glb (one visual mesh + the invisible `<id>-colonly` box mesh),
assets/source/kit/<id>.blend + previews and the review renders (left, front, rear, top, hero, hero2, plan, inside) into
.superpowers/vehicle-work/kit/ (git-excluded). Helpers: kit_post_lib.py; the buildings: kit_post_kiosk.py, kit_post_command.py.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import build_props_common as C  # noqa: E402

BUILDINGS = {"kiosk": "kit_post_kiosk", "command_post": "kit_post_command"}


def main(only):
    for short, mod in BUILDINGS.items():
        if only and short not in only and "kit_border_" + short not in only:
            continue
        C.clear()
        __import__(mod).build()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
