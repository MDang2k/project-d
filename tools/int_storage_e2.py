"""Models of catalog sheet E2 (office storage): filing cabinet, steel cabinet, bookcase, floor safe, cash box, plan chest.
Metres, Z up, +Y front, body centred on x and y (the open states keep the closed body in place), lowest point z = 0."""
import math

import build_props_common as C
from build_props_road import solid, tube_path
from int_storage_lib import B, DARK, PAPER, PAPER_D, cup, foot, paint_in, ring_loft, rr_ring, shift, swing

STEEL_P, STEEL_IN = (1, 0), (1, 1)                    # painted grey steel and its darker inside
SAFE, SAFE_IN = C.METAL, C.METAL_D
OAK, OAK_L = C.TIMBER, C.TIMBER_L
BOX = C.GREEN
MANILA, BIND = (2, 0), (12, 1)


# ---------------------------------------------------------------- 1, 2: filing cabinet
def filing_cabinet(is_open):
    """Four-drawer filing cabinet 0.46 x 0.62 x 1.32: a grey steel body on a recessed plinth with an overhanging top, four drawer
    fronts each with a blank label holder and a pull bar. Open: the top two drawers pulled out 0.3 and 0.22 m as hollow trays
    with folders standing in them."""
    hw, hd, H = .23, .31, 1.32
    parts = [B(-hw + .01, hw - .01, -hd + .01, hd - .01, 0, .05, STEEL_P), B(-hw, hw, -hd, hd, .05, 1.30, STEEL_P),
             B(-hw - .006, hw + .006, -hd - .006, hd + .006, 1.30, H, STEEL_P)]
    pull_out = {0: .3, 1: .22} if is_open else {}
    for k in range(4):
        zb = 1.29 - (k + 1) * .305 + .0
        zt = zb + .295
        zc = (zb + zt) / 2
        p = pull_out.get(k, 0)
        if is_open and p:
            parts.append(B(-hw + .014, hw - .014, hd, hd + .002, zb + .002, zt - .002, DARK))   # the dark opening behind the drawer
        dp = [B(-hw + .014, hw - .014, hd, hd + .016, zb + .004, zt - .004, STEEL_P)]
        dp += [B(-.045, .045, hd + .016, hd + .022, zc + .045, zc + .09, C.STEEL_L), B(-.036, .036, hd + .022, hd + .025, zc + .052, zc + .082, PAPER)]
        dp.append(B(-.07, .07, hd + .016, hd + .036, zc - .085, zc - .065, C.STEEL_L))
        if p:
            xi = hw - .03
            y0, y1 = hd - .5, hd
            zl = zb + .02
            tray = [B(-xi, xi, y0, y1, zl, zl + .01, STEEL_IN), B(-xi, -xi + .008, y0, y1, zl, zt - .03, STEEL_IN),
                    B(xi - .008, xi, y0, y1, zl, zt - .03, STEEL_IN), B(-xi, xi, y0, y0 + .008, zl, zt - .03, STEEL_IN)]
            for i in range(6):                                                                  # folders standing across the drawer
                yy = y1 - .06 - i * .052
                tray.append(B(-xi + .02, xi - .02, yy, yy + .008, zl + .01, zt - .035 - (i % 3) * .018, MANILA))
            dp += tray
            parts += shift(dp, p)
        else:
            parts += dp
    return C.join_all("filing_cabinet", parts)


