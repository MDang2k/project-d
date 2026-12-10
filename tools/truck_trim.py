"""Glass, frames, lamps, bumper, mirrors, grille, spare wheel and cab interior of the cargo truck (tools/build_truck.py).
Shapes are shared with the sedan and the small car. `B` is what build_truck shares."""
import bpy

import vehicle as V
import workshop as W

import sedan_body as S
import sedan_interior as I
import sedan_trim as T
import small_body as small
import truck_body as body

DRIVER_X = -0.50
SLOTS = {"Glovebox": [(0.45, 1.74, 1.86)], "FrontSeat": [(0.45, 1.10, 1.59)],
         "Cargo": [(x, y, 1.37) for y in (-0.30, -1.00, -1.70, -2.40, -3.10) for x in (-0.55, 0.55)]}


def obj(B, name):
    return bpy.data.objects[B.PREFIX + name]


def seal(w, outline, to3d, proud=0.008):
    S.band(w, "Trim", V.inset(outline, -0.025), V.inset(outline, 0.012), to3d, -0.038, proud)


def glass(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        door = obj(B, "Door_" + lr)
        out.append(T.pane(B, "Glass_Door_" + lr, body.WIN, body.side(s), door))
        w, name = T.piece(B, "Trim_Door_" + lr, ("Trim", "Chrome", "Mirror"))
        seal(w, body.WIN, body.side(s), 0.006)
        S.prism_on(w, "Trim", T.rect(1.425, 1.455, 1.995, 2.450), body.side(s), -0.034, 0.004)     # vent window post
        x = small.hit(door, (s * 2, 1.05, 1.88), (-s, 0, 0)).x
        w.box((x + s * 0.016, 1.05, 1.88), (0.026, 0.19, 0.030), "Chrome", chamfer=0.008)           # handle
        # mirror in a tube frame
        arm = [(s * 0.955, 1.80, 2.44), (s * 1.40, 1.66, 2.44), (s * 1.42, 1.66, 2.36), (s * 1.42, 1.66, 1.98),
               (s * 1.38, 1.67, 1.90), (s * 0.955, 1.80, 1.74)]
        for p, q in zip(arm, arm[1:]):
            w.bar(p, q, (0.028, 0.028), "Trim", chamfer=0.0, extra=0.016)
        w.box((s * 1.425, 1.665, 2.170), (0.120, 0.075, 0.330), "Trim", chamfer=0.028)
        w.box((s * 1.425, 1.625, 2.170), (0.092, 0.008, 0.290), "Mirror")
        T.join_into(B, "Door_" + lr, w, name)

    for screen, lr in ((body.SCREEN, "L"), (body.mirrored(body.SCREEN), "R")):
        out.append(T.pane(B, "Glass_Windscreen_" + lr, screen, body.FRONT_PLANE))
    out.append(T.pane(B, "Glass_Back", body.REAR_WIN, lambda u, v, d: (u, 0.690 - d, v)))

    w, name = T.piece(B, "Trim_Windows", ("Trim", "Chrome", "Mirror"))
    for screen in (body.SCREEN, body.mirrored(body.SCREEN)):
        seal(w, screen, body.FRONT_PLANE)
    seal(w, body.REAR_WIN, lambda u, v, d: (u, 0.690 - d, v), 0.006)
    for x0, x1 in ((-0.55, -0.20), (0.20, 0.55)):                                                   # wipers, hung from above
        w.bar(body.FRONT_PLANE(x0, 2.22, 0.022), body.FRONT_PLANE(x1, 2.34, 0.022), (0.018, 0.022), "Trim", chamfer=0.003)
        w.bar(body.FRONT_PLANE((x0 + x1) / 2, 2.28, 0.026), body.FRONT_PLANE(x1 + 0.04, 2.535, 0.008), (0.012, 0.012),
              "Chrome", chamfer=0.0)
    w.box((0, 1.66, 2.500), (0.22, 0.030, 0.070), "Chrome", chamfer=0.010)                          # interior mirror
    w.box((0, 1.643, 2.500), (0.20, 0.006, 0.054), "Mirror")
    w.bar((0, 1.66, 2.52), (0, 1.69, 2.645), (0.012, 0.012), "Trim", chamfer=0.0)
    out.append(T.built(B, w, name))
    return out


def nose(B):
    """Grille slats on the fixed nose, louvres on the hood sides."""
    shell, lid = obj(B, "Body"), obj(B, "Hood")
    w, name = T.piece(B, "Trim_Nose", ("Trim", "Paint", "Chrome"))
    for k in range(6):
        z = 1.130 + k * 0.094
        w.box((0, 3.272, z), (0.950, 0.016, 0.046), "Trim", chamfer=0.006)
    w.box((0, 3.275, 1.690), (0.300, 0.020, 0.060), "Chrome", chamfer=0.008)
    for x in (-0.515, 0.515):
        w.box((x, 3.268, 1.370), (0.045, 0.028, 0.600), "Paint", chamfer=0.008)
    out = [T.built(B, w, name)]
    w, name = T.piece(B, "Trim_Hood", ("Trim",))
    for s in (-1, 1):
        for k in range(10):
            y = 2.28 + k * 0.070
            x = small.hit(lid, (s * 2, y, 1.575), (-s, 0, 0)).x
            w.box((x + s * 0.002, y, 1.575), (0.014, 0.026, 0.135), "Trim")
    T.join_into(B, "Hood", w, name)
    return out


def front(B):
    w, name = T.piece(B, "BumperFront", ("Chassis", "Metal", "Trim"))
    run = [(-1.270, 3.330), (-0.960, 3.485), (0.960, 3.485), (1.270, 3.330)]
    S.band(w, "Chassis", run, [(x, y - 0.130) for x, y in run], lambda u, v, d: (u, v, d), 0.775, 1.040, closed=False)
    for x in (-0.45, 0.45):
        for dx in (-0.05, 0.05):                                                                    # shackles
            w.bar((x + dx, 3.500, 0.880), (x + dx, 3.500, 0.800), (0.028, 0.032), "Metal", chamfer=0.0)
        w.bar((x - 0.065, 3.500, 0.800), (x + 0.065, 3.500, 0.800), (0.028, 0.032), "Metal", chamfer=0.0)
        w.box((x, 3.493, 0.905), (0.085, 0.050, 0.080), "Metal", chamfer=0.010)
        w.bar((x, 3.30, 1.00), (x, 3.40, 1.13), (0.050, 0.040), "Chassis", chamfer=0.0)             # hooks on top
        w.bar((x, 3.40, 1.13), (x, 3.33, 1.17), (0.050, 0.040), "Chassis", chamfer=0.0, extra=0.02)
    out = [T.built(B, w, name, origin=(0, 3.35, 0.91))]
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        at = (s * 0.850, 3.125, 1.225)
        w.lathe([(-0.060, 0.128), (0.018, 0.128), (0.040, 0.106)], "Chrome", sides=12, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.024, 0.104), (0.046, 0.084), (0.060, 0.0)], "Headlight", sides=12, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
        w, name = T.piece(B, "Indicator_F" + lr, ("Amber", "Chrome"))
        at = (s * 1.110, 3.125, 1.205)
        w.lathe([(-0.030, 0.052), (0.012, 0.052), (0.022, 0.040)], "Chrome", sides=10, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.014, 0.040), (0.036, 0.024), (0.040, 0.0)], "Amber", sides=10, rot=(-90, 0, 0), pos=at)
        w.lathe([(-0.020, 0.036), (0.030, 0.036), (0.060, 0.0)], "Amber", sides=8, pos=(s * 1.090, 2.720, 1.455))  # side
        out.append(T.built(B, w, name, origin=at))
    return out


