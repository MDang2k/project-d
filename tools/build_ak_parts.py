"""Builds the AK's accessory parts: muzzle device, side mount, both 4x scopes, bipod and flashlight.

Run from the repo root:  blender -b --python tools/build_ak_parts.py
Writes assets/source/parts/<id>.blend (plus a preview) and assets/models/parts/<id>.glb.
Rebuilding overwrites hand edits in the .blend files.

Each part is modelled in metres around its attach point (+Y forward, Z up, +X right), which is the origin.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from build_ak import (BLACK, METAL, METAL_D, METAL_L, ROOT, STEEL, STEEL_D, STEEL_L, empty, join, obj, render, save,
                      skin)

LENS = (13, 1)
GLASS = (13, 2)


def ring(cx, y, cz, r, sides):
    return [Vector((cx + math.cos(a) * r, y, cz + math.sin(a) * r))
            for a in (2 * math.pi * (i + .5) / sides for i in range(sides))]


def lathe(name, profile, color, x=0.0, z=0.0, sides=12):
    """A round body along the barrel axis: (y, radius) steps from back to front."""
    bm = bmesh.new()
    skin(bm, [ring(x, y, z, r, sides) for y, r in profile])
    return obj(name, bm, color)


def drum(name, start, end, r, color, sides=10):
    """A cylinder between any two points (turrets, knobs, legs)."""
    a, b = Vector(start), Vector(end)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    bm = bmesh.new()
    skin(bm, [[p + (u * math.cos(t) + v * math.sin(t)) * r
               for t in (2 * math.pi * (i + .5) / sides for i in range(sides))] for p in (a, b)])
    return obj(name, bm, color)


def box(name, x, y, z, color, bevel=0.0):
    """A block given as three (low, high) pairs."""
    bm = bmesh.new()
    skin(bm, [[Vector((px, py, pz)) for px, pz in ((x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1]))]
              for py in y])
    return obj(name, bm, color, bevel=bevel)


def side(name, outline, x0, x1, color, bevel=0.0):
    """A (y, z) side outline extruded across the gun."""
    bm = bmesh.new()
    skin(bm, [[Vector((x, y, z)) for y, z in outline] for x in (x0, x1)])
    return obj(name, bm, color, bevel=bevel)


# ---------------------------------------------------------------- parts

def slant_compensator():
    """Screws on over the muzzle nut. The cut leans so the lower lip reaches further than the top."""
    r, sides = .0112, 12
    rings = [ring(0, -.012, 0, r, sides), ring(0, .012, 0, r, sides),
             [Vector((p.x, .022 - p.z / r * .008, p.z)) for p in ring(0, 0, 0, r, sides)]]
    bm = bmesh.new()
    skin(bm, rings, caps=False)
    bm.faces.new(bm.verts[:sides])
    shell = obj("comp_shell", bm, METAL_L)
    out = [shell,
           lathe("comp_collar", [(-.012, .0122), (-.006, .0122)], METAL, sides=12),
           lathe("comp_bore", [(.0100, .0048), (.0135, .0048)], BLACK, sides=10),
           box("comp_pin", (-.003, .003), (-.009, .001), (-.0145, -.0108), STEEL_D)]
    join("slant_compensator", out)
    return [("Muzzle", (0, .022, 0))]


def side_dovetail_mount():
    """Clamps to the left side of the receiver and carries a short NS-67 rail back over the top cover."""
    out = [box("plate", (-.0050, .0018), (-.050, .050), (-.014, .012), METAL, bevel=.0012),
           box("dovetail", (-.0010, .0022), (-.056, .056), (-.006, .004), METAL_D),
           side("arm", [(-.040, .006), (.040, .006), (.030, .046), (-.030, .046)], -.0045, .0005, METAL, bevel=.0008),
           box("neck", (-.0045, .0105), (-.030, .030), (.041, .047), METAL, bevel=.0008),
           box("rail", (.0090, .0290), (-.045, .045), (.042, .048), METAL_L, bevel=.0008),
           drum("lever_pivot", (-.0050, .028, -.002), (-.0085, .028, -.002), .0065, STEEL, 10),
           box("lever", (-.0095, -.0070), (-.016, .030), (-.006, .001), STEEL, bevel=.0006),
           box("lever_tab", (-.0120, -.0070), (-.022, -.013), (-.008, .003), STEEL_L, bevel=.0006)]
    # the cross slots of the NATO rail
    for i in range(8):
        y = -.0430 + i * .0114
        out.append(box("tooth", (.0095, .0285), (y, y + .0060), (.048, .0512), METAL_L))
    for y in (-.036, .036):
        out.append(drum("screw", (-.0050, y, .005), (-.0066, y, .005), .0033, STEEL_D, 8))
    join("side_dovetail_mount", out)
    return [("OpticMount", (.019, 0, .0512))]


def scope_4x_east():
    """The Soviet side-mounted 4x (PSO pattern): offset tube, long sunshade, rubber eyecup, turrets."""
    x, z = .012, .070
    out = [lathe("eyecup", [(-.170, .0195), (-.160, .0215), (-.142, .0185), (-.128, .0150)], BLACK, x, z),
           lathe("eyepiece", [(-.128, .0185), (-.078, .0185), (-.068, .0150)], METAL, x, z),
           lathe("tube", [(-.070, .0148), (.040, .0148), (.062, .0200), (.100, .0200)], METAL, x, z),
           lathe("shade", [(.096, .0215), (.168, .0215), (.170, .0200)], METAL_L, x, z),
           lathe("lens_front", [(.1690, .0180), (.1706, .0180)], LENS, x, z),
           lathe("lens_rear", [(-.1710, .0140), (-.1695, .0140)], LENS, x, z),
           # saddle with the elevation drum on top and the windage drum on the right
           box("saddle", (x - .017, x + .017), (-.030, .024), (z - .017, z + .015), METAL, bevel=.004),
           drum("elevation", (x, -.004, z + .012), (x, -.004, z + .034), .0140, METAL_L, 12),
           drum("elevation_cap", (x, -.004, z + .034), (x, -.004, z + .040), .0105, STEEL_D, 12),
           drum("windage", (x + .012, -.004, z), (x + .032, -.004, z), .0110, METAL_L, 12),
           drum("windage_cap", (x + .032, -.004, z), (x + .036, -.004, z), .0080, STEEL_D, 12),
           box("battery", (x - .028, x - .014), (-.062, -.020), (z - .024, z - .004), METAL_D, bevel=.002),
           # side clamp: plate on the receiver rail and two arms up to the tube
           box("plate", (-.0075, .0018), (-.058, .052), (-.014, .012), METAL_D, bevel=.0012),
           box("clamp_lever", (-.0115, -.0070), (-.040, .006), (-.004, .003), STEEL, bevel=.0006)]
    for y in (-.052, .034):
        out.append(side("arm", [(y, .006), (y + .020, .006), (y + .018, z - .008), (y + .002, z - .008)], -.0070, -.0020,
                        METAL_D, bevel=.0008))
        out.append(box("shelf", (-.0070, x + .004), (y + .002, y + .018), (z - .022, z - .012), METAL_D, bevel=.001))
        out.append(lathe("band", [(y + .003, .0165), (y + .017, .0165)], METAL_D, x, z))
    join("scope_4x_east", out)
    return [("SightEye", (x, -.171, z))]


def scope_4x_west():
    """A compact German 4x24 on two ring feet that clamp an NS-67 rail."""
    z = .030
    out = [lathe("eyepiece", [(-.108, .0170), (-.104, .0190), (-.072, .0190), (-.060, .0145)], METAL, z=z),
           lathe("tube", [(-.062, .0140), (.048, .0140), (.064, .0185), (.100, .0185)], METAL, z=z),
           lathe("front_ring", [(.092, .0198), (.103, .0198)], METAL_L, z=z),
           lathe("rear_ring", [(-.112, .0180), (-.104, .0180)], BLACK, z=z),
           lathe("lens_front", [(.1025, .0150), (.1042, .0150)], GLASS, z=z),
           lathe("lens_rear", [(-.1132, .0125), (-.1115, .0125)], LENS, z=z),
           box("saddle", (-.015, .015), (-.024, .020), (z - .015, z + .013), METAL, bevel=.004),
           drum("elevation", (0, -.002, z + .010), (0, -.002, z + .032), .0125, METAL_L, 12),
           drum("elevation_cap", (0, -.002, z + .032), (0, -.002, z + .036), .0090, STEEL_D, 12),
           drum("windage", (.010, -.002, z), (.027, -.002, z), .0095, METAL_L, 12)]
    for y in (-.046, .030):
        out.append(box("foot", (-.0125, .0125), (y, y + .016), (-.0020, .0070), METAL_D, bevel=.0012))
        out.append(box("post", (-.0065, .0065), (y + .002, y + .014), (.006, z - .010), METAL_D, bevel=.001))
        out.append(lathe("band", [(y + .002, .0162), (y + .014, .0162)], METAL_D, z=z))
        out.append(drum("clamp_screw", (.012, y + .008, .003), (.0165, y + .008, .003), .0038, STEEL, 8))
    join("scope_4x_west", out)
    return [("SightEye", (0, -.113, z))]


def clamp_on_bipod():
    """A clamp round the barrel by the gas block with both legs folded forward."""
    barrel_z = .017  # the barrel runs this far above the mounting point
    out = [box("yoke", (-.016, .016), (-.012, .012), (-.012, .004), METAL, bevel=.003),
           lathe("clamp_band", [(-.007, .0125), (.007, .0125)], METAL_L, z=barrel_z),
           box("ear_left", (-.0150, -.0095), (-.007, .007), (.002, barrel_z), METAL, bevel=.001),
           box("ear_right", (.0095, .0150), (-.007, .007), (.002, barrel_z), METAL, bevel=.001),
           drum("hinge", (-.021, .002, -.011), (.021, .002, -.011), .0050, STEEL_D, 10)]
    for s in (-1, 1):
        x = s * .0175
        out.append(drum("leg", (x, .004, -.012), (x * .8, .175, -.016), .0046, METAL_L, 8))
        out.append(drum("leg_inner", (x * .8, .168, -.0158), (x * .75, .215, -.0170), .0032, STEEL, 8))
        out.append(box("foot", sorted((x * .75 - .006, x * .75 + .006)), (.213, .222), (-.025, -.010), STEEL_D,
                       bevel=.0015))
        out.append(drum("leg_lock", (x * .85, .128, -.015), (x * .85, .142, -.0153), .0062, METAL_D, 10))
    join("clamp_on_bipod", out)
    return []


def weapon_flashlight_clamp():
    """A hand torch taped and hose-clamped to the side of the handguard."""
    x = .0185
    out = [lathe("body", [(-.068, .0135), (-.062, .0160), (.046, .0160), (.054, .0150)], METAL_L, x),
           lathe("head", [(.050, .0165), (.068, .0215), (.094, .0215), (.096, .0200)], METAL, x),
           lathe("lens", [(.0955, .0180), (.0972, .0180)], GLASS, x),
           lathe("cap", [(-.078, .0120), (-.074, .0170), (-.062, .0170)], METAL, x),
           lathe("button_tail", [(-.083, .0060), (-.077, .0060)], BLACK, x, sides=8),
           box("switch", (x + .013, x + .020), (-.014, .006), (-.004, .004), BLACK, bevel=.0012),
           box("saddle", (-.0035, x - .010), (-.040, .028), (-.011, .011), METAL_D, bevel=.0015)]
    for y in (-.036, .018):
        out.append(lathe("tape", [(y, .0174), (y + .014, .0174)], BLACK, x))
        out.append(box("strap", (-.0045, x - .006), (y + .002, y + .012), (-.0140, .0140), BLACK, bevel=.001))
    out.append(drum("clamp_screw", (x, -.029, .0170), (x, -.029, .0215), .0040, STEEL, 8))
    join("weapon_flashlight_clamp", out)
    return []


PARTS = {
    "slant_compensator": (slant_compensator, 0.075, (0, .004, 0)),
    "side_dovetail_mount": (side_dovetail_mount, 0.17, (0, 0, .018)),
    "scope_4x_east": (scope_4x_east, 0.40, (0, 0, .045)),
    "scope_4x_west": (scope_4x_west, 0.27, (0, 0, .028)),
    "clamp_on_bipod": (clamp_on_bipod, 0.29, (0, .10, 0)),
    "weapon_flashlight_clamp": (weapon_flashlight_clamp, 0.22, (0, .006, 0)),
}

if __name__ == "__main__":
    for part_id, (build, frame, target) in PARTS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        markers = build()
        empty("Attach", (0, 0, 0))
        for name, position in markers:
            empty(name, position)
        save(part_id, "parts")
        render(os.path.join(ROOT, "assets", "source", "parts", part_id + "_preview.png"), (-0.9, -0.65, 0.45), frame,
               (720, 540), target)