# ---------------------------------------------------------------- 3: steel cabinet
def steel_cabinet(is_open):
    """Tall double-door steel cabinet 0.93 x 0.40 x 1.85: a grey body on a recessed plinth, two doors meeting at the middle with a lock
    plate (keyhole, no text), three hinge knuckles per door on the outer edge. Open: a hollow body with four shelves, the doors
    swung out about 110 degrees."""
    hw, hd, H = .465, .20, 1.85
    parts = [B(-hw + .015, hw - .015, -hd + .015, hd - .015, 0, .06, STEEL_P)]
    z0, z1 = .06, H
    if not is_open:
        parts.append(B(-hw, hw, -hd, hd, z0, z1, STEEL_P))
    else:
        t, cav = .012, (0, 0, 1.0)
        shell = [B(-hw, -hw + t, -hd, hd, z0, z1, STEEL_P), B(hw - t, hw, -hd, hd, z0, z1, STEEL_P), B(-hw, hw, -hd, -hd + t, z0, z1, STEEL_P),
                 B(-hw, hw, -hd, hd, z0, z0 + t, STEEL_P), B(-hw, hw, -hd, hd, z1 - t, z1, STEEL_P),
                 B(-hw + t, -hw + .04, hd - .016, hd, z0, z1, STEEL_P), B(hw - .04, hw - t, hd - .016, hd, z0, z1, STEEL_P),
                 B(-hw, hw, hd - .016, hd, z1 - .04, z1, STEEL_P), B(-hw, hw, hd - .016, hd, z0, z0 + .04, STEEL_P)]
        parts += [paint_in(s, cav, STEEL_IN) for s in shell]
        for zs in (.5, .93, 1.36, 1.62):
            parts.append(B(-hw + t, hw - t, -hd + t, hd - .03, zs, zs + .014, STEEL_IN))
    for sx in (-1, 1):                                                                          # the two doors
        xa, xb = (-hw + .002, -.002) if sx < 0 else (.002, hw - .002)
        hx = sx * hw
        yo = hd + .022
        dp = [B(xa, xb, hd, yo, z0 + .004, z1 - .004, STEEL_P)]
        for xs in (xa + .035, xb - .035):                                                       # pressed panel edges
            dp.append(B(xs - .008, xs + .008, yo, yo + .006, z0 + .08, z1 - .08, STEEL_P))
        dp += [B(xa + .035, xb - .035, yo, yo + .006, z1 - .09, z1 - .076, STEEL_P), B(xa + .035, xb - .035, yo, yo + .006, z0 + .076, z0 + .09, STEEL_P)]
        for zh in (.3, 1.0, 1.65):
            dp.append(B(hx - .01, hx + .01, hd - .004, yo + .01, zh, zh + .08, C.STEEL))
        if is_open:
            for xs in (xa + .02, xb - .02):
                dp.append(B(xs - .012, xs + .012, hd - .016, hd, z0 + .02, z1 - .02, STEEL_IN))
        if is_open:
            parts.append(swing(dp, "door", (hx, hd + .01, 0), (0, 0, sx * -110)))
        else:
            parts += dp
    parts += [B(-.03, .03, hd + .022, hd + .032, .95, 1.1, C.STEEL_L), B(-.006, .006, hd + .032, hd + .036, 1.0, 1.05, DARK),
              B(.012, .052, hd + .022, hd + .03, .985, 1.015, C.STEEL)]                       # the lock plate, keyhole and bolt tongue
    return C.join_all("steel_cabinet", parts)


