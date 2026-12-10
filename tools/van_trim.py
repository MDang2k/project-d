"""Glass, frames, lamps, bumpers, trim and interior of the panel van (tools/build_van.py). Shapes are shared with the
sedan and the small car. `B` is what build_van shares."""
import bpy

import vehicle as V
import workshop as W

import sedan_body as S
import sedan_interior as I
import sedan_trim as T
import small_body as small
import van_body as body

DRIVER_X = -0.50
SLOTS = {"Glovebox": [(0.45, 1.80, 1.12)], "FrontSeat": [(0.50, 1.28, 0.99)],
         "Cargo": [(x, y, 0.57) for y in (0.20, -0.45, -1.10, -1.85) for x in (-0.30, 0.30)]}


def obj(B, name):
    return bpy.data.objects[B.PREFIX + name]


def seal(w, outline, to3d, proud=0.008):
    """Black rubber around a window."""
    S.band(w, "Trim", V.inset(outline, -0.022), V.inset(outline, 0.010), to3d, -0.034, proud)


# ---- glass and doors ------------------------------------------------------------------------------------------------
def glass(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        door, slide, rear = obj(B, "Door_" + lr), obj(B, "Door_Slide" + lr), obj(B, "Door_Rear" + lr)
        window = body.REAR_WIN if s < 0 else body.mirrored(body.REAR_WIN)
        out.append(T.pane(B, "Glass_Door_" + lr, body.WIN, body.side(s), door))
        out.append(T.pane(B, "Glass_Quarter_" + lr, body.QUARTER, body.side(s)))
        out.append(T.pane(B, "Glass_Rear_" + lr, window, body.REAR_PLANE, rear))

        w, name = T.piece(B, "Trim_Door_" + lr, ("Trim", "Chrome", "Mirror"))
        seal(w, body.WIN, body.side(s), 0.006)
        S.prism_on(w, "Chrome", T.rect(1.458, 1.480, 1.31, 1.72), body.side(s), -0.030, 0.002)    # vent window post
        x = small.hit(door, (s * 2, 1.08, 1.12), (-s, 0, 0)).x
        w.box((x + s * 0.013, 1.08, 1.12), (0.022, 0.17, 0.028), "Chrome", chamfer=0.008)         # handle
        x = small.hit(door, (s * 2, 1.80, 1.20), (-s, 0, 0)).x
        w.bar((x - s * 0.01, 1.80, 1.20), (s * 0.985, 1.84, 1.40), (0.022, 0.022), "Trim", chamfer=0.0)    # mirror
        w.box((s * 0.995, 1.84, 1.43), (0.075, 0.055, 0.19), "Trim", chamfer=0.022)
        w.box((s * 0.995, 1.810, 1.43), (0.056, 0.006, 0.16), "Mirror")
        T.join_into(B, "Door_" + lr, w, name)

        w, name = T.piece(B, "Trim_Slide_" + lr, ("Chrome", "Paint"))
        x = small.hit(slide, (s * 2, 0.40, 1.12), (-s, 0, 0)).x
        w.box((x + s * 0.003, 0.40, 1.08), (0.010, 0.14, 0.13), "Paint", chamfer=0.003)           # finger recess plate
        w.box((x + s * 0.016, 0.40, 1.13), (0.022, 0.18, 0.030), "Chrome", chamfer=0.008)
        T.join_into(B, "Door_Slide" + lr, w, name)

        w, name = T.piece(B, "Trim_Rear_" + lr, ("Trim", "Chrome", "Plate", "Paint"))
        seal(w, window, body.REAR_PLANE)
        for z in (0.74, 1.15):                                                                    # hinges
            y = small.hit(rear, (s * 0.625, -3, z), (0, 1, 0)).y
            w.box((s * 0.618, y - 0.012, z), (0.055, 0.026, 0.075), "Paint", chamfer=0.008)
        if s < 0:
            y = small.hit(rear, (-0.33, -3, 0.655), (0, 1, 0)).y
            w.box((-0.33, y - 0.007, 0.655), (0.33, 0.016, 0.115), "Plate", chamfer=0.006)
            w.box((-0.33, y - 0.010, 0.800), (0.15, 0.024, 0.040), "Trim", chamfer=0.012)
        else:
            y = small.hit(rear, (0.13, -3, 1.14), (0, 1, 0)).y
            w.box((0.13, y - 0.014, 1.14), (0.19, 0.024, 0.028), "Chrome", chamfer=0.008)
            w.box((0.05, y - 0.008, 1.14), (0.04, 0.020, 0.055), "Chrome", chamfer=0.008)
        T.join_into(B, "Door_Rear" + lr, w, name)

    for screen, lr in ((body.SCREEN, "L"), (body.mirrored(body.SCREEN), "R")):
        out.append(T.pane(B, "Glass_Windscreen_" + lr, screen, body.FRONT_PLANE))

    w, name = T.piece(B, "Trim_Windows", ("Trim", "Chrome", "Mirror"))
    for screen in (body.SCREEN, body.mirrored(body.SCREEN)):
        seal(w, screen, body.FRONT_PLANE)
    for s in (-1, 1):
        seal(w, body.QUARTER, body.side(s), 0.006)
    for x0, x1 in ((-0.55, -0.16), (0.16, 0.55)):                                                 # wipers
        w.bar(body.FRONT_PLANE(x0, 1.355, 0.018), body.FRONT_PLANE(x1, 1.425, 0.018), (0.016, 0.020), "Trim", chamfer=0.003)
        w.bar(body.FRONT_PLANE(x0 + 0.06, 1.300, 0.004), body.FRONT_PLANE((x0 + x1) / 2, 1.392, 0.026), (0.012, 0.012),
              "Chrome", chamfer=0.0)
    w.box((0, 1.66, 1.735), (0.20, 0.028, 0.065), "Chrome", chamfer=0.010)                        # interior mirror
    w.box((0, 1.645, 1.735), (0.18, 0.006, 0.050), "Mirror")
    w.bar((0, 1.66, 1.750), (0, 1.70, 1.815), (0.012, 0.012), "Trim", chamfer=0.0)
    out.append(T.built(B, w, name))
    return out


# ---- roof, gutters, door rails and side strips ----------------------------------------------------------------------
def furniture(B):
    shell = obj(B, "Body")
    w, name = T.piece(B, "Trim_Roof", ("Paint", "Trim"))
    top = lambda x, y: small.hit(shell, (x, y, 3.0), (0, 0, -1)).z
    for s in (-1, 1):
        for y0, y1 in ((-1.82, -0.50), (-0.50, 0.46)):                                            # ribs
            z0, z1 = top(s * 0.335, y0), top(s * 0.335, y1)
            w.bar((s * 0.335, y0, z0 + 0.008), (s * 0.335, y1, z1 + 0.008), (0.055, 0.030), "Paint", chamfer=0.008,
                  extra=0.004)
        rail = [(y, min(roof - 0.14, 1.82), k) for y, roof, k, _ in body.BODY[2:-3]]
        for (y0, z0, k0), (y1, z1, k1) in zip(rail, rail[1:]):                                    # gutter
            w.bar((s * body.side_x(z0) * k0, y0, z0 + 0.012), (s * body.side_x(z1) * k1, y1, z1 + 0.012), (0.030, 0.022),
                  "Paint", chamfer=0.0, extra=0.012)
        w.box((s * 0.862, -1.04, 1.785), (0.030, 0.90, 0.026), "Trim")                            # sliding door rail
        for y0, y1 in ((0.60, 0.82), (-0.84, -0.62), (-2.00, -1.72)):                             # low side strips
            x = small.hit(shell, (s * 2, (y0 + y1) / 2, 0.55), (-s, 0, 0)).x
            w.box((x + s * 0.006, (y0 + y1) / 2, 0.55), (0.016, y1 - y0, 0.030), "Paint", chamfer=0.006)
    for x0, x1 in ((-0.67, 0.0), (0.0, 0.67)):                                                    # seam across the roof
        w.bar((x0, 0.57, top(x0, 0.57) + 0.004), (x1, 0.57, top(x1, 0.57) + 0.004), (0.040, 0.022), "Paint", chamfer=0.006,
              extra=0.006)
    return [T.built(B, w, name)]


# ---- bumpers, front and rear ----------------------------------------------------------------------------------------
def bumper(B, name, sign, runs, y):
    """Chrome bars with a black strip (runs of x positions, each a piece of the bumper)."""
    w, full = T.piece(B, name, ("Chrome", "Trim", "Metal"))
    for xy in runs:
        pts = [(x, sign * v) for x, v in xy]
        inner = [(x, v - sign * 0.055) for x, v in pts]
        S.band(w, "Chrome", pts, inner, lambda u, v, d: (u, v, d), 0.395, 0.520, closed=False)
        proud = [(x, v + sign * 0.010) for x, v in pts]
        S.band(w, "Trim", proud, pts, lambda u, v, d: (u, v, d), 0.435, 0.478, closed=False)
    for s in (-1, 1):
        w.bar((s * 0.40, sign * (y - 0.16), 0.40), (s * 0.40, sign * (y - 0.03), 0.455), (0.045, 0.045), "Metal",
              chamfer=0.0)
    return T.built(B, w, full, origin=(0, sign * (y - 0.03), 0.455))


def front(B):
    y = 2.320
    run = [(-0.955, y - 0.17), (-0.895, y - 0.05), (-0.60, y - 0.005), (0.0, y), (0.60, y - 0.005), (0.895, y - 0.05),
           (0.955, y - 0.17)]
    out = [bumper(B, "BumperFront", 1, [run], y)]
    nose = 2.240
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        at = (s * 0.640, nose, 0.835)
        w.lathe([(-0.080, 0.125), (0.022, 0.125), (0.042, 0.104)], "Chrome", sides=12, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.028, 0.102), (0.048, 0.082), (0.060, 0.0)], "Headlight", sides=12, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
        w, name = T.piece(B, "Indicator_F" + lr, ("Amber", "Chrome"))
        at = (s * 0.690, nose, 0.615)
        w.lathe([(-0.030, 0.058), (0.014, 0.058), (0.024, 0.045)], "Chrome", sides=10, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.016, 0.044), (0.040, 0.026), (0.044, 0.0)], "Amber", sides=10, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
    w, name = T.piece(B, "Trim_Front", ("Trim", "Chrome", "Plate"))
    grille = [(-0.455, 0.575), (0.455, 0.575), (0.505, 0.625), (0.455, 0.795), (-0.455, 0.795), (-0.505, 0.625)]
    S.prism_on(w, "Trim", grille, T.face_y, nose - 0.02, nose + 0.006)
    S.band(w, "Chrome", V.inset(grille, -0.024), grille, T.face_y, nose - 0.005, nose + 0.018)
    for k in range(4):
        w.box((0, nose + 0.010, 0.612 + k * 0.047), (0.90, 0.012, 0.014), "Chrome")
    w.box((0, y + 0.012, 0.457), (0.36, 0.016, 0.100), "Plate", chamfer=0.006)
    out.append(T.built(B, w, name))
    return out


