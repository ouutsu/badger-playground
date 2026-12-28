# The test scene, exactly

One cube, a fixed camera, 640 x 360. The tick is the only input: no clock, no files, no state.
Raw integers are in steps of 1/65536 (`Fx`); angles in 65,536 steps per turn. `floor(a / b)` rounds down. `ONE` = 65,536.

**Rounding.** A matrix or vector product adds the four exact 64-bit products first, then rounds once: `floor(sum / 65536)`.
Matrices are row-major and act on column vectors. Right-handed, y up; the camera looks along -z. `sin` and `cos` are the nearest storable value, scaled by 65,536.

**Pose at a tick.** 60 ticks per second. `yaw = floor(tick * 12000 / 60) mod 65536`, `pitch = (floor(tick * 7200 / 60) + 5000) mod 65536`. The tick is a u32, and the products are exact (64 bits).

```
Ry = |  cos yaw  0  sin yaw  0 |     Rx = | 1     0           0      0 |
     |     0     1     0     0 |          | 0  cos pitch  -sin pitch 0 |
     | -sin yaw  0  cos yaw  0 |          | 0  sin pitch   cos pitch 0 |
     |     0     0     0     1 |          | 0     0           0      1 |
model = Rx * Ry        view = translation by (0, 0, -5 units)
```

**Projection.** Focal length `f` = 111,411 raw (1.7), near `n` = 4,096 raw (1/16), far `F` = 1,048,576 raw (16 units).
`fx = floor(f * 360 / 640)`, `a = floor(F * 65536 / (F - n))`, `b = floor(n * a / 65536)`.

```
proj = | fx  0   0   0 |        mvp = proj * (view * model), each product rounded as above
       |  0  f   0   0 |        clip vertex = mvp * (corner, ONE)
       |  0  0  -a  -b |
       |  0  0 -ONE  0 |
```

**Corners.** Number `4i + 2j + k` is `(X, Y, Z)` with X = -1 or 1 unit for i = 0 or 1, Y likewise for j, Z for k.

**Faces**, drawn in this order, corners counter-clockwise from outside. Each face `(A, B, C, D)` is the triangles `(A, B, C)` then `(A, C, D)`, back faces skipped.

| Face | Corners | Colour RGBA |
|---|---|---|
| -X | 0, 1, 3, 2 | 230, 80, 70, 255 |
| +X | 4, 6, 7, 5 | 70, 160, 230, 255 |
| -Y | 0, 4, 5, 1 | 240, 180, 60, 255 |
| +Y | 2, 3, 7, 6 | 90, 200, 120, 255 |
| -Z | 0, 2, 6, 4 | 170, 110, 220, 255 |
| +Z | 1, 5, 7, 3 | 245, 240, 230, 255 |

Background 24, 26, 32, 255. Pixels follow [PIPELINE.md](https://github.com/rctejon/badger-softrender/blob/main/PIPELINE.md) of badger-softrender.

**PPM exit.** `P6\n640 360\n255\n`, then R, G, B of each pixel, top row first (691,215 bytes in all).