# ---------------------------------------------------------------- 4: bookcase
def bookcase():
    """Open wooden bookcase 0.95 x 0.32 x 1.85: oak sides, an overhanging top, a back board, a plinth and five shelves, with binders
    standing and leaning, books and loose paper stacks on four of them. One state only."""
    hw, hd, H = .475, .16, 1.85
    parts = [B(-hw, -hw + .022, -hd, hd, 0, H - .02, OAK), B(hw - .022, hw, -hd, hd, 0, H - .02, OAK), B(-hw - .01, hw + .01, -hd - .005, hd + .02, H - .02, H, OAK_L),
             B(-hw, hw, -hd, -hd + .01, .08, H - .02, C.TIMBER_D), B(-hw, hw, hd - .03, hd, 0, .09, OAK)]
    shelves = [.1, .47, .84, 1.21, 1.58]
    for z in shelves:
        parts.append(B(-hw + .022, hw - .022, -hd + .01, hd - .01, z, z + .022, OAK_L))
    top = lambda i: shelves[i] + .022
    y0, hb, d = -.12, .3, .27
    for k, c in enumerate((C.RED_D, C.STEEL_D, C.WHITE_D)):                                      # three standing binders on the second shelf
        x = -hw + .06 + k * .077
        parts += [B(x, x + .072, y0, y0 + d, top(1), top(1) + hb, c), B(x + .012, x + .06, y0 + d, y0 + d + .004, top(1) + .09, top(1) + .21, PAPER)]
    parts.append(solid("lean", (-hw + .06 + 3 * .077 + .05, y0 + d / 2, top(1) + hb / 2), (.07, d, hb), C.GREEN, rot=(0, 16, 0)))
    for k, c in enumerate((C.WHITE_D, C.RED_D)):                                                 # binders on the fourth shelf
        x = hw - .15 + k * .077
        parts += [B(x, x + .072, y0, y0 + d, top(3), top(3) + hb, c), B(x + .012, x + .06, y0 + d, y0 + d + .004, top(3) + .09, top(3) + .21, PAPER)]
    for k, h in enumerate((.26, .28, .24)):                                                     # books leaning on the third shelf
        parts.append(solid("book", (hw - .09 - k * .048, y0 + .12, top(2) + h / 2), (.04, .2, h), (C.OLIVE, C.RED_D, C.STEEL_D)[k], rot=(0, -14, 0)))
    for k in range(4):                                                                           # a stack of loose paper on the fourth shelf and the first
        parts.append(B(-.3 + k * .006, -.04 + k * .006, y0 + .02, y0 + .24, top(3) + k * .012, top(3) + (k + 1) * .012, PAPER))
    for k in range(5):
        parts.append(B(.05 - k * .004, .3 - k * .004, y0 + .03, y0 + .25, top(0) + k * .01, top(0) + (k + 1) * .01, PAPER if k % 2 else PAPER_D))
    parts.append(B(-.28, -.1, y0 + .04, y0 + .22, top(4), top(4) + .05, C.GREEN))
    return C.join_all("bookcase", parts)


