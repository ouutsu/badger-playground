# badger-playground

Demo game, benchmarks, and multiplayer test harness composing Badger Engine

## Role in Badger Engine

This is the proving ground: a demo game, benchmarks and a multiplayer test harness that compose the engine repositories.

Part of [Badger Engine](https://github.com/rctejon/badger), a pure-Rattle 3D game engine.

## Status

Early stage: one spinning cube, and a swarm of 100,000 dots, both 640 x 360 and drawn on the CPU. [`SCENE.md`](SCENE.md) defines every pixel of the cube.
Every proof of the cube checks, its three test pictures equal the reference's, and all three negative controls are caught.

| Path | What it is |
|---|---|
| `cube/` | `badger_cube`: `render(tick, target)` and the PPM format. Proved, total, with no IO |
| `app/` | The program: `--ppm TICK` writes one picture, `--listen PORT [--ticks N]` shows it in a [window](https://github.com/rctejon/badger-window) |
| `swarm/` | `badger_swarm`: 100,000 dots as [`SWARM.md`](SWARM.md) defines them, over [badger-ecs](https://github.com/rctejon/badger-ecs) and [badger-core](https://github.com/rctejon/badger-core). Proved, total, with no IO |
| `swarm_app/` | The program: `--bench`, `--hashes TICKS`, `--histories`, `--plain TICKS`, and `--ppm` and `--listen` as for the cube |
| `reference/` | The same picture from a separate Python program, as a second opinion |
| `golden/` | The hashes of ticks 0, 37 and 100 |
| `tools/` | The checks |

## What is proved, and what is tested

- **Proved**: `render` ends for every tick, with no panic and no overflow, and it can't read a clock, a file or a socket.
  The pose is the one in `SCENE.md`. A PPM file has its header and then 3 bytes for each pixel.
- **Tested**: the colours and the shape. The three pictures equal the reference's in every byte. The program's input and
  output are tested too, not proved.

## Checks (in the [Linux VM](https://github.com/rctejon/badger/tree/main/vm))

The other Badger repos are looked for next to this one, or where `BADGER_MATH`, `BADGER_SOFTRENDER`, `BADGER_WINDOW`, `BADGER_ECS`
and `BADGER_CORE` say.

Each one exits with 0 only if all of it passes.

```
tools/check.sh                   # the source rules, and every proof of badger_cube
tools/build-app.sh ~/cube        # builds the program
tools/runs.sh ~/cube             # 3 ticks, 10 runs each: one hash for each tick
tools/golden.sh ~/cube           # the golden hashes, and every byte against the reference
tools/test-listen.py ~/cube      # frames, a key press, and a window that closes and comes back
tools/negative-control.sh        # three broken copies have to be caught
```

And for the swarm:

```
tools/check-swarm.sh                     # the source rules, and every proof of badger_swarm
tools/build-swarm.sh ~/swarm             # builds the program
tools/golden-swarm.sh ~/swarm            # the golden hashes, and every byte against the reference
tools/test-swarm.sh ~/swarm              # three histories, shuffled systems, flipped bits, plain lists, and ten runs
tools/runs-swarm.sh ~/swarm              # only the ten runs, side by side
tools/test-listen.py ~/swarm swarm       # the window
tools/negative-control-swarm.sh          # two broken copies have to be caught
~/swarm --bench                          # times against their limits; only a real x86-64 machine counts
```

In a window, the tick goes up by one for each picture shown. The window may close and come back, and the cube goes on from
the next tick.
