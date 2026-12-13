"""Burnt-out medium tank (build_tank.py, variant "burnt"), from its four-view sheet: rust all over, turret hatches
thrown open, driver's hatch gone, engine grilles sprung, fuel drums burst, a fender tank and a stowage lid ripped open,
seats burnt to their frames. The tank is built as usual and then wrecked here."""
import bpy
from mathutils import Matrix

import apc_burnt  # noqa: F401  (registers the charred skin)
import sedan_burnt as wreck
import vehicle as V
from apc_wheeled_burnt import ragged, swing

CELLS = {"Lens": (15, 1), "Red": (9, 0)}                      # over build_tank's: the lamps are burnt out
# a darker, flatter rust than the cars': broad plates with bare grey steel and soot, as on the sheet
wreck.SKINS["wreck_tank"] = ((92, 64, 48), (((112, 74, 52), 0.30, 7), ((62, 46, 38), 0.28, 5), ((136, 84, 52), 0.14, 11),
                                            ((40, 35, 32), 0.10, 9), ((112, 104, 94), 0.07, 13)))
wreck.RISE["wreck_tank"] = (0.15, -0.12, 0.28, -0.25, 0.30)
wreck.ROUGH["wreck_tank"] = 0.6
SKIN_OF = {"Paint": "wreck_tank", "Under": "wreck_tank", "Metal": "wreck_metal", "Gun": "wreck_metal",
           "Engine": "wreck_metal", "Brass": "wreck_metal", "Track": "wreck_metal", "Pad": "wreck_metal",
           "Inner": "wreck_char", "Seat": "wreck_char"}
DRUM_X, DRUM_Y, DRUM_Z = 0.57, -3.07, 1.64


def stowage(B):
    """The fender fuel tank on the right, burst open and buckled."""
    w = B.shop("Paint", "Inner")
    w.box((1.40, 0.12, 1.352), (0.262, 1.25, 0.024), "Inner")
    w.box((1.277, 0.12, 1.45), (0.024, 1.27, 0.19), "Paint")
    for y in (-0.503, 0.743):
        w.box((1.405, y, 1.45), (0.262, 0.024, 0.184), "Paint")
    for a, b in (((1.523, 0.755, 1.54), (1.475, 0.125, 1.50)), ((1.475, 0.113, 1.502), (1.535, -0.515, 1.56))):
        w.bar(a, b, (0.026, 0.11), "Paint", chamfer=0.0)
    w.box((1.40, 0.12, 1.40), (0.24, 0.03, 0.09), "Inner", rot=(0, 0, 14))                   # a baffle left inside
    B.built(w, "BurstTank")


def drums(B):
    """Both rear drums, hollow, with a ragged hole burst through the top."""
    for s, letter in ((-1, "L"), (1, "R")):
        x = s * DRUM_X
        w = B.shop("Paint", "Inner")
        w.cylinder((x, DRUM_Y, DRUM_Z), 0.255, 0.66, "Paint", sides=14, rot=(0, 90, 0))
        ob = B.built(w, "Drum_" + letter)
        B.PIECES.pop()                                                          # checked again once it is holed
        m = ob.modifiers.new("shell", "SOLIDIFY")
        m.thickness, m.offset, m.use_even_offset, m.material_offset = 0.02, -1.0, True, 1
        V.apply_modifiers(ob)
        V.boolean(ob, B.S.Cutters(B.A.ME).prism(ragged(x, DRUM_Y - 0.09, 0.15), B.along_z, 1.72, 2.05), "DIFFERENCE")
        B.A.repaint_cuts(ob)
        V.dissolve_extra(ob)
        B.PIECES.append((ob, V.check_object(ob)))
    w = B.shop("Under")
    for s in (-1, 1):
        for x in (0.40, 0.74):
            B.S.band(w, "Under", B.ngon(DRUM_Y, DRUM_Z, 0.268, 14), B.ngon(DRUM_Y, DRUM_Z, 0.250, 14), B.along_x,
                     s * x - 0.022, s * x + 0.022)
    B.built(w, "Straps")


