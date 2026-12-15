"""Glass, mirrors, lamps, grille, bumpers, hood ribs, door furniture, interior (seats, dash, steering wheel, shifter), weathering
and the markers of the eastern jeep (tools/build_jeep_east.py). Shapes are shared with the sedan. `B` is what
build_jeep_east shares."""
import math

import bpy
from mathutils import Vector

import vehicle as V
import workshop as W

import sedan_body as S
import sedan_interior as I
import sedan_trim as T
import jeep_east_body as body

DRIVER_X = -0.36
SLOTS = {"Seat_Front": (0.36, 0.05, 0.64), "Rear_Bench": (0.0, -0.62, 0.64), "Cargo": (0.0, -1.38, 0.62)}
NOSE_Y, TAIL_Y = 1.87, -1.90
HOOD_Z = ((0.95, 1.255), (1.50, 1.205), (1.87, 1.150))      # top of the hood at the centre line (y, z)


def obj(B, name):
    return bpy.data.objects[B.PREFIX + name]


def seal(w, outline, to3d, proud):
    """Black rubber around a window."""
    S.band(w, "Trim", V.inset(outline, -0.020), V.inset(outline, 0.010), to3d, -0.030, proud)


def hood_z(y):
    return V.interp([(a, b) for a, b in reversed(HOOD_Z)], y) + body.CROWN


