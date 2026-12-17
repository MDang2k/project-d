"""Models of catalog sheet E1 (lockers and cases): single and double lockers, wooden chest, hard case, duffel bag, rifle rack.
Metres, Z up, +Y front, body centred on x and y (the open states keep the closed body in place), lowest point z = 0."""
import math
import random

import bmesh
from mathutils import Matrix, Vector

import build_props_common as C
from build_ak import obj, skin
from build_props_road import tube_path
from int_storage_lib import (B, DARK, PAPER, ROPE, cup, foot, louvers, padlock, paint, paint_in, ring_loft, swing)

PAINT, PAINT_IN = C.GREEN, (3, 1)                     # locker paint and its darker inside
CHEST, CHEST_D, RAW = C.OLIVE, (0, 1), C.WOOD_L
CASE, FOAM = C.STEEL, C.METAL_D
CANVAS, CANVAS_D = (13, 0), (13, 1)
RACK = C.WOOD


# ---------------------------------------------------------------- 1, 2, 3: lockers
CW, LD, LH, LEG = .42, .50, 1.80, .10


def locker(n, open_ids=(), pad=True):
    """Steel locker of n compartments (0.42 wide each, 0.5 deep, 1.8 tall on four splayed feet). Closed: a solid block with a
    louvred door per compartment (hinges on the outer edge, latch plate and padlock at the meeting edge). Open: a hollow
    shell with a hat shelf and a hook rail (single) or a hanging rod (double), the doors in open_ids swung out about 130 degrees."""
    hw, hd = n * CW / 2, LD / 2
    z0, z1 = LEG, LH - .015
    hollow = bool(open_ids)
    parts = [foot(sx * (hw - .045), sy * (hd - .045), 0, LEG + .01, .018, .034, PAINT) for sx in (-1, 1) for sy in (-1, 1)]
    parts.append(B(-hw - .004, hw + .004, -hd - .004, hd + .004, z1, LH, PAINT))                     # the top cap
    if not hollow:
        parts.append(B(-hw, hw, -hd, hd, z0, z1, PAINT))
    else:
        t = .012
        cav = (0, 0, (z0 + z1) / 2)
        shell = [B(-hw, -hw + t, -hd, hd, z0, z1, PAINT), B(hw - t, hw, -hd, hd, z0, z1, PAINT), B(-hw, hw, -hd, -hd + t, z0, z1, PAINT),
                 B(-hw, hw, -hd, hd, z0, z0 + t, PAINT), B(-hw, hw, -hd, hd, z1 - t, z1, PAINT),
                 B(-hw + t, -hw + .034, hd - .016, hd, z0, z1, PAINT), B(hw - .034, hw - t, hd - .016, hd, z0, z1, PAINT),
                 B(-hw, hw, hd - .016, hd, z1 - .034, z1, PAINT), B(-hw, hw, hd - .016, hd, z0, z0 + .034, PAINT)]
        for k in range(1, n):
            shell.append(B(-hw + k * CW - .006, -hw + k * CW + .006, -hd, hd - .02, z0, z1, PAINT))
        parts += [paint_in(s, cav, PAINT_IN) for s in shell]
    for k in range(n):
        cx = (k - (n - 1) / 2) * CW
        right = k == n - 1                                                                      # hinge side
        d = -1 if right else 1                                                                  # the door runs from the hinge towards d
        xa, xb = cx - CW / 2 + .004, cx + CW / 2 - .004
        hx, fx = (xb, xa) if right else (xa, xb)
        yo = hd + .012
        dz0, dz1 = z0 + .004, z1 - .004
        dp = [B(xa, xb, hd, yo, dz0, dz1, PAINT)]
        dp += louvers(xa + .05, xb - .05, 1.52, 1.70, yo, 4, PAINT, PAINT_IN) + louvers(xa + .05, xb - .05, .22, .38, yo, 4, PAINT, PAINT_IN)
        dp.append(B(cx - .05, cx + .05, yo, yo + .004, 1.725, 1.765, C.STEEL_L))                 # a blank label holder
        if hollow:                                                                              # the stiffening flanges show on the inside
            dp += [B(xa, xb, hd - .018, hd, dz1 - .02, dz1, PAINT_IN), B(xa, xb, hd - .018, hd, dz0, dz0 + .02, PAINT_IN),
                   B(xa, xa + .02, hd - .018, hd, dz0, dz1, PAINT_IN), B(xb - .02, xb, hd - .018, hd, dz0, dz1, PAINT_IN)]
        for zh in (.22, .88, 1.54):                                                             # hinge knuckles on the outer edge
            dp.append(B(hx - .008 - d * .004, hx + .008 - d * .004, hd - .004, yo + .008, zh, zh + .07, C.STEEL))
        ix = fx - d * .045                                                                      # latch plate near the free edge
        dp += [B(ix - .02, ix + .02, yo, yo + .012, .9, 1.2, C.STEEL_L), B(ix - .006, ix + .006, yo + .012, yo + .02, 1.02, 1.12, C.STEEL)]
        if pad and right:
            dp += [B(fx - d * .006 - .01, fx - d * .006 + .01, yo, yo + .016, 1.06, 1.1, C.STEEL)] + padlock(fx - d * .03, yo + .03, 1.07)
        if k in open_ids:
            dp.append(B(ix - .015, ix + .015, hd - .03, hd - .018, .35, 1.5, PAINT_IN))              # a long latch rod on the inside
            parts.append(swing(dp, "door", (hx, hd + .006, 0), (0, 0, d * 130)))
        else:
            parts += dp
        if hollow:
            iw = CW / 2 - .02
            parts.append(paint_in(B(cx - iw, cx + iw, -hd + .012, hd - .03, 1.55, 1.562, PAINT), (cx, 0, 1.2), PAINT_IN))   # hat shelf
            parts.append(B(cx - iw, cx + iw, hd - .03, hd - .016, 1.55, 1.58, PAINT_IN))
            if n == 1:                                                                          # a hook rail with three hooks
                parts.append(B(cx - .17, cx + .17, -hd + .012, -hd + .03, 1.46, 1.5, PAINT_IN))
                for x in (-.1, 0, .1):
                    parts.append(tube_path("hook", [(cx + x, -hd + .03, 1.48), (cx + x, -hd + .1, 1.48), (cx + x, -hd + .11, 1.42)], .007, C.STEEL, 4))
            else:                                                                               # a hanging rod
                parts.append(C.drum("rod", (cx - iw, -hd + .13, 1.48), (cx + iw, -hd + .13, 1.48), .009, C.STEEL_L, 6))
                for sx in (-1, 1):
                    parts.append(B(cx + sx * iw - .008, cx + sx * iw + .008 - sx * .02, -hd + .012, -hd + .15, 1.46, 1.5, PAINT_IN))
    return C.join_all("locker", parts)


