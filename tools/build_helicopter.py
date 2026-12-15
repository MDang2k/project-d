"""Allied utility helicopter (vehicle_helicopter_allied) and its wreck (vehicle_helicopter_wreck), built from the designer's
four-view sheets with the vehicle method (docs/superpowers/specs/art/props-common-set-design.md, "Vehicles"). The cabin is in
helicopter_hull.py, engine hump, tail, rotors, skids and details in helicopter_gear.py, the textures in helicopter_skins.py, the
review and checks in helicopter_review.py, the wreck in helicopter_wreck.py.

Run from the repo root:   blender -b --factory-startup --python-exit-code 1 -P tools/build_helicopter.py -- <stage> [wreck]
Stages: 1 hull and skids, 2 windows, doors and cabin, 3 hump and tail, 4 rotors and details (everything), 8 = 4 plus the game
files. Writes the work .blend and review renders to .superpowers/vehicle-work/helicopter/ (helicopter_wreck/ for the wreck, not
committed); stage 8 also writes the game files (helicopter_export.py).

Metres, Z up, +Y forward (Godot -Z), left-hand drive (pilot at -X), origin on the ground at the middle of the length.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helicopter_common as H  # noqa: E402
import helicopter_gear as gear  # noqa: E402
import helicopter_hull as hull  # noqa: E402
import helicopter_review as rev  # noqa: E402
import helicopter_skins as skins  # noqa: E402
import vehicle as V  # noqa: E402

STAGE = H.STAGE


def build_intact():
    """Every piece of the intact helicopter, in the order of the stages."""
    hull.fuselage() if STAGE >= 2 else hull_plain()
    gear.skids()
    if STAGE >= 2:
        if not H.WRECK:
            hull.doors()
        hull.interior()
        gear.rails()
    if STAGE >= 3:
        gear.hump(H.WRECK)
        gear.boom("BoomFwd", H.HULL_TAIL, H.CUT_Y)
        gear.boom("BoomAft", H.CUT_Y, gear.Y(788), overlap=0.0 if H.WRECK else 0.06)
        gear.tail_fittings()
        gear.tail_rotor()
    if STAGE >= 4:
        gear.mast()
        gear.main_rotor(H.WRECK)
        gear.steps()
        gear.details()
        gear.searchlight()
        if not H.WRECK:
            gear.markers()


def hull_plain():
    w = H.shop("Paint", "PaintDark")
    V.loft(w.bm, [(H.Y(px), H.half(hw, zb, zt, e)) for px, hw, zb, zt, e in hull.HULL])
    H.piece(w, "Body")


def report():
    checks = list({o.name: (o, r) for o, r in H.PIECES if o.name in bpy.data.objects}.values())
    checks = [(o, V.check_object(o)) for o, _ in checks]
    for ob, r in checks:
        bad = {k: r[k] for k in ("open", "non_manifold", "extra") if r[k]}
        print("PIECE", ob.name, "tris", V.tris([ob]), bad or "")
    print("TOTAL tris", V.tris([o for o, _ in checks]))
    print("LEFTOVER", [o.name for o in bpy.data.objects if "Cutter" in o.name or "Tmp_" in o.name])
    rev.stats(checks)
    return checks


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(H.OUT, exist_ok=True)
    V.collection(H.COLLECTION)
    build_intact()
    if H.WRECK:
        import helicopter_wreck as wreck
        wreck.wreck()
    skins.apply([o for o in {o.name: o for o, _ in H.PIECES if o.name in bpy.data.objects}.values()], H.OUT,
                skins.SKIN_OF_WRECK if H.WRECK else skins.SKIN_OF)
    report()
    if STAGE >= 3:
        rev.clipping(H.MOVING if not H.WRECK else ())
    rev.review()
    rotor = rev.spin_test("MainRotor", "z", 45)
    tail = rev.spin_test("TailRotor", "x", 45)
    if rotor:
        V.collection(H.COLLECTION)
        base = rev.base
        centre = Vector((0, 2.4, 3.0))
        base.view(centre, -35, 35, 7.0, (1200, 900), os.path.join(H.OUT, "spin45.png"))
        rotor.rotation_euler.z = 0
        tail.rotation_euler.x = 0
    door = bpy.data.objects.get(H.PREFIX + "Door_L")
    if door:
        door.location.y -= 1.6
        for g in door.children:
            pass
        rev.base.view(Vector((0, 2.4, 1.6)), -90, 3, 5.0, (1400, 700), os.path.join(H.OUT, "door_open.png"))
        door.location.y += 1.6
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(H.OUT, "helicopter_work.blend"))
    if STAGE >= 8:
        import helicopter_export                                             # changes the scene: last
        moving = list(H.MOVING) if not H.WRECK else ["TailBoom", "BladeBroken"]
        helicopter_export.run("vehicle_helicopter_wreck" if H.WRECK else "vehicle_helicopter_allied", moving,
                              "helicopter_wreck" if H.WRECK else "helicopter_allied")
    print("DONE stage", STAGE, H.OUT)


if __name__ == "__main__":
    main()