# ---- glass, doors, mirrors, wipers ------------------------------------------------------------------------------------
def glass(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        for tag, windows, handle_y, hinge_y in (("F", (body.WIN_F, body.VENT_F), 0.00, 0.634), ("R", (body.WIN_R, body.QUARTER_R), -0.56, -0.178)):
            door = obj(B, f"Door_{tag}{lr}")
            for k, outline in enumerate(windows):
                out.append(T.pane(B, f"Glass_{tag}{lr}{k}", outline, body.side(s), door))
            w, name = T.piece(B, f"Trim_{tag}{lr}", ("Trim", "Metal", "Paint"))
            seal(w, windows[0], body.side(s), 0.004)
            x = body.SIDE_X + 0.045
            w.box((s * x, handle_y, 1.075), (0.020, 0.150, 0.026), "Metal", chamfer=0.006)                     # handle
            for z in (0.62, 1.12):                                                                          # hinge plates
                w.box((s * 0.862, hinge_y - 0.012, z), (0.014, 0.034, 0.060), "Metal")
            if tag == "R":                                                                                  # fuel flap
                w.box((s * 0.864, -0.43, 0.70), (0.012, 0.19, 0.22), "Paint", chamfer=0.04)
            T.join_into(B, f"Door_{tag}{lr}", w, name)
    for k, outline in enumerate((body.SCREEN_L, body.SCREEN_R)):
        out.append(T.pane(B, f"Glass_Windscreen{k}", outline, body.FRONT_PLANE))
    w, name = T.piece(B, "Trim_Windscreen", ("Trim", "Metal", "Mirror", "Chrome"))
    for outline in (body.SCREEN_L, body.SCREEN_R):
        seal(w, outline, body.FRONT_PLANE, 0.010)
    for s in (-1, 1):
        x0, x1 = (s * 0.62, s * 0.12)                                                                      # wipers
        w.bar(body.FRONT_PLANE(x0, 1.345, 0.018), body.FRONT_PLANE(x1, 1.50, 0.018), (0.014, 0.018), "Trim", chamfer=0.003)
        w.bar(body.FRONT_PLANE(x0, 1.335, 0.004), body.FRONT_PLANE(x0 * 0.8 + x1 * 0.2, 1.375, 0.022), (0.010, 0.010), "Chrome",
              chamfer=0.0)
        # mirror: arm from the pillar base, head with its face to the rear
        w.bar((s * 0.795, 0.60, 1.20), (s * 0.860, 0.545, 1.30), (0.026, 0.026), "Metal", chamfer=0.006)
        w.bar((s * 0.860, 0.545, 1.30), (s * 0.872, 0.53, 1.31), (0.034, 0.030), "Metal", chamfer=0.006)
        w.box((s * 0.874, 0.515, 1.385), (0.138, 0.050, 0.208), "Trim", chamfer=0.016)
        w.box((s * 0.874, 0.488, 1.385), (0.112, 0.008, 0.182), "Mirror")
    out.append(T.built(B, w, name))
    return out


# ---- front and rear ----------------------------------------------------------------------------------------------------
def bumper(B):
    """Flat steel bar, bent back at the ends, on two brackets, with a tow hook."""
    w, name = T.piece(B, "BumperFront", ("Metal", "Trim", "Chassis"))
    xy = [(-0.870, 1.745), (-0.835, 1.900), (-0.50, 1.985), (0.0, 1.998), (0.50, 1.985), (0.835, 1.900), (0.870, 1.745)]
    inner = [(x * (0.965 if abs(x) > 0.8 else 1.0), y - 0.040) for x, y in xy]
    S.band(w, "Metal", xy, inner, lambda u, v, d: (u, v, d), 0.515, 0.620, closed=False)
    for s in (-1, 1):
        w.box((s * 0.40, 1.90, 0.567), (0.07, 0.19, 0.08), "Chassis")                                      # bracket to the frame
        w.box((s * 0.30, 1.93, 0.500), (0.04, 0.060, 0.032), "Metal", chamfer=0.0)
    w.bar((-0.62, 1.992, 0.50), (-0.58, 1.965, 0.545), (0.032, 0.032), "Metal", chamfer=0.006)              # tow hook
    return [T.built(B, w, name, origin=(0, 1.9, 0.57))]


def front(B):
    out = bumper(B)
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        at = (s * 0.520, NOSE_Y - 0.01, 0.940)
        w.lathe([(-0.030, 0.108), (0.020, 0.108), (0.038, 0.090)], "Chrome", sides=10, rot=(-90, 0, 0), pos=at)
        w.lathe([(0.025, 0.086), (0.046, 0.066), (0.056, 0.0)], "Headlight", sides=10, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
        w, name = T.piece(B, "Indicator_F" + lr, ("Amber", "Chrome"))
        at = (s * 0.585, NOSE_Y - 0.01, 0.750)
        w.lathe([(-0.025, 0.060), (0.014, 0.060), (0.028, 0.048)], "Amber", sides=8, rot=(-90, 0, 0), pos=at)
        out.append(T.built(B, w, name, origin=at))
    w, name = T.piece(B, "Trim_Front", ("Trim", "Slot", "Chrome", "Paint"))
    upper = T.rect(-0.305, 0.305, 0.960, 1.062, 0.030)
    S.prism_on(w, "Slot", upper, T.face_y, NOSE_Y - 0.020, NOSE_Y + 0.008)
    S.band(w, "Trim", V.inset(upper, -0.014), upper, T.face_y, NOSE_Y - 0.005, NOSE_Y + 0.016)
    for k in range(-2, 3):
        w.box((k * 0.095, NOSE_Y + 0.006, 1.011), (0.012, 0.010, 0.085), "Chrome")
    lower = T.rect(-0.340, 0.340, 0.795, 0.900, 0.030)
    S.prism_on(w, "Slot", lower, T.face_y, NOSE_Y - 0.020, NOSE_Y + 0.008)
    S.band(w, "Paint", V.inset(lower, -0.016), lower, T.face_y, NOSE_Y - 0.005, NOSE_Y + 0.018)
    for x in (-0.20, 0.0, 0.20):
        S.prism_on(w, "Slot", T.rect(x - 0.075, x + 0.075, 0.742, 0.780, 0.008), T.face_y, NOSE_Y - 0.01, NOSE_Y + 0.008)
    out.append(T.built(B, w, name))
    return out


def rear(B):
    out = []
    w, name = T.piece(B, "BumperRear", ("Metal", "Trim", "Chassis"))
    w.box((0, -1.962, 0.545), (1.24, 0.060, 0.100), "Trim")
    for s in (-1, 1):
        w.box((s * 0.40, -1.975, 0.545), (0.26, 0.085, 0.110), "Metal", chamfer=0.012)                    # guards
        w.box((s * 0.40, -1.915, 0.545), (0.07, 0.07, 0.07), "Chassis")
    w.bar((0.0, -1.99, 0.62), (0.0, -2.045, 0.575), (0.05, 0.05), "Metal", chamfer=0.008)                    # tow hook
    out.append(T.built(B, w, name, origin=(0, -1.96, 0.545)))
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = T.piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red"))
        x0, x1 = sorted((s * 0.640, s * 0.730))
        ring = T.rect(x0, x1, 0.665, 0.895, 0.018)
        S.band(w, "Chrome", ring, V.inset(ring, 0.010), T.face_y, TAIL_Y + 0.02, TAIL_Y - 0.022)
        S.prism_on(w, "Amber", T.rect(x0 + 0.008, x1 - 0.008, 0.780, 0.885, 0.010), T.face_y, TAIL_Y + 0.02, TAIL_Y - 0.018)
        S.prism_on(w, "Red", T.rect(x0 + 0.008, x1 - 0.008, 0.675, 0.775, 0.010), T.face_y, TAIL_Y + 0.02, TAIL_Y - 0.018)
        S.prism_on(w, "Red", T.rect(s * 0.688 - 0.020, s * 0.688 + 0.020, 0.560, 0.600, 0.010), T.face_y, TAIL_Y + 0.02, TAIL_Y - 0.014)
        out.append(T.built(B, w, name, origin=(s * 0.685, TAIL_Y, 0.78)))
    w, name = T.piece(B, "Trim_Rear", ("Plate", "Trim", "Chassis"))
    S.prism_on(w, "Plate", T.rect(-0.455, -0.100, 0.560, 0.700, 0.010), T.face_y, TAIL_Y + 0.02, TAIL_Y - 0.012)       # plate
    w.box((-0.395, TAIL_Y - 0.014, 0.940), (0.085, 0.030, 0.060), "Plate", chamfer=0.008)                               # lamp
    w.box((-0.30, TAIL_Y - 0.015, 0.84), (0.20, 0.032, 0.040), "Trim", chamfer=0.006)                                   # handle
    for s in (-1, 1):                                                                                                   # mud flaps
        w.box((s * 0.725, B.AXLE_R - 0.50, 0.395), (0.20, 0.018, 0.25), "Trim")
    out.append(T.built(B, w, name))
    return out


def hood_parts(B):
    w, name = T.piece(B, "Trim_Hood", ("Paint", "Trim", "Slot"))
    for x in (-0.40, -0.20, 0.0, 0.20, 0.40):                                                  # ribs
        w.bar((x, 1.02, hood_z(1.02) + 0.002), (x, 1.76, hood_z(1.76) + 0.002), (0.030, 0.014), "Paint", chamfer=0.0)
    for s in (-1, 1):                                                                           # side louvres
        for k in range(3):
            w.box((s * 0.752, 1.04 + k * 0.05, 1.13), (0.012, 0.016, 0.070), "Slot")
        w.box((s * 0.60, 0.975, 1.245), (0.060, 0.030, 0.018), "Trim")                          # catch
    T.join_into(B, "Hood", w, name)


# ---- interior ---------------------------------------------------------------------------------------------------------------
def interior(B):
    w = W.Workshop(B.mats("Seat", "Dash"), 71)
    for s in (-1, 1):
        x = s * 0.36
        w.box((x, 0.05, 0.520), (0.46, 0.46, 0.100), "Seat", chamfer=0.045)                       # front bucket seats
        w.box((x, 0.05, 0.455), (0.34, 0.34, 0.040), "Dash")
        w.box((x, -0.20, 0.860), (0.46, 0.090, 0.540), "Seat", chamfer=0.038, rot=(10, 0, 0))
    w.box((0, -0.62, 0.520), (1.40, 0.46, 0.110), "Seat", chamfer=0.045)                          # rear bench
    w.box((0, -0.62, 0.455), (1.30, 0.36, 0.040), "Dash")
    w.box((0, -0.88, 0.870), (1.40, 0.100, 0.500), "Seat", chamfer=0.038, rot=(10, 0, 0))
    seats = w.build(B.PREFIX + "Seats", B.COLLECTION)

    w = W.Workshop(B.mats("Dash", "Trim", "Gauge", "Chrome", "Metal"), 72)
    w.box((0, 0.640, 1.030), (1.56, 0.120, 0.150), "Dash", chamfer=0.030)
    w.box((0, 0.690, 1.150), (1.56, 0.100, 0.040), "Dash", chamfer=0.012)                         # cowl shelf
    w.box((DRIVER_X, 0.575, 1.040), (0.30, 0.020, 0.100), "Trim", chamfer=0.008)                    # instrument pod
    w.cylinder((DRIVER_X + 0.07, 0.563, 1.040), 0.042, 0.012, "Gauge", sides=8, rot=(90, 0, 0))
    w.cylinder((DRIVER_X - 0.07, 0.563, 1.040), 0.042, 0.012, "Gauge", sides=8, rot=(90, 0, 0))
    w.box((0.34, 0.573, 1.030), (0.34, 0.012, 0.100), "Trim", chamfer=0.008)                       # glove box lid
    w.tube([(DRIVER_X, 0.31, 1.05), (DRIVER_X, 0.60, 0.92)], 0.026, "Trim", sides=6)             # column
    w.tube([(0.02, 0.34, 0.60), (0.0, 0.29, 0.92)], 0.012, "Chrome", sides=6)                      # gear lever
    w.lathe([(-0.025, 0.0), (0.0, 0.034), (0.025, 0.0)], "Trim", sides=8, pos=(0.0, 0.288, 0.945))
    w.tube([(0.16, 0.34, 0.60), (0.17, 0.30, 0.84)], 0.010, "Chrome", sides=6)                     # transfer lever
    dash = w.build(B.PREFIX + "Dash", B.COLLECTION)

    I.WHEEL_C, I.WHEEL_R, I.WHEEL_T, I.TILT = (DRIVER_X, 0.30, 1.05), 0.200, 0.016, 28.0
    steering = I.steering(B)
    V.empty("Cam_Driver", (DRIVER_X, -0.02, 1.38), collection_name=B.COLLECTION)
    for name, pos in SLOTS.items():
        V.empty("Slot_" + name, pos, collection_name=B.COLLECTION, kind="CUBE", size=0.08)
    return [seats, dash, steering]


def build(B, interior_stage=True):
    pieces = glass(B) + front(B) + rear(B)
    hood_parts(B)
    if interior_stage:
        pieces += interior(B)
    V.remove(B.whole)
    return pieces + [(obj(B, n), None) for n in ("Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood")]
