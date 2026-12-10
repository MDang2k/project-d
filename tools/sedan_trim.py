"""Stage 6 of the sedan: glass and chrome frames, bumpers, grille, lamps, mirrors, handles, wipers, plates, trim.
Parts that move with a door are joined into it (or parented to it: glass). `B` is the build_sedan module."""
import bpy

import vehicle as V
import workshop as W

import sedan_body as S

NOSE_Y, TAIL_Y = 2.19, -2.17            # front and rear faces of the shell


def glass_material():
    """Same transparent material as the other vehicles (tools/vehicle_parts.py): alpha blend, so you see inside."""
    m = bpy.data.materials.get("glass") or bpy.data.materials.new("glass")
    m.use_nodes = True
    n = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value = (0.62, 0.78, 0.86, 1)
    n.inputs["Alpha"].default_value = 0.22
    n.inputs["Roughness"].default_value = 0.05
    m.surface_render_method = "BLENDED"
    m.diffuse_color = (0.62, 0.78, 0.86, 0.22)
    return m


def piece(B, name, mats, seed=61):
    return W.Workshop(B.mats(*mats), seed), B.PREFIX + name


def built(B, w, name, origin=None, parent=None):
    ob, r = w.build(name, B.COLLECTION)
    if origin:
        V.set_origin(ob, origin)
    if parent:
        V.parent_keep(ob, parent)
    return ob, r


def join_into(B, host_name, w, name):
    extra, _ = w.build(name + "_Add", B.COLLECTION)
    host = bpy.data.objects[B.PREFIX + host_name]
    V.join(host, [extra])
    return host


def pane(B, name, outline, to3d, parent=None):
    w = W.Workshop([("glass", "#9EC7DB")], 62)
    S.prism_on(w, "glass", V.inset(outline, -0.014), to3d, -0.028, -0.022)
    ob, r = w.build(B.PREFIX + name, B.COLLECTION)
    ob.data.materials[0] = glass_material()
    if parent:
        V.parent_keep(ob, parent)
    return ob, r


def frame(w, outline, to3d, proud=0.008):
    S.band(w, "Chrome", V.inset(outline, -0.014), V.inset(outline, 0.014), to3d, -0.032, proud)


def rect(x0, x1, z0, z1, c=0.0):
    """Rectangle (u, v) with the corners cut by c."""
    if not c:
        return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]


def face_y(u, v, d):
    """Front and rear faces: u = x, v = z, d = y."""
    return (u, d, v)


# ---- glass, frames, door furniture ---------------------------------------------------------------------------------
def doors(B):
    out = []
    for s, lr in ((-1, "L"), (1, "R")):
        for tag, window, divider, handle_y, in (("F", S.WIN_F, (0.455, 0.435), (-0.05, 0.12)),
                                                ("R", S.WIN_R, (-0.675, -0.665), (-0.94, -0.77))):
            door = bpy.data.objects[f"{B.PREFIX}Door_{tag}{lr}"]
            out.append(pane(B, f"Glass_{tag}{lr}", window, S.side(s), door))
            w, name = piece(B, "Trim_" + tag + lr, ("Chrome",))
            frame(w, window, S.side(s))
            lo, hi = divider
            S.prism_on(w, "Chrome", [(lo - 0.011, 1.04), (lo + 0.011, 1.04), (hi + 0.011, 1.385), (hi - 0.011, 1.385)],
                       S.side(s), -0.030, 0.002)
            w.box((s * 0.876, sum(handle_y) / 2, 0.875), (0.022, handle_y[1] - handle_y[0], 0.026), "Chrome", chamfer=0.008)
            join_into(B, f"Door_{tag}{lr}", w, name)
        # mirror on the front door
        w, name = piece(B, "Mirror_" + lr, ("Chrome", "Mirror"))
        w.bar((s * 0.835, 0.73, 0.965), (s * 0.90, 0.70, 1.025), (0.025, 0.035), "Chrome", chamfer=0.007)
        w.box((s * 0.92, 0.69, 1.055), (0.12, 0.05, 0.10), "Chrome", chamfer=0.015)
        w.box((s * 0.92, 0.663, 1.055), (0.098, 0.006, 0.078), "Mirror")
        join_into(B, "Door_F" + lr, w, name)
    return out


# ---- front ----------------------------------------------------------------------------------------------------------
def bumper(B, name, y_mid, sign):
    """Chrome bar that follows the nose or tail in top view and wraps around the corners, with two overriders."""
    w, full = piece(B, name, ("Chrome", "Trim"))
    xy = [(-0.885, y_mid - 0.17), (-0.84, y_mid - 0.045), (-0.45, y_mid - 0.012), (0.0, y_mid),
          (0.45, y_mid - 0.012), (0.84, y_mid - 0.045), (0.885, y_mid - 0.17)]
    pts = [(x, sign * y) for x, y in xy]
    inner = [(x * (0.925 if abs(x) > 0.8 else 1.0), y - sign * 0.062) for x, y in pts]
    S.band(w, "Chrome", pts, inner, lambda u, v, d: (u, v, d), 0.38, 0.475, closed=False)
    for s in (-1, 1):
        y = sign * (y_mid - 0.005)
        w.box((s * 0.45, y, 0.432), (0.065, 0.05, 0.19), "Chrome", chamfer=0.015)
        w.box((s * 0.45, y + sign * 0.027, 0.432), (0.03, 0.008, 0.14), "Trim")
    return built(B, w, full, origin=(0, sign * (y_mid - 0.04), 0.43))