# ---------------------------------------------------------------- 5, 6: floor safe
def safe(is_open):
    """Floor safe 0.52 x 0.50 x 0.72: a heavy chamfered dark steel body on four small feet, a door with two big hinge knuckles on the
    right, a combination dial (rings only, no figures) and a lever handle, a blank name plate. Open: thick walls with a shelf inside,
    the door swung out to the right about 100 degrees with its locking bolts showing on the inside."""
    hw, hd = .26, .25
    z0, z1 = .03, .72
    parts = [foot(sx * (hw - .05), sy * (hd - .05), 0, z0 + .01, .02, .04, SAFE) for sx in (-1, 1) for sy in (-1, 1)]
    if not is_open:
        parts.append(ring_loft("body", [rr_ring(hw - .012, hd - .012, z0, .03), rr_ring(hw, hd, z0 + .02, .03), rr_ring(hw, hd, z1 - .02, .03), rr_ring(hw - .012, hd - .012, z1, .03)], SAFE))
    else:
        t, cav = .05, (0, 0, .4)
        shell = [B(-hw, -hw + t, -hd, hd, z0, z1, SAFE), B(hw - t, hw, -hd, hd, z0, z1, SAFE), B(-hw, hw, -hd, -hd + t, z0, z1, SAFE),
                 B(-hw, hw, -hd, hd, z0, z0 + t, SAFE), B(-hw, hw, -hd, hd, z1 - t, z1, SAFE)]
        parts += [paint_in(s, cav, SAFE_IN) for s in shell]
        parts.append(B(-hw + t, hw - t, -hd + t, hd - .03, .36, .39, SAFE_IN))
    yo = hd + .045
    dp = [B(-hw + .035, hw - .035, hd - .02, yo, z0 + .05, z1 - .05, SAFE), B(-hw + .05, hw - .05, yo, yo + .006, z0 + .065, z1 - .065, SAFE)]
    for zh in (.15, .5):                                                                         # hinge knuckles on the right
        dp.append(B(hw - .022, hw + .026, hd - .02, hd + .05, zh, zh + .09, C.STEEL_D))
    dx, dz = .07, .38
    dp += [C.drum("ring", (dx, yo + .006, dz), (dx, yo + .02, dz), .05, C.STEEL_L, 10), C.drum("dial", (dx, yo + .02, dz), (dx, yo + .026, dz), .036, DARK, 10),
           C.drum("knob", (dx, yo + .026, dz), (dx, yo + .05, dz), .02, C.STEEL, 8)]
    dp.append(B(-.1, .1, yo + .006, yo + .01, .56, .6, C.STEEL_L))                                # a blank name plate
    dp += [B(-.13 - .012, -.13 + .012, yo + .006, yo + .04, .3, .46, C.STEEL_L), B(-.13 - .012, -.13 + .012, yo + .03, yo + .05, .43, .46, C.STEEL_L)]
    if is_open:
        for zb in (.2, .38, .56):                                                                # locking bolts along the free edge, on the inside
            dp.append(C.drum("bolt", (-hw + .035, hd - .02, zb), (-hw + .035 + .06, hd - .02, zb), .014, C.STEEL, 6))
        dp.append(B(-hw + .05, hw - .05, hd - .03, hd - .02, z0 + .08, z1 - .08, SAFE_IN))
        parts.append(swing(dp, "door", (hw - .01, hd + .02, 0), (0, 0, -100)))
    else:
        parts += dp
    return C.join_all("safe", parts)


# ---------------------------------------------------------------- 7: cash box
def cash_box(is_open):
    """Small cash box 0.30 x 0.22 x 0.13 in green steel: a rounded base and lid, a folding handle on top, a lock plate with a keyhole on
    the front and two hinges at the back. Open: the lid up about 105 degrees, a note tray with a coin tray and dividers inside."""
    hx, hy = .15, .11
    zs, zl, zt = .066, .07, .118
    base = [cup(hx, hy, 0, zs, .012, .006, .006, BOX)]
    lid = [cup(hx, hy, zt, zl, .012, .006, .006, BOX)]
    if not is_open:
        base.append(B(-hx + .004, hx - .004, -hy + .004, hy - .004, zs - .004, zl + .004, DARK))       # the seam seen through the gap
    lid += [B(-.056, -.044, -.02, .02, zt, zt + .014, C.STEEL), B(.044, .056, -.02, .02, zt, zt + .014, C.STEEL), B(-.056, .056, -.02, .02, zt + .014, zt + .026, C.STEEL)]
    lid += [B(-.03, .03, hy, hy + .004, zl, zl + .03, C.STEEL_L)]
    base += [B(-.03, .03, hy, hy + .008, zs - .036, zs, C.STEEL_L), B(-.006, .006, hy + .008, hy + .011, zs - .024, zs - .01, DARK)]
    lid += [B(x - .02, x + .02, -hy - .008, -hy, zl, zt - .01, C.STEEL_D) for x in (-.09, .09)]
    if is_open:
        base += [B(-hx + .006, hx - .006, -hy + .006, hy - .006, .006, .04, C.STEEL_D),
                 B(-hx + .014, -.02, -hy + .014, hy - .014, .04, .052, C.CANVAS), B(-.016, hx - .014, -hy + .014, hy - .014, .04, .052, C.CANVAS)]
        for x in (-.07, .06, .1):
            base.append(B(x - .003, x + .003, -hy + .014, hy - .014, .052, .06, C.CANVAS))
        parts = base + [swing(lid, "lid", (0, -hy, zs), (105, 0, 0))]
    else:
        parts = base + lid
    return C.join_all("cash_box", parts)


