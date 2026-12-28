#!/bin/bash
# Guest: build the `cube` program, with every proof below it checked, and put it at OUT. Usage: tools/build-app.sh OUT
set -uo pipefail
. "$(dirname "$0")/build.sh"
out=${1:?usage: tools/build-app.sh OUT}
lay_out "$repo" || exit 2
build //badger_cube_app:badger_cube_app && take_program badger_cube_app "$out" && echo "built $out"
