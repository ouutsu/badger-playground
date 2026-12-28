#!/usr/bin/env python3
"""An independent second opinion on the Badger test image.

Written only from SCENE.md and badger-softrender's PIPELINE.md, in whole numbers,
with no tiles, boxes or other shortcuts: every triangle is tested at every pixel.

    cube.py --ppm TICK          the picture, as PPM, on standard output
    cube.py --sha256 TICK...    the SHA-256 of each PPM, split every 6 characters
    cube.py --stats TICK        what was drawn
"""
import hashlib
import sys

ONE = 65_536
NEAR = 4_096
FAR = 16 * ONE
FOCAL = 111_411
TURN = 65_536
WIDTH, HEIGHT = 640, 360
DEPTH_MAX = 16_777_215
DEPTH_CLEAR = DEPTH_MAX + 1
BACKGROUND = (24, 26, 32, 255)
FACES = (  # corners, colour
    ((0, 1, 3, 2), (230, 80, 70, 255)),
    ((4, 6, 7, 5), (70, 160, 230, 255)),
    ((0, 4, 5, 1), (240, 180, 60, 255)),
    ((2, 3, 7, 6), (90, 200, 120, 255)),
    ((0, 2, 6, 4), (170, 110, 220, 255)),
    ((1, 5, 7, 3), (245, 240, 230, 255)),
)

# In Python `//` rounds toward minus infinity: it is the texts' floor(a / b).

# ---- Sine and cosine: power series on integers scaled by 2^256 ----

BITS = 256
UNIT = 1 << BITS
# Each series below makes fewer than 2^12 roundings of under one step each, and none
# is magnified by more than 2^20 later, so a result is far closer than this to the truth.
ERROR = 1 << 64