def front(B):
    out = [bumper(B, "BumperFront", 2.25, 1)]
    w, name = piece(B, "Trim_Front", ("Chrome", "Trim", "Plate"))
    grille = rect(-0.775, 0.775, 0.600, 0.800, 0.025)
    S.prism_on(w, "Trim", grille, face_y, NOSE_Y - 0.02, NOSE_Y + 0.004)
    S.band(w, "Chrome", grille, V.inset(grille, 0.018), face_y, NOSE_Y, NOSE_Y + 0.022)
    for k in range(5):
        w.box((0, NOSE_Y + 0.008, 0.633 + k * 0.034), (0.97, 0.016, 0.011), "Chrome")
    for s in (-1, 1):
        w.box((s * 0.195, NOSE_Y + 0.002, 0.535), (0.33, 0.012, 0.024), "Trim")      # slots under the grille
    w.box((0, 2.228, 0.325), (0.46, 0.014, 0.11), "Plate", chamfer=0.004)
    out.append(built(B, w, name))
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = piece(B, "Headlight_" + lr, ("Chrome", "Headlight"))
        lamp = rect(*sorted((s * 0.505, s * 0.765)), 0.622, 0.778, 0.032)
        S.prism_on(w, "Headlight", V.inset(lamp, 0.016), face_y, NOSE_Y, NOSE_Y + 0.028)
        S.band(w, "Chrome", lamp, V.inset(lamp, 0.020), face_y, NOSE_Y, NOSE_Y + 0.034)
        out.append(built(B, w, name, origin=(s * 0.635, NOSE_Y, 0.70)))
        w, name = piece(B, "Indicator_F" + lr, ("Amber", "Reverse", "Chrome"))
        w.box((s * 0.725, NOSE_Y + 0.008, 0.535), (0.10, 0.022, 0.052), "Amber", chamfer=0.006)
        w.box((s * 0.595, NOSE_Y + 0.008, 0.535), (0.12, 0.022, 0.052), "Reverse", chamfer=0.006)
        w.box((s * 0.852, 1.955, 0.70), (0.014, 0.095, 0.028), "Amber", chamfer=0.004)     # fender repeater
        out.append(built(B, w, name, origin=(s * 0.66, NOSE_Y, 0.535)))
    return out


# ---- rear -----------------------------------------------------------------------------------------------------------
def rear(B):
    out = [bumper(B, "BumperRear", 2.235, -1)]
    w, name = piece(B, "Trim_Rear", ("Chrome", "Trim", "Plate"))
    w.box((0, TAIL_Y - 0.006, 0.645), (0.43, 0.014, 0.125), "Chrome", chamfer=0.004)
    w.box((0, TAIL_Y - 0.015, 0.645), (0.40, 0.008, 0.10), "Plate")
    out.append(built(B, w, name))
    for s, lr in ((-1, "L"), (1, "R")):
        w, name = piece(B, "Taillight_" + lr, ("Chrome", "Amber", "Red", "Reverse"))
        lamp = rect(*sorted((s * 0.485, s * 0.775)), 0.595, 0.705, 0.014)
        S.band(w, "Chrome", lamp, V.inset(lamp, 0.013), face_y, TAIL_Y, TAIL_Y - 0.028)
        for k, mat in enumerate(("Reverse", "Red", "Amber")):                      # inside to outside
            x0 = 0.497 + k * 0.089
            S.prism_on(w, mat, rect(*sorted((s * x0, s * (x0 + 0.087))), 0.606, 0.694), face_y, TAIL_Y, TAIL_Y - 0.022)
        out.append(built(B, w, name, origin=(s * 0.63, TAIL_Y, 0.65)))
    return out


# ---- body glass, wipers, side strips --------------------------------------------------------------------------------
def body_trim(B):
    out = [pane(B, "Glass_Windscreen", S.SCREEN, S.FRONT_PLANE), pane(B, "Glass_Rear", S.REAR, S.REAR_PLANE)]
    w, name = piece(B, "Trim_Body", ("Chrome", "Trim", "Mirror"))
    frame(w, S.SCREEN, S.FRONT_PLANE, 0.02)      # proud enough to clear the crown of the roof
    frame(w, S.REAR, S.REAR_PLANE, 0.02)
    for x0, x1 in ((-0.47, 0.02), (0.60, 0.13)):                                  # wipers
        w.bar(S.FRONT_PLANE(x0, 1.055, 0.012), S.FRONT_PLANE(x1, 1.105, 0.012), (0.016, 0.022), "Trim", chamfer=0.004)
        w.bar(S.FRONT_PLANE(x0, 1.035, 0.0), S.FRONT_PLANE(x0 * 0.4 + x1 * 0.6, 1.09, 0.02), (0.012, 0.012), "Chrome")
    for s in (-1, 1):
        w.box((s * 0.855, 0.19, 0.315), (0.016, 1.84, 0.028), "Chrome", chamfer=0.006)   # sill strip
    w.box((0, 0.60, 1.375), (0.19, 0.03, 0.06), "Chrome", chamfer=0.012)             # interior mirror
    w.box((0, 0.583, 1.375), (0.17, 0.006, 0.045), "Mirror")
    w.bar((0, 0.60, 1.40), (0, 0.565, 1.445), (0.012, 0.012), "Trim")
    out.append(built(B, w, name))
    return out


def build(B):
    pieces = doors(B) + front(B) + rear(B) + body_trim(B)
    joined = [(bpy.data.objects[f"{B.PREFIX}Door_{t}"], None) for t in ("FL", "FR", "RL", "RR")]
    return pieces + [(ob, V.check_object(ob)) for ob, _ in joined]
