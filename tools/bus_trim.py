"""Glass, frames, lamps, bumpers, trim and interior of the evacuation bus (tools/build_bus.py). Shapes are shared with the
sedan and the small car. `B` is what build_bus shares."""
import bpy

import vehicle as V
import workshop as W

import bus_body as body
import sedan_body as S
import sedan_interior as I
import sedan_trim as T
import small_body as small

HALF = body.HALF
DRIVER_X = -0.62
ROWS = (2.45, 1.70, 0.95, 0.20, -0.55, -1.30, -2.05)                        # passenger seats; one more on the left
SLOTS = {"Glovebox": [(0.55, 4.20, 1.50)], "FrontSeat": [(0.78, 3.35, 1.45)],
         "Cargo": [(s * 0.92, y, 0.45) for y in (0.98, -0.41) for s in (-1, 1)]
                  + [(0.0, 2.0, 0.94), (0.0, 0.1, 0.94), (0.0, -1.8, 0.94), (0.0, -3.98, 1.78)]}
FACE_F, FACE_R = 4.430, -4.480                                              # lower front and rear faces


def obj(B, name):
    return bpy.data.objects[B.PREFIX + name]


def seal(w, outline, to3d, proud=0.006):
    """Black rubber around a window."""
    S.band(w, "Trim", V.inset(outline, -0.022), V.inset(outline, 0.010), to3d, -0.034, proud)


def vent(w, y0, y1, s, mid=True):
    """The sliding window at the top of a side window."""
    S.prism_on(w, "Trim", T.rect(y0, y1, 2.345, 2.378), body.side(s), -0.032, -0.008)
    if mid:
        S.prism_on(w, "Trim", T.rect((y0 + y1) / 2 - 0.016, (y0 + y1) / 2 + 0.016, 2.378, 2.62), body.side(s), -0.030, -0.010)


def width_at(y):
    return V.interp([(v[0], v[2]) for v in body.BODY], y)


def strip(w, mat, s, y0, y1, z, height, proud):
    """A moulding along the side wall, following the plan of the body."""
    ys = [y0, *[v[0] for v in body.BODY if y0 < v[0] < y1], y1]
    pts = [(s * (body.side_x(z) * width_at(y) + proud / 2 - 0.004), y, z) for y in ys]
    for p0, p1 in zip(pts, pts[1:]):
        w.bar(p0, p1, (proud, height), mat, chamfer=0.0, extra=0.006)


