#!/bin/bash
# Guest: draw ticks 0, 37 and 100 ten times each, every time in a new process. Each tick has to give one hash.
# Usage: tools/runs.sh PROGRAM
set -uo pipefail
. "$(dirname "$0")/build.sh"
program=${1:?usage: tools/runs.sh PROGRAM}; bad=0
for tick in 0 37 100; do
  hashes=$(for _ in 1 2 3 4 5 6 7 8 9 10; do "$program" --ppm "$tick" | split_hash || exit 1; done) || { echo "FAIL: tick $tick didn't run"; bad=1; continue; }
  runs=$(wc -l <<< "$hashes"); different=$(sort -u <<< "$hashes" | wc -l)
  if [ "$runs" = 10 ] && [ "$different" = 1 ]; then echo "PASS tick $tick: 10 runs, 1 hash $(head -1 <<< "$hashes")"
  else echo "FAIL tick $tick: $runs runs, $different hashes"; bad=1; fi
done
exit $bad
