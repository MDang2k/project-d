"""Glass, frames, lamps, bumpers, trim and interior of the small car (tools/build_small.py). The glass, frame and
steering-wheel shapes are the sedan's (sedan_trim.py, sedan_interior.py). `B` is the build_small module."""
import math

import bpy

import vehicle as V
import workshop as W

import sedan_body as S
import sedan_interior as I
import sedan_trim as T
import small_body as body

DRIVER_X = -0.28
SLOTS = {"Glovebox": [(0.27, 0.64, 0.82)], "FrontSeat": [(0.28, 0.0, 0.52)],
         "BackSeat": [(-0.24, -0.66, 0.64), (0.24, -0.66, 0.64)], "Trunk": [(-0.20, 1.10, 0.56), (0.20, 1.20, 0.56)]}


def obj(B, name):
    return bpy.data.objects[B.PREFIX + name]


def front_y(B, host, x, z):
    return body.hit(obj(B, host), (x, 2.5, z), (0, -1, 0)).y


def rear_plane(B, host, x, z0, z1):
    """Surface mapping (u = x, v = z, d = outwards) of the sloped tail between two heights."""
    y0, y1 = (body.hit(obj(B, host), (x, -2.5, z), (0, 1, 0)).y for z in (z0, z1))
    return S.sloped((y0, z0), (y1, z1), -1)


