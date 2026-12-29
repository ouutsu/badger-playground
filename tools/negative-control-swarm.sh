#!/bin/bash
# Guest: break the swarm in two ways. Each has to be caught, by the check that is there for it.
# Usage: tools/negative-control-swarm.sh   Exit 0 only if both are caught, and the unbroken program passes the same check.
#
#   1. a dot at the lower wall doesn't turn round -> the proof of `speed_after` is refused
#   2. `mark` looks at a place, which `fly` writes, and says so -> it builds, but the shuffled order isn't allowed
#      (if it didn't say so, its view would give it no places)
#
# Each copy gets its own crate names.
set -uo pipefail
. "$(dirname "$0")/build.sh"
lay_out_swarm "$repo" || exit 2

python3 -I - "$overlay" <<'P' || exit 2
import shutil, sys
from pathlib import Path

overlay = Path(sys.argv[1])
PEEK = """
/// Whether the first place of the second table, or else of the first one, is an even number.
fn peek(view: &View<'_>) -> bool {
    let mut even = false;
    for t in 0..2u32 {
        if let Some(Cells::Vec3(places)) = view.read(t, PLACE) {
            if places.len() > 0 {
                even = places[0][0].raw() & 1 == 0;
            }
        }
    }
    even
}

/// 100 marks are flipped."""
CONTROLS = {  # number: (file, text that must be there once, its replacement)...
    1: [("src/fly.rt", "if p <= -BOX { up } else { v }", "if p <= -BOX { v } else { v }")],
    2: [("src/systems.rt", "\n/// 100 marks are flipped.", PEEK),
        ("src/systems.rt", "!view.tags().test(MARKED, slot)", "view.tags().test(MARKED, slot) == peek(view)"),
        ("src/systems.rt", "const MARKS: Access = NOTHING;", "const MARKS: Access = Access { reads: 1, writes: 0 };")],
}
for number, edits in CONTROLS.items():
    for crate in ("badger_swarm", "badger_swarm_app"):
        copy = overlay / crate.replace("badger_swarm", f"badger_swarm_control{number}")
        shutil.copytree(overlay / crate, copy)
        if crate == "badger_swarm":
            for file, old, new in edits:
                text = (copy / file).read_text()
                if text.count(old) != 1:
                    sys.exit(f"CONTROL {number} FAIL: {file} has the text to change {text.count(old)} times, not once")
                (copy / file).write_text(text.replace(old, new))
        for path in copy.rglob("*"):
            if path.is_file():
                path.write_text(path.read_text().replace("badger_swarm", f"badger_swarm_control{number}"))
P

log=$overlay/log; failed=0
app() { echo "//badger_swarm$1_app:badger_swarm$1_app"; }

if build "$(app "")" "$(app _control2)" > "$log" 2>&1; then
  for it in "" _control2; do take_program "badger_swarm${it}_app" "$overlay/swarm$it" || exit 2; done
  if out=$("$overlay/swarm" --histories 2>&1); then echo "the unbroken program passes --histories"
  else echo "FAIL: the unbroken program doesn't pass either, so the control shows nothing"; echo "$out"; failed=1; fi
  # Only the shuffle may fail. A crash isn't what we expect.
  out=$("$overlay/swarm_control2" --histories 2>&1); code=$?
  if [ $code = 1 ] && [ "$(grep -c '^FAIL' <<< "$out")" = 1 ] && grep -q '^FAIL the six systems' <<< "$out" &&
    grep -q 'may not run in the order' <<< "$out" && [ "$(grep -c '^PASS' <<< "$out")" = 2 ]; then
    echo "CONTROL 2 PASS rejected: mark looks at a place: $(grep 'may not run in the order' <<< "$out" | sed 's/^ *//')"
  else echo "CONTROL 2 FAIL mark looks at a place: exit $code"; echo "$out"; failed=1; fi
else
  echo "FAIL: control 2 needs programs that build"; tail -40 "$log"; failed=1
fi

if build //badger_swarm_control1:badger_swarm_control1 > "$log" 2>&1; then
  echo "CONTROL 1 FAIL a dot at the lower wall doesn't turn round: it was accepted"; failed=1
else
  # That goal, and no other error.
  errors=$(grep -E '^error' "$log")
  if [ "$(grep -c . <<< "$errors")" = 1 ] && grep -qF '`fly-speed_after` has goals' <<< "$errors"; then
    echo "CONTROL 1 PASS rejected: a dot at the lower wall doesn't turn round: $errors"
  else echo "CONTROL 1 FAIL not the expected error"; tail -40 "$log"; failed=1; fi
fi
exit $failed
