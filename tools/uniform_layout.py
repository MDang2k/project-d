"""Where each body part lies on the uniform picture, shared by build_smooth_body.py (texture coordinates) and
paint_uniform.py (the painting).

Every part is unrolled like a sleeve: across the picture is `s`, the distance round the part from the middle of its
front (positive toward the character's right), down the picture is `along`, the distance along the part's axis.
Both are metres, one texel is TEXEL metres, so features can be placed by measurement.
"""
from mathutils import Vector

from build_smooth_body import (ARM_DIRECTION, CENTRE_Y, FOREARM_LENGTH, HIP_X, SHOULDER, UPPER_ARM_LENGTH)

TEXEL = .011
SIZE = (256, 160)

FRONT = Vector((0, 1, 0))
DOWN = Vector((0, 0, -1))


class Part:
    """origin: where along = 0; axis: the direction along grows; half_across / half_deep: the box it unrolls as."""

    def __init__(self, column, row, origin, axis, half_across, half_deep, length):
        self.column, self.row = column, row
        self.origin, self.axis = Vector(origin), Vector(axis).normalized()
        across = Vector((1, 0, 0))
        self.across = (across - self.axis * across.dot(self.axis)).normalized()
        self.a, self.b, self.length = half_across, half_deep, length
        self.around = 4 * (half_across + half_deep)
        # the picture is half a front wider than the round, so a face crossing the back seam can run on
        self.width = int((self.around + half_across) / TEXEL) + 1
        self.height = int(length / TEXEL) + 1

    def unroll(self, point):
        rel = point - self.origin
        x, y = rel.dot(self.across) / self.a, rel.dot(FRONT) / self.b
        reach = max(abs(x), abs(y), 1e-6)
        x, y = x / reach, y / reach
        a, b = self.a, self.b
        if y >= abs(x) - 1e-6:
            s = x * a
        elif abs(x) >= abs(y):
            s = (a + (1 - y) * b) * (1 if x > 0 else -1)
        else:
            s = (a + 2 * b + (1 - abs(x)) * a) * (1 if x >= 0 else -1)
        return s, rel.dot(self.axis)

    def texel(self, s, along):
        """Pixel position (from the top left) of a point of the unrolled part."""
        column = (s + self.around / 2) / TEXEL
        row = min(max(along / TEXEL, .2), self.height - .2)
        return self.column + min(max(column, .2), self.width - .2), self.row + row

    def spot(self, column, row):
        """The reverse, for painting: s and along at the middle of a texel of this part."""
        s = (column + .5) * TEXEL - self.around / 2
        s = (s + self.around / 2) % self.around - self.around / 2
        return s, (row + .5) * TEXEL


def parts():
    arm = Vector((ARM_DIRECTION.x, 0, ARM_DIRECTION.z))
    wrist = SHOULDER + arm * (UPPER_ARM_LENGTH + FOREARM_LENGTH)
    lead = .06  # the arm starts a little above its shoulder joint, in the torso's armhole

    def left(v):
        return (-v.x, v.y, v.z)

    return {
        "Body_Torso": Part(0, 0, (0, CENTRE_Y, 1.47), DOWN, .22, .123, .75),
        "Body_Arm_L": Part(146, 0, left(SHOULDER - arm * lead), left(arm), .072, .078, .69),
        "Body_Hand_L": Part(209, 0, left(wrist), left(arm), .050, .065, .17),
        "Body_Leg_L": Part(0, 70, (-HIP_X, CENTRE_Y, .85), DOWN, .095, .105, .66),
        "Body_Leg_R": Part(82, 70, (HIP_X, CENTRE_Y, .85), DOWN, .095, .105, .66),
        "Body_Arm_R": Part(164, 70, SHOULDER - arm * lead, arm, .072, .078, .69),
        "Body_Boot_L": Part(0, 136, (-HIP_X, -.03, .20), DOWN, .082, .145, .20),
        "Body_Boot_R": Part(92, 136, (HIP_X, -.03, .20), DOWN, .082, .145, .20),
        "Body_Hand_R": Part(184, 136, wrist, arm, .050, .065, .17),
    }


def unwrap(obj, part):
    """Gives a body part its texture coordinates on the uniform picture."""
    mesh = obj.data
    layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        spots = [part.unroll(mesh.vertices[v].co) for v in polygon.vertices]
        if abs(polygon.normal.dot(part.axis)) > .85:
            # an end cap shows the one texel in front of it
            spots = [(0, sum(along for _, along in spots) / len(spots))] * len(spots)
        elif max(s for s, _ in spots) - min(s for s, _ in spots) > part.around / 2:
            spots = [(s + part.around if s < 0 else s, along) for s, along in spots]
        for loop, (s, along) in zip(polygon.loop_indices, spots):
            column, row = part.texel(s, along)
            layer.data[loop].uv = (column / SIZE[0], 1 - row / SIZE[1])