def rear(B):
    y = 2.305
    runs = [[(-0.955, y - 0.14), (-0.90, y - 0.02), (-0.62, y), (-0.25, y)],
            [(0.25, y), (0.62, y), (0.90, y - 0.02), (0.955, y - 0.14)]]
    out = [bumper(B, "BumperRear", -1, runs, y)]
    tail = -2.240
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red"))
        x0, x1 = sorted((s * 0.718, s * 0.818))
        ring = T.rect(x0, x1, 0.700, 0.945, 0.034)
        S.band(w, "Chrome", ring, V.inset(ring, 0.012), T.face_y, tail + 0.02, tail - 0.030)
        S.prism_on(w, "Red", T.rect(x0 + 0.010, x1 - 0.010, 0.710, 0.855), T.face_y, tail + 0.02, tail - 0.026)
        S.prism_on(w, "Amber", T.rect(x0 + 0.010, x1 - 0.010, 0.855, 0.935, 0.022), T.face_y, tail + 0.02, tail - 0.026)
        S.prism_on(w, "Red", T.rect(x0 + 0.004, x1 - 0.004, 0.580, 0.650, 0.012), T.face_y, tail + 0.02, tail - 0.018)
        out.append(T.built(B, w, name, origin=(s * 0.768, tail, 0.82)))
    return out