# ---------------------------------------------------------------- 8: plan chest
def plan_chest(is_open):
    """Flat plan chest 1.10 x 0.62 x 0.40 in oak: a plinth, an overhanging top and four shallow drawers, each with two brass pulls
    and a blank label frame. Open: the second drawer pulled out 0.3 m as a hollow tray holding three loose blank sheets."""
    hw, hd, H = .55, .31, .40
    parts = [B(-hw + .02, hw - .02, -hd + .02, hd - .02, 0, .035, C.TIMBER_D), B(-hw, hw, -hd, hd, .035, .385, OAK),
             B(-hw - .01, hw + .01, -hd - .01, hd + .015, .385, H, OAK_L)]
    pitch = (.385 - .035 - .01) / 4
    for k in range(4):
        zb = .385 - (k + 1) * pitch - .0
        zt = zb + pitch - .004
        zc = (zb + zt) / 2
        p = .3 if (is_open and k == 1) else 0
        dp = [B(-hw + .02, hw - .02, hd, hd + .016, zb + .004, zt, OAK_L), B(-.06, .06, hd + .016, hd + .02, zc - .02, zc + .02, C.BRASS_L),
              B(-.054, .054, hd + .02, hd + .022, zc - .014, zc + .014, PAPER)]
        for x in (-.38, .38):
            dp.append(B(x - .04, x + .04, hd + .016, hd + .034, zc - .008, zc + .008, C.BRASS_L))
        if p:
            parts.append(B(-hw + .02, hw - .02, hd, hd + .002, zb + .004, zt, DARK))
            xi = hw - .04
            zl = zb + .01
            dp += [B(-xi, xi, hd - .52, hd, zl, zl + .008, OAK), B(-xi, -xi + .008, hd - .52, hd, zl, zt - .01, OAK), B(xi - .008, xi, hd - .52, hd, zl, zt - .01, OAK),
                   B(-xi, xi, hd - .52, hd - .512, zl, zt - .01, OAK)]
            for i in range(3):
                dp.append(B(-.38 + i * .012, .34 + i * .012, hd - .5 + i * .015, hd - .08 + i * .01, zl + .008 + i * .004, zl + .012 + i * .004, PAPER if i % 2 == 0 else PAPER_D))
            parts += shift(dp, p)
        else:
            parts += dp
    return C.join_all("plan_chest", parts)


MODELS = {
    "filing_cabinet": lambda: filing_cabinet(False),
    "filing_cabinet_open": lambda: filing_cabinet(True),
    "cabinet_steel": lambda: steel_cabinet(False),
    "cabinet_steel_open": lambda: steel_cabinet(True),
    "bookcase": bookcase,
    "safe_floor": lambda: safe(False),
    "safe_floor_open": lambda: safe(True),
    "cash_box": lambda: cash_box(False),
    "cash_box_open": lambda: cash_box(True),
    "plan_chest": lambda: plan_chest(False),
    "plan_chest_open": lambda: plan_chest(True),
}

_FILE = {STEEL_P: "tex_is_steel", STEEL_IN: "tex_is_steel_in"}
_SAFE = {SAFE: "tex_is_safe", SAFE_IN: "tex_is_safe"}
_OAK = {OAK: "tex_is_oak", OAK_L: "tex_is_oak", C.TIMBER_D: "tex_is_oak"}
SKIN_OF = {
    "filing_cabinet": _FILE, "filing_cabinet_open": _FILE, "cabinet_steel": _FILE, "cabinet_steel_open": _FILE,
    "bookcase": _OAK, "safe_floor": _SAFE, "safe_floor_open": _SAFE,
    "cash_box": {BOX: "tex_is_cashbox"}, "cash_box_open": {BOX: "tex_is_cashbox"},
    "plan_chest": _OAK, "plan_chest_open": _OAK,
}