def rear(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red", "Chassis", "Plate"))
        x0, x1 = sorted((s * 0.725, s * 1.025))
        w.box((s * 0.80, -3.305, 0.900), (0.66, 0.030, 0.330), "Chassis", chamfer=0.006)            # bracket plate
        w.bar((s * 0.46, -3.28, 0.99), (s * 0.55, -3.29, 0.99), (0.050, 0.050), "Chassis", chamfer=0.0)
        S.prism_on(w, "Chrome", T.rect(x0, x1, 0.920, 1.030, 0.030), T.face_y, -3.300, -3.338)
        amber = (x0 + 0.014, x0 + 0.105) if s < 0 else (x1 - 0.105, x1 - 0.014)         # at the outer end
        red = (x0 + 0.108, x1 - 0.014) if s < 0 else (x0 + 0.014, x1 - 0.108)
        for (a, b), mat in ((amber, "Amber"), (red, "Red")):
            S.prism_on(w, mat, T.rect(a, b, 0.934, 1.016), T.face_y, -3.320, -3.346)
        if s < 0:
            w.box((s * 0.875, -3.325, 0.820), (0.300, 0.016, 0.120), "Plate", chamfer=0.006)
        out.append(T.built(B, w, name, origin=(s * 0.875, -3.31, 0.975)))
    return out


def spare(B):
    w = W.Workshop(B.mats("Tyre", "Rim", "Hubcap", "Chassis"), 55)
    at, turn = (0, 0.410, 1.725), (90, 0, 0)
    w.lathe([(-0.150, 0.400), (-0.105, 0.520), (0.105, 0.520), (0.150, 0.400), (0.110, 0.320)], "Tyre", sides=14,
            rot=turn, pos=at)
    w.lathe([(0.095, 0.310), (0.162, 0.320), (0.130, 0.270)], "Rim", sides=14, rot=turn, pos=at)
    w.lathe([(0.125, 0.260), (0.150, 0.180), (0.140, 0.100), (0.175, 0.080), (0.178, 0.0)], "Hubcap", sides=14, rot=turn,
            pos=at)
    for s in (-1, 1):                                                                               # carrier
        w.bar((s * 0.30, 0.52, 1.09), (s * 0.30, 0.52, 1.55), (0.070, 0.050), "Chassis", chamfer=0.0)
    return [T.built(B, w, B.PREFIX + "Spare")]


def interior(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for x in (-0.50, 0.46):
        w.box((x, 1.060, 1.278), (0.46, 0.46, 0.250), "Dash")                                       # seat base
        w.box((x, 1.080, 1.455), (0.58, 0.54, 0.130), "Seat", chamfer=0.050)
        w.box((x, 0.850, 1.830), (0.58, 0.120, 0.620), "Seat", chamfer=0.045, rot=(5, 0, 0))
    seats = w.build(B.PREFIX + "Seats", B.COLLECTION)

    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome"), 72)
    w.box((0, 1.855, 1.870), (1.760, 0.130, 0.190), "Dash", chamfer=0.040)
    for dx, r in ((-0.075, 0.052), (0.075, 0.052)):
        w.cylinder((DRIVER_X + dx, 1.786, 1.895), r, 0.016, "Gauge", sides=10, rot=(90, 0, 0))
        w.bar((DRIVER_X + dx, 1.776, 1.895), (DRIVER_X + dx + 0.028, 1.776, 1.920), (0.007, 0.004), "Trim", chamfer=0.0)
    w.box((0.45, 1.786, 1.865), (0.380, 0.012, 0.090), "Trim", chamfer=0.008)                       # glovebox lid
    w.box((0.45, 1.778, 1.888), (0.055, 0.012, 0.014), "Chrome")
    w.tube([(DRIVER_X, 1.57, 1.80), (DRIVER_X, 1.82, 1.50), (DRIVER_X, 1.90, 1.19)], 0.028, "Trim", sides=6)   # column
    for x, top in ((-0.04, 1.58), (0.08, 1.46)):                                                    # gear levers
        w.tube([(x, 1.55, 1.175), (x - 0.01, 1.46, top)], 0.014, "Chrome", sides=6)
        w.lathe([(-0.032, 0.0), (0.0, 0.036), (0.032, 0.0)], "Trim", sides=8, pos=(x - 0.01, 1.455, top + 0.02))
    for x, y0 in ((DRIVER_X - 0.14, 1.78), (DRIVER_X + 0.10, 1.78)):                                # pedals
        w.box((x, y0, 1.215), (0.090, 0.030, 0.130), "Trim", rot=(35, 0, 0))
    dash = w.build(B.PREFIX + "Dash", B.COLLECTION)

    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (DRIVER_X, 1.570, 1.815), 0.240, 0.020, 55.0
    steering = I.steering(B)
    V.empty("Cam_Driver", (DRIVER_X, 1.12, 2.34), collection_name=B.COLLECTION)
    for area, places in SLOTS.items():
        for k, pos in enumerate(places, 1):
            V.empty(f"Slot_{area}_{k}", pos, collection_name=B.COLLECTION, kind="CUBE", size=0.08)
    return [seats, dash, steering]


def build(B):
    pieces = glass(B) + nose(B) + front(B) + rear(B) + spare(B) + interior(B)
    return pieces + [(obj(B, n), None) for n in ("Door_L", "Door_R", "Hood")]