# ---- interior -------------------------------------------------------------------------------------------------------
def interior(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.50
        w.box((x, 1.25, 0.825), (0.36, 0.40, 0.096), "Dash")                                      # seat base
        w.box((x, 1.27, 0.920), (0.44, 0.46, 0.11), "Seat", chamfer=0.045)
        w.box((x, 1.00, 1.215), (0.44, 0.10, 0.52), "Seat", chamfer=0.038, rot=(8, 0, 0))
    seats = w.build(B.PREFIX + "Seats", B.COLLECTION)

    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome"), 72)
    w.box((0, 1.905, 1.150), (1.56, 0.15, 0.13), "Dash", chamfer=0.038)
    w.cylinder((DRIVER_X, 1.826, 1.168), 0.055, 0.016, "Gauge", sides=10, rot=(90, 0, 0))
    w.bar((DRIVER_X, 1.814, 1.168), (DRIVER_X + 0.032, 1.814, 1.192), (0.007, 0.004), "Trim", chamfer=0.0)
    w.box((0.45, 1.826, 1.140), (0.34, 0.012, 0.070), "Trim", chamfer=0.008)                      # glovebox lid
    w.box((0.45, 1.818, 1.158), (0.050, 0.012, 0.013), "Chrome")
    w.tube([(DRIVER_X, 1.62, 1.140), (DRIVER_X, 1.80, 0.92), (DRIVER_X, 1.855, 0.50)], 0.024, "Trim", sides=6)   # column
    dash = w.build(B.PREFIX + "Dash", B.COLLECTION)

    w = W.Workshop(B.mats("Dash", "Trim", "Chrome"), 74)                                          # lid over the engine
    w.box((0, 1.355, 0.945), (0.550, 0.760, 0.034), "Dash", chamfer=0.010)
    for s in (-1, 1):
        w.box((s * 0.267, 1.355, 0.696), (0.012, 0.755, 0.468), "Dash")
    for y in (0.981, 1.729):
        w.box((0, y, 0.696), (0.522, 0.012, 0.468), "Dash")
    w.tube([(0.10, 1.40, 0.955), (0.06, 1.42, 1.13)], 0.012, "Chrome", sides=6)                   # gear lever
    w.lathe([(-0.028, 0.0), (0.0, 0.032), (0.028, 0.0)], "Trim", sides=8, pos=(0.055, 1.422, 1.145))
    cover, r = w.build(B.PREFIX + "EngineCover", B.COLLECTION)
    V.set_origin(cover, (0, 0.975, 0.962))

    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (DRIVER_X, 1.60, 1.165), 0.205, 0.017, 62.0
    steering = I.steering(B)
    V.empty("Cam_Driver", (DRIVER_X, 1.18, 1.60), collection_name=B.COLLECTION)
    for area, places in SLOTS.items():
        for k, pos in enumerate(places, 1):
            V.empty(f"Slot_{area}_{k}", pos, collection_name=B.COLLECTION, kind="CUBE", size=0.07)
    return [seats, dash, (cover, r), steering]


def build(B):
    pieces = glass(B) + furniture(B) + front(B) + rear(B) + interior(B)
    V.remove(B.whole)
    doors = ("Door_L", "Door_R", "Door_SlideL", "Door_SlideR", "Door_RearL", "Door_RearR")
    return pieces + [(obj(B, n), None) for n in doors]
