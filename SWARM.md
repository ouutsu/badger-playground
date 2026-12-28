# The swarm, exactly

100,000 coloured dots fly around in a box and bounce off its walls. Eight fountains circle through it and throw out new dots,
while old ones vanish. A separate program can redo every number here: whole numbers only, and the tick is the only input.
[`reference/swarm.py`](reference/swarm.py) does so.

Raw integers are in steps of 1/65536 (`Fx`), and `ONE` = 65,536. `floor(a / b)` rounds down. `clamp` gives the nearest number that an
i32 holds. There are 60 ticks a second. A slot is an entity's index. Rows and lists are in rising slot order.

## Numbers used

| Name | Value | Means |
|---|---|---|
| `SLOTS` | 100,500 | Slots. In 500 of them there is no entity, so 100,000 are alive after every tick |
| `LEAVE`, `JOIN` | 500 each | Entities that vanish, and new ones, in each tick: 1% changes |
| `FLASH`, `FLASH_TICKS` | 250, 40 | Entities that start to flash in each tick, and for how long |
| `MARK` | 100 | Slots whose mark is flipped in each tick |
| `BOX` | 524,288 raw (8 units) | Each coordinate stays from `-BOX` to `BOX` |
| `DT` | 1,092 raw | One tick: 1/60 second, rounded down |
| `SEED` | 0x6261_6467_6572 | "badger" in ASCII |

**Random numbers.** `D(tick, use, n) = draw(SEED, 8 * tick + use, n)`, a 64-bit number, with `draw` from badger-math (SplitMix64):

```
draw(seed, stream, n) = mix(seed + mix(stream) + (n + 1) * 0x9e37_79b9_7f4a_7c15)      every sum and product modulo 2^64
mix(z):  z = (z ^ (z >> 30)) * 0xbf58_476d_1ce4_e5b9;  z = (z ^ (z >> 27)) * 0x94d0_49bb_1331_11eb;  z ^ (z >> 31)
below(r, n) = floor(r * n / 2^64)
```

## What an entity has

| Number | Component | Shape | Holds |
|---|---|---|---|
| 0 | `PLACE` | Vec3 | x to the right, y up, z towards you |
| 1 | `SPEED` | Vec3 | Units per second |
| 2 | `COLOUR` | U32 | `r + 2^8 g + 2^16 b + 2^24 * 255` |
| 3 | `FLASHING` | U32 | The tick at which the flash ends. Only entities that flash have it |

Tag 0, `MARKED`, makes a dot bigger. Slot or new dot number `k` belongs to group `k mod 8`:

| Group | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| r, g, b | 230, 80, 70 | 240, 180, 60 | 245, 240, 230 | 90, 200, 120 | 70, 200, 200 | 70, 160, 230 | 170, 110, 220 | 235, 120, 180 |

**A new speed.** `speed(tick, k)`: for axis a = 0, 1, 2, cut `D(tick, 1, 3k + a)` into four 16-bit parts. The speed is their sum less 131,070.
So it is at most 2 units a second, and slow is more common than fast: a cloud of dots is round.

## The start: tick 0

1. Spawn an entity in each slot k from 0 to `SLOTS - 1`. For axis a, its place is `floor(D(0, 0, 3k + a) / 2^44) - BOX`.
   Its speed is `speed(0, k)`, and its colour is that of group `k mod 8`.
2. In a second commit, despawn the slots `201 j + 200` for j = 0 to 499.

## One tick

`tick` is the number of the new tick: the first one is 1. The systems run in this order. All of them see the world as it was before
the tick, but for the places and speeds, which only the first one uses. What the others ask for happens at the end, in the same order.

1. **Fly.** For each coordinate p with its speed v:
   `p = clamp(p + clamp(floor(v * DT / 65536)))`, and then the walls:

   | If | New p | New v |
   |---|---|---|
   | `p > BOX` | `2 BOX - p`, but not below `-BOX` | `-abs(v)` |
   | `p < -BOX` | `-2 BOX - p`, but not above `BOX` | `abs(v)`, clamped |
   | else | p | v |
2. **Leave.** For k = 0 to 499, take slot `201 k + below(D(tick, 2, k), 201)`. If no entity is in it, take the next slot, or `201 k` after
   `201 k + 200`. Despawn that entity. One slot in each run of 201 is empty, always, so exactly 500 entities go.
3. **Join.** For k = 0 to 499, spawn an entity at fountain `k mod 8`, with `speed(tick, k)` and the colour of group `k mod 8`.
   New entities get the slots that were empty before this tick, lowest first. Fountain g is at
   `6 sin(8,192 g + 109 tick)`, `6 sin(16,384 + 8,192 g + 150 tick)`, `6 sin(24,576 g + 70 tick)`. Angles are modulo 65,536, a full turn.
   `sin` is the nearest raw integer, so a place is a multiple of 6 raw.
4. **Fade.** Remove `FLASHING` from each entity whose `FLASHING` is `tick` or less.
5. **Flash.** For k = 0 to 249, take slot `402 k + below(D(tick, 3, k), 402)`. If an entity is in it, insert `FLASHING` = `tick + FLASH_TICKS`.
6. **Mark.** For k = 0 to 99, take slot `below(D(tick, 4, k), SLOTS)`. If an entity is in it, set its mark to the opposite of what it was
   before the tick. (So a slot that comes twice is flipped once.)

An entity that leaves is gone before steps 4 to 6 happen, so they do nothing to it. Its mark goes with it. A new one is not marked.

## The picture

640 x 360 RGBA, top row first. You look at the box from the front, and it fills the picture. Background 24, 26, 32, 255.
A dot at place (x, y, z) is the pixel

```
column = min(639, floor((x + BOX) * 640 / 2^20))        row = 359 - min(359, floor((y + BOX) * 360 / 2^20))
```

- **Colour.** r, g and b are the entity's own if z is 0 or more. Behind that, each is halved: `floor(c / 2)`.
  If the entity flashes, each is then `127 + floor(c / 2)`.
- **Size.** One pixel. A marked dot also covers the pixel to its right, the one below, and the one below that to the right, if they are in the picture.
- **Order.** First all entities that don't flash, in rising slot order, then all that do. A later dot covers an earlier one.

**PPM exit.** As for the cube ([`SCENE.md`](SCENE.md)): `P6\n640 360\n255\n`, then R, G, B of each pixel.