def lid(B):
    """The rear left stowage lid, ripped."""
    _, s, y0, y1 = next(b for b in B.BOXES if b[0] == "L2")
    mid, long = (y0 + y1) / 2, y0 - y1
    w = B.shop("Paint", "Metal")
    w.box((s * 1.295, mid, 1.558), (0.49, long, 0.036), "Paint", chamfer=0.008)
    ob = B.built(w, "Box_L2", (s * 1.54, mid, 1.56))
    B.PIECES.pop()
    tear = [(-1.11, -1.80), (-1.16, -1.96), (-1.12, -2.04), (-1.13, -2.32), (-1.30, -2.16), (-1.40, -2.09),
            (-1.33, -2.00), (-1.36, -1.93)]
    V.boolean(ob, B.S.Cutters(B.A.ME).prism(tear, B.along_z, 1.45, 1.68), "DIFFERENCE")
    B.A.repaint_cuts(ob)
    V.dissolve_extra(ob)
    B.PIECES.append((ob, V.check_object(ob)))


def seats(B):
    w = B.shop("Seat", "Metal")
    x = B.DRIVER[0]
    w.box((x, 1.42, 0.66), (0.20, 0.22, 0.28), "Metal")
    wreck.frame(w, (x - 0.20, 1.23, 0.84), (x + 0.20, 1.23, 0.84), (x + 0.20, 1.63, 0.84), (x - 0.20, 1.63, 0.84), 2, 2)
    wreck.frame(w, (x - 0.19, 1.23, 0.90), (x + 0.19, 1.23, 0.90), (x + 0.19, 1.16, 1.36), (x - 0.19, 1.16, 1.36), 3, 2)
    B.built(w, "Seats")
    w = B.shop("Seat", "Metal")
    for cx, cy in ((-0.45, 0.30), (-0.45, -0.45), (0.50, -0.35)):
        w.cylinder((cx, cy, 0.82), 0.035, 0.38, "Metal", sides=6)
        wreck.frame(w, (cx - 0.15, cy - 0.15, 1.01), (cx + 0.15, cy - 0.15, 1.01), (cx + 0.15, cy + 0.15, 1.01),
                    (cx - 0.15, cy + 0.15, 1.01), 2, 1)
        wreck.frame(w, (cx - 0.13, cy - 0.17, 1.08), (cx + 0.13, cy - 0.17, 1.08), (cx + 0.13, cy - 0.21, 1.34),
                    (cx - 0.13, cy - 0.21, 1.34), 1, 2)
    B.built(w, "CrewSeats", parent="Turret")


def finish_b(B):
    """The second tank's wreck (build_tank_b.py), from its own sheet: the same rust, both turret hatches thrown back,
    the bustle cap gone, the right front fender crumpled, holes through the flaps and the seats burnt to their frames."""
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES}
    for name in ("Seats", "CrewSeats"):
        gone = pieces.pop(name)
        B.PIECES[:] = [(o, r) for o, r in B.PIECES if o != gone]
        V.remove(gone)

    swing(pieces["CupolaHatch"], (1, 0, 0), 118)                          # standing open, leaning back
    swing(pieces["LoaderHatch"], (1, 0, 0), 118)
    for v in pieces["Trim"].data.vertices:                                # the right front corner, crumpled
        if v.co.x > 1.45 and v.co.y > 3.15:
            v.co.z -= 0.16
            v.co.y -= 0.05

    turret = pieces["Turret"]                                             # the bustle cap, blown off
    wreck.drop_parts(turret, lambda lo, hi: lo.z > 2.8 and abs((lo.x + hi.x) / 2 + 0.48) < 0.03
                     and abs((lo.y + hi.y) / 2 + 0.90) < 0.03)
    w = B.shop("Black", "Paint")
    B.prism(w, "Black", ragged(-0.46, -0.95, 0.17), B.along_z, 2.898, 2.908)
    B.ring(w, "Paint", [(0.17, 2.89), (0.215, 2.89), (0.205, 2.945), (0.17, 2.945)], (-0.46, -0.95), 12)
    V.join(turret, [w.build(B.PREFIX + "Turret_Hole", B.COLLECTION)[0]])

    w = B.shop("Black")
    slope = lambda u, v, d: (u, v, 1.28 + (3.46 - v) * 1.294 + d)          # the front of the fender  # noqa: E731
    for x, y, r in ((-1.25, 3.37, 0.07), (1.15, 3.36, 0.05), (-1.55, 3.34, 0.04)):
        B.prism(w, "Black", ragged(x, y, r), slope, 0.002, 0.008)
    B.built(w, "Scraps")

    w = B.shop("Seat", "Metal")
    w.box((0.0, 1.76, 0.73), (0.20, 0.22, 0.32), "Metal")
    wreck.frame(w, (-0.20, 1.57, 0.92), (0.20, 1.57, 0.92), (0.20, 1.97, 0.92), (-0.20, 1.97, 0.92), 2, 2)
    wreck.frame(w, (-0.19, 1.57, 0.98), (0.19, 1.57, 0.98), (0.19, 1.50, 1.44), (-0.19, 1.50, 1.44), 3, 2)
    B.built(w, "Seats")
    w = B.shop("Seat", "Metal")
    for cx, cy in ((0.52, 0.42), (0.52, -0.22), (-0.48, -0.18)):
        w.cylinder((cx, cy, 0.92), 0.035, 0.44, "Metal", sides=6)
        wreck.frame(w, (cx - 0.15, cy - 0.15, 1.15), (cx + 0.15, cy - 0.15, 1.15), (cx + 0.15, cy + 0.15, 1.15),
                    (cx - 0.15, cy + 0.15, 1.15), 2, 1)
        wreck.frame(w, (cx - 0.13, cy - 0.17, 1.22), (cx + 0.13, cy - 0.17, 1.22), (cx + 0.13, cy - 0.21, 1.48),
                    (cx - 0.13, cy - 0.21, 1.48), 1, 2)
    B.built(w, "CrewSeats", parent="Turret")

    return wreck.textured(B, {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES
                              if not o.name.endswith("Glass")}, SKIN_OF) + [
        (o, r) for o, r in B.PIECES if o.name.endswith("Glass")]