# ---------------------------------------------------------------- 4, 5: wooden chest
def corner(sx, sy, hw, hd, z0, z1):
    """A steel corner cap: two thin plates wrapped round a vertical corner of the box (nothing sticks into the inside)."""
    return [B(sx * (hw - .002), sx * (hw + .005), sy * (hd - .055), sy * (hd + .005), z0, z1, C.STEEL_D),
            B(sx * (hw - .055), sx * (hw - .002), sy * (hd - .002), sy * (hd + .005), z0, z1, C.STEEL_D)]


def chest(is_open):
    """Wooden weapon/ammo chest 0.78 x 0.44 x 0.4, painted olive: three boards on each side, steel corner caps, two battens
    over the lid, a hasp and staple on the front and a rope loop handle through each end. Open: a hollow bare-wood box and
    the lid swung up and back about 105 degrees, bare planks and two battens on its underside."""
    W, D, BH, LHT = .78, .44, .24, .155
    hw, hd = W / 2, D / 2
    parts = []
    if not is_open:
        parts.append(B(-hw + .014, hw - .014, -hd + .014, hd - .014, 0, BH, CHEST_D))
    else:
        cav = (0, 0, BH * .6)
        for b in (B(-hw + .014, hw - .014, -hd + .014, hd - .014, 0, .02, RAW), B(-hw + .014, hw - .014, hd - .026, hd - .014, 0, BH, RAW),
                  B(-hw + .014, hw - .014, -hd + .014, -hd + .026, 0, BH, RAW), B(-hw + .014, -hw + .026, -hd + .026, hd - .026, 0, BH, RAW),
                  B(hw - .026, hw - .014, -hd + .026, hd - .026, 0, BH, RAW)):
            parts.append(b)
    for k in range(3):
        za, zb = k * .08 + .003, (k + 1) * .08 - .003
        for sy in (-1, 1):
            parts.append(B(-hw, hw, sy * (hd - .014), sy * hd, za, zb, CHEST))
        for sx in (-1, 1):
            parts.append(B(sx * (hw - .014), sx * hw, -hd + .014, hd - .014, za, zb, CHEST))
    for x in (-.26, .26):                                                                       # battens on the body faces
        for sy in (-1, 1):
            parts.append(B(x - .03, x + .03, sy * hd, sy * (hd + .01), 0, BH, CHEST))
    for sx in (-1, 1):                                                                          # corner caps and rope handles
        for sy in (-1, 1):
            parts += corner(sx, sy, hw, hd, 0, .05)
        s = sx
        parts.append(tube_path("rope", [(s * hw, -.08, .16), (s * (hw + .045), -.07, .15), (s * (hw + .065), 0, .14), (s * (hw + .045), .07, .15), (s * hw, .08, .16)], .011, ROPE, 4))
    parts += [B(-.025, .025, hd + .002, hd + .03, BH - .07, BH - .035, C.STEEL), B(-.012, .012, hd + .03, hd + .042, BH - .055, BH - .03, C.STEEL_L)]   # the staple
    # the lid, built closed (hinge line along the back top edge) and swung when open
    zl, ztp = BH, BH + LHT
    lid = []
    if not is_open:
        lid.append(B(-hw - .004, hw + .004, -hd - .008, hd + .008, zl, ztp, CHEST))
    else:
        cav = (0, 0, zl + LHT * .6)
        lid.append(paint_in(B(-hw - .004, hw + .004, -hd - .008, hd + .008, ztp - .02, ztp, CHEST), cav, RAW))
        for sy in (-1, 1):
            lid.append(paint_in(B(-hw - .004, hw + .004, sy * (hd - .012), sy * (hd + .008), zl, ztp - .02, CHEST), cav, RAW))
        for sx in (-1, 1):
            lid.append(paint_in(B(sx * (hw - .016), sx * (hw + .004), -hd + .012, hd - .012, zl, ztp - .02, CHEST), cav, RAW))
        for x in (-.26, .26):                                                                   # battens on the underside
            lid.append(B(x - .03, x + .03, -hd + .012, hd - .012, ztp - .032, ztp - .02, C.WOOD_D))
    for x in (-.26, .26):
        lid.append(B(x - .032, x + .032, -hd - .008, hd + .008, ztp, ztp + .012, CHEST))
        for sy in (-1, 1):
            lid.append(B(x - .032, x + .032, sy * (hd + .008), sy * (hd + .02), zl, ztp + .012, CHEST))
    for sx in (-1, 1):
        for sy in (-1, 1):
            lid += corner(sx, sy, hw + .004, hd + .008, ztp + .012 - .05, ztp + .012)
    lid.append(B(-.03, .03, hd + .02, hd + .028, zl + .02, zl + .13, C.STEEL))                   # the hasp
    for x in (-.09, .09):
        lid.append(B(x - .03, x + .03, -hd - .008, -hd + .006, zl - .02, zl + .08, C.STEEL))     # hinge plates
    if is_open:
        parts.append(swing(lid, "lid", (0, -hd - .008, zl), (105, 0, 0)))
    else:
        parts += lid
    return C.join_all("chest", parts)


