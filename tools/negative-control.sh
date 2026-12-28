#!/bin/bash
# Guest: break the cube in three ways. Each has to be caught, by the check that is there for it.
# Usage: tools/negative-control.sh   Exit 0 only if all three are caught, and the unbroken program passes the same checks.
#
#   1. one colour changed by 1    -> the golden check fails
#   2. a clock read in `render`   -> the checker rejects the crate, for calling an unconfined function
#   3. the tick off by one        -> all three hashes differ
#
# Each copy gets its own crate names, so one build makes them all side by side.
set -uo pipefail
. "$(dirname "$0")/build.sh"
lay_out "$repo" || exit 2

python3 -I - "$overlay" <<'P' || exit 2
import shutil, sys
from pathlib import Path

overlay = Path(sys.argv[1])
CONTROLS = {  # number: (file, text that must be there once, its replacement)...
    1: [("src/scene.rt", "[90, 200, 120, 255]", "[91, 200, 120, 255]")],
    # `#[partial]` allows a call that may panic, as the clock's may. So what is left to reject is that it does IO.
    2: [("src/scene.rt", "pub fn render(tick: u32", "#[partial]\npub fn render(tick: u32"),
        ("src/scene.rt", "    t.clear(BACKGROUND);\n", "    let _ = std::time::Instant::now();\n    t.clear(BACKGROUND);\n"),
        ("BUILD.bazel", '"@rattle//library/alloc",', '"@rattle//library/alloc",\n        "@rattle//library/std",')],
    3: [("src/scene.rt", "pose(tick)", "pose(tick.wrapping_add(1))")],
}
for number, edits in CONTROLS.items():
    for crate in ("badger_cube", "badger_cube_app"):
        copy = overlay / crate.replace("badger_cube", f"badger_cube_control{number}")
        shutil.copytree(overlay / crate, copy)
        if crate == "badger_cube":
            for file, old, new in edits:
                text = (copy / file).read_text()
                if text.count(old) != 1:
                    sys.exit(f"CONTROL {number} FAIL: {file} has the text to change {text.count(old)} times, not once")
                (copy / file).write_text(text.replace(old, new))
        for path in copy.rglob("*"):
            if path.is_file():
                path.write_text(path.read_text().replace("badger_cube", f"badger_cube_control{number}"))
P

app() { echo "//badger_cube$1_app:badger_cube$1_app"; }
log=$overlay/log; failed=0
fail() { echo "CONTROL $1 FAIL $2"; failed=1; }

if build "$(app "")" "$(app _control1)" "$(app _control3)" > "$log" 2>&1; then
  for it in "" _control1 _control3; do take_program "badger_cube${it}_app" "$overlay/cube$it" || exit 2; done
  if out=$("$repo/tools/golden.sh" "$overlay/cube" --hashes-only 2>&1); then echo "the unbroken program passes the golden check"
  else echo "FAIL: the unbroken program doesn't pass either, so the controls show nothing"; echo "$out"; failed=1; fi

  # The program has to run, and give a wrong hash. A crash isn't what we expect.
  out=$("$repo/tools/golden.sh" "$overlay/cube_control1" --hashes-only 2>&1); code=$?
  wrong=$(grep -cE '^FAIL tick [0-9]+: hash ' <<< "$out")
  if [ $code != 0 ] && [ "$wrong" -ge 1 ] && ! grep -q 'program failed' <<< "$out"; then
    echo "CONTROL 1 PASS rejected: one colour changed by 1: the golden check fails at $wrong of 3 ticks"
  else fail 1 "one colour changed by 1: $out"; fi

  out=$("$repo/tools/golden.sh" "$overlay/cube_control3" --hashes-only 2>&1); code=$?
  wrong=$(grep -cE '^FAIL tick [0-9]+: hash ' <<< "$out")
  if [ $code != 0 ] && [ "$wrong" = 3 ]; then echo "CONTROL 3 PASS rejected: the tick off by one: the hash differs at 3 of 3 ticks"
  else fail 3 "the tick off by one: $out"; fi
else
  echo "FAIL: controls 1 and 3 need programs that build"; tail -40 "$log"; failed=1
fi

what="a clock read in render"
if build //badger_cube_control2:badger_cube_control2 > "$log" 2>&1; then fail 2 "$what: it was accepted"
else
  # That error, at that call, and no other.
  errors=$(grep -E '^error' "$log"); wanted='`std::time::instant::impl-Instant::now`, which may do any IO'
  if [ "$(grep -c . <<< "$errors")" = 1 ] && grep -qF "$wanted" <<< "$errors" && grep -qF 'mark the function `#[unconfined]`' "$log"; then
    echo "CONTROL 2 PASS rejected: $what: $errors"
  else fail 2 "$what: not the expected error"; tail -40 "$log"; fi
fi
exit $failed
