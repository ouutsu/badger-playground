#!/usr/bin/env python3
"""Plays the window for `cube --listen`, or the swarm's: frames in order, a key press, and a window that closes and comes back.

Usage: test-listen.py PROGRAM [NAME]. NAME is what the program calls itself in its log, and `cube` if left out. Each frame has to be the picture of the tick that is due, which PROGRAM --ppm draws too.
The first window goes away with a frame on its way, the second with a goodbye. The program runs on through both.
"""
import secrets, socket, struct, subprocess, sys, time

HELLO, FRAME, INPUT, SHOWN, BYE = 1, 2, 3, 4, 5
WIDTH, HEIGHT = 640, 360
TICKS = 60
NAME = sys.argv[2] if len(sys.argv) > 2 else "cube"
KEY = 4


def fnv(data):
    h = 0xCBF2_9CE4_8422_2325
    for byte in data:
        h = (h ^ byte) * 0x100_0000_01B3 & 0xFFFF_FFFF_FFFF_FFFF
    return h


def message(kind, payload=b"", frame=0):
    return b"BDGR" + struct.pack("<HHIIHHQI", 1, kind, len(payload), frame, 0, 0, fnv(payload), 0) + payload


def picture(tick):
    file = subprocess.run([sys.argv[1], "--ppm", str(tick)], stdout=subprocess.PIPE, check=True).stdout
    return file[len(b"P6\n640 360\n255\n"):]


class Window:
    def __init__(self, port, code):
        for _ in range(100):
            try:
                self.socket = socket.create_connection(("127.0.0.1", port), timeout=10)
                break
            except ConnectionRefusedError:
                time.sleep(0.05)
        self.socket.sendall(message(HELLO, code))

    def exactly(self, count):
        data = bytearray()
        while len(data) < count:
            more = self.socket.recv(count - len(data))
            assert more, "the game closed the connection"
            data += more
        return bytes(data)

    def frame(self, tick, check):
        """Takes the next frame, which has to show this tick. Gives its number."""
        magic, version, kind, length, number, width, height, digest, reserved = struct.unpack("<4sHHIIHHQI", self.exactly(32))
        assert (magic, version, kind, width, height, reserved) == (b"BDGR", 1, FRAME, WIDTH, HEIGHT, 0), kind
        assert length == WIDTH * HEIGHT * 4, length
        pixels = self.exactly(length)
        if check:
            assert fnv(pixels) == digest, f"frame {number} has a wrong hash"
            rgb = bytearray(WIDTH * HEIGHT * 3)
            for part in range(3):
                rgb[part::3] = pixels[part::4]
            assert rgb == picture(tick), f"frame {number} isn't tick {tick}"
        return number

    def shown(self, number):
        self.socket.sendall(message(SHOWN, frame=number))


def main():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    code = secrets.token_bytes(16)
    game = subprocess.Popen([sys.argv[1], "--listen", str(port), "--ticks", str(TICKS)],
                            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    game.stdin.write(code.hex().encode() + b"\n")
    game.stdin.close()

    first = Window(port, code)
    for tick in range(20):
        number = first.frame(tick, check=tick in (0, 7, 19))
        assert number == tick
        first.shown(number)
        if tick == 10:  # the frame on screen is now 10
            first.socket.sendall(message(INPUT, struct.pack("<HHiII", 1, KEY, 1, 0, 0), 10))
    first.frame(20, check=False)  # not shown: the window goes away
    first.socket.close()

    second = Window(port, code)
    for tick in range(20, 40):
        number = second.frame(tick, check=tick in (20, 39))
        assert number == tick + 1, "a new window gets the next frame number"
        second.shown(number)
    second.frame(40, check=False)
    second.socket.sendall(message(BYE))
    second.socket.close()

    third = Window(port, code)
    for tick in range(40, TICKS):
        number = third.frame(tick, check=tick in (40, TICKS - 1))
        third.shown(number)
    assert third.exactly(32) == message(BYE), "the game didn't say goodbye"
    assert game.wait(timeout=10) == 0
    log = game.stderr.read().decode()
    print(log, end="")
    lines = log.splitlines()
    assert lines.count(f"{NAME}: input kind=1 code=4 value=1 frame=10 tick=11") == 1, "the key press isn't there exactly once"
    assert [it for it in lines if it.startswith(f"{NAME}: window opened")] == [f"{NAME}: window opened tick={n}" for n in (0, 20, 40)]
    assert [it for it in lines if it.startswith(f"{NAME}: window closed")] == [f"{NAME}: window closed tick={n}" for n in (20, 40)]
    print(f"PASS: {TICKS} ticks in order over 3 windows and 1 run of the program, and 1 key press with its frame number")


main()
