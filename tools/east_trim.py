"""Glass, frames, lamps, bumpers, trim and interior of the small estate car (tools/build_east.py). Shapes are shared with
the sedan and the small car. `B` is what build_east shares."""
import bpy

import vehicle as V
import workshop as W

import sedan_body as S
import sedan_interior as I
import sedan_trim as T
import small_body as small
import east_body as body

DRIVER_X = -0.31
SLOTS = {"Glovebox": [(0.30, 0.66, 0.82)], "FrontSeat": [(0.31, 0.14, 0.52)],
         "BackSeat": [(-0.28, -0.36, 0.62), (0.28, -0.36, 0.62)],
         "Trunk": [(-0.22, -0.85, 0.60), (0.22, -0.85, 0.60), (-0.22, -1.35, 0.60), (0.22, -1.35, 0.60)]}


def obj(B, name):
    return bpy.data.objects[B.PREFIX + name]


def seal(w, outline, to3d, proud):
    """Black rubber around a fixed window."""
    S.band(w, "Trim", V.inset(outline, -0.022), V.inset(outline, 0.010), to3d, -0.032, proud)


# ---- glass and doors ------------------------------------------------------------------------------------------------
def glass(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        door = obj(B, "Door_" + lr)
        out.append(T.pane(B, "Glass_Door_" + lr, body.WIN, body.side(s), door))
        out.append(T.pane(B, "Glass_Quarter_" + lr, body.QUARTER, body.side(s)))
        out.append(T.pane(B, "Glass_Side_" + lr, body.REARSIDE, body.side(s)))

        w, name = T.piece(B, "Trim_Door_" + lr, ("Chrome", "Trim", "Mirror"))
        T.frame(w, body.WIN, body.side(s))
        S.prism_on(w, "Chrome", [(0.292, 0.965), (0.312, 0.965), (0.312, 1.286), (0.292, 1.286)], body.side(s), -0.030, 0.002)
        x = small.hit(door, (s * 2, -0.15, 0.82), (-s, 0, 0)).x
        w.box((x + s * 0.012, -0.15, 0.82), (0.020, 0.155, 0.024), "Trim", chamfer=0.007)         # handle
        if s < 0:                                                                                # one mirror, driver side
            x = small.hit(door, (-2, 0.53, 0.91), (1, 0, 0)).x
            w.bar((x + 0.01, 0.53, 0.91), (x - 0.055, 0.51, 0.985), (0.018, 0.026), "Chrome", chamfer=0.005)
            w.box((x - 0.065, 0.51, 1.01), (0.115, 0.04, 0.082), "Chrome", chamfer=0.016)
            w.box((x - 0.065, 0.488, 1.01), (0.095, 0.006, 0.062), "Mirror")
        T.join_into(B, "Door_" + lr, w, name)

    out.append(T.pane(B, "Glass_Windscreen", body.SCREEN, body.FRONT_PLANE))
    out.append(T.pane(B, "Glass_Rear", body.REAR, body.REAR_PLANE, obj(B, "Hatch")))
    w, name = T.piece(B, "Trim_Windows", ("Trim", "Chrome", "Mirror", "Paint"))
    seal(w, body.SCREEN, body.FRONT_PLANE, 0.008)
    for s in (-1, 1):
        seal(w, body.QUARTER, body.side(s), 0.006)
        seal(w, body.REARSIDE, body.side(s), 0.006)
        for k in range(4):                                                                       # pillar vent slats
            z = 1.135 + k * 0.030
            S.prism_on(w, "Trim", T.rect(-1.455, -1.385, z, z + 0.016), body.side(s), -0.012, 0.006)
        rail = [(y, min(roof - body.ROOF_CHAMFER + 0.022, roof - 0.01), k) for y, roof, k in body.CABIN[1:-1]]
        for (y0, z0, k0), (y1, z1, k1) in zip(rail, rail[1:]):                                   # roof gutter
            w.bar((s * body.side_x(z0) * k0, y0, z0), (s * body.side_x(z1) * k1, y1, z1), (0.022, 0.016), "Paint",
                  chamfer=0.0, extra=0.01)
    for x0, x1 in ((-0.38, -0.06), (0.08, 0.40)):                                                # wipers
        w.bar(body.FRONT_PLANE(x0, 1.000, 0.016), body.FRONT_PLANE(x1, 1.045, 0.016), (0.014, 0.018), "Trim", chamfer=0.003)
        w.bar(body.FRONT_PLANE(x0, 0.965, 0.004), body.FRONT_PLANE((x0 + x1) / 2, 1.024, 0.022), (0.010, 0.010), "Chrome",
              chamfer=0.0)
    w.box((0, 0.47, 1.270), (0.17, 0.028, 0.052), "Chrome", chamfer=0.010)                       # interior mirror
    w.box((0, 0.455, 1.270), (0.15, 0.006, 0.040), "Mirror")
    w.bar((0, 0.47, 1.285), (0, 0.455, 1.375), (0.011, 0.011), "Trim", chamfer=0.0)
    out.append(T.built(B, w, name))

    w, name = T.piece(B, "Trim_Hatch", ("Trim", "Chrome"))                                        # moves with the tailgate
    seal(w, body.REAR, body.REAR_PLANE, 0.008)
    y = small.hit(obj(B, "Hatch"), (0, -2.5, 0.74), (0, 1, 0)).y
    w.box((0, y - 0.012, 0.74), (0.20, 0.024, 0.024), "Chrome", chamfer=0.008)                   # handle
    T.join_into(B, "Hatch", w, name)
    return out


# ---- bumpers, front and rear ----------------------------------------------------------------------------------------
def bumper(B, name, sign):
    """Chrome bar with black end caps and two black overriders."""
    w, full = T.piece(B, name, ("Chrome", "Trim", "Metal"))
    y = 1.745
    xy = [(-0.66, y - 0.035), (-0.40, y - 0.006), (0.0, y), (0.40, y - 0.006), (0.66, y - 0.035)]
    pts = [(x, sign * v) for x, v in xy]
    inner = [(x, v - sign * 0.048) for x, v in pts]
    S.band(w, "Chrome", pts, inner, lambda u, v, d: (u, v, d), 0.315, 0.400, closed=False)
    for s in (-1, 1):
        end = [(s * 0.655, sign * (y - 0.033)), (s * 0.730, sign * (y - 0.065)), (s * 0.750, sign * (y - 0.150))]
        back = [(x * 0.935 if k else x, v - sign * 0.050) for k, (x, v) in enumerate(end)]
        S.band(w, "Trim", end, back, lambda u, v, d: (u, v, d), 0.312, 0.403, closed=False)
        w.box((s * 0.37, sign * (y - 0.004), 0.362), (0.055, 0.050, 0.128), "Trim", chamfer=0.014)
        w.bar((s * 0.28, sign * (y - 0.22), 0.355), (s * 0.28, sign * (y - 0.04), 0.360), (0.035, 0.035), "Metal",
              chamfer=0.0)
    return T.built(B, w, full, origin=(0, sign * (y - 0.04), 0.36))


def front(B):
    out = [bumper(B, "BumperFront", 1)]
    nose = 1.660
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        at = (s * 0.580, nose, 0.716)
        w.lathe([(-0.060, 0.108), (0.030, 0.108), (0.048, 0.090)], "Chrome", sides=12, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.035, 0.088), (0.055, 0.070), (0.066, 0.0)], "Headlight", sides=12, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
        w, name = T.piece(B, "Indicator_F" + lr, ("Amber", "Chrome"))
        w.box((s * 0.585, nose, 0.502), (0.132, 0.020, 0.066), "Chrome", chamfer=0.012)
        w.box((s * 0.585, nose + 0.014, 0.502), (0.112, 0.014, 0.048), "Amber", chamfer=0.008)
        out.append(T.built(B, w, name, origin=(s * 0.585, nose, 0.502)))
    w, name = T.piece(B, "Trim_Front", ("Trim", "Chrome"))
    grille = T.rect(-0.435, 0.435, 0.495, 0.665, 0.030)
    S.prism_on(w, "Trim", grille, T.face_y, nose - 0.02, nose + 0.006)
    S.band(w, "Chrome", V.inset(grille, -0.022), grille, T.face_y, nose - 0.005, nose + 0.016)
    for k in range(4):
        w.box((0, nose + 0.008, 0.523 + k * 0.038), (0.83, 0.012, 0.012), "Chrome")
    for k in range(-5, 6):
        w.box((k * 0.072, nose + 0.007, 0.580), (0.009, 0.010, 0.155), "Chrome")
    out.append(T.built(B, w, name))
    return out


