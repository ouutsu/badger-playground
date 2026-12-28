#!/usr/bin/env python3
"""An independent second opinion on the swarm, written only from SWARM.md.

    swarm.py --ppm TICK         the picture, as PPM, on standard output
    swarm.py --stats TICK       what the swarm looks like at a tick
"""
import sys

from cube import sin_cos

SLOTS, LEAVE, JOIN, FLASH, FLASH_TICKS, MARK = 100_500, 500, 500, 250, 40, 100
BOX, DT, SEED = 524_288, 1_092, 0x6261_6467_6572
WIDTH, HEIGHT = 640, 360
BACKGROUND = (24, 26, 32)
GROUPS = ((230, 80, 70), (240, 180, 60), (245, 240, 230), (90, 200, 120),
          (70, 200, 200), (70, 160, 230), (170, 110, 220), (235, 120, 180))
ALL = (1 << 64) - 1
MOST, LEAST = (1 << 31) - 1, -(1 << 31)


def mix(z):
    z = (z ^ z >> 30) * 0xBF58_476D_1CE4_E5B9 & ALL
    z = (z ^ z >> 27) * 0x94D0_49BB_1331_11EB & ALL
    return z ^ z >> 31


def drawn(tick, use, n):
    return mix(SEED + mix(8 * tick + use) + (n + 1) * 0x9E37_79B9_7F4A_7C15 & ALL)


def below(r, n):
    return r * n >> 64


def clamp(n):
    return max(LEAST, min(MOST, n))


def speed(tick, k):
    parts = (drawn(tick, 1, 3 * k + a) for a in range(3))
    return [sum(it >> s & 0xFFFF for s in (0, 16, 32, 48)) - 131_070 for it in parts]


def fountain(tick, g):
    return [6 * sin_cos(it)[0] for it in (8_192 * g + 109 * tick, 16_384 + 8_192 * g + 150 * tick, 24_576 * g + 70 * tick)]


class Swarm:
    """Each list has one item per slot. An empty slot has the place None."""

    def __init__(self):
        self.tick = 0
        self.place = [[(drawn(0, 0, 3 * k + a) >> 44) - BOX for a in range(3)] for k in range(SLOTS)]
        self.speed = [speed(0, k) for k in range(SLOTS)]
        self.group = [k % 8 for k in range(SLOTS)]
        self.flashing = {}
        self.marked = set()
        for j in range(500):
            self.place[201 * j + 200] = None

    def fly(self):
        for place, speeds in zip(self.place, self.speed):
            if place is None:
                continue
            for a in range(3):
                v = speeds[a]
                p = clamp(place[a] + clamp(v * DT >> 16))
                if p > BOX:
                    p, speeds[a] = max(2 * BOX - p, -BOX), -abs(v)
                elif p < -BOX:
                    p, speeds[a] = min(-2 * BOX - p, BOX), clamp(abs(v))
                place[a] = p

    def step(self):
        self.tick += 1
        tick = self.tick
        alive = [it is not None for it in self.place]
        self.fly()

        leaving = []
        for k in range(LEAVE):
            offset = below(drawn(tick, 2, k), 201)
            while not alive[201 * k + offset]:
                offset = (offset + 1) % 201
            leaving.append(201 * k + offset)
        fading = [slot for slot, end in self.flashing.items() if end <= tick]
        marks = {}
        for k in range(MARK):
            slot = below(drawn(tick, 4, k), SLOTS)
            marks[slot] = slot not in self.marked

        for slot in leaving:
            self.place[slot] = None
            self.flashing.pop(slot, None)
            self.marked.discard(slot)
        free = [slot for slot in range(SLOTS) if not alive[slot]]
        assert len(free) == JOIN
        centre = [fountain(tick, g) for g in range(8)]
        for k, slot in enumerate(free):
            self.place[slot], self.speed[slot], self.group[slot] = list(centre[k % 8]), speed(tick, k), k % 8

        def there(slot):  # the entity that was here before the tick, and still is
            return alive[slot] and self.place[slot] is not None

        for slot in fading:
            self.flashing.pop(slot, None)
        for k in range(FLASH):
            slot = 402 * k + below(drawn(tick, 3, k), 402)
            if there(slot):
                self.flashing[slot] = tick + FLASH_TICKS
        for slot, on in marks.items():
            if there(slot):
                (self.marked.add if on else self.marked.discard)(slot)

    def picture(self):
        rows = [[BACKGROUND] * WIDTH for _ in range(HEIGHT)]
        slots = [slot for slot in range(SLOTS) if self.place[slot] is not None]
        for slot in [it for it in slots if it not in self.flashing] + [it for it in slots if it in self.flashing]:
            x, y, z = self.place[slot]
            column = min(WIDTH - 1, (x + BOX) * WIDTH >> 20)
            row = HEIGHT - 1 - min(HEIGHT - 1, (y + BOX) * HEIGHT >> 20)
            colour = GROUPS[self.group[slot]]
            if z < 0:
                colour = tuple(c // 2 for c in colour)
            if slot in self.flashing:
                colour = tuple(127 + c // 2 for c in colour)
            size = 2 if slot in self.marked else 1
            for r in range(row, min(HEIGHT, row + size)):
                for c in range(column, min(WIDTH, column + size)):
                    rows[r][c] = colour
        return bytes(channel for row in rows for pixel in row for channel in pixel)


def main():
    what, tick = sys.argv[1], int(sys.argv[2])
    swarm = Swarm()
    for _ in range(tick):
        swarm.step()
    if what == "--ppm":
        sys.stdout.buffer.write(b"P6\n640 360\n255\n" + swarm.picture())
    elif what == "--stats":
        alive = [it for it in swarm.place if it is not None]
        assert all(abs(p) <= BOX for place in alive for p in place)
        pixels = swarm.picture()
        lit = sum(pixels[i:i + 3] != bytes(BACKGROUND) for i in range(0, len(pixels), 3))
        print(f"tick {tick}: {len(alive)} alive, {len(swarm.flashing)} flash, {len(swarm.marked)} marked, "
              f"{100 * lit // (WIDTH * HEIGHT)}% of the pixels are lit")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