def oval(x, z, rx, rz, n=10):
    return [(x + rx * math.cos(2 * math.pi * k / n), z + rz * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---- glass and doors ------------------------------------------------------------------------------------------------
def glass(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        door = obj(B, "Door_" + lr)
        out.append(T.pane(B, "Glass_Door_" + lr, body.WIN, body.side(s), door))
        out.append(T.pane(B, "Glass_Quarter_" + lr, body.QUARTER, body.side(s)))

        w, name = T.piece(B, "Trim_Door_" + lr, ("Chrome", "Mirror"))
        T.frame(w, body.WIN, body.side(s))
        S.prism_on(w, "Chrome", [(0.300, 0.975), (0.320, 0.975), (0.320, 1.296), (0.300, 1.296)], body.side(s), -0.030, 0.002)
        x = body.hit(door, (s * 2, -0.13, 0.87), (-s, 0, 0)).x
        w.box((x + s * 0.012, -0.13, 0.87), (0.020, 0.115, 0.022), "Chrome", chamfer=0.007)      # handle
        if s < 0:                                                                                # one mirror, driver side
            x = body.hit(door, (-2, 0.58, 0.93), (1, 0, 0)).x
            w.bar((x + 0.01, 0.58, 0.93), (x - 0.075, 0.55, 1.00), (0.018, 0.026), "Chrome", chamfer=0.005)
            w.cylinder((x - 0.085, 0.55, 1.015), 0.056, 0.032, "Chrome", sides=10, rot=(90, 0, 0))
            w.cylinder((x - 0.085, 0.533, 1.015), 0.044, 0.006, "Mirror", sides=10, rot=(90, 0, 0))
        T.join_into(B, "Door_" + lr, w, name)

    out.append(T.pane(B, "Glass_Windscreen", body.SCREEN, body.FRONT_PLANE))
    out.append(T.pane(B, "Glass_Rear", body.REAR, body.REAR_PLANE))
    w, name = T.piece(B, "Trim_Windows", ("Trim", "Chrome", "Mirror"))
    seal = lambda outline, to3d, proud: S.band(w, "Trim", V.inset(outline, -0.022), V.inset(outline, 0.010), to3d, -0.032,
                                               proud)
    seal(body.SCREEN, body.FRONT_PLANE, 0.008)
    seal(body.REAR, body.REAR_PLANE, 0.008)
    for s in (-1, 1):
        seal(body.QUARTER, body.side(s), 0.006)
    for x0, x1 in ((-0.34, -0.04), (0.08, 0.38)):                                                # wipers
        w.bar(body.FRONT_PLANE(x0, 1.040, 0.016), body.FRONT_PLANE(x1, 1.085, 0.016), (0.014, 0.018), "Trim", chamfer=0.003)
        w.bar(body.FRONT_PLANE(x0, 1.005, 0.004), body.FRONT_PLANE((x0 + x1) / 2, 1.064, 0.022), (0.010, 0.010), "Chrome",
              chamfer=0.0)
    w.box((0, 0.48, 1.285), (0.17, 0.028, 0.052), "Chrome", chamfer=0.010)                       # interior mirror
    w.box((0, 0.465, 1.285), (0.15, 0.006, 0.040), "Mirror")
    w.bar((0, 0.48, 1.30), (0, 0.46, 1.385), (0.011, 0.011), "Trim", chamfer=0.0)
    out.append(T.built(B, w, name))
    return out


# ---- front ----------------------------------------------------------------------------------------------------------
def bumper(B, name, y_mid, sign):
    """Plain chrome bar that follows the nose or tail in top view, with two brackets to the body."""
    w, full = T.piece(B, name, ("Chrome", "Metal"))
    xy = [(-0.715, y_mid - 0.17), (-0.675, y_mid - 0.07), (-0.38, y_mid - 0.014), (0.0, y_mid), (0.38, y_mid - 0.014),
          (0.675, y_mid - 0.07), (0.715, y_mid - 0.17)]
    pts = [(x, sign * y) for x, y in xy]
    inner = [(x * (0.93 if abs(x) > 0.6 else 1.0), y - sign * 0.050) for x, y in pts]
    S.band(w, "Chrome", pts, inner, lambda u, v, d: (u, v, d), 0.325, 0.420, closed=False)
    for s in (-1, 1):
        w.bar((s * 0.28, sign * (y_mid - 0.22), 0.35), (s * 0.28, sign * (y_mid - 0.04), 0.37), (0.035, 0.035), "Metal",
              chamfer=0.0)
    return T.built(B, w, full, origin=(0, sign * (y_mid - 0.04), 0.37))


def front(B):
    out = [bumper(B, "BumperFront", 1.705, 1)]
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        y = front_y(B, "Body", s * 0.535, 0.62) - 0.005
        w.lathe([(-0.07, 0.108), (0.025, 0.108), (0.042, 0.090)], "Chrome", sides=12, rot=(-90, 0, 0), pos=(s * 0.535, y, 0.650))
        w.lathe([(0.030, 0.088), (0.050, 0.070), (0.062, 0.0)], "Headlight", sides=12, rot=(-90, 0, 0), pos=(s * 0.535, y, 0.650))
        out.append(T.built(B, w, name, origin=(s * 0.535, y, 0.650)))

        w, name = T.piece(B, "Indicator_F" + lr, ("Amber", "Chrome"))
        y = front_y(B, "Body", s * 0.565, 0.472)
        w.cylinder((s * 0.565, y, 0.472), 0.043, 0.030, "Chrome", sides=8, rot=(90, 0, 0))
        w.lathe([(0.008, 0.032), (0.028, 0.022), (0.036, 0.0)], "Amber", sides=8, rot=(-90, 0, 0), pos=(s * 0.565, y, 0.472))
        x = body.hit(obj(B, "Body"), (s * 2, 1.40, 0.69), (-s, 0, 0)).x                          # side repeater
        w.box((x + s * 0.006, 1.40, 0.69), (0.014, 0.085, 0.026), "Amber", chamfer=0.004)
        out.append(T.built(B, w, name, origin=(s * 0.565, y, 0.472)))

    w, name = T.piece(B, "Trim_Front", ("Chrome", "Trim"))
    for k in range(3):                                                                           # air slots
        z = 0.438 + k * 0.026
        for s in (-1, 1):
            w.box((s * 0.17, front_y(B, "Body", s * 0.17, z), z), (0.23, 0.016, 0.011), "Trim")
    y = front_y(B, "Body", 0.0, 0.540)
    w.box((0, y + 0.002, 0.540), (0.64, 0.014, 0.018), "Chrome", chamfer=0.004)
    out.append(T.built(B, w, name))

    w, name = T.piece(B, "Trim_Hood", ("Chrome",))                                               # ridge along the lid
    pts = [body.hit(obj(B, "Hood"), (0, y, 2.5), (0, 0, -1)) for y in (0.88, 1.04, 1.20, 1.34, 1.45, 1.535)]
    for a, b in zip(pts, pts[1:]):
        w.bar((a.x, a.y, a.z + 0.004), (b.x, b.y, b.z + 0.004), (0.018, 0.014), "Chrome", chamfer=0.0, extra=0.006)
    T.join_into(B, "Hood", w, name)
    return out


# ---- rear and sides -------------------------------------------------------------------------------------------------
def rear(B):
    out = [bumper(B, "BumperRear", 1.705, -1)]
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red"))
        at = rear_plane(B, "Body", s * 0.575, 0.47, 0.62)
        ring = oval(s * 0.575, 0.545, 0.050, 0.088)
        S.band(w, "Chrome", ring, V.inset(ring, 0.012), at, -0.030, 0.030)
        S.prism_on(w, "Red", oval(s * 0.575, 0.528, 0.037, 0.058), at, -0.030, 0.026)
        S.prism_on(w, "Amber", oval(s * 0.575, 0.598, 0.026, 0.020, 8), at, -0.030, 0.029)
        out.append(T.built(B, w, name, origin=tuple(at(s * 0.575, 0.545, 0.0))))

    w, name = T.piece(B, "Trim_Lid", ("Chrome", "Plate"))
    at = rear_plane(B, "EngineLid", 0.0, 0.55, 0.68)
    S.prism_on(w, "Plate", T.rect(-0.145, 0.145, 0.550, 0.665, 0.012), at, -0.006, 0.016)
    at = rear_plane(B, "EngineLid", 0.0, 0.69, 0.75)
    S.prism_on(w, "Chrome", T.rect(-0.140, 0.140, 0.690, 0.732, 0.016), at, -0.008, 0.040)       # plate lamp
    for s in (-1, 1):
        at = rear_plane(B, "EngineLid", s * 0.27, 0.86, 0.93)
        w.bar(at(s * 0.27, 0.855, 0.006), at(s * 0.27, 0.945, 0.006), (0.024, 0.016), "Chrome", chamfer=0.006)
    T.join_into(B, "EngineLid", w, name)

    w, name = T.piece(B, "Trim_Sills", ("Chrome",))
    for s in (-1, 1):
        w.box((s * 0.668, 0.11, 0.285), (0.016, 1.22, 0.026), "Chrome", chamfer=0.005)
    out.append(T.built(B, w, name))
    return out


# ---- interior -------------------------------------------------------------------------------------------------------
def interior(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.29
        w.box((x, 0.00, 0.312), (0.32, 0.34, 0.096), "Dash")                                     # runners
        w.box((x, 0.02, 0.405), (0.43, 0.44, 0.11), "Seat", chamfer=0.045)
        w.box((x, -0.22, 0.66), (0.42, 0.10, 0.48), "Seat", chamfer=0.038, rot=(12, 0, 0))
    w.box((0, -0.50, 0.36), (0.96, 0.08, 0.19), "Dash")                                          # rear bench
    w.box((0, -0.62, 0.520), (0.98, 0.36, 0.128), "Seat", chamfer=0.045)
    w.box((0, -0.835, 0.755), (0.98, 0.11, 0.40), "Seat", chamfer=0.038, rot=(12, 0, 0))
    seats = w.build(B.PREFIX + "Seats", B.COLLECTION)

    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome"), 72)
    w.box((0, 0.685, 0.872), (1.04, 0.12, 0.096), "Dash", chamfer=0.032)
    w.cylinder((DRIVER_X, 0.622, 0.885), 0.046, 0.016, "Gauge", sides=10, rot=(90, 0, 0))
    w.bar((DRIVER_X, 0.610, 0.885), (DRIVER_X + 0.026, 0.610, 0.905), (0.006, 0.004), "Trim", chamfer=0.0)
    w.box((0.27, 0.622, 0.868), (0.26, 0.012, 0.062), "Trim", chamfer=0.008)                     # glovebox lid
    w.box((0.27, 0.614, 0.883), (0.045, 0.012, 0.012), "Chrome")
    w.tube([(DRIVER_X, 0.44, 0.88), (DRIVER_X, 0.73, 0.74)], 0.022, "Trim", sides=6)             # column
    w.tube([(0, 0.28, 0.31), (0, 0.24, 0.52)], 0.011, "Chrome", sides=6)                         # gear lever
    w.lathe([(-0.022, 0.0), (0.0, 0.028), (0.022, 0.0)], "Trim", sides=8, pos=(0, 0.237, 0.538))
    dash = w.build(B.PREFIX + "Dash", B.COLLECTION)

    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (DRIVER_X, 0.44, 0.885), 0.175, 0.015, 30.0
    steering = I.steering(B)
    V.empty("Cam_Driver", (DRIVER_X, -0.04, 1.19), collection_name=B.COLLECTION)
    for area, places in SLOTS.items():
        for k, pos in enumerate(places, 1):
            V.empty(f"Slot_{area}_{k}", pos, collection_name=B.COLLECTION, kind="CUBE", size=0.07)
    return [seats, dash, steering]


def build(B):
    pieces = glass(B) + front(B) + rear(B) + interior(B)
    V.remove(B.whole)
    return pieces + [(obj(B, n), None) for n in ("Door_L", "Door_R", "Hood", "EngineLid")]
