"""Burnt-out tracked carrier (build_apc.py, variant "burnt"), from its four-view sheet: left track broken with a road
wheel gone, ramp down, hatches blown open or off, seats burnt to their frames, dented side plates, bent gun barrel, no
glass, rust and soot all over. The carrier is built as usual and then wrecked here."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import sedan_burnt as wreck
import vehicle as V

CELLS = {"Lens": (15, 1), "Track": (6, 1), "Pad": (6, 1), "Red": (9, 0)}      # over build_apc's
wreck.SKINS["wreck_char"] = ((54, 48, 44), (((78, 66, 56), 0.28, 9), ((34, 30, 28), 0.30, 7), ((92, 60, 42), 0.14, 13),
                                            ((104, 96, 88), 0.06, 23)))
wreck.RISE["wreck_char"] = (0.25, -0.20, 0.40, 0.30)
SKIN_OF = {"Paint": "wreck_rust", "Metal": "wreck_metal", "Gun": "wreck_metal", "Engine": "wreck_metal",
           "Inner": "wreck_char", "Seat": "wreck_char"}


def arc(centre, radius, start, end):
    """Points [(y, z)] round a wheel, angles in degrees from +y towards +z."""
    count = max(2, int(abs(end - start) / 12))
    return [(centre[0] + radius * math.cos(math.radians(start + (end - start) * k / count)),
             centre[1] + radius * math.sin(math.radians(start + (end - start) * k / count))) for k in range(count + 1)]


# open strands of the broken left track, [(y, z)], counter-clockwise; round the end wheels like the whole track
FRONT_STRAND = ([(-0.35, 0.034)] + arc((1.41, 0.36), 0.326, -90, -67) + arc((2.08, 0.59), 0.275, -67, 92)
                + [(0.96, 0.725), (0.23, 0.715), (-0.17, 0.68), (-0.43, 0.55), (-0.69, 0.28), (-0.86, 0.07)])
REAR_STRAND = ([(-1.30, 0.70), (-1.46, 0.725), (-1.62, 0.775)] + arc((-1.97, 0.56), 0.26, 90, 247)
               + arc((-1.32, 0.36), 0.326, 247, 270) + [(-0.90, 0.034), (-0.70, 0.17), (-0.56, 0.36)])
LOOSE = [(-2.70, 0.075), (-2.52, 0.034), (-2.30, 0.040), (-2.16, 0.115), (-2.00, 0.036), (-1.78, 0.034)]
# the rear hatch lid, torn off and lying back over the roof: outline (x, y)
LID = [(0.64, -1.69), (0.69, -2.05), (-0.55, -2.24), (-0.63, -1.75), (0.13, -1.59)]


def lid(u, v, d):                                   # a tilted plane: the rear end stands higher
    return (u, v, 2.02 + (-1.55 - v) * 0.30 + d)


def dent(B, body, side, outline, apex):
    """A hollow pushed into a side plate: pyramid cutter with the outline [(y, z)] on the face and its tip inside."""
    w = V.cutter_workshop()
    face = [w.bm.verts.new((side * (B.HALF - 0.001), y, z)) for y, z in outline]
    out = [w.bm.verts.new((side * (B.HALF + 0.06), y, z)) for y, z in outline]
    tip = w.bm.verts.new((side * (B.HALF - 0.036), *apex))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        w.bm.faces.new((face[i], face[j], tip))
        w.bm.faces.new((face[i], out[i], out[j], face[j]))
    w.bm.faces.new(out[::-1])
    bmesh.ops.recalc_face_normals(w.bm, faces=w.bm.faces[:])
    dent.count += 1
    V.boolean(body, V.finish_cutter(w, f"{B.PREFIX}Cutter_Dent_{dent.count}", B.COLLECTION), "DIFFERENCE")


dent.count = 0


def tilt(ob, degrees):
    ob.rotation_euler.x = math.radians(degrees)
    bpy.context.view_layer.update()


def low_point(obs):
    bpy.context.view_layer.update()
    return min((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices)


def seats(B):
    w = B.shop("Seat", "Metal", "Paint", "Red")
    x, y = B.DRIVER[0], B.DRIVER[1] - 0.12
    w.box((x, y, 0.62), (0.20, 0.22, 0.34), "Metal")
    wreck.frame(w, (x - 0.21, y - 0.21, 0.84), (x + 0.21, y - 0.21, 0.84), (x + 0.21, y + 0.21, 0.84),
                (x - 0.21, y + 0.21, 0.84), 2, 2)
    wreck.frame(w, (x - 0.20, y - 0.23, 0.88), (x + 0.20, y - 0.23, 0.88), (x + 0.20, y - 0.31, 1.42),
                (x - 0.20, y - 0.31, 1.42), 3, 2)
    w.bar((x, y, 0.78), (x, y, 0.84), (0.07, 0.07), "Metal", chamfer=0.0)
    cx, cy = B.CUPOLA                                             # commander's stool
    w.cylinder((cx, cy - 0.05, 0.86), 0.04, 0.82, "Metal", sides=8)
    w.cylinder((cx, cy - 0.05, 1.29), 0.17, 0.025, "Seat", sides=10)
    for s in (-1, 1):                                             # bench frames on diagonal braces
        wreck.frame(w, (s * 0.66, -1.89, 1.07), (s * 1.05, -1.89, 1.07), (s * 1.05, -0.55, 1.07),
                    (s * 0.66, -0.55, 1.07), 4, 1)
        wreck.frame(w, (s * 1.245, -1.89, 1.20), (s * 1.245, -0.55, 1.20), (s * 1.245, -0.55, 1.62),
                    (s * 1.245, -1.89, 1.62), 1, 2)
        for by in (-1.80, -0.66):
            w.bar((s * 0.68, by, 1.05), (s * 0.80, by, 0.60), (0.035, 0.035), "Metal", chamfer=0.0)
        w.box((s * 0.68, -1.55, 0.58), (0.24, 0.34, 0.25), "Paint", chamfer=0.012)
    w.cylinder((0.74, -0.30, 0.68), 0.075, 0.44, "Red", sides=8)
    return B.built(w, "Seats")


def finish(B):
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES}
    for name in ("DriverGlass", "CupolaGlass", "RampGlass", "DriverHatch", "EngineLid", "Wheel_L4", "Seats", "Track_L",
                 "CargoHatch"):
        V.remove(pieces.pop(name))
    B.PIECES.clear()                                              # built() appends the replacements here

    # broken track: two strands still on the wheels, a loose piece on the ground behind
    w = B.shop("Track", "Pad")
    for strand in (FRONT_STRAND, REAR_STRAND):
        B.links(w, -B.TRACK_X, *B.resample(strand, False), closed=False)
    pieces["Track_L"] = B.built(w, "Track_L", (-B.TRACK_X, 0.0, 0.5))
    w = B.shop("Track", "Pad")
    B.links(w, -1.55, *B.resample(LOOSE, False), closed=False)
    pieces["Debris"] = B.built(w, "Debris")

    w = B.shop("Paint", "Metal")                                  # rear hatch lid
    B.prism(w, "Paint", LID, lid, 0.0, 0.045)
    for x, y in ((-0.45, -1.80), (0.45, -1.72)):
        B.prism(w, "Metal", B.base_rect(x - 0.035, x + 0.035, y - 0.08, y + 0.05), lid, 0.043, 0.075)
    pieces["CargoHatch"] = B.built(w, "CargoHatch", lid(0.0, -1.66, 0.0))

    pieces["Seats"] = seats(B)
    wreck.drop_parts(bpy.data.objects[B.PREFIX + "Suspension"],              # the arm of the lost wheel went with it
                     lambda lo, hi: hi.x < 0 and lo.y > -0.75 and hi.y < -0.30)

    w = B.shop("Black", "Metal", "Track", "Paint")                # what the fire left lying about
    for x, y in ((-0.47, 1.28), (-0.76, 1.37), (-1.05, 1.28), (-1.16, 0.99)):         # empty vision blocks
        d = Vector((x - B.DRIVER[0], y - B.DRIVER[1])).normalized()
        w.box((x + d.x * 0.032, y + d.y * 0.032, 2.02), (0.11, 0.012, 0.055), "Black",
              rot=(0, 0, math.degrees(math.atan2(-d.x, d.y))))
    for z in (1.06, 1.21):                                        # spare track links bolted to the nose
        B.prism(w, "Track", B.base_rect(-1.29, -0.94, z, z + 0.10), B.glacis, 0.004, 0.05)
        for x in (-1.22, -1.01):
            B.prism(w, "Metal", B.base_rect(x - 0.03, x + 0.03, z + 0.02, z + 0.12), B.glacis, 0.048, 0.075)
    w.tube([B.glacis(0.38, 1.90, 0.04), B.glacis(0.18, 1.86, 0.05), B.glacis(0.02, 1.83, 0.05),
            B.glacis(-0.10, 1.84, 0.03)], 0.016, "Metal", sides=4)
    w.tube([(0.02, 1.27, 1.97), (-0.03, 1.18, 1.93), (-0.12, 1.05, 1.70), (-0.14, 0.90, 1.66)], 0.016, "Black", sides=4)
    w.tube([(-0.68, B.rear_y(1.15) + 0.04, 1.15), (-0.68, -2.93, 0.24)], 0.016, "Metal", sides=4)     # ramp stay
    w.cylinder((-0.68, -2.93, 0.25), 0.045, 0.16, "Metal", sides=6, rot=(60, 0, 0))
    pieces["Scraps"] = B.built(w, "Scraps")

    cx, cy = B.CUPOLA
    w = B.shop("Black")
    for angle in (22, 158, 202, 338):
        a = math.radians(angle)
        d = (math.cos(a), math.sin(a))
        w.box((cx + d[0] * 0.379, cy + d[1] * 0.379, 2.208), (0.13, 0.02, 0.065), "Black",
              rot=(43, 0, math.degrees(math.atan2(-d[0], d[1]))))
    V.join(pieces["Cupola"], [w.build(B.PREFIX + "Cupola_Add", B.COLLECTION)[0]])

    wreck.drop_parts(pieces["MG"], lambda lo, hi: lo.y > 0.90)    # barrel and muzzle, bent
    w = B.shop("Gun")
    w.tube([(0, 0.93, 2.515), (0, 1.15, 2.505), (0, 1.34, 2.455), (0, 1.54, 2.405)], 0.022, "Gun", sides=6)
    V.join(pieces["MG"], [w.build(B.PREFIX + "MG_Add", B.COLLECTION)[0]])

    w = B.shop("Paint")                                           # the cupola lid stands open, its rim showing
    B.ring(w, "Paint", [(0.215, 2.316), (0.265, 2.316), (0.265, 2.34), (0.215, 2.34)], B.CUPOLA, 10)
    V.join(pieces["CupolaHatch"], [w.build(B.PREFIX + "CupolaHatch_Add", B.COLLECTION)[0]])
    tilt(pieces["CupolaHatch"], 123)

    body = pieces["Body"]
    dent(B, body, -1, [(0.46, 1.50), (0.14, 1.68), (-0.50, 1.74), (-0.20, 1.60), (0.02, 1.47)], (0.08, 1.60))
    dent(B, body, -1, [(-1.52, 1.40), (-1.63, 1.55), (-1.84, 1.54), (-1.68, 1.46)], (-1.67, 1.49))
    dent(B, body, -1, [(-1.08, 1.945), (-1.30, 1.84), (-1.52, 1.945), (-1.30, 2.02)], (-1.30, 1.925))
    dent(B, body, 1, [(0.62, 1.48), (0.36, 1.68), (0.06, 1.52), (0.34, 1.38)], (0.36, 1.52))
    B.repaint_cuts(body)
    V.dissolve_extra(body)

    degrees = 90.0                                                # ramp down until its lip meets the ground
    while degrees < 110.0:
        tilt(pieces["Ramp"], degrees)
        if low_point([pieces["Ramp"], pieces["RampDoor"]]) <= 0.004:
            break
        degrees += 0.25
    print("RAMP down", degrees)
    bpy.context.view_layer.update()
    print("LOW", sorted((round(low_point([o]), 3), n) for n, o in pieces.items())[:4])
    return wreck.textured(B, pieces, SKIN_OF)