# ---------------------------------------------------------------- 6: hard case
def case(is_open):
    """Hard-shell equipment case 0.70 x 0.42 x 0.30: a rounded two-part shell (rubber seam between), pressed ribs on the lid and
    base, steel corner guards, two latches and a handle on the front, a grab handle on each end, two hinges at the back. Open: the
    lid up about 105 degrees, foam inserts with three pockets in both halves."""
    hx, hy, ch = .35, .21, .035
    zs, zl, ztp = .166, .174, .30
    base_p, lid_p = [cup(hx, hy, 0, zs, ch, .016, .016, CASE)], [cup(hx, hy, ztp, zl, ch, .016, .016, CASE)]
    if not is_open:
        base_p.append(B(-hx + .006, hx - .006, -hy + .006, hy - .006, zs - .004, zl + .004, DARK))      # the rubber seam seen through the gap
    lid_p.append(B(-hx + .01, hx - .01, -hy + .01, hy - .01, ztp - .003, ztp + .004, CASE))
    for x in [-.27 + .09 * i for i in range(7)]:                                                # ribs on top
        lid_p.append(B(x - .011, x + .011, -.17, .17, ztp, ztp + .01, CASE))
    for sy in (-1, 1):
        for x in (-.26, -.09, .09, .26):
            lid_p.append(B(x - .011, x + .011, sy * hy, sy * (hy + .008), zl + .01, ztp - .02, CASE))
            base_p.append(B(x - .011, x + .011, sy * hy, sy * (hy + .008), .03, zs - .01, CASE))
    for sx in (-1, 1):
        for sy in (-1, 1):
            base_p.append(B(sx * hx, sx * (hx - .06), sy * hy, sy * (hy - .06), 0, .06, C.STEEL_D))
            lid_p.append(B(sx * hx, sx * (hx - .06), sy * hy, sy * (hy - .06), ztp - .06, ztp, C.STEEL_D))
    for x in (-.2, .2):                                                                         # latches: hook on the lid, catch on the base
        lid_p.append(B(x - .03, x + .03, hy + .002, hy + .014, zl + .0, zl + .07, C.STEEL_L))
        base_p.append(B(x - .03, x + .03, hy + .002, hy + .018, zs - .07, zs, C.STEEL_L))
    base_p += [B(-.1, .1, hy, hy + .018, .035, .125, C.STEEL_D), B(-.075, .075, hy + .018, hy + .034, .06, .095, DARK)]   # the front handle
    for sx in (-1, 1):
        base_p.append(B(sx * hx, sx * (hx + .02), -.07, .07, .06, .11, C.STEEL_D))               # the grab handles on the ends
        lid_p.append(B(sx * .2 - .04, sx * .2 + .04, -hy - .016, -hy, zl, ztp - .03, C.STEEL_D))   # the hinges
    if is_open:
        fb = [B(-hx + .016, hx - .016, -hy + .016, hy - .016, .016, .062, FOAM),
              B(-hx + .016, -hx + .046, -hy + .016, hy - .016, .062, .15, FOAM), B(hx - .046, hx - .016, -hy + .016, hy - .016, .062, .15, FOAM),
              B(-hx + .016, hx - .016, -hy + .016, -hy + .046, .062, .15, FOAM), B(-hx + .016, hx - .016, hy - .046, hy - .016, .062, .15, FOAM)]
        for x in (-.11, .11):
            fb.append(B(x - .016, x + .016, -hy + .016, hy - .016, .062, .15, FOAM))
        base_p += fb
        lid_p.append(B(-hx + .016, hx - .016, -hy + .016, hy - .016, ztp - .046, ztp - .016, FOAM))
        parts = base_p + [swing(lid_p, "lid", (0, -hy, zs), (105, 0, 0))]
    else:
        parts = base_p + lid_p
    return C.join_all("case", parts)


