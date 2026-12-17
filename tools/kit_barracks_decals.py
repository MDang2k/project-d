"""Decal painters of the two barracks (extra atlas variants for kit_decals) and the pitched-roof placer."""
import math

import numpy as np
from mathutils import Vector

import kit_decals as DC

BOARD_PX = 40                          # one siding board (0.25 m) in the peel / rot variants


def peel_boards(c):
    """Paint flaked off lapped boards: separate splintery strips of bare wood along each board, the seams stay. 6 boards tall."""
    rng, W = c.rng, c.w
    seam = c.y % BOARD_PX >= BOARD_PX - 3
    grain = c.noise(70, 3)
    ends = (c.noise(30, 4) - .5) * 60 + (c.noise(8, 3) - .5) * 22
    lip = (c.noise(46, BOARD_PX) - .35) * 30                                # flakes often leave part of the board's height
    drift = rng.uniform(-.09, .09) * W
    for row, share in enumerate((.3, .7, 1.0, .55, .85, .25)):
        for _ in range(1 if share < .4 else 2):
            length = W * share * rng.uniform(.18, .48)
            x0 = min(W - length - 30, max(30, W / 2 + drift * (row - 2.5) - length / 2 + rng.uniform(-.27, .27) * W))
            m = (c.y >= row * BOARD_PX + 2 + np.clip(lip, 0, 22)) & (c.y < (row + 1) * BOARD_PX)
            m &= (c.x > x0 + ends) & (c.x < x0 + length + ends[::-1]) & (c.x > 3) & (c.x < W - 4)
            c.put(m, (140, 134, 114))
            c.put(m & (grain > .62), (158, 153, 134))
            c.put(m & (grain < .34), (112, 103, 84))
            c.put(m & seam, (70, 68, 56))


def rot_boards(c):
    """Rot along the foot of a timber wall: soaked board ends, longest on the bottom board, and one split hole. 3 boards tall."""
    rng, W, H = c.rng, c.w, c.h
    ends = (c.noise(30, 4) - .5) * 70 + (c.noise(8, 3) - .5) * 24
    grain = c.noise(60, 3)
    for row, share in ((2, .94), (1, .58), (0, .24)):                       # row 2 is the bottom board
        half = W * share / 2 - 12
        cx = W / 2 + rng.uniform(-.5, .5) * (W - 2 * half - 60)
        m = (c.y >= row * BOARD_PX + (2 if row == 2 else 9) + (c.noise(40, 9) - .5) * 12) & (c.y < (row + 1) * BOARD_PX)
        m &= (np.abs(c.x - cx) + ends < half) & (c.x > 3) & (c.x < W - 4) & (c.y < H - 3)
        c.put(m, (94, 90, 70))
        c.put(m & (grain > .6), (112, 106, 84))
        c.put(m & (grain < .36), (72, 66, 50))
        c.put(m & (c.noise(12) > .76), (92, 106, 72))
        c.put(m & (c.y % BOARD_PX >= BOARD_PX - 4), (50, 48, 36))
    x0 = W * rng.uniform(.25, .6)
    jag = (c.noise(12, 3) - .5) * 40
    c.put((c.x > x0 + jag) & (c.x < x0 + W * .12 + jag) & (c.y > H - BOARD_PX + 8) & (c.y < H - 8), (36, 32, 24))


def roof_rust(base):
    """Rust spreading down a corrugated sheet: ridge-aligned runs (20 px = 0.125 m) from a crust near the top."""
    def draw(c):
        rng, W, H = c.rng, c.w, c.h
        colours = ((base[0], base[1], base[2]), (112, 70, 48), (160, 112, 76))
        crust = np.hypot((c.x - W / 2) / (W * .36), (c.y - H * .2) / (H * .13)) + (c.noise(44) - .5) * 1.1 + (c.noise(12) - .5) * .5
        c.put((crust < 1) & (c.x > 3) & (c.x < W - 4) & (c.y > 3), colours[0])
        for k in range(1, W // 20 - 1):
            near = 1 - abs(k * 20 + 10 - W / 2) / (W / 2)
            y0 = H * (.1 + .18 * rng.random())
            y1 = min(H - 6, y0 + H * (.35 + .65 * near) * rng.uniform(.45, .9))
            run = (np.abs(c.x - k * 20 - 10) < 4 + 5 * rng.random() + (c.noise(7, 20) - .5) * 9) & (c.y > y0) & (c.y < y1)
            c.put(run & (c.noise(5, 12) < 1.05 - .6 * np.clip((c.y - y0) / max(y1 - y0, 1), 0, 1)), colours[int(rng.integers(0, 3))])
        c.put(c.a & (c.noise(16) > .66), colours[1])
        c.put(c.a & (c.noise(10) > .74), colours[2])
    return draw


def sheet(colour):
    """A replaced roof sheet: straight edges, the same corrugation (24 px = 0.125 m), nail heads."""
    def draw(c):
        W, H = c.w, c.h
        wave = np.sin(2 * np.pi * c.x / 24)
        c.rgb[:] = np.array(colour, float) * (1 + .15 * wave)[..., None]
        c.a |= (c.x > 2) & (c.x < W - 3) & (c.y > 2 + (c.noise(30) - .5) * 4) & (c.y < H - 3)
        c.put(c.a & ((c.x < 8) | (c.y > H - 10)), [v * .6 for v in colour])
        for x in range(18, W, 48):
            for y in (14, H - 22):
                c.disc(x, y, 3.5, (60, 56, 52))
        c.put(c.a & (c.y > H - 40) & (c.noise(8, 30) > .68), (140, 96, 68))     # rust at the lap
    return draw


def slope(p, width, z_wall, tan):
    """place(name, x0, x1, d0, d1, side): a decal on the pitched roof. side +1 front / -1 rear, d = horizontal distance in
    from that wall line (negative on the eaves overhang), the surface is at z_wall + d * tan."""
    cos, sin = math.cos(math.atan(tan)), math.sin(math.atan(tan))

    def place(name, x0, x1, d0, d1, side, **kw):
        d = (d0 + d1) / 2
        n, v = Vector((0, side * sin, cos)), Vector((0, -side * cos, sin))
        c = Vector(((x0 + x1) / 2, width - d if side > 0 else d, z_wall + d * tan))
        p.add(c, n, v.cross(n), v, x1 - x0, (d1 - d0) / cos, name, **kw)
    return place


def turned(p, name, face, plane, a0, a1, z0, z1, **kw):
    """p.wall with the drawing turned a quarter (for vertical boards): its u runs up, its rows across the wall."""
    sign = 1 if face[0] == "+" else -1
    n = Vector((sign, 0, 0)) if face[1] == "x" else Vector((0, sign, 0))
    a, z = (a0 + a1) / 2, (z0 + z1) / 2
    c = Vector((plane, a, z)) if face[1] == "x" else Vector((a, plane, z))
    up = Vector((0, 0, 1))
    p.add(c, n, up, -up.cross(n), z1 - z0, a1 - a0, name, **kw)