def finish(B):
    bpy.context.view_layer.update()
    pieces = {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES}
    gone = ("DriverHatch", "Seats", "CrewSeats", "Box_L2")
    for name in gone:
        V.remove(pieces[name])
    B.PIECES[:] = [(o, r) for o, r in B.PIECES if o not in [pieces[n] for n in gone]]
    for name in gone:
        del pieces[name]

    trim = pieces["Trim"]
    wreck.drop_parts(trim, lambda lo, hi: lo.y < -3.2 and hi.z > 1.8)                          # drums and straps
    wreck.drop_parts(trim, lambda lo, hi: lo.x > 1.2 and abs(hi.y - lo.y - 1.27) < 0.03)       # right fuel tank
    for name, x in (("Grille_L", -0.455 + 0.153 * 0.5), ("Grille_R", 0.455 - 0.153 * 0.5)):    # a slat burnt out
        wreck.drop_parts(pieces[name], lambda lo, hi, x=x: abs(hi.y - lo.y - 0.48) < 0.02
                         and abs((lo.x + hi.x) / 2 - x) < 0.09)
        swing(pieces[name], (1, 0, 0), -17, (0.0, 0.42, 0.0))                                  # sprung at the back
    swing(pieces["CommanderHatch"], (1, 0, 0), 88)                       # upright, clear of the antenna
    swing(pieces["LoaderHatch"], (1, 0, 0), 175)                           # flipped back,
    pieces["LoaderHatch"].data.transform(Matrix.Translation((0, 0, 0.026)))      # lying on the ring

    stowage(B)
    drums(B)
    lid(B)
    seats(B)

    w = B.shop("Black", "Metal")
    for s, y, z, r in ((1, 2.97, 1.19, 0.09), (-1, 2.86, 1.29, 0.05)):                         # holes in the flaps
        slope = lambda u, v, d: (u, v, 0.99 + (3.20 - v) * 0.875 + d)                          # noqa: E731
        B.prism(w, "Black", ragged(s * 1.22, y, r), slope, 0.002, 0.008)
    w.box((B.DRIVER[0] + 0.19, B.DRIVER[1] - 0.19, B.DECK + 0.025), (0.13, 0.10, 0.03), "Metal", rot=(0, 0, 40))
    B.built(w, "Scraps")

    return wreck.textured(B, {o.name.removeprefix(B.PREFIX): o for o, _ in B.PIECES
                              if not o.name.endswith("Glass")}, SKIN_OF) + [
        (o, r) for o, r in B.PIECES if o.name.endswith("Glass")]
