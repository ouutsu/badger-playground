#!/bin/bash
# Guest: the swarm program against itself and against plain lists. Usage: tools/test-swarm.sh PROGRAM [TICKS]
# Three histories, shuffled systems and flipped bits; every number of every tick beside a version without an entity
# system; and ten runs, each a new process, that have to print the same hashes. TICKS is 1,000 if left out.
set -uo pipefail
program=${1:?usage: tools/test-swarm.sh PROGRAM [TICKS]}; ticks=${2:-1000}; bad=0
"$program" --histories || bad=1
"$program" --plain "$ticks" || bad=1
first=
for run in 1 2 3 4 5 6 7 8 9 10; do
  hashes=$("$program" --hashes "$ticks") || { echo "FAIL run $run: the program failed"; bad=1; break; }
  lines=$(wc -l <<< "$hashes" | tr -d ' '); different=$(cut -d' ' -f2 <<< "$hashes" | sort -u | wc -l | tr -d ' ')
  [ "$lines" = "$ticks" ] && [ "$different" = "$ticks" ] || { echo "FAIL run $run: $lines lines, $different hashes"; bad=1; break; }
  if [ -z "$first" ]; then first=$hashes; elif [ "$hashes" != "$first" ]; then echo "FAIL run $run: other hashes than run 1"; bad=1; break; fi
done
[ $bad = 0 ] && echo "PASS: 10 runs of $ticks ticks, one hash for each tick, the last $(tail -1 <<< "$first" | cut -d' ' -f2)"
exit $bad