def rear(B):
    out = [bumper(B, "BumperRear", -1)]
    tail = -1.650
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red"))
        x0, x1 = sorted((s * 0.585, s * 0.668))
        ring = T.rect(x0, x1, 0.545, 0.835, 0.034)
        S.band(w, "Chrome", ring, V.inset(ring, 0.011), T.face_y, tail + 0.02, tail - 0.026)
        S.prism_on(w, "Red", T.rect(x0 + 0.009, x1 - 0.009, 0.555, 0.718), T.face_y, tail + 0.02, tail - 0.022)
        S.prism_on(w, "Amber", T.rect(x0 + 0.009, x1 - 0.009, 0.718, 0.825, 0.022), T.face_y, tail + 0.02, tail - 0.022)
        S.prism_on(w, "Red", T.rect(x0 + 0.008, x1 - 0.008, 0.465, 0.515, 0.008), T.face_y, tail + 0.02, tail - 0.016)
        out.append(T.built(B, w, name, origin=(s * 0.627, tail, 0.69)))
    w, name = T.piece(B, "Trim_Rear", ("Plate",))
    S.prism_on(w, "Plate", T.rect(-0.200, 0.200, 0.445, 0.545, 0.012), T.face_y, tail + 0.01, tail - 0.012)
    out.append(T.built(B, w, name))
    return out