def _arctan_inverse(n):
    """arctan(1 / n), scaled by UNIT."""
    total, power, k = 0, UNIT // n, 0
    while power:
        total += (-1) ** k * (power // (2 * k + 1))
        power //= n * n
        k += 1
    return total


PI = 4 * (4 * _arctan_inverse(5) - _arctan_inverse(239))  # Machin's formula


def _series(x, term, k):
    """term - term x^2/((k+1)(k+2)) + ...: cosine from (UNIT, 0), sine from (x, 1)."""
    total = 0
    square = x * x >> BITS
    while term:
        total += term
        term = -(term * square >> BITS) // ((k + 1) * (k + 2))
        if abs(term) <= 1:  # floor would keep -1 alive for ever
            break
        k += 2
    return total


def _nearest(value):
    """value / UNIT in steps of 1/65536, rounded to nearest; refuses an unsafe tie."""
    scaled = value * ONE
    result = (scaled + UNIT // 2) // UNIT
    to_tie = UNIT // 2 - abs(scaled - result * UNIT)
    if to_tie <= ERROR * ONE:
        raise ArithmeticError("angle too close to a tie to round safely")
    return result


def sin_cos(angle):
    x = 2 * PI * (angle % TURN) // TURN
    return _nearest(_series(x, x, 1)), _nearest(_series(x, UNIT, 0))


# ---- Scene ----


def mat_vec(m, v):
    return tuple(sum(row[i] * v[i] for i in range(4)) // ONE for row in m)


def mat_mul(m, n):
    columns = [mat_vec(m, column) for column in zip(*n)]
    return tuple(zip(*columns))


def pose(tick):
    if not 0 <= tick < 1 << 32:
        raise ValueError("the tick is a u32")
    return (tick * 12_000 // 60) % TURN, (tick * 7_200 // 60 + 5_000) % TURN


def scene_matrix(yaw, pitch, width=WIDTH, height=HEIGHT):
    sy, cy = sin_cos(yaw)
    sp, cp = sin_cos(pitch)
    ry = ((cy, 0, sy, 0), (0, ONE, 0, 0), (-sy, 0, cy, 0), (0, 0, 0, ONE))
    rx = ((ONE, 0, 0, 0), (0, cp, -sp, 0), (0, sp, cp, 0), (0, 0, 0, ONE))
    view = ((ONE, 0, 0, 0), (0, ONE, 0, 0), (0, 0, ONE, -5 * ONE), (0, 0, 0, ONE))
    fx = FOCAL * height // width
    a = FAR * ONE // (FAR - NEAR)
    b = NEAR * a // ONE
    proj = ((fx, 0, 0, 0), (0, FOCAL, 0, 0), (0, 0, -a, -b), (0, 0, -ONE, 0))
    return mat_mul(proj, mat_mul(view, mat_mul(rx, ry)))


def corner(number):
    return tuple(ONE if number & bit else -ONE for bit in (4, 2, 1)) + (ONE,)


# ---- Pipeline, by step number ----

PLANES = (  # step 2, in order
    lambda x, y, z, w: w - NEAR,
    lambda x, y, z, w: w - z,
    lambda x, y, z, w: 3 * w - x,
    lambda x, y, z, w: 3 * w + x,
    lambda x, y, z, w: 3 * w - y,
    lambda x, y, z, w: 3 * w + y,
)


def cut(a, da, b, db, plane):
    """The point where the edge from a (inside) to b (outside) meets the plane."""
    point = [s + (t - s) * da // (da - db) for s, t in zip(a, b)]
    if plane == 1:
        point[3] = NEAR
    return tuple(point)


def clip(polygon):
    for plane, distance in enumerate(PLANES, 1):
        d = [distance(*p) for p in polygon]
        n = len(polygon)
        if min(d) >= 0:
            continue
        if max(d) < 0:
            return []
        # The run of outside points around the farthest-out one, first .. last (cyclic).
        first = last = d.index(min(d))
        while d[(first - 1) % n] < 0:
            first = (first - 1) % n
        while d[(last + 1) % n] < 0:
            last = (last + 1) % n
        after, before = (last + 1) % n, (first - 1) % n
        kept = [polygon[(after + i) % n] for i in range((before - after) % n + 1)]
        polygon = [
            cut(polygon[after], d[after], polygon[last], d[last], plane),
            *kept,
            cut(polygon[before], d[before], polygon[first], d[first], plane),
        ]
    return polygon


def limit(value, low, high):
    return max(low, min(high, value))


def to_screen(point, width, height):
    x, y, z, w = point
    return (
        limit(8 * width + x * 8 * width // w, -65_536, 131_072),
        limit(8 * height - y * 8 * height // w, -65_536, 131_072),
        limit(z * DEPTH_MAX // w, 0, DEPTH_MAX),
    )


def edge(p, q):
    """E(p, q) as (a, b, c, owns_zero): its value at (px, py) is a*px + b*py + c."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    return -dy, dx, dy * p[0] - dx * p[1], dy < 0 or (dy == 0 and dx > 0)


class Target:
    def __init__(self, width, height, colour=BACKGROUND):
        self.width, self.height = width, height
        self.depth = [DEPTH_CLEAR] * (width * height)
        self.colour = [colour] * (width * height)

    def triangle(self, vertices, colour, skip_back=True):
        """Draws one clip-space triangle: a list of the covered pixels of each piece drawn."""
        points = [to_screen(p, self.width, self.height) for p in clip(list(vertices))]
        pieces = []
        for i in range(1, len(points) - 1):
            v0, v1, v2 = points[0], points[i], points[i + 1]
            area = (v1[0] - v0[0]) * (v2[1] - v0[1]) - (v1[1] - v0[1]) * (v2[0] - v0[0])
            if area == 0 or (area > 0 and skip_back):
                continue
            if area < 0:
                v1, v2, area = v2, v1, -area
            pieces.append(self._fill(v0, v1, v2, area, colour))
        return pieces

    def _fill(self, v0, v1, v2, area, colour):  # step 5
        a0, b0, c0, owns0 = edge(v1, v2)
        a1, b1, c1, owns1 = edge(v2, v0)
        a2, b2, c2, owns2 = edge(v0, v1)
        covered = []
        for y in range(self.height):
            py = 16 * y + 8
            r0, r1, r2 = b0 * py + c0, b1 * py + c1, b2 * py + c2
            for x in range(self.width):
                px = 16 * x + 8
                e0 = a0 * px + r0
                if e0 < 0 or (e0 == 0 and not owns0):
                    continue
                e1 = a1 * px + r1
                if e1 < 0 or (e1 == 0 and not owns1):
                    continue
                e2 = a2 * px + r2
                if e2 < 0 or (e2 == 0 and not owns2):
                    continue
                at = y * self.width + x
                covered.append(at)
                depth = (e0 * v0[2] + e1 * v1[2] + e2 * v2[2]) // area
                if depth < self.depth[at]:
                    self.depth[at] = depth
                    self.colour[at] = colour
        return covered

    def ppm(self):
        header = f"P6\n{self.width} {self.height}\n255\n".encode()
        return header + b"".join(bytes(c[:3]) for c in self.colour)


def draw_cube(yaw, pitch):
    """The finished target, and for each face the covered pixels of each piece drawn."""
    target = Target(WIDTH, HEIGHT)
    mvp = scene_matrix(yaw, pitch)
    points = [mat_vec(mvp, corner(i)) for i in range(8)]
    faces = []
    for (a, b, c, d), colour in FACES:
        pieces = []
        for triangle in ((a, b, c), (a, c, d)):
            pieces += target.triangle([points[i] for i in triangle], colour)
        faces.append(pieces)
    return target, faces


def split_hash(data):
    digest = hashlib.sha256(data).hexdigest()
    return "-".join(digest[i : i + 6] for i in range(0, len(digest), 6))


def stats(tick):
    target, faces = draw_cube(*pose(tick))
    covered = [d for d in target.depth if d < DEPTH_CLEAR]
    twice = sum(sum(map(len, f)) - len(set().union(*f)) for f in faces)
    print(f"tick {tick:_}")
    print(f"triangles drawn {sum(map(len, faces))}")
    print(f"pixels covered {len(covered):_}")
    print(f"pixels drawn twice within one face {twice:_}")
    if covered:
        print(f"depth range {min(covered):_} .. {max(covered):_}")


def main(arguments):
    try:
        mode, ticks = arguments[0], [int(a) for a in arguments[1:]]
        for tick in ticks:
            pose(tick)
        if not ticks or mode not in ("--ppm", "--sha256", "--stats"):
            raise ValueError
        if mode != "--sha256" and len(ticks) != 1:
            raise ValueError
    except (IndexError, ValueError):
        sys.exit(__doc__)
    if mode == "--stats":
        stats(ticks[0])
    for tick in ticks if mode != "--stats" else ():
        ppm = draw_cube(*pose(tick))[0].ppm()
        if mode == "--ppm":
            sys.stdout.buffer.write(ppm)
        else:
            print(f"tick {tick:_}  {split_hash(ppm)}")


if __name__ == "__main__":
    main(sys.argv[1:])
