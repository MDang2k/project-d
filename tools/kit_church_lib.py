"""Helpers for the ruined church kit piece (tools/build_kit_church.py).

Church is a Kit (tools/kit_customs_lib.py) whose plan coordinates ARE Blender world X / Y (identity mapping), so every
Kit method (box, cbox, wall, bar, tube, loft, leaf, ramp) takes world metres here. Added on top:
  prism(A, B, ...)      closed solid between two equal rings of 3D points (any convex or concave outline), own colours
                        for the two end caps, optional cap / floor-face removal, collision variant
  panel(...)            a wall run between two planes with POINTED-ARCH (or plain rectangular) openings stacked in any
                        number, flat or sloped top
  frame(...)            a stone surround for one opening (jambs + arch band), proud of the wall
  ring12(...)           a raised ring round a recess (clock face)
Arch outlines: _arch(w, h) gives the left spring point, the arc points, the apex and the mirror image (h >= w / 2).
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import kit_customs_lib as K  # noqa: E402
from kit_customs_lib import Kit, EPS, BLACK, cell_uv  # noqa: E402


def _arch(w, h, n=2):
    """Outline of a pointed arch opening, (dx, dz) from the centre of the springline, left spring to right spring.
    Two circular arcs whose centres lie on the springline; h = rise (h = 0.866 w is the equilateral arch)."""
    if h <= 0:
        return [(-w / 2, 0.0), (w / 2, 0.0)]
    c = (h * h - w * w / 4) / w
    r = c + w / 2
    end = math.atan2(h, -c)
    left = [(c + r * math.cos(math.pi + (end - math.pi) * i / n), r * math.sin(math.pi + (end - math.pi) * i / n))
            for i in range(n + 1)]
    return left + [(-x, z) for x, z in reversed(left[:-1])]


class Op:
    """One opening in a panel: centre a along the run, width w, bottom zb, spring zs, rise h (0 = flat top at zs)."""

    def __init__(self, a, w, zb, zs, h=0.0, n=2):
        self.a, self.w, self.zb, self.zs, self.h = a, w, zb, zs, h
        self.pts = [(a + dx, zs + dz) for dx, dz in _arch(w, h, n)]

    def top(self, x):
        p = self.pts
        for (x0, z0), (x1, z1) in zip(p, p[1:]):
            if x0 - 1e-9 <= x <= x1 + 1e-9 and x1 > x0:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return self.zs

    def apex(self):
        return self.zs + self.h

    def rect(self, share=0.45):
        """Rectangular stand-in for collision: top between the spring and the apex."""
        return (self.a - self.w / 2, self.a + self.w / 2, self.zb, self.zs + self.h * share)


class Church(Kit):
    def xy(self, p, q):
        return p, q

    def w(self, p, q, z):
        return Vector((p, q, z))

    # ---------------------------------------------------------------- generic solids
    def prism(self, A, B, color, tag=None, colors=None, capA=True, capB=True, floor=None, col=False, nosides=()):
        """Closed solid: rings A and B (3D points, same count) joined by quads, capped by A and B.
        colors = (colour of cap A, colour of cap B); sides use `color`. capA / capB False = no such face (hidden against
        something); floor = z whose downward side faces are dropped; nosides = indices of side faces to drop."""
        if not col and (tag or self.tag) in self.hidden:
            return
        bm = self.cm if col else self.bm
        n0 = len(bm.faces)
        va = [bm.verts.new(Vector(p)) for p in A]
        vb = [bm.verts.new(Vector(p)) for p in B]
        n = len(va)
        sides = [bm.faces.new((va[i], va[(i + 1) % n], vb[(i + 1) % n], vb[i])) for i in range(n)]
        ca, cb = bm.faces.new(va), bm.faces.new(vb)
        new = list(bm.faces)[n0:]
        bmesh.ops.recalc_face_normals(bm, faces=new)
        uvl = bm.loops.layers.uv["UVMap"]
        cA, cB = colors if colors else (color, color)
        for f in new:
            u, v = cell_uv(BLACK if col else cA if f is ca else cB if f is cb else color)
            for lp in f.loops:
                lp[uvl].uv = (u, v)
        kill = [f for i, f in enumerate(sides) if i in nosides]
        if not capA:
            kill.append(ca)
        if not capB:
            kill.append(cb)
        if floor is not None:
            kill += [f for f in sides if f.normal.z < -.9 and all(abs(v.co.z - floor) < EPS for v in f.verts)]
        big = [f for f in (ca, cb) if f not in kill and len(f.verts) > 4]
        if big:
            bmesh.ops.triangulate(bm, faces=big, quad_method="BEAUTY", ngon_method="BEAUTY")
        if kill:
            bmesh.ops.delete(bm, geom=[f for f in kill if f.is_valid], context="FACES")
        if col:
            self.ncol += 1

    def cprism(self, A, B):
        self.prism(A, B, BLACK, col=True)

    def flat(self, pts, color, outward, tag=None):
        """One flat polygon face (any point count, convex)."""
        if (tag or self.tag) in self.hidden:
            return
        f = self._quad(self.bm, [Vector(p) for p in pts], outward, color)
        if len(f.verts) > 4:
            bmesh.ops.triangulate(self.bm, faces=[f], quad_method="BEAUTY", ngon_method="BEAUTY")

    # ---------------------------------------------------------------- panels (walls with arched openings)
    def panel(self, fmap, bmap, a0, a1, zlo, top, ops, colors, tag=None, tbreaks=(), side_color=None):
        """A wall run between the front plane fmap(a, z) and the back plane bmap(a, z). top(a, plane) -> z of the wall
        top (plane 0 = front, 1 = back). ops: list of Op. colors = (front colour, back colour)."""
        side_color = side_color or colors[0]
        cuts = {a0, a1} | {t for t in tbreaks if a0 < t < a1}
        for o in ops:
            cuts |= {min(max(x, a0), a1) for x, _ in o.pts}
        cuts = sorted({round(c, 6) for c in cuts})
        for ya, yb in zip(cuts, cuts[1:]):
            if yb - ya < 1e-5:
                continue
            mid = (ya + yb) / 2
            act = sorted((o for o in ops if o.a - o.w / 2 < mid < o.a + o.w / 2), key=lambda o: o.zb)
            levels, bot = [], (zlo, zlo)
            for o in act:                                   # solid pieces between openings: bottom edge, top edge
                levels.append((bot, (o.zb, o.zb)))
                bot = (o.top(ya), o.top(yb))
            levels.append((bot, None))
            for lo, hi in levels:
                if hi is None:
                    hf = (top(ya, 0), top(yb, 0))
                    hb = (top(ya, 1), top(yb, 1))
                else:
                    hf = hb = hi
                if hf[0] - lo[0] < 1e-4 and hf[1] - lo[1] < 1e-4:
                    continue
                F = [fmap(ya, lo[0]), fmap(yb, lo[1]), fmap(yb, hf[1]), fmap(ya, hf[0])]
                Bp = [bmap(ya, lo[0]), bmap(yb, lo[1]), bmap(yb, hb[1]), bmap(ya, hb[0])]
                self.prism(F, Bp, side_color, tag, colors=colors, floor=zlo if lo == (zlo, zlo) else None)

    def frame(self, fmap, out, o, fw, depth, color, tag=None, sill=True):
        """Stone surround of opening o: a U of jambs + arch band, proud of the wall by depth along the unit vector out."""
        if (tag or self.tag) in self.hidden:
            return
        out = Vector(out)
        w2 = o.w + 2 * fw
        h2 = o.h * w2 / o.w if o.h > 0 else 0.0
        outer = [(o.a + dx, o.zs + dz) for dx, dz in _arch(w2, h2)]
        outline = [(o.a - w2 / 2, o.zb)] + outer + [(o.a + w2 / 2, o.zb), (o.a + o.w / 2, o.zb)] \
            + list(reversed(o.pts)) + [(o.a - o.w / 2, o.zb)]
        A = [fmap(a, z) + out * depth for a, z in outline]
        B = [fmap(a, z) for a, z in outline]
        self.prism(A, B, color, tag, capB=False)
        if sill:
            half = w2 / 2 + 0.05
            rect = [(o.a - half, o.zb - 0.16), (o.a + half, o.zb - 0.16), (o.a + half, o.zb), (o.a - half, o.zb)]
            self.prism([fmap(a, z) + out * (depth + 0.07) for a, z in rect], [fmap(a, z) for a, z in rect], color, tag,
                       capB=False)

    def ring12(self, c, out, r_out, r_in, depth, ring_color, dial_color, tag=None, n=12):
        """A raised ring (r_in..r_out, depth proud of the wall) with a dial disc at wall level: a clock-face recess.
        c = centre on the wall, out = unit outward normal (horizontal), the ring sits in the vertical plane."""
        if (tag or self.tag) in self.hidden:
            return
        c, out = Vector(c), Vector(out)
        side = out.cross(Vector((0, 0, 1))).normalized()
        up = Vector((0, 0, 1))
        ang = [2 * math.pi * (i + .5) / n for i in range(n)]
        pt = lambda r, d, i: c + side * math.cos(ang[i]) * r + up * math.sin(ang[i]) * r + out * d
        radial = lambda i: side * math.cos(ang[i]) + up * math.sin(ang[i])
        for i in range(n):
            j = (i + 1) % n
            mid = radial(i) + radial(j)
            self._quad(self.bm, [pt(r_out, depth, i), pt(r_out, depth, j), pt(r_in, depth, j), pt(r_in, depth, i)], out,
                       ring_color)
            self._quad(self.bm, [pt(r_out, 0, i), pt(r_out, 0, j), pt(r_out, depth, j), pt(r_out, depth, i)], mid,
                       ring_color)
            self._quad(self.bm, [pt(r_in, 0, i), pt(r_in, 0, j), pt(r_in, depth, j), pt(r_in, depth, i)], -mid, ring_color)
        self.flat([pt(r_in, 0.02, i) for i in range(n)], dial_color, out)

    def tri_panel(self, P0, P1, AP, cut, thick, top_color, under_color, tag=None, col_too=True):
        """A roof panel: the triangle (P0, P1, AP) cut short along the hips (cut = (f0, f1, fn): how far up the P0 hip, the
        P1 hip and the middle notch it still reaches; all 1 = whole triangle), thick m under it. Returns the polygon."""
        P0, P1, AP = Vector(P0), Vector(P1), Vector(AP)
        f0, f1, fn = cut
        mid = P0.lerp(P1, .5)
        if f0 >= .999 and f1 >= .999 and fn >= .999:
            poly = [P0, P1, AP]
        else:
            poly = [P0, P1, P1.lerp(AP, f1), mid.lerp(AP, fn), P0.lerp(AP, f0)]
        n = (P1 - P0).cross(AP - P0).normalized()
        if n.z < 0:
            n = -n
        A = [p for p in poly]
        B = [p - n * thick for p in poly]
        self.prism(A, B, under_color, tag, colors=(top_color, under_color))
        if col_too:
            self.cprism(A, B)
        return poly
