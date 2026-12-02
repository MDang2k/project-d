"""Carries the designer's hand shaping into tools/smooth_allied_shape.json, which build_smooth_body.py applies.

    blender -b <edited copy>.blend --python-exit-code 1 --python tools/carry_shape.py

The edited file's meshes keep each vertex's built position in the attribute "orig"; every vertex that moved becomes
(or updates) one entry [as the script builds it, where the designer put it]. Moving vertices only: added or deleted
geometry is not carried.
"""
import json
import os

import bpy
from mathutils import Vector

PATH = os.path.join(os.getcwd(), "tools", "smooth_allied_shape.json")

moves = json.load(open(PATH)) if os.path.exists(PATH) else []
carried = 0
for o in bpy.data.objects:
    if o.type != "MESH" or "orig" not in o.data.attributes or o.name.startswith(("HIP_", "AIM_")):
        continue
    for vertex, start in zip(o.data.vertices, o.data.attributes["orig"].data):
        was, now = Vector(start.vector), o.matrix_world @ vertex.co
        if (now - was).length <= 5e-4:
            continue
        entry = next((m for m in moves if (Vector(m[1]) - was).length < 1e-3), None)
        if entry is None:
            moves.append([[round(c, 4) for c in was], None])
            entry = moves[-1]
        entry[1] = [round(c, 4) for c in now]
        carried += 1
with open(PATH, "w", newline="\n") as out:
    out.write("[\n" + ",\n".join(json.dumps(m) for m in sorted(moves)) + "\n]\n")
print("CARRIED", carried, "moved vertices;", len(moves), "entries")