# ---- interior -------------------------------------------------------------------------------------------------------
def interior(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.31
        w.box((x, 0.12, 0.312), (0.32, 0.34, 0.096), "Dash")                                      # runners
        w.box((x, 0.14, 0.415), (0.46, 0.44, 0.11), "Seat", chamfer=0.045)
        w.box((x, -0.09, 0.675), (0.44, 0.10, 0.50), "Seat", chamfer=0.038, rot=(12, 0, 0))
    w.box((0, -0.33, 0.355), (1.12, 0.28, 0.17), "Dash")                                          # rear bench
    w.box((0, -0.35, 0.492), (1.14, 0.33, 0.125), "Seat", chamfer=0.045)
    w.box((0, -0.495, 0.775), (1.14, 0.10, 0.43), "Seat", chamfer=0.038, rot=(12, 0, 0))
    seats = w.build(B.PREFIX + "Seats", B.COLLECTION)

    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome"), 72)
    w.box((0, 0.700, 0.860), (1.12, 0.12, 0.092), "Dash", chamfer=0.032)
    w.cylinder((DRIVER_X, 0.637, 0.885), 0.048, 0.016, "Gauge", sides=10, rot=(90, 0, 0))
    w.bar((DRIVER_X, 0.625, 0.885), (DRIVER_X + 0.027, 0.625, 0.906), (0.006, 0.004), "Trim", chamfer=0.0)
    w.box((0.30, 0.637, 0.866), (0.30, 0.012, 0.062), "Trim", chamfer=0.008)                      # glovebox lid
    w.box((0.30, 0.629, 0.881), (0.045, 0.012, 0.012), "Chrome")
    w.tube([(DRIVER_X, 0.48, 0.87), (DRIVER_X, 0.76, 0.74)], 0.022, "Trim", sides=6)              # column
    w.tube([(0.06, 0.65, 0.86), (0.02, 0.55, 0.92)], 0.010, "Chrome", sides=6)                    # dash gear lever
    w.lathe([(-0.022, 0.0), (0.0, 0.026), (0.022, 0.0)], "Trim", sides=8, pos=(0.018, 0.54, 0.926))
    dash = w.build(B.PREFIX + "Dash", B.COLLECTION)

    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (DRIVER_X, 0.48, 0.875), 0.185, 0.015, 30.0
    steering = I.steering(B)
    V.empty("Cam_Driver", (DRIVER_X, 0.0, 1.18), collection_name=B.COLLECTION)
    for area, places in SLOTS.items():
        for k, pos in enumerate(places, 1):
            V.empty(f"Slot_{area}_{k}", pos, collection_name=B.COLLECTION, kind="CUBE", size=0.07)
    return [seats, dash, steering]


def build(B):
    pieces = glass(B) + front(B) + rear(B) + interior(B)
    V.remove(B.whole)
    return pieces + [(obj(B, n), None) for n in ("Door_L", "Door_R", "Hood", "Hatch")]
