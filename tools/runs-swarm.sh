#!/bin/bash
# Guest: ten runs of the swarm side by side, each a process of its own, have to print one list of hashes, one hash for each
# tick. Usage: tools/runs-swarm.sh PROGRAM [TICKS]   TICKS is 1,000 if left out. Exit 0 only if all ten are equal.
set -uo pipefail
program=${1:?usage: tools/runs-swarm.sh PROGRAM [TICKS]}; ticks=${2:-1000}; bad=0
out=$(mktemp -d) || exit 1
trap 'rm -f "$out"/run-*.txt; rmdir "$out"' EXIT
runs=()
for run in 1 2 3 4 5 6 7 8 9 10; do "$program" --hashes "$ticks" > "$out/run-$run.txt" & runs+=($!); done
for run in 1 2 3 4 5 6 7 8 9 10; do
  wait "${runs[run-1]}" || { echo "FAIL run $run: the program failed"; bad=1; }
  lines=$(wc -l < "$out/run-$run.txt" | tr -d ' '); different=$(cut -d' ' -f2 "$out/run-$run.txt" | sort -u | wc -l | tr -d ' ')
  [ "$lines" = "$ticks" ] && [ "$different" = "$ticks" ] || { echo "FAIL run $run: $lines lines, $different hashes"; bad=1; }
  cmp "$out/run-1.txt" "$out/run-$run.txt" || { echo "FAIL run $run: other hashes than run 1"; bad=1; }
done
[ $bad = 0 ] && echo "PASS: 10 runs of $ticks ticks, one hash for each tick, the last $(tail -1 "$out/run-1.txt" | cut -d' ' -f2)"
exit $bad
