#!/usr/bin/env python3
"""Small cases worked out by hand. Run: python3 test_reference.py"""
import unittest

import cube
from cube import NEAR, ONE, Target

RED, BLUE, BLACK = (255, 0, 0, 255), (0, 0, 255, 255), (0, 0, 0, 255)
# On a 4 x 4 target these are the screen's corners: 0 or 64 sixteenths of a pixel.
TL, TR = (-ONE, ONE, 0, ONE), (ONE, ONE, 0, ONE)
BL, BR = (-ONE, -ONE, 0, ONE), (ONE, -ONE, 0, ONE)


def picture(target):
    names = {RED: "R", BLUE: "B", BLACK: "."}
    cells = "".join(names[c] for c in target.colour)
    return [cells[i : i + target.width] for i in range(0, len(cells), target.width)]


class SineCosine(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(cube.sin_cos(0), (0, ONE))
        self.assertEqual(cube.sin_cos(16_384), (ONE, 0))
        self.assertEqual(cube.sin_cos(32_768), (0, -ONE))
        self.assertEqual(cube.sin_cos(49_152), (-ONE, 0))
        self.assertEqual(cube.sin_cos(8_192), (46_341, 46_341))  # 46340.95
        self.assertEqual(cube.sin_cos(1), (6, ONE))  # 2 pi = 6.28

    def test_every_angle_is_safe_and_symmetric(self):
        # sin_cos raises if any angle is too close to a tie.
        table = [cube.sin_cos(a) for a in range(65_536)]
        for a, (s, c) in enumerate(table):
            self.assertEqual(table[-a % 65_536], (-s, c))
            self.assertEqual(table[(a + 16_384) % 65_536], (c, -s))
            self.assertLess(abs(s * s + c * c - ONE * ONE), 2 * ONE)


class Triangles(unittest.TestCase):
    def test_one_triangle(self):
        # The diagonal passes through 4 pixel centres; it is a right edge, so they stay out.
        target = Target(4, 4, BLACK)
        target.triangle((TL, BL, TR), RED)
        self.assertEqual(picture(target), ["RRR.", "RR..", "R...", "...."])

    def test_depth(self):
        # Z is 0 on the left and the maximum on the right; the first centre is 1/8 across.
        target = Target(4, 4, BLACK)
        target.triangle((TL, BL, (ONE, ONE, ONE, ONE)), RED)
        self.assertEqual(target.depth[0], 16_777_215 // 8)
        self.assertEqual(target.depth[1], 16_777_215 * 3 // 8)
        self.assertEqual(target.depth[3], 16_777_216)

    def test_back_face(self):
        target = Target(4, 4, BLACK)
        self.assertEqual(target.triangle((TL, TR, BL), RED), [])
        target.triangle((TL, TR, BL), RED, skip_back=False)
        self.assertEqual(picture(target), ["RRR.", "RR..", "R...", "...."])

    def test_shared_edge(self):
        target = Target(4, 4, BLACK)
        (first,) = target.triangle((TL, BL, TR), RED)
        (second,) = target.triangle((TR, BL, BR), BLUE)
        self.assertEqual(sorted(first + second), list(range(16)))  # no gap, no overlap
        self.assertEqual(picture(target), ["RRRB", "RRBB", "RBBB", "BBBB"])

    def test_nearest_wins_and_first_wins_a_tie(self):
        near = [(x, y, 0, w) for x, y, _, w in (TL, BL, TR)]
        far = [(x, y, ONE // 2, w) for x, y, _, w in (TL, BL, TR)]
        for order in ((near, far), (far, near)):
            target = Target(4, 4, BLACK)
            for t in order:
                target.triangle(t, RED if t is near else BLUE)
            self.assertEqual(target.colour[0], RED)
        target = Target(4, 4, BLACK)
        target.triangle(near, RED)
        target.triangle(near, BLUE)
        self.assertEqual(target.colour[0], RED)

    def test_crossing_the_near_plane(self):
        # From w = 1 to w = -1 the near plane, w = 1/16, is 15/32 of the way:
        # x is -1 + 15/32 = -17/32 or 1 - 15/32 = 17/32, y is -1 + 4 * 15/32 = 7/8.
        behind = (0, 3 * ONE, 0, -ONE)
        near_only = cube.PLANES
        cube.PLANES = near_only[:1]
        try:
            polygon = cube.clip([BL, BR, behind])
        finally:
            cube.PLANES = near_only
        self.assertEqual(
            polygon, [BL, BR, (34_816, 57_344, 0, NEAR), (-34_816, 57_344, 0, NEAR)]
        )
        # It starts as wide as the bottom of the screen and widens upward: all 16 pixels.
        target = Target(4, 4, BLACK)
        pieces = target.triangle((BL, BR, behind), RED)
        self.assertEqual(sorted(sum(pieces, [])), list(range(16)))

    def test_behind_the_camera(self):
        target = Target(4, 4, BLACK)
        behind = [(x, y, z, -w) for x, y, z, w in (TL, BL, TR)]
        self.assertEqual(target.triangle(behind, RED, skip_back=False), [])
        self.assertEqual(picture(target), ["...."] * 4)


class FaceOn(unittest.TestCase):
    def test_square(self):
        # The +Z face is 4 units away. fx = 62668, so 62668 * 5120 / 262144 = 1223.98:
        # X runs 5120 - 1224 = 3896 .. 5120 + 1223 = 6343. Y likewise: 1657 .. 4104.
        # 3896 is the centre of column 243 (left edge: in); 4104 that of row 256 (bottom: out).
        target, faces = cube.draw_cube(0, 0)
        self.assertEqual([len(f) for f in faces], [0, 0, 0, 0, 0, 2])
        inside = {i for i, d in enumerate(target.depth) if d < cube.DEPTH_CLEAR}
        expected = {y * 640 + x for y in range(104, 256) for x in range(243, 396)}
        self.assertEqual(inside, expected)
        self.assertEqual({target.colour[i] for i in inside}, {(245, 240, 230, 255)})
        self.assertEqual(sum(map(len, faces[5])), len(expected))
        self.assertEqual(len(target.ppm()), 691_215)


if __name__ == "__main__":
    unittest.main()
