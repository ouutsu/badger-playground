#!/bin/bash
# Guest: build the `swarm` program, with every proof below it checked, and put it at OUT. Usage: tools/build-swarm.sh OUT
set -uo pipefail
. "$(dirname "$0")/build.sh"
out=${1:?usage: tools/build-swarm.sh OUT}
lay_out_swarm "$repo" || exit 2
build //badger_swarm_app:badger_swarm_app && take_program badger_swarm_app "$out" && echo "built $out"