# ---------------------------------------------------------------- 7: duffel bag
def duffel(is_open):
    """Canvas duffel bag lying along X, 0.98 long and 0.38 across: a stuffed sausage with pinched ends, a strap carry handle on top and
    its neck at +X. Closed: the neck cinched with a rope, tails hanging. Open: the mouth wide open and rolled, a dark inside, the
    rope slack in a loose loop on the floor."""
    L, W, H = .8, .38, .34
    rnd = random.Random(7)
    body = [(-.5, .22, .22, .5), (-.49, .62, .62, .5), (-.46, .84, .84, .5), (-.40, .95, .95, .5), (-.28, 1, 1, .5), (.2, 1, 1, .5), (.32, .96, .95, .5)]
    if not is_open:
        prof = body + [(.40, .82, .8, .48), (.46, .58, .56, .44), (.50, .34, .34, .4), (.53, .26, .26, .38), (.58, .42, .4, .36), (.66, .52, .5, .34), (.70, .44, .42, .33)]
    else:
        prof = body + [(.42, .86, .86, .5), (.50, .8, .8, .5), (.56, .86, .86, .5), (.575, .8, .8, .5), (.54, .66, .66, .5), (.42, .6, .6, .5), (.3, .5, .5, .5), (.28, .2, .2, .5)]
    n_out = len(body) + 3                                                                       # rings up to the rolled lip
    SIDES = 12
    rings = []
    for r_i, (t, ws, hs, zc) in enumerate(prof):
        ring = []
        for i_s, a in enumerate(2 * math.pi * (i + .5) / SIDES for i in range(SIDES)):
            k = rnd.uniform(.96, 1.03)
            if not is_open and r_i >= len(body) + 3:                                            # the gathered ruffle: alternate vertices pulled in
                k *= 1 + .22 * (-1) ** i_s
            ring.append(Vector((t * L, math.cos(a) * W / 2 * ws * k, zc * H + math.sin(a) * hs * H / 2 * k)))
        rings.append(ring)
    bag = ring_loft("bag", rings, CANVAS)
    if is_open:
        paint(bag, lambda f: DARK if f.index == len(bag.data.polygons) - 1 else (CANVAS_D if SIDES * n_out <= f.index < len(bag.data.polygons) - 2 else None))
    parts = [bag]
    for sx in (-1, 1):                                                                           # the carry handle: two feet and a grip
        parts.append(C.beam("strap", (-.02 + sx * .13, 0, H - .02), (-.02 + sx * .115, 0, H + .075), .04, .014, CANVAS_D, up=(0, 1, 0)))
    parts.append(B(-.02 - .125, -.02 + .125, -.026, .026, H + .065, H + .085, CANVAS_D))
    if not is_open:
        parts.append(C.drum("cord", (.53 * L - .02, 0, .38 * H), (.53 * L + .02, 0, .38 * H), .06, ROPE, 8))
        parts.append(tube_path("tail1", [(.53 * L, .04, .38 * H - .04), (.53 * L + .03, .12, .1), (.53 * L + .0, .17, .012)], .011, ROPE, 4))
        parts.append(tube_path("tail2", [(.53 * L, -.03, .38 * H - .04), (.53 * L + .04, -.08, .09), (.53 * L + .13, -.12, .012)], .011, ROPE, 4))
    else:
        xr = .5 * L
        ring = [(xr, math.cos(a) * .162, .17 + math.sin(a) * .146) for a in [i * 2 * math.pi / 10 for i in range(11)]]
        parts.append(tube_path("loop", ring, .01, ROPE, 4))
        parts.append(tube_path("tail", [ring[7], (xr + .03, .17, .06), (xr + .1, .26, .012), (xr + .22, .3, .012)], .01, ROPE, 4))
    ob = C.join_all("duffel", parts)
    ob.data.transform(Matrix.Translation((-.08, 0, 0)))                                         # the bag's middle (neck included) on the origin
    return ob