# ---- glass and doors ------------------------------------------------------------------------------------------------
def glass(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        for name, outline in body.windows(s).items():
            out.append(T.pane(B, f"Glass_{name}_{lr}", outline, body.side(s)))
        out.append(T.pane(B, "Glass_Windscreen_" + lr, body.SCREEN if s < 0 else body.mirrored(body.SCREEN),
                          body.FRONT_PLANE))
        out.append(T.pane(B, "Glass_Rear_" + lr, body.SCREEN if s < 0 else body.mirrored(body.SCREEN), body.REAR_PLANE))

    driver = obj(B, "Door_L")
    out.append(T.pane(B, "Glass_Door_L", body.DOOR_WIN, body.side(-1), driver))
    w, name = T.piece(B, "Trim_Door_L", ("Trim", "Chrome", "Paint"))
    seal(w, body.DOOR_WIN, body.side(-1))
    vent(w, 3.15, 3.87, -1, mid=False)
    S.prism_on(w, "Trim", T.rect(3.495, 3.525, 1.82, 2.345), body.side(-1), -0.030, -0.010)
    w.box((-(HALF + 0.012), 3.20, 1.62), (0.024, 0.16, 0.030), "Chrome", chamfer=0.008)       # handle
    for z in (1.18, 2.40):
        w.box((-(HALF + 0.008), 3.915, z), (0.024, 0.045, 0.110), "Paint", chamfer=0.006)     # hinges
    strip(w, "Chrome", -1, 3.085, 3.935, 1.715, 0.040, 0.016)
    T.join_into(B, "Door_L", w, name)

    for leaf, y0, y1, hinge in body.LEAVES:
        door = obj(B, "Door_" + leaf)
        window = T.rect(y0 + 0.07, y1 - 0.07, 1.14, 2.50, 0.06)
        out.append(T.pane(B, "Glass_Door_" + leaf, window, body.side(1), door))
        w, name = T.piece(B, "Trim_Door_" + leaf, ("Trim", "Chrome", "Paint"))
        seal(w, window, body.side(1))
        inner = y0 + 0.09 if hinge > y0 else y1 - 0.09
        w.box((HALF + 0.012, inner, 1.06), (0.024, 0.09, 0.030), "Chrome", chamfer=0.008)     # grab handle
        w.tube([(1.19, inner, 1.20), (1.14, inner, 1.30), (1.14, inner, 2.00), (1.19, inner, 2.10)], 0.016, "Chrome", sides=6)
        strip(w, "Chrome", 1, y0 + 0.025, y1 - 0.025, 1.715, 0.040, 0.016)
        strip(w, "Paint", 1, y0 + 0.025, y1 - 0.025, 0.955, 0.050, 0.020)
        T.join_into(B, "Door_" + leaf, w, name)

    for s, lr in ((-1, "L"), (1, "R")):
        for k, a, b in body.LOCKERS:
            w, name = T.piece(B, f"Trim_Locker_{lr}{k}", ("Chrome", "Trim"))
            for y in (a + 0.28, b - 0.28):
                w.box((s * (HALF + 0.006), y, 0.815), (0.018, 0.13, 0.028), "Chrome", chamfer=0.006)
            w.box((s * (HALF + 0.004), (a + b) / 2, 0.545), (0.014, 0.085, 0.032), "Trim")
            T.join_into(B, f"Locker_{lr}{k}", w, name)

    w, name = T.piece(B, "Trim_Lid", ("Chrome", "Trim", "Plate"))
    w.box((0, FACE_R - 0.006, 0.955), (0.40, 0.016, 0.180), "Plate", chamfer=0.006)           # number plate
    w.box((0, FACE_R - 0.010, 1.095), (0.40, 0.030, 0.065), "Chrome", chamfer=0.014)          # its lamp
    for x in (-0.245, 0.245):
        w.box((x, FACE_R - 0.004, 0.975), (0.030, 0.012, 0.230), "Chrome")
    for x in (-0.55, 0.55):
        w.box((x, FACE_R - 0.006, 0.840), (0.090, 0.020, 0.030), "Trim")                      # catches
    T.join_into(B, "EngineLid", w, name)

    w, name = T.piece(B, "Trim_Windows", ("Trim", "Chrome", "Mirror"))
    for s in (-1, 1):
        for key, outline in body.windows(s).items():
            seal(w, outline, body.side(s))
        for key in ("1", "2", "3", "4"):
            ys = [y for y, _ in body.WINDOWS[key]]
            vent(w, min(ys), max(ys), s)
    for screen in (body.SCREEN, body.mirrored(body.SCREEN)):
        seal(w, screen, body.FRONT_PLANE)
        seal(w, screen, body.REAR_PLANE)
    P = body.FRONT_PLANE
    for s in (-1, 1):                                                                         # wipers
        w.bar(P(s * 0.63, 1.735, 0.015), P(s * 0.22, 2.060, 0.030), (0.030, 0.022), "Trim", chamfer=0.004)
        w.bar(P(s * 0.22, 1.830, 0.028), P(s * 0.22, 2.320, 0.028), (0.028, 0.018), "Trim", chamfer=0.004)
    w.box((0, 4.16, 2.600), (0.24, 0.030, 0.085), "Chrome", chamfer=0.012)                    # interior mirror
    w.box((0, 4.144, 2.600), (0.22, 0.006, 0.065), "Mirror")
    w.bar((0, 4.16, 2.62), (0, 4.20, 2.72), (0.016, 0.016), "Trim", chamfer=0.0)
    out.append(T.built(B, w, name))
    return out


# ---- sides, roof and mirrors ----------------------------------------------------------------------------------------
def furniture(B):
    shell = obj(B, "Body")
    w, name = T.piece(B, "Trim_Sides", ("Paint", "Chrome", "Trim", "Amber", "Mirror"))
    for s in (-1, 1):
        for y0, y1 in (((-4.22, 3.055), (3.965, 4.20)) if s < 0 else ((-4.22, -3.415), (-2.485, 4.20))):
            strip(w, "Chrome", s, y0, y1, 1.715, 0.040, 0.016)                                # belt moulding
        rear = (-4.15, -2.55) if s < 0 else (-4.15, -3.43)
        for y0, y1 in (rear, (-1.17, 1.78), (3.08, 4.15)):
            strip(w, "Paint", s, y0, y1, 0.955, 0.050, 0.020)                                 # rubbing strip
        strip(w, "Paint", s, -4.28, 4.25, 2.675, 0.045, 0.034)                                # gutter
        for c in (B.AXLE_F, B.AXLE_R):
            outer = [(c + d, z) for d, z in ((0.675, 0.40), (0.660, 0.73), (0.525, 0.975), (0.265, 1.175), (-0.265, 1.175),
                                              (-0.525, 0.975), (-0.660, 0.73), (-0.675, 0.40))]
            line = body.arch_line(c)
            line = [(y, max(z, 0.40)) for y, z in line]
            S.band(w, "Paint", outer, line, S.flat(s), HALF - 0.020, HALF + 0.016, closed=False)
            inner = [(c + (y - c) * 0.915, max(0.40, z - 0.050)) for y, z in line]
            S.band(w, "Trim", line, inner, S.flat(s), HALF - 0.075, HALF - 0.012, closed=False)
        for y in (3.86, -3.90):                                                               # marker lamps on the roof edge
            x = small.hit(shell, (s * 2, y, 2.86), (-s, 0, 0)).x
            w.box((x + s * 0.008, y, 2.86), (0.040, 0.170, 0.065), "Chrome", chamfer=0.022)
            w.box((x + s * 0.014, y + (0.085 if y > 0 else -0.085), 2.86), (0.038, 0.050, 0.050), "Amber", chamfer=0.012)
        w.tube([(s * 1.19, 4.27, 2.31), (s * 1.34, 4.35, 2.31), (s * 1.40, 4.33, 2.22)], 0.018, "Chrome", sides=6)   # mirror
        w.tube([(s * 1.19, 4.27, 1.75), (s * 1.34, 4.35, 1.75), (s * 1.40, 4.33, 1.84)], 0.018, "Chrome", sides=6)
        w.box((s * 1.40, 4.32, 2.03), (0.095, 0.100, 0.390), "Trim", chamfer=0.035)
        w.box((s * 1.40, 4.266, 2.03), (0.072, 0.008, 0.340), "Mirror")
    w.box((-(HALF + 0.004), 3.37, 0.52), (0.014, 0.17, 0.12), "Trim", chamfer=0.006)           # vent by the driver
    out = [T.built(B, w, name)]

    w, name = T.piece(B, "Trim_Roof", ("Paint", "Chrome"))
    top = lambda x, y: small.hit(shell, (x, y, 4.0), (0, 0, -1)).z
    for x, y, sx, sy in ((0, 1.99, 0.72, 0.56), (-0.52, 1.39, 0.20, 0.28), (0.52, 1.39, 0.20, 0.28), (0, -2.11, 0.56, 0.44)):
        z = min(top(x, y), top(x + sx / 2, y), top(x - sx / 2, y))
        h = top(x, y) - z + 0.065
        w.box((x, y, z + h / 2 - 0.004), (sx, sy, h), "Paint", chamfer=0.028)
    for x in (-0.25, 0.25):
        w.box((x, 1.70, top(x, 1.70) + 0.022), (0.060, 0.050, 0.044), "Chrome", chamfer=0.008)  # hatch hinges
    out.append(T.built(B, w, name))
    return out


# ---- bumpers, front and rear ----------------------------------------------------------------------------------------
def bumper(B, name, sign, face, z0, z1, extras):
    w, full = T.piece(B, name, ("Bumper", "Plate", "Metal"))
    run = [(-1.268, face - 0.37), (-1.205, face - 0.02), (-0.95, face + 0.07), (-0.50, face + 0.095),
           (0.50, face + 0.095), (0.95, face + 0.07), (1.205, face - 0.02), (1.268, face - 0.37)]
    pts = [(x, sign * v) for x, v in run]
    inner = [(x * 0.94, v - sign * 0.075) for x, v in pts]
    S.band(w, "Bumper", pts, inner, lambda u, v, d: (u, v, d), z0, z1, closed=False)
    for s in (-1, 1):
        w.bar((s * 0.45, sign * (face - 0.22), 0.66), (s * 0.45, sign * (face + 0.04), 0.62), (0.070, 0.070), "Metal",
              chamfer=0.0)
    extras(w, sign * (face + 0.095))
    return T.built(B, w, full, origin=(0, sign * face, (z0 + z1) / 2))


def front(B):
    def overriders(w, y):
        for x in (-0.60, 0.60):
            w.box((x, y + 0.012, 0.615), (0.120, 0.060, 0.280), "Bumper", chamfer=0.020)
        w.box((0, y + 0.006, 0.600), (0.520, 0.014, 0.120), "Plate", chamfer=0.004)

    out = [bumper(B, "BumperFront", 1, FACE_F, 0.510, 0.710, overriders)]
    shell = obj(B, "Body")
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        at = (s * 0.866, FACE_F, 1.050)
        w.lathe([(-0.070, 0.160), (0.022, 0.160), (0.044, 0.132)], "Chrome", sides=14, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.030, 0.130), (0.050, 0.100), (0.062, 0.0)], "Headlight", sides=14, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
        w, name = T.piece(B, "Indicator_F" + lr, ("Amber", "Chrome"))
        at = (s * 0.866, FACE_F, 0.805)
        w.box((s * 0.866, FACE_F + 0.006, 0.805), (0.200, 0.022, 0.100), "Chrome", chamfer=0.006)
        w.box((s * 0.866, FACE_F + 0.018, 0.805), (0.170, 0.024, 0.076), "Amber", chamfer=0.016)
        x = small.hit(shell, (s * 2, 4.20, 1.38), (-s, 0, 0)).x                               # repeater on the corner
        w.box((x + s * 0.012, 4.20, 1.38), (0.045, 0.140, 0.075), "Amber", chamfer=0.018)
        out.append(T.built(B, w, name, origin=at))

    w, name = T.piece(B, "Trim_Front", ("Trim", "Chrome", "Paint", "Plate"))
    y = FACE_F
    grille = [(-0.505, 0.870), (0.505, 0.870), (0.575, 0.940), (0.575, 1.160), (0.0, 1.245), (-0.575, 1.160),
              (-0.575, 0.940)]
    S.prism_on(w, "Trim", grille, T.face_y, y - 0.02, y + 0.006)
    S.band(w, "Chrome", V.inset(grille, -0.032), grille, T.face_y, y - 0.005, y + 0.026)
    w.box((0, y + 0.016, 1.055), (1.120, 0.022, 0.034), "Chrome")
    w.box((0, y + 0.004, 1.365), (0.290, 0.016, 0.130), "Paint", chamfer=0.004)               # small hatch
    w.box((0, 4.245, 2.870), (1.270, 0.085, 0.320), "Paint", chamfer=0.030)                   # destination board
    w.box((0, 4.290, 2.870), (1.140, 0.016, 0.230), "Trim", chamfer=0.006)
    w.box((0, 4.299, 2.870), (1.060, 0.010, 0.160), "Plate")
    out.append(T.built(B, w, name))
    return out


