#!/bin/bash
# Guest or Mac: compare the swarm's pictures with the golden hashes, and byte for byte with the independent reference,
# which is Python and shares no code. Usage: tools/golden-swarm.sh PROGRAM [--hashes-only]
set -uo pipefail
. "$(dirname "$0")/build.sh"
program=${1:?usage: tools/golden-swarm.sh PROGRAM [--hashes-only]}; bad=0; seen=0
while read -r tick golden; do
  seen=$((seen + 1)); ours=$overlay/ours.ppm; other=$overlay/other.ppm
  "$program" --ppm "$tick" > "$ours" || { echo "FAIL tick $tick: the program failed"; bad=1; continue; }
  hash=$(split_hash < "$ours")
  if [ "$hash" = "$golden" ]; then echo "PASS tick $tick: golden hash $hash"
  else echo "FAIL tick $tick: hash $hash, golden $golden"; bad=1; fi
  [ "${2:-}" = --hashes-only ] && continue
  python3 -B "$repo/reference/swarm.py" --ppm "$tick" > "$other" || { echo "FAIL tick $tick: the reference failed"; bad=1; continue; }
  if cmp "$ours" "$other"; then echo "PASS tick $tick: all $(wc -c < "$ours" | tr -d ' ') bytes equal the reference"
  else echo "FAIL tick $tick: differs from the reference"; bad=1; fi
done < <(grep -v '^#' "$repo/golden/swarm.txt")
[ "$seen" = 3 ] || { echo "FAIL: golden/swarm.txt has $seen ticks, not 3"; bad=1; }
exit $bad
