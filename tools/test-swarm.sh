#!/bin/bash
# Guest: the swarm program against itself and against plain lists. Usage: tools/test-swarm.sh PROGRAM [TICKS]
# Three histories, shuffled systems and flipped bits; every number of every tick beside a version without an entity
# system; and ten runs, each a new process, that have to print the same hashes. TICKS is 1,000 if left out.
set -uo pipefail
program=${1:?usage: tools/test-swarm.sh PROGRAM [TICKS]}; ticks=${2:-1000}; bad=0
"$program" --histories || bad=1
"$program" --plain "$ticks" || bad=1
"$(dirname "$0")/runs-swarm.sh" "$program" "$ticks" || bad=1
exit $bad