def rear(B):
    out = [bumper(B, "BumperRear", -1, -FACE_R, 0.520, 0.730, lambda w, y: None)]
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red"))
        x0, x1 = sorted((s * 0.872, s * 1.028))
        ring = T.rect(x0, x1, 0.835, 1.180, 0.034)
        S.band(w, "Chrome", ring, V.inset(ring, 0.014), T.face_y, FACE_R + 0.02, FACE_R - 0.030)
        S.prism_on(w, "Red", T.rect(x0 + 0.012, x1 - 0.012, 0.848, 1.062), T.face_y, FACE_R + 0.02, FACE_R - 0.026)
        S.prism_on(w, "Amber", T.rect(x0 + 0.012, x1 - 0.012, 1.062, 1.167, 0.022), T.face_y, FACE_R + 0.02, FACE_R - 0.026)
        out.append(T.built(B, w, name, origin=(s * 0.95, FACE_R, 1.0)))
    return out


# ---- interior -------------------------------------------------------------------------------------------------------
def seats(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)

    def seat(x, y, width):
        over = any(abs(y - c) < 0.80 for c in (B.AXLE_F, B.AXLE_R)) and abs(x) > 0.62        # stands on a wheel box
        foot = 1.17 if over else 0.92
        w.box((x, y, (foot + 1.30) / 2), (0.30, 0.28, 1.30 - foot), "Dash")
        w.box((x, y, 1.350), (width, 0.44, 0.100), "Seat", chamfer=0.032)
        w.box((x, y - 0.225, 1.690), (width, 0.095, 0.620), "Seat", chamfer=0.032, rot=(8, 0, 0))

    for y in ROWS:
        for s in (-1, 1):
            seat(s * 0.780, y, 0.700)
    seat(-0.780, -2.80, 0.700)                                                                # across from the door
    seat(0.780, 3.35, 0.560)                                                                  # beside the driver
    seat(DRIVER_X, 3.36, 0.520)
    w.box((0, -3.990, 1.712), (2.200, 0.470, 0.100), "Seat", chamfer=0.035)                   # bench over the engine
    w.box((0, -4.215, 2.000), (2.200, 0.095, 0.560), "Seat", chamfer=0.032, rot=(8, 0, 0))
    return w.build(B.PREFIX + "Seats", B.COLLECTION)


