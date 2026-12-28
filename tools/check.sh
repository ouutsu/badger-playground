#!/bin/bash
# Guest: check the source rules, then compile `badger_cube` and check its proofs. Usage: tools/check.sh [--app]
# --app also builds the `cube` program.
set -uo pipefail
. "$(dirname "$0")/build.sh"
# No way around the proofs, and no floats, not even in a comment. The program does the input and output, so it is only
# held to the first half.
ways_around='unsafe|unproved|axioms|proved *= *False'
floats='\bf(32|64)\b|(^|[^A-Za-z0-9_.])[0-9][0-9_]*(\.[0-9]|[eE][-+]?[0-9])'
rule() { # PATTERN PATH...
  grep -rnE "$@"
  case $? in
    0) echo "FAIL: the source rules forbid the lines above"; exit 1 ;;
    1) ;;
    *) echo "FAIL: couldn't read the source"; exit 2 ;;
  esac
}
# The library may not touch a clock, a file, a socket or `std` either. The checker says so too; this only says it sooner.
rule "$ways_around|unconfined|\bstd::|dialect|$floats" "$repo/cube/src" "$repo/cube/BUILD.bazel"
rule "$ways_around" "$repo/app/src" "$repo/app/BUILD.bazel"
echo "source rules OK"
lay_out "$repo" || exit 2
targets=(//badger_cube:badger_cube); [ "${1:-}" = --app ] && targets+=(//badger_cube_app:badger_cube_app)
build "${targets[@]}" && echo "PASS: every proof of ${targets[*]} checks, with no open goal"
