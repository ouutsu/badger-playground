#!/bin/bash
# Guest: check the source rules, then compile `badger_swarm` and check its proofs. Usage: tools/check-swarm.sh [--app]
# --app also builds the `swarm` program.
set -uo pipefail
. "$(dirname "$0")/build.sh"
# No way around the proofs, and no floats, not even in a comment. The program does the input and output, so it is only
# held to the first half.
ways_around='unsafe|unproved|axioms|proved *= *False'
floats='\bf(32|64)\b|(^|[^A-Za-z0-9_.])[0-9][0-9_]*(\.[0-9]|[eE][-+]?[0-9])'
holes='(^|[^[:alnum:]_])axiom([^[:alnum:]_]|$)|Prim\.Axiom|\{!|(^|[^[:alnum:]_])\?'
rule() { # PATTERN PATH...
  grep -rnE "$@"
  case $? in
    0) echo "FAIL: the source rules forbid the lines above"; exit 1 ;;
    1) ;;
    *) echo "FAIL: couldn't read the source"; exit 2 ;;
  esac
}
rule "$ways_around|unconfined|\bstd::|dialect|$floats" "$repo/swarm/src" "$repo/swarm/BUILD.bazel"
rule "$holes" "$repo/swarm/specs" "$repo/swarm/proofs" "$repo/swarm_app/proofs"
rule "$ways_around|unconfined" "$repo/swarm_app/src" "$repo/swarm_app/BUILD.bazel"
echo "source rules OK"
lay_out_swarm "$repo" || exit 2
targets=(//badger_swarm:badger_swarm); [ "${1:-}" = --app ] && targets+=(//badger_swarm_app:badger_swarm_app)
build "${targets[@]}" && echo "PASS: every proof of ${targets[*]} checks, with no open goal"