def interior(B):
    out = [seats(B)]
    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome"), 72)
    w.box((0, 4.245, 1.520), (2.160, 0.170, 0.180), "Dash", chamfer=0.045)
    w.box((DRIVER_X, 4.185, 1.655), (0.440, 0.150, 0.100), "Dash", chamfer=0.032)             # binnacle
    for dx in (-0.095, 0.095):
        w.cylinder((DRIVER_X + dx, 4.104, 1.650), 0.040, 0.014, "Gauge", sides=10, rot=(90, 0, 0))
    w.box((0.55, 4.156, 1.500), (0.340, 0.012, 0.085), "Trim", chamfer=0.008)                 # glovebox lid
    w.tube([(DRIVER_X, 3.86, 1.62), (DRIVER_X, 4.02, 1.40), (DRIVER_X, 4.08, 0.945)], 0.028, "Trim", sides=6)   # column
    w.tube([(-0.25, 3.70, 0.930), (-0.29, 3.62, 1.42)], 0.016, "Chrome", sides=6)             # gear lever
    w.lathe([(-0.034, 0.0), (0.0, 0.040), (0.034, 0.0)], "Trim", sides=8, pos=(-0.292, 3.617, 1.44))
    out.append(w.build(B.PREFIX + "Dash", B.COLLECTION))

    w = W.Workshop(B.mats("Chrome"), 75)                                                      # hand rails
    for x, y, z0 in ((0.60, -2.45, 0.92), (0.60, -3.45, 0.92), (-0.34, 3.015, 0.92), (0.50, 3.02, 0.92)):
        w.tube([(x, y, z0), (x, y, 3.03)], 0.019, "Chrome", sides=6)
    for x in (-0.47, 0.47):
        w.tube([(x, -3.45, 2.90), (x, 3.00, 2.90)], 0.016, "Chrome", sides=6)
        for y in (-3.40, -1.20, 0.90, 2.95):
            w.tube([(x, y, 2.90), (x, y, 3.07)], 0.012, "Chrome", sides=6)
    out.append(w.build(B.PREFIX + "Rails", B.COLLECTION))

    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (DRIVER_X, 3.86, 1.62), 0.230, 0.018, 40.0
    out.append(I.steering(B))
    V.empty("Cam_Driver", (DRIVER_X, 3.40, 2.15), collection_name=B.COLLECTION)
    for area, places in SLOTS.items():
        for k, pos in enumerate(places, 1):
            V.empty(f"Slot_{area}_{k}", pos, collection_name=B.COLLECTION, kind="CUBE", size=0.07)
    return out


def build(B):
    pieces = glass(B) + furniture(B) + front(B) + rear(B) + interior(B)
    V.remove(B.whole)
    moving = ("Door_L", "Door_R", "Door_R2", *B.LIDS)
    return pieces + [(obj(B, n), None) for n in moving]