# ---------------------------------------------------------------- 8: rifle rack
def rifle_rack():
    """Wooden rifle rack 1.3 wide, 0.36 deep and 1.1 tall: two upright end boards (vertical front edge, sloping back), a floor tray
    at the bottom whose front board is notched with six butt slots, a comb rail near the top with six barrel notches, a sagging
    chain across the front at three quarters height. Slots only, no rifles."""
    W, H = 1.3, 1.1
    hw = W / 2
    parts = []
    for sx in (-1, 1):
        x0, x1 = sx * (hw - .04), sx * hw
        ring = lambda x: [Vector((x, -.18, 0)), Vector((x, .18, 0)), Vector((x, .18, H)), Vector((x, .06, H))]
        bm = bmesh.new()
        skin(bm, [ring(x0), ring(x1)])
        parts.append(obj("upright", bm, RACK))
    iw = hw - .04
    parts.append(B(-iw, iw, -.12, .16, .08, .1, C.WOOD_D))                                      # the tray floor
    parts.append(B(-iw, iw, -.12, -.1, .1, .2, RACK))                                           # the tray back board
    parts.append(B(-iw, iw, .14, .16, .1, .14, RACK))                                           # the front board below the slots
    n, pw = 6, .06
    pitch = (2 * iw - pw) / n
    for i in range(n + 1):
        x = -iw + pw / 2 + i * pitch
        parts.append(B(x - pw / 2, x + pw / 2, .14, .16, .14, .26, RACK))                       # the posts between the butt slots
        parts.append(B(x - pw / 2, x + pw / 2, .02, .16, .875, .94, RACK))                      # the teeth of the neck rail
    parts.append(B(-iw, iw, .02, .16, .85, .875, RACK))                                         # the rail base
    parts.append(B(-iw, iw, .02, .05, .875, .94, RACK))                                         # the rail back board
    ch = [(-iw + .01 + (2 * iw - .02) * i / 12, .19, .8 - .06 * (1 - ((i - 6) / 6) ** 2)) for i in range(13)]
    parts.append(tube_path("chain", ch, .009, C.STEEL, 4))
    return C.join_all("rifle_rack", parts)


MODELS = {
    "locker_single": lambda: locker(1),
    "locker_single_open": lambda: locker(1, (0,), pad=False),
    "locker_double": lambda: locker(2),
    "locker_double_open": lambda: locker(2, (0,)),
    "chest_wood": lambda: chest(False),
    "chest_wood_open": lambda: chest(True),
    "case_hard": lambda: case(False),
    "case_hard_open": lambda: case(True),
    "duffel_bag": lambda: duffel(False),
    "duffel_bag_open": lambda: duffel(True),
    "rifle_rack": rifle_rack,
}

# skin per palette cell used in the prop (a skin replaces the cell's own colour)
_LOCK = {PAINT: "tex_is_locker", PAINT_IN: "tex_is_locker_in"}
_CHEST = {CHEST: "tex_is_chest", CHEST_D: "tex_is_chest_d", RAW: "tex_is_wood_raw"}
SKIN_OF = {
    "locker_single": _LOCK, "locker_single_open": _LOCK, "locker_double": _LOCK, "locker_double_open": _LOCK,
    "chest_wood": _CHEST, "chest_wood_open": _CHEST,
    "case_hard": {CASE: "tex_is_case"}, "case_hard_open": {CASE: "tex_is_case"},
    "duffel_bag": {CANVAS: "tex_is_canvas", CANVAS_D: "tex_is_canvas"}, "duffel_bag_open": {CANVAS: "tex_is_canvas", CANVAS_D: "tex_is_canvas"},
    "rifle_rack": {RACK: "tex_is_wood_old", C.WOOD_D: "tex_is_wood_old"},
}
